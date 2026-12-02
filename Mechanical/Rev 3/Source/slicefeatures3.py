"""Inspect sliced coupon stops, chamber dividers and the lettering cut into both tower walls."""
from collections import defaultdict
from math import atan2, ceil, cos, floor, hypot, pi, sin, sqrt
from pathlib import Path
from statistics import median
import json
import struct
import xml.etree.ElementTree as ET
import zipfile
import zlib

from layers3 import NUMBER, sample, values
REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
THICK=(8.3785,6.8551,7.9375,8.3785)
def positions(z):
    return 65 if z<3 else 85, -1 if z in (1,3) else 1

def segments(path, opened, layers):
    with zipfile.ZipFile(path) as archive:
        meta=ET.fromstring(archive.read('Metadata/model_settings.config'))
        build=ET.fromstring(archive.read('3D/3dmodel.model'))
        transforms={n.get('objectid'):list(map(float,n.get('transform').split())) for n in build.findall('.//{*}item')}
        objects={n.get('id'):(values(n)['name'],[float(values(n.find('part'))['source_offset_'+k]) for k in 'xyz']) for n in meta.findall('object')}
        lookup={}
        for n in meta.findall('.//model_instance'):
            v=values(n);key=v['object_id'];name,off=objects[key]
            if name not in layers:continue
            tf=transforms[key]
            assert abs(tf[8]-1)<.00001 and abs(tf[0]*tf[4]-tf[1]*tf[3]-1)<.00001
            lo,hi=opened[name]['bounds_mm'];tower=name.startswith('Tower ')
            def world(x,y,m=tf,b=lo,h=hi,o=off,inv=tower):
                u,v=x-m[9],y-m[10]
                px,py=u*m[0]+v*m[1]+o[0],u*m[3]+v*m[4]+o[1]
                return b[0]+px,(h[1]-py if inv else b[1]+py)
            lookup[int(v['identify_id'])]=(name,world)
        x=y=0.;z=obj=-1;width=.42;feature=''
        with archive.open('Metadata/plate_1.gcode') as source:
            for raw in source:
                line=raw.decode().strip()
                if line.startswith('; Z_HEIGHT:'):z=round(float(line.split()[-1])*10);continue
                if line.startswith('; OBJECT_ID:'):obj=int(line.split()[-1]);continue
                if line.startswith('; FEATURE:'):feature=line.split(': ',1)[1];continue
                if line.startswith('; LINE_WIDTH:'):width=float(line.split()[-1]);continue
                if not line.startswith(('G0 ','G1 ','G2 ','G3 ')):continue
                v={k:float(a) for k,a in NUMBER.findall(line.split(';')[0])}
                nx,ny=v.get('X',x),v.get('Y',y)
                if obj in lookup and z in layers[lookup[obj][0]] and v.get('E',0)>0 and 'Support' not in feature and (x,y)!=(nx,ny):
                    name,world=lookup[obj]
                    points=[(x,y),(nx,ny)]
                    if line.startswith(('G2 ','G3 ')) and 'I' in v and 'J' in v:
                        cx,cy=x+v['I'],y+v['J'];r=hypot(v['I'],v['J'])
                        a,b=atan2(y-cy,x-cx),atan2(ny-cy,nx-cx)
                        turn=(b-a)%(2*pi) if line.startswith('G3') else -((a-b)%(2*pi))
                        count=max(1,ceil(abs(turn)*r/.12))
                        points=[(cx+r*cos(a+turn*i/count),cy+r*sin(a+turn*i/count)) for i in range(count+1)]
                    p=world(*points[0])
                    for end in points[1:]:
                        q=world(*end)
                        yield name,z,p,q,width
                        p=q
                x,y=nx,ny

def capsule_profile(row,station,a,b,r):
    # Envelope of a circular width swept along an extrusion segment, seen from the station's long wall.
    origin,s=positions(station)
    ax,ay=-s*(a[0]-origin),s*a[1]
    bx,by=-s*(b[0]-origin),s*b[1]
    if max(ay,by)+r<19.0:return
    dx,dy=bx-ax,by-ay
    length=hypot(dx,dy)
    if length<1e-9:return
    normx=-dy/length*(1 if dx>=0 else -1);normy=abs(dx)/length
    left,right=sorted((ax+normx*r,bx+normx*r))
    for j in range(max(-95,ceil((min(ax,bx)-r)*10)),min(95,floor((max(ax,bx)+r)*10))+1):
        px=j/10; hits=[]
        for xx,yy in ((ax,ay),(bx,by)):
            t=r*r-(px-xx)**2
            if t>=0:hits.append(yy+sqrt(t))
        if abs(dx)>1e-8 and left<=px<=right:
            hits.append(ay+(px-ax-normx*r)*dy/dx+normy*r)
        if hits:row[j+95]=max(row[j+95],max(hits))

