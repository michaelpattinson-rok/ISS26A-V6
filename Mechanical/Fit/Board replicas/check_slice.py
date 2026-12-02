"""Inspect the saved H2D extrusion paths in board coordinates, including arc moves."""
from collections import Counter,defaultdict
from hashlib import md5,sha256
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from PIL import Image,ImageDraw,ImageFont

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
WORK=HERE/'.work'
NAMES=('Motherboard','Daughterboard')
PALETTE=[(104,129,151),(97,198,128),(36,38,39),(244,238,42),(252,252,247)]
PARAM=re.compile(r'([XYIJEZ])(-?(?:\d+(?:\.\d*)?|\.\d+))')
OBJ_FEATURES={'Outer wall','Inner wall','Top surface','Bottom surface','Internal solid infill','Sparse infill','Gap infill','Bridge','Overhang wall','Floating vertical shell','Ironing'}


def values(node):
    return {e.get('key'):e.get('value') for e in node.findall('metadata') if e.get('key')}


def paths(source,origin):
    x=y=0.; absolute=True; relative_e=True
    height=.12; width=.42; tool=-1; z=None; feature=''; active=False; wipe=False
    layers=defaultdict(list); heights={}
    for line in source.splitlines():
        if line.startswith('; Z_HEIGHT:'):
            z=round(float(line.split(':')[1]),4);active=False
        elif line.startswith('; LAYER_HEIGHT:'):height=float(line.split(':')[1])
        elif line.startswith('; LINE_WIDTH:'):width=float(line.split(':')[1])
        elif line.startswith('; FEATURE:'):
            feature=line[11:].strip()
            if feature in ('Custom','Prime tower'):active=False
        elif line.startswith('; OBJECT_ID:'):active=True
        elif line.startswith(('; filament end gcode','; WIPE_TOWER_START','; MACHINE_END_GCODE_START')):active=False
        elif line.startswith('; WIPE_START'):wipe=True
        elif line.startswith('; WIPE_END'):wipe=False
        elif line.startswith('T'):
            m=re.match(r'T(\d+)\b',line)
            if m:
                v=int(m.group(1))
                if 0<=v<5:tool=v
                active=False
        elif line.startswith('G90'):absolute=True
        elif line.startswith('G91'):absolute=False
        elif line.startswith('M82'):relative_e=False
        elif line.startswith('M83'):relative_e=True
        elif line.startswith(('G0 ','G1 ','G2 ','G3 ')):
            cmd=line.split(';',1)[0]
            v={k:float(a) for k,a in PARAM.findall(cmd)}
            nx=v.get('X',x) if absolute else x+v.get('X',0)
            ny=v.get('Y',y) if absolute else y+v.get('Y',0)
            if active and not wipe and z is not None and v.get('E',0)>0 and (nx!=x or ny!=y) and (feature in OBJ_FEATURES or feature.startswith('Support')):
                assert relative_e and absolute and tool>=0,(line,feature)
                points=[(x,y)]
                if cmd.startswith(('G2 ','G3 ')) and ('I' in v or 'J' in v):
                    cx=x+v.get('I',0);cy=y+v.get('J',0);r=math.hypot(x-cx,y-cy)
                    a=math.atan2(y-cy,x-cx);d=math.atan2(ny-cy,nx-cx)-a
                    if cmd.startswith('G2 '):d=-((-d)%(2*math.pi))
                    else:d=d%(2*math.pi)
                    step=max(.005,min(.21,math.sqrt(.040/max(r,.01))))
                    count=max(1,math.ceil(abs(d)/step))
                    points.extend((cx+r*math.cos(a+d*i/count),cy+r*math.sin(a+d*i/count)) for i in range(1,count))
                points.append((nx,ny))
                for (ax,ay),(bx,by) in zip(points,points[1:]):
                    if math.hypot(bx-ax,by-ay)<1e-7:continue
                    layers[z].append([ax-origin[0],ay-origin[1],bx-origin[0],by-origin[1],width,tool,int(feature.startswith('Support'))])
                heights[z]=height
            x,y=nx,ny
    return {z:np.asarray(p) for z,p in layers.items()},heights


