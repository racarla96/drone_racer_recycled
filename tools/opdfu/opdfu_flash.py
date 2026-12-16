#!/usr/bin/env python3
"""
opdfu_flash.py - Flashea un firmware en una CC3D con el bootloader de OpenPilot/LibrePilot
(protocolo "OP DFU" por USB HID), igual que hacía la pestaña Firmware de LibrePilot GCS.

Solo usa la biblioteca estándar de Python 3 y /dev/hidraw* (Linux).

Pensado para: Betaflight 3.2.5 target CC3D_OPBL (firmware enlazado en 0x08003000).
NO sirve para el hex "CC3D" normal (enlazado en 0x08000000): ese machacaría el
bootloader si se escribiera en su sitio, y aquí se rechaza.

Uso:
    python3 opdfu_flash.py betaflight_3.2.5_CC3D_OPBL.hex          # flashear + verificar + arrancar
    python3 opdfu_flash.py --dry-run betaflight_3.2.5_CC3D_OPBL.hex  # solo analiza el archivo
    python3 opdfu_flash.py --info                                    # solo lee los datos del bootloader

Procedimiento ("rescue"):
    1. Desconecta la CC3D del USB (y sin batería).
    2. Lanza el script: esperará a que aparezca el bootloader.
    3. Conecta el USB. El bootloader solo espera ~6 s antes de saltar al firmware,
       el script le habla en cuanto lo ve.

Permisos: /dev/hidraw* suele ser solo de root. Usa sudo, o una regla udev:
    SUBSYSTEM=="hidraw", ATTRS{idVendor}=="20a0", MODE="0666"

Protocolo sacado de LibrePilot flight/libraries/op_dfu.c (bootloader) y
OpenPilot ground/openpilotgcs/src/plugins/uploader/op_dfu.cpp (GCS). Licencia GPLv3,
como el código del que deriva.
"""

import argparse
import glob
import os
import select
import struct
import sys
import time

# ---------------------------------------------------------------- constantes
OP_VID = 0x20A0
FW_BASE_CC = 0x08003000          # board-info.mk de coptercontrol: FW_BANK_BASE
BOARD_TYPE_CC = 0x04             # CopterControl / CC3D
REPORT_OUT = 0x02                # host -> placa
REPORT_IN = 0x01                 # placa -> host
REPORT_LEN = 64                  # id de report + 63 bytes
WORDS_PER_PACKET = 14

# Comandos (op_dfu.h)
REQ_CAPABILITIES = 1
REP_CAPABILITIES = 2
ENTER_DFU = 3
JUMP_FW = 4
RESET = 5
ABORT_OPERATION = 6
UPLOAD = 7
OP_END = 8
DOWNLOAD_REQ = 9
DOWNLOAD = 10
STATUS_REQUEST = 11
STATUS_REP = 12
START_BIT = 0x20

# Estados (op_dfu.h)
STATES = [
    "DFUidle", "uploading", "wrong_packet_received", "too_many_packets",
    "too_few_packets", "Last_operation_Success", "downloading", "BLidle",
    "Last_operation_failed", "uploadingStarting", "outsideDevCapabilities",
    "CRC_Fail", "failed_jump",
]
S_DFUIDLE, S_UPLOADING, S_SUCCESS = 0, 1, 5

FW_TYPE = 0  # DFUTransfer FW


class DfuError(Exception):
    pass


# ---------------------------------------------------------------- archivo
def load_image(path, base_hint=None):
    """Devuelve (direccion_inicio, bytes). Acepta Intel HEX o .bin."""
    if path.lower().endswith(".hex"):
        return parse_ihex(path)
    with open(path, "rb") as f:
        data = f.read()
    return (base_hint if base_hint is not None else FW_BASE_CC), data


def parse_ihex(path):
    mem = {}
    upper = 0
    seg = 0
    with open(path, "r") as f:
        for lineno, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            if line[0] != ":":
                raise DfuError("línea %d: no es Intel HEX" % lineno)
            raw = bytes.fromhex(line[1:])
            n, addr, rtype = raw[0], (raw[1] << 8) | raw[2], raw[3]
            payload = raw[4:4 + n]
            if (sum(raw) & 0xFF) != 0:
                raise DfuError("línea %d: checksum HEX incorrecto" % lineno)
            if rtype == 0x00:
                a = upper + seg + addr
                for i, b in enumerate(payload):
                    mem[a + i] = b
            elif rtype == 0x01:
                break
            elif rtype == 0x02:
                seg = ((payload[0] << 8) | payload[1]) << 4
                upper = 0
            elif rtype == 0x04:
                upper = ((payload[0] << 8) | payload[1]) << 16
                seg = 0
            elif rtype in (0x03, 0x05):
                pass  # dirección de arranque: no se usa
            else:
                raise DfuError("línea %d: tipo de registro %02X no soportado" % (lineno, rtype))
    if not mem:
        raise DfuError("el HEX no tiene datos")
    lo, hi = min(mem), max(mem)
    buf = bytearray(b"\xff" * (hi - lo + 1))
    for a, b in mem.items():
        buf[a - lo] = b
    return lo, bytes(buf)


