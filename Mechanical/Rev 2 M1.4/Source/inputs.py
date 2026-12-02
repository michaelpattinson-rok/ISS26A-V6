"""Read the five routed boards and export their native bare board STEP geometry."""
import hashlib
import json
from pathlib import Path
import subprocess

import pcbnew as pcb

REV=Path(__file__).resolve().parents[1]
ROOT=REV.parents[1]
WORK=REV/'.work'
JOINT=ROOT/'Mechanical'/'Fit'/'Joint coupon'
KICAD='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
BOARDS={
    'Motherboard':ROOT/'Motherboard'/'Motherboard.kicad_pcb',
    'Daughterboard':ROOT/'Daughterboard'/'Daughterboard.kicad_pcb',
    'Base coupon':JOINT/'Base coupon.kicad_pcb',
    'Base coupon 2.30 mm':JOINT/'Base coupon 2.30 mm.kicad_pcb',
    'Upright coupon':JOINT/'Upright coupon.kicad_pcb',
}
MOUNTS={
    'Motherboard':{f'H{i}' for i in range(1,9)},
    'Daughterboard':{f'M{i}' for i in range(1,5)},
    'Base coupon':{f'H{i}' for i in range(1,5)},
    'Base coupon 2.30 mm':{f'H{i}' for i in range(1,5)},
    'Upright coupon':{'H1','H2'},
}

def mm(vector):
    return [round(v/1e6,6) for v in vector]

def read(name,path):
    board=pcb.LoadBoard(str(path))
    mount={}
    joint={}
    for fp in board.GetFootprints():
        ref=fp.GetReference()
        if ref in MOUNTS[name]:
            pads=list(fp.Pads())
            assert len(pads)==1 and pads[0].GetAttribute()==pcb.PAD_ATTRIB_NPTH,(name,ref)
            pad=pads[0]
            size=mm(pad.GetDrillSize())
            want=[2.2,1.6] if ref=='M4' else [1.6,1.6]
            assert size==want,(name,ref,size)
            if ref=='M4':
                assert pad.GetOrientationDegrees()%180==0
            mount[ref]={'native_mm':mm(pad.GetPosition()), 'drill_mm':size}
        if ('coupon' in name.lower() and ref in ('J1','J2')) or (
                name=='Motherboard' and ref=='J2') or (name=='Daughterboard' and ref=='J1'):
            joint[ref]={pad.GetNumber():mm(pad.GetPosition()) for pad in fp.Pads() if pad.GetNumber()}
    assert mount.keys()==MOUNTS[name],(name,mount)
    finished=board.GetDesignSettings().GetBoardThickness()/1e6
    assert finished==1.6,(name,finished)
    result={'source':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'board_thickness_mm':finished,'mounts':mount,'joint':joint}
    with (WORK/(name+'.log')).open('w') as log:
        subprocess.run([KICAD,'pcb','export','step','--force','--board-only','--user-origin','0x0',
                        '--output',str(WORK/(name+'.step')),str(path)],
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    return result

def run():
    WORK.mkdir(exist_ok=True)
    data={name:read(name,path) for name,path in BOARDS.items()}
    (WORK/'boards.json').write_text(json.dumps(data,indent=2)+'\n')
    for name,info in data.items():
        print(name,info['mounts'])
        print('Pin 1', {k:m.get('1') for k,m in info['joint'].items()})

if __name__=='__main__': run()
