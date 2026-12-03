"""Replay a 5 V supply trace through the fitted and spare board detector bias filters."""
import argparse
from contextlib import ExitStack
import csv
from io import BytesIO
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'Tools'))
from check_receiver_spice import value


def network(read):
    """Check the common filter, each bias branch and all eight cathode endpoints."""
    resistors, capacitors = [], []
    settings = {}
    for board, connector, refs in [('Motherboard', 'J2', (601, 611, 621, 631)),
                                   ('Daughterboard', 'J1', (101, 301))]:
        tree = ET.fromstring(read(f'{board}/nets.xml'))
        parts = {p.get('ref'): p for p in tree.findall('components/comp')}
        nets = {n.get('name'): {(p.get('ref'), p.get('pin')) for p in n.findall('node')}
                for n in tree.findall('nets/net')}
        expected = {(connector, '11')}
        for i, num in enumerate(refs):
            r, c = f'R{num}', f'C{num}'
            expected.add((r, '1'))
            cathodes = {(f'D{11 + i}', '2')} if board == 'Motherboard' else {
                (f'D{11 + 20*i}', '3'), (f'D{21 + 20*i}', '3')}
            branch = {(r, '2'), (c, '1')} | cathodes
            if branch not in nets.values() or (c, '2') not in nets['GND']:
                raise ValueError(f'{board} {r} cathode branch topology has changed')
            resistors.append(value(parts[r].findtext('value')))
            capacitors.append(value(parts[c].findtext('value')))
        if board == 'Motherboard':
            expected.update({('C407', '1'), ('R409', '2')})
            if ('R409', '1') not in nets['/V5'] or ('C407', '2') not in nets['GND']:
                raise ValueError('Common bias feed has changed')
            if parts['R409'].findtext('footprint') != parts['R415'].findtext('footprint'):
                raise ValueError('The proposed R415 part no longer fits R409')
            settings = {r: value(parts[r].findtext('value')) for r in ('R409', 'R415', 'C407')}
        if nets['BIAS'] != expected:
            raise ValueError(f'{board} bias loading has changed')
    if len(set(resistors)) != 1 or len(set(capacitors)) != 1:
        raise ValueError('Branch values differ. An individual branch solution is required.')
    return settings, resistors[0], capacitors[0], len(resistors)


def time_constants(r, c, branch_r, branch_c, count):
    # H(s) = 1 / [(1+s*slow)(1+s*fast)] for count identical RC branches.
    a = r*c + (branch_r + count*r)*branch_c
    b = r*c*branch_r*branch_c
    slow = (a + math.sqrt(a*a - 4*b))/2
    fast = b/slow
    # Independent nodal solution at four frequencies, including DC.
    g = np.diag([1/r + count/branch_r] + [1/branch_r]*count)
    g[0, 1:] = g[1:, 0] = -1/branch_r
    caps = np.diag([c] + [branch_c]*count)
    current = np.eye(count+1)[0]/r
    for hz in (0, 10, 1000, 32000):
        s = 2j*math.pi*hz
        actual = np.linalg.solve(g + s*caps, current)[1:]
        np.testing.assert_allclose(actual, 1/((1+s*slow)*(1+s*fast)), atol=1e-13, rtol=1e-10)
    return slow, fast


def filtered_ripple(t, v, slow, fast):
    if len(t) != len(v) or len(t) < 2 or not np.isfinite(t).all() or not np.isfinite(v).all():
        raise ValueError('Supply a finite time and voltage for at least two samples')
    dt = np.diff(t)
    if (dt <= 0).any():
        raise ValueError('Supply times must increase strictly')
    # Exact integration of linear voltage between the recorded samples.
    # Initial internal capacitor voltages equal the first settled sample.
    delta = v - v[0]
    changes = np.diff(v)
    def pole(tau):
        ratio = dt/tau
        decay = -np.expm1(-ratio)
        ramp = 1 - decay/ratio
        small = ratio < 1e-4
        z = ratio[small]
        ramp[small] = z*(.5 - z/6 + z*z/24)
        out = np.zeros(len(t))
        for i, (a, b) in enumerate(zip(decay, ramp)):
            out[i+1] = out[i] + a*(delta[i] - out[i]) + b*changes[i]
        return out
    return (slow*pole(slow) - fast*pole(fast))/(slow - fast)


