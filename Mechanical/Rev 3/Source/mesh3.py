"""Screen both upward facing detectors, using the revised shell seams and the original host mesh."""
from pathlib import Path
import itertools
import json
import sys
REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path[:0]=[str(REV.parent/'Rev 2'/'Source'),str(REV.parent/'Rev 1'/'Source')]
import guide_mesh
from light import scene,obstructed
from mesh_checks import source_sets,STATIONS
from mathutils import Vector

def run():
    mesh=json.loads((WORK/'optical_mesh.json').read_text())
    beam=json.loads((WORK/'beam_mesh.json').read_text())
    envelope={**mesh,**beam}
    def boxmesh(bounds):
        a,b=bounds
        vertices=list(itertools.product(*zip(a,b)))
        quads=((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))
        return ([v for vertex in vertices for v in vertex],[j for i,k,l,m in quads for j in (i,k,l,i,l,m)])
    for board in ('Motherboard','Daughterboard'):
        for i,(path,n,solid,bounds) in enumerate(json.loads((WORK/(board+' bodies.json')).read_text())):
            if solid and not any(x in path.lower() for x in ('silkscreen','soldermask','_pads','_copper')):
                envelope[board+' placed envelope '+str(i)]=boxmesh(bounds)
    envelope.update(json.loads((WORK/'board_additions.json').read_text()))
    guide=WORK/'guide'
    guide.mkdir(exist_ok=True)
    guide_mesh.WORK=guide
    (guide/'optical_mesh.json').write_text(json.dumps(envelope,separators=(',',':')))
    guide_mesh.run()
    result=json.loads((guide/'guide_mesh.json').read_text())
    result['additional_board_bounding_solids']=len(envelope)-len(mesh)-len(beam)
    (WORK/'guide_mesh.json').write_text(json.dumps(result,indent=1))
    cases={'closed':mesh,'tape off':{n:m for n,m in mesh.items() if 'tape' not in n.lower()},
           'tower removed':{n:m for n,m in mesh.items() if not n.startswith('Tower ')}}
    reports={}
    for state,parts in cases.items():
        tree,_=scene(parts)
        rows=[]
        for st,x,s in STATIONS:
            cy=s*10.55
            sources=source_sets(x,s)
            sources['board side slot']=[(x+4.50*s+dx,s*1.56,z) for dx,z in itertools.product(
                 (-3.38,-3.01,-2.80,-2.5,-1.5,0,1.5,2.5,2.8,3.01,3.38),(8.1,12,17,21,26,31.2,31.85,32.1,32.51,33.44,33.66))]
            sources['screw wells']=[(xx+dx,s*(11.65+dy),38.4) for xx,dx,dy in itertools.product(
                                     (50.70,99.30),(-2.43,0,2.43),(-2.43,0,2.43))]
            for detector,w,z in (('FDS100',1.75,28.505),('FDS1010',4.85,10.105)):
                target=[(x+dx,cy+dy,z) for dx,dy in itertools.product((-w,0,w),repeat=2)]
                for label,origins in sources.items():
                    tested,hits=0,[]
                    for a,b in itertools.product(origins,target):
                        if a[2]<=z: continue
                        tested+=1
                        if obstructed(tree,a,b) is None: hits.append([a,b])
                    rows.append(dict(station=st,detector=detector,source=label,rays=tested,clear=len(hits),examples=hits[:3]))
        reports[state]=dict(rays=sum(r['rays'] for r in rows),clear=sum(r['clear'] for r in rows),rows=rows)
    (WORK/'light.json').write_text(json.dumps(reports,indent=1))
    # Count the materials intersected by a 3 by 3 grid on each active square.
    # Each part has a separate BVH so upstream materials do not mask the ones behind them.
    beams={}
    for st,x,s in STATIONS:
        use={n:m for n,m in {**mesh,**beam}.items() if n.startswith(str(st)+' ') or n.startswith('Tower ')}
        trees={n:scene({n:m})[0] for n,m in use.items()}
        cy=s*10.55
        counts={'normal':{},'oblique':{},'entrance':{}}
        for dx,dy in itertools.product((-1.70,0,1.70),repeat=2):
            a=(x+dx,cy+dy,28.47)
            destinations=[('normal',dx,dy)]+[('oblique',lx,ly) for lx,ly in itertools.product((-4.82,0,4.82),repeat=2) if (dx,dy)!=(lx,ly)]
            for state,lx,ly in destinations:
                b=(x+lx,cy+ly,10.104)
                for n,tree in trees.items():
                    if obstructed(tree,a,b) is not None:
                        counts[state][n]=counts[state].get(n,0)+1
            for n,tree in trees.items():
                if obstructed(tree,(x+dx,cy+dy,37.0),(x+dx,cy+dy,28.466)) is not None:
                    counts['entrance'][n]=counts['entrance'].get(n,0)+1
        beams[st]=counts
    (WORK/'materials.json').write_text(json.dumps(beams,indent=1))
    engraving={}
    face_profiles={}
    for st,x,s in STATIONS:
        n='Tower '+('1 and 3' if s<0 else '2 and 4')
        tree,_=scene({n:mesh[n]})
        inward=Vector((0,-s,0))
        thin=99.0
        cuts=holes=0
        for i,j in itertools.product(range(-95,96),range(185,328)):
            p=(x+i*.10,s*21.00,j*.10)
            hit,_,_,_=tree.ray_cast(Vector(p),inward,20)
            if hit is None or s*hit.y<19.45:
                holes+=1
                continue
            if s*hit.y>19.53:continue
            other,_,_,dist=tree.ray_cast(hit+inward*.001,inward,20)
            if other is None:holes+=1;continue
            thin=min(thin,dist+.001)
            cuts+=1
        rows={}
        for i in range(26,167):
            # The tower prints roof down. Slice planes correspond to midbead heights in installed Z.
            z=35.20-i/10+.05
            row=[]
            for j in range(-95,96):
                hit,_,_,_=tree.ray_cast(Vector((x-s*j*.10,s*21.,z)),inward,4)
                assert hit is not None,(st,j,z)
                row.append('1' if 19.76-s*hit.y>.15 else '0')
            rows[str(i)]=''.join(row)
        face_profiles[str(st)]=rows
        marks={}
        for i,j in itertools.product((-1,1),repeat=2):
            origin=(x+s*6.4-s*i*.66,s*21.0,28.15+j*.66)
            hit,_,_,_=tree.ray_cast(Vector(origin),inward,20)
            key=('upper ' if j>0 else 'lower ')+('left' if i<0 else 'right')
            marks[key]=round(19.76-s*hit.y,3)
        rail_x=(54.5 if x==65 else 95.5)
        pocket=[]
        for dx,z in itertools.product((-1.3,0,1.3),(10.6,16.8,21.2)):
            first,_,_,_=tree.ray_cast(Vector((rail_x+dx,s*21.,z)),inward,10)
            second,_,_,thick=tree.ray_cast(first+inward*.001,inward,10)
            assert second is not None and thick>.65,(st,dx,z,thick)
            pocket.append(round(thick+.001,4))
        engraving[st]=dict(rail_pocket_wall_samples_mm=pocket,grid_pitch_mm=.10,blind_engraving_points=cuts,breakthrough_points=holes,
                            minimum_remaining_wall_mm=round(thin,4),quadrant_depths_as_read_mm=marks)
    (WORK/'face_profiles.json').write_text(json.dumps(face_profiles))
    (WORK/'engraving.json').write_text(json.dumps(engraving,indent=1))
if __name__=='__main__': run()
