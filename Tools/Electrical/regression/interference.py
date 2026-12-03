"""Signed equivalent input charge using local, phase-matched detector calibrations."""
import numpy as np
from pathlib import Path
from bench import (ADC, BASE, DIODES, DRIVES, NAMES, RUN, Spice, sha, detectors, differential, phases, provenance, pulse, sample, save, transient)

engine=Spice()
corners=[(24,375,1,10,1.,2.2),(48,750,20,600,.95,1.95),(24,300,0,0,1.05,2.45)]
rows=[]

def simulate(tag,lines,end_us=440):
    t=transient(engine,tag,lines,end_us,.28)
    waves=[]
    for ch in range(8):
        g,y=sample(t,differential(engine,ch))
        waves.append(y-y[0])
    np.savez_compressed(tag,time_s=g,differential_change_V=np.array(waves))
    return np.array([phases(g,y,.000030,g[-1]) for y in waves])

def deck(corner):
    up,lo,iu,il,rf,cf=corner
    out=[]
    for line in BASE:
        fields=line.split()
        if fields[0].startswith(('R0_R','R1_R')) and float(fields[-1])==20e6:
            fields[-1]=str(20e6*rf)
        # Adjust the actual feedback capacitors only, identified by endpoints.
        if fields[0].startswith(('C0_C','C1_C')) and len(fields)==4 and any(
              drive in fields[1:3] for drive in DRIVES) and float(fields[-1])==2.2e-12:
            fields[-1]=f'{cf}p'
        out.append(' '.join(fields))
    return out+detectors(up,lo,iu,il)

def characterize(tag,lines,cal,corner,mechanism,stimulus,end_us=440):
    response=simulate(tag,lines,end_us)
    equiv=.5*response/np.asarray(cal)
    if mechanism.startswith('single detector'):
        assert np.allclose(equiv[stimulus['channel']],50,rtol=.01)
    if mechanism=='hypothetical detector lead capacitance':
        assert np.allclose(equiv[0],stimulus['fF']*stimulus['edge_V'],rtol=.03)
    if mechanism=='assumed disturbance on shared upright K12':
        assert np.allclose(equiv[0],equiv[2],rtol=.005) and abs(equiv[0]).min()>.1
        assert abs(equiv[4]).max()<.01*abs(equiv[2]).max()
    rows.append({'case':tag,'corner':corner,'mechanism':mechanism,'stimulus':stimulus,
                 'phase_signed_equivalent_fC_min_max':np.column_stack((equiv.min(axis=1),equiv.max(axis=1))).tolist()})

for index,corner in enumerate(corners):
    base=deck(corner);cal=[]
    for ch in range(8):
        resp=simulate(f'corner{index}-cal{ch}',base+[pulse('calibrated',ch,.5,30)])
        assert resp[ch].min()>0 and abs(resp).max(axis=1).argmax()==ch
        cal.append(resp[ch])
    for c in (0,1):
        characterize(f'corner{index}-detector{c}',base+[pulse('active',c,50,30)],cal,corner,
                     'single detector injection; other seven are quiet',{'channel':c,'charge_fC':50})
    for cap in (.05,.30):
        characterize(f'corner{index}-edge{cap}',base+['Vedge edge 0 PULSE(0 3.3 30u 4n 4n 1m 2m)',
                     f'Clead edge {DIODES[0][0]} {cap}f'],cal,corner,'hypothetical detector lead capacitance',{'fF':cap,'edge_V':3.3})
    characterize(f'corner{index}-midpoint',base+[f'Imid 0 {NAMES[0,"VMID"]} PULSE(0 100u 30u 10n 10n 2u 2m)'],
                 cal,corner,'assumed load current into buffered VMID',{'uA':100,'width_us':2})
    characterize(f'corner{index}-cathode',base+[f'Icat 0 {DIODES[0][1]} PULSE(0 10u 30u 10n 10n 2u 2m)'],
                 cal,corner,'assumed disturbance on shared upright K12',{'uA':10,'width_us':2})
    # Move only the local ground end of the shared upper cathode bypass.
    for ohms in (.003,.020):
        local=[]
        for line in base:
            fields=line.split()
            if fields[0]=='C1_C101':
                assert DIODES[0][1] in fields[1:3] and '0' in fields[1:3]
                fields[fields.index('0')]='localreturn'
            local.append(' '.join(fields))
        local += [f'Rret localreturn 0 {ohms}','Idigital 0 localreturn PULSE(0 40m 30u 10n 10n 2u 2m)']
        characterize(f'corner{index}-return{ohms}',local,cal,corner,'assumed shared return at upright C101',{'ohms':ohms,'current_A':.04})
    if index==0:
        # Replay actual computed rail histories at card enable and at a write
        # edge. Only a regulated acquisition window has meaningful ADC units.
        for event,start in [('enable',.038),('write',.046)]:
            for which in ('short_write','overload'):
                z=np.load(RUN/'power'/f'{which}-0.npz')
                ticks=np.r_[0, np.arange(30,740,4)]*1e-6
                lines=[s for s in base if not s.startswith(('Vrail ','Vbias '))]
                for source,node,key in [('Vrail',NAMES[0,'AVDD'],'av_V'),('Vbias',NAMES[0,'BIAS'],'bias_V')]:
                    volts=np.interp(start-.00003+ticks,z['time_s'],z[key])
                    lines.append(f'{source} {node} 0 PWL('+ ' '.join(f'{t:.9g} {v:.11g}' for t,v in zip(ticks,volts))+')')
                characterize(f'rails-{event}-{which}',lines,cal,corner,'averaged rail replay through shared bias and midpoint; ideal amplifier PSRR',
                             {'power_case':which+'-0','event':event,'event_s':start},740)

