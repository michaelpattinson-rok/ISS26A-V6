"""Summarize observed Rev 1 CAD, slicer, and optical test outputs."""
import csv
import hashlib
import json
import math
from pathlib import Path

REV=Path(__file__).resolve().parent.parent
ROOT=REV.parents[1]
WORK=REV/'.work'
EVIDENCE=REV/'Evidence'

def read(name):
    return json.loads((WORK/(name+'.json')).read_text())

def record():
    EVIDENCE.mkdir(exist_ok=True)
    data=read('fusion')
    slicer=read('slicer')
    light=read('light')
    sweeps=read('sweeps')
    plate=read('sliced/result')
    guide=read('guide_mesh')
    access=read('access_mesh')
    project=read('project') if (WORK/'project.json').exists() else None
    if (WORK/'station_identity.json').exists() and (WORK/'station_toolpaths.json').exists():
        identity=read('station_identity')
        identity['sliced_quadrants']=read('station_toolpaths')
        (EVIDENCE/'Station identity and tape.json').write_text(json.dumps(identity,indent=2))
    files={
        'Model':REV/'V6 Rev 1 Mechanical.f3d',
        'Sliced project':REV/'Rev 1 H2D PETG.3mf',
        'Motherboard':ROOT/'Motherboard/Motherboard.kicad_pcb',
        'Daughterboard':ROOT/'Daughterboard/Daughterboard.kicad_pcb',
        'Registered host':REV.parent/'MicroLab/MicroLab Host.f3d',
        'Provider card template':REV.parent/'MicroLab/ISS300_Exp_Template.step',
        'Earlier cassette':REV.parent/'Fit/ISS26A General Fit.f3d',
    }
    manifest={key:hashlib.sha256(path.read_bytes()).hexdigest() for key,path in files.items()}
    line=lambda s: round(math.fsum(math.dist(p,q) for p,q in zip(s,s[1:])),3)
    for lead in data['leads']:
        lead['installed_length_mm']=line(lead['route'])
    summary={'source_sha256':manifest,'fusion_project':project,'fusion':data,'sweeps':sweeps['fits'],
             'optical_rays':light,'guide_mesh':guide,'access_mesh':access,'slicer':slicer,
             'slicer_warnings':[p.get('warning_message','') for p in plate['sliced_plates'] if p.get('warning_message')]}
    (EVIDENCE/'Results.json').write_text(json.dumps(summary,indent=2))
    with (EVIDENCE/'Clearance checks.csv').open('w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(('Operation','Samples','Interference samples','Distance mm','Distance method',
                         'Moving part','Other part','Offset mm','Witness points or overlap mm³'))
        for result in sweeps['fits']:
            exact=result['minimum_body_distance_mm']
            box=result['minimum_aabb_mm']
            position=exact or box or (None,'','',None)
            value,one,two,travel,*witness=position
            count=result['collision_count']
            if count:
                offset,moving,fixed,hit=result['collisions'][0]
                writer.writerow((result['operation'],result['n_samples'],count,'','Positive volume',
                                 moving,fixed,offset,hit))
            else:
                writer.writerow((result['operation'],result['n_samples'],count,value,
                                 'Fusion body' if exact else 'Bounding box lower bound',
                                 one,two,travel,witness[0] if witness else ''))
    with (EVIDENCE/'Print checks.csv').open('w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(('Printed component','Build axis in assembly frame','Slices with extrusion',
                         'First layer moves','Support moves','Longest bridge chord mm','Narrowest wall line mm',
                         'Central roof layer Z mm'))
        for name,details in sorted(slicer.items()):
            writer.writerow((name,data['prints'][name]['build_axis'],details['layer_count'],
                             details['first_layer_extrusions'],details['support_extrusions'],
                             details['longest_bridge_move_mm'],
                             details['minimum_wall_line_mm'],
                             ' / '.join(map(str,details.get('center_extrusion_layers_mm',[])))))
    with (EVIDENCE/'Iron approaches.csv').open('w',newline='') as stream:
        writer=csv.writer(stream)
        writer.writerow(('Contact','Assembly stage','Elevation deg','Yaw deg','Sampled reserve beyond 0.25 mm tool allowance',
                         'Limiting mesh or envelope','Witness position X Y Z mm','Native positive volume samples'))
        fmt={'staged_iron':('Before tower installation','J2 bench soldering'),
             'iron':('Towers installed','J2 solder contact'),
             'loaded_iron':('Detectors and combs installed','J2 loaded rework')}
        counts={item['operation']:item['collision_count'] for item in sweeps['fits']}
        for key,(stage,prefix) in fmt.items():
            for pin,entry in access[key].items():
                reserve,other,witness,_=entry
                elevation,yaw=access[key+'_angles_degrees'][pin]
                writer.writerow((pin,stage,elevation,yaw,round(reserve,5),other,witness,
                                 counts.get(f'{prefix} {pin}')))
    for state in dict.fromkeys(row['state'] for row in light):
        rows=[row for row in light if row['state']==state]
        print(state,sum(r['tested'] for r in rows),sum(r['clear'] for r in rows))
    print('Fusion reopened',data['reopened_solids'],'solids. Installed clashes:',data['overlaps'])
    print('Longest bridge:',max((details['longest_bridge_move_mm'],name)
                                 for name,details in slicer.items()))
    print('Narrow wall line:',min((details['minimum_wall_line_mm'],name)
        for name,details in slicer.items() if details['minimum_wall_line_mm'] is not None))
    print('Warnings:',summary['slicer_warnings'])
    print('Fits:',len(sweeps['fits']))
    for result in sweeps['fits']:
        print(result['operation'],result['collision_count'],
              (result['collisions'][0] if result['collisions'] else
               result['minimum_body_distance_mm'] or result['minimum_aabb_mm']))

if __name__=='__main__':
    record()
