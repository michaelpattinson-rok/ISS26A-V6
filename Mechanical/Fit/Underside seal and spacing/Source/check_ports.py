"""Trace upward from the lower wire exit into the split and the ceramic lead pocket."""
from itertools import product
from pathlib import Path
import json
import sys
import zipfile
import xml.etree.ElementTree as ET

FIT=Path(__file__).resolve().parents[1]
REV=FIT.parents[1]/'Rev 3'
sys.dont_write_bytecode=True
sys.path.insert(0,str(REV.parent/'Rev 1'/'Source'))
from light import scene, obstructed
import guide_mesh


def released_mesh(name,bounds):
    with zipfile.ZipFile(REV/'Print'/(name+'.3mf')) as z:
        root=ET.fromstring(z.read('3D/3dmodel.model'))
    vertices=[float(v.get(axis))+bounds[0][i] for v in root.findall('.//{*}vertex') for i,axis in enumerate('xyz')]
    faces=[int(t.get(k)) for t in root.findall('.//{*}triangle') for k in ('v1','v2','v3')]
    return vertices,faces


def shift_x(mesh,dx):
    coords,tri=mesh
    return [a+dx if i%3==0 else a for i,a in enumerate(coords)],tri


def guide_stroke():
    sign, tree, grooves = guide_mesh.choose_pose()
    meshes=json.loads((FIT/'.work/changed meshes.json').read_text())
    result={}
    for name,(xyz,ids) in meshes.items():
        vertices=list(zip(*(iter(xyz),)*3))
        points=set(vertices)
        for i,j,k in zip(*(iter(ids),)*3):
            a,b,c=vertices[i],vertices[j],vertices[k]
            for wa,wb,wc in ((.5,.5,0),(.5,0,.5),(0,.5,.5),(1/3,1/3,1/3)):
                points.add(tuple(round(wa*p+wb*q+wc*r,5) for p,q,r in zip(a,b,c)))
        hits=sum(guide_mesh.ray(tree,p,(1,0,0),129-p[0])[0] is not None for p in points)
        result[name]={'surface_points':len(points),'hits':hits}
    out={'registered_tube':guide_mesh.TUBE.name,'pose':sign,'sections_x_mm':[20,50,85,102],
         'guide_heights_mm':[round(a+b,5) for a,b in grooves],'end_plane_x_mm':129,'parts':result}
    (FIT/'.work/guide.json').write_text(json.dumps(out,indent=1))
    assert len(meshes)==18 and not any(r['hits'] for r in result.values()),result


def trace_ports(trial,release):
    """Compare both exits in the same registered coordinates and return all witnesses."""
    rows=[]
    for st,x,side,travel in ((1,65,-1,1),(2,65,1,1),(3,85,-1,-1),(4,85,1,-1)):
        cy=side*10.55
        frame=f'{st} Sensor frame'
        cap=f'{st} Lower wire cap'
        p=f'{st} Detector packages and conductors / '
        jackets={n:v for n,v in trial.items() if n.startswith(p) and n.endswith(' jacket')}
        def world(u,v,z):return (x+travel*u,cy+v,z)
        # All origins are above the PCB but below the added lower shelf. Include
        # oblique illumination from outside both slot ends and both wire mouths.
        starts=[world(u,v,1.00) for u,v in product((5.50,6.40,7.10,7.65,8.05,8.42,8.80,9.06,9.12,9.18,9.61,10.15,11.00),
                                                      (-5,-4,-3.2,-2.8,-2.5,-2.2,-1.8,-1,0,1,1.8,2.2,2.5,2.8,3.2,4,5))]
        targets={'split lands':[], 'split at wire mouths':[], 'ceramic lead pocket':[]}
        for u,v in product((9.08,9.13,9.18),(-3.36,-2.9,-2.65,-2.45,-2.2,-2.0,-1.5,-.75,0,.75,1.5,2.0,2.2,2.45,2.65,2.9,3.36)):
            key='split at wire mouths' if abs(abs(v)-2.5)<=.55 else 'split lands'
            targets[key].append(world(u,v,8.04))
        for u,v,z in product((7.45,7.70,7.95),(-2.86,-2.5,-2.14,2.14,2.5,2.86),(8.95,9.25,9.55)):
            targets['ceramic lead pocket'].append(world(u,v,z))
        old={n:released_mesh(n,release[n]['bounds_mm']) for n in (frame,cap)}
        for version,geometry in [('release',old),('trial',{n:trial[n] for n in (frame,cap)})]:
            for condition,slide,wires in [('seated',0,True),('offset 0.20',.20,True),('no cap',None,True),('open bores',0,False),('frame and cap removed',None,True)]:
                bodies={frame:geometry[frame],p+'ceramic':trial[p+'FDS1010 ceramic package']}
                if condition=='frame and cap removed':del bodies[frame]
                if wires:bodies.update(jackets)
                if slide is not None:bodies[cap]=shift_x(geometry[cap],travel*slide)
                tree,_=scene(bodies)
                for witness,ends in targets.items():
                    hits=0
                    example=None
                    for start,end in product(starts,ends):
                        if obstructed(tree,start,end) is None:
                            hits+=1
                            if example is None:example=[start,end]
                    rows.append(dict(station=st,version=version,cap=condition,witness=witness,
                                     tested=len(starts)*len(ends),clear=hits,first_clear=example))
    for station in range(1,5):
        def select(version,cap,witness):
            return next(r for r in rows if (r['station'],r['version'],r['cap'],r['witness'])==(station,version,cap,witness))
        assert select('release','offset 0.20','split lands')['clear']>0
        assert select('trial','frame and cap removed','ceramic lead pocket')['clear']>0
        assert select('trial','seated','split lands')['clear']==0
        assert select('trial','offset 0.20','split lands')['clear']==0
        assert select('trial','seated','ceramic lead pocket')['clear']==0
    return rows


def run():
    trial=json.loads((FIT/'.work/port meshes.json').read_text())
    release=json.loads((REV/'Evidence/Results.json').read_text())['opened']['instrument']
    rows=trace_ports(trial,release)
    (FIT/'.work/port rays.json').write_text(json.dumps(rows,indent=1))
    for row in rows:
        if row['station']==1:print(row['version'],row['cap'],row['witness'],row['clear'],row['tested'])
    guide_stroke()

if __name__=='__main__':run()
