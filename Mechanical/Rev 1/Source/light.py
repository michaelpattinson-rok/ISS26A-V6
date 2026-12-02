"""Nominal straight line screening against assembled Fusion tessellation."""
import json
from pathlib import Path
from itertools import product
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REV=Path(__file__).resolve().parent.parent
WORK=REV/'.work'
STATIONS=((1,65,-1),(2,65,1),(3,85,-1),(4,85,1))

def scene(meshes):
    vertices=[]
    triangles=[]
    labels=[]
    for name,(points,faces) in meshes.items():
        index=len(vertices)
        vertices.extend(zip(*(iter(points),)*3))
        triangles.extend((index+i,index+j,index+k) for i,j,k in zip(*(iter(faces),)*3))
        labels.extend([name]*(len(faces)//3))
    return BVHTree.FromPolygons(vertices,triangles,all_triangles=True),labels

def obstructed(tree, a, b):
    delta=Vector(b)-Vector(a)
    point,_,face,_=tree.ray_cast(Vector(a),delta.normalized(),delta.length-.001)
    return face

def main():
    mesh={name:data for name,data in json.loads((WORK/'optical_mesh.json').read_text()).items()
          if not name.startswith('Roof specimen')}
    configs={'closed':mesh,
             'tape removed':{n:m for n,m in mesh.items() if 'tape seal' not in n},
             'drawer removed':{n:m for n,m in mesh.items() if 'carrier' not in n.lower()}}
    records=[]
    for state,selection in configs.items():
        tree,labels=scene(selection)
        for station,x,sign in STATIONS:
            yc=sign*10.55
            sources={
                'aperture and top seams':[(x+dx,sign*y,38) for dx,y in product(
                    (-13,-10.15,-10.0,-9.85,-8,-6,-4,-2,0,2,4,6,8,9.85,10,10.15,13),
                    (2.9,3.5,4.4,6,8,10.55,14.3,17.8,18.35,19.4,20.5))],
                'coupon mouth and canopy':[(x+dx,sign*21.7,z) for dx,z in product(
                    (-10,-8.8,-8.63,-8.48,-8.21,-6,0,6,8.21,8.48,8.63,8.8,10),
                    (7.75,8.05,8.25,11.75,11.88,12.18,12.31,13.1,17,22.38,22.67,22.83,26.5,32.7,33.82,35.3))],
                'upper comb and board side':[(x+4.5*sign+dx,sign*2.88,z) for dx,z in product(
                    (-3,-2.54,-2,-1,0,1,2,2.54,3),
                    (31.22,31.42,31.88,32,32.08,32.17,32.26,32.36,33.74,33.8,33.9,34.2))],
                'bottom lead exits':[(x+dx,sign*y,6.3) for dx,y in product(
                    (-9.55,-9.15,-8.8,-8,-6,0,6,8,8.8,9.15,9.55),
                    (4,7,8.05,9.28,10.55,11.82,13.05,14,15.75,18.25))],
                'ends and shutter seam':[(ex,sign*y,z) for ex,y,z in product(
                    (49.8,100.2),(3.3,5,10.55,17,18.55,19.5,20),
                    (4.7,7.4,8.05,10.1,12,18,25,28,32,33.82,34.98))],
                'neighbor in paired tower':[(85 if x==65 else 65,sign*y,z) for y,z in product(
                    (4.5,5,8,10.55,13,16,17.8,18.25),(10.3,10.6,11,14,20,24,26,29.2,31.8,33.67))],
                'opposite tower':[(x+dx,-sign*y,z) for dx,y,z in product(
                    (-7,-4,0,4,7),(4.5,10.55,18),(10.3,12.8,21.5,25,29,32))],
            }
            for sensor,limit,z in (('lower',4.85,10.101),('upper',1.72,26.749)):
                targets=[(x+dx,yc+dy,z) for dx,dy in product((-limit,0,limit),repeat=2)]
                for test,rr in sources.items():
                    clear=[]
                    tested=0
                    for target,source in product(targets,rr):
                        # Lead exit and roof rays approach the optically active face.
                        if (sensor=='lower' and source[2]<=z or
                            sensor=='upper' and source[2]>=z):
                            continue
                        tested+=1
                        if obstructed(tree,source,target) is None:
                            clear.append((source,target))
                    records.append(dict(state=state,station=station,sensor=sensor,source=test,
                                        tested=tested,clear=len(clear),witness=clear[:12]))
    (WORK/'light.json').write_text(json.dumps(records,indent=2))
    for state in configs:
        subset=[r for r in records if r['state']==state]
        print(state,sum(r['tested'] for r in subset),sum(r['clear'] for r in subset))
        print([(r['station'],r['sensor'],r['source'],r['clear']) for r in subset if r['clear']])

if __name__=='__main__':
    main()
