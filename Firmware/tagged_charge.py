"""Fit signed rear charge from the two detector channels at one V6 station."""
import argparse
import csv
from dataclasses import dataclass
import hashlib
from pathlib import Path
import sys
import zlib
from typing import Optional, Union

import numpy as np

from replay import CHANNELS, FRAMES, QUIET, ENTROPY, decode_wave, scan_card


@dataclass(frozen=True)
class Trial:
    group: str
    phase: Union[int, str]
    offset: Optional[int]
    expected_frame: Optional[int]


def windows(source, key):
    data = np.asarray(source[key], dtype=float)
    if data.ndim != 2 or not data.size or data.shape[1] < 2 or not np.isfinite(data).all():
        raise ValueError(f'{key} must contain finite trials by samples')
    return data


class ChargeFit:
    """One calibrated pulse per phase bin, with an unknown offset in every window."""

    def __init__(self, quiet, pulses, charge, offsets=(0,)):
        if not np.isfinite(charge) or charge == 0:
            raise ValueError('Supply a signed, nonzero training charge')
        if len(quiet) <= quiet.shape[1]:
            raise ValueError('Use more quiet trials than samples per window')
        baseline = quiet.mean(axis=0)
        width = len(baseline)
        start, stop = max(0, max(offsets)), width + min(0, min(offsets))
        if stop - start < 2:
            raise ValueError('Timing offsets leave too few common samples')
        self.interval = slice(start, stop)
        self.baseline = baseline[self.interval]
        response = (pulses - baseline) / charge
        # Use the same observed samples for every possible trigger delay. Each
        # hypothesis uses real calibration samples even at the window boundaries.
        templates = np.concatenate([response[:, start - off:stop - off] for off in offsets])
        covariance = np.cov(quiet[:, self.interval], rowvar=False)
        if np.linalg.cond(covariance) > 1e10:
            raise ValueError('Quiet covariance cannot support this fit')
        # Removing the constant before the solve also handles a large DC offset
        # in the pulse training set. Fit an unconstrained signed amplitude.
        templates -= templates.mean(axis=1, keepdims=True)
        ones = np.ones(stop - start)
        solved = np.linalg.solve(covariance, np.column_stack((ones, templates.T)))
        dc, matched = solved[:, 0], solved[:, 1:]
        matched = matched - np.outer(dc, matched.sum(axis=0) / dc.sum())
        information = np.einsum('ij,ji->i', templates, matched)
        if not np.all(np.isfinite(information) & (information > 0)):
            raise ValueError('Each calibrated phase needs a nonconstant pulse')
        self.weights = matched / information
        self.snr_per_unit = np.sqrt(information)

    def fit(self, traces):
        return (traces[..., self.interval] - self.baseline) @ self.weights


def estimate(training, observation, injection_fc):
    """Original single template interface for aligned trials."""
    quiet = windows(training, 'quiet')
    pulses = windows(training, 'pulses')
    traces = windows(observation, 'windows')
    if pulses.shape[1] != quiet.shape[1] or traces.shape[1] != quiet.shape[1]:
        raise ValueError('Use the same window length for every trial')
    fit = ChargeFit(quiet, pulses.mean(axis=0, keepdims=True), injection_fc)
    return fit.fit(traces)[:, 0]


def phase_bin(value, bins):
    try:
        phase = float(value)
    except (TypeError, ValueError):
        raise ValueError('Supply a measured phase between 0 inclusive and 1 exclusive') from None
    if not 0 <= phase < 1:
        raise ValueError('Measured phase must be between 0 inclusive and 1 exclusive')
    return min(int(phase * bins), bins - 1)


