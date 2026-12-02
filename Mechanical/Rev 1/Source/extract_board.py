from pathlib import Path
import json
import pcbnew as pcb
work=Path(__file__).resolve().parent.parent / ".work"
root=work.parents[2]
out={}
for name in ('Motherboard','Daughterboard'):
    fn=root/name/(name+'.kicad_pcb')
    b=pcb.LoadBoard(str(fn))
    data={}
    mother=name=='Motherboard'
    def xy(v):
        x,y=v
        return [round(x/1e6-(100 if mother else 0),5), round((100 if mother else 70)-y/1e6,5)]
    for fp in b.GetFootprints():
        ref=fp.GetReference()
        back=fp.GetLayer()==pcb.B_Cu
        cour=fp.GetCourtyard(pcb.B_CrtYd if back else pcb.F_CrtYd).BBox()
        box=fp.GetBoundingBox(False,False)
        if cour.GetWidth()>0: box=cour
        p,q=xy(box.GetOrigin()),xy(box.GetEnd())
        pads={}
        for pad in fp.Pads():
            n=pad.GetNumber()
            if not n: continue
            bb=pad.GetBoundingBox()
            a,z=xy(bb.GetOrigin()),xy(bb.GetEnd())
            pads[n]={"at":xy(pad.GetPosition()),"area":[a[0],z[0],z[1],a[1]],"net":pad.GetNetname(),"drill":[v/1e6 for v in pad.GetDrillSize()]}
        data[ref]={"value":fp.GetValue(),"at":xy(fp.GetPosition()),"side":"back" if back else "front","angle":fp.GetOrientationDegrees(),
                   "land":str(fp.GetFPID().GetLibItemName()),"courtyard":[p[0],q[0],q[1],p[1]],"pads":pads}
    out[name]=data
(work/'board_data.json').write_text(json.dumps(out,indent=2))
