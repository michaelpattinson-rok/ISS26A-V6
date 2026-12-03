"""Reopen the exported trial locally and check the installed geometry and assembly stages."""
from itertools import combinations
from math import cos, sin, radians, tan, hypot, dist
from pathlib import Path
import json
import sys
import traceback
import adsk.core as c
import adsk.fusion as f

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from article import FIT, REV, WORK, NAME, COPY, g, rev, export
from check3 import nameprint

VOLUME_LIMIT=.0005


def run(_):
    app=c.Application.get()
    doc=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(WORK/(NAME+'.f3d'))))
    log=(WORK/'check.log').open('w')
    try:
        d=f.Design.cast(app.activeProduct)
        ref=json.loads((REV/'Evidence/Results.json').read_text())
        parts={}
        boards={}
        host={}
        cores={}
        meshes={}
        for occ in d.rootComponent.allOccurrences:
            path=occ.fullPathName
            top=path.split('+')[0].rsplit(':',1)[0]
            for i,body in enumerate(occ.bRepBodies):
                if not body.isSolid: continue
                if top=='MicroLab Host' or top in export.MGMT_NAMES:
                    host[path+str(i)]=COPY(body)
                elif any(k in top for k in ('routed assembly','package envelopes','Hand fitted')):
                    if '_PCB:' in path:cores['Motherboard' if top.startswith('Motherboard') else 'Daughterboard']=COPY(body)
                    if not any(w in path.lower() for w in ('silkscreen','soldermask','_pads','_copper','paste')):
                        boards[path+str(i)]=COPY(body)
                else:
                    key=top if nameprint(top) else top+' / '+body.name
                    parts[key]=COPY(body)
        assert len(host)==98 and len(cores)==2 and sum(map(nameprint,parts))==29
        expected=set(ref['opened']['instrument'])
        assert expected==set(parts),(expected-set(parts),set(parts)-expected)
        allparts={**parts,**boards,**host}
        boxes={k:g.bounds(b) for k,b in allparts.items()}
        checks=[]
        errors=[]
        def record(label,moving,targets,offsets=((0,0,0),)):
            b=parts[moving] if isinstance(moving,str) else moving
            base_box=g.bounds(b)
            row={'check':label,'poses':len(offsets),'targets':len(targets),'overlaps':[]}
            for off in offsets:
                lo,hi=[[v+t for v,t in zip(p,off)] for p in base_box]
                translated=None
                for n in targets:
                    bl,bh=boxes[n]
                    if any(min(h,y)-max(l,x)<.00005 for l,h,x,y in zip(lo,hi,bl,bh)): continue
                    if translated is None:translated=g.located(b,g.translation(*off)) if any(off) else b
                    v=g.intersection(translated,allparts[n])
                    if v>VOLUME_LIMIT:row['overlaps'].append([n,off,round(v,5)])
            if row['overlaps']:
                errors.append(label)
                print(label,row['overlaps'][:5],file=log,flush=True)
            checks.append(row)
            return row
        def distance(a,b):
            return round(app.measureManager.measureMinimumDistance(a,b).value*10,5)
        changed=[n for n in parts if n.endswith(('Sensor frame','Lower wire cap','Lower wire exit tape')) or
                 n=='1 Flange fork' or (n.startswith('1 Detector') and ('FDS100' in n and 'solder fillet' not in n))]
        assert len(changed)==18,len(changed)
        retained=[n for n in parts if n not in changed]
        bounds_delta=max(abs(a-b) for n in retained for p,q in zip(boxes[n],ref['opened']['instrument'][n]['bounds_mm']) for a,b in zip(p,q))
        volume_delta=max(abs(parts[n].volume*1000-ref['opened']['instrument'][n]['volume_mm3']) for n in retained)
        assert bounds_delta<.001 and volume_delta<.02,(bounds_delta,volume_delta)
        for name in changed:
            targets=[n for n in allparts if n!=name]
            if name.endswith(' formed leg'):
                targets.remove(name.replace(' formed leg',' solder fillet'))  # intended termination
            record('installed '+name,name,targets)
        print('Installed complete',len(errors),file=log,flush=True)
        routes=json.loads((WORK/'formed.json').read_text())
        optical={}
        for st,x,s,t,material in rev.T:
            pre=f'{st} '
            refname=pre+'Detector packages and conductors / '
            frame=pre+'Sensor frame'
            cap=pre+'Lower wire cap'
            cupref=pre+material+' specimen / '+pre+material+' specimen'
            dsign=rev.previous.lead_end(x)
            for n in (frame,cap,refname+'FDS1010 red anode jacket',refname+'FDS1010 black cathode jacket',
                      refname+'FDS1010 ceramic package',refname+'Lower wire exit tape'):
                meshes[n]=export.mesh(parts[n])
            mine=[n for n in parts if n.startswith(pre) and n!=cap and 'tape' not in n.lower()]
            record(pre+'lower cap slides on off board',cap,mine,[(dsign*j*.1,0,0) for j in range(0,61)])
            upper_cap=pre+'Upper lead cap'
            record(pre+'upper cap closes after solder inspection',upper_cap,[n for n in mine if n!=upper_cap]+list(boards),
                   [(0,s*j*.25,0) for j in range(33)])
            record(pre+'ceramic enters before forming',refname+'FDS1010 ceramic package',[frame],[(0,s*j*.5,0) for j in range(31)])
            optical[f'S{st}_jacket_to_fixed_and_sliding_guides_mm']={
                n.split('FDS1010 ')[1]:[distance(parts[n],parts[guide]) for guide in (frame,cap)]
                for n in mine if n.endswith(' jacket')}
            if st==1:
                obstacles=[n for n in mine if n!=cupref and n!=pre+'Coupon rail' and 'Rail ' not in n]
                record('1 tallest specimen on ledges',cupref,obstacles,[(0,s*j*.25,0) for j in range(65)])
                record('1 fork vertical entry',pre+'Flange fork',[frame,refname+'FDS100 keyed metal package',refname+'FDS100 glass window'],
                       [(0,0,j*.25) for j in range(49)])
                record('1 load upper detector',refname+'FDS100 keyed metal package',[frame],[(0,0,j*.25) for j in range(49)])
                legnames=[refname+f'FDS100 {v} formed leg' for v in ('A','G','K')]
                optical['specimen_to_upper_leg_min_mm']={k:distance(parts[cupref],parts[k]) for k in legnames}
                optical['upper_leg_surface_gaps_mm']={a.split()[-3]+'/'+b.split()[-3]:distance(parts[a],parts[b]) for a,b in combinations(legnames,2)}
                assert min(optical['upper_leg_surface_gaps_mm'].values())>=.25, optical['upper_leg_surface_gaps_mm']
                optical['upper_leg_to_frame_mm']={n.split()[-3]:distance(parts[n],parts[frame]) for n in legnames}
                optical['upper_leg_to_upper_cap_mm']={n.split()[-3]:distance(parts[n],parts[pre+'Upper lead cap']) for n in legnames}
                assert min(optical['upper_leg_to_frame_mm'].values())>=.10, optical['upper_leg_to_frame_mm']
                assert min(optical['upper_leg_to_upper_cap_mm'].values())>=.10, optical['upper_leg_to_upper_cap_mm']
                optical['coupon_to_upper_package_mm']=distance(parts[cupref],parts[refname+'FDS100 keyed metal package'])
                optical['coupon_thickness_mm']=round(boxes[cupref][1][2]-boxes[cupref][0][2],5)
                prism=g.box(x-1.8,x+1.8,s*rev.Y-1.8,s*rev.Y+1.8,10.101,27.41)
                optical['upper_lead_active_prism_overlap_mm3']=[g.intersection(parts[n],prism) for n in legnames]
                assert max(optical['upper_lead_active_prism_overlap_mm3'])<=VOLUME_LIMIT
                for j in ('Fork','Frame','Rail','Keeper'):
                    ax,ay,seat,_=rev.axes(x)[j]
                    candidates=changed.copy()
                    if j=='Keeper':candidates=[n for n in candidates if 'FDS100' not in n and 'Flange fork' not in n]
                    record('1 '+j+' driver',g.vertical(ax,s*ay,seat+2.5,seat+34.5,1.5),candidates)
            optical[f'S{st}_glass_to_lower_face_mm']=round(boxes[refname+'FDS100 glass window'][0][2]-boxes[refname+'FDS1010 active face'][1][2],5)
        assert [optical[f'S{i}_glass_to_lower_face_mm'] for i in range(1,5)]==[17.30,18.30,18.30,18.30]
        print('Motion complete',len(errors),file=log,flush=True)
        for tower in ('Tower 1 and 3','Tower 2 and 4'):
            record(tower+' vertical stroke against trial parts',tower,changed,[(0,0,j*.5) for j in range(65)])
        record('shutter side stroke against trial parts','Solder access shutter',changed,[(0,-j*.5,0) for j in range(37)])
        # Use the actual reopened board laminate. Body surfaces at each bore are tested in both axes.
        drill=[]
        for item in ref['verified_detector_pad_landings']:
            drill.append((item['board'],item['footprint']+'.'+item['pin'],item['pad_center_mm'],[item['drill_mm']]*2))
        for board,entries in ref['native_drills'].items():
            for label,meta in entries.items():
                bounds=boxes['M1.4 PCB screws and captive nuts / '+label+' M1.4 x 5 screw']
                axes=(0,1) if board=='Motherboard' else (0,2)
                xy=[(bounds[0][j]+bounds[1][j])/2 for j in axes]
                drill.append((board,label,xy,meta['drill_mm']))
        for board,label,(x,y),(dx,dy) in drill:
            for scale,inside in ((.00,False),(.78,False),(1.18,True)):
                for ax,ay in ((dx/2,0),(-dx/2,0),(0,dy/2),(0,-dy/2)):
                    p=g.point(x+ax*scale,y+ay*scale,-.8) if board=='Motherboard' else g.point(x+ax*scale,0,y+ay*scale)
                    actual=cores[board].pointContainment(p)
                    expected=f.PointContainment.PointInsidePointContainment if inside else f.PointContainment.PointOutsidePointContainment
                    assert actual==expected,(board,label,scale,ax,ay)
        assert len(drill)==32
        def iron(row,angles=None):
            if row['joint'].startswith('J2'):
                e,a=map(radians,angles or row['elevation_and_yaw_deg'])
                direction=(cos(e)*sin(a),-cos(e)*cos(a),sin(e))
            elif 'direction' in row:direction=row['direction']
            else:
                ax,ay=map(radians,row['slope_degrees_from_vertical'])
                side=1 if row['tip'][1]>0 else -1
                vec=(tan(ax),side*tan(ay),1)
                direction=tuple(v/hypot(*vec) for v in vec)
            def point(l):return tuple(p+l*v for p,v in zip(row['tip'],direction))
            profile=ref['soldering']['profile_mm']
            margin=ref['soldering']['radial_reserve_mm']
            sections=[g.cylinder(point(l),point(h),a+margin,b+margin) for (l,a),(h,b) in zip(profile,profile[1:])]
            return g.union(sections[0],*sections[1:])
        for row in ref['soldering']['checks']:
            if not row['joint'].startswith('J2'):
                # Board, holder and fixed packages are as checked in the release.
                target=[n for n in changed if n!=f"{row['station']} Detector packages and conductors / {row['joint']} formed leg"]
                record(str(row['station'])+' '+row['joint']+' iron vs trial parts',iron(row),target)
                continue
            pin=int(row['joint'].split()[1])
            target=list(boards)+['Shared lower holder']+[n for n in parts if
                    ('M1.4 PCB screws' in n and not any(f'/ M{i} ' in n for i in (3,4)))
                    or n.endswith('Frame captive nut') or ('tower fasteners' in n and n.endswith('captive nut'))
                    or ('Eighteen solder fillet' in n and not n.endswith(f'Joint {pin:02d}'))]
            record(row['joint']+' open seam and adjacent fillets',iron(row,(26,0)),target)
        (WORK/'port meshes.json').write_text(json.dumps(meshes,separators=(',',':')))
        (WORK/'changed meshes.json').write_text(json.dumps({n:export.mesh(parts[n]) for n in changed},separators=(',',':')))
        print_bounds={n:boxes[n] for n in parts if n.endswith(('Sensor frame','Lower wire cap')) or n=='1 Flange fork'}
        report={'print_bounds_mm':print_bounds,'interference_limit_mm3':VOLUME_LIMIT,'reopened_printed_components':sum(map(nameprint,parts)),
                'retained_instrument_bodies_compared':len(retained),'max_retained_bounds_delta_mm':bounds_delta,
                'max_retained_volume_delta_mm3':volume_delta,
                'registered_host_solids':len(host),'board_solids_screened':len(boards),'bores_verified':drill,
                'optical':optical,'upper_routes':routes,'checks':checks,'failures':errors}
        (WORK/'fit.json').write_text(json.dumps(report,indent=1))
        if errors:raise ValueError(str(errors[:12]))
        print('PASS',file=log,flush=True)
    except BaseException:
        print(traceback.format_exc(),file=log,flush=True)
        raise
    finally:
        log.close()
        doc.close(False)
