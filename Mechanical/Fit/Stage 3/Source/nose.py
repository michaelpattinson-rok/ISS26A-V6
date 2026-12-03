"""Derive a passive 22 mm nose witness from the routed production motherboard."""
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5
import pcbnew as k

AREA = Path(__file__).resolve().parents[1]
ROOT = AREA.parents[2]
NAME = 'Host nose coupon.kicad_pcb'
REAR = k.FromMM(122)  # 22 mm from the production nose, beyond both guide transitions.


def uid(name):
    return k.KIID(str(uuid5(NAMESPACE_URL, 'ISS26A-V6/passive-nose/'+name)))


def build(dest):
    source=k.LoadBoard(str(ROOT/'Motherboard/Motherboard.kicad_pcb'))
    out=k.BOARD()
    out.SetCopperLayerCount(source.GetCopperLayerCount())
    out.GetDesignSettings().SetBoardThickness(source.GetDesignSettings().GetBoardThickness())
    out.GetDesignSettings().SetAuxOrigin(source.GetDesignSettings().GetAuxOrigin())
    header=k.FOOTPRINT(source.FindFootprintByReference('J1'))
    for pad in header.Pads():
        pad.SetNetCode(0)
    out.Add(header)
    ends=[]
    for edge in source.GetDrawings():
        if edge.GetLayer()!=k.Edge_Cuts:continue
        a,b=edge.GetStart(),edge.GetEnd()
        if min(a.x,b.x)>=REAR:continue
        copy=k.PCB_SHAPE(out)
        copy.SetShape(edge.GetShape())
        if edge.GetShape()==k.SHAPE_T_ARC:
            copy.SetArcGeometry(a,edge.GetArcMid(),b)
        else:
            assert edge.GetShape()==k.SHAPE_T_SEGMENT
            copy.SetStart(a)
            copy.SetEnd(b)
        copy.SetLayer(k.Edge_Cuts)
        copy.SetWidth(edge.GetWidth())
        copy.SetUuid(edge.m_Uuid)
        if max(a.x,b.x)>REAR:
            assert a.y==b.y and edge.GetShape()==k.SHAPE_T_SEGMENT
            cut=k.VECTOR2I(REAR,a.y)
            if a.x>REAR:copy.SetStart(cut)
            else:copy.SetEnd(cut)
            ends.append(cut)
        out.Add(copy)
    assert len(ends)==2
    closing=k.PCB_SHAPE(out)
    closing.SetShape(k.SHAPE_T_SEGMENT)
    closing.SetLayer(k.Edge_Cuts)
    closing.SetStart(ends[0]);closing.SetEnd(ends[1])
    closing.SetWidth(k.FromMM(.05));closing.SetUuid(uid('rear cut'))
    out.Add(closing)
    def legend(msg,x,y,back,size):
        t=k.PCB_TEXT(out)
        t.SetText(msg);t.SetTextSize(k.VECTOR2I(k.FromMM(size),k.FromMM(size)))
        t.SetTextThickness(k.FromMM(.15));t.SetLayer(k.B_SilkS if back else k.F_SilkS)
        t.SetMirrored(back);t.SetPosition(k.VECTOR2I(k.FromMM(x),k.FromMM(y)))
        t.SetUuid(uid(f'{back}/{msg}'));out.Add(t)
    for pad in header.Pads():
        pin=int(pad.GetNumber());back=bool(pin%2)
        label={17:'17 KEY',18:'18 GND'}.get(pin,str(pin))
        legend(label,108.5 if pin in (17,18) else 107,k.ToMM(pad.GetPosition().y),back,.84)
    for back in (False,True):
        legend('NO POWER',115.8,95,back,.9)
        legend('V6 NOSE',115.8,99,back,.9)
        legend('ISOLATED',115.8,103,back,.9)
    assert k.SaveBoard(str(dest),out)


if __name__=='__main__':
    build(AREA/NAME)