def gap(p,x,y):
    if not len(p):return math.inf
    ax,ay,bx,by,w=p[:,:5].T
    dx,dy=bx-ax,by-ay
    u=np.clip(((x-ax)*dx+(y-ay)*dy)/(dx*dx+dy*dy),0,1)
    return float(np.min(np.hypot(x-ax-u*dx,y-ay-u*dy)-w/2))


def subset(p,x,y,r):
    return p[(np.minimum(p[:,0],p[:,2])<x+r)&(np.maximum(p[:,0],p[:,2])>x-r)&
             (np.minimum(p[:,1],p[:,3])<y+r)&(np.maximum(p[:,1],p[:,3])>y-r)]


def local_layers(layers,height,origin):
    # The single 0.20 mm PETG raft supports the first 0.12 mm object layer.
    return [(round(z-height[z]/2-.20-origin[2],4),p) for z,p in sorted(layers.items())]


def toolpath_checks(name,info,layers):
    out={'holes':[],'seam':[]}
    core=[(z,p) for z,p in layers if 0<=z<=1.60]
    out['substrate_layers_checked']=len(core)
    for drill in info['drills']:
        x,y=drill['xy'];w,h=drill['size']
        centers=[(x,y)]
        if w!=h:centers.extend([(x-(w-h)/2,y),(x+(w-h)/2,y)])
        free=[];support=[]
        for z,p in core:
            near=subset(p,x,y,2)
            free.extend(gap(near,a,b) for a,b in centers)
            support.extend(gap(near[near[:,6]==1],a,b) for a,b in centers)
        clear=round(2*min(free),3)
        out['holes'].append({'ref':drill['ref'],'pin':drill['pin'],'nominal_mm':[w,h],'clear_bead_diameter_mm':clear,
                             'PETG_in_opening':min(support)<min(w,h)/2-.015})
    joint='J2' if name=='Motherboard' else 'J1'
    bypin=[]
    for n in range(1,19):
        x,y=info['contacts'][f'{joint}.{n}']['xy'];hit=[]
        for z,p in layers:
            if not 1.40<=z<=1.60:continue
            q=subset(p,x,y,1.0);q=q[(q[:,5]==3)&(q[:,6]==0)]
            if gap(q,x,y)<0:hit.append(z)
        bypin.append(hit)
        out['seam'].append({'pin':n,'gold_face_layers':len(hit)})
    gap_margins=[]
    for n in range(1,18):
        x,y=info['contacts'][f'{joint}.{n}']['xy']
        for z,p in layers:
            if z not in bypin[n-1]:continue
            q=subset(p,x+.75,y,1.5);q=q[(q[:,5]==3)&(q[:,6]==0)]
            gap_margins.append(gap(q,x+.75,y))
    out['min_distance_from_seam_midgap_to_gold_mm']=round(min(gap_margins),3) if gap_margins else None
    if name=='Motherboard':
        positions=[];between=[]
        for label,nominal_z in [('lower',-.15),('upper',1.85)]:
            row=[(z,p) for z,p in layers if abs(z-nominal_z)<.25]
            for y in range(-16,17,2):
                hits=[];colors=set()
                for z,p in row:
                    q=subset(p,-4.00,y,.8);q=q[q[:,6]==0]
                    if gap(q,-4.00,y)<0:
                        hits.append(z)
                        for tool in set(q[:,5]):
                            if gap(q[q[:,5]==tool],-4.00,y)<0:colors.add(int(tool+1))
                positions.append({'row':label,'y':y,'layers':len(hits),'filaments':sorted(colors)})
            for y in range(-15,16,2):
                for z,p in row:
                    near=subset(p,-4.,y,1.8);between.append(gap(near[near[:,6]==0],-4.,y))
        out['plug_positions']=positions
        out['plug_pin_midgap_clearance_mm']=round(min(between),3)
        x,y=info['contacts']['J1.17']['xy']
        out['key_land_has_gold']=any(gap(p[(p[:,5]==3)&(p[:,6]==0)],x,y)<0 for z,p in core if z<.2)
    totals=Counter()
    for z,p in layers:
        for i in range(5):totals[i]+=int((p[:,5]==i).sum())
    out['filaments_with_extrusion']=[i+1 for i,v in sorted(totals.items()) if v]
    present=[]; unsupported=[]; support_rows={}
    for ref,part in info['placements'].items():
        (x0,y0,z0),(x1,y1,z1)=part['bounds']
        x,y=(x0+x1)/2,(y0+y1)/2
        # The keyed header's central contact is missing. Its housing is
        # continuous at this independent witness behind the PCB nose.
        if name=='Motherboard' and ref=='J1':x=-.75
        rear=part['side']=='Back'
        first=None
        for idx,(z,p) in enumerate(layers):
            if z<z0-.04 or z>z1+.04 or (z>=0 if rear else z<=1.60):continue
            q=subset(p,x,y,max(x1-x0,y1-y0)/2+.45)
            q=q[(q[:,6]==0)&(q[:,5]!=1)]
            if gap(q,x,y)<0:
                if first is None:first=idx
        if first is None:
            unsupported.append(ref)
        else:
            present.append(ref)
            if rear:
                z,cur=layers[first];_,prior=layers[first-1]
                region=subset(cur,x,y,max(x1-x0,y1-y0)/2+.1)
                region=region[(region[:,6]==0)&(region[:,5]!=1)]
                prior=subset(prior,x,y,max(x1-x0,y1-y0)/2+.8)
                samples=[]
                for ax,ay,bx,by,_,_,_ in region:
                    count=max(1,math.ceil(math.hypot(bx-ax,by-ay)/.12))
                    for u in (np.arange(count)+.5)/count:
                        a=ax+(bx-ax)*u;b=ay+(by-ay)*u
                        if x0<=a<=x1 and y0<=b<=y1:samples.append(gap(prior,a,b)<=.02)
                if samples:support_rows[ref]=round(sum(samples)/len(samples),3)
    out['components_with_model_extrusion']=len(present)
    out['missing_component_center_witness']=unsupported
    out['rear_package_support_at_centerline']=support_rows
    # Filter off-board J1 metal at the host end. All gold within the board
    # outline should be confined to the two face skins.
    xmin=0 if name=='Motherboard' else 47
    buried=0
    for z,p in layers:
        if .24<z<1.36:
            midx=(p[:,0]+p[:,2])/2
            buried+=int(((p[:,6]==0)&(p[:,5]==3)&(midx>xmin+.02)).sum())
    out['interior_gold_moves']=buried
    if name=='Motherboard':out['socket']=socket_check(layers)
    return out


