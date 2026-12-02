"""Reconcile the native PCB footprints, their imported Fusion occurrences and the 18 solder lands."""
from collections import defaultdict
from math import dist
from pathlib import Path
import json
import re

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
def data(name): return json.loads((WORK/(name+'.json')).read_text())

def run():
    routed=data('footprints')
    result={}
    for board,front_count in (('Motherboard',221),('Daughterboard',29)):
        mb=board=='Motherboard'
        axis=1 if mb else 2
        placed=data('boards')[board]['factory']
        assert len(placed)==len(set(placed))==front_count
        groups=defaultdict(list)
        surfaces=defaultdict(set)
        for path,name,solid,(lo,hi) in data(board+' bodies'):
            sections=path.split('+')
            if len(sections)>=4:
                groups[path].append((lo,hi))
            else:
                face=(lo[2]+hi[2])/2 if mb else -(lo[1]+hi[1])/2
                middle=-.8 if mb else -.045
                for kind in ('silkscreen','soldermask','_pad'):
                    if kind in path.lower(): surfaces[kind].add('front' if face>middle else 'back')
        assert set(surfaces)=={'silkscreen','soldermask','_pad'} and all(v=={'front','back'} for v in surfaces.values()),surfaces
        models={}
        for path,points in groups.items():
            lo=[min(a[i] for a,b in points) for i in range(3)]
            hi=[max(b[i] for a,b in points) for i in range(3)]
            basename=path.split('+')[-1].rsplit(':',1)[0]
            models[path]=(re.sub(r' \(\d+\)$','',basename),[(lo[i]+hi[i])/2 for i in (0,axis)])
        missing=set(re.findall(r'Could not add 3D model for (\w+)\.',(WORK/(board+'.log')).read_text()))
        envelopes=missing|({'RT1','RT2','U41','Y1'} if mb else set())
        assignments={}
        used=set()
        for ref in placed+(['J1','J4','L1','U41'] if mb else []):
            fp=routed[board][ref]
            resource=[Path(v).stem for v in fp['models']]
            row={'side':fp['side'],'location_mm':fp['at']}
            if ref in missing or (mb and ref in ('U41','Y1')):
                row['geometry']='courtyard clearance envelope'
            elif mb and ref=='J1':
                row['geometry']='registered keyed provider plug'
            else:
                candidates=[(dist(fp['at'],center),path) for path,(stem,center) in models.items() if stem in resource]
                assert candidates,(board,ref,resource)
                delta,path=min(candidates)
                assert path not in used and delta<=1.25,(board,ref,delta,path)
                used.add(path)
                row.update(geometry='populated KiCad STEP',model=models[path][0],fusion_path=path,center_offset_mm=round(delta,4))
                if ref in envelopes:row['additional_clearance_envelope']=True
            assignments[ref]=row
        assert len(used)==len(models),(board,len(used),len(models),set(models)-used)
        holes={}
        for ref,fp in routed[board].items():
            if not re.fullmatch('H[1-8]' if mb else 'M[1-4]',ref):continue
            hole,=fp['unplated_drills']
            is_slot=ref=='M4'
            assert hole['mm']==([2.2,1.6] if is_slot else [1.6,1.6])
            assert hole['shape']==('slot' if is_slot else 'round') and (not is_slot or hole['angle_degrees']%180==0)
            holes[ref]=hole
        assert len(holes)==(8 if mb else 4)
        result[board]={'factory_count':len(placed),'factory_step_models':sum(assignments[r]['geometry']=='populated KiCad STEP' for r in placed),
            'factory_clearance_only':[r for r in placed if assignments[r]['geometry']=='courtyard clearance envelope'],
            'factory_by_face':{side:sum(assignments[r]['side']==side for r in placed) for side in ('front','back')},
            'packages':assignments,'courtyard_envelopes':sorted(envelopes),'nonplated_mounts':holes,
            'artwork_faces':{key:sorted(vals) for key,vals in surfaces.items()},
            'hand_fitted_detectors':{('D1'+str(i) if mb else 'D'+str(i)+'1'):('FDS1010' if mb else 'FDS100') for i in range(1,5)}}
    m=routed['Motherboard']['J2']['pads']
    u=routed['Daughterboard']['J1']['pads']
    joint=[]
    for i in range(1,19):
        a,b=m[str(i)],u[str(i)]
        assert abs(a['at'][0]-b['at'][0])<.00001 and a['net'].lstrip('/')==b['net'].lstrip('/')
        joint.append({'pin':i,'x_mm':a['at'][0],'motherboard_y_mm':a['at'][1],'daughterboard_z_mm':b['at'][1],'net':b['net'].lstrip('/')})
    result['interboard_contacts']=joint
    (WORK/'board_coverage.json').write_text(json.dumps(result,indent=1))
    print([(n,r['factory_count'],r['factory_step_models'],r['factory_clearance_only']) for n,r in result.items() if isinstance(r,dict)])
if __name__=='__main__': run()
