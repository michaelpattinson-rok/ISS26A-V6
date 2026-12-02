"""Deterministic joined-receiver study and an independent RC calibration of the CLI."""
import csv, sys
import numpy as np
from common import *
run=Path(sys.argv[1])
sys.path.insert(0,str(run/'checkpoint/Tools'))
from check_receiver_spice import Spice, receiver, simulate
d=run/'simulation';d.mkdir()
def spice(tag,deck):
    (d/(tag+'.cir')).write_text(deck)
    execute([RT/'spice/bin/ngspice','-n','-b',tag+'.cir'],d/(tag+'.log'),d)
spice('rc','''1 kOhm 1 uF step
V1 in 0 pulse(0 1 0 1n 1n 1 2)
R1 in out 1k
C1 out 0 1u
.tran 10u 5m
.measure tran vt find v(out) at=1m
.end
''')
import re
value=float(re.search(r'vt\s*=\s*([\d.eE+-]+)',(d/'rc.log').read_text())[1])
assert abs(value-(1-np.exp(-1)))<.001
network=receiver(*[run/n/'nets.xml' for n in BOARDS]);base,adc,diodes,drives,cal=network
engine=Spice();rows=[]
for pf in (300,375,450):
    for leak in (0,10,20):
        peaks,baseline,op=simulate(engine,network,1,lower_pf=pf,lower_na=leak)
        rows.append([pf,leak,*peaks[1],op[1]])
        if (pf,leak)==(375,10):
            t=engine.vector('time');p,n=adc[1];v=engine.vector(p)-engine.vector(n)
            np.savetxt(d/'signed-transient.csv',np.column_stack((t,v)),delimiter=',',header='seconds,differential_volts',comments='')
            x=50+700*t/t[-1];vv=(v-v[0])*1000;y=220-160*vv/max(abs(vv))
            pts=' '.join(f'{a:.2f},{b:.2f}' for a,b in zip(x[::4],y[::4]))
            (d/'pulse.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="800" height="310"><rect width="800" height="310" fill="white"/><text x="30" y="30">Motherboard ADC 1 · signed analog differential response · 0.5 fC</text><path d="M50 220H750" stroke="gray"/><polyline points="{pts}" stroke="#176966" fill="none"/><text x="50" y="275">0 to 400 µs · baseline 0 mV · peak {max(vv):.3f} mV before ADC filtering</text></svg>')
with (d/'sweep.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['lower_pF','lower_nA','phase_min_abs_peak_mV','phase_max_abs_peak_mV','first_stage_DC_V']);w.writerows(rows)
# Frequency response and operating point use the same component topology as the transient.
a,k=diodes[1];p,n=adc[1]
for temp in (15,35):
    for gain in (.99,1.01):
        tag=f'ac-{temp}-{gain}'
        lines=[f'V6 CH1 feedback resistance factor {gain}',f'.temp {temp}']
        for line in base:
            fields=line.split()
            if re.fullmatch(r'R[01]_R[0-9]+',fields[0]) and float(fields[-1])==20e6:fields[-1]=str(20e6*gain)
            lines.append(' '.join(fields))
        for i,(an,ca) in enumerate(diodes):
            lines.extend([f'Cd{i} {ca} {an} {375 if i%2 else 24}p',f'Id{i} {ca} {an} {10 if i%2 else 1}n'])
        lines += [f'Vcmd {cal} 0 0',f'Iin {k} {a} AC 1','.control','op',f'print v({drives[1]})','ac dec 20 10 1meg',f'wrdata {tag}.dat v({p},{n})','quit','.endc','.end']
        spice(tag,'\n'.join(lines)+'\n')
        response=np.loadtxt(d/(tag+'.dat'));assert np.isfinite(response).all() and len(response)>=100
# Plot the two feedback tolerance corners at a fixed temperature.
curves=[]
for factor in (.99,1.01):
    data=np.loadtxt(d/f'ac-15-{factor}.dat')
    mag=np.hypot(data[:,1],data[:,2])/1e6
    curves.append((factor,data[:,0],mag))
upper=max(max(curve[2]) for curve in curves)*1.05
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="335" viewBox="0 0 800 335">',
     '<rect width="800" height="335" fill="white"/>',
     '<text x="22" y="24">Motherboard ADC 1 differential transimpedance · 15 °C · MΩ</text>']
for frac in (0,.5,1):
    y=250-190*frac
    svg.append(f'<path d="M65 {y} H740" stroke="#c9d3d2"/><text x="4" y="{y}">{upper*frac:.0f}</text>')
for exponent in range(1,7):
    x=65+(exponent-1)*135
    svg.append(f'<text x="{x-10}" y="275">10^{exponent}</text>')
for (factor,freq,mag),color in zip(curves,['#205a70','#bb601d']):
    points=' '.join(f'{65+135*(np.log10(f)-1):.2f},{250-190*m/upper:.2f}' for f,m in zip(freq,mag))
    svg.append(f'<polyline points="{points}" stroke="{color}" fill="none" stroke-width="2"/>')
svg.append('<text x="65" y="309">Frequency (Hz) · blue 99% Rf · orange 101% Rf · complex data in companion .dat files</text></svg>')
(d/'ac.svg').write_text(''.join(svg))
# Only the ideal reference network's response to a rail change is meaningful here.
with (d/'rail-sweep.csv').open('w') as stream:
    w=csv.writer(stream);w.writerow(['AVDD_V','BIAS_V','CH1_first_stage_V','CH1_differential_baseline_V'])
    for rail,bias in [(3.0,4.75),(3.16,5.0),(3.3,5.25)]:
        rails=[line.rsplit(' ',1)[0]+' '+str(rail if line.startswith('Vrail ') else bias)
               if line.startswith(('Vrail ','Vbias ')) else line for line in base]
        _,diff,dc=simulate(engine,(rails,adc,diodes,drives,cal),None)
        w.writerow([rail,bias,dc[1],diff[1]])
dump(d/'assumptions.json',{'rc_at_1ms_V':value,'injection':'detector cathode to anode, upper 24 pF/1 nA; lower sweep in CSV, 0.5 fC','amplifiers':'linear single pole 50 MHz CSA, 20 MHz shaper','stochastic_seed':None,'noise':'Analytical white noise integration through 2.048 MHz; deterministic, no stochastic trials. See noise.log for positive RMS and phase spread.','sample':'32 kS/s, sinc3 OSR 128, all 128 arrival phases','AC':'complex differential transimpedance ohms vs Hz. Temperature setpoints in deg C do not model uncharacterized thermal leakage or amplifier drift.','rails':'AVDD 3.16 V and BIAS 5 V ideal. Supply rejection, clipping, EMI and radiation unsupported.'})
