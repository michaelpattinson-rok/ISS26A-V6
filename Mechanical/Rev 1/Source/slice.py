"""Slice every Rev 1 print model and report observed Bambu Studio toolpaths."""
from collections import defaultdict
import json
from math import hypot
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET
import zipfile

REV = Path(__file__).resolve().parent.parent
WORK = REV / '.work'
STUDIO = Path('/Applications/BambuStudio.app/Contents')
PROFILES = STUDIO / 'Resources/profiles/BBL'
OUT = WORK / 'sliced'
ARCHIVE = 'Rev 1 H2D PETG.3mf'
NUMBERS = re.compile(r'([XYE])(-?(?:\d+(?:\.\d*)?|\.\d+))')
PRESETS = {'machine': 'Bambu Lab H2D 0.4 nozzle',
           'process': '0.12mm Fine @BBL H2D',
           'filament': 'Bambu PETG Basic @BBL H2D 0.4 nozzle'}

def profile(kind, name):
    values = json.loads((PROFILES / kind / (name + '.json')).read_text())
    parent = values.pop('inherits', None)
    return {**profile(kind, parent), **values} if parent else values

def configs():
    settings = WORK / 'bambu-settings'
    settings.mkdir(exist_ok=True)
    for kind, name in PRESETS.items():
        record = profile(kind, name)
        if kind == 'process':
            record.update(layer_height='0.10', initial_layer_print_height='0.20',
                          enable_support='0', print_sequence='by layer', brim_type='no_brim',
                          wall_loops='3', sparse_infill_density='25%', bridge_speed=['22']*7,
                          curr_bed_type='Textured PEI Plate', filament_colour=['#1E1E1E'])
        if kind == 'filament':
            record['default_filament_colour'] = ['#1E1E1E']
            record['filament_colour'] = ['#1E1E1E']
        (settings / (kind + '.json')).write_text(json.dumps(record))
    return settings

def values(element):
    return {m.get('key'):m.get('value') for m in element.findall('metadata')}

