"""Verify independent slot accounting against byte and edge faults, in both ADC modes."""
from binascii import crc_hqx
import csv
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

FIRMWARE = Path(__file__).resolve().parents[2]


def write(path, header, rows):
    with path.open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def check(root, width):
    def frame(index, flags=0):
        data = bytes((width-2 | flags, 255)) + bytes(width-2)
        data += b''.join(((index+ch)*100).to_bytes(3, 'big')[:width] for ch in range(8))
        return data + crc_hqx(data, 0xffff).to_bytes(2, 'big') + bytes(width-2)

    period = 1/32000
    ticks = [(i*period, 'idle' if i < 4 else 'writing') for i in range(12)]
    edges = [(t+0.2e-6,) for t, _ in ticks[:-1]]
    reads = [(t+0.5e-6, t+0.5e-6+width*10e-6, frame(i).hex()) for i,(t,_) in enumerate(ticks[:-1])]
    paths = [root/name for name in ('slots.csv','edges.csv','reads.csv')]
    headers = [('time_s','card'), ('time_s',), ('start_s','end_s','miso_hex')]
    def invoke(series, *extra):
        for path, header, rows in zip(paths, headers, series):
            write(path, header, rows)
        return subprocess.run([sys.executable, '-B', str(FIRMWARE/'bench_timing.py'), *paths,
                               '--tolerance-us', '.05', '--word-bits', str(8*width), *extra],
                              capture_output=True, text=True)

    ok = invoke((ticks, edges, reads))
    assert ok.returncode == 0 and 'idle  4/4' in ok.stdout and 'writing  7/7' in ok.stdout, ok
    del edges[1]
    edges.insert(2, (ticks[2][0]+.4e-6,))
    def change(i, start, end, wire):
        reads[i] = start, end, wire.hex()
    change(3, *reads[3][:2], frame(3, flags=8))
    change(4, *reads[4][:2], bytes([0])+frame(4)[1:-2]+bytes([0,0]))
    change(5, *reads[5][:2], frame(5)[:-1])
    change(6, reads[6][0], ticks[7][0]+.3e-6, frame(6))
    change(8, ticks[8][0]+.1e-6, reads[8][1], frame(8))
    del reads[9]
    gaps = root/f'gaps-{width}.csv'
    result = invoke((ticks, edges, reads), '--gaps', gaps)
    assert result.returncode == 1 and 'margin -0.300' in result.stdout, result
    with gaps.open() as f:
        actual = {int(r['slot']):r['reasons'] for r in csv.DictReader(f)}
    assert actual == {1:'missing_ready', 2:'multiple_ready', 3:'adc_status', 4:'crc',
                      5:'frame_length', 6:'late_release', 7:'read_from_previous_slot',
                      8:'read_before_ready', 9:'missing_read'}, actual
    assert invoke((ticks[:4]+ticks[5:], edges, reads)).stdout.count('reference_period 1') == 1
    rejected = root/f'invalid-{width}.csv'
    assert invoke((ticks[:2]+ticks[1:], edges, reads), '--gaps', rejected).returncode == 2
    assert not rejected.exists()


if __name__ == '__main__':
    with TemporaryDirectory(dir=Path(__file__).parent) as tmp:
        for width in (2, 3):
            check(Path(tmp), width)
    print('Passed independent slot accounting, register status, CRC, missed edges and overlapping slots in both widths.')
