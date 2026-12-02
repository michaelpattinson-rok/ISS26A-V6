"""Read actual pad nets, drills, courtyards and position of all board footprints."""
from pathlib import Path
import json
import pcbnew as k

rev=Path(__file__).resolve().parents[1]
root=rev.parents[1]
data={}
for name in ('Motherboard','Daughterboard'):
    b=k.LoadBoard(str(root/name/(name+'.kicad_pcb')))
    def xy(p):
        return [round(k.ToMM(p.x)-(100 if name=='Motherboard' else 0),5),round((100 if name=='Motherboard' else 70)-k.ToMM(p.y),5)]
    data[name]={}
    for fp in b.GetFootprints():
        side=fp.GetLayer()
        bb=fp.GetCourtyard(k.B_CrtYd if side==k.B_Cu else k.F_CrtYd).BBox()
        if bb.GetWidth()==0: bb=fp.GetBoundingBox(False,False)
        a,z=xy(bb.GetOrigin()),xy(bb.GetEnd())
        data[name][fp.GetReference()]={'at':xy(fp.GetPosition()),'courtyard':[a[0],z[0],z[1],a[1]],
                    'models':[m.m_Filename for m in fp.Models()], 'side':'front' if side==k.F_Cu else 'back',
                    'unplated_drills':[{'center':xy(p.GetPosition()),'mm':[k.ToMM(p.GetDrillSize().x),k.ToMM(p.GetDrillSize().y)],
                                       'shape':'slot' if p.GetDrillShape()==k.PAD_DRILL_SHAPE_OBLONG else 'round',
                                       'angle_degrees':round(p.GetOrientation().AsDegrees(),4)}
                                       for p in fp.Pads() if p.GetAttribute()==k.PAD_ATTRIB_NPTH],
                    'pads':{p.GetNumber():{'at':xy(p.GetPosition()),'net':p.GetNetname(),'drill':k.ToMM(p.GetDrillSize().x)} for p in fp.Pads() if p.GetNumber()}}
(rev/'.work'/'footprints.json').write_text(json.dumps(data))
