"""Export the current routed boards, preserving placement, legends, mask and pads."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import csv
import json
from pathlib import Path
import subprocess

REV=Path(__file__).resolve().parents[1]
ROOT=REV.parents[1]
WORK=REV/'.work'
CLI='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'

def export(name):
    board=ROOT/name/(name+'.kicad_pcb')
    digest=sha256(board.read_bytes()).hexdigest()
    origin='100x100mm' if name=='Motherboard' else '0x70mm'
    with (WORK/(name+'.log')).open('w') as out:
        subprocess.run([CLI,'pcb','export','step','--force','--subst-models','--no-dnp',
                        '--user-origin',origin,'--include-pads','--include-silkscreen',
                        '--include-soldermask','-o',str(WORK/(name+'.step')),str(board)],
                       check=True,stdout=out,stderr=subprocess.STDOUT)
    assert sha256(board.read_bytes()).hexdigest()==digest
    with (ROOT/name/'Factory CPL.csv').open(encoding='utf-8-sig') as f:
        refs=[row[0] for row in list(csv.reader(f))[1:] if row]
    return name,dict(sha256=digest,factory=refs)

if __name__=='__main__':
    WORK.mkdir(exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        manifest=dict(pool.map(export,['Motherboard','Daughterboard']))
    (WORK/'boards.json').write_text(json.dumps(manifest,indent=2))
