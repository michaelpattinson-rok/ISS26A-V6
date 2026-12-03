"""Replay the issued trial toolpaths and J4 service gauge without reslicing a release."""
from hashlib import md5, sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import json
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import zipfile

AREA=Path(__file__).resolve().parents[1]
ROOT=AREA.parents[2]
REV=ROOT/'Mechanical/Rev 3'
TRIAL=AREA.parent/'Underside seal and spacing'


def archive_check(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        config=json.loads(z.read('Metadata/project_settings.config'))
        plates=ET.fromstring(z.read('Metadata/model_settings.config')).findall('plate')
        counts=[len(p.findall('model_instance')) for p in plates]
        digests={}
        for n in sorted(z.namelist()):
            if re.fullmatch(r'Metadata/plate_\d+\.gcode',n):
                data=z.read(n)
                assert md5(data).hexdigest().lower()==z.read(n+'.md5').decode().strip().lower()
                assert b'; CHANGE_LAYER' in data
                digests[Path(n).name]=sha256(data).hexdigest()
        assert len(counts)==len(digests) and min(counts)>0
        return dict(instances_per_plate=counts,gcode_sha256=digests,
                    settings={k:config[k] for k in ('printer_model','nozzle_diameter','layer_height',
                              'initial_layer_print_height','filament_type','filament_colour')})


def check_populated_parts(path):
    """Check the printable package list against both live assembly lists."""
    board_names = ('Motherboard', 'Daughterboard')
    expected = {}
    for board in board_names:
        with (ROOT / board / 'Factory CPL.csv').open(encoding='utf-8-sig') as f:
            expected[board] = {row['Designator']: ('factory', {'Top': 'front', 'Bottom': 'back'}[row['Layer']])
                               for row in csv.DictReader(f)}
    with (ROOT / 'Hand BOM.csv').open() as f:
        for row in csv.DictReader(f):
            if row['Manufacturer part'] in ('FDS100', 'FDS1010') or row['References'] in ('J1', 'Removable card'):
                continue
            for ref in row['References'].split(', '):
                assert ref not in expected[row['Board']]
                expected[row['Board']][ref] = ('hand', 'front')
    actual = {board: {} for board in board_names}
    with zipfile.ZipFile(path) as z:
        objects = ET.fromstring(z.read('Metadata/model_settings.config')).findall('object')
        for obj in objects:
            name = obj.find("metadata[@key='name']").get('value')
            board = {'V6 Motherboard': 'Motherboard', 'J4 MicroSD socket': 'Motherboard',
                     'V6 Daughterboard': 'Daughterboard', 'MicroSD card gauge': None}[name]
            for label in obj.findall("part/metadata[@key='name']"):
                match = re.fullmatch(r'(\w+)  .+  \((factory|hand), (front|back)\)', label.get('value'))
                if match:
                    ref, owner, side = match.groups()
                    assert board and ref not in actual[board], (name, ref)
                    actual[board][ref] = (owner, side)
    assert actual == expected, {b: sorted(actual[b].items() ^ expected[b].items()) for b in board_names}
    return {board: len(parts) for board, parts in actual.items()}


def check_card(work, path):
    # Use the version distributed with this print. These two reviewed modules
    # include the current fourth plate and its real deposited support geometry.
    sources={'inspect_boards.py':'640dc2d821fb1c93a912698a6cd66b501e53680655828a63ebfcb60dca8f51eb',
             'printxml.py':'243ead9c23e83baea062fcf2dee780d1312ab986100a33111d2cbcd34e65beff'}
    with zipfile.ZipFile(path) as z:
        for name,digest in sources.items():
            data=z.read('Auxiliaries/Others/Source/'+name)
            assert sha256(data).hexdigest()==digest
            (work/name).write_bytes(data)
        sys.path[:0]=[str(work),str(AREA.parent/'Board replicas')]
        import inspect_boards
        poses=ET.fromstring(z.read('3D/3dmodel.model')).findall('.//{*}item')
        settings=ET.fromstring(z.read('Metadata/model_settings.config'))
        board_id=next(o.get('id') for o in settings.findall('object')
                      if o.find("metadata[@key='name']").get('value')=='V6 Motherboard')
        pose=next(item for item in poses if item.get('objectid')==board_id)
        base=list(map(float,pose.get('transform').split()))[-3:]
        assert base==[110,155,0]
        origins={1:('Motherboard',base),3:('J4',(128.5,168.15,-.72)),4:('Card',(165,155,0))}
        layers={name:inspect_boards.plate_layers(z.read(f'Metadata/plate_{i}.gcode').decode(),origin)
                for i,(name,origin) in origins.items()}
        return inspect_boards.card_travel(layers,path)


def run():
    evidence=json.loads((TRIAL/'Evidence.json').read_text())
    release=json.loads((REV/'Evidence/Results.json').read_text())
    hashes={}
    for base,record in ((REV,release['sha256']),(TRIAL,evidence['trial_artifact_sha256'])):
        for rel,digest in record.items():
            assert sha256((base/rel).read_bytes()).hexdigest()==digest,(base,rel)
        hashes[base.name]=len(record)
    programs=dict()
    for path in (ROOT/'V6 Mech.3mf',ROOT/"V6 PCB's.3mf",*(TRIAL/'Print'/n for n in evidence['sliced_sections'])):
        programs[path.name]=archive_check(path)
    assert sum(programs['V6 Mech.3mf']['instances_per_plate'])==29
    assert programs["V6 PCB's.3mf"]['instances_per_plate']==[1,1,1,1]
    for name,report in programs.items():
        cfg=report['settings']
        assert cfg['printer_model']=='Bambu Lab H2D'
        if name=="V6 PCB's.3mf":
            assert set(cfg['nozzle_diameter'])=={'0.2'}
            assert cfg['layer_height']=='0.08' and cfg['initial_layer_print_height']=='0.1'
            report['matched_populated_packages']=check_populated_parts(ROOT/name)
        else:
            assert cfg['layer_height']==cfg['initial_layer_print_height']=='0.16'
            assert set(cfg['nozzle_diameter'])=={'0.4'} and cfg['filament_colour']==['#000000']
            assert cfg['filament_type']==(['PLA'] if name=='V6 Mech.3mf' else ['PETG'])
    with TemporaryDirectory(dir=AREA) as tmp:
        work=Path(tmp)
        (work/'Print').mkdir()
        (work/'.work').mkdir()
        (work/'.work/fit.json').write_text(json.dumps(evidence['fusion']))
        for file in (TRIAL/'Print').glob('*.3mf'):
            shutil.copyfile(file,work/'Print'/file.name)
        sys.path.insert(0,str(TRIAL/'Source'))
        import check_prints
        from record import print_checksums
        assert print_checksums(work)=={n:d for n,d in evidence['trial_artifact_sha256'].items() if n.startswith('Print/')}
        check_prints.FIT=work
        check_prints.run()
        sections=json.loads((work/'.work/print sections.json').read_text())
        assert sections==evidence['sliced_sections']
        probes=sum(len(part['sections']) for plate in sections.values() for part in plate.values())
        card=check_card(work,ROOT/"V6 PCB's.3mf")
    record=dict(release_hashes_matched=hashes,archives=programs,matched_trial_parts=[len(v) for v in sections.values()],
                matched_object_section_witnesses=probes,matched_slot_and_bore_layer_profiles=True,printed_card=card)
    (AREA/'Print checks.json').write_text(json.dumps(record,indent=1)+'\n')


if __name__=='__main__':
    run()
