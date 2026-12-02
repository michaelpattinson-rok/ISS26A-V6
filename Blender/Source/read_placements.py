"""Read placement and land coordinates for the motherboard package proxies."""
from pathlib import Path
import json

import pcbnew as pcb

DEST = Path(__file__).resolve().parents[1]
REFS = {'F1','J4','U1','U2','U3','U4','U5','U6','U43','U44','RT1','RT2'}

def in_assembly(point):
    return point.x/1e6-100,100-point.y/1e6

board=pcb.LoadBoard(str(DEST.parent/'Motherboard/Motherboard.kicad_pcb'))
data={}
for ref in sorted(REFS):
    part=board.FindFootprintByReference(ref)
    data[ref]={
        'center':in_assembly(part.GetPosition()),
        'angle':part.GetOrientationDegrees(),
        'pads':[
            {'name':pad.GetNumber(),'center':in_assembly(pad.GetPosition()),
             'size':(pad.GetSize().x/1e6,pad.GetSize().y/1e6)}
            for pad in part.Pads()
        ],
    }
(DEST/'.work/placements.json').write_text(json.dumps(data,indent=2))
