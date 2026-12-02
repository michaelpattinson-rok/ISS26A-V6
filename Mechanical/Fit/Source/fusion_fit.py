"""Generate the local V6 general fit assembly in Autodesk Fusion. All coordinates are mm."""
from pathlib import Path
import json, math, runpy
import adsk.core as c
import adsk.fusion as f

SOURCE = Path(__file__).resolve().parent
HERE = SOURCE.parent
D = runpy.run_path(str(SOURCE/'dimensions.py'))
M = f.TemporaryBRepManager.get()
V = c.Vector3D.create
def point(x,y,z): return c.Point3D.create(x/10,y/10,z/10)
def box(x1,x2,y1,y2,z1,z2):
    return M.createBox(c.OrientedBoundingBox3D.create(point((x1+x2)/2,(y1+y2)/2,(z1+z2)/2),
        V(1,0,0), V(0,1,0), (x2-x1)/10,(y2-y1)/10,(z2-z1)/10))
def rod(start,end,r):
    return M.createCylinderOrCone(point(*start),r/10,point(*end),r/10)
def zc(x,y,z1,z2,r): return rod((x,y,z1),(x,y,z2),r)
def yc(x,y1,y2,z,r): return rod((x,y1,z),(x,y2,z),r)
def boolean(a,b,op):
    if not M.booleanOperation(a,b,op): raise ValueError('Failed solid operation %s'%op)
    return a
def cut(a,b): return boolean(a,b,f.BooleanTypes.DifferenceBooleanType)
def join(a,b): return boolean(a,b,f.BooleanTypes.UnionBooleanType)
def prism_hex(x,y,z,low,high,flats,axis):
    # A cylindrical blank clipped by six planes gives a regular nut profile.
    radius=flats/math.sqrt(3)
    a=zc(x,y,low,high,radius+.05) if axis=='z' else yc(x,low,high,z,radius+.05)
    for ang in (0,60,120):
        u,v=math.cos(math.radians(ang)),math.sin(math.radians(ang))
        along=V(0,0,1) if axis=='z' else V(0,1,0)
        normal=V(u,v,0) if axis=='z' else V(u,0,v)
        pos=point(x,y,(low+high)/2) if axis=='z' else point(x,(low+high)/2,z)
        slab=M.createBox(c.OrientedBoundingBox3D.create(pos,normal,along,flats/10,(high-low+.2)/10,1.2))
        boolean(a,slab,f.BooleanTypes.IntersectionBooleanType)
    return a
def sidebox(s,x1,x2,a,b,lo,hi):
    return box(x1,x2,*sorted((s*a,s*b)),lo,hi)
COLORS={'board':(34,93,75),'petg':(49,53,58),'lid':(62,66,73),'slide':(71,79,83),'metal':(170,175,182),
        'gold':(170,126,66),'ceramic':(110,78,73),'active':(57,69,94),'sample':(187,171,131),
        'ink':(230,221,180),'far':(117,162,139),'deck':(58,64,69)}
def tool_solids(x, cut_allowance=0):
    elevation,yaw=D['TOOL_ANGLES'][D['SEAM_X'].index(x)]
    theta,psi=map(math.radians,(elevation,yaw))
    def pos(u):
        y,z=D['TOOL_TIP']
        return point(x+u*math.cos(theta)*math.sin(psi),y-u*math.cos(theta)*math.cos(psi),z+u*math.sin(theta))
    profile=D['TOOL_PROFILE']
    return [(j,M.createCylinderOrCone(pos(u),(r+D['TOOL_MARGIN']+cut_allowance)/10,
                                      pos(v),(s+D['TOOL_MARGIN']+cut_allowance)/10))
            for j,((u,r),(v,s)) in enumerate(zip(profile,profile[1:]))]

def run(_context):
    app=c.Application.get()
    doc=app.documents.add(c.DocumentTypes.FusionDesignDocumentType)
    doc.name='ISS26A V6 General fit'
    try:
        build(app,doc)
    except Exception:
        doc.close(False)
        raise

