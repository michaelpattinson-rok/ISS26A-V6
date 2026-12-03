"""Exercise tagged rear charge recovery from the native waveform segment."""
import csv
from io import BytesIO, StringIO
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
import numpy as np

FIRMWARE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(FIRMWARE))
from replay import CHANNELS, FRAMES, PRE, RATE, waveform


def main():
    rng = np.random.default_rng(261)
    quiet = rng.integers(-200, 201, size=(256, FRAMES))
    shape = np.zeros(FRAMES, dtype=int)
    shape[32:40] = [800, 700, 500, 300, 200, 100, 50, 25]
    with tempfile.TemporaryDirectory(dir=FIRMWARE) as temp:
        root = Path(temp)
        with (root/'windows').open('wb') as waves, (root/'schedule').open('w') as schedule:
            writer = csv.writer(schedule)
            writer.writerow(('run','event','group'))
            eid = 0
            for role, trials in [('train_quiet',quiet),('train_pulse',quiet + 2*shape),
                                 ('upper', [shape+5000,-shape-5000]),('random',[shape*0])]:
                for trial in trials:
                    eid += 1
                    values = np.zeros((FRAMES,CHANNELS),dtype='<i4')
                    values[:,3] = trial
                    raw = values.view('u1').reshape(FRAMES,CHANNELS,4)[:,:,:3].tobytes()
                    waves.write(waveform(7,eid,eid*100,raw))
                    writer.writerow((7,eid,role))
            writer.writerow((7,eid+1,'upper'))
        out = subprocess.check_output([sys.executable,'-B',str(FIRMWARE/'tagged_charge.py'),
                                      str(root/'schedule'),str(root/'windows'),'--station','2',
                                      '--injection-fc','2'],text=True)
        rows = list(csv.DictReader(StringIO(out)))
        assert len(rows) == 4 and rows[-1]['status'] == 'missing'
        fitted = [float(row['charge_fC']) for row in rows[:3]]
        np.testing.assert_allclose(np.subtract(fitted[:2],fitted[2]),[1,-1],atol=1e-10)
        print('Passed signed calibration, channel selection, offset rejection and missing trial recovery.')


def check_phase_fit():
    # Use the archived nominal shaper and ADC responses. These 0.5 fC traces
    # verify the estimator with known timing. The test noise is synthetic.
    archive = FIRMWARE.parent/'Verification/Electrical/Transient regressions/Traces.zip'
    phases = (.125, .375, .625, .875)
    shapes = np.zeros((len(phases), FRAMES, CHANNELS))
    with zipfile.ZipFile(archive) as files:
        for ch in range(CHANNELS):
            with np.load(BytesIO(files.read(f'interference/corner0-cal{ch}.npz'))) as trace:
                for b, phase in enumerate(phases):
                    times = 30e-6 + (np.arange(FRAMES) - PRE - phase) / RATE
                    volts = np.interp(times, trace['time_s'], trace['differential_change_V'][ch], left=0)
                    shapes[b, :, ch] = volts * (2**23 / 1.2) / .5
    rng = np.random.default_rng(1701)
    with tempfile.TemporaryDirectory(dir=FIRMWARE) as temp:
        root = Path(temp)
        manifest, segment = root/'trials.csv', root/'waves.bin'
        truth = {}
        with segment.open('wb') as waves, manifest.open('w') as schedule:
            writer = csv.writer(schedule)
            writer.writerow(('run', 'event', 'group', 'phase', 'offset_frames', 'frame'))
            eid = 0
            def emit(values, role, phase='', offset=''):
                nonlocal eid
                eid += 1
                # 16 bit ADC mode truncates eight bits of the stored signed codes.
                codes = (np.rint(values / 256).astype('<i4') * 256)
                raw = codes.view('u1').reshape(FRAMES, CHANNELS, 4)[:, :, :3].tobytes()
                waves.write(waveform(17, eid, eid * 100, raw))
                writer.writerow((17, eid, role, phase, offset, eid * 100))
                return eid

            for _ in range(100):
                noise = rng.normal(0, 1200, (FRAMES, CHANNELS))
                emit(noise, 'train_quiet')
                emit(-noise, 'train_quiet')
            for b, phase in enumerate(phases):
                for role, channels in [('train_upper', slice(0, None, 2)), ('train_pulse', slice(1, None, 2))]:
                    values = np.zeros((FRAMES, CHANNELS))
                    values[:, channels] = 2 * shapes[b, :, channels]
                    emit(values + 2048, role, phase)
                    emit(values - 2048, role, phase)
            for b, phase in enumerate(phases):
                for offset in (0, -2):
                    # An upper threshold can fire two full samples after the
                    # external training tag. The lower charge must stay signed.
                    shifted = shapes[b, np.clip(np.arange(FRAMES) - offset, 0, FRAMES - 1)]
                    for q in (-.5, 0., .5):
                        pair = shifted.copy()
                        pair[:, ::2] *= -8
                        pair[:, 1::2] *= q
                        key = emit(pair + 16384, 'upper', 'upper')
                        truth[key] = q, b, offset
                    eq = emit(pair, 'pulser', phase, offset)
                    truth[eq] = .5, b, offset
            blank = emit(np.zeros((FRAMES, CHANNELS)), 'random', 'uniform')
            weak = emit(np.zeros((FRAMES, CHANNELS)), 'upper', 'upper')
            untimed = emit(np.zeros((FRAMES, CHANNELS)), 'lower')
            conflicted = emit(np.zeros((FRAMES, CHANNELS)), 'upper', 'upper')
            waves.write(waveform(17, conflicted, conflicted * 100, b'\x01' + bytes(FRAMES * CHANNELS * 3 - 1)))
            writer.writerow((17, eid + 1, 'upper', 'upper'))
            writer.writerow((17, eid + 2, 'pulser', phases[0], 0, 809))
            waves.write(waveform(17, eid + 2, 810, bytes(FRAMES * CHANNELS * 3)))

        for station in range(1, 5):
            command = [sys.executable, '-B', str(FIRMWARE/'tagged_charge.py'), str(manifest),
                       str(segment), str(segment), '--station', str(station), '--phase-bins', '4',
                       '--frame-offsets', '-2', '0', '--injection-fc', '2']
            output = subprocess.check_output(command, text=True)
            result = {int(r['event']): r for r in csv.DictReader(StringIO(output))}
            for event, (q, b, offset) in truth.items():
                row = result[event]
                assert row['status'] == 'recovered'
                assert int(row['phase_bin']) == b and int(row['offset_frames']) == offset
                assert abs(float(row['charge_fC']) - q) < .015
            assert abs(float(result[blank]['charge_fC'])) < 1e-12
            assert result[blank]['timing_source'] == 'uniform'
            assert float(result[weak]['best_phase_weight']) == 1/8
            assert result[untimed]['status'] == 'untimed'
            assert result[conflicted]['status'] == 'invalid'
            assert result[eid + 1]['status'] == 'missing'
            assert result[eid + 2]['status'] == 'invalid'
        # A damaged calibration bin or an impossible clock fraction must fail
        # before producing any estimates, even if the held out data look good.
        original = manifest.read_text()
        for mutated in (original.replace('train_pulse,0.375', 'train_pulse,1.0', 1),
                        original.replace('train_pulse,0.375', 'train_pulse,0.125')):
            manifest.write_text(mutated)
            bad = subprocess.run(command, capture_output=True, text=True)
            assert bad.returncode and not bad.stdout
    print('Passed four station phase fits, signed charge, whole frame delays, quiet windows, '
          'calibration rejection and conflicting records.')


if __name__ == '__main__':
    main()
    check_phase_fit()
