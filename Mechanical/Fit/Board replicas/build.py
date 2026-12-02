"""Create the two plate Bambu project from the native meshes and V5 PCB presets."""
import argparse
import json
import subprocess
import sys
from uuid import NAMESPACE_URL, uuid5
import xml.etree.ElementTree as ET
import zipfile

sys.dont_write_bytecode=True
from boards import Board, ROOT, WORK, NAMES

REF=ROOT.parent/'ISS Main/R45 Main PCB.3mf'
FIT=ROOT.parent/'ISS V5 Test Fit.3mf'
STUDIO='/Applications/BambuStudio.app/Contents/MacOS/BambuStudio'
IDENTITY='1 0 0 0 1 0 0 0 1'
CORE='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
PROD='http://schemas.microsoft.com/3dmanufacturing/production/2015/06'
PACKAGE='http://schemas.openxmlformats.org/package/2006/relationships'
HEADER=f'<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="{CORE}" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="{PROD}" requiredextensions="p">\n'
PAINT={4:'1C',5:'2C'}


def uid(name):
    return str(uuid5(NAMESPACE_URL,'iss26a/V6/board-fit/'+name))


def metadata(node,key,value):
    ET.SubElement(node,'metadata',key=key,value=str(value))


def xml(node):
    return ET.tostring(node,encoding='utf-8',xml_declaration=True)


