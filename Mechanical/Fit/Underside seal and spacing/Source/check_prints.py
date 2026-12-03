"""Check the individual closed meshes and object extrusion in the saved H2D plates."""
from collections import Counter
from math import atan2, ceil, cos, hypot, pi, sin
from pathlib import Path
import json
import sys
import xml.etree.ElementTree as ET
import zipfile

FIT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(FIT.parents[1]/'Rev 3/Source'))
from layers3 import NUMBER, sample, values
from support_sections import SupportSections, draw_sections
from slice_trial import TRIAL_PLATES


def mesh_data(m):
    verts = [tuple(float(v.get(k)) for k in 'xyz') for v in m.findall('.//{*}vertex')]
    faces = [tuple(int(f.get(k)) for k in ('v1','v2','v3')) for f in m.findall('.//{*}triangle')]
    return verts,faces


def print_mesh(path):
    with zipfile.ZipFile(path) as z:
        verts,faces = mesh_data(ET.fromstring(z.read('3D/3dmodel.model')))
    edges = Counter((i,j) for a,b,c in faces for i,j in ((a,b),(b,c),(c,a)))
    assert all(i!=j and n==edges[j,i]==1 for (i,j),n in edges.items()), path
    return verts, faces


def bore_diameters(verts, faces, axis, z):
    """Cut the mesh with a horizontal plane and probe opposite walls in 16 directions."""
    segments = []
    for fi in faces:
        points = [verts[i] for i in fi]
        hits = []
        for a,b in zip(points, points[1:]+points[:1]):
            if (a[2] < z) == (b[2] < z):
                continue
            t = (z-a[2])/(b[2]-a[2])
            hits.append((a[0]+t*(b[0]-a[0])-axis[0], a[1]+t*(b[1]-a[1])-axis[1]))
        if len(hits)==2:
            segments.append(hits)
    radial = []
    for i in range(32):
        angle = (i+.17)*pi/16
        dx,dy = cos(angle),sin(angle)
        hits = []
        for a,b in segments:
            ex,ey = b[0]-a[0],b[1]-a[1]
            den = dx*ey-dy*ex
            if abs(den)<1e-10:
                continue
            t = (a[0]*ey-a[1]*ex)/den
            u = (a[0]*dy-a[1]*dx)/den
            if t>0 and 0<=u<=1:
                hits.append(t)
        assert hits, (axis, z, angle)
        radial.append(min(hits))
    diam = [radial[i]+radial[i+16] for i in range(16)]
    return [round(min(diam),3), round(max(diam),3)]


def bead_segments(line, v, x, y, nx, ny):
    if line.startswith(('G2 ','G3 ')) and 'I' in v and 'J' in v:
        cx,cy = x+v['I'], y+v['J']
        a,b = atan2(y-cy,x-cx),atan2(ny-cy,nx-cx)
        turn = (b-a)%(2*pi) if line.startswith('G3 ') else -((a-b)%(2*pi))
        radius = hypot(v['I'],v['J'])
        count = max(1,ceil(abs(turn)*radius/.12))
        points = [(cx+radius*cos(a+turn*i/count), cy+radius*sin(a+turn*i/count)) for i in range(count+1)]
        return zip(points,points[1:])
    return [((x,y),(nx,ny))]


