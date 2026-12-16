# Simulador del bootloader OP DFU (traducción de op_dfu.c) para probar opdfu_flash.py sin placa
import importlib.util, os, socket, struct, sys, threading, time
s = importlib.util.spec_from_file_location('f', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'opdfu_flash.py'))
m = importlib.util.module_from_spec(s); s.loader.exec_module(m)

FW_BASE, FW_SIZE, DESC = 0x08003000, 0x1D000 - 0x64, 0x64
flash = bytearray(b'\xff' * (0x20000))  # 0x08000000..
def crc_flash():
    words = struct.unpack('<%dI' % (FW_SIZE // 4), bytes(flash[0x3000:0x3000 + FW_SIZE]))
    return m.stm32_crc(words)

# CRC del GCS (tabla de nibbles) para cruzar con stm32_crc
TAB = [0x00000000,0x04C11DB7,0x09823B6E,0x0D4326D9,0x130476DC,0x17C56B6B,0x1A864DB2,0x1E475005,
       0x2608EDB8,0x22C9F00F,0x2F8AD6D6,0x2B4BCB61,0x350C9B64,0x31CD86D3,0x3C8EA00A,0x384FBDBD]
def gcs_crc(words):
    c = 0xFFFFFFFF
    for w in words:
        c ^= w
        for _ in range(8):
            c = ((c << 4) & 0xFFFFFFFF) ^ TAB[c >> 28]
    return c

def device(sock):
    st = 7  # BLidle
    nxt = 0; size = 0; last = 0; exp = 0; jumped = False
    down = None
    def send(buf63):
        sock.send(bytes([1]) + bytes(buf63).ljust(63, b'\0'))
    while True:
        try:
            pkt = sock.recv(64)
        except OSError:
            return
        if not pkt:
            return
        assert len(pkt) == 64 and pkt[0] == 2, pkt[:4]
        r = pkt[1:]
        cmd = r[0] & 0x1f; start = (r[0] >> 5) & 1
        count = struct.unpack('>I', r[1:5])[0]; d0, d1 = r[5], r[6]
        if cmd == 3:
            if st in (7, 0, 12): st = 0
        elif cmd == 1:
            b = bytearray(63); b[0] = 2
            if d0 == 0: b[6] = 1; b[8] = 3
            else:
                b[1:5] = struct.pack('>I', FW_SIZE); b[5] = d0; b[6] = 4; b[7] = DESC; b[8] = 0x02
                b[9:13] = struct.pack('>I', crc_flash()); b[13] = 4; b[14] = 2
            send(b)
        elif cmd == 7:
            if st in (0, 1):
                if start and nxt == 0:
                    size, last, exp = count, d1, struct.unpack('>I', r[7:11])[0]; nxt = 1
                    flash[0x3000:0x20000] = b'\xff' * (0x20000 - 0x3000); time.sleep(1.5); st = 1
                elif not start and nxt:
                    if count == nxt - 1:
                        nw = last if count == size - 1 else 14
                        for x in range(nw):
                            w = struct.unpack('>I', r[5 + 4*x:9 + 4*x])[0]
                            a = 0x3000 + count*56 + x*4
                            flash[a:a+4] = struct.pack('<I', w)
                        nxt += 1
                    else: st = 2
        elif cmd == 8:
            if st == 1:
                if nxt - 1 == size:
                    nxt = 0; st = 5 if exp == crc_flash() else 11
                elif nxt - 1 < size: nxt = 0; st = 4
        elif cmd == 11:
            b = bytearray(63); b[0] = 12; b[5] = st; send(b)
            if st == 5: st = 0
        elif cmd == 9:
            for p in range(count):
                nw = d1 if p == count - 1 else 14
                b = bytearray(63); b[0] = 10; b[1:5] = struct.pack('>I', p)
                b[5:5+nw*4] = flash[0x3000 + p*56: 0x3000 + p*56 + nw*4]
                send(b)
            st = 5
        elif cmd == 4:
            print('SIM: JumpFW, vector', hex(struct.unpack('<I', flash[0x3004:0x3008])[0])); return

if __name__ == '__main__':
    lo, img = m.parse_ihex(sys.argv[1])
    words = struct.unpack('<%dI' % (len(img)//4), img[:len(img)//4*4])
    assert gcs_crc(words[:5000]) == m.stm32_crc(words[:5000]); print('CRC = GCS OK')
    a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    t = threading.Thread(target=device, args=(b,), daemon=True); t.start()
    class Dfu(m.OpDfu):
        def __init__(self, path, verbose=False): self.fd = a.fileno(); self.verbose = False
        def close(self): pass
    m.OpDfu = Dfu
    m.wait_for_bootloader = lambda t: ('/dev/hidrawSIM', 0x415b)
    sys.argv = ['opdfu_flash.py', sys.argv[1]]
    m.main()
    t.join(2)
    assert bytes(flash[0x3000:0x3000+len(img)]) == img; print('SIM: flash == imagen')