def stm32_crc(data_words_le):
    """CRC hardware del STM32 (poly 0x04C11DB7, init 0xFFFFFFFF, por palabras de 32 bits)."""
    crc = 0xFFFFFFFF
    for w in data_words_le:
        crc ^= w
        for _ in range(32):
            if crc & 0x80000000:
                crc = ((crc << 1) ^ 0x04C11DB7) & 0xFFFFFFFF
            else:
                crc = (crc << 1) & 0xFFFFFFFF
    return crc


def image_crc(image, size_of_code):
    padded = image + b"\xff" * (size_of_code - len(image))
    words = struct.unpack("<%dI" % (size_of_code // 4), padded[:size_of_code - size_of_code % 4])
    return stm32_crc(words)


def packetize(nbytes):
    n_words = nbytes // 4
    packets, rest = divmod(n_words, WORDS_PER_PACKET)
    if rest:
        return packets + 1, rest
    return packets, WORDS_PER_PACKET


# ---------------------------------------------------------------- USB HID
def _bcd_device(sysdev):
    """Sube por sysfs desde el hidraw hasta el dispositivo USB y lee bcdDevice."""
    d = os.path.realpath(os.path.join(sysdev, "device"))
    for _ in range(6):
        f = os.path.join(d, "bcdDevice")
        if os.path.exists(f):
            with open(f) as fh:
                return int(fh.read().strip(), 16)
        d = os.path.dirname(d)
    return None


def find_hidraw():
    """Devuelve (ruta, pid, es_bootloader) del primer dispositivo OpenPilot, o (None, None, None)."""
    for dev in sorted(glob.glob("/sys/class/hidraw/hidraw*")):
        try:
            with open(os.path.join(dev, "device", "uevent")) as f:
                ue = f.read()
        except OSError:
            continue
        for line in ue.splitlines():
            if line.startswith("HID_ID="):
                _bus, vid, pid = line[7:].split(":")
                if int(vid, 16) == OP_VID:
                    bcd = _bcd_device(dev)
                    # USB_OP_DEVICE_VER(board_id, mode): modo 1 = bootloader, 2 = firmware
                    is_bl = None if bcd is None else (bcd & 0xFF) == 1
                    return "/dev/" + os.path.basename(dev), int(pid, 16), is_bl
    return None, None, None


class OpDfu:
    def __init__(self, path, verbose=False):
        self.fd = os.open(path, os.O_RDWR)
        self.verbose = verbose

    def close(self):
        os.close(self.fd)

    def send(self, cmd, count=0, data=b""):
        msg = bytearray(REPORT_LEN)
        msg[0] = REPORT_OUT
        msg[1] = cmd
        struct.pack_into(">I", msg, 2, count)
        msg[6:6 + len(data)] = data
        os.write(self.fd, bytes(msg))

    def recv(self, timeout=5.0):
        r, _, _ = select.select([self.fd], [], [], timeout)
        if not r:
            raise DfuError("la placa no responde (timeout)")
        buf = os.read(self.fd, REPORT_LEN)
        if buf[0] != REPORT_IN:  # por si el kernel no antepone el id de report
            buf = bytes([REPORT_IN]) + buf
        return buf

    def flush_input(self):
        while select.select([self.fd], [], [], 0)[0]:
            os.read(self.fd, REPORT_LEN)

    # comandos de alto nivel
    def enter_dfu(self, device=0):
        self.send(ENTER_DFU, 0, bytes([device, 1, 1, 1]))

    def status(self, timeout=5.0):
        self.send(STATUS_REQUEST)
        for _ in range(20):
            buf = self.recv(timeout)
            if buf[1] == STATUS_REP:
                return buf[6]
        raise DfuError("respuesta de estado inesperada")

    def capabilities(self):
        self.send(REQ_CAPABILITIES, 0, bytes([0]))
        buf = self.recv()
        if buf[1] != REP_CAPABILITIES:
            raise DfuError("respuesta de capacidades inesperada")
        n_dev = buf[7]
        if n_dev < 1:
            raise DfuError("el bootloader no anuncia ningún dispositivo")
        self.send(REQ_CAPABILITIES, 0, bytes([1]))
        buf = self.recv()
        size_of_code = struct.unpack(">I", buf[2:6])[0]
        return {
            "size_of_code": size_of_code,
            "bl_version": buf[7],
            "size_of_desc": buf[8],
            "fw_crc": struct.unpack(">I", buf[10:14])[0],
            "dev_id": (buf[14] << 8) | buf[15],
        }

    def start_upload(self, nbytes, crc):
        packets, last = packetize(nbytes)
        data = bytes([FW_TYPE, last]) + struct.pack(">I", crc)
        self.send(UPLOAD | START_BIT, packets, data)
        return packets, last

    def upload(self, image, progress):
        packets, last = packetize(len(image))
        for p in range(packets):
            words = last if p == packets - 1 else WORDS_PER_PACKET
            chunk = image[p * 56: p * 56 + words * 4]
            # El bootloader lee cada palabra en big-endian y la escribe como uint32,
            # así que hay que darle la vuelta a cada grupo de 4 bytes (CopyWords del GCS).
            swapped = b"".join(chunk[i:i + 4][::-1] for i in range(0, len(chunk), 4))
            self.send(UPLOAD, p, swapped)
            progress(p + 1, packets)

    def end(self):
        self.send(OP_END)

    def download(self, nbytes, progress):
        packets, last = packetize(nbytes)
        self.send(DOWNLOAD_REQ, packets, bytes([FW_TYPE, last, 1, 1]))
        out = bytearray()
        got = 0
        while got < packets:
            buf = self.recv(10.0)
            if buf[1] != DOWNLOAD:
                continue
            idx = struct.unpack(">I", buf[2:6])[0]
            if idx != got:
                raise DfuError("paquete de lectura %d fuera de orden (esperaba %d)" % (idx, got))
            words = last if idx == packets - 1 else WORDS_PER_PACKET
            out += buf[6:6 + words * 4]  # el bootloader manda los bytes tal cual están en flash
            got += 1
            progress(got, packets)
        return bytes(out)

    def jump(self):
        self.send(JUMP_FW)


# ---------------------------------------------------------------- utilidades
def bar(label):
    last = [-1]

    def cb(i, n):
        pct = i * 100 // n
        if pct != last[0]:
            last[0] = pct
            sys.stdout.write("\r%-12s [%-40s] %3d%%" % (label, "#" * (pct * 40 // 100), pct))
            sys.stdout.flush()
            if i == n:
                sys.stdout.write("\n")
    return cb


def state_name(s):
    return STATES[s] if s < len(STATES) else "estado %d" % s


def wait_for_bootloader(timeout):
    path, pid, is_bl = find_hidraw()
    if path and is_bl:
        print("Bootloader ya activo en %s (PID %04x)." % (path, pid))
        return path, pid
    if path:
        print("Hay una placa OpenPilot conectada (%s), pero está ejecutando su firmware, no el bootloader." % path)
        print("Desconecta el USB...")
        t0 = time.time()
        while find_hidraw()[0] and time.time() - t0 < timeout:
            time.sleep(0.1)
    print("Esperando al bootloader... conecta ahora la CC3D por USB (%d s)." % timeout)
    t0 = time.time()
    while time.time() - t0 < timeout:
        path, pid, is_bl = find_hidraw()
        if path:
            if is_bl is False:
                raise DfuError("la placa ha arrancado directamente su firmware, sin pasar por el bootloader de OpenPilot")
            print("Detectada en %s (PID %04x)." % (path, pid))
            time.sleep(0.3)  # dar tiempo a udev a crear el nodo
            return path, pid
        time.sleep(0.05)
    raise DfuError("no ha aparecido ningún dispositivo USB con VID 20a0 (OpenPilot)")


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description="Flasher OP DFU para CC3D con bootloader OpenPilot")
    ap.add_argument("firmware", nargs="?", help=".hex (o .bin) del target CC3D_OPBL")
    ap.add_argument("--info", action="store_true", help="solo leer los datos del bootloader")
    ap.add_argument("--dry-run", action="store_true", help="solo analizar el archivo, sin USB")
    ap.add_argument("--no-verify", action="store_true", help="no releer la flash tras escribir")
    ap.add_argument("--no-boot", action="store_true", help="no arrancar el firmware al terminar")
    ap.add_argument("--wait", type=int, default=60, help="segundos esperando a que conectes el USB")
    args = ap.parse_args()

    if not args.info and not args.firmware:
        ap.error("falta el archivo de firmware (o usa --info)")

    image = None
    if args.firmware:
        start, image = load_image(args.firmware)
        print("Archivo: %s" % args.firmware)
        print("  inicio 0x%08X, %d bytes" % (start, len(image)))
        if start != FW_BASE_CC:
            raise DfuError(
                "el firmware empieza en 0x%08X y el bootloader OpenPilot lo pondría en 0x%08X.\n"
                "  Puede ser el target CC3D (se flashea por serie con BOOT0), o el CC3D_OPBL oficial de\n"
                "  Betaflight 3.2.5, que por un fallo del Makefile está enlazado en 0x08000000 y no arrancaría.\n"
                "  Usa el CC3D_OPBL recompilado con el parche (ver README)."
                % (start, FW_BASE_CC))
        if len(image) % 4:
            image += b"\xff" * (4 - len(image) % 4)
        packets, last = packetize(len(image))
        print("  %d paquetes de 56 bytes (último con %d palabras)" % (packets, last))
        if args.dry_run:
            size_cc = 0x0001D000 - 0x64  # board-info.mk: FW_BANK_SIZE - FW_DESC_SIZE
            if len(image) > size_cc:
                raise DfuError("no cabe: %d bytes > %d disponibles" % (len(image), size_cc))
            print("  CRC esperado (tamaño CC3D %d bytes): 0x%08X" % (size_cc, image_crc(image, size_cc)))
            print("Dry run: archivo correcto, no se ha tocado la placa.")
            return

    path, _pid = wait_for_bootloader(args.wait)
    dfu = OpDfu(path)
    try:
        dfu.flush_input()
        dfu.enter_dfu(0)            # sale de BLidle antes de que salte al firmware (6 s)
        time.sleep(0.2)
        caps = dfu.capabilities()
        board_type, board_rev = caps["dev_id"] >> 8, caps["dev_id"] & 0xFF
        print("Bootloader v%d, placa tipo 0x%02X rev %d, %d bytes para firmware, CRC actual 0x%08X"
              % (caps["bl_version"], board_type, board_rev, caps["size_of_code"], caps["fw_crc"]))
        if board_type != BOARD_TYPE_CC:
            raise DfuError("no es una CopterControl/CC3D (tipo 0x%02X), paro por seguridad" % board_type)
        dfu.enter_dfu(0)
        st = dfu.status()
        print("Estado: %s" % state_name(st))
        if args.info:
            return

        if len(image) > caps["size_of_code"]:
            raise DfuError("el firmware (%d bytes) no cabe en %d bytes" % (len(image), caps["size_of_code"]))
        crc = image_crc(image, caps["size_of_code"])

        print("Borrando flash (unos segundos)...")
        dfu.start_upload(len(image), crc)
        time.sleep(1.0)
        deadline = time.time() + 20
        while True:
            st = dfu.status(timeout=10)
            if st == S_UPLOADING:
                break
            if st not in (S_DFUIDLE, 9) or time.time() > deadline:  # 9 = uploadingStarting
                raise DfuError("no se pudo empezar a escribir: %s" % state_name(st))
            time.sleep(0.5)

        dfu.upload(image, bar("Escribiendo"))
        dfu.end()
        time.sleep(0.5)
        st = dfu.status(timeout=10)
        if st != S_SUCCESS:
            raise DfuError("la escritura terminó con estado %s" % state_name(st))
        print("Escritura correcta (CRC 0x%08X comprobado por el bootloader)." % crc)

        if not args.no_verify:
            back = dfu.download(len(image), bar("Verificando"))
            if back != image:
                bad = next(i for i in range(len(image)) if back[i] != image[i])
                raise DfuError("la verificación falla en el byte %d (0x%08X)" % (bad, FW_BASE_CC + bad))
            dfu.status()
            print("Verificación correcta: la flash coincide byte a byte.")

        if not args.no_boot:
            dfu.jump()
            print("Firmware arrancado. Ya puedes abrir Betaflight Configurator (puerto /dev/ttyACM*).")
    finally:
        dfu.close()


if __name__ == "__main__":
    try:
        main()
    except DfuError as e:
        print("\nERROR: %s" % e, file=sys.stderr)
        sys.exit(1)
    except PermissionError as e:
        print("\nERROR de permisos: %s\n  Ejecuta con sudo o añade la regla udev de la cabecera." % e, file=sys.stderr)
        sys.exit(1)