def run():
    work = FIT/'.work'
    bounds = json.loads((work/'fit.json').read_text())['print_bounds_mm']
    results = {}
    views=[]
    for plate_name,expected_parts in TRIAL_PLATES:
        plate=FIT/'Print'/(plate_name+'.3mf')
        with zipfile.ZipFile(plate) as z:
            assert z.testzip() is None
            root = ET.fromstring(z.read('3D/3dmodel.model'))
            meta = ET.fromstring(z.read('Metadata/model_settings.config'))
            gc = z.read('Metadata/plate_1.gcode').decode().splitlines()
            cfg = json.loads(z.read('Metadata/project_settings.config'))
            layer = float(cfg['layer_height'])
            assert layer==float(cfg['initial_layer_print_height'])==.16
            heights=sorted({round(float(line.split()[-1]),4) for line in gc if line.startswith('; Z_HEIGHT:')})
            assert heights and abs(heights[0]-layer)<.001 and all(abs(b-a-layer)<.001 for a,b in zip(heights,heights[1:])), heights
            embedded = {}
            for o in root.findall('.//{*}object'):
                c = o.find('.//{*}component')
                path = next(v for k,v in c.attrib.items() if k.endswith('}path'))
                assert list(map(float,c.get('transform').split()))==[1,0,0,0,1,0,0,0,1,0,0,0]
                embedded[o.get('id')] = mesh_data(ET.fromstring(z.read(path.lstrip('/'))))
        poses = {o.get('objectid'):list(map(float,o.get('transform').split())) for o in root.findall('.//{*}item')}
        objects = {o.get('id'):o for o in meta.findall('object')}
        pending = {}
        per_part = {}
        supports = {}
        for instance in meta.findall('.//model_instance'):
            ids = values(instance)
            key = int(ids['identify_id'])
            oid = ids['object_id']
            name = values(objects[oid])['name']
            st = int(name[0])
            x, d = (65,1) if st<3 else (85,-1)
            side = -1 if st in (1,3) else 1
            y = side*10.55
            kind = 'Sensor frame' if 'frame' in name else 'Lower wire cap' if 'cap' in name else 'Flange fork'
            low = bounds[f'{st} {kind}'][0]
            tf = poses[oid]
            off = [float(values(objects[oid].find('part'))['source_offset_'+k]) for k in 'xyz']
            assert max(abs(tf[i]) for i in (2,5,6,7))<.00001 and abs(tf[8]-1)<.00001
            assert abs(tf[11]-off[2])<.00005
            verts,faces = print_mesh(FIT/'Print'/(name+'.3mf'))
            model_vertices,model_faces = embedded[oid]
            assert faces==model_faces and len(verts)==len(model_vertices), name
            err=max(abs(a+t-b) for vp,vi in zip(model_vertices,verts) for a,t,b in zip(vp,off,vi))
            assert err<.00001,(name,err)
            report = per_part[name] = dict(vertices=len(verts),triangles=len(faces),closed=True,
                                           plate_mesh_max_vertex_delta_mm=err,sections={})
            probes = []
            if kind=='Sensor frame':
                probes += [('lower shelf',7.77,0,2.81,True),('middle shelf',8.30,0,5.02,True),
                           ('upper shelf',8.17,0,6.88,True),('end wall A',9.40,-4.08,4.13,True),
                           ('end wall B',9.40,4.08,4.13,True),('lower sliding slot',8.44,0,3.70,False),
                           ('upper sliding slot',8.44,0,5.95,False)]
                kx,ky = x-d*7.32,side*16.40
                diameter = bore_diameters(verts,faces,(kx-low[0],ky-low[1]),6.71-low[2])
                assert 3.63<diameter[0]<=diameter[1]<=3.71, (name,diameter)
                report['heat_insert_pilot_mesh_diameter_range_mm'] = diameter
                probes.append(('insert pilot center',-7.32,ky-y,6.71,False))
            elif kind=='Lower wire cap':
                probes += [('lower jaw',8.89,0,2.82,True),('lower tongue',8.44,0,3.70,True),
                           ('upper tongue',8.44,0,5.94,True),('cap spine',9.37,0,4.30,True),
                           ('upper sliding slot',8.36,0,6.86,False),('middle sliding slot',8.40,0,5.01,False)]
            else:
                probes += [('lowered flange finger',0,4.59,25.81,True)]
                diameter = bore_diameters(verts,faces,(x-7.43-low[0],y-low[1]),26.87-low[2])
                assert 2.68<diameter[0]<=diameter[1]<2.94,(name,diameter)
                report['fork_shank_mesh_diameter_range_mm'] = diameter
                probes.append(('fork screw center',-7.43,0,26.87,False))
            if kind!='Flange fork':
                for sign in (-1,1):
                    probes.append((f'jacket {sign:+d} center',8.20,sign*1.27,2.81,False))
            lx,ly=x-low[0]-off[0],y-low[1]-off[1]
            origin=(tf[9]+lx*tf[0]+ly*tf[3],tf[10]+lx*tf[1]+ly*tf[4])
            supports[key]=(name,SupportSections(name,kind,origin,(d*tf[0],d*tf[1]),(tf[3],tf[4]),low[2],side*16.40-y))
            for label,u,v,wz,expected in probes:
                lx = x+d*u-low[0]-off[0]
                ly = y+v-low[1]-off[1]
                p = (tf[9]+lx*tf[0]+ly*tf[3],tf[10]+lx*tf[1]+ly*tf[4])
                height = min(heights,key=lambda h:abs(h-layer/2-(wz-low[2])))
                row = dict(printed_solid=expected,layer_mm=height,nearest_bead_edge_mm=None)
                report['sections'][label] = row
                pending.setdefault((key,height),[]).append((p,row))
        x=y=z=0
        key=-1
        feature=''
        width=.42
        for line in gc:
            if line.startswith('; Z_HEIGHT:'): z=round(float(line.split()[-1]),3);continue
            if line.startswith('; OBJECT_ID:'): key=int(line.split()[-1]);continue
            if line.startswith('; FEATURE:'): feature=line.split(': ',1)[1];continue
            if line.startswith('; LINE_WIDTH:'): width=float(line.split()[-1]);continue
            if not line.startswith(('G0 ','G1 ','G2 ','G3 ')):
                continue
            v={k:float(n) for k,n in NUMBER.findall(line.split(';')[0])}
            nx,ny=v.get('X',x),v.get('Y',y)
            current = pending.get((key,z))
            is_support='Support' in feature
            audits=supports.values() if is_support else ([supports[key]] if key in supports else [])
            if v.get('E',0)>0 and (nx,ny)!=(x,y) and feature not in ('Custom','Brim') and (current or (audits and z<6.60)):
                for a,b in bead_segments(line,v,x,y,nx,ny):
                    if z<6.60:
                        for _,audit in audits:
                            audit.inspect(a,b,width,z,layer,is_support)
                    if current and not is_support:
                        for p,row in current:
                            value = sample(p,a,b)-width/2
                            prev = row['nearest_bead_edge_mm']
                            if prev is None or value<prev:
                                row['nearest_bead_edge_mm']=value
                                row['limiting_feature']=feature
                                row['limiting_width_mm']=width
                                row['limiting_segment']=[a,b]
            x,y=nx,ny
        for name,audit in supports.values():
            per_part[name]['support_access']=audit.result()
            views.extend(audit.views.values())
        assert set(per_part)==set(expected_parts) and len(poses)==len(expected_parts),plate.name
        results[plate.name] = per_part
    (work/'print sections.json').write_text(json.dumps(results,indent=1))
    for objects in results.values():
        for name,part in objects.items():
            for label,row in part['sections'].items():
                v=row['nearest_bead_edge_mm']
                assert v is not None,(name,label)
                assert (v<=.025) if row['printed_solid'] else (v>.10), (name,label,v)
                if label.startswith('jacket'):
                    assert v>=.35,(name,label,v)
                if label in ('insert pilot center','fork screw center'):
                    assert v>(1.65 if label.startswith('insert') else 1.25),(name,label,v)
            for slot,check in part['support_access']['open_slots'].items():
                assert check['nearest_part_bead_edge_mm']>=check['pick_diameter_mm']/2,(name,slot,check)
            for site,profile in part['support_access']['axis_to_part_bead_by_layer_mm'].items():
                minimum=1.70 if site=='heat insert pilot' else 1.25 if site=='fork screw' else .35
                assert min(profile.values())>=minimum,(name,site,profile)
    draw_sections(views,FIT/'H2D slice sections.svg')


if __name__=='__main__':
    run()