def read_trials(path, bins, offsets):
    trials = {}
    with path.open(newline='') as source:
        reader = csv.DictReader(source)
        required = {'run', 'event', 'group'}
        if bins > 1:
            required.add('phase')
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError(f'Missing schedule columns: {sorted(required - set(reader.fieldnames or ()))}')
        for row in reader:
            if any(row.get(field) is None for field in ('run', 'event', 'group')):
                raise ValueError(f'Incomplete trial at row {reader.line_num}')
            key = int(row['run']), int(row['event'])
            role = row['group'].strip()
            phase = (row.get('phase') or '').strip()
            if key in trials or not role or not all(0 <= n <= 0xffffffff for n in key):
                raise ValueError(f'Invalid or duplicate trial at row {reader.line_num}')
            if bins == 1 or role == 'train_quiet':
                phase = 0
            elif role in ('train_pulse', 'train_upper') or phase not in ('upper', 'uniform', ''):
                phase = phase_bin(phase, bins)
            offset = (row.get('offset_frames') or '').strip()
            if offset and bins > 1:
                offset = int(offset)
                if role in ('train_quiet', 'train_pulse', 'train_upper') and offset != 0:
                    raise ValueError('Align calibration trials to the external tag at frame 32')
                if offset not in offsets:
                    raise ValueError(f'Trial {key} uses an offset outside --frame-offsets')
            else:
                offset = None
            anchor = (row.get('frame') or '').strip()
            expected = int(anchor) if anchor else None
            if expected is not None and not 0 <= expected < 1 << 64:
                raise ValueError(f'Invalid trigger frame at row {reader.line_num}')
            trials[key] = Trial(role, phase, offset, expected)
    return trials


def visit_windows(segments, selected, station, visit):
    """Stream two signed channels. Conflicting copies invalidate the entire event."""
    first_channel = (station - 1) * 2
    fingerprints = {}
    invalid = set()
    for path in segments:
        for kind, run, eid, frame, body in scan_card(path):
            key = run, eid
            if key not in selected or key in invalid or kind not in (QUIET, ENTROPY):
                continue
            expected = selected[key].expected_frame
            if expected is not None and frame != expected:
                invalid.add(key)
                continue
            try:
                raw = decode_wave(kind, body)
            except (ValueError, zlib.error):
                invalid.add(key)
                continue
            signature = frame, hashlib.sha256(raw).digest()
            if key in fingerprints:
                if signature != fingerprints[key]:
                    invalid.add(key)
                continue
            fingerprints[key] = signature
            data = np.frombuffer(raw, dtype=np.uint8).reshape(FRAMES, CHANNELS, 3)
            words = data[:, first_channel:first_channel + 2].astype(np.int32)
            unsigned = words[:, :, 0] + (words[:, :, 1] << 8) + (words[:, :, 2] << 16)
            visit(key, ((unsigned ^ 0x800000) - 0x800000).T)
    return invalid


def pulse_means(calibration, training, role, side, bins):
    by_phase = [[] for _ in range(bins)]
    for key, trial in training.items():
        if trial.group == role:
            by_phase[trial.phase].append(calibration[key][side])
    minimum = 1 if bins == 1 else 2
    for index, subset in enumerate(by_phase):
        if len(subset) < minimum:
            raise ValueError(f'{role} bin {index} needs at least {minimum} separate training trials')
    return np.array([np.mean(records, axis=0) for records in by_phase])


