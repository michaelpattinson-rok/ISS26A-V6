"""Prepare a separate insert plate with removable support for the frame and yoke overhangs."""
import json
import re
import xml.etree.ElementTree as ET
import zipfile

from slice_towers import REV, WORK, slice_plate
import slice as studio

ARCHIVE='Rev 2 Frames and Keepers H2D PETG.3mf'

def run():
    parts=sorted(p for p in (REV/'Print').glob('*.3mf')
                 if p.stem.endswith(('frame','yoke','keeper')))
    assert len(parts)==12
    candidate=slice_plate(ARCHIVE,parts,interior=True)
    with zipfile.ZipFile(candidate) as data:
        project=json.loads(data.read('Metadata/project_settings.config'))
        assert project['enable_support'] in (1,'1',True)
        model=ET.fromstring(data.read('Metadata/model_settings.config'))
        names={obj.get('id'):studio.values(obj)['name'] for obj in model.findall('object')}
        keys={int(studio.values(i)['identify_id']):names[studio.values(i)['object_id']]
              for i in model.findall('.//model_instance')}
        plates=[n for n in data.namelist() if re.fullmatch(r'Metadata/plate_\d+\.gcode',n)]
        assert len(plates)==1
        support=0
        printed={name:0 for name in names.values()}
        feature,obj='', ''
        for line in data.read(plates[0]).decode().splitlines():
            if line.startswith('; OBJECT_ID: '):
                obj=keys.get(int(line.split()[-1]),'')
            elif line.startswith('; FEATURE: '):
                feature=line[11:]
            elif line.startswith(('G1 ','G2 ','G3 ')):
                lookup=dict(studio.NUMBERS.findall(line.split(';',1)[0]))
                if float(lookup.get('E',0))<=0 or ('X' not in lookup and 'Y' not in lookup):
                    continue
                if 'Support' in feature:
                    support+=1
                elif obj:
                    printed[obj]+=1
        assert support and len(printed)==len(parts) and all(printed.values())
    report={'plates':len(plates),'support_moves':support,'extrusion_moves_by_part':printed}
    (WORK/'inserts.json').write_text(json.dumps(report,indent=2))
    candidate.replace(REV/ARCHIVE)
    print(report)

if __name__=='__main__':
    run()
