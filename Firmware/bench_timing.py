"""Compare independent conversion slots, DRDY edges and decoded SPI reads from one logic capture."""
from __future__ import annotations

import argparse
from binascii import crc_hqx
from collections import Counter
import csv
from contextlib import ExitStack
from dataclasses import dataclass, field
from math import isfinite
from pathlib import Path
from shutil import copyfileobj
import sys
from tempfile import TemporaryFile


@dataclass
class Totals:
    slots: int = 0
    valid: int = 0
    reasons: Counter = field(default_factory=Counter)
    max_launch_s: float | None = None
    min_margin_s: float | None = None


def table(path, columns):
    with path.open(newline='') as handle:
        rows = csv.DictReader(handle)
        if not set(columns).issubset(rows.fieldnames or ()):
            raise ValueError(f'{path.name} needs columns {", ".join(columns)}')
        previous = float('-inf')
        for number, row in enumerate(rows, start=2):
            if any(row.get(field) is None for field in columns):
                raise ValueError(f'{path.name} row {number} is missing capture fields')
            t = float(row[columns[0]])
            if not isfinite(t) or t <= previous:
                raise ValueError(f'{path.name} row {number} has an unordered time')
            previous = t
            if 'end_s' in columns:
                end = float(row['end_s'])
                if not isfinite(end) or end <= t:
                    raise ValueError(f'{path.name} row {number} has an invalid select interval')
                yield t, end, bytes.fromhex(row['miso_hex'])
            elif 'card' in columns:
                state = row['card'].strip()
                if state not in ('idle', 'writing', 'transition'):
                    raise ValueError(f'{path.name} row {number} needs idle, writing or transition')
                yield t, state
            else:
                yield (t,)


def wire_fault(wire, width):
    if len(wire) != 10*width:
        return 'frame_length'
    data, trailer = wire[:-width], wire[-width:]
    if crc_hqx(data, 0xffff) != int.from_bytes(trailer[:2], 'big'):
        return 'crc'
    if data[:2] != bytes((width - 2, 255)) or (width == 3 and (data[2] or trailer[2])):
        return 'adc_status'
    return None


def compare(slots, edges, reads, width, rate, tolerance, fault):
    slots, edges, reads = iter(slots), iter(edges), iter(reads)
    current = next(slots, None)
    if current is None:
        raise ValueError('The independent reference is empty')
    ready, read = next(edges, None), next(reads, None)
    while ready is not None and ready[0] < current[0]:
        ready = next(edges, None)
    carry_end = float('-inf')
    while read is not None and read[0] < current[0]:
        carry_end = max(carry_end, read[1])
        read = next(reads, None)
    totals = {}
    for number, following in enumerate(slots):
        start, state = current
        stop = following[0]
        bucket = totals.setdefault(state, Totals())
        bucket.slots += 1
        reasons = set()
        if abs((stop-start) - 1/rate) > tolerance:
            reasons.add('reference_period')
        if carry_end > start:
            reasons.add('read_from_previous_slot')
        count = 0
        ready_time = None
        while ready is not None and ready[0] < stop:
            ready_time = ready[0]
            count += 1
            ready = next(edges, None)
        if count != 1:
            reasons.add('missing_ready' if count == 0 else 'multiple_ready')
        single_ready = count == 1
        count = 0
        first = last = None
        while read is not None and read[0] < stop:
            cs_start, cs_end, wire = read
            if first is None:
                first = cs_start
            if cs_end >= stop:
                reasons.add('late_release')
            if cs_start < carry_end:
                reasons.add('overlapping_reads')
            carry_end = max(carry_end, cs_end)
            last = cs_end
            issue = wire_fault(wire, width)
            if issue:
                reasons.add(issue)
            count += 1
            read = next(reads, None)
        if count != 1:
            reasons.add('missing_read' if count == 0 else 'multiple_reads')
        if first is not None and ready_time is not None and first < ready_time:
            reasons.add('read_before_ready')
        if single_ready and count == 1 and 'reference_period' not in reasons:
            launch, margin = first - ready_time, stop - last
            bucket.max_launch_s = launch if bucket.max_launch_s is None else max(bucket.max_launch_s, launch)
            bucket.min_margin_s = margin if bucket.min_margin_s is None else min(bucket.min_margin_s, margin)
        if reasons:
            bucket.reasons.update(reasons)
            fault(number, start, stop, state, sorted(reasons))
        else:
            bucket.valid += 1
        current = following
    if not totals:
        raise ValueError('Two independent reference edges are required to bound one complete slot')
    return totals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('slots', type=Path, help='time_s,card at independently referenced slot boundaries')
    parser.add_argument('ready', type=Path, help='time_s of each falling ADC data ready edge')
    parser.add_argument('reads', type=Path, help='start_s,end_s,miso_hex for each ADC chip select')
    parser.add_argument('--word-bits', type=int, choices=(16,24), required=True)
    parser.add_argument('--rate', type=int, choices=(4000,16000,32000), default=32000)
    parser.add_argument('--tolerance-us', type=float, required=True, help='Allowed reference period error')
    parser.add_argument('--gaps', type=Path, help='Write each suspect complete interval to a new CSV')
    args = parser.parse_args()
    if not isfinite(args.tolerance_us) or not 0 < args.tolerance_us < .5e6 / args.rate:
        parser.error('Reference tolerance must be positive and less than half a conversion period')
    try:
        with ExitStack() as files:
            stream = files.enter_context(TemporaryFile('w+', dir=args.gaps.parent, newline='')) if args.gaps else None
            writer = csv.writer(stream) if stream else None
            if writer:
                writer.writerow(('slot', 'start_s', 'stop_s', 'card', 'reasons'))
            def fault(number, start, stop, state, reasons):
                if writer:
                    writer.writerow((number, start, stop, state, ' '.join(reasons)))
            totals = compare(table(args.slots, ('time_s','card')), table(args.ready, ('time_s',)),
                             table(args.reads, ('start_s','end_s','miso_hex')), args.word_bits//8,
                             args.rate, args.tolerance_us*1e-6, fault)
            if stream:
                stream.seek(0)
                with args.gaps.open('x', newline='') as dest:
                    copyfileobj(stream, dest)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    for state, row in totals.items():
        print(f'{state}  {row.valid}/{row.slots} verified slots')
        if row.max_launch_s is not None:
            print(f'  Longest DRDY to select {1e6*row.max_launch_s:.3f} µs. '
                  f'Smallest select release margin {1e6*row.min_margin_s:.3f} µs.')
        for reason, count in sorted(row.reasons.items()):
            print(f'  {reason} {count}')
    return int(any(row.valid != row.slots for row in totals.values()))


if __name__ == '__main__':
    sys.exit(main())
