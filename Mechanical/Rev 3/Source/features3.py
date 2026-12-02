"""Add native thickness driven sample bodies, pocket stops and identification to the cassette."""
from pathlib import Path
import json
import sys
import traceback
import adsk.core as c
import adsk.fusion as f

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path[:0]=[str(REV/'Source'),str(REV.parent/'Rev 2 M2.5'/'Source'),str(REV.parent/'Rev 1'/'Source')]
import optics as o
import geometry as g
import build as base
from build3 import NAME
V=c.ValueInput
J=f.FeatureOperations.JoinFeatureOperation
NEW=f.FeatureOperations.NewBodyFeatureOperation

def log(msg):
    with (WORK/'native.log').open('a') as file: print(msg,file=file)

def shape(comp,name,loops,z,height,mode):
    sk=comp.sketches.add(comp.xYConstructionPlane)
    sk.name=name+' profile'
    sk.isComputeDeferred=True
    for loop in loops:
        pts=[g.point(x,y,0) for x,y in loop]
        for a,b in zip(pts,pts[1:]+pts[:1]):
            sk.sketchCurves.sketchLines.addByTwoPoints(a,b)
    sk.isComputeDeferred=False
    count=sk.profiles.count
    assert count==len(loops),(name,count,len(loops))
    pc=c.ObjectCollection.create()
    for p in sk.profiles: pc.add(p)
    ext=comp.features.extrudeFeatures
    inp=ext.createInput(pc,mode)
    inp.startExtent=f.OffsetStartDefinition.create(V.createByString(z))
    inp.setOneSideExtent(f.DistanceExtentDefinition.create(V.createByString(height)),f.ExtentDirections.PositiveExtentDirection)
    feature=ext.add(inp)
    feature.name=name
    sk.isVisible=False
    assert feature.healthState==f.FeatureHealthStates.HealthyFeatureHealthState,(name,feature.errorOrWarningMessage)
    return feature

def station_mark(comp,x,s,st,material):
    plane=comp.xZConstructionPlane
    sk=comp.sketches.add(plane)
    sk.name=f'Station {st} identification'
    normal=plane.geometry.normal.y
    assert abs(normal)>.99
    height=V.createByString('1.82 mm')
    inp=sk.sketchTexts.createInput3("'"+material+"'",height)
    inp.fontName='Arial'
    inp.textStyle=f.TextStyles.TextStyleBold
    a,b=[sk.modelToSketchSpace(g.point(x-s*2.1+dx,s*19.76,27.45+dz)) for dx,dz in ((-7.15,-2.8),(7.15,2.8))]
    inp.setAsMultiLine(c.Point3D.create(min(a.x,b.x),min(a.y,b.y),0),c.Point3D.create(max(a.x,b.x),max(a.y,b.y),0),
                       c.HorizontalAlignments.CenterHorizontalAlignment,c.VerticalAlignments.MiddleVerticalAlignment,0)
    origin=sk.sketchToModelSpace(c.Point3D.create(0,0,0))
    along=sk.sketchToModelSpace(c.Point3D.create(1,0,0))
    up=sk.sketchToModelSpace(c.Point3D.create(0,1,0))
    inp.isHorizontalFlip=(along.x-origin.x)*(-s)<0
    inp.isVerticalFlip=up.z<origin.z
    text=sk.sketchTexts.add(inp)
    ext=comp.features.extrudeFeatures
    profiles=c.ObjectCollection.create()
    profiles.add(text)
    cut=ext.createInput(profiles,f.FeatureOperations.CutFeatureOperation)
    cut.startExtent=f.OffsetStartDefinition.create(V.createByReal(s*1.976/normal))
    direction=f.ExtentDirections.NegativeExtentDirection if s*normal>0 else f.ExtentDirections.PositiveExtentDirection
    cut.setOneSideExtent(f.DistanceExtentDefinition.create(V.createByString('0.25 mm')),direction)
    feature=ext.add(cut)
    feature.name=f'Station {st} blind engraving'
    sk.isVisible=False
    assert feature.healthState==f.FeatureHealthStates.HealthyFeatureHealthState,feature.errorOrWarningMessage
    return [text.textParameter.textValue]

def backing(comp,x,s):
    # Increase the wall on the chamber side, leaving the provider envelope and the engraved outer surface fixed.
    # The upper ramp grows the backing gradually on the inverted print; the shorter lower land clears the rail screw.
    normal=comp.yZConstructionPlane.geometry.normal.x
    for name,half,profile in (
        ('Identity backing',9.29,[(18.34,22.65),(18.34,32.44),(19.12,33.26),(19.18,33.26),(19.18,22.65)]),
        ('Thickness backing',7.58,[(18.55,19.13),(18.55,22.66),(18.94,23.06),(19.18,23.06),(19.18,19.13)])):
        sk=comp.sketches.add(comp.yZConstructionPlane)
        sk.name=name+' section '+str(x)
        points=[sk.modelToSketchSpace(g.point(0,s*y,z)) for y,z in profile]
        for a,b in zip(points,points[1:]+points[:1]):
            sk.sketchCurves.sketchLines.addByTwoPoints(a,b)
        assert sk.profiles.count==1
        ext=comp.features.extrudeFeatures
        inp=ext.createInput(sk.profiles.item(0),J)
        inp.startExtent=f.OffsetStartDefinition.create(V.createByString(str((x-half)/normal)+' mm'))
        direction=f.ExtentDirections.PositiveExtentDirection if normal>0 else f.ExtentDirections.NegativeExtentDirection
        inp.setOneSideExtent(f.DistanceExtentDefinition.create(V.createByString(str(2*half)+' mm')),direction)
        feature=ext.add(inp)
        feature.name=name+' '+str(x)
        sk.isVisible=False
        assert feature.healthState==f.FeatureHealthStates.HealthyFeatureHealthState
    assert comp.bRepBodies.count==1 and comp.bRepBodies.item(0).lumps.count==1

