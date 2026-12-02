"""Slice the changed V6 support, tower, frame and fixture parts."""
import json
from pathlib import Path
import subprocess
import sys

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path[:0]=[str(REV.parent/'Rev 2 M1.4'/'Source'),str(REV.parent/'Rev 1'/'Source')]
from slice_m14 import check_archive
import slice as studio

INTERIOR=[name for i in range(1,5) for name in (
    f'{i} Bottom loaded optical frame',f'{i} FDS1010 sliding keeper',
    f'{i} Coupon yoke' if i<4 else '4 Open control yoke')]
PLATES=(
    ('M2.5 inverted towers H2D PETG',['Inverted tower 1','Inverted tower 2'],0),
    ('M2.5 frames and yokes H2D PETG',INTERIOR,1),
    ('M2.5 base and shutter H2D PETG',['Shared lower holder','Solder access shutter'],0),
    ('M2.5 bench and practice H2D PETG',['Upright bench nest M2.5','Central bracket M1.4'],0),
)

def run():
    studio.WORK=WORK
    out=WORK/'sliced'
    out.mkdir(exist_ok=True)
    findings={}
    for label,names,supports in PLATES:
        settings=studio.configs()
        if supports:
            process=settings/'process.json'
            cfg=json.loads(process.read_text())
            cfg.update(enable_support='1',support_type='tree(auto)',
                       support_on_build_plate_only='1',support_threshold_angle='32',
                       brim_type='outer_only',brim_width='3')
            process.write_text(json.dumps(cfg))
        def path(name):
            p=REV/'Print'/(name+'.3mf')
            return str(p if p.exists() else REV.parent/'Rev 2 M1.4'/'Print'/p.name)
        name=label+'.3mf'
        cmd=[str(studio.STUDIO/'MacOS/BambuStudio'),'--datadir',str(WORK/'BambuData'),
             '--load-settings',f'{settings/"machine.json"};{settings/"process.json"}',
             '--load-filaments',str(settings/'filament.json'),'--load-defaultfila','--orient','0',
             '--arrange','1','--slice','0','--outputdir',str(out),'--export-3mf',name]
        with (WORK/(label+'.log')).open('w') as log:
            subprocess.run(cmd+[path(p) for p in names],stdout=log,stderr=subprocess.STDOUT,check=True)
        result=check_archive(out/name,names,supports)
        (out/name).replace(REV/'Print'/name)
        findings[name]=result
        print(label,result)
    (WORK/'slicing.json').write_text(json.dumps(findings,indent=2))

if __name__=='__main__': run()
