"""Check that Bambu's emitted outer walls follow the raised station marks."""
from collections import defaultdict
from math import hypot
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from zipfile import ZipFile

REV=Path(__file__).resolve().parent.parent
WORK=REV/'.work'
NUMBERS=re.compile(r'([XYE])(-?(?:\d+(?:\.\d*)?|\.\d+))')

def config(node):
    return {item.attrib['key']:item.attrib['value'] for item in node.findall('metadata')
            if 'key' in item.attrib and 'value' in item.attrib}

def marked_geometry(archive, source):
    root=ET.fromstring(archive.read('3D/3dmodel.model'))
    ns={'m':root.tag.split('}')[0][1:]}
    cfg=ET.fromstring(archive.read('Metadata/model_settings.config'))
    names={obj.attrib['id']:config(obj)['name'] for obj in cfg.findall('object')}
    identities={config(obj)['object_id']:int(config(obj)['identify_id'])
                for obj in cfg.findall('.//model_instance')}
    result={}
    for item in root.findall('.//m:build/m:item',ns):
        object_id=item.attrib['objectid']
        name=names[object_id]
        tower='Paired tower' in name
        if not tower and 'carrier' not in name.lower():
            continue
        target=root.find(f'.//m:object[@id="{object_id}"]/m:components/m:component',ns)
        path=next(val for key,val in target.attrib.items() if key.endswith('}path')).lstrip('/')
        assert target.get('transform','1 0 0 0 1 0 0 0 1 0 0 0')=='1 0 0 0 1 0 0 0 1 0 0 0'
        shape=ET.fromstring(archive.read(path))
        local=tuple(min(float(v.attrib[k]) for v in shape.findall('.//m:vertex',ns)) for k in 'xyz')
        direction=-1 if tower else 1
        xyz=source[name][0]
        minima=tuple(min(val*sign for val in xyz[i::3]) for i,sign in enumerate((1,direction,direction)))
        transform=[float(k) for k in item.attrib['transform'].split()]
        assert len(transform)==12 and abs(transform[8]-1)<.001
        stations=(1,3) if name.endswith('tower 1') else (2,4) if tower else (int(name[0]),)
        result[identities[object_id]]={
            'name':name,'direction':direction,'stations':stations,'minima':minima,'local':local,
            'matrix':transform,'mark_z':26.15 if tower else 17.24,
        }
    assert len(result)==6
    return result

def native(record, point):
    tr=record['matrix']
    p=[a-b for a,b in zip(point,tr[9:12])]
    q=[sum(tr[j*3+i]*p[i] for i in range(3)) for j in range(3)]
    xyz=[a-b+c for a,b,c in zip(q,record['local'],record['minima'])]
    direction=record['direction']
    return xyz[0], xyz[1]*direction, xyz[2]*direction

def depths(records, gcode):
    observed=defaultdict(dict)
    x=y=0.0
    identity=z=None
    feature=''
    for line in gcode.splitlines():
        if line.startswith('; OBJECT_ID: '):
            identity=int(line.split()[-1])
        elif line.startswith('; Z_HEIGHT: '):
            z=float(line.split()[-1])
        elif line.startswith('; FEATURE: '):
            feature=line[11:]
        elif line.startswith(('G0 ','G1 ','G2 ','G3 ')):
            values=dict(NUMBERS.findall(line.split(';',1)[0]))
            u,v=float(values.get('X',x)),float(values.get('Y',y))
            record=records.get(identity)
            if (record and z is not None and feature=='Outer wall' and float(values.get('E',0))>0
                    and hypot(u-x,v-y)>.001):
                a,b,c=native(record,(x,y,z))
                d,e,_=native(record,(u,v,z))
                if .40<abs(c-record['mark_z'])<.90 and abs(d-a)>1e-7:
                    for station in record['stations']:
                        center=65 if station<3 else 85
                        side=-1 if station%2 else 1
                        a0,a1=sorted((a,d))
                        for idx,offset in enumerate((.57,1.89)):
                            target=center-side*offset
                            if a0<=target<a1:
                                edge=(b+(target-a)*(e-b)/(d-a))*side
                                cell=observed[(identity,station,z)]
                                cell[idx]=max(cell.get(idx,-100.),edge)
            x,y=u,v
    return observed

def run():
    mesh=json.loads((WORK/'optical_mesh.json').read_text())
    with ZipFile(REV/'Rev 1 H2D PETG.3mf') as archive:
        record=marked_geometry(archive,mesh)
        found=depths(record,archive.read('Metadata/plate_1.gcode').decode())
    answers=[]
    for identity,r in record.items():
        for station in r['stations']:
            column=(station-1)%2
            want_top=station<=2
            rows=[]
            for (ident,n,z),samples in found.items():
                if ident!=identity or n!=station or len(samples)!=2:
                    continue
                c=native(r,(r['matrix'][9],r['matrix'][10],z))[2]
                if (c>r['mark_z'])!=want_top:
                    continue
                rows.append({'print_layer_z_mm':z,'filled_to_open_wall_relief_mm':
                             round(samples[column]-samples[1-column],4)})
            observed=[m for m in rows if m['filled_to_open_wall_relief_mm']>=.08]
            assert len(observed)>=2,(r['name'],station,rows)
            answers.append({'part':r['name'],'station':station,'observed_layers':observed})
    (WORK/'station_toolpaths.json').write_text(json.dumps(answers,indent=2))
    for answer in answers:
        print(answer['part'],answer['station'],answer['observed_layers'])

if __name__=='__main__':
    run()