def inspect(archive):
    from PIL import Image, ImageDraw, ImageFont
    results = {}
    lines = defaultdict(list)
    with zipfile.ZipFile(archive) as z:
        settings = json.loads(z.read('Metadata/project_settings.config'))
        assert settings['enable_support'] in (0, '0', False)
        model = ET.fromstring(z.read('Metadata/model_settings.config'))
        names = {obj.get('id'):values(obj)['name'] for obj in model.findall('object')}
        id_map = {int(values(ins)['identify_id']):names[values(ins)['object_id']]
                  for ins in model.findall('.//model_instance')}
        for name in names.values():
            results[name] = {'layers':set(), 'longest_bridge_move_mm':0,
                             'minimum_wall_line_mm':None, 'first_layer_extrusions':0,
                             'bridge_moves':0, 'support_extrusions':0}
        for gcode in sorted(p for p in z.namelist() if re.fullmatch(r'Metadata/plate_\d+\.gcode',p)):
            xx = yy = 0.0
            ident = ''
            feature = ''
            width = 0.
            level = None
            for line in z.read(gcode).decode().splitlines():
                if line.startswith('; OBJECT_ID: '):
                    ident = id_map.get(int(line.split()[-1]), '')
                elif line.startswith('; Z_HEIGHT: '):
                    level = round(float(line.split()[-1]), 4)
                elif line.startswith('; FEATURE: '):
                    feature = line[11:]
                elif line.startswith('; LINE_WIDTH: '):
                    width = float(line.split()[-1])
                elif line.startswith(('G1 ', 'G0 ', 'G2 ', 'G3 ')):
                    moves = dict(NUMBERS.findall(line.split(';',1)[0]))
                    nx, ny = float(moves.get('X',xx)), float(moves.get('Y',yy))
                    distance = hypot(nx-xx,ny-yy)
                    if ident and level is not None and float(moves.get('E',0))>0 and distance>.001:
                        data = results[ident]
                        if feature!='Custom':
                            data['layers'].add(level)
                        if 'Support' in feature:
                            data['support_extrusions'] += 1
                        if feature=='Bridge':
                            data['bridge_moves'] += 1
                            data['longest_bridge_move_mm'] = max(data['longest_bridge_move_mm'],distance)
                        if feature in ('Inner wall','Outer wall','Overhang wall') and width:
                            minimum = data['minimum_wall_line_mm']
                            data['minimum_wall_line_mm'] = min(width,minimum) if minimum else width
                        if level<=.6001 and ident.startswith(('Roof specimen','1 Aperture')):
                            lines[ident].append((level,xx,yy,nx,ny,feature,width))
                        if level==.20:
                            data['first_layer_extrusions'] += 1
                    xx,yy = nx,ny
    for name,data in results.items():
        data['layer_count'] = len(data['layers'])
        data['layers'] = sorted(data['layers'])
        assert data['layer_count'] and data['first_layer_extrusions'], name
        assert data['support_extrusions']==0, name
        data['longest_bridge_move_mm']=round(data['longest_bridge_move_mm'],3)
    out_view=REV/'Views'
    out_view.mkdir(exist_ok=True)
    proof=Image.new('RGB',(1170,760),'#f5f8fa')
    draw=ImageDraw.Draw(proof)
    regular='/System/Library/Fonts/Supplemental/Arial.ttf'
    bold='/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    font=lambda size,strong=False:ImageFont.truetype(bold if strong else regular,size)
    draw.text((35,27),'Roof specimens in Bambu Studio',fill='#172a38',font=font(32,True))
    draw.text((35,72),'H2D 0.4 mm nozzle  /  PETG Basic  /  supports off',fill='#385365',font=font(21))
    for col,name in enumerate(sorted(n for n in lines if n.startswith('Roof specimen'))):
        detail=lines[name]
        xs=[r[i] for r in detail for i in (1,3)]
        ys=[r[i] for r in detail for i in (2,4)]
        cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
        layers=sorted({row[0] for row in detail})
        x0=35+col*382
        draw.text((x0,128),name.replace('Roof specimen ','Nominal '),fill='#172a38',font=font(24,True))
        for i,z in enumerate(layers):
            left=x0+(i%2)*174
            top=177+(i//2)*180
            draw.rectangle((left,top,left+161,top+141),fill='#e7eff2')
            def p(x,y):
                return (left+80+(x-cx)*9.1,top+70-(y-cy)*9.1)
            for height,x,y,u,v,feature,width in detail:
                if height==z:
                    draw.line((p(x,y),p(u,v)),fill='#25816c' if 'wall' not in feature else '#354d5d',
                              width=max(1,round(9.1*width)))
            draw.text((left,top+145),f'Z {z:.2f} mm',fill='#385365',font=font(16))
        center=[layer for layer in layers if any(
            row[0]==layer and min(row[1],row[3])-.3<=cx<=max(row[1],row[3])+.3
            and min(row[2],row[4])-.3<=cy<=max(row[2],row[4])+.3 for row in detail)]
        results[name]['center_extrusion_layers_mm']=center
    proof.save(out_view/'Roof toolpaths.png')
    return results

def main():
    settings = configs()
    OUT.mkdir(exist_ok=True)
    parts = sorted((REV / 'Print').glob('*.3mf'))
    if not parts:
        raise RuntimeError('Fusion has not exported the oriented print models')
    command = [str(STUDIO/'MacOS/BambuStudio'),'--datadir',str(WORK/'BambuData'),
               '--load-settings',f'{settings / "machine.json"};{settings / "process.json"}',
               '--load-filaments',str(settings/'filament.json'),'--load-defaultfila',
               '--orient','0','--arrange','1','--slice','0','--outputdir',str(OUT),
               '--export-3mf',ARCHIVE]
    subprocess.run(command+list(map(str,parts)),check=True)
    candidate=OUT/ARCHIVE
    results=inspect(candidate)
    assert len(results)==len(parts),(len(results),len(parts))
    (WORK/'slicer.json').write_text(json.dumps(results,indent=2))
    candidate.replace(REV/ARCHIVE)
    print(f'Sliced {len(results)} parts; no support extrusions.')
    for part,d in sorted(results.items(),key=lambda row:row[1]['longest_bridge_move_mm'],reverse=True):
        print(part,d['layer_count'],d['longest_bridge_move_mm'],d.get('center_extrusion_layers_mm',''))

if __name__=='__main__':
    main()