def build():
    WORK.mkdir(exist_ok=True)
    settings=ET.Element('config')
    arrangement=ET.Element('assemble')
    resources=[]
    items=[]
    manifest={}
    rel=ET.Element('Relationships',xmlns=PACKAGE)
    with zipfile.ZipFile(REF) as original, zipfile.ZipFile(FIT) as fit, zipfile.ZipFile(WORK/'V6 Mech.3mf','w',zipfile.ZIP_DEFLATED,compresslevel=4) as out:
        profile=json.loads(original.read('Metadata/project_settings.config'))
        other=json.loads(fit.read('Metadata/project_settings.config'))
        for key in ('filament_settings_id','filament_colour','filament_map','filament_ids','nozzle_diameter','printer_settings_id'):
            assert profile[key]==other[key],key
        assert profile['layer_height']=='0.12' and profile['raft_layers']=='1'
        for axis in ('x','y'):
            key='wipe_tower_'+axis
            profile[key]=[profile[key][0]]*2
        # Explicit colors are separate flush parts. Preserve the V5 printer,
        # filament and support profiles, but skip deep color on painted terminals.
        profile.update(top_color_penetration_layers='2',bottom_color_penetration_layers='2')
        for board_i,name in enumerate(NAMES):
            b=Board(name).make()
            group_id=(board_i+1)*1000
            obj=ET.SubElement(settings,'object',id=str(group_id))
            metadata(obj,'name','V6 '+name)
            metadata(obj,'extruder',2)
            face_count=sum(len(mesh.faces) for _,_,mesh,_ in b.parts)
            ET.SubElement(obj,'metadata',face_count=str(face_count))
            object_path=f'3D/Objects/{name}.model'
            name_space=f'{name}/'
            child_ids=[]
            topo={}
            shape_low=min(mesh.bounds()[0][2] for _,_,mesh,kind in b.parts if kind=='normal_part')
            tx,ty=((110.,155.) if not board_i else (420.+87.,139.))
            tz=-shape_low
            transform=f'{IDENTITY} {tx:g} {ty:g} {tz:.6f}'
            # Assembly view uses the cassette datums with the motherboard top
            # at Z 5. The prepare and preview views retain their flat beds.
            assembled=(f'{IDENTITY} 110 155 3.4' if name=='Motherboard'
                       else '1 0 0 0 0 1 0 -1 0 110 155.8 5')
            ET.SubElement(arrangement,'assemble_item',object_id=str(group_id),instance_id='0',transform=assembled,offset='0 0 0')
            with out.open(object_path,'w') as file:
                file.write((HEADER+'<metadata name="BambuStudio:3mfVersion">1</metadata><resources>\n').encode())
                for number,(label,color,mesh,kind) in enumerate(b.parts,1):
                    ident=board_i*1000+number
                    objuid=uid(name_space+label)
                    child_ids.append(f'<component p:path="/{object_path}" objectid="{ident}" p:UUID="{uid(name_space+label+" link")}" transform="{IDENTITY} 0 0 0"/>')
                    part=ET.SubElement(obj,'part',id=str(ident),subtype=kind,uuid=objuid)
                    metadata(part,'name',label)
                    if color:metadata(part,'extruder',color)
                    ET.SubElement(part,'mesh_stat',face_count=str(len(mesh.faces)),edges_fixed='0',degenerate_facets='0',facets_removed='0',facets_reversed='0',backwards_edges='0')
                    stat=mesh.topology()
                    if any(stat.values()):topo[label]=stat
                    file.write(f'<object id="{ident}" p:UUID="{objuid}" type="model"><mesh><vertices>\n'.encode())
                    file.write(''.join(f'<vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>\n' for x,y,z in mesh.vertices).encode())
                    file.write(b'</vertices><triangles>\n')
                    for start in range(0,len(mesh.faces),8192):
                        lines=[]
                        for (a,c,d),paint in zip(mesh.faces[start:start+8192],mesh.colors[start:start+8192]):
                            suffix=f' paint_color="{PAINT[paint]}"' if paint else ''
                            lines.append(f'<triangle v1="{a}" v2="{c}" v3="{d}"{suffix}/>\n')
                        file.write(''.join(lines).encode())
                    file.write(b'</triangles></mesh></object>\n')
                file.write(b'</resources></model>')
            ET.SubElement(rel,'Relationship',Target='/'+object_path,Id=f'rel-{board_i+1}',Type='http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel')
            resources.append(f'<object id="{group_id}" p:UUID="{uid(name)}" type="model"><components>'+''.join(child_ids)+'</components></object>')
            items.append(f'<item objectid="{group_id}" p:UUID="{uid(name+" placed")}" transform="{transform}" printable="1"/>')
            plate=ET.SubElement(settings,'plate')
            for k,v in [('plater_id',board_i+1),('plater_name','V6 '+name),('locked','false'),('bed_type','Textured PEI Plate'),
                        ('filament_map_mode','Manual'),('filament_maps','1 2 2 2 2'),('filament_volume_maps','0 0 0 0 0')]:
                metadata(plate,k,v)
            inst=ET.SubElement(plate,'model_instance')
            for k,v in [('object_id',group_id),('instance_id',0),('identify_id',81+board_i)]:metadata(inst,k,v)
            manifest[name]={'source_sha256':b.hash,'local_to_plate':[tx-board_i*420,ty,tz],'drills':b.drills,'contacts':b.contacts,
                            'placements':b.placements,'artwork':b.art,'labels':b.labels(),'dimensioned_models':b.approx,'topology_exceptions':topo}
            print(name,len(b.placements),'packages,',face_count,'triangles, topology',topo,flush=True)
        settings.append(arrangement)
        main=HEADER+'<metadata name="Application">BambuStudio-02.09.02.62</metadata><metadata name="BambuStudio:3mfVersion">1</metadata><metadata name="Title">V6 Mech</metadata><metadata name="Description">V6 populated PCB fit models with open detector landings.</metadata><resources>'+''.join(resources)+f'</resources><build p:UUID="{uid("plate set")}">'+''.join(items)+'</build></model>'
        out.writestr('3D/3dmodel.model',main)
        out.writestr('3D/_rels/3dmodel.model.rels',xml(rel))
        base_rel=ET.Element('Relationships',xmlns=PACKAGE)
        ET.SubElement(base_rel,'Relationship',Target='/3D/3dmodel.model',Id='rel-1',Type='http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel')
        out.writestr('_rels/.rels',xml(base_rel))
        out.writestr('[Content_Types].xml',original.read('[Content_Types].xml'))
        out.writestr('Metadata/model_settings.config',xml(settings))
        out.writestr('Metadata/project_settings.config',json.dumps(profile))
    (WORK/'manifest.json').write_text(json.dumps(manifest,indent=2))


def slice_project():
    out=WORK/'sliced'
    out.mkdir(exist_ok=True)
    cmd=[STUDIO,'--datadir',str(WORK/'BambuData'),'--orient','0','--arrange','0','--slice','0','--outputdir',str(out),'--export-3mf','V6 Mech.3mf',str(WORK/'V6 Mech.3mf')]
    with (WORK/'slice.log').open('w') as log:
        subprocess.run(cmd,cwd=WORK,stdout=log,stderr=subprocess.STDOUT,check=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--slice',action='store_true')
    args=parser.parse_args()
    build()
    if args.slice:slice_project()
