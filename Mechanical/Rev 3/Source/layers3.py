"""Inspect actual object extrusion in the inverted roofs and the frame bridge necks."""
from math import atan2,ceil,cos,hypot,pi,sin
from pathlib import Path
import json
import re
import xml.etree.ElementTree as ET
import zipfile
REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
NUMBER=re.compile(r'([A-Z])([-+]?(?:\d*\.?\d+))')
def values(e):return {m.get('key'):m.get('value') for m in e.findall('metadata') if m.get('key')}
def sample(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    den=dx*dx+dy*dy
    k=min(1,max(0,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0
    return hypot(p[0]-a[0]-k*dx,p[1]-a[1]-k*dy)

def vertical_crossings(path,px,py):
    # Intersect a vertical line with the individual Fusion mesh to distinguish the nut cavity from its roof.
    with zipfile.ZipFile(path) as source:
        model=ET.fromstring(source.read('3D/3dmodel.model'))
    verts=[tuple(float(v.get(t)) for t in 'xyz') for v in model.findall('.//{*}vertex')]
    heights=[]
    px+=.00071
    py+=.00113
    for f in model.findall('.//{*}triangle'):
        a,b,c=[verts[int(f.get(i))] for i in ('v1','v2','v3')]
        ux,uy=b[0]-a[0],b[1]-a[1]
        vx,vy=c[0]-a[0],c[1]-a[1]
        den=ux*vy-uy*vx
        if abs(den)<1e-10:continue
        u=((px-a[0])*vy-(py-a[1])*vx)/den
        v=(ux*(py-a[1])-uy*(px-a[0]))/den
        if min(u,v,1-u-v)>=-1e-8:heights.append(a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]))
    out=[]
    for z in sorted(heights):
        if not out or abs(z-out[-1])>.0001:out.append(z)
    assert len(out)%2==0,(path.name,px,py,out)
    return out

def run():
    opened=json.loads((WORK/'opened.json').read_text())['instrument']
    report={}
    for tower in (True,False):
        path=next((REV/'Print').glob('*'+('Twin towers' if tower else 'Station frames')+' H2D PETG.3mf'))
        with zipfile.ZipFile(path) as zipf:
            meta=ET.fromstring(zipf.read('Metadata/model_settings.config'))
            build=ET.fromstring(zipf.read('3D/3dmodel.model'))
            instances={el.get('objectid'):[float(v) for v in el.get('transform').split()] for el in build.findall('.//{*}item')}
            objects={el.get('id'):(values(el)['name'],[float(values(el.find('part'))['source_offset_'+axis]) for axis in 'xyz']) for el in meta.findall('object')}
            gc=zipf.read('Metadata/plate_1.gcode').decode().splitlines()
            keys={int(values(el)['identify_id']):values(el)['object_id'] for el in meta.findall('.//model_instance')}
        targets={}
        output={}
        material={}
        for label,id in keys.items():
            n,offsets=objects[id]
            b0,b1=opened[n]['bounds_mm']
            tf=instances[id]
            assert max(abs(tf[i]) for i in (2,5,6,7))<.00001 and abs(tf[8]-1)<.00001,tf
            assert abs(tf[11]-offsets[2])<.00002
            def plate_xy(wx,wy):
                # The plate arranger may rotate an object around Z. 3MF stores its affine basis by row.
                u=wx-b0[0]-offsets[0]
                v=(b1[1]-wy if tower else wy-b0[1])-offsets[1]
                return tf[9]+u*tf[0]+v*tf[3],tf[10]+u*tf[1]+v*tf[4]
            if tower:
                names=(1,3) if '1 and 3' in n else (2,4)
                targets[label]=[(st,[plate_xy((65 if st<3 else 85)+dx,(-10.55 if st in (1,3) else 10.55)+dy)
                              for dx in (-1.60,-.80,0,.80,1.60) for dy in (-1.60,-.80,0,.80,1.60)]) for st in names]
                layers={.2,.3,.4}
            else:
                st=int(n[0]);x=65 if st<3 else 85
                s=-1 if st in (1,3) else 1
                targets[label]=[(st,[plate_xy(x+sign*d,s*10.55)
                          for sign in (-1,1) for d in (5.05,5.55,6.0)])]
                layers={round(i*.1,1) for i in range(195,202)}
            for st,points in targets[label]:
                output[st]={l:[99.0]*len(points) for l in layers}
                if tower:
                    material[st]={l:[True]*len(points) for l in layers}
                else:
                    cuts=[vertical_crossings(REV/'Print'/(n+'.3mf'),x+sign*d-b0[0],s*10.55-b0[1]) for sign in (-1,1) for d in (5.05,5.55,6.0)]
                    material[st]={l:[sum(h>l-.05 for h in crossings)%2==1 for crossings in cuts] for l in layers}
        x=y=0;z=0;obj=-1;feature='';width=.42
        for line in gc:
            if line.startswith('; Z_HEIGHT:'): z=round(float(line.split()[-1]),3);continue
            if line.startswith('; OBJECT_ID:'): obj=int(line.split()[-1]);continue
            if line.startswith('; FEATURE:'): feature=line.split(': ',1)[1];continue
            if line.startswith('; LINE_WIDTH:'): width=float(line.split()[-1]);continue
            if not line.startswith(('G0 ','G1 ','G2 ','G3 ')):continue
            v={k:float(a) for k,a in NUMBER.findall(line.split(';')[0])}
            nx,ny=v.get('X',x),v.get('Y',y)
            if z in layers and v.get('E',0)>0 and obj in targets and 'Support' not in feature and (nx,ny)!=(x,y):
                pieces=[(x,y),(nx,ny)]
                if line.startswith(('G2 ','G3 ')) and 'I' in v and 'J' in v:
                    cx,cy=x+v['I'],y+v['J']
                    r=hypot(v['I'],v['J'])
                    a,b=atan2(y-cy,x-cx),atan2(ny-cy,nx-cx)
                    turn=(b-a)%(2*pi) if line.startswith('G3') else -((a-b)%(2*pi))
                    n=max(1,ceil(abs(turn)*r/.20))
                    pieces=[(cx+r*cos(a+turn*i/n),cy+r*sin(a+turn*i/n)) for i in range(n+1)]
                for st,pts in targets[obj]:
                    near=output[st][z]
                    for a,b in zip(pieces,pieces[1:]):
                        lo=min(a[0],b[0])-.65;hi=max(a[0],b[0])+.65
                        for i,p in enumerate(pts):
                            if lo<=p[0]<=hi:
                                near[i]=min(near[i],sample(p,a,b)-width/2)
            x,y=nx,ny
        report[path.name]={}
        for st,zz in output.items():
            report[path.name][st]={}
            for z,vals in zz.items():
                solid=material[st][z]
                actual=[v<=.015 for v in vals]
                report[path.name][st][z]=dict(points=len(vals),cad_solid_points=sum(solid),nominal_bead_hits=sum(actual),
                    missing_material=sum(e and not a for e,a in zip(solid,actual)),
                    filled_cavity_points=sum(a and not e for e,a in zip(solid,actual)),
                    largest_distance_outside_nominal_bead_mm=round(max([0]+[v for e,v in zip(solid,vals) if e]),3))
    (WORK/'layers.json').write_text(json.dumps(report,indent=1))
if __name__=='__main__':run()