def square_centers(station,cad_rows,contours):
    selected=('upper left','upper right','lower left','lower right')[station-1]
    cells={}
    for vertical,row in ((1,'upper'),(-1,'lower')):
        # Convert the installed cell center to the roof-down print layer and outer-face column.
        layer=(35.25-(28.15+vertical*.66))*10
        depths=[]
        for k in (floor(layer),ceil(layer)):
            ref=cad_rows[str(k)]
            contour=contours[k]
            face=median(y for y,cut in zip(contour,ref) if cut=='0')
            depths.append((ref,contour,face))
        for horizontal,column in ((-1,'left'),(1,'right')):
            j0=95+(-6.4+horizontal*.66)*10
            cell=row+' '+column
            samples=[(ref[j]=='1',face-contour[j]) for ref,contour,face in depths for j in (floor(j0),ceil(j0))]
            active=cell==selected
            assert all(cut==active and (d>=.09)==active for cut,d in samples),(station,cell,samples)
            cells[cell]={'selected':active,'points':len(samples),'sliced_depth_range_mm':
                         [round(min(d for _,d in samples),3),round(max(d for _,d in samples),3)]}
    return cells

def write_sheet(rows):
    # Each row is one station. The left panel is the CAD recess and the right is the measured sliced contour.
    scale=2;gap=10;panel=191*scale;h=len(next(iter(rows.values()))[0])*scale;w=2*panel+3*gap
    image=bytearray([248,248,246])*(w*(h*4+5*gap))
    for st,pair in rows.items():
        for side,lines in enumerate(pair):
            for iy,line in enumerate(lines):
                for ix,intensity in enumerate(line):
                    v=round(229-188*max(0.,min(1.,intensity)))
                    for offset in range(scale):
                        y=gap+(st-1)*(h+gap)+iy*scale+offset
                        x=gap+side*(panel+gap)+ix*scale
                        i=(y*w+x)*3
                        image[i:i+scale*3]=bytes([v,v,v])*scale
    height=len(image)//(w*3)
    def chunk(tag,body):
        return struct.pack('>I',len(body))+tag+body+struct.pack('>I',zlib.crc32(tag+body)&0xffffffff)
    raw=b''.join(b'\0'+image[y*w*3:(y+1)*w*3] for y in range(height))
    data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,height,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
    (REV/'Views'/'CAD and sliced tower engravings.png').write_bytes(data)