def face_image(layers,box,front,scale=16):
    x0,y0,x1,y1=box
    ss=2; zoom=scale*ss
    image=Image.new('RGB',(round((x1-x0)*zoom),round((y1-y0)*zoom)),(239,241,243))
    draw=ImageDraw.Draw(image)
    def xy(x,y):
        return (((x-x0) if front else (x1-x))*zoom, (y1-y)*zoom)
    for z,p in sorted(layers,key=lambda row:row[0],reverse=not front):
        for ax,ay,bx,by,w,tool,support in p:
            if support:continue
            a=xy(ax,ay);b=xy(bx,by);width=max(1,round(w*zoom))
            color=PALETTE[int(tool)]; rr=width*.5
            draw.line((a,b),fill=color,width=width)
            for x,y in (a,b):
                draw.ellipse((x-rr,y-rr,x+rr,y+rr),fill=color)
    return image.resize((image.width//ss,image.height//ss),Image.Resampling.LANCZOS)


def face_sheet():
    """Present the four extrusion views at a common physical scale."""
    page=Image.new('RGB',(3212,1546),(239,241,243))
    draw=ImageDraw.Draw(page)
    system=Path('/System/Library/Fonts/Supplemental')
    title=ImageFont.truetype(str(system/'Arial Bold.ttf'),46)
    label=ImageFont.truetype(str(system/'Arial.ttf'),33)
    for board,y,h in [('Motherboard',54,580),('Daughterboard',846,500)]:
        for col,face in enumerate(['front','back']):
            pic=Image.open(WORK/f'{board} {face}.png')
            # Native images use 16 pixels per mm. Both rows are shown at 12.
            pic=pic.resize((round(pic.width*.75),round(pic.height*.75)),Image.Resampling.LANCZOS)
            center=812+col*1588
            draw.text((center,y),f'V6 {board}',font=title,fill=(31,41,44),anchor='mt')
            draw.text((center,y+63),face.title(),font=label,fill=(72,82,88),anchor='mt')
            page.paste(pic,(center-pic.width//2,y+117+(h-pic.height)//2))
    page.save(WORK/'Sliced faces.png',optimize=True)


def ink_coverage(name,face,layers,box,labels):
    """Fraction of planned ink area touched by a white face extrusion."""
    src=WORK/f'{name} {face} artwork.png'
    if not src.exists():return None
    expected=np.asarray(Image.open(src))>0
    observed=Image.new('L',(expected.shape[1],expected.shape[0]),0)
    draw=ImageDraw.Draw(observed);s=36;x0,y0,x1,y1=box
    for z,p in layers:
        if not (1.41<=z<=1.61 if face=='Front' else -.01<=z<=.19):continue
        for ax,ay,bx,by,w,_,_ in p[(p[:,5]==4)&(p[:,6]==0)]:
            a=((ax-x0)*s,(y1-ay)*s); b=((bx-x0)*s,(y1-by)*s); t=max(1,round(w*s));r=t/2
            draw.line((a,b),fill=255,width=t)
            for x,y in (a,b):draw.ellipse((x-r,y-r,x+r,y+r),fill=255)
    covered=expected & (np.asarray(observed)>0)
    score=round(float(100*covered.sum()/expected.sum()),1)
    worst=[]
    for label in labels:
        if label['side']!=face:continue
        a,b,c,d=label['box']
        yy=slice(max(0,int((y1-d)*s)),min(expected.shape[0],math.ceil((y1-b)*s)))
        xx=slice(max(0,int((a-x0)*s)),min(expected.shape[1],math.ceil((c-x0)*s)))
        tot=expected[yy,xx].sum()
        if tot:
            percent=round(float(100*covered[yy,xx].sum()/tot),1)
            worst.append((percent,label['text']))
    return {'area_percent':score,'text_boxes_checked':len(worst),'lowest_coverage':sorted(worst)[:4]}


def socket_check(layers):
    # Compare successive bead footprints on a 0.05 mm grid. A bridged
    # region may span air, but each new connected island must start attached.
    scale=20; dims=(320,336); previous=None; floating=[]; trapped=0
    def raster(q):
        img=Image.new('L',dims,0);d=ImageDraw.Draw(img)
        for ax,ay,bx,by,w,_,_ in q:
            a=((ax-28.5)*scale,(ay+21.55)*scale);b=((bx-28.5)*scale,(by+21.55)*scale)
            t=max(1,round(w*scale));r=t/2
            d.line((a,b),fill=1,width=t)
            for x,y in (a,b):d.ellipse((x-r,y-r,x+r,y+r),fill=1)
        return np.asarray(img).copy()
    for z,p in layers:
        if not 1.25<=z<=3.55:continue
        q=subset(p,36.5,-13.15,8.6)
        model=raster(q[q[:,6]==0]);support=raster(q[q[:,6]==1])
        if 2.02<z<3.18:trapped+=int(support[40:-40,28:-28].sum())
        if z>1.61 and previous is not None:
            pending=Image.fromarray(model).copy()
            while (bb:=pending.getbbox()) is not None:
                x=next(i for i in range(bb[0],bb[2]) if pending.getpixel((i,bb[1]))==1)
                ImageDraw.floodfill(pending,(x,bb[1]),2)
                now=np.asarray(pending)
                island=now==2
                assert island.any(),'Flood fill did not mark the selected island'
                if island.sum()>=20 and not previous[island].any():
                    yy,xx=np.nonzero(island)
                    floating.append([z,round(float(xx.mean()/scale+28.5),2),round(float(yy.mean()/scale-21.55),2),round(float(island.sum()/scale**2),3)])
                updated=now.copy();updated[island]=0;pending=Image.fromarray(updated).copy()
        previous=model|support
    return {'trapped_support_samples':trapped,'detached_islands_over_0.05_mm2':floating}


def validate_paths(name,checks):
    count=225 if name=='Motherboard' else 29
    assert checks['components_with_model_extrusion']==count and not checks['missing_component_center_witness'],name
    assert checks['filaments_with_extrusion']==[1,2,3,4,5] and checks['interior_gold_moves']==0,name
    assert checks['substrate_layers_checked']>=13 and len(checks['holes'])==16,name
    for h in checks['holes']:
        minimum=1.40 if h['ref'].startswith(('M','H')) else .60
        assert not h['PETG_in_opening'] and h['clear_bead_diameter_mm']>minimum,(name,h)
    assert len(checks['seam'])==18 and all(p['gold_face_layers']>0 for p in checks['seam']),name
    assert checks['min_distance_from_seam_midgap_to_gold_mm']>.25,name
    assert all(m and m['text_boxes_checked']>0 and m['area_percent']>90 for m in checks['silk_coverage'].values()),name
    if name=='Motherboard':
        pin=[p for p in checks['plug_positions'] if p['row']!='lower' or p['y']!=0]
        key=[p for p in checks['plug_positions'] if p['row']=='lower' and p['y']==0]
        assert len(pin)==33 and all(p['layers']>=3 and p['filaments']==[4] for p in pin)
        assert len(key)==1 and key[0]['layers']==0 and checks['key_land_has_gold']
        assert checks['plug_pin_midgap_clearance_mm']>.50
        assert checks['socket']['trapped_support_samples']==0 and not checks['socket']['detached_islands_over_0.05_mm2'],checks['socket']
    else:
        supports=checks['rear_package_support_at_centerline']
        assert len(supports)==15 and min(supports.values())>=.98,supports


def audit(path,save_images=True):
    manifest=json.loads((WORK/'manifest.json').read_text())
    result={}
    with zipfile.ZipFile(path) as archive,zipfile.ZipFile(ROOT.parent/'ISS V5 Test Fit.3mf') as ref:
        assert archive.testzip() is None
        settings=json.loads(archive.read('Metadata/project_settings.config'))
        compare=json.loads(ref.read('Metadata/project_settings.config'))
        for key in ('filament_settings_id','filament_colour','filament_map','filament_ids','nozzle_diameter','printer_settings_id'):
            assert settings[key]==compare[key],key
        assert settings['layer_height']=='0.12'
        model=ET.fromstring(archive.read('Metadata/model_settings.config'))
        status=ET.fromstring(archive.read('Metadata/slice_info.config')).findall('plate')
        objs={o.get('id'):o for o in model.findall('object')}
        assert len(objs)==len(model.findall('plate'))==len(status)==2
        for index,(plate,name) in enumerate(zip(model.findall('plate'),NAMES),1):
            info=manifest[name];ident=values(plate.find('model_instance'))['object_id']
            ob=objs[ident];names={values(p)['name'] for p in ob.findall('part')}
            assert values(plate)['plater_name']==values(ob)['name']=='V6 '+name
            assert values(status[index-1])['outside']=='false'
            obj=status[index-1].find('object')
            assert obj.get('skipped')=='false' and obj.get('name')=='V6 '+name
            for kind in ('thumbnail_file','top_file'):
                assert archive.read(values(plate)[kind]).startswith(b'\x89PNG\r\n\x1a\n')
            assert all(row['volume'] in names for row in info['placements'].values())
            assert not info['topology_exceptions']
            gbytes=archive.read(f'Metadata/plate_{index}.gcode')
            assert archive.read(f'Metadata/plate_{index}.gcode.md5').decode().strip().lower()==md5(gbytes).hexdigest()
            g=gbytes.decode(); origin=info['local_to_plate']
            byz,h=paths(g,origin); sliced=local_layers(byz,h,origin)
            checks=toolpath_checks(name,info,sliced)
            bbox=(-8,-24,115,24) if index==1 else (44,-2,107,39)
            checks['silk_coverage']={face:ink_coverage(name,face,sliced,bbox,info.get('labels',[])) for face in ('Front','Back')}
            result[name]={'gcode_sha256':sha256(gbytes).hexdigest(),'native_pcb_sha256':info['source_sha256'],
                          'placements':dict(Counter(r['assembly'] for r in info['placements'].values())),
                          'time':re.search(r'total estimated time: ([^\r\n]+)',g).group(1),
                          'filament_grams':[float(v) for v in re.search(r'total filament weight \[g\] : ([^\r\n]+)',g).group(1).split(',')],
                          **checks}
            if save_images:
                for front in (True,False):
                    face_image(sliced,bbox,front).save(WORK/(name+(' front' if front else ' back')+'.png'))
    (WORK/'extrusions.json').write_text(json.dumps(result,indent=2))
    for name,checks in result.items():
        validate_paths(name,checks)
    if save_images:face_sheet()
    return result


if __name__=='__main__':
    import sys
    project=Path(sys.argv[1]) if len(sys.argv)>1 else WORK/'sliced'/'V6 Mech.3mf'
    result=audit(project)
    assembled=json.loads((WORK/'assembled.json').read_text())
    digest=sha256(project.read_bytes()).hexdigest()
    assert assembled.pop('project_sha256')==digest,'Run check_fit.py on this exact sliced project first'
    slicer=json.loads((WORK/'sliced/result.json').read_text())
    assert slicer['return_code']==0 and len(slicer['sliced_plates'])==2
    summary={}
    for name,plate in zip(NAMES,slicer['sliced_plates']):
        assert not plate['warning_message'] and plate['objects'][0]['name']=='V6 '+name,plate['warning_message']
        summary[name]={'warning_message':plate['warning_message'],'estimated_total_grams':round(sum(f['total_used_g'] for f in plate['filaments']),2),
                       'triangles':plate['objects'][0]['triangle_count']}
    evidence={'project_sha256':digest,'studio_return_code':slicer['return_code'],'studio_plates':summary,
              'assembly':assembled,'extrusions':result}
    (WORK/'Checks.json').write_text(json.dumps(evidence,indent=2)+'\n')
    for name,rec in result.items():
        print(name,rec['time'],rec['substrate_layers_checked'],rec['filaments_with_extrusion'])
        print('Bores',[(h['ref']+h['pin'],h['clear_bead_diameter_mm'],h['PETG_in_opening']) for h in rec['holes']])
        print('Seam layers',Counter(a['gold_face_layers'] for a in rec['seam']),'midgap',rec['min_distance_from_seam_midgap_to_gold_mm'])
        if 'plug_positions' in rec:
            print('Plug coverage',Counter((x['layers'],tuple(x['filaments'])) for x in rec['plug_positions']),
                  'key land',rec['key_land_has_gold'],'midgap',rec['plug_pin_midgap_clearance_mm'])
