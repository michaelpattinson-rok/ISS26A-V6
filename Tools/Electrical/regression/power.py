"""Averaged power tree. Trip and restart arise from the simulated input current."""
import itertools
import xml.etree.ElementTree as ET
import numpy as np
from pathlib import Path
import json
from bench import (HERE, XML, Spice, provenance, save, transient, value)

cfg=json.loads((HERE/'power_cases.json').read_text())
trees=[ET.parse(p) for p in XML]
parts={p.get('ref'):p.findtext('value') for p in trees[0].findall('components/comp')}
pins=[{(p.get('ref'),p.get('pin')):n.get('name') for n in t.findall('nets/net') for p in n.findall('node')} for t in trees]
for ref,model in [('U40','TPS26601'),('U42','LMR51610'),('U43','TPS7A8101'),('U44','TPS7A8101')]:
    assert parts[ref].startswith(model)
for ref,p,net in [('U40','8','/FUSED_12V'),('U40','23','/PROTECTED'),('U42','5','/PROTECTED'),('U42','6','/SW'),('L1','2','/V5'),('U43','7','/V5'),('U44','7','/V5'),('U43','1','AVDD'),('U44','1','SD_3V3'),('R409','2','BIAS')]:
    assert pins[0][ref,p]==net,(ref,p,net)
assert 'unconnected' in pins[0]['U40','13']
def val(ref):return value(parts[ref].removesuffix('H'))
def divider(top,bottom):return .8*(1+val(top)/val(bottom))
v5,av,sd=divider('R407','R408'),divider('R410','R411'),divider('R412','R413')
rails={'/FUSED_12V':'fused','/PROTECTED':'prot','/V5':'buck','AVDD':'av','SD_3V3':'sd','BIAS':'bias'}
caps={name:0. for name in rails.values()}
for board,(tree,term) in enumerate(zip(trees,pins)):
    for c in tree.findall('components/comp'):
        ref=c.get('ref')
        if not ref.startswith('C'):continue
        nets={term.get((ref,'1')),term.get((ref,'2'))}
        if 'GND' not in nets:continue
        for net,node in rails.items():
            # Upright AVDD is joined through contact 9.
            if net in nets:caps[node]+=value(c.findtext('value'))
assert all(cap>0 for cap in caps.values())
def settled(t,v,target,begin,end):
    indices=np.flatnonzero((t>=begin)&(t<=end))
    bad=indices[np.abs(v[indices]-target)>.02*target]
    if len(bad) and bad[-1]==indices[-1]:return None
    return float(1e3*(t[bad[-1]+1]-begin)) if len(bad) else 0.

