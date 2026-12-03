"""Run the reference exposure and matched blank, quiet and warm controls."""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np
from run import HERE, RATE, ROOT, analog, run
from transport import box_interval, scene


def check_geometry(c):
    solids,dies=scene(c)
    for i in range(4):
        upper,lower=dies[2*i:2*i+2]
        origin=(upper.lo+upper.hi)/2
        origin[2]=60.
        direction=np.array([0.,0.,-1.])
        for die in (upper,lower):
            lo,hi=box_interval(origin,direction,die.lo,die.hi)
            np.testing.assert_allclose(hi-lo,c['active_um_upper_lower'][die.channel%2]/1000)
        # Break exact triangle edge symmetry without changing the station.
        origin[:2]+=[.013,.019]
        coupons=[s.material for s in solids if s.material in ('PP','HDPE') and s.intervals(origin,direction)]
        assert coupons==[['PP'],['HDPE'],['HDPE'],[]][i],(i,coupons)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('extended',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    source=args.extended.resolve()
    if json.loads((source/'report.json').read_text())['exit_status']!=0: raise ValueError(source)
    out=args.output.resolve()
    c=json.loads((HERE/'scenario.json').read_text())
    check_geometry(c)
    out.mkdir(parents=True,exist_ok=False)
    quiet=dict(external_field_V_m=0,magnetic_uT=0,buck_fundamental_V=0,write_scale=0)
    cases=dict(reference={},blank=dict(intensity_per_cm2_sr_s=0),quiet=quiet,
               quiet_blank=dict(**quiet,intensity_per_cm2_sr_s=0),warm=dict(temperature_C=55),polymer_guide=dict(guide_material="polymer"))
    for case,source_key in [('electric_only','external_field_V_m'),('magnetic_only','magnetic_uT'),
                            ('buck_only','buck_fundamental_V'),('write_only','write_scale')]:
        cases[case]=dict(quiet,intensity_per_cm2_sr_s=0)
        cases[case][source_key]=c[source_key]
    metrics={}
    with tempfile.TemporaryDirectory(dir=ROOT/'.tools/electrical/tmp') as name:
        work=Path(name)
        model=analog.model(source,work,rates=(RATE,))
        (out/'input_hashes.json').write_text(json.dumps(model['input_sha256'],indent=2)+'\n')
        for case,changes in cases.items():
            config=work/'case.json'
            config.write_text(json.dumps(dict(c,**changes)))
            result=run(config,out/case,work)
            if case in ('reference','blank','quiet','quiet_blank'): assert result['capture']['stop']==int(RATE*c['seconds'])
            metrics[case]=dict(primaries=result['primaries'],frames=result['capture']['stop'],stop_reason=result['capture']['stop_reason'],
                               recovered_windows=result['verified_windows'],clipped=result['adc_clipped_samples'],
                               channels=result['channels'],threshold_events=result['recovered']['crossings'])
    for case in ('quiet','warm'):
        assert (out/'reference/truth.csv').read_bytes()==(out/case/'truth.csv').read_bytes()
    for case in ('blank','quiet_blank'):
        assert metrics[case]['primaries']==0
    (out/'controls.json').write_text(json.dumps(metrics,indent=2)+'\n')

if __name__=='__main__': main()
