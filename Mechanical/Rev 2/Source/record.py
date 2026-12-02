"""Preserve the evidence from a completed Rev 2 build and fit run."""
from hashlib import sha256
import json
from pathlib import Path

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'

def load(name):
    return json.loads((WORK/(name+'.json')).read_text())

def run():
    fusion=load('fusion')
    motions=load('motions')
    guides=load('guide_mesh')
    optics=load('light')
    towers=load('slicer')
    inserts=load('inserts')
    assert fusion['reopened_solids']==595 and not fusion['interferences']
    assert len(fusion['prints'])==33 and len(motions)==42
    assert not any(item['collision_count'] for item in motions)
    assert guides['intersections']==0
    assert optics['closed']['external_screen']==[34200,0]
    assert optics['open shell control']['external_screen'][1]>0
    assert all(row[1:]==[9,9] for row in optics['closed']['internal_axial_without_sample_material'])
    assert len(towers)==2 and all(not item['support_moves'] for item in towers.values())
    assert inserts['plates']==1 and len(inserts['extrusion_moves_by_part'])==12
    files=[*REV.glob('*.f3d'), *REV.glob('*.3mf'), *REV.glob('Print/*.3mf'),
           *REV.glob('Coupons/*.step')]
    result={'digital_fusion':fusion,'motions':motions,'provider_mesh':guides,
            'optical_screen':optics,'tower_plate':towers,'frames_and_keepers_plate':inserts,
            'deliverable_sha256':{str(item.relative_to(REV)):sha256(item.read_bytes()).hexdigest()
                                  for item in sorted(files)}}
    folder=REV/'Evidence'
    folder.mkdir(exist_ok=True)
    (folder/'Results.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    run()