def run():
    opened=json.loads((WORK/'opened.json').read_text())['instrument']
    cad=json.loads((WORK/'face_profiles.json').read_text())
    lips={};profiles={st:{z:[-99.]*191 for z in range(26,167)} for st in range(1,5)}
    divider={}
    pockets={}
    plates={}
    for st,t in enumerate(THICK,1):
        x,s=positions(st)
        for part,outside in (('Sensor frame',False),('Coupon rail',True)):
            name=f'{st} {part}'
            bottom=opened[name]['bounds_mm'][0][2]
            plate='Station frames' if not outside else 'Retainers and guides'
            floor_mm=13.21+t-bottom
            target_layers={round((floor_mm+d+.05)*10) for d in (.12,.25,.39)}
            plates.setdefault(plate,{})[name]=target_layers
            lips[name]={z:[[(x+k*r,s*(10.55+(r if outside else -r))),99.] for k in (-1,1) for r in (6.10,6.18,6.24)] for z in target_layers}
    for name in ('Tower 1 and 3','Tower 2 and 4'):
        side=-1 if '1 and 3' in name else 1
        levels={34,112,202}
        pocket_layers={141,184,246}
        plates.setdefault('Twin towers',{})[name]=set(range(26,167))|levels|pocket_layers
        pockets[name]={z:[[(xx+dx,side*19.95),99.] for xx in (54.5,95.5) for dx in (-1.3,-.6,0,.6,1.3)] for z in pocket_layers}
        divider[name]={z:[[(75.,side*y),99.] for y in (5.5,8.,10.55,13.,16.5,18.1)] for z in levels}
    def update(rows,a,b,r):
        x0,x1=sorted((a[0],b[0]));y0,y1=sorted((a[1],b[1]))
        for p in rows:
            x,y=p[0]
            if x0-.75<=x<=x1+.75 and y0-.75<=y<=y1+.75:p[1]=min(p[1],sample((x,y),a,b)-r)
    for plate,parts in plates.items():
        path=next((REV/'Print').glob('*'+plate+' H2D PETG.3mf'))
        for name,z,a,b,width in segments(path,opened,parts):
            if name.startswith('Tower '):
                if z in pockets[name]:update(pockets[name][z],a,b,width/2)
                if z in divider[name]:update(divider[name][z],a,b,width/2)
                if 26<=z<=166:
                    for st in ((1,3) if '1 and 3' in name else (2,4)):capsule_profile(profiles[st][z],st,a,b,width/2)
            else:update(lips[name][z],a,b,width/2)
    def summarize(parts):
        return {n:{z:{'tested':len(row),'material':sum(d<=.025 for _,d in row),
                    'maximum_outside_bead_mm':round(max(0,max(d for _,d in row)),4)} for z,row in levels.items()} for n,levels in parts.items()}
    result={'corner_lips':summarize(lips),'chamber_dividers':summarize(divider),'rail_pocket_walls':summarize(pockets),'engravings':{},'blank_lower_panels':{},'quadrant_cells':{}}
    (WORK/'outer_contours.json').write_text(json.dumps(profiles))
    sheet={}
    for st,rows in profiles.items():
        regions={k:{'cad_recess_points':0,'sliced_recess_at_cad_points':0,'flat_points':0,'sliced_flat_at_cad_points':0} for k in ('quadrant','identity')}
        blank={'points':0,'cad_recess_points':0,'sliced_recess_points':0}
        design=[];sliced=[]
        for z,depths in sorted(rows.items()):
            ref=[j=='1' for j in cad[str(st)][str(z)]]
            assert min(depths)>19.0,(st,z,[(j-95,depth) for j,depth in enumerate(depths) if depth<=19.0][:25])
            plane=median(d for d,is_cut in zip(depths,ref) if not is_cut)
            recess=[plane-d for d in depths]
            design.append([float(v) for v in ref])
            sliced.append([max(0,d/.25) for d in recess])
            wh=35.25-z/10
            for j,(cut,d) in enumerate(zip(ref,recess)):
                if j/10-9.5< -4.95 and 26.72<=wh<=29.56:region='quadrant'
                elif wh>=23.4:region='identity'
                elif 19.6<=wh<23.4 and abs(j/10-9.5)<=6.8:
                    blank['points']+=1
                    blank['cad_recess_points']+=int(cut)
                    blank['sliced_recess_points']+=int(d>=.09)
                    continue
                else:continue
                r=regions[region]
                if cut:
                    r['cad_recess_points']+=1
                    r['sliced_recess_at_cad_points']+=int(d>=.09)
                else:
                    r['flat_points']+=1
                    r['sliced_flat_at_cad_points']+=int(d<.09)
        assert blank['points'] and blank['cad_recess_points']==blank['sliced_recess_points']==0,(st,blank)
        result['blank_lower_panels'][st]=blank
        result['quadrant_cells'][st]=square_centers(st,cad[str(st)],rows)
        result['engravings'][st]=regions
        sheet[st]=design,sliced
    write_sheet(sheet)
    (WORK/'sliced_details.json').write_text(json.dumps(result,indent=1))
    for n in ('corner_lips','chamber_dividers','rail_pocket_walls'):
        assert all(r['tested']==r['material'] for layers in result[n].values() for r in layers.values()),n
    for st,rows in result['engravings'].items():
        for kind,r in rows.items():
            assert r['cad_recess_points'] and r['sliced_recess_at_cad_points']>=.95*r['cad_recess_points'],(st,kind,r)
            assert r['sliced_flat_at_cad_points']>=.88*r['flat_points'],(st,kind,r)
if __name__=='__main__':run()
