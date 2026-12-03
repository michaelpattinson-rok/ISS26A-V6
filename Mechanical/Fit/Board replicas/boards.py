"""Build the two drill accurate boards and their fitted components using KiCad Python."""
import csv
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path

import pcbnew as pcb

from mesh import GLB, Mesh, prism, rotate, rounded_rect

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
INPUTS=ROOT/'Visual Rendering'/'Inputs'
WORK=HERE/'.work'
NAMES=('Motherboard','Daughterboard')
SKIN=.18
THICK=1.60


def footprint_lists(name):
    with (ROOT/name/'Factory CPL.csv').open(encoding='utf-8-sig') as src:
        factory={r['Designator']:r['Layer'] for r in csv.DictReader(src)}
    hand={}
    with (ROOT/'Hand BOM.csv').open(encoding='utf-8-sig') as src:
        for r in csv.DictReader(src):
            if r['Board']!=name or r['Manufacturer part'] in ('FDS100','FDS1010') or r['References']=='Removable card':
                continue
            hand.update({ref.strip():r['Manufacturer part'] for ref in r['References'].split(',')})
    assert not (factory.keys() & hand.keys())
    return factory,hand


class Board:
    def __init__(self,name):
        self.name=name
        self.board=pcb.LoadBoard(str(ROOT/name/(name+'.kicad_pcb')))
        self.hash=sha256((ROOT/name/(name+'.kicad_pcb')).read_bytes()).hexdigest()
        assert self.hash==(INPUTS/(name+'.sha256')).read_text().strip(), 'Refresh the KiCad gallery inputs before rebuilding'
        self.ox,self.oy=(100,100) if name=='Motherboard' else (0,70)
        self.factory,self.hand=footprint_lists(name)
        self.parts=[]
        self.placements={}
        self.drills=[]
        self.contacts={}
        self.art={}
        self.approx=[]

    def xy(self,pt):
        return round(pcb.ToMM(pt.x)-self.ox,6),round(self.oy-pcb.ToMM(pt.y),6)

    def native(self,x,y):
        return round((x+self.ox)*1e6),round((self.oy-y)*1e6)

    def part(self,name,color,mesh,kind='normal_part'):
        assert mesh.faces, name
        self.parts.append((name,color,mesh,kind))

    def extrude(self,polys,lo,hi):
        mesh=Mesh()
        for i in range(polys.OutlineCount()):
            chain=[polys.COutline(i),*(polys.CHole(i,j) for j in range(polys.HoleCount(i)))]
            rings=[[self.xy(c.CPoint(k)) for k in range(c.PointCount())] for c in chain]
            mesh.add(prism(rings,lo,hi))
        return mesh

    def silk(self):
        # The flat KiCad meshes contain the plotted front and back ink, with
        # visibility, mirroring, fonts and solder-mask clipping already applied.
        src=GLB(INPUTS/(self.name+' surfaces.glb'))
        faces={}
        for m in src.doc['meshes']:
            if not m['name'].endswith('_silkscreen'):continue
            poly=pcb.SHAPE_POLY_SET()
            for pts,tris,_ in src.primitives(m):
                side='Front' if pts[0][1]>0 else 'Back'
                points=[self.native(x*1000,-z*1000) for x,_,z in pts]
                for a,b,c in tris:
                    (x,y),(u,v),(s,t)=points[a],points[b],points[c]
                    area=(u-x)*(t-y)-(v-y)*(s-x)
                    if not area:continue
                    poly.NewOutline()
                    for i in ((a,b,c) if area>0 else (a,c,b)):
                        poly.Append(*points[i])
            poly.Simplify()
            assert side not in faces
            faces[side]=poly
        assert set(faces)=={'Front','Back'}
        return faces

    def laminate(self):
        outline=pcb.SHAPE_POLY_SET()
        assert self.board.GetBoardPolygonOutlines(outline,False) and outline.OutlineCount()==1
        assert pcb.ToMM(self.board.GetDesignSettings().GetBoardThickness())==THICK
        holes=pcb.SHAPE_POLY_SET()
        gold={s:pcb.SHAPE_POLY_SET() for s in ('Front','Back')}
        for fp in self.board.GetFootprints():
            ref=fp.GetReference()
            for pad in fp.Pads():
                num=pad.GetNumber()
                xy=self.xy(pad.GetPosition())
                if ref.startswith(('H','M','D')) and pad.GetDrillSize().x:
                    pad.TransformHoleToPolygon(holes,0,1000,pcb.ERROR_OUTSIDE)
                    self.drills.append({'ref':ref,'pin':num,'xy':xy,'size':[pcb.ToMM(pad.GetDrillSize().x),pcb.ToMM(pad.GetDrillSize().y)],'angle':pad.GetOrientationDegrees()})
                # Only the exposed detector rings, connectors, fuse and relay lands
                # need gold. There is no routed copper pattern in the laminate.
                if not (ref.startswith(('J','D')) or self.name=='Motherboard' and ref in ('F1','U41','L1')):continue
                for side,cu,mask in [('Front',pcb.F_Cu,pcb.F_Mask),('Back',pcb.B_Cu,pcb.B_Mask)]:
                    if not (pad.IsOnLayer(cu) and pad.IsOnLayer(mask)):continue
                    ps=pcb.SHAPE_POLY_SET()
                    pad.TransformShapeToPolygon(ps,cu,0,1500,pcb.ERROR_INSIDE)
                    gold[side].Append(ps)
                    if ref in ('J1','J2') and num.isdigit():
                        self.contacts[f'{ref}.{num}']={'xy':xy,'side':side,'size':[pcb.ToMM(pad.GetSize().x),pcb.ToMM(pad.GetSize().y)]}
        holes.Simplify()
        outline.BooleanSubtract(holes)
        assert len(self.drills)==16
        self.part('Green board core',2,self.extrude(outline,SKIN,THICK-SKIN))
        inks=self.silk()
        for side,lo,hi in [('Front',THICK-SKIN,THICK),('Back',0,SKIN)]:
            pads=gold[side]
            pads.Simplify()
            pads.BooleanIntersection(outline)
            ink=inks[side]
            # Printed ink gains 0.030 mm per edge. This also joins the
            # single-point tangencies in several KiCad stroke glyphs.
            ink.Inflate(30000,pcb.CORNER_STRATEGY_ROUND_ALL_CORNERS,2000)
            ink.BooleanIntersection(outline)
            ink.BooleanSubtract(pads)
            mask=pcb.SHAPE_POLY_SET(outline)
            mask.BooleanSubtract(ink)
            mask.BooleanSubtract(pads)
            self.part(side+' green solder mask',2,self.extrude(mask,lo,hi))
            self.part(side+' gold lands',4,self.extrude(pads,lo,hi))
            self.part(side+' white silkscreen',5,self.extrude(ink,lo,hi))
            self.art[side]={'ink_islands':ink.OutlineCount(),'land_islands':pads.OutlineCount()}

    def record_package(self,ref,mesh,source,color=3):
        fp=self.board.FindFootprintByReference(ref)
        assert fp and ref not in self.placements
        side='Front' if fp.GetLayer()==pcb.F_Cu else 'Back'
        ops='Hand' if ref in self.hand else 'Factory'
        if ref in self.factory:assert (side=='Front')==(self.factory[ref]=='Top')
        name=f'{ref}  {fp.GetValue()}  ({ops.lower()}, {side.lower()})'
        self.placements[ref]={'side':side,'assembly':ops,'source':source,'xy':self.xy(fp.GetPosition()),'bounds':mesh.bounds(),'volume':name}
        self.part(name,color,mesh)

    def packages(self):
        src=GLB(INPUTS/(self.name+' packages.glb'))
        for idx in src.doc['nodes'][0]['children']:
            node=src.doc['nodes'][idx]
            ref=node['name']
            child=src.doc['nodes'][node['children'][0]]
            assert len(node['children'])==1 and not {'rotation','translation','matrix'}.intersection(child)
            data=src.doc['meshes'][child['mesh']]
            px,_,pz=node['translation']; q=node.get('rotation',(0,0,0,1))
            fp=self.board.FindFootprintByReference(ref)
            front=fp.GetLayer()==pcb.F_Cu
            base=THICK if front else 0.
            loc=self.xy(fp.GetPosition())
            assert math.dist(loc,(1000*px,-1000*pz))<.03,(self.name,ref,loc,(1000*px,-1000*pz))
            mesh=Mesh()
            for pts,tris,mat in src.primitives(data):
                ids=[]
                for v in pts:
                    x,y,z=rotate(v,q)
                    ids.append(mesh.vertex(((px+x)*1000,-(pz+z)*1000,base+y*1000)))
                # Highlight visible leads on the larger packages. Small passives
                # form a black body at their exact package size.
                paint=4 if (ref.startswith('U') or data['name'].startswith(('C_1210','C_1206'))) and min(mat[:3])>.25 else None
                for a,b,c in tris: mesh.face(ids[a],ids[b],ids[c],paint)
            self.record_package(ref,mesh,data['name'])
        if self.name=='Motherboard':
            self.other_packages()
        assert set(self.placements)==self.factory.keys()|self.hand.keys(),(self.name,(self.factory.keys()|self.hand.keys())-self.placements.keys())

    def other_packages(self):
        with gzip.open(INPUTS/'Rev 3 geometry.json.gz') as f:
            bodies=json.load(f)
        [(group,name,xyz,tri)]=[row for row in bodies if row[0]=='Hand fitted keyed J1']
        mesh=Mesh()
        points=list(zip(*([iter(xyz)]*3)))
        ids=[mesh.vertex((x,y,z+THICK)) for x,y,z in points]
        for a,b,c in zip(*([iter(tri)]*3)):
            x=sum(points[i][0] for i in (a,b,c))/3
            mesh.face(ids[a],ids[b],ids[c],4 if x < -1.5471 or x > -.0469 else None)
        self.record_package('J1',mesh,'MicroLab experiment template, keyed plug in Rev 3')
        self.connector_and_discretes()

    def connector_and_discretes(self, *, for_print=True):
        pos=json.loads((INPUTS/'placements.json').read_text())
        for ref in ('F1','J4','U41','Y1'):
            p=pos[ref]; cx,cy=p['center']
            mesh=Mesh()
            def block(rings,lo,hi,paint=None):
                sub=prism(rings,THICK+lo,THICK+hi)
                sub.colors=[paint]*len(sub.faces)
                mesh.add(sub)
            def rect(x,y,w,h,lo,hi,paint=None,r=0):
                block([rounded_rect(cx+x,cy+y,w,h,r)],lo,hi,paint)
            if ref=='F1':
                # Nano2 451 in its 90 degree footprint. The separate end caps
                # meet the central ceramic on flat faces.
                rect(0,0,2.69,4.10,0,2.69,5,.12)
                for dy in (-2.55,2.55):rect(0,dy,2.69,1.0,0,2.69,4,.08)
                source='Littelfuse 0451 Nano2 body and two solder caps'
            elif ref=='U41':
                rect(0,0,4.4,4.3,.13,2.10,None,.16)
                for pad in p['pads']:
                    x,y=pad['center']; sign=1 if x>cx else -1
                    # Gull wing in side elevation, extruded along the lead width.
                    path=[(2.06,.91),(2.48,.91),(2.79,.18),(3.32,.18),(3.32,0),(2.67,0),(2.36,.72),(2.06,.72)]
                    sub=prism([[(cx+sign*a,b) for a,b in path]],-.22,.22)
                    item=Mesh()
                    ix=[item.vertex((a,y-c,THICK+b)) for a,b,c in sub.vertices]
                    for a,b,c in sub.faces:item.face(ix[a],ix[b],ix[c],4)
                    mesh.add(item)
                source='Panasonic AQY410S SOP4 drawing, formed terminals on routed pads'
            elif ref=='Y1':
                rect(0,0,3.2,2.5,0 if for_print else .06,.62,None,.12)
                rect(0,0,3.13,2.43,.62,.80,5,.13)
                if not for_print:
                    for pad in p['pads']:
                        x,y=pad['center']
                        rect(x-cx,y-cy,.79,.56,0,.07,4,.045)
                source='3.2 x 2.5 mm oscillator case and lid'
            else:
                # Coordinates from the closed top view in Molex SD-47219-001.
                # Anchor the view to the dimensioned case, then rotate it onto
                # the PCB using its eight terminals and the two pairs of nails.
                sx,sy=13.60/251,14.50/269
                def traced(points):
                    return [(cx+(315.5-x)*sx,cy+(y-234.5)*sy) for x,y in points]
                def detail(x1,y1,x2,y2,r=0):
                    return rounded_rect(cx+(315.5-(x1+x2)/2)*sx,cy+((y1+y2)/2-234.5)*sy,
                                        (x2-x1)*sx,(y2-y1)*sy,r)
                lip=[(441,369),(432,369),(429,367),(426,356),(423,352),(414,349),(394,345),
                     (371,342),(341,340),(316,339.5),(289,340),(260,342),(237,345),(217,349),
                     (208,352),(205,356),(202,366),(199,369),(190,369)]
                block([traced([(190,156),(194,155),(194,101),(436,101),(436,155),(441,156),*lip])],0,.42)
                contacts=[232.5+20.35*i for i in range(8)]
                block([detail(211,100,422,160,.22),*[detail(x-5.9,133,x+5.9,157,.12) for x in contacts]],.42,1.59)
                for left,right in ((191,201),(430,440)):
                    block([detail(left,154,right,365,.13)],.42,1.59)
                for left,right in ((194,209),(422,437)):
                    block([detail(left,101,right,153,.20)],.42,1.83,5)
                # Lower shell window exposes the contact springs. The side
                # window and curved card mouth stay open in the print mesh.
                cover=traced([(190,155),(207,155),(210,160),(395,160),(397,155),(441,155),*lip])
                window=detail(222,266,391,295,.30)
                latch=detail(405,245,422,295,.23)
                arrows=[traced([(211,192),(217,192),(217,209),(222,209),(214,228),(205,209),(211,209)]),
                        traced([(411,228),(419,228),(419,211),(425,211),(416,192),(407,211),(411,211)])]
                block([cover,window,latch,*arrows],1.59,1.78,5)
                for rib in (detail(239,167,368,183,.36),detail(240,304,391,322,.40)):
                    block([rib],1.78,1.90,5)
                for px in contacts:
                    # An empty hinged socket leaves its eight contacts sprung
                    # up. The tips are visible through the forward shell slot.
                    block([detail(px-3.0,138,px+3.0,284,.09)],.42,.65,4)
                    # Join the hidden underside of the free tip to its printed
                    # base. Its exposed profile still follows the spring, and
                    # the first strand in the window now has solid material below.
                    underside=[(282,.58),(258,.58),(256,1.40)] if for_print else [(282,.98),(268,1.28)]
                    strip=[(150,.65),(169,.74),(218,1.29),(241,1.56),(251,1.59),
                           (268,1.43),(282,1.12),*underside,(251,1.43),
                           (242,1.41),(219,1.14),(170,.59),(150,.50)]
                    # The profile lies in YZ. Extrude across the 0.30 mm
                    # terminal width shown in the front elevation.
                    side=prism([[(cy+(yy-234.5)*sy,zz) for yy,zz in strip]],-.15,.15)
                    finger=Mesh()
                    ix=[finger.vertex((cx+(315.5-px)*sx+x,y,THICK+z)) for y,z,x in side.vertices]
                    for a,b,c in side.faces:finger.face(ix[a],ix[b],ix[c],4)
                    mesh.add(finger)
                for pad in p['pads']:
                    x,y=pad['center']
                    if pad['name']=='SH':
                        rect(x-cx,y-cy,1.12,1.55,0,.25,4,.12)
                        if not for_print:
                            wall=math.copysign(6.72,x-cx)
                            rect(wall,y-cy,.15,1.08,.20,1.69,5,.04)
                    elif not for_print:
                        rect(x-cx,y-cy,.36,.94,0,.13,4,.045)
                        rect(x-cx,y-cy-.30,.30,.20,.11,.62,4,.045)
                source='Molex SD-47219-001 closed top view, 13.60 x 14.50 x 1.90 mm'
            self.record_package(ref,mesh,source)
            self.approx.append(ref)

    def supports(self):
        # Manual support contact at each otherwise isolated low package. Limit
        # these modifiers to the underside so they cannot generate top scaffolds.
        under=Mesh()
        for ref,r in self.placements.items():
            lo,hi=r['bounds']
            if r['side']=='Back':
                under.add(prism([rounded_rect((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,hi[0]-lo[0]+.36,hi[1]-lo[1]+.36)],lo[2]-.5,-.01))
        if self.name=='Motherboard' and 'J1' in self.placements:
            under.add(prism([rounded_rect(-2.7,0,5.82,34.20)],-1.5,2.15))
        if under.faces:
            self.part('PETG support under '+('MicroLab plug' if self.name=='Motherboard' else 'rear electronics'),None,under,'support_enforcer')
        keep=Mesh()
        for drill in self.drills:
            x,y=drill['xy']; w,h=drill['size']
            # Stop below the lower face to keep contact material out of bores.
            keep.add(prism([rounded_rect(x,y,w+.16,h+.16,min(w,h)/2)],-.4,THICK+.15))
        self.part('Keep the detector and mounting holes open',None,keep,'support_blocker')
        if self.name=='Motherboard':
            # The hinged socket is closed. PETG under the cover could not be
            # withdrawn. The sides, hinge and sprung contacts support the lid.
            pocket=prism([rounded_rect(36.5,-13.15,13.65,14.55,.20)],THICK+.35,THICK+1.68)
            self.part('Keep PETG out of the closed card socket',None,pocket,'support_blocker')

    def make(self):
        self.laminate()
        self.packages()
        self.supports()
        return self

    def labels(self):
        entries=list(self.board.GetDrawings())
        entries.extend(it for fp in self.board.GetFootprints() for it in fp.GraphicalItems())
        result=[]
        for it in entries:
            if it.GetLayer() not in (pcb.F_SilkS,pcb.B_SilkS) or not hasattr(it,'GetShownText') or not it.IsVisible():continue
            bb=it.GetBoundingBox();a=self.xy(bb.GetOrigin());b=self.xy(bb.GetEnd())
            result.append({'text':it.GetShownText(True),'side':'Front' if it.GetLayer()==pcb.F_SilkS else 'Back',
                           'box':[min(a[0],b[0]),min(a[1],b[1]),max(a[0],b[0]),max(a[1],b[1])]})
        return result
