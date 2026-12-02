"""Capture native assembly and station details from an unsaved copy of the editable archive."""
from pathlib import Path
import math
import sys
import adsk.core as c
import adsk.fusion as f
REV=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REV.parent/'Rev 1'/'Source'))
import geometry as g
import build as base
NAME='V6 Rev 3 Mechanical'

def run(_,shells_only=False):
    app=c.Application.get()
    im=app.importManager
    doc=im.importToNewDocument(im.createFusionArchiveImportOptions(str(REV/(NAME+'.f3d'))))
    try:
        dst=REV/'Views'
        dst.mkdir(exist_ok=True)
        d=f.Design.cast(app.activeProduct)
        root=d.rootComponent
        occs={o.component.name:o for o in root.occurrences}
        view=app.activeViewport
        def take(label,eye,target,extent):
            cam=view.camera
            cam.cameraType=c.CameraTypes.OrthographicCameraType
            cam.eye=g.point(*eye)
            cam.target=g.point(*target)
            cam.upVector=g.VEC(0,0,1)
            cam.viewExtents=extent
            cam.isSmoothTransition=False
            view.camera=cam
            view.refresh()
            assert view.saveAsImageFile(str(dst/(label+'.png')),1500,1000)
        take('Assembled cassette',(135,-180,102),(56,0,15),10.7)
        take('Tower markings',(75,140,22),(75,13,22),4.40)
        take('Tower markings 1 and 3',(75,-140,22),(75,-13,22),4.40)
        if shells_only:return
        for n,occ in occs.items():
            if (n.startswith('Tower ') or n=='M2.5 tower fasteners' or n=='Removable upper restraint'):
                occ.isLightBulbOn=False
        take('Wired frames',(116,-143,86),(75,0,17),6.4)
        for n,occ in occs.items():
            occ.isLightBulbOn=n.startswith('1 ')
        take('Station 1 assembled',(103,-94,63),(63,-10.5,18),3.85)
        section=d.analyses.sectionAnalyses.itemByName('Optical centers 1 and 3')
        section.isLightBulbOn=True
        take('Station 1 optical section',(65,-122,20),(65,-10.55,18),3.45)
        section.isLightBulbOn=False
        # In this unsaved view only, separate the removable components along their installation axes.
        hardware=occs['1 Station fasteners']
        pieces=[(b.name,g.BREP.copy(b),b.appearance) for b in hardware.bRepBodies]
        d.designType=f.DesignTypes.DirectDesignType
        occs={occ.component.name:occ for occ in root.occurrences}
        for n,occ in occs.items():
            if not n.startswith('1 '): continue
            delta={'1 Flange fork':(-13,0,6),'1 Ceramic keeper':(0,-11,0),'1 Coupon rail':(0,-24,1),
                   '1 Upper lead cap':(0,-9,0),'1 Lower wire cap':(5,0,0),'1 PP specimen':(0,-12,1)}.get(n)
            if delta: occ.transform2=g.translation(*delta)
            if n=='1 Station fasteners':
                for b in occ.bRepBodies: b.isLightBulbOn=False
        for name,b,appearance in pieces:
            occ=root.occurrences.addNewComponent(c.Matrix3D.create())
            occ.component.name='Exploded '+name
            key=name.split()[0]
            if 'x 6' in name:
                delta={'Frame':(0,0,5),'Fork':(-13,0,11),'Rail':(0,-24,6),'Keeper':(0,-11,5)}[key]
            else:
                delta={'Frame':(-4,0,-2),'Fork':(0,-4,0),'Rail':(0,-5,0),'Keeper':(0,0,-3)}[key]
            native=occ.component.bRepBodies.add(g.located(b,g.translation(*delta)))
            native.appearance=appearance
        take('Station 1 exploded',(114,-94,65),(60,-19,19),6.55)
    finally: doc.close(False)
