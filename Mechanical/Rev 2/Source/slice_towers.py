"""Slice both inverted shells together on one support-free H2D plate."""
from collections import defaultdict
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path.insert(0,str(REV.parent/'Rev 1'/'Source'))
import slice as studio

ARCHIVE='Rev 2 Towers H2D PETG.3mf'
TOWERS=['Inverted tower 1','Inverted tower 2']

def inspect(path):
    shapes=defaultdict(list)
    stats={name:{'layers':set(),'first_layer':0,'bridge_moves':0,'longest_bridge_mm':0,
                 'support_moves':0} for name in TOWERS}
    with zipfile.ZipFile(path) as data:
        project=json.loads(data.read('Metadata/project_settings.config'))
        assert project['enable_support'] in (0,'0',False)
        model=ET.fromstring(data.read('Metadata/model_settings.config'))
        names={obj.get('id'):studio.values(obj)['name'] for obj in model.findall('object')}
        keys={int(studio.values(i)['identify_id']):names[studio.values(i)['object_id']]
              for i in model.findall('.//model_instance')}
        assert sorted(names.values())==TOWERS
        plates=[n for n in data.namelist() if re.fullmatch(r'Metadata/plate_\d+\.gcode',n)]
        assert len(plates)==1, plates
        point=(0,0)
        name,feature,level='', '',0.
        for line in data.read(plates[0]).decode().splitlines():
            if line.startswith('; OBJECT_ID: '):
                name=keys.get(int(line.split()[-1]),'')
            elif line.startswith('; Z_HEIGHT: '):
                level=round(float(line.split()[-1]),4)
            elif line.startswith('; FEATURE: '):
                feature=line[11:]
            elif line.startswith(('G0 ','G1 ','G2 ','G3 ')):
                words={k:float(v) for k,v in studio.NUMBERS.findall(line.split(';',1)[0])}
                new=words.get('X',point[0]),words.get('Y',point[1])
                if name in stats and words.get('E',0)>0 and new!=point:
                    d=stats[name]
                    d['layers'].add(level)
                    d['first_layer']+=level==.20
                    if level in (.20,.30,.40,.50):
                        shapes[name].append((level,point,new,feature))
                    if 'Support' in feature:
                        d['support_moves']+=1
                    if feature=='Bridge':
                        d['bridge_moves']+=1
                        distance=((new[0]-point[0])**2+(new[1]-point[1])**2)**.5
                        d['longest_bridge_mm']=max(distance,d['longest_bridge_mm'])
                point=new
    for d in stats.values():
        assert d['first_layer'] and len(d['layers'])>200 and not d['support_moves']
        d['layers']=len(d['layers'])
        d['longest_bridge_mm']=round(d['longest_bridge_mm'],3)
    return stats,shapes

def preview(paths):
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="670" viewBox="0 0 1200 670">',
         '<rect width="1200" height="670" fill="#f1f5f7"/>',
         '<g font-family="Arial, sans-serif" fill="#19313e">',
         '<text x="54" y="57" font-weight="700" font-size="32">Both towers on one plate</text>',
         '<text x="54" y="91" font-size="20">H2D · PETG Basic · 0.40 mm nozzle · supports off</text>']
    for k,(name,toolpaths) in enumerate(sorted(paths.items())):
        pts=[p for _,a,b,_ in toolpaths for p in (a,b)]
        x0,x1=min(p[0] for p in pts),max(p[0] for p in pts)
        y0,y1=min(p[1] for p in pts),max(p[1] for p in pts)
        x=54+550*k
        svg.append(f'<text x="{x}" y="142" font-size="25" font-weight="700">{name}</text>')
        for i,h in enumerate((.20,.30,.40,.50)):
            left=x+253*(i%2)
            top=167+221*(i//2)
            svg.append(f'<rect x="{left}" y="{top}" width="235" height="178" rx="8" fill="#dce7eb"/>')
            scale=min(215/(x1-x0),158/(y1-y0))
            cx,cy=(x0+x1)/2,(y0+y1)/2
            for level,a,b,feature in toolpaths:
                if level!=h:
                    continue
                def xy(p):
                    return left+117.5+scale*(p[0]-cx),top+89-scale*(p[1]-cy)
                m,n=xy(a)
                u,v=xy(b)
                color='#254859' if 'wall' in feature else '#2a8a71'
                svg.append(f'<path d="M{m:.1f},{n:.1f}L{u:.1f},{v:.1f}" stroke="{color}" stroke-width="1.2"/>')
            svg.append(f'<text x="{left}" y="{top+202}" font-size="17">Z {h:.2f} mm</text>')
    svg.append('</g></svg>')
    (REV/'Views'/'Tower roof toolpaths.svg').write_text(''.join(svg))

def slice_plate(archive, parts, *, interior=False):
    studio.WORK=WORK
    settings=studio.configs()
    if interior:
        process=settings/'process.json'
        config=json.loads(process.read_text())
        config.update(enable_support='1',support_type='tree(auto)',
                      support_on_build_plate_only='1',support_threshold_angle='32',
                      brim_type='outer_only',brim_width='3')
        process.write_text(json.dumps(config))
    out=WORK/'sliced'
    out.mkdir(exist_ok=True)
    command=[str(studio.STUDIO/'MacOS/BambuStudio'),'--datadir',str(WORK/'BambuData'),
             '--load-settings',f'{settings/"machine.json"};{settings/"process.json"}',
             '--load-filaments',str(settings/'filament.json'),'--load-defaultfila','--orient','0',
             '--arrange','1','--slice','0','--outputdir',str(out),'--export-3mf',archive]
    with (WORK/(archive+'.log')).open('w') as log:
        subprocess.run(command+[str(path) for path in parts],
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    return out/archive

def run():
    parts=[REV/'Print'/(name+'.3mf') for name in TOWERS]
    candidate=slice_plate(ARCHIVE,parts)
    results,paths=inspect(candidate)
    (WORK/'slicer.json').write_text(json.dumps(results,indent=2))
    preview(paths)
    candidate.replace(REV/ARCHIVE)
    print(results)

if __name__=='__main__':
    run()