def measurement(t, v, constants):
    slow, fast = constants
    # A unit ramp has a separate closed form, independent of the interpolation
    # algorithm. Exercise irregular sample intervals and a nonzero supply level.
    clock = np.array([0, fast*1e-6, fast*.05, fast*.4, fast, slow, slow*5])
    ramp = clock - (slow**2*(-np.expm1(-clock/slow)) -
                    fast**2*(-np.expm1(-clock/fast)))/(slow-fast)
    np.testing.assert_allclose(filtered_ripple(clock, 5 + clock, slow, fast), ramp,
                               rtol=1e-9, atol=1e-14)
    output = filtered_ripple(t, v, slow, fast)
    lo, hi = 0., 10*slow
    for _ in range(50):
        mid = (lo+hi)/2
        residual = (slow*math.exp(-mid/slow) - fast*math.exp(-mid/fast))/(slow-fast)
        if residual > .01:
            lo = mid
        else:
            hi = mid
    return dict(cathode_min_mV=float(output.min()*1000), cathode_max_mV=float(output.max()*1000),
                time_of_min_ms=float(1000*(t[output.argmin()]-t[0])), step_to_1pct_ms=hi*1000)


def recorded_write(read, name):
    with np.load(BytesIO(read(f'power/{name}.npz'))) as trace:
        t, v = trace['time_s'], trace['buck_V']
        start, stop = .046, .0599
        if t[0] > start or t[-1] < stop:
            raise ValueError('Power trace does not cover the write and its recovery')
        times = np.r_[start, t[(t > start) & (t < stop)], stop]
        return times, np.interp(times, t, v)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, nargs='?',
                        default=ROOT/'Verification/Electrical/Transient regressions/Traces.zip',
                        help='Extended simulation run directory or saved evidence ZIP')
    parser.add_argument('--trace', type=Path, help='Measured CSV with time_s,v5_V starting at steady bias')
    parser.add_argument('--cap-fraction', type=float, default=1., help='Effective fraction for a measured trace')
    parser.add_argument('--json', type=Path, help='Save the full comparison')
    args = parser.parse_args()
    if not 0 < args.cap_fraction <= 1 or (args.trace is None and args.cap_fraction != 1.):
        parser.error('Use --cap-fraction in (0,1] with a measured trace')
    with ExitStack() as stack:
        if args.source.is_dir():
            def read(name):
                return (args.source/name).read_bytes()
        else:
            read = stack.enter_context(zipfile.ZipFile(args.source)).read
        parts, branch_r, branch_c, count = network(read)
        if args.trace:
            with args.trace.open(newline='') as file:
                rows = list(csv.DictReader(file))
            t = np.array([float(row['time_s']) for row in rows])
            v = np.array([float(row['v5_V']) for row in rows])
            inputs = [(args.trace.name, args.cap_fraction, t, v)]
        else:
            cases = json.loads(read('power/results.json'))['cases']
            inputs = [(case['name'], case['effective_fraction'], *recorded_write(read, case['name']))
                      for case in cases if case['name'].startswith('short_write-')]
            if not inputs:
                raise ValueError('No regulated short write cases in this power run')
        results = []
        for name, fraction, t, v in inputs:
            row = dict(case=name, effective_fraction=fraction)
            for key, part in [('fitted','R409'), ('trial','R415')]:
                constants = time_constants(parts[part], parts['C407']*fraction, branch_r, branch_c*fraction, count)
                row[key] = measurement(t, v, constants)
            results.append(row)
            print(f"{name}  cathode dip {row['fitted']['cathode_min_mV']:.3f} / "
                  f"{row['trial']['cathode_min_mV']:.3f} mV, settling to 1% "
                  f"{row['fitted']['step_to_1pct_ms']:.1f} / {row['trial']['step_to_1pct_ms']:.1f} ms")
    if args.json:
        args.json.write_text(json.dumps(dict(source='measured V5 trace' if args.trace else 'simulated V5 trace',
            parts=parts, branches=count, branch_R_ohm=branch_r, branch_C_F=branch_c, cases=results),
            indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
