"""Score a frozen singles trigger against independent bench timing, one operating condition at a time."""
import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
import csv
import math


def records(path):
    with open(path, newline='') as source:
        yield from csv.DictReader(source)


def score(intervals, truth, triggers, radius, rate):
    if radius < 0 or not math.isfinite(rate) or rate <= 0:
        raise ValueError('Invalid coincidence radius or sample rate')
    live = defaultdict(list)
    for row in intervals:
        start, stop = int(row['start']), int(row['stop'])
        if start < 0 or stop <= start or row['kind'] not in ('dark','injection'):
            raise ValueError('Invalid live interval')
        live[int(row['run'])].append((start,stop,row['kind']))
    starts = {}
    for run, spans in live.items():
        spans.sort()
        if any(a[1] > b[0] for a,b in zip(spans,spans[1:])):
            raise ValueError('Overlapping live intervals')
        starts[run] = [span[0] for span in spans]

    def span_at(run, frame):
        if run in starts:
            i = bisect_right(starts[run], frame)-1
            if i >= 0 and frame < live[run][i][1]:
                return live[run][i]
        return None

    hits = defaultdict(list)
    dark_hits = outside = 0
    for row in triggers:
        run, frame = int(row['run']), int(row['frame'])
        span = span_at(run,frame)
        if not span:
            outside += 1
        elif span[2] == 'dark':
            dark_hits += 1
        else:
            hits[run].append(frame)
    for values in hits.values():
        values.sort()

    offered, eligible, found = Counter(), Counter(), Counter()
    previous = {}
    trials = sorted((int(r['run']),int(r['frame']),float(r['charge_fc'])) for r in truth)
    for run,frame,charge in trials:
        if not math.isfinite(charge) or frame < 0:
            raise ValueError('Invalid independent pulser record')
        if run in previous and frame - previous[run] <= 2*radius:
            raise ValueError('Independent injection match windows overlap')
        previous[run] = frame
        offered[charge] += 1
        span = span_at(run,frame)
        if span and span[2] == 'dark':
            raise ValueError('Injection inside declared dark exposure')
        if not span or frame-radius < span[0] or frame+radius >= span[1]:
            continue
        eligible[charge] += 1
        i = bisect_left(hits[run], frame-radius)
        found[charge] += i < len(hits[run]) and hits[run][i] <= frame+radius
    dark_frames = sum(b-a for spans in live.values() for a,b,kind in spans if kind == 'dark')
    return offered, eligible, found, dark_hits, dark_frames/rate/3600, outside


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('intervals','injections','triggers'):
        p.add_argument(arg)
    p.add_argument('--radius', required=True, type=int, help='Predeclared timing tolerance in frames')
    p.add_argument('--rate', type=float, default=32000)
    a = p.parse_args()
    offered, eligible, found, dark, hours, outside = score(
        records(a.intervals),records(a.injections),records(a.triggers),a.radius,a.rate)
    for q in sorted(offered):
        n, k = eligible[q], found[q]
        detail = 'no eligible trials'
        if n:
            z = 1.96
            center = (k + z*z/2)/(n+z*z)
            half = z*math.sqrt(k*(1-k/n) + z*z/4)/(n+z*z)
            detail = f'{k/n:.2%} (95% Wilson {max(0,center-half):.2%} to {min(1,center+half):.2%})'
        print(f'{q:g} fC  {k}/{n} matched, {offered[q]-n} excluded. Efficiency {detail}.')
    if hours:
        print(f'Dark run recorded {dark} triggers in {hours:.6g} live hours, {dark/hours:.6g} per hour.')
        if not dark:
            print(f'One sided 95% Poisson upper rate is {-math.log(.05)/hours:.6g} per hour.')
    else:
        print('No dark live time supplied.')
    print(f'{outside} triggers fell outside live intervals.')


if __name__ == '__main__':
    main()
