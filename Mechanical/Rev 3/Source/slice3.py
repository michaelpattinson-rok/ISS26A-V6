"""Make and inspect the H2D projects from the 29 individual station and enclosure prints."""
from pathlib import Path
import json
import sys
import subprocess
REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path[:0]=[str(REV.parent/'Rev 2 M1.4'/'Source'),str(REV.parent/'Rev 1'/'Source')]
from slice_m14 import check_archive
import slice as studio

def run(plate_labels=None):
    studio.WORK=WORK
    out=WORK/'sliced'
    out.mkdir(exist_ok=True)
    plates=[('Twin towers',['Tower 1 and 3','Tower 2 and 4'],False),
            ('Station frames',[f'{i} Sensor frame' for i in range(1,5)],True),
            ('Retainers and guides',[f'{i} {n}' for i in range(1,5) for n in ('Flange fork','Ceramic keeper','Coupon rail','Upper lead cap','Lower wire cap')],True),
            ('PCB holder and closures',['Shared lower holder','Removable upper restraint','Solder access shutter'],True)]
    result={} if plate_labels is None else json.loads((WORK/'slicing.json').read_text())
    for label,names,support in plates:
        if plate_labels is not None and label not in plate_labels:continue
        settings=studio.configs()
        p=settings/'process.json'
        cfg=json.loads(p.read_text())
        if support:
            cfg.update(enable_support='1',support_type='tree(auto)',support_on_build_plate_only='1',
                       support_threshold_angle='32',brim_type='outer_only',brim_width='2')
        cfg['detect_thin_wall']='1'
        if label=='Twin towers':
            cfg.update(wall_generator='classic',detect_thin_wall='0',outer_wall_line_width='0.38',inner_wall_line_width='0.40',seam_gap='0%')
        p.write_text(json.dumps(cfg))
        name='Rev 3 '+label+' H2D PETG.3mf'
        cmd=[str(studio.STUDIO/'MacOS/BambuStudio'),'--datadir',str(WORK/'BambuData'),'--load-settings',
             str(settings/'machine.json')+';'+str(p),'--load-filaments',str(settings/'filament.json'),
             '--load-defaultfila','--orient','0','--arrange','1','--slice','0','--outputdir',str(out),'--export-3mf',name]
        log=WORK/(label+'.log')
        with log.open('w') as lf:
            subprocess.run(cmd+[str(REV/'Print'/(n+'.3mf')) for n in names],stdout=lf,stderr=subprocess.STDOUT,check=True)
        info=check_archive(out/name,names,int(support))
        info['slicer_messages']=[line.strip()[-300:] for line in log.read_text(errors='replace').splitlines()
                                 if any(t in line.lower() for t in ('floating','warning:','[warning]','[error]','empty layer','unsupported'))][-18:]
        assert not info['slicer_messages'],(label,info['slicer_messages'])
        (out/name).replace(REV/'Print'/name)
        result[name]=info
        (WORK/'slicing.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__': run()