def build(app,doc):
    design=f.Design.cast(app.activeProduct)
    design.designType=f.DesignTypes.DirectDesignType
    root=design.rootComponent
    solids=[]; meshes=[]; occs=[]; appearances={}
    work=HERE/'.work'; work.mkdir(exist_ok=True)
    def add(name,a,color,group):
        if not a.isSolid or a.lumps.count!=1:
            bounds=[[[round(getattr(v,k)*10,3) for k in 'xyz'] for v in (l.boundingBox.minPoint,l.boundingBox.maxPoint)] for l in a.lumps]
            raise ValueError(f'{name}: disconnected bounds {bounds}')
        occ=root.occurrences.addNewComponent(c.Matrix3D.create())
        comp=occ.component; comp.name=name
        b=comp.bRepBodies.add(a); b.name=name
        if color not in appearances:
            library=app.materialLibraries.itemByName('Fusion Appearance Library')
            template=library.appearances.itemByName('Paint - Enamel Glossy (White)') if library else None
            if template:
                ap=design.appearances.addByCopy(template,'V6 '+color)
                prop=next((p for p in ap.appearanceProperties if c.ColorProperty.cast(p)),None)
                if prop: prop.value=c.Color.create(*COLORS[color],255)
                appearances[color]=ap
        if color in appearances: b.appearance=appearances[color]
        solids.append((name,a)); occs.append(occ)
        calc=b.meshManager.createMeshCalculator(); calc.surfaceTolerance=.004
        mesh=calc.calculate()
        meshes.append(dict(name=name,group=group,color=COLORS[color],xyz=[round(v*10,4) for v in mesh.nodeCoordinatesAsDouble],tri=mesh.nodeIndices))
    length, width, thickness = D['BASE']
    base=box(0,length,-width/2,width/2,-thickness,0)
    # The host tongue follows the two 2 mm setbacks of the provider outline.
    for s in (-1,1):
        cut(base,sidebox(s,-1,4,19.9,23,-2,1))
        cut(base,sidebox(s,4,4.5,21.4,23,-2,1))
        for a,b in D['RAIL_RELIEFS']:
            cut(base,sidebox(s,a,b,D['BODY_WIDTH']/2,23,-2,1))
            for x in (a,b):
                cut(base,zc(x,s*width/2,-2,1,(width-D['BODY_WIDTH'])/2))
    for x,y in D['BRACKET']+D['FEET']: cut(base,zc(x,y,-2,1,1.1))
    for _,x,side,_ in D['STATIONS']:
        lx,ly,direction=D['lower_landing'](x,side)
        for j in (-1,1): cut(base,zc(lx,ly+direction*j*1.27,-2,1,.4))
    add('Motherboard',base,'board','pcb')
    for i,(x,y) in enumerate(D['FEET'],1):
        for sign in (-1,1):
            form=lambda a,b: sorted((sign*a,sign*b))
            ax,bx=form(2.2,3.55); ay,by=form(3.35,3.55)
            tick=box(x+ax,x+bx,y+ay,y+by,0,.015)
            join(tick,box(x+ay,x+by,y+ax,y+bx,0,.015))
            add(f'Standoff seat {i} ink corner {sign:+d}',tick,'ink','ink')
    fx,ex,fy,ey=D['FAR']
    add('FAR sensor area',cut(box(fx,ex,fy,ey,0,.02),box(fx+.2,ex-.2,fy+.2,ey-.2,-1,1)),'far','ink')
    x0,x1,z0,z1=D['UP']; up=box(x0,x1,-.8,.8,z0,z1)
    join(up,box(*D['TOE'],-.8,.8,0,z0+.05))
    a,b,c0,d=D['EAR']
    join(up,box(a-.1,b,-.8,.8,c0,d))
    for x,z in D['UP_SCREWS']+[D['UPPER_FIXINGS'][0]]: cut(up,yc(x,-1,1,z,1.1))
    x,z=D['UPPER_FIXINGS'][1]
    slot=yc(x-.3,-1,1,z,1.1)
    join(slot,box(x-.3,x+.3,-1,1,z-1.1,z+1.1))
    join(slot,yc(x+.3,-1,1,z,1.1))
    cut(up,slot)
    for _,x,s,_ in D['STATIONS']:
        for xx,zz in D['upper_leads'](x,s): cut(up,yc(xx,-1,1,zz,.4))
    add('Sensor daughterboard',up,'board','pcb')
    # Each pad has a single exposed pair at the intersection.
    for i,x in enumerate(D['SEAM_X'],1):
        add(f'Upright contact {i}',box(x-.45,x+.45,-.835,-.8,.25,2.45),'gold','land')
        add(f'Motherboard contact {i}',box(x-.45,x+.45,-2.40,-.80,0,.035),'gold','land')
    bracket=box(55,95,3.0,5.1,0,1.85)
    for x in D['FOOT_X']:
        foot=box(x-2.65,x+2.65,-D['BRACKET_HALF_WIDTH'],D['BRACKET_HALF_WIDTH'],0,4.4)
        # The lower board edge passes between the two nut seats.
        cut(foot,box(x-3,x+3,-1.15,1.15,2.15,5))
        join(bracket,foot)
    for x,z in D['UP_SCREWS']:
        guide=box(x-2.9,x+2.9,-4.5,5.1,0,1.85)
        join(guide,box(x-2.9,x+2.9,-3.1,3.1,1.8,6.55))
        cut(guide,box(x-3,x+3,-1,1,D['UP'][2],7))
        cut(guide,yc(x,-4,4,z,1.1))
        # The shelf and flats locate the nut while the opposite screw is tightened.
        join(guide,box(x-2.9,x+2.9,3.0,5.1,1.8,z-4/math.sqrt(3)-.025))
        for lo,hi in ((x-2.9,x-2.14),(x+2.14,x+2.9)):
            join(guide,box(lo,hi,3.0,5.1,1.8,6.45))
        join(bracket,guide)
    cut(bracket, box(D['TOE'][0]-.25,D['TOE'][1]+.25,-1.1,1.1,-.1,7))
    # Keep the left/right guide posts outside the tool corridor and behind the joint.
    cut(bracket, box(61.15,88.85,-7,-.8,-.1,6.8))
    # Raised span over C73 and R76. Two full-thickness shoulders carry the spine.
    join(bracket,box(79.0,87.65,3.0,5.1,1.6,3.75))
    join(bracket,box(87.45,89.85,3.0,5.1,1.55,2.05))
    cut(bracket,box(80.85,87.2,2.9,5.2,-.1,1.65))
    for x,y in D['BRACKET']: cut(bracket,zc(x,y,-1,5,1.1))
    add('Central slide bracket',bracket,'petg','bracket')

    def end_web(xa,xb,inner,outer):
        web=box(xa,xb,-7.0,7.0,6.0,9.0)
        for side in (-1,1):
            join(web,sidebox(side,inner,outer,4.0,7.0,6.0,9.0))
        return web
    towers=end_web(45.55,46.60,45.85,51.8)
    for s in (-1,1):
        tower=sidebox(s,51,99,1.7,18.8,5.05,33.7)
        for x in (54,96):
            y=s*10.5
            join(tower,zc(x,y,0,5.2,3.25))
            cut(tower,zc(x,y,-1,8,1.1))
            # Side access for inserting the standoff nut above its screw.
            cut(tower,sidebox(s,x-2.15,x+2.15,8,20,4.4,6.2))
        for _,x,side,_ in D['STATIONS']:
            if s!=side: continue
            yy=s*10.55
            cut(tower,sidebox(s,x-8.95,x+8.95,2.42,17.65,8.85,34.1))
            cut(tower,sidebox(s,x-6.78,x+6.78,4.67,16.43,8.15,9))
            # FDS100 case leads enter near the upper comb.
            mid=x+s*4.5
            cut(tower,sidebox(s,mid-3.05,mid+3.05,1.4,2.8,30.8,34))
            cut(tower,sidebox(s,x-8.8,x+8.8,2.25,20,11.9,22.6))
            for edge in (-1,1):
                a,b=(x-8.95,x-7.6) if edge<0 else (x+7.6,x+8.95)
                join(tower,sidebox(s,a,b,2.8,18.55,26.1,27.35))
            # A pair of narrow ribs sets the underside of each drawer.
            for edge in (-1,1):
                a,b=(x-9.35,x-7.45) if edge<0 else (x+7.45,x+9.35)
                join(tower,sidebox(s,a,b,2.5,18.6,10.9,12))
            # Local backed recesses keep room for first stage parts adjacent to the lead rows.
            ca,cb=x-side*4.5-5.1,x-side*4.5+5.1
            join(tower,sidebox(s,ca-.55,cb+.55,1.72,4.6,22.65,33.7))
            # The broad, shallow step clears solder fillets at the pocket edges
            # throughout insertion. Back the lower section to retain a 0.95 mm
            # opaque wall beside the end of the drawer even at the worst corner.
            join(tower,sidebox(s,ca-.60,cb+.60,1.7,3.0,21.96,22.79))
            cut(tower,sidebox(s,ca-.53,cb+.53,1.45,2.05,22.03,34.1))
            cut(tower,sidebox(s,ca,cb,1.5,3.55,22.85,34.0))
        # Isolated shoulder and NTC fillets at the near end share the shallow step.
        cut(tower,sidebox(s,47,51.45,1.4,2.05,9.85 if s<0 else 30.66,34.1))
        for x in (54,96):
            # Maintain a wall around the M3 nut on both sides of the side loading pocket.
            join(tower,sidebox(s,x-4.05,x+4.05,6.5,18.8,26.35,33.7))
            cut(tower,zc(x,s*10.5,26.55,34,1.65))
            cut(tower,sidebox(s,x-2.9,x+2.9,7.05,19.2,27.85,30.5))
        for x,y in D['BRACKET']:
            if y*s>0:
                cut(tower,zc(x,y,4.95,6.85,2.65))
        for x,z in D['UP_SCREWS']:
            # The driver and nut enter under the detector floor from opposite sides.
            cut(tower,sidebox(s,x-3.2,x+3.2,1.35,5.4,4.95,6.90))
            cut(tower,sidebox(s,x-2.35,x+2.35,5.3,19.1,4.95,z+2.65))
        for _,x,side,_ in D['STATIONS']:
            if side==s:
                # Give both lower pigtails a clear drop past the drawer and upper ledges.
                lx,ly,direction=D['lower_landing'](x,s)
                a,b=sorted((x+6.5*direction,lx+.8*direction))
                cut(tower,box(a,b,ly-3.4,ly+3.4,4.9,34.0))
        if s==1:
            # These two end lugs carry the upper PCB screws. The screw head bears on FR4.
            for i,(x,z) in enumerate(D['UPPER_FIXINGS']):
                left,right=(x-2.5,52.5) if i==0 else (97.8,x+2.5)
                lug=box(left,right,.8,4.25,z-2.5,z+2.5)
                join(tower,lug)
                cut(tower,yc(x,.5,4.5,z,1.1))
                # Reinforcing webs lie below the nut path and outside drawer travel.
                join(tower,box(left,right,3.0,4.25,z-3.2,z-2.4))
                cut(tower,box(x-2.4,x+2.4,4.25,21,z-2.4,z+2.4))
        else:
            for i,(x,z) in enumerate(D['UPPER_FIXINGS']):
                cut(tower,yc(x,-20,-.79,z,2.4))
            # Open the underside only. Preserve the detector floor and all four pigtail passages.
            # Remove the thin webs between neighboring access cones at the entrance.
            cut(tower,box(55.5,94.5,-19.5,-14.6,4.85,7.55))
            cut(tower,box(57,93,-15.0,-12.3,4.85,6.75))
            cut(tower,box(59.0,91.0,-12.4,-9.4,4.85,6.20))
            for x in D['SEAM_X']:
                for a,b in tool_solids(x, .20):
                    cut(tower,b)
        join(towers,tower)
    join(towers,end_web(99.5,101,98.3,100.1))
    # Pocket for a lift-out light shutter with overlapping flanges, captured by the closed cover.
    shutter=box(51.05,98.95,-19.85,-18.82,1.45,10.65)
    join(shutter,box(51.05,98.95,-20.05,-19.46,.15,1.6))
    for x,sgn in ((50.0,1),(100.0,-1)):
        a,b=sorted((x,x+1.75*sgn))
        join(towers,box(a,b,-18.78,-17.95,9.2,10.82))
        join(towers,box(x-.85,x+.85,-19.85,-18.72,8.58,10.82))
        l,r=sorted((x-.45*sgn,x+1.0*sgn))
        cut(towers,box(l,r,-19.55,-18.94,8.98,11.0))
        l,r=sorted((x-.24*sgn,x+1.13*sgn))
        join(shutter,box(l,r,-19.43,-19.08,8.98,10.65))
    add('Lift out solder window shutter',shutter,'petg','shutter')
    add('Twin tower cassette with four integral feet',towers,'petg','tower')

    for st,x,s,t in D['STATIONS']:
        yy=10.55*s
        # Split combs fit around formed leads from the chamber side before the cap closes.
        mid=x+4.5*s
        comb=sidebox(s,mid-2.91,mid-2.52,1.45,2.27,30.8,33.7)
        for zl,zh in ((30.8,31.45),(32.75,33.7)):
            join(comb,sidebox(s,mid-2.89,mid+2.89,1.68,2.32,zl,zh))
            join(comb,sidebox(s,mid-3.45,mid+3.45,1.21,1.69,zl,zh))
        add('Side entry wire comb '+str(st),comb,'petg','baffle')
        tray=sidebox(s,x-8.6,x+8.6,2.6,18.7,12,13.0)
        cut(tray,sidebox(s,x-7.05,x+7.05,2.5,18,11.5,13.5))
        top=13+(t or 8.3785)+.25
        for lo,hi in [(x-8.6,x-7.91),(x+7.91,x+8.6)]:
            join(tray,sidebox(s,lo,hi,2.6,18.7,12.7,top+.65))
        join(tray,sidebox(s,x-8.6,x+8.6,2.42,3.22,12,22.35))
        for lo,hi in [(x-8.6,x-7.2),(x+7.2,x+8.6)]:
            join(tray,sidebox(s,lo,hi,2.6,18.7,top,top+.65))
        # Clear the reinforced lower lip of the amplifier pocket. The notch is
        # above the coupon and its side retention remains intact along the drawer.
        cut(tray,sidebox(s,x-8.7,x+8.7,2.4,3.25,21.73,22.70))
        add('Coupon carrier '+str(st),tray,'slide','tray')
        if t: add('Coupon '+str(st),sidebox(s,x-7.75,x+7.75,3.25,18.75,13,13+t),'sample','sample')
        # Ceramic envelope with a separate flush active face.
        add('FDS1010 ceramic '+str(st),box(x-6.6,x+6.6,yy-5.7,yy+5.7,8.15,9.35),'ceramic','sensor')
        add('FDS1010 face '+str(st),box(x-5,x+5,yy-5,yy+5,9.35,9.365),'active','sensor')
        deck=sidebox(s,x-8.77,x+8.77,2.7,17.47,27.35,29.65)
        ca,cb=x-s*4.5-5.1,x-s*4.5+5.1
        cut(deck,sidebox(s,ca-.85,cb+.85,2.5,4.83,27,30))
        corner=(x-9,x-6.7) if x==65 else (x+6.7,x+9)
        cut(deck,sidebox(s,*corner,6.25,18.5,27,30))
        cut(deck,zc(x,yy,27,30,4.2)); cut(deck,zc(x,yy,29.0,30,4.7))
        cut(deck,sidebox(s,x-1.2,x+1.2,5.08,6.25,29,30))
        add('FDS100 flange seat '+str(st),deck,'deck','deck')
        can=zc(x,yy,25.95,29.05,4.05)
        join(can,zc(x,yy,29,29.45,4.55))
        join(can,sidebox(s,x-.7,x+.7,5.45,6.3,29.03,29.42))
        add('FDS100 package '+str(st),can,'gold','sensor')
    ridge_bottom=D['UP'][3]+.35
    lid=box(50.9,99.1,-4.6,4.6,ridge_bottom,ridge_bottom+1.1)
    for s in (-1,1):
        join(lid,sidebox(s,50.9,99.1,1.14,4.6,33.7,ridge_bottom+.1))
        join(lid,sidebox(s,50.9,99.1,1.14,19.85,33.7,35.1))
        join(lid,sidebox(s,50.9,99.1,19.02,19.85,10.9,33.9))
        # End baffles mask the channel between the daughter and the two tower inner walls.
        for x in (51.6,98.4):
            low=30.35 if s==1 or x<55 else 5.4
            join(lid,sidebox(s,x-.48,x+.48,1.05,1.55,low,34.1))
        for x in (65,85):
            mid=x-s*4.5
            cut(lid,sidebox(s,mid-5.1,mid+5.1,.95,3.55,33.5,36.2))
        for x in (54,96): cut(lid,zc(x,s*10.5,33,36,1.65))
        for x in (65,85):
            for dx in (-3.65,3.65):
                join(lid,sidebox(s,x+dx-.45,x+dx+.45,12.1,12.8,29.7,34.1))
    # Clip the eaves parallel to the tube's two sloping roof corners.
    for s in (-1,1):
        n=1/math.sqrt(2)
        cutter=M.createBox(c.OrientedBoundingBox3D.create(point(75,s*(19+5*n),34.65+5*n),
             V(1,0,0),V(0,s*n,n),6,1,2))
        cut(lid,cutter)
    add('Lift off cover with central filler and drawer locks',lid,'lid','lid')
    def fixing(label,x,y,z,axis,length,seat,nutlo):
        if axis=='z':
            direction=1 if seat<0 else -1
            tip=seat+direction*length
            screw=zc(x,y,min(tip,seat),max(tip,seat),.97)
            h=seat-direction*2
            join(screw,zc(x,y,min(h,seat),max(h,seat),1.9))
            end=h+direction*1.0
            cut(screw,prism_hex(x,y,z,min(end,h-direction*.1),max(end,h-direction*.1),1.5,'z'))
            nut=cut(prism_hex(x,y,z,nutlo,nutlo+1.6,4,'z'),zc(x,y,nutlo-.1,nutlo+1.7,1))
        else:
            screw=yc(x,seat,seat+length,z,.97);join(screw,yc(x,seat-2,seat,z,1.9))
            cut(screw,prism_hex(x,y,z,seat-2.1,seat-1,1.5,'y'))
            nut=cut(prism_hex(x,y,z,nutlo,nutlo+1.6,4,'y'),yc(x,nutlo-.1,nutlo+1.7,z,1))
        add(label+' screw M2 x '+str(length),screw,'metal','fastener')
        add(label+' nut M2',nut,'metal','fastener')
    for i,(x,y) in enumerate(D['BRACKET']):fixing('Bracket foot '+str(i+1),x,y,0,'z',8,-1.6,4.4)
    for i,(x,y) in enumerate(D['FEET']):
        fixing('Tower foot '+str(i+1),x,y,0,'z',8,-1.6,4.4)
        screw=zc(x,y,27.1,35.1,1.5)
        join(screw,zc(x,y,35.1,38.1,2.75))
        cut(screw,prism_hex(x,y,0,36.8,38.2,2.5,'z'))
        nut=cut(prism_hex(x,y,0,28,30.4,5.5,'z'),zc(x,y,27.9,30.5,1.5))
        add(f'Cover {i+1} screw M3 x 8',screw,'metal','lid bolts')
        add(f'Cover {i+1} nut M3',nut,'metal','fastener')
    for i,(x,z) in enumerate(D['UP_SCREWS']):fixing('Upright '+str(i+1),x,0,z,'y',8,-3.1,3.1)
    for i,(x,z) in enumerate(D['UPPER_FIXINGS'],1):
        fixing('Tower tie '+str(i),x,0,z,'y',8,-.8,4.25)
    export_and_check(app,doc,design,root,solids,meshes,occs,work)

