"""Slice paired fit configurations with Rev 3's H2D 0.4 mm PETG settings."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import zipfile
import xml.etree.ElementTree as ET

FIT=Path(__file__).resolve().parents[1]
MECH=FIT.parents[1]
WORK=FIT/'.work'
sys.dont_write_bytecode=True
TRIAL_PLATES=(
    ('Four station seals H2D PETG', [f'{s} {part}' for s in range(1,5)
                                    for part in ('Overlap frame 18.30','Overlap cap')]),
    ('Station 1 spacing H2D PETG', ['1 Overlap frame 17.30','1 Flange fork 17.30']),
)


def run():
    sys.path[:0]=[str(MECH/'Rev 2 M1.4'/'Source'),str(MECH/'Rev 1'/'Source')]
    import slice as studio
    from slice_m14 import check_archive
    studio.WORK=WORK
    studio.PRESETS['process']='0.16mm Standard @BBL H2D'
    settings=studio.configs()
    process=settings/'process.json'
    profile=json.loads(process.read_text())
    profile.update(layer_height='0.16',initial_layer_print_height='0.16',enable_support='1',
                   support_type='tree(auto)',support_on_build_plate_only='1',
                   support_top_z_distance='0.16',support_bottom_z_distance='0.16',
                   support_threshold_angle='32',brim_type='outer_only',brim_width='2',
                   filament_colour=['#000000'],wall_generator='arachne',detect_thin_wall='0',enable_arc_fitting='0')
    process.write_text(json.dumps(profile))
    fil=settings/'filament.json'
    material=json.loads(fil.read_text())
    material.update(filament_colour=['#000000'],default_filament_colour=['#000000'])
    fil.write_text(json.dumps(material))
    results={}
    for plate,names in TRIAL_PLATES:
        name=plate+'.3mf'
        cmd=[str(studio.STUDIO/'MacOS/BambuStudio'),'--datadir',str(WORK/'BambuData'),
             '--load-settings',str(settings/'machine.json')+';'+str(process),'--load-filaments',str(fil),
             '--load-defaultfila','--orient','0','--arrange','1','--slice','0','--outputdir',str(WORK),
             '--export-3mf',name,*[str(FIT/'Print'/(n+'.3mf')) for n in names]]
        with (WORK/(plate+'.log')).open('w') as log:
            subprocess.run(cmd,cwd=WORK,stdout=log,stderr=subprocess.STDOUT,check=True)
        info=check_archive(WORK/name,names,1)
        with zipfile.ZipFile(WORK/name) as z:
            cfg=json.loads(z.read('Metadata/project_settings.config'))
            assert cfg['printer_settings_id']=='Bambu Lab H2D 0.4 nozzle' and cfg['filament_colour']==['#000000']
            assert float(cfg['layer_height'])==float(cfg['initial_layer_print_height'])==.16
            assert {float(v) for v in cfg['nozzle_diameter']}=={.4}
            p=ET.fromstring(z.read('Metadata/slice_info.config')).find('plate')
            filaments=p.findall('filament')
            assert len(filaments)==1 and filaments[0].get('type')=='PETG'
            met={e.get('key'):e.get('value') for e in p.findall('metadata')}
            info.update(seconds=int(met['prediction']),grams=float(met['weight']),layer_height_mm=float(cfg['layer_height']),
                        first_layer_mm=float(cfg['initial_layer_print_height']),nozzle_mm=.4,filament='black PETG')
            assert met['outside']=='false' and all(o.get('skipped')=='false' for o in p.findall('object'))
            assert hashlib.md5(z.read('Metadata/plate_1.gcode')).hexdigest().upper()==z.read('Metadata/plate_1.gcode.md5').decode().strip().upper()
        (WORK/name).replace(FIT/'Print'/name)
        reopen=subprocess.run([cmd[0],'--datadir',str(WORK/'BambuData'),'--info',str(FIT/'Print'/name)],
                              cwd=WORK,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
        info['reopened_single_manifold_objects']=reopen.stdout.count('manifold = yes')
        assert info['reopened_single_manifold_objects']==len(names) and reopen.stdout.count('number_of_parts =  1')==len(names)
        results[name]=info
    (WORK/'slicing.json').write_text(json.dumps(results,indent=1))

if __name__=='__main__':run()
