"""Common staged netlist, adaptive time vectors and signed ADC processing."""
import hashlib
import json
import os
from pathlib import Path
import sys
import numpy as np

RUN = Path(sys.argv[1]).resolve()
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(RUN/'checkpoint/Tools'))
from check_receiver_spice import Spice, receiver, value

XML = [RUN/name/'nets.xml' for name in ('Motherboard', 'Daughterboard')]
NAMES = {}
BASE, ADC, DIODES, DRIVES, CAL = receiver(*XML, node_map=NAMES)
RATE, OSR = 32000, 128
DT = 1 / (RATE * OSR)
BOX = np.ones(OSR) / OSR
SINC = np.convolve(np.convolve(BOX, BOX), BOX)
OPTIONS = '.options reltol=2e-5 abstol=1e-14 vntol=1e-9 chgtol=1e-17'

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def save(name, data):
    Path(name).write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')

def detectors(upper_pf=24, lower_pf=375, upper_na=1, lower_na=10):
    lines = [f'Vcommand {CAL} 0 0']
    for i,(a,k) in enumerate(DIODES):
        cap, dark = (lower_pf,lower_na) if i%2 else (upper_pf,upper_na)
        lines.extend([f'Cd{i} {k} {a} {cap}p', f'Id{i} {k} {a} {dark}n'])
    return lines

def pulse(name, ch, charge_fc, start_us):
    a,k=DIODES[ch]
    return f'I{name} {k} {a} PULSE(0 {charge_fc*10:g}n {start_us:g}u 10n 10n 90n 1)'

def transient(engine, name, lines, stop_us, step_us):
    deck=[name,OPTIONS,*lines,f'.tran {step_us}u {stop_us}u 0 {step_us}u','.end']
    Path(name+'.cir').write_text('\n'.join(deck)+'\n')
    engine.run(deck)
    t=engine.vector('time')
    if t[-1]<stop_us*1e-6*(1-1e-7):
        raise RuntimeError(f'{name} ended at {t[-1]} s')
    return t

def sample(t, analog):
    grid=np.arange(0, t[-1], DT)
    v=np.interp(grid,t,analog)
    # Extend the operating point through the filter's prehistory.
    return grid,v[0]+np.convolve(v-v[0],SINC)[:len(v)]

def phases(grid, volts, begin, end):
    """Signed largest excursion in each arrival phase within an absolute time window."""
    indices=np.flatnonzero((grid>=begin)&(grid<end))
    local=volts[indices]
    phase=indices%OSR
    return np.array([wave[np.argmax(abs(wave))] for i in range(OSR)
                     for wave in [local[phase==i]]])

def differential(engine,ch):
    p,n=ADC[ch]
    return engine.vector(p)-engine.vector(n)

def provenance():
    return {'netlist_sha256':{p.parent.name:sha(p) for p in XML},
            'libngspice_sha256':sha(os.environ['NGSPICE_LIBRARY']),
            'adc':'signed differential volts; ideal sinc3 OSR 128 at 32 kS/s; no ADC quantization or clipping'}
