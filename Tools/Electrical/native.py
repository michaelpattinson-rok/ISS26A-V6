"""Read only geometry adapter. Run using the matching KiCad bundle's Python."""
import json, os, sys
from pathlib import Path
import pcbnew as k
p=Path(sys.argv[1]); board=k.LoadBoard(str(p))
def bounds(box):
    return [k.ToMM(a) for a in (*box.GetOrigin(), *box.GetEnd())]
parts={}
for f in board.GetFootprints():
    models=[m.m_Filename for m in f.Models()]
    parts[f.GetReference()]={'bounds':bounds(f.GetBoundingBox(False,False)), 'value':f.GetValue(),
        'side':'back' if f.IsFlipped() else 'front','models':models,
        'missing_models':[m for m in models if not Path(os.path.expandvars(m.replace('${KIPRJMOD}',str(p.parent)))).exists()],
        'orientation_degrees':f.GetOrientationDegrees(),'library':str(f.GetFPID().GetLibItemName()),
        'pad_instances':sorted([[pad.GetNumber(),pad.GetNetname(),*[k.ToMM(c) for c in pad.GetPosition()]] for pad in f.Pads()]),
        'pads':{pad.GetNumber():[pad.GetNetname(),*[k.ToMM(c) for c in pad.GetPosition()]] for pad in f.Pads()}}
Path(sys.argv[2]).write_text(json.dumps({'bounds':bounds(board.GetBoardEdgesBoundingBox()),'parts':parts,
    'layers':board.GetCopperLayerCount()},indent=1))
