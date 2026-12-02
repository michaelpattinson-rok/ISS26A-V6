"""Sweep kit fasteners through their actual assembly stages and measure four corner capture."""
from pathlib import Path
import json
import sys
import adsk.core as c
import adsk.fusion as f
REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path[:0]=[str(REV/'Source'),str(REV.parent/'Rev 2 M2.5'/'Source'),str(REV.parent/'Rev 1'/'Source')]
import geometry as g
import optics as o
import hardware25 as h
from check3 import nameprint
from build3 import NAME

def run(_):
    app=c.Application.get()
    im=app.importManager
    doc=im.importToNewDocument(im.createFusionArchiveImportOptions(str(REV/(NAME+'.f3d'))))
    try:
        root=f.Design.cast(app.activeProduct).rootComponent
        ins={}
        for occ in root.allOccurrences:
            top=occ.fullPathName.split('+')[0].rsplit(':',1)[0]
            for i,b in enumerate(occ.bRepBodies):
                if not b.isSolid:continue
                if nameprint(top): n=top
                elif (top[:1].isdigit() or top in ('M1.4 PCB screws and captive nuts','M2.5 tower fasteners')): n=top+' / '+b.name
                else: continue
                ins[n]=g.BREP.copy(b)
        results=[]
        loading=[]
        def sweep(label,solid,against,vector,distances):
            hits=[]
            for dist in distances:
                moving=g.located(solid,g.translation(*(d*dist for d in vector)))
                for name in against:
                    b=ins[name]
                    if not moving.boundingBox.intersects(b.boundingBox):continue
                    v=g.intersection(moving,b)
                    if v>.0005:hits.append([name,dist,round(v,5)])
            results.append(dict(check=label,samples=len(distances),hits=len(hits),witnesses=hits[:8]))
        for st,x,s,t,mat in o.T:
            d=o.previous.lead_end(x)
            pre=str(st)+' '
            frame=pre+'Sensor frame'
            for j,(ax,ay,seat,nut) in {**o.axes(x),'Tower':(o.TOWER_X[0 if x==65 else 1],o.TOWER_Y,h.TOWER_SEAT,h.TOWER_NUT)}.items():
                sn=f'Tower {ax:.1f} {s:+d} M2.5 x 6' if j=='Tower' else j+' M2.5 x 6'
                fixed=[]
                for n in ins:
                    if n.endswith(' / '+sn) or n=='Removable upper restraint':continue
                    if j!='Tower' and (n.startswith('Tower ') or n.startswith('M2.5 tower fasteners')):continue
                    if j=='Keeper' and n.startswith(pre) and any(v in n for v in ('Coupon rail','specimen','Flange fork','Rail M2.5','Rail captive','FDS100','Fork M2.5')):continue
                    fixed.append(n)
                screw=h.screw25(s,ax,ay,0,'Z',seat,-1,6)
                sweep(f'S{st} {j} screw',screw,fixed,(0,0,1),(.22,1.2,2.8,4.3,6,8.5,12,16,19,23,27,32))
                if j=='Keeper':
                    threaded=g.subtract(g.vertical(ax,s*ay,nut,nut+4,2),g.vertical(ax,s*ay,nut-.1,nut+4.1,1.26))
                    sweep(f'S{st} {j} insert seating',threaded,[frame],(0,0,-1),(.25,1,2,4,6))
                else:
                    thread=h.nut25(s,ax,ay,0,'Z',nut)
                    supported=[frame] if j in ('Fork','Rail') else ['Shared lower holder']
                    sweep(f'S{st} {j} nut loading',thread,supported,(-d,0,0) if j=='Frame' else (0,s,0),(.25,1,2,3,4,5,6,8))
            if t:
                material=ins[pre+mat+' specimen / '+pre+mat+' specimen']
                obstacles=[name for name in ins if name.startswith(pre) and name not in (pre+'Coupon rail',pre+mat+' specimen / '+pre+mat+' specimen') and 'Rail ' not in name and 'tape' not in name.lower()]
                sweep(f'S{st} specimen past wired detectors',material,obstacles,(0,s,0),(0,.18,1,2,4,6,8,10,12,14,16))
                for offset in (0,2,4,6,8,10,12,14,16):
                    moved=g.located(material,g.translation(0,s*offset,-.02))
                    bearing=[]
                    for left,right in ((x-8,x),(x,x+8)):
                        half=g.BREP.copy(moved)
                        g.operation(half,g.box(left,right,-48,48,12,23),f.BooleanTypes.IntersectionBooleanType)
                        bearing.append(round(g.intersection(half,ins[frame])/.02,4))
                    loading.append({'station':st,'outboard_offset_mm':offset,'two_sides_contact_area_mm2_at_0p02_mm_probe':bearing})
                lift=g.located(material,g.translation(0,0,.23))
                # Examine independent quadrants so two or three good stops cannot pass a four corner test.
                corners=[]
                for k in (-1,1):
                    for side,name in ((-1,frame),(1,pre+'Coupon rail')):
                        block=g.BREP.copy(lift)
                        a,b=sorted((x,x+k*8))
                        y0,y1=sorted((s*o.Y,s*(o.Y+side*8)))
                        g.operation(block,g.box(a,b,y0,y1,13,23),f.BooleanTypes.IntersectionBooleanType)
                        corners.append(round(g.intersection(block,ins[name]),5))
                results.append(dict(check=f'S{st} upper stops at 0.23 mm lift',contact_volumes=corners))
        (WORK/'loading_support.json').write_text(json.dumps(loading,indent=1))
        (WORK/'hardware.json').write_text(json.dumps(results,indent=1))
    finally:doc.close(False)
