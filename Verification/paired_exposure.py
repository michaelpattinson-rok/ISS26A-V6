"""One station, straight tracks from one isotropic hemisphere, parallel aligned squares."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from numpy.polynomial.legendre import leggauss

ROOT = Path(__file__).resolve().parents[1]
UPPER, LOWER = 3.6, 10.0  # active side lengths in mm


def factor(gap, order):
    # Integrate over lateral displacement. The number of point pairs with
    # each displacement is the product of the two one-dimensional overlaps.
    nodes, weights = leggauss(order)
    inner, outer = (LOWER-UPPER)/2, (LOWER+UPPER)/2
    points, areas = [], []
    for a,b in ((0,inner),(inner,outer)):
        x = (nodes+1)*(b-a)/2+a
        points.extend(x)
        areas.extend(weights*(b-a)/2*np.minimum(UPPER,outer-x))
    r2 = gap**2 + np.add.outer(np.square(points),np.square(points))
    return 4*np.sum(np.outer(areas,areas) * gap**2/r2**2)/100


def checked_factor(gap):
    if not math.isfinite(gap) or gap <= 0:
        raise ValueError('Gap must be finite and positive')
    g = factor(gap, 32)
    if not math.isclose(factor(gap, 16), g, rel_tol=1e-6):
        raise ValueError('Quadrature did not converge at this gap')
    return g


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gap-mm', type=float, help='Active plane separation for the reference station')
    parser.add_argument('--compare-gap-mm', type=float, help='Second separation with the same alignment and detectors')
    parser.add_argument('--intensity', type=float, help='One sided isotropic intensity per cm² sr s')
    parser.add_argument('--efficiency', type=float, help='Joint selection and retention efficiency for accepted tracks')
    parser.add_argument('--live-fraction', type=float)
    args = parser.parse_args()
    stations = json.loads((ROOT/'Mechanical/Rev 3/Evidence/Results.json').read_text())['tools']['projection']
    gaps = {s['glass_reference_z_mm']-s['lower_active_z_mm'] for s in stations.values()}
    if args.gap_mm is None and len(gaps) != 1:
        parser.error('CAD stations differ. Supply a measured gap for this station.')
    gap = args.gap_mm if args.gap_mm is not None else gaps.pop()
    try:
        g = checked_factor(gap)
        trial = checked_factor(args.compare_gap_mm) if args.compare_gap_mm is not None else None
    except ValueError as error:
        parser.error(str(error))
    exposure = 30*86400*g
    print(f'One station, {gap:.3f} mm gap ({"supplied separation" if args.gap_mm is not None else "CAD glass datum"}): '
          f'{g:.6f} cm² sr; 30 day geometric exposure {exposure:.1f} cm² sr s.')
    if trial is not None:
        print(f'At {args.compare_gap_mm:.3f} mm the acceptance is {trial:.6f} cm² sr '
              f'({100*(trial/g-1):+.2f}% relative to the reference).')
    values = args.intensity,args.efficiency,args.live_fraction
    if any(v is not None for v in values):
        if not all(v is not None and math.isfinite(v) for v in values) or args.intensity<0 or not (0<=args.efficiency<=1 and 0<=args.live_fraction<=1):
            parser.error('Supply intensity >= 0, joint efficiency and live fraction in [0,1] together.')
        print(f'Expected retained pairs under supplied conditions: {exposure * math.prod(values):.1f}.')


if __name__ == '__main__':
    main()
