"""Check the nominal assembly tools, the active projections and the factory conductor map."""
from pathlib import Path
import json
import math
import sys
import adsk.core as c
import adsk.fusion as f

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path[:0]=[str(REV/'Source'),str(REV.parent/'Rev 2 M2.5'/'Source'),str(REV.parent/'Rev 1'/'Source')]
import optics as o
import hardware25 as h
import geometry as g
from build3 import NAME
from check3 import nameprint

def run(_):
    app=c.Application.get()
    im=app.importManager
    doc=im.importToNewDocument(im.createFusionArchiveImportOptions(str(REV/(NAME+'.f3d'))))
    try:
        root=f.Design.cast(app.activeProduct).rootComponent
        parts={}
        for occ in root.allOccurrences:
            top=occ.fullPathName.split('+')[0].rsplit(':',1)[0]
            for i,b in enumerate(occ.bRepBodies):
                if not b.isSolid: continue
                if nameprint(top): parts[top]=g.BREP.copy(b)
                elif top[0].isdigit() or 'fasteners' in top or 'screws' in top: parts[top+' / '+b.name]=g.BREP.copy(b)
                elif ('routed assembly' in top or 'package envelopes' in top or 'Hand fitted' in top) and not any(t in occ.fullPathName.lower() for t in ('silkscreen','soldermask','_pads','_copper')):
                    parts[occ.fullPathName+':'+str(i)]=g.BREP.copy(b)
        allrows=[]
        board=json.loads((WORK/'footprints.json').read_text())
        rays={}
        separation={}
        for st,x,s,t,material in o.T:
            prefix=f'{st} '
            cy=s*o.Y
            lower=tuple(g.lower_routes(x,s,board['Motherboard'][f'D1{st}']))
            upper=tuple(o.leads(x,s,board['Daughterboard'][f'D{st}1']))
            _,_,bridge=o.station(x,s,lower,upper)
            projection=g.box(x-5,x+5,cy-5,cy+5,23.70,25.15)
            rays[st]=dict(bridge_area_mm2=round(g.intersection(bridge,projection)/1.20,5),lower_active_area_mm2=100,
                package_projection_mm2=round(math.pi*4.55**2,4),active_center_xy_mm=[x,cy],
                glass_reference_z_mm=o.FACE,lower_active_z_mm=10.10,sample_lower_z_mm=o.BASE,
                stock_upper_length_mm=38.1)
            active=g.box(x-1.8,x+1.8,cy-1.8,cy+1.8,10.101,28.41)
            rays[st]['upper_leg_overlap_with_normal_active_prism_mm3']={n:round(g.intersection(g.emit_path(p,.2),active),6) for n,p in upper}
            # Measure minimum surface separation on the actual fused lead sections.
            for (na,pa),(nb,pb) in ((upper[0],upper[1]),(upper[1],upper[2]),(upper[0],upper[2])):
                distance=app.measureManager.measureMinimumDistance(g.emit_path(pa,.2),g.emit_path(pb,.2))
                separation[f'S{st} pins {na} to {nb}']=round(distance.value*10,4)
            joints=dict(o.axes(x))
            if x==65: joints['Tower nose']=(o.TOWER_X[0],o.TOWER_Y,9.18,3.6)
            else: joints['Tower distal']=(o.TOWER_X[1],o.TOWER_Y,9.18,3.6)
            for joint,(ax,ay,seat,nt) in joints.items():
                jaw='Keeper' if joint=='Keeper' else joint
                blocks={}
                for kind,r,z0,z1 in (('driver',1.50,seat+2.50,seat+34.50),
                                      ('bit shoulder',2.75,seat+34.50,seat+49.50)):
                    tool=g.vertical(ax,s*ay,z0,z1,r)
                    hits=[]
                    for name,b in parts.items():
                        if name.endswith('M2.5 x 6') and name.startswith(prefix+'Station fasteners / '+jaw):continue
                        # The lower keeper is installed before the specimen, flange fork or rail.
                        if not joint.startswith('Tower') and ('Tower ' in name or name.startswith('M2.5 tower fasteners') or name=='Removable upper restraint'):continue
                        if joint=='Keeper' and name.startswith(prefix) and any(v in name for v in
                          ('Coupon rail','specimen','Flange fork','Rail M2.5','Rail captive','FDS100','Fork M2.5')): continue
                        if tool.boundingBox.intersects(b.boundingBox):
                            hit=g.intersection(tool,b)
                            if hit>.0005: hits.append([name,round(hit,5)])
                    blocks[kind]=hits
                allrows.append(dict(station=st,joint=joint,axis=[ax,s*ay],seat=seat,thread_start=nt,
                                    thread_length=4 if joint=='Keeper' else 2,tip=round(seat-6,3),
                                    nominal_thread_engagement_mm=round(min(seat,nt+(4 if joint=='Keeper' else 2))-max(seat-6,nt),3),
                                    tip_beyond_thread_mm=round(max(0.,nt-(seat-6)),3),tool_intersections=blocks))
        (WORK/'tools.json').write_text(json.dumps({'joints':allrows,'projection':rays,'lead_surface_gaps_mm':separation},indent=1))
    finally: doc.close(False)
