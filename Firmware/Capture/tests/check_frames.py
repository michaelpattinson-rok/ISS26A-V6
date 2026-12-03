"""Cross-check the target decoder against independently encoded ADC wire frames."""
import binascii
import ctypes
from pathlib import Path
import random
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory(dir=HERE) as scratch:
        library = Path(scratch) / 'frame.so'
        subprocess.run(['cc', '-std=c11', '-O2', '-Wall', '-Werror', '-shared',
                        '-fPIC', str(HERE / 'frame.c'), '-o', str(library)], check=True)
        decoder = ctypes.CDLL(str(library)).v6_decode_frame
        decoder.restype = ctypes.c_bool
        decoder.argtypes = [ctypes.c_char_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_int32)]
        samples = (ctypes.c_int32 * 8)()
        rng = random.Random(26)
        for width in (2, 3):
            for trial in range(256):
                values = [-8388608, 8388607, -1, 0] + [rng.randrange(-8388608, 8388608) for _ in range(4)]
                status = bytes((width-2, 255)) + bytes(width-2)
                payload = status + b''.join(v.to_bytes(3, 'big', signed=True)[:width] for v in values)
                crc = binascii.crc_hqx(payload, 0xffff)
                wire = payload + crc.to_bytes(2, 'big') + bytes(width-2)
                assert decoder(wire, len(wire), samples)
                expected = tuple(v if width == 3 else v // 256 * 256 for v in values)
                assert tuple(samples) == expected
                if trial == 0:
                    for bit in range(8*len(wire)):
                        damaged = bytearray(wire)
                        damaged[bit//8] ^= 1 << (bit%8)
                        assert not decoder(bytes(damaged), len(wire), samples)
                    for flag in (4, 8, 16, 32, 64):
                        bad = bytes([payload[0] | flag]) + payload[1:]
                        wrong = bad + binascii.crc_hqx(bad,0xffff).to_bytes(2,'big') + bytes(width-2)
                        assert not decoder(wrong,len(wrong),samples)
                    assert tuple(samples) == expected
    print('Passed 512 signed frames, every single bit flip and checksummed status fault cases.')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Run with assertions enabled.')
    main()
