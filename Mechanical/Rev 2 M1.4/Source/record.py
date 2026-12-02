"""Verify the artifact set and save the CAD, print and fit evidence."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'

def read(name):
    return json.loads((WORK/(name+'.json')).read_text())

def closed_mesh(path):
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None
        model=ET.fromstring(archive.read('3D/3dmodel.model'))
        coords=[tuple(v.get(a) for a in 'xyz') for v in model.findall('.//{*}vertex')]
        assert min(float(v[2]) for v in coords)==0
        ids={v:i for i,v in enumerate(set(coords))}
        edges=Counter()
        for t in model.findall('.//{*}triangle'):
            a,b,c=(ids[coords[int(t.get(k))]] for k in ('v1','v2','v3'))
            assert len({a,b,c})==3,(path,t.attrib)
            for edge in ((a,b),(b,c),(c,a)):
                edges[tuple(sorted(edge))]+=1
        assert edges and set(edges.values())=={2},(path,Counter(edges.values()))
        return len(edges)

def run():
    boards=read('boards')
    built=read('build')
    moves=read('motion')
    reg=read('preservation')
    guide=read('guide_mesh')
    light=read('light')
    slicing=read('slicing')
    assert built['reopened_solids']==595 and not built['overlaps']
    assert built['fixtures']['reopened_solids']==7 and built['fixtures']['step_solids']==2
    assert sum(len(d['operations']) for d in moves.values())==110
    assert not any(op['collision_count'] for d in moves.values() for op in d['operations'])
    assert len(moves['instrument']['result'])==3
    assert reg['matching_unchanged_solids']==566
    assert guide['intersections']==0
    assert light['closed']['external_screen']==[34200,0]
    assert light['open shell control']['external_screen'][1]>0
    assert len(slicing)==3 and all(r['plates']==1 and not r['support_moves'] for r in slicing.values())
    mesh_names=set(built['prints']) | set(built['fixtures']['prints'])
    assert len(mesh_names)==5
    meshes={name:closed_mesh(REV/'Print'/(name+'.3mf')) for name in sorted(mesh_names)}
    for p in (REV/'Source').glob('*.py'):
        ast.parse(p.read_text(),filename=str(p))
    files=[*REV.glob('*.f3d'),*REV.glob('Print/*.3mf'),*REV.glob('Fixtures/*'),*REV.glob('Drawings/*.svg')]
    assert len(files)==12
    folder=REV/'Evidence'
    folder.mkdir(exist_ok=True)
    report={'native_kiCad':boards,'fusion':built,'sweeps':moves,'unchanged_geometry':reg,
            'provider_guide':guide,'optical_screen':light,'bambu':slicing,'closed_mesh_edges':meshes,
            'sha256':{str(p.relative_to(REV)):sha256(p.read_bytes()).hexdigest() for p in sorted(files)}}
    (folder/'Results.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Verified',len(files),'artifacts,',len(mesh_names),'closed print meshes and 110 fit screens.')

if __name__=='__main__': run()