def rail_backing(comp,x,s):
    ax=o.axes(x)['Rail'][0]
    lo,hi=ax-3.75,ax+3.75
    z0=8.71 if s<0 else 7.83
    # Preserve the complete internal clearance for the rail nut and frame. The added wall is outside the shell.
    plane=comp.yZConstructionPlane
    sk=comp.sketches.add(plane)
    sk.name='Rail pocket wall section '+str(x)
    normal=plane.geometry.normal.x
    profile=[(19.68,z0),(20.34,z0),(20.34,22.34),(19.74,22.98),(19.68,22.98)]
    points=[sk.modelToSketchSpace(g.point(0,s*y,z)) for y,z in profile]
    for a,b in zip(points,points[1:]+points[:1]):sk.sketchCurves.sketchLines.addByTwoPoints(a,b)
    ext=comp.features.extrudeFeatures
    inp=ext.createInput(sk.profiles.item(0),J)
    inp.startExtent=f.OffsetStartDefinition.create(V.createByString(str(lo/normal)+' mm'))
    inp.setOneSideExtent(f.DistanceExtentDefinition.create(V.createByString(str(hi-lo)+' mm')),
                         f.ExtentDirections.PositiveExtentDirection if normal>0 else f.ExtentDirections.NegativeExtentDirection)
    ext.add(inp).name='Rail screw outer wall '+str(x)
    sk.isVisible=False
    ends=[[(lo-.03,s*19.74),(lo+.60,s*20.37),(lo-.03,s*20.37)],
          [(hi+.03,s*19.74),(hi-.60,s*20.37),(hi+.03,s*20.37)]]
    shape(comp,'Rail wall insertion chamfers '+str(x),ends,f'{z0-.01} mm',f'{23.00-z0:.3f} mm',f.FeatureOperations.CutFeatureOperation)
    assert comp.bRepBodies.count==1 and comp.bRepBodies.item(0).lumps.count==1

def run(_):
    app=c.Application.get()
    im=app.importManager
    doc=im.importToNewDocument(im.createFusionArchiveImportOptions(str(WORK/'mechanics.f3d')))
    try:
        (WORK/'native.log').write_text('')
        doc.name=NAME
        d=f.Design.cast(app.activeProduct)
        d.designType=f.DesignTypes.ParametricDesignType
        root=d.rootComponent
        known={occ.component.name:occ.component for occ in root.occurrences}
        params=d.userParameters
        out={}
        for st,x,s,th,material in o.T:
            log(f'Station {st} parameter features')
            p=f'S{st}_coupon_thickness' if th else 'S4_control_pocket_height'
            v=th or 8.3785
            params.add(p,V.createByString(f'{v} mm'),'mm','Specimen thickness' if th else 'Empty control retains matching corner stops')
            if th:
                occ=root.occurrences.addNewComponent(c.Matrix3D.create())
                comp=occ.component
                comp.name=f'{st} {material} specimen'
                sample=shape(comp,'Chamfered specimen',[o.sample_points(x,s*o.Y)],'13.03 mm',p,NEW)
                sb=sample.bodies.item(0)
                sb.name=comp.name
                sb.appearance=d.appearances.itemByName('Rev 1 sample')
            for name,side in (('Sensor frame',False),('Coupon rail',True)):
                comp=known[f'{st} {name}']
                shape(comp,'Two diagonal upper stops',[o.lip_polygon(x,s,k,side) for k in (-1,1)],
                      '13.21 mm + '+p,'0.55 mm',J)
                assert comp.bRepBodies.count==1 and comp.bRepBodies.item(0).lumps.count==1
            tower=known['Tower '+('1 and 3' if s<0 else '2 and 4')]
            backing(tower,x,s)
            rail_backing(tower,x,s)
            out[str(st)]=station_mark(tower,x,s,st,material)
            log(out[str(st)])
        sections=d.analyses.sectionAnalyses
        for zside in (-1,1):
            plane=root.xZConstructionPlane
            inp=sections.createInput(plane,zside*1.055/plane.geometry.normal.y)
            section=sections.add(inp)
            section.name='Optical centers '+('1 and 3' if zside<0 else '2 and 4')
            section.isLightBulbOn=False
        assert d.computeAll()
        (WORK/'parameters.json').write_text(json.dumps(out,indent=2))
        v=app.activeViewport
        camera=v.camera
        camera.isSmoothTransition=False
        camera.cameraType=c.CameraTypes.OrthographicCameraType
        camera.eye=g.point(152,-151,107)
        camera.target=g.point(65,0,16)
        camera.upVector=c.Vector3D.create(0,0,1)
        camera.viewExtents=10.7
        v.camera=camera
        v.refresh()
        target=REV/(NAME+'.f3d')
        assert d.exportManager.execute(d.exportManager.createFusionArchiveExportOptions(str(target),root))
        log('Complete')
    except BaseException:
        log(traceback.format_exc())
        raise
    finally:
        doc.close(False)
