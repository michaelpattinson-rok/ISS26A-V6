"""Exercise full configuration, delayed responses and faults through the C API."""
import binascii
import ctypes as c
import subprocess
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1]
PTR = c.POINTER(c.c_uint8)
TRANSFER = c.CFUNCTYPE(c.c_bool, PTR, PTR, c.c_size_t)


def trial(setup, target, rate, fault=None):
    regs = {0:0x2801, 2:0x510, 3:0xff0e, 6:0x600}
    width, reply, calls = 3, 0xff28, 0
    def exchange(tx, rx, size):
        nonlocal width, reply, calls
        calls += 1
        if size != 10*width or (fault == 'transfer' and calls == 5): return False
        payload = reply.to_bytes(2,'big') + bytes(size-width-2)
        crc = binascii.crc_hqx(payload,0xffff) ^ (fault == 'crc' and calls == 10)
        response = payload + crc.to_bytes(2,'big') + bytes(width-2)
        c.memmove(rx,response,size)
        command = int.from_bytes(tx[:2],'big')
        addr = (command >> 7) & 0x3f
        if command >> 13 == 3:
            regs[addr] = int.from_bytes(tx[width:width+2], 'big')
            reply = 0x4000 | (addr << 7)
            if fault == 'ack': reply ^= 1
            if addr == 2: width = 2 + ((regs[2] >> 8) & 3)
        elif command >> 13 == 5:
            reply = regs.get(addr,0)
            if fault == 'readback' and addr == 44: reply ^= 1
        elif command == 0: reply = 0xff | ((width-2) << 8)
        else: return False
        return True
    success = setup(TRANSFER(exchange),target,rate)
    assert success == (fault is None)
    if success:
        assert width == target and regs[3] == {4000:0xff8e,16000:0xff86,32000:0xff82}[rate]


def main():
    with tempfile.TemporaryDirectory(dir=SOURCE) as temp:
        lib = Path(temp)/'adc.so'
        subprocess.run(['cc','-std=c11','-Wall','-Werror','-shared','-fPIC',str(SOURCE/'adc_setup.c'),
                        str(SOURCE/'frame.c'),'-o',str(lib)],check=True)
        setup = c.CDLL(str(lib)).v6_adc_setup
        setup.argtypes = [TRANSFER,c.c_uint,c.c_uint]
        setup.restype = c.c_bool
        for width in (2,3):
            for rate in (4000,16000,32000):
                for fault in (None,'transfer','crc','ack','readback'):
                    trial(setup,width,rate,fault)
    print('Passed ADC setup in both wire widths at three rates, including four injected faults.')


if __name__ == '__main__':
    main()