# Full power-cycle projection for one corner. Preserve analog nodes throughout.
# A disabled or brownout ADC has no interpretable sampled charge.
power_trace=RUN/'power/overload-0.npz'
with np.load(power_trace) as rails:
    ticks=np.arange(0,.105001,10e-6)
    lines=[s for s in deck(corners[0]) if not s.startswith(('Vrail ','Vbias '))]
    for tag,net,key in [('Vrail','AVDD','av_V'),('Vbias','BIAS','bias_V')]:
        volts=np.interp(ticks,rails['time_s'],rails[key])
        # Continuation lines keep the standalone deck readable by ngspice.
        lines.append(f'{tag} {NAMES[0,net]} 0 PWL(')
        for j in range(0,len(ticks),12):
            lines.append('+ '+' '.join(f'{t:.9g} {v:.11g}' for t,v in zip(ticks[j:j+12],volts[j:j+12])))
        lines.append('+ )')
    t=transient(engine,'power-cycle',lines,105000,5)
    av=np.interp(t,rails['time_s'],rails['av_V'])
    buck=np.interp(t,rails['time_s'],rails['buck_V'])
    valid=(av>=3.0)&(buck>=4.5)
    adc_v=np.array([differential(engine,ch) for ch in (0,1)])
    first=np.array([engine.vector(DRIVES[ch]) for ch in (0,1)])
    np.savez_compressed('power-cycle',time_s=t,AVDD_V=av,V5_V=buck,first_stage_V=first,
                        station1_ADC_differential_V=adc_v,rails_in_range=valid)
    cycle={}
    for tag,lo,hi in [('cold',0,.038),('enable',.038,.046),('write_and_latch',.046,.060),('reset_and_restart',.060,.105)]:
        window=(t>=lo)&(t<hi)
        k=window&valid
        cycle[tag]={'has_out_of_range_rails':bool((window&~valid).any()),
                    'CH0_CH1_analog_input_extrema_V_when_rails_in_range':[[v[k].min(),v[k].max()] for v in adc_v] if k.any() else None}

# Fault: fit 2 MOhm in place of 20 MOhm at station 1 upper feedback.
# Its downstream coupling capacitor can hide this fault from a DC ADC check.
def slope(lines,tag):
    readings=[]
    for dark in (1,10):
        net=[tag,*lines,*detectors(upper_na=dark),'.op','.end']
        Path(f'{tag}-{dark}.cir').write_text('\n'.join(net)+'\n')
        engine.run(net)
        readings.append(engine.vector(DRIVES[0])[0])
    return (readings[1]-readings[0])/9e-9

def check_feedback(measured):
    if abs(measured/(-20e6)-1)>.02:raise ValueError('Upper pre-coupling transimpedance outside 2% of 20 MOhm')

correct=slope(BASE,'correct-feedback')
check_feedback(correct)
bad=BASE.copy()
matches=[i for i,s in enumerate(bad) if s.startswith('R1_') and DRIVES[0] in s.split()[1:3] and float(s.split()[-1])==20e6]
assert len(matches)==1
i=matches[0];bad[i]=bad[i].rsplit(' ',1)[0]+' 2meg'
wrong=slope(bad,'fault-feedback')
try:check_feedback(wrong)
except ValueError as exc: rejection=str(exc)
else:raise AssertionError('Feedback fault escaped the normal gate')
save('results.json',dict(provenance(),cases=rows,power_cycle=cycle,power_trace_sha256=sha(power_trace),corner_columns=['upper_pF','lower_pF','upper_nA','lower_nA','Rf_factor','Cf_pF'],
                        fault={'ref':BASE[i].split()[0],'nominal_ohms':correct,'fault_ohms':wrong,'rejection':rejection}))
