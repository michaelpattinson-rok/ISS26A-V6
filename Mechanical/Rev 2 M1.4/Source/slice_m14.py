"""Slice the changed instrument parts and fixtures on separate H2D plates."""
import collections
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

def check_archive(path,expected,supports):
    with zipfile.ZipFile(path) as data:
        assert data.testzip() is None
        project=json.loads(data.read('Metadata/project_settings.config'))
        assert int(project['enable_support'])==supports
        model=ET.fromstring(data.read('Metadata/model_settings.config'))
        names={o.get('id'):studio.values(o)['name'] for o in model.findall('object')}
        keys={int(studio.values(i)['identify_id']):names[studio.values(i)['object_id']]
              for i in model.findall('.//model_instance')}
        assert set(names.values())==set(expected),(names,expected)
        plates=[n for n in data.namelist() if re.fullmatch(r'Metadata/plate_\d+\.gcode',n)]
        assert len(plates)==1
        printed=collections.Counter()
        support_moves=0
        obj,feature='', ''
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
                    support_moves+=1
                elif obj:
                    printed[obj]+=1
        assert set(printed)==set(expected),(printed,expected)
        if not supports:
            assert not support_moves
        return {'plates':1,'support_moves':support_moves,'extrusions':dict(printed)}

def run():
    studio.WORK=WORK
    reports={}
    for label,parts,supports in (
            ('M1.4 instrument supports H2D PETG',['Shared lower holder','Removable upper restraint'],0),
            ('M1.4 practice and bench H2D PETG',['Central bracket M1.4','Upright bench nest M1.4'],0),
            ('M1.4 inverted towers H2D PETG',['Inverted tower 1','Inverted tower 2'],0)):
        settings=studio.configs()
        output=WORK/'sliced'
        output.mkdir(exist_ok=True)
        archive=label+'.3mf'
        command=[str(studio.STUDIO/'MacOS/BambuStudio'),'--datadir',str(WORK/'BambuData'),
                 '--load-settings',f'{settings/"machine.json"};{settings/"process.json"}',
                 '--load-filaments',str(settings/'filament.json'),'--load-defaultfila','--orient','0',
                 '--arrange','1','--slice','0','--outputdir',str(output),'--export-3mf',archive]
        def path(name):
            changed=REV/'Print'/(name+'.3mf')
            return changed if changed.exists() else REV.parent/'Rev 2'/'Print'/changed.name
        with (WORK/(label+'.log')).open('w') as log:
            subprocess.run(command+[str(path(name)) for name in parts],
                           stdout=log,stderr=subprocess.STDOUT,check=True)
        record=check_archive(output/archive,parts,supports)
        reports[archive]=record
        (output/archive).replace(REV/'Print'/archive)
        print(label,record)
    (WORK/'slicing.json').write_text(json.dumps(reports,indent=2))

if __name__=='__main__': run()
