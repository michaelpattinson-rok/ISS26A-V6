"""Independently screen Rev 1 guide travel using the provider's original tube mesh."""
from itertools import product
import json
from pathlib import Path
import struct

from mathutils import Vector
from mathutils.bvhtree import BVHTree

REV=Path(__file__).resolve().parent.parent
WORK=REV/'.work'
TUBE=REV.parent/'MicroLab'/'Enclosure'/'Assembly 1 - EnclosureMetalPrinted.stl'

def tube_tree(sign):
    vertices=[]
    data=TUBE.read_bytes()
    count=struct.unpack_from('<I',data,80)[0]
    triangles=[]
    for nums in struct.iter_unpack('<12fH',data[84:]):
        indices=[]
        for i in (3,6,9):
            x,y,z=[v*1000 for v in nums[i:i+3]]
            indices.append(len(vertices))
            vertices.append((z-4.517,sign*(x+6.212),
                             sign*(y-4.665)+17.033))
        triangles.append(indices)
    assert len(triangles)==count
    return BVHTree.FromPolygons(vertices,triangles,all_triangles=True)

def ray(tree,source,direction,travel):
    spot,_,_,distance=tree.ray_cast(Vector(source),Vector(direction),travel)
    return (tuple(spot),distance) if spot is not None else (None,None)

def choose_pose():
    checks=[]
    for sign in (-1,1):
        tree=tube_tree(sign)
        apertures=[]
        for x,y in product((20,50,85,102),(-21.90,21.90)):
            up=ray(tree,(x,y,-.8),(0,0,1),51)[1]
            down=ray(tree,(x,y,-.8),(0,0,-1),51)[1]
            apertures.append((up,down))
        if all(a is not None and b is not None and 1.85<a+b<1.99 for a,b in apertures):
            checks.append((sign,tree,apertures))
    if len(checks)!=1:
        raise RuntimeError('The STL pose does not uniquely reproduce both registered guide channels')
    return checks[0]

def run():
    sign,tree,grooves=choose_pose()
    mesh=json.loads((WORK/'optical_mesh.json').read_text())
    points={}
    for name,(xyz,triangles) in mesh.items():
        if name.startswith('Roof specimen'):
            continue
        vertices=list(zip(*(iter(xyz),)*3))
        # Include surface centers and edges in large triangles and seam regions.
        cloud=set(vertices)
        for ia,ib,ic in zip(*(iter(triangles),)*3):
            a,b,c=(vertices[i] for i in (ia,ib,ic))
            for u,v,w in ((.5,.5,0),(.5,0,.5),(0,.5,.5),(1/3,1/3,1/3)):
                cloud.add(tuple(round(u*i+v*j+w*k,5) for i,j,k in zip(a,b,c)))
        points[name]=cloud
    points['Full width card gauge including mask']={
        (x,y,z) for x,y,z in product([i/2 for i in range(225)],
                                     (-21.9,-20.8,0,20.8,21.9),(-1.6,-.8,0))}
    points['Eight M2 underside head gauges']={
        (x+dx,y+dy,-3.6) for x,y,dx,dy in product(
            (54,55,95,96),(-10.5,-4.1,4.1,10.5),(-1.9,0,1.9),(-1.9,0,1.9))
        if ((x in (54,96))==(abs(y)==10.5)) and dx*dx+dy*dy<=1.9**2+.001}
    points['Lower solder tails']={(x,y,z) for x,y,z in product(
        (73.2,76.8),(-11.82,-9.28,9.28,11.82),(-2.12,-1.99))}
    minimums={}
    failures=[]
    count=0
    for name,cloud in points.items():
        for p in cloud:
            count+=1
            spot,dist=ray(tree,p,(1,0,0),129-p[0])
            if dist is not None:
                failures.append([name,p,spot,round(dist,5)])
            if p[2]<-.05:
                spot,dist=ray(tree,p,(0,0,-1),55)
                label='card bottom lip' if name.startswith('Full width card') else 'guide floor'
            elif p[2]>.05:
                spot,dist=ray(tree,p,(0,0,1),55)
                label='guide roof'
            else:
                continue
            if dist is not None and (label not in minimums or dist<minimums[label][0]):
                minimums[label]=[dist,name,p,spot]
    result={'source':TUBE.name,'tube_sign':sign,'registered_sample_sections':(20,50,85,102),
            'groove_height_samples_mm':[round(a+b,5) for a,b in grooves],
            'sample_points':count,'full_stroke_ray_axis':'+X','intersections':len(failures),
            'witnesses':failures[:40],'installed_surface_clearance_rays':minimums}
    (WORK/'guide_mesh.json').write_text(json.dumps(result,indent=2))
    print(json.dumps({**result,'witnesses':failures[:3]},indent=2))

if __name__=='__main__':
    run()