def check_installation(solids, meshes):
    by_name=dict(solids)
    groups={m['name']:m['group'] for m in meshes}
    base=['Motherboard','Central slide bracket']
    tower='Twin tower cassette with four integral feet'
    cover='Lift off cover with central filler and drawer locks'
    feet=[n for n in by_name if n.startswith(('Tower foot ','Bracket foot '))]
    head=[n for n in by_name if groups[n] in ('baffle','deck','sensor') or n=='Sensor daughterboard']
    trays=[n for n in by_name if groups[n] in ('tray','sample')]
    upright_bolts=[n for n in by_name if n.startswith(('Upright ','Tower tie ')) and groups[n]=='fastener']
    head.extend(n for n in by_name if n.startswith('Upright contact '))
    shutter='Lift out solder window shutter'
    stages=[('Tower installation',[tower],base+[n for n in feet if n.startswith('Bracket')],(0,0,1),39),
            ('Sensor stack insertion',head,base+[tower]+feet,(0,0,1),41),
            ('Cover', [cover],base+[tower,shutter]+feet+head+trays+upright_bolts,(0,0,1),40),
            ('Shutter insertion',[shutter],base+[tower]+feet+head+upright_bolts,(0,0,1),40)]
    for st,x,side,t in D['STATIONS']:
        names=[n for n in trays if n.endswith(' '+str(st))]
        stages.append(('Drawer '+str(st),names,base+[tower]+head+feet+upright_bolts,(0,side,0),20))
    for index,(x,y) in enumerate(D['FEET'],1):
        nut=f'Cover {index} nut M3'
        stages.append((nut,[nut],base+[tower]+feet+head+trays+upright_bolts,(0,1 if y>0 else -1,0),14))
    for index, (x,z) in enumerate(D['UP_SCREWS'],1):
        screw=f'Upright {index} screw M2 x 8'
        nut=f'Upright {index} nut M2'
        fixed=base+[tower]+feet+head+[n for n in upright_bolts if n not in (screw,nut)]
        stages.append((nut,[nut],fixed,(0,1,0),22))
        stages.append((screw,[screw],fixed+[nut],(0,-1,0),28))
        # Straight 1.5 mm hex key, screened with a conservative 2 mm round shank.
        key=f'Upright {index} hex key clearance'
        by_name[key]=yc(x,-26,-5.1,z,1)
        stages.append((key,[key],fixed+[nut],(0,-1,0),22))
    for index,(x,z) in enumerate(D['UPPER_FIXINGS'],1):
        screw=f'Tower tie {index} screw M2 x 8'; nut=f'Tower tie {index} nut M2'
        fixed=base+[tower]+feet+head+trays+[n for n in upright_bolts if n not in (screw,nut)]
        stages.append((nut,[nut],fixed,(0,1,0),24))
        stages.append((screw,[screw],fixed+[nut],(0,-1,0),28))
        key=f'Tower tie {index} hex key clearance'
        by_name[key]=yc(x,-26,-2.8,z,1)
        stages.append((key,[key],fixed+[nut],(0,-1,0),22))
    # Construction gauges travel with the upright. They reserve component height without placing circuitry.
    for st,x,sg,t in D['STATIONS']:
        mid=x-sg*4.5
        n=f'Upper component space opposite path {st}'
        by_name[n]=sidebox(sg,mid-4.95,mid+4.95,.8,3.3,23.0,36.05)
        head.append(n)
        stages.append((n+' lid check',[cover],[n],(0,0,1),40))
    # Lower wire starting pitch, insulation and bend are gauges until measured on a part.
    # Include the formed lower leads in the insertion group. The nominal tips stop at the top face.
    for station,x,sg,_ in D['STATIONS']:
        lx,ly,direction=D['lower_landing'](x,sg)
        for pin,side in [(1,-1),(2,1)]:
            path=[]
            for j in range(9):
                ang=math.pi*j/16
                path.append((x+direction*(6.6+1.6*math.sin(ang)),
                             ly+direction*side*(2.5-1.23*j/8),8.75-1.6*(1-math.cos(ang))))
            path.append((lx,ly+direction*side*1.27,.02))
            for j,(a,b) in enumerate(zip(path,path[1:])):
                n=f'Lower path {station} wire {pin} segment {j}'
                by_name[n]=rod(a,b,.35)
                head.append(n)
                # Include the installed position independently of the insertion sweep.
                piece=by_name[n]
                for obstacle in base+[tower]+feet+trays+upright_bolts:
                    other=by_name[obstacle]
                    if piece.boundingBox.intersects(other.boundingBox):
                        test=M.copy(piece)
                        ok=M.booleanOperation(test,other,f.BooleanTypes.IntersectionBooleanType)
                        if not ok or (test.isValid and test.lumps.count and test.volume*1000>.0001):
                            raise ValueError(f'{n} installed interference with {obstacle}')
    # The lid and seam shutter lift off. Fixed hardware, coupons, all sensors and the
    # formed lower leads remain installed for rework. The tip sweeps outward along
    # its axis. Its nondecreasing radii make the seated tool the limiting envelope.
    tool_obstacles=base+[tower]+feet+head+trays+upright_bolts+[n for n in by_name if n.startswith('Cover ') and 'nut' in n]
    # Coordinates include the specified 0.25 mm extra tool envelope. Actual upper
    # amplifier packages are screened on the PCB. The high construction blocks
    # in head are envelope checks independent of tip profiling.
    for pin,x in enumerate(D['SEAM_X'],1):
        for part,gauge in tool_solids(x):
            for n in tool_obstacles:
                # The intended contact at the front pad is the target.
                if n.startswith('Upright contact '):continue
                ob=by_name[n]
                if not gauge.boundingBox.intersects(ob.boundingBox):continue
                chk=M.copy(gauge)
                if not M.booleanOperation(chk,ob,f.BooleanTypes.IntersectionBooleanType):
                    raise ValueError(f'Tool intersection failed: contact {pin}, {n}')
                if chk.isValid and chk.lumps.count and chk.volume*1000>.0001:
                    bb=chk.boundingBox
                    xyz=[[round(getattr(p,axis)*10,2) for axis in 'xyz'] for p in (bb.minPoint,bb.maxPoint)]
                    raise ValueError(f'Tool contact {pin}, segment {part} intersects {n} by {chk.volume*1000:.5f} mm3 at {xyz}')
    bounds={n:([getattr(b.boundingBox.minPoint,k)*10 for k in 'xyz'],
               [getattr(b.boundingBox.maxPoint,k)*10 for k in 'xyz']) for n,b in by_name.items()}
    for label,moving,obstacles,axis,travel in stages:
        for dist in [0,.2,.4,.6,.8]+list(range(1,travel+1)):
            offset=[v*dist for v in axis]
            tr=c.Matrix3D.create();tr.translation=V(*(v/10 for v in offset))
            for n in moving:
                lo,hi=bounds[n]
                for o in obstacles:
                    a,b=bounds[o]
                    if any(hi[k]+offset[k]<=a[k]+1e-5 or lo[k]+offset[k]>=b[k]-1e-5 for k in range(3)):continue
                    copy=M.copy(by_name[n]);M.transform(copy,tr)
                    if not M.booleanOperation(copy,by_name[o],f.BooleanTypes.IntersectionBooleanType):
                        raise ValueError(f'{label}: intersection failed for {n}, {o} at {dist} mm')
                    if copy.isValid and copy.lumps.count and copy.volume*1000>.0001:
                        raise ValueError(f'{label}: {n} meets {o} at {dist} mm')
    return len(stages)

