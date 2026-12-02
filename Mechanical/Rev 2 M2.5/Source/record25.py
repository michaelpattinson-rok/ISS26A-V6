"""Check all M2.5 release artifacts and keep the digital evidence."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path.insert(0,str(REV.parent/'Rev 2 M1.4'/'Source'))
from record import closed_mesh

def read(name):
    return json.loads((WORK/(name+'.json')).read_text())

def run():
    build=read('build')
    fits=read('motion')
    guide=read('guide_mesh')
    light=read('light')
    slices=read('slicing')
    assert build['reopened_solids']==587
    assert build['fixture']['reopened_solids']==11 and build['fixture']['step_solids']==2
    assert not build['installed_overlaps']
    operations=[r for seq in fits.values() for r in seq['motion']]
    assert len(operations)==124 and not any(r['collision_count'] for r in operations)
    hooks=fits['instrument']['hook_capture_checks']
    assert len(hooks)==4 and all(r[2]>.008 for r in hooks)
    schedule=[r for seq in fits.values() for r in seq['schedule']]
    assert len(schedule)==14 and all(r[1] in (6,8,10) and r[-1]>=.40 for r in schedule)
    assert guide['intersections']==0
    assert light['closed']['external_screen']==[45648,0]
    assert light['open shell control']['external_screen'][1]>0
    assert len(slices)==4 and all(r['plates']==1 for r in slices.values())
    assert sum(r['support_moves']>0 for r in slices.values())==1
    names=set(build['prints']) | set(build['fixture']['prints'])
    assert len(names)==17
    meshes={name:closed_mesh(REV/'Print'/(name+'.3mf')) for name in sorted(names)}
    for p in (REV/'Source').glob('*.py'):
        ast.parse(p.read_text(),filename=str(p))
    files=[*REV.glob('*.f3d'),*REV.glob('Print/*.3mf'),*REV.glob('Fixtures/*'),*REV.glob('Drawings/*.svg')]
    assert len(files)==25
    report={'fusion':build,'fits':fits,'provider_guide':guide,'direct_light_screen':light,
            'slicer':slices,'closed_mesh_edges':meshes,
            'sha256':{str(p.relative_to(REV)):sha256(p.read_bytes()).hexdigest() for p in sorted(files)}}
    folder=REV/'Evidence'
    folder.mkdir(exist_ok=True)
    (folder/'Results.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Verified 25 artifacts, 17 closed print meshes and',len(operations),'fit operations.')

if __name__=='__main__': run()
