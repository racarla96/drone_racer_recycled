#!/usr/bin/env python3
"""
Cliente MSP v1 minimo para Betaflight 3.2.5 (CC3D por USB VCP).
Requiere: pip install pyserial
Uso:      python msp_cc3d.py /dev/ttyACM0      (Windows: COM5)

Nota: 3.2.5 solo habla MSP v1 ($M<, $M>, $M!). MSP v2 ($X) llego despues.
"""
import struct
import sys
import time

import serial  # pyserial

# Codigos de src/main/msp/msp_protocol.h (v3.2.5)
MSP_API_VERSION = 1
MSP_FC_VARIANT = 2
MSP_FC_VERSION = 3
MSP_BOARD_INFO = 4
MSP_NAME = 10
MSP_STATUS = 101
MSP_RAW_IMU = 102
MSP_MOTOR = 104
MSP_RC = 105
MSP_ATTITUDE = 108
MSP_ANALOG = 110


def encode(cmd: int, payload: bytes = b"") -> bytes:
    """$M< + len + cmd + payload + XOR(len, cmd, payload)."""
    if len(payload) > 192:  # MSP_PORT_INBUF_SIZE en msp_serial.h
        raise ValueError("payload demasiado grande para el FC (max 192)")
    body = bytes([len(payload), cmd]) + payload
    csum = 0
    for b in body:
        csum ^= b
    return b"$M<" + body + bytes([csum])


def read_frame(port: serial.Serial):
    """Lee una respuesta: devuelve (cmd, payload). Lanza en error/timeout."""
    # Sincronizar con '$M'
    while True:
        b = port.read(1)
        if not b:
            raise TimeoutError("sin respuesta")
        if b == b"$" and port.read(1) == b"M":
            break
    direction = port.read(1)
    size, cmd = port.read(2)
    csum = size ^ cmd
    if size == 255:  # jumbo frame (solo respuestas grandes, p.ej. dataflash)
        lo, hi = port.read(2)
        csum ^= lo ^ hi
        size = lo | (hi << 8)
    payload = port.read(size)
    for b in payload:
        csum ^= b
    rx_csum = port.read(1)[0]
    if rx_csum != csum:
        raise IOError(f"checksum incorrecto en cmd {cmd}")
    if direction == b"!":
        raise RuntimeError(f"el FC devolvio error para cmd {cmd} (desconocido o rechazado)")
    if direction != b">":
        raise IOError(f"direccion inesperada {direction!r}")
    return cmd, payload


def request(port: serial.Serial, cmd: int, payload: bytes = b"") -> bytes:
    port.write(encode(cmd, payload))
    rcmd, data = read_frame(port)
    if rcmd != cmd:
        raise IOError(f"esperaba cmd {cmd}, llego {rcmd}")
    return data


def main():
    dev = sys.argv[1] if len(sys.argv) > 1 else "/dev/ttyACM0"
    # En USB VCP el baudrate da igual; 115200 por convencion
    with serial.Serial(dev, 115200, timeout=0.5) as p:
        time.sleep(0.2)
        p.reset_input_buffer()

        proto, major, minor = request(p, MSP_API_VERSION)
        print(f"API {major}.{minor} (protocolo {proto})")
        print("Variante:", request(p, MSP_FC_VARIANT).decode())
        print("Version FC: %d.%d.%d" % tuple(request(p, MSP_FC_VERSION)))
        bi = request(p, MSP_BOARD_INFO)
        print("Placa:", bi[:4].decode())
        print("Nombre:", request(p, MSP_NAME).decode() or "(vacio)")

        st = request(p, MSP_STATUS)
        cycle, i2c_err, sensors, modes, profile, load = struct.unpack_from("<HHHIBH", st)
        print(f"Ciclo PID {cycle} us, CPU {load}%, sensores=0b{sensors:06b}, perfil {profile}")
        # Al final de MSP_STATUS van: n_flags(1) + armingDisableFlags(4)
        arming_disable = struct.unpack_from("<I", st, len(st) - 4)[0]
        print(f"armingDisableFlags=0x{arming_disable:08x}")

        for _ in range(20):
            roll, pitch, yaw = struct.unpack("<hhh", request(p, MSP_ATTITUDE))
            ax, ay, az, gx, gy, gz = struct.unpack_from("<6h", request(p, MSP_RAW_IMU))
            rc = request(p, MSP_RC)
            chans = struct.unpack(f"<{len(rc)//2}H", rc)
            vbat = request(p, MSP_ANALOG)[0] / 10
            print(f"roll {roll/10:6.1f}  pitch {pitch/10:6.1f}  yaw {yaw:4d}  "
                  f"gyro {gx:5d},{gy:5d},{gz:5d}  rc {chans[:4]}  vbat {vbat:.1f}V")
            time.sleep(0.1)


if __name__ == "__main__":
    main()