def run_case(name,rs,frac,offset,load,width_ms):
    # F1 cold R only. Reset 60..63 ms with the card request held high.
    threshold=12000/val('R404')+offset
    stage_current=12000/val('R404')
    slew=1.13e3*100e-9/val('C401')
    host=cfg['host_V']
    lines=['.options method=gear maxord=2 reltol=1e-4',f'Vhost src 0 PWL(0 0 1m {host})',f'Rhost src host {rs}', 'Rfuse host fused .5765',
           'Venable request12 0 PWL(0 0 2m 0 2.01m 1 60m 1 60.01m 0 63m 0 63.01m 1)',
           f'.model UV SW(Ron=1 Roff=1e12 Vt={1.145*(1+val("R400")/val("R401"))} Vh={.045*(1+val("R400")/val("R401"))})',
           f'.model OV SW(Ron=1 Roff=1e12 Vt={-1.145*(1+val("R402")/val("R403"))} Vh={.045*(1+val("R402")/val("R403"))})',
           'Suv request12 validuv fused 0 UV','Sov validuv en 0 fused OV','Ren en 0 100k','Ruv validuv 0 100k',
           'Boverhead fused 0 I=.0005*min(1,max(0,v(fused)))',
           'Vrequest req 0 PWL(0 0 38m 0 38.01m 1)',
           f'Vevent event 0 PULSE(0 1 46m 5u 5u {width_ms}m 1)',
           'Cgate gate 0 1','Bgate 0 gate I=v(en)>.5 ? min(max((v(fused)-v(gate))*1e5,0),%g) : -v(gate)*1e4'%slew,
           'Csense timer 0 1','Rtimer timer 0 1G',
           f'Btimer 0 timer I=(i(Vpass)>{threshold} && v(en)>.5 && v(gate)>.95*v(fused)) ? 1000 : -v(timer)*1e5',
           'Clatch latch 0 1','Rlatch latch 0 1G',
           f'Blatch 0 latch I=v(en)<.5 ? -v(latch)*1e5 : ((v(timer)>{cfg["timeout_ms"]} || v(latch)>.5) ? (1-v(latch))*2e6 : 0)',
           'Vpass fused sense 0',
           f'Bpass sense prot I=(v(en)>.5 && v(latch)<.5) ? min(max((min(v(sense),v(gate))-v(prot))/.15,0),v(gate)<.95*v(fused) ? {stage_current} : .465) : 0',
           'Rprot prot 0 20k',
           # Forced PWM buck envelope. The control current tracks output error
           # behind a specified lag; input demand follows delivered power.
           f'Btarget goal 0 V=min({v5},max(0,v(prot)-.4))*min(1,max(0,(v(prot)-4)/.5))',
           'Csoft soft 0 1',f'Bsoft 0 soft I=min({v5}/2.3m,(v(goal)-v(soft))*1e5)',
           'Bdrive cmd 0 V=min(1,max(0,(v(soft)-v(buck))*8))',
           'Rbw cmd control 1k','Cbw control 0 1n',
           'Bpwm pwm 0 V=min(max(v(prot),0),max(0,v(buck)+.19*i(Vbuck)+4*(v(control)-i(Vbuck))))',
           f'Lbuck pwm winding {val("L1")}', 'Rdcr winding monitor .19', 'Vbuck monitor buck 0',
           f'Bdraw prot 0 I=max(0,i(Vbuck)*v(pwm))/({cfg["efficiency"]}*max(3.8,v(prot)))',
           'Rb buck 0 10k',f'Rbias buck bias {val("R409")}', 'Rbiasload bias 0 10meg',
           'Cready ready 0 1','Bready 0 ready I=(v(av)>2.82 && v(en)>.5) ? min(1000,max(0,(30-v(ready))*1e4)) : -v(ready)*1e5',
           'Bcardon on 0 V=(v(req)>.5 && v(ready)>18 && v(en)>.5) ? 1 : 0']
    for node,target,enable,load_a in [('av',av,'1',cfg['acquisition_A']),('sd',sd,'v(on)',cfg['card_idle_A'])]:
        lines+= [f'Bset{node} g{node} 0 V=min({target},max(v(buck)-.25,0))*{enable}',
                 f'Rnr{node} g{node} r{node} 1k',f'Cnr{node} r{node} 0 .87u',
                 f'Berr{node} e{node} 0 V=min(1,max(0,40*(min(v(r{node}),v(buck)-.25)-v({node}))))',
                 f'Rloop{node} e{node} c{node} 1k',f'Cloop{node} c{node} 0 2n',
                 f'Bldo{node} buck {node} I=max(0,v(c{node}))*min(1,max(v(buck)-v({node}),0)*20)',
                 f'Bload{node} {node} 0 I=min(1,max(0,v({node})/{target}))*({load_a}'+(f'+{load-load_a}*v(event)' if node=='sd' else '')+')']
    lines+= [f'Rbleed sd 0 {val("R415")}']+[f'C{node} {node} 0 {c*frac}' for node,c in caps.items()]
    e=engine
    t=transient(e,name,lines,105000,10)
    sig={k:e.vector(k) for k in ('host','fused','prot','buck','av','sd','bias','latch','timer','vhost#branch')}
    i=-sig.pop('vhost#branch')
    np.savez_compressed(name,time_s=t,input_A=i,**{k+'_V':v for k,v in sig.items()})
    mask=(t>=.046)&(t<.059)
    latched=np.flatnonzero(mask&(sig['latch']>.5))
    assert max(sig['latch'][t<.045])<.5 and sig['sd'][(t>.044)&(t<.045)].min()>3.15
    assert sig['latch'][-1]<.1 and sig['av'][-1]>.98*av and sig['sd'][-1]>.98*sd
    if len(latched):
        assert sig['latch'][(t>.056) & (t<.059)].min()>.9, 'overload must remain latched until reset'
    events={}
    for key,lo,hi in [('cold',0,.0379),('card_enable',.038,.0459),('write',.046,.0599),('loaded_restart',.063,.105)]:
        m=(t>=lo)&(t<hi)
        events[key]={'peak_input_A':i[m].max(),'rail_min_V':{n:sig[n][m].min() for n in ('host','prot','buck','av','sd','bias')},
                     'AVDD_settle_2pct_ms':settled(t,sig['av'],av,lo,hi),'SD_settle_2pct_ms':settled(t,sig['sd'],sd,lo,hi),
                     'V5_settle_2pct_ms':settled(t,sig['buck'],v5,lo,hi)}
    return dict(name=name,host_ohm=rs,effective_fraction=frac,trip_A=threshold,write_A=load,duration_ms=width_ms,
                trip_delay_ms=float((t[latched[0]]-.046)*1000) if len(latched) else None,events=events)

engine=Spice()
rows=[]
for idx,(rs,f,off) in enumerate(itertools.product(cfg['host_ohms'],cfg['effective_cap_fraction'],cfg['breaker_equation_offsets_A'])):
    for label,amps,duration in [('short_write',cfg['card_write_A'],.5),('overload',cfg['overload_A'],9)]:
        row=run_case(f'{label}-{idx}',rs,f,off,amps,duration)
        assert (row['trip_delay_ms'] is not None)==(label=='overload'),row
        rows.append(row)
save('results.json',dict(provenance(),config=cfg,nominal_caps_F=caps,cases=rows))
