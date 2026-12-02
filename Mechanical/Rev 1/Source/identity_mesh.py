"""Measure station relief and tape seating from the exported native geometry."""
from itertools import product
import json
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree

REV=Path(__file__).resolve().parent.parent
WORK=REV/'.work'

def combined(parts):
    coords=[]
    faces=[]
    for xyz,tri in parts:
        n=len(coords)
        coords.extend(zip(*(iter(xyz),)*3))
        faces.extend(tuple(n+i for i in tri[j:j+3]) for j in range(0,len(tri),3))
    return BVHTree.FromPolygons(coords,faces,all_triangles=True)

def surface(tree, point, direction, limit):
    hit,_,_,travel=tree.ray_cast(Vector(point),Vector(direction),limit)
    return hit,travel

def sweep_face(tree,x,s,z,a,tower):
    fields=[]
    n=140
    for j in range(74):
        row=[]
        w=1.49-j*.04
        for i in range(n):
            u=-2.79+i*.04
            p=(x-s*u,s*(a+.9),z+w)
            hit,dist=surface(tree,p,(0,-s,0),1.7)
            row.append(round(max(.9-dist,0),4) if hit is not None else 0)
        fields.append(row)
    witnesses=[]
    for u,w in ((.57,.68),(1.89,.68),(.57,-.68),(1.89,-.68)):
        hit,dist=surface(tree,(x-s*u,s*(a+.8),z+w),(0,-s,0),1.55)
        assert hit is not None
        depth=max(0,.8-dist)
        row={'relief_mm':round(depth,4)}
        if tower:
            p=tuple(hit+Vector((0,-s*.018,0)))
            _,wall=surface(tree,p,(0,-s,0),2.35)
            row['wall_mm']=round(.018+wall,4) if wall is not None else None
        witnesses.append(row)
    return fields,witnesses

def tape_seat(parts, tape, coords, vec, face_coordinate):
    tape_mesh=combined([tape])
    combo=combined(parts)
    count=0
    usable=0
    supported=0
    gaps=[]
    axis=next(i for i,v in enumerate(vec) if v)
    for p in coords:
        count+=1
        tape_hit,_=surface(tape_mesh,tuple(v-.30*d for v,d in zip(p,vec)),vec,.4)
        if tape_hit is None:
            continue
        usable+=1
        comb_hit,gap=surface(combo,p,vec,.60)
        if comb_hit is None or abs(comb_hit[axis]-face_coordinate)>.004:
            continue
        supported+=1
        gaps.append(gap)
    assert supported/max(usable,1)>.82,(supported,usable)
    return {'sample_grid_points':count,'tape_points':usable,'coplanar_support_points':supported,
            'coplanar_fraction':round(supported/usable,4),
            'tape_model_gap_mm':round(sum(gaps)/len(gaps),4),'support_plane_mm':face_coordinate}

def run():
    mesh=json.loads((WORK/'optical_mesh.json').read_text())
    marks=[]
    seats=[]
    matrix={}
    for station,x,s in ((1,65,-1),(2,65,1),(3,85,-1),(4,85,1)):
        drawer=next(n for n in mesh if n.startswith(str(station)+' ') and 'carrier' in n.lower())
        tower=f'Paired tower {1 if s<0 else 2}'
        for name,z,a in ((tower,26.15,19.4),(drawer,17.24,20.15)):
            cells,witness=sweep_face(combined([mesh[name]]),x,s,z,a,name==tower)
            observed=[i+1 for i,check in enumerate(witness) if check['relief_mm']>.15]
            assert observed==[station],(station,name,witness)
            if name==tower:
                assert witness[station-1]['wall_mm']>=1.045,(station,witness)
            mark={'station':station,'part':name,'filled_quadrant':station,
                  'quadrant_witnesses':witness,'surface_abs_y_mm':a,'height_mm':z}
            marks.append(mark)
            matrix[str(station)+' '+('tower' if name==tower else 'drawer')]=cells
        mid=x+4.5*s
        upper_coords=((mid+(i-40)*.06,s*3.23,31.49+j*.060) for i,j in product(range(81),range(37)))
        upper=tape_seat([mesh[f'{station} Upper comb base'],mesh[f'{station} Upper offset comb']],
                        mesh[f'{station} Upper tape seal'],upper_coords,(0,s,0),3.24*s)
        upper.update(station=station,exit='upper',span_mm=[5.08,2.34])
        seats.append(upper)
        d=1 if x==65 else -1
        lower_coords=((x+d*(6.95+i*.060),s*10.55+(j-62)*.060,7.09)
                      for i,j in product(range(44),range(125)))
        lower=tape_seat([mesh[f'{station} Lower comb A'],mesh[f'{station} Lower comb B']],
                        mesh[f'{station} Lower tape seal'],lower_coords,(0,0,1),7.11)
        lower.update(station=station,exit='lower',span_mm=[2.70,7.64])
        seats.append(lower)
    (WORK/'station_identity.json').write_text(json.dumps({'marks':marks,'tape_seats':seats},indent=2))
    (WORK/'station_relief_raster.json').write_text(json.dumps(matrix,separators=(',',':')))
    print('Verified all eight station marks and all eight tape support faces.')
    for seat in seats:
        print(seat['station'],seat['exit'],seat['coplanar_fraction'],seat['tape_model_gap_mm'])

if __name__=='__main__':
    run()
