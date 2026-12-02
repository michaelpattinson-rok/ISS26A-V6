"""Reopen the editable artifact, test installed envelopes and sample the assembly motions."""
from pathlib import Path
import itertools
import json
import math
import sys
import traceback
import adsk.core as c
import adsk.fusion as f

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path[:0]=[str(REV/'Source'),str(REV.parent/'Rev 2 M2.5'/'Source'),str(REV.parent/'Rev 1'/'Source')]
import build as base
import geometry as g
import optics as o
from build3 import NAME
from printmesh3 import weld

def nameprint(name):
    return (name in ('Shared lower holder','Removable upper restraint','Solder access shutter') or
            name.startswith('Tower ') or (name[:1].isdigit() and name[2:] in o.NAMES))

def simple_bounds(b):
    bb=b.boundingBox
    return tuple(v*10 for p in (bb.minPoint,bb.maxPoint) for v in (p.x,p.y,p.z))

def run(_,print_selection=None):
    app=c.Application.get()
    im=app.importManager
    doc=im.importToNewDocument(im.createFusionArchiveImportOptions(str(REV/(NAME+'.f3d'))))
    try:
        root=f.Design.cast(app.activeProduct).rootComponent
        design=f.Design.cast(app.activeProduct)
        native_results=[]
        comps={occ.component.name:occ.component for occ in root.occurrences}
        for st,x,s,t,mat in o.T:
            label=f'S{st}_coupon_thickness' if t else 'S4_control_pocket_height'
            p=design.userParameters.itemByName(label)
            before=p.expression
            def stops():
                return [comps[f'{st} '+part].features.extrudeFeatures.itemByName('Two diagonal upper stops').startExtent.offset.value*10 for part in ('Sensor frame','Coupon rail')]
            def engraving():
                sk=comps['Tower '+('1 and 3' if s<0 else '2 and 4')].sketches.itemByName(f'Station {st} identification')
                return [txt.textParameter.textValue for txt in sk.sketchTexts]
            a0=stops()
            l0=engraving()
            p.expression=f'{p.value*10+.25:.5f} mm'
            assert design.computeAll()
            a1=stops()
            l1=engraving()
            if t:
                thickness=g.bounds(comps[f'{st} {mat} specimen'].bRepBodies.item(0))
                assert abs(thickness[1][2]-thickness[0][2]-t-.25)<.0002
            assert l0==l1==[mat]
            assert all(abs(b-a-.25)<1e-5 for a,b in zip(a0,a1))
            p.expression=before
            assert design.computeAll() and engraving()==l0
            native_results.append(dict(station=st,pocket_before=a0,pocket_trial=a1,legend_before=l0,legend_trial=l1))
        (WORK/'parameter_test.json').write_text(json.dumps(native_results,indent=1))
        core_drills={}
        routed=json.loads((WORK/'footprints.json').read_text())
        allparts={}
        board={}
        additional_board={}
        host={}
        opened={}
        printed={}
        optical={}
        for occ in root.allOccurrences:
            path=occ.fullPathName
            name=occ.component.name
            top=path.split('+')[0].rsplit(':',1)[0]
            for idx,body in enumerate(occ.bRepBodies):
                if not body.isSolid: continue
                key=top if nameprint(top) else (top+' / '+body.name)
                if top=='MicroLab Host' or top in base.MGMT_NAMES:
                    host[path+str(idx)]=body
                    continue
                if 'routed assembly' in top or 'package envelopes' in top or 'Hand fitted' in top:
                    if '_PCB:' in path:
                        identity='Motherboard' if top.startswith('Motherboard') else 'Daughterboard'
                        rows={}
                        for ref,fp in routed[identity].items():
                            if ref not in (['H'+str(i) for i in range(1,9)] if identity=='Motherboard' else ['M1','M2','M3','M4']):continue
                            hole,=fp['unplated_drills']
                            x,y=hole['center']
                            rx,ry=[v/2 for v in hole['mm']]
                            def state(dx,dy):
                                pt=g.point(x+dx,y+dy,-.8) if identity=='Motherboard' else g.point(x+dx,0.,y+dy)
                                return body.pointContainment(pt)
                            empty=f.PointContainment.PointOutsidePointContainment
                            filled=f.PointContainment.PointInsidePointContainment
                            assert all(state(dx,dy)==empty for dx,dy in ((0,0),(rx-.06,0),(-rx+.06,0),(0,ry-.06),(0,-ry+.06))),ref
                            assert all(state(dx,dy)==filled for dx,dy in ((rx+.12,0),(-rx-.12,0),(0,ry+.12),(0,-ry-.12))),ref
                            rows[ref]={'void_points':5,'adjacent_material_points':4,'drill_mm':hole['mm']}
                        core_drills[identity]=rows
                    if not any(v in path.lower() for v in ('silkscreen','soldermask','_pads','_copper','paste')):
                        board[path+':'+str(idx)]=body
                        if 'package envelopes' in top or 'Hand fitted' in top:
                            additional_board[body.name]=base.mesh(body)
                    continue
                opened[key]=dict(volume_mm3=round(body.volume*1000,5),bounds_mm=g.bounds(body))
                allparts[key]=body
                if nameprint(top):
                    assert body.lumps.count==1,(key,body.lumps.count)
                    printed[key]=body
        assert len(core_drills['Motherboard'])==8 and len(core_drills['Daughterboard'])==4
        (WORK/'native_drills.json').write_text(json.dumps(core_drills,indent=1))
        (WORK/'opened.json').write_text(json.dumps({'instrument':opened,'registered_host_solids':len(host),'board_screen_solids':len(board)}))
        assert len(printed)==29 and len(host)==98,sorted(printed)
        (WORK/'board_additions.json').write_text(json.dumps(additional_board,separators=(',',':')))
        parts={n:g.BREP.copy(b) for n,b in allparts.items()}
        board={n:g.BREP.copy(b) for n,b in board.items()}
        boxes={n:simple_bounds(b) for d in (parts,board) for n,b in d.items()}
        def intersect(n,m,v=(0,0,0),a=None):
            if a is None: a=parts[n]
            b=parts[m] if m in parts else board[m]
            aa=boxes[n]
            bb=boxes[m]
            if any(min(aa[i+3]+v[i],bb[i+3])-max(aa[i]+v[i],bb[i])<.00007 for i in range(3)): return 0
            if any(v): a=g.located(a,g.translation(*v))
            return max(0,g.intersection(a,b))
        clashes=[]
        pairs=0
        names=list(parts)
        for i,n in enumerate(names):
            for m in names[i+1:]:
                if n not in printed and m not in printed and (n.split(' / ')[0]==m.split(' / ')[0]): continue
                pairs+=1
                vol=intersect(n,m)
                if vol>.0005: clashes.append((n,m,round(vol,5)))
            if n in printed or 'formed leg' in n or 'jacket' in n or 'fastener' in n.lower():
                for m in board:
                    vol=intersect(n,m)
                    pairs+=1
                    if vol>.0005: clashes.append((n,m,round(vol,5)))
        (WORK/'installed.json').write_text(json.dumps(dict(pairs=pairs,clashes=clashes),indent=1))
        sources={n:b for n,b in allparts.items() if nameprint(n) or 'tape' in n.lower() or 'fastener' in n.lower() or 'screws' in n}
        for n,b in sources.items(): optical[n]=base.mesh(b)
        (WORK/'optical_mesh.json').write_text(json.dumps(optical,separators=(',',':')))
        payload_mesh={n:base.mesh(b) for n,b in allparts.items() if ('Detector packages and conductors' in n or 'specimen' in n)}
        (WORK/'beam_mesh.json').write_text(json.dumps(payload_mesh,separators=(',',':')))
        motion=[]
        def check(label,moving,fixed,vec,steps):
            witness=[]
            for d in steps:
                dv=tuple(i*d for i in vec)
                for n in moving:
                    for m in fixed:
                        if n==m: continue
                        vol=intersect(n,m,dv)
                        if vol>.0005: witness.append([n,m,d,round(vol,5)])
            motion.append({'label':label,'samples':len(steps),'pairs':len(moving)*len(fixed),'hits':len(witness),'witnesses':witness[:15]})
        for side in (-1,1):
            tower='Tower '+('1 and 3' if side<0 else '2 and 4')
            fixed=[n for n in parts if n not in (tower,'Solder access shutter','Removable upper restraint') and
                   'M2.5 tower fasteners' not in n and 'M1.4 PCB screws' not in n]
            check(tower+' vertical loading',[tower],fixed+list(board),(0,0,1),(.15,)+tuple(i*.5 for i in range(1,62)))
        shutter='Solder access shutter'
        check('Shutter side loading',[shutter],[n for n in parts if n not in (shutter,'Removable upper restraint')]+list(board),
              (0,-1,0),(.12,.25,.5,1,2,4,8,12,18))
        for st,x,s,t,material in o.T:
            idx=f'{st} '
            d=1 if x==65 else -1
            frame=idx+'Sensor frame'
            fork=idx+'Flange fork'
            rail=idx+'Coupon rail'
            ceramic=idx+'Ceramic keeper'
            case=idx+'Detector packages and conductors / FDS100 keyed metal package'
            glass=idx+'Detector packages and conductors / FDS100 glass window'
            low=idx+'Detector packages and conductors / FDS1010 ceramic package'
            sample=idx+material+' specimen / '+idx+material+' specimen'
            check(idx+'upper fork entry',[fork],[frame,case,glass],(-d,0,0),(.3,1,3,5,8,12))
            check(idx+'FDS100 vertical entry',[case,glass],[frame],(0,0,1),(.3,1,3,6,10))
            check(idx+'lower ceramic entry',[low],[frame],(0,s,0),(.3,1,2,4,8,15))
            check(idx+'lower keeper entry',[ceramic],[frame,low],(0,s,0),(.3,.8,1.5,3,6,11))
            own=[n for n in parts if n.startswith(idx) and 'tape' not in n.lower()]
            # Fit the lower exit half with its frame on the bench, before presenting the wired frame to the boards.
            check(idx+'lower wire cap closure',[idx+'Lower wire cap'],own,(d,0,0),(.12,.25,.5,.8,1.5,2.5,4))
            check(idx+'upper lead cap closure',[idx+'Upper lead cap'],own+list(board),(0,s,0),(.12,.25,.5,1,2,4,8))
            if t:
                check(idx+'specimen lateral entry',[sample],[frame,low,ceramic,case,glass],(0,s,0),(.18,1,2,4,8,16))
            check(idx+'rail entry',[rail],[frame,low,ceramic,case,glass]+([sample] if t else []),(0,s,0),(.18,.6,1.5,3,7,14))
        (WORK/'motion.json').write_text(json.dumps(motion,indent=1))
        for n,b in printed.items():
            if print_selection is not None and n not in print_selection:continue
            axis='-Z' if n.startswith('Tower ') else '-Y' if n=='Solder access shutter' else '+Z'
            if n in ('Shared lower holder','Removable upper restraint'): axis='-Z'
            if n.endswith(' Sensor frame'):
                st=int(n[0])
                _,x,s,_,_=o.T[st-1]
                plated=g.BREP.copy(b)
                # Restore the 0.15 mm allowance occupied by the seated insert in the assembly.
                lowpath=tuple(g.lower_routes(x,s,json.loads((WORK/'footprints.json').read_text())['Motherboard'][f'D1{st}']))
                original=o.previous.frame(x,s,lowpath,pilot=True)
                g.subtract(original,o.previous.frame(x,s,lowpath))
                g.union(plated,original)
                assert plated.lumps.count==1
                xyz,tri=base.mesh(plated)
            else: xyz,tri=optical[n]
            path=REV/'Print'/(n+'.3mf')
            base.write_3mf(path,n,xyz,tri,axis)
            weld(path)
        print(len(opened),len(printed),len(host),len(clashes),[(r['label'],r['hits']) for r in motion if r['hits']])
    except BaseException:
        (WORK/'check.error').write_text(traceback.format_exc())
        raise
    finally:
        doc.close(False)