def export_and_check(app,doc,design,root,solids,meshes,occs,work):
    # Run Fusion's interference checker on the complete installed assembly.
    selection=c.ObjectCollection.create()
    for occ in occs: selection.add(occ)
    opts=design.createInterferenceInput(selection)
    opts.areCoincidentFacesIncluded=False
    hits=design.analyzeInterference(opts)
    clashes=[(i.entityOne.name,i.entityTwo.name,round(i.interferenceBody.volume*1000,5)) for i in hits]
    (work/'interferences.json').write_text(json.dumps(clashes,indent=2))
    if clashes: raise ValueError('Installed interference: '+str(clashes[:20]))
    # Check the full SD socket lid service volume outside its PCB planes.
    service=box(28,45,-20.6,-5.8,.001,17.5)
    for name,body in solids:
        if not service.boundingBox.intersects(body.boundingBox):continue
        trial=M.copy(service)
        if not M.booleanOperation(trial,body,f.BooleanTypes.IntersectionBooleanType):
            raise ValueError('SD lid intersection failed: '+name)
        if trial.isValid and trial.lumps.count and trial.volume*1000>.0001:
            raise ValueError('SD lid service overlap: '+name)
    motions=check_installation(solids,meshes)
    out=HERE/'ISS26A General Fit.f3d'
    vp=app.activeViewport
    cam=vp.camera
    cam.viewOrientation=c.ViewOrientations.IsoTopRightViewOrientation
    vp.camera=cam; vp.fit()
    if not design.exportManager.execute(design.exportManager.createFusionArchiveExportOptions(str(out),root)):
        raise RuntimeError('Native export failed')
    reopened=app.importManager.importToNewDocument(app.importManager.createFusionArchiveImportOptions(str(out)))
    if not reopened: raise RuntimeError('Native reopen failed')
    try:
        active=f.Design.cast(app.activeProduct).rootComponent
        check={o.component.name:o.component.bRepBodies.item(0).volume for o in active.occurrences}
        assert len(check)==len(solids)
        for name,a in solids: assert abs(check[name]-a.volume)<.0001, name
    finally: reopened.close(False)
    (work/'mesh.json').write_text(json.dumps(meshes,separators=(',',':')))
    print(f'Fusion {app.version}. {len(solids)} separate solids, {len(clashes)} solid interferences, {motions} installation paths sampled. F3D reopened and volumes matched.')
    doc.close(False)