def analyze(trials, segments, station, bins, injection_fc, offsets):
    roles = {'train_quiet', 'train_pulse'}
    if bins > 1:
        roles.add('train_upper')
    training = {key: trial for key, trial in trials.items() if trial.group in roles}
    held = {key: trial for key, trial in trials.items() if trial.group not in roles}
    if not held:
        raise ValueError('No observation trials in the schedule')
    calibration = {}
    bad = visit_windows(segments, training, station, calibration.__setitem__)
    missing = training.keys() - calibration.keys()
    if bad or missing:
        raise ValueError(f'Missing or conflicting calibration event {min(bad | missing)}')
    quiet = [calibration[key] for key, trial in training.items() if trial.group == 'train_quiet']
    if not quiet:
        raise ValueError('Missing train_quiet trials')
    quiet = np.stack(quiet)
    rear = ChargeFit(quiet[:, 1], pulse_means(calibration, training, 'train_pulse', 1, bins), injection_fc, offsets)
    upper = None
    if any(trial.phase == 'upper' for trial in held.values()):
        upper = ChargeFit(quiet[:, 0], pulse_means(calibration, training, 'train_upper', 0, bins), 1, offsets)
    del calibration, quiet

    estimates = {}
    def fit_record(key, pair):
        phase, offset = held[key].phase, held[key].offset
        charges = rear.fit(pair[1])
        start = offsets.index(offset or 0) * bins
        group = slice(start, start + bins)
        if phase == '':
            estimates[key] = ('untimed', '', '', '', '', '', '')
        elif phase == 'uniform':
            estimates[key] = ('recovered', charges[group].mean(), 'uniform', '', offset or 0, '', '')
        elif phase == 'upper':
            # Only the upper detector sets these weights. Weak timing spreads
            # weight over multiple templates, preserving every signed rear trial.
            scores = upper.fit(pair[0]) * upper.snr_per_unit
            subset = slice(None) if offset is None else group
            scores = scores[subset]
            log_scores = 0.5 * scores ** 2
            best = int(np.argmax(log_scores))
            weights = np.exp(log_scores - log_scores[best])
            weights /= weights.sum()
            top = best if offset is None else start + best
            estimates[key] = ('recovered', weights @ charges[subset], 'upper', top % bins,
                              offsets[top // bins], abs(scores[best]), weights[best])
        else:
            estimates[key] = ('recovered', charges[start + phase], 'external', phase, offset or 0, '', '')

    bad = visit_windows(segments, held, station, fit_record)
    for key, trial in held.items():
        result = estimates.get(key, ('missing', '', '', '', '', '', ''))
        if key in bad:
            result = ('invalid', '', '', '', '', '', '')
        yield (*key, trial.group, *(result[:2] if bins == 1 else result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path, help='CSV with independently scheduled run, event and group')
    parser.add_argument('segments', type=Path, nargs='+', help='Recovered motherboard card segments')
    parser.add_argument('--station', type=int, required=True, choices=range(1, 5))
    parser.add_argument('--injection-fc', type=float, required=True, help='Signed rear training charge')
    parser.add_argument('--phase-bins', type=int, default=1, help='Equal subdivisions of the sample interval')
    parser.add_argument('--frame-offsets', type=int, nargs='+', default=[0],
                        help='Calibrated offsets of the pulse relative to its saved trigger, in frames')
    args = parser.parse_args()
    if not 1 <= args.phase_bins <= 128:
        parser.error('Choose 1 through 128 phase bins')
    offsets = tuple(sorted(set(args.frame_offsets)))
    if 0 not in offsets or min(offsets) <= -FRAMES // 2 or max(offsets) >= FRAMES // 2:
        parser.error('Include offset 0 and keep the timing hypotheses inside the selected window')
    if args.phase_bins == 1 and offsets != (0,):
        parser.error('Multiple trigger offsets require phase calibration')
    try:
        trials = read_trials(args.manifest, args.phase_bins, offsets)
        results = analyze(trials, args.segments, args.station, args.phase_bins, args.injection_fc, offsets)
        first = next(results)  # Check both passes before emitting the first CSV row.
    except (OSError, ValueError, np.linalg.LinAlgError) as exc:
        parser.error(str(exc))
    writer = csv.writer(sys.stdout)
    columns = ['run', 'event', 'group', 'status', 'charge_fC']
    if args.phase_bins > 1:
        columns += ['timing_source', 'phase_bin', 'offset_frames', 'upper_match_snr', 'best_phase_weight']
    writer.writerow(columns)
    writer.writerow(first)
    writer.writerows(results)


if __name__ == '__main__':
    main()
