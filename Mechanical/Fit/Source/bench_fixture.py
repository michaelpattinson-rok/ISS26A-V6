"""Create the bench nest and removable probe carrier as a local STEP assembly in Fusion."""
from pathlib import Path
import runpy
import adsk.core as c
import adsk.fusion as f

SOURCE=Path(__file__).resolve().parent
api=runpy.run_path(str(SOURCE/'fusion_fit.py'))
D=api['D']
box, yc, cut, join = (api[k] for k in ('box','yc','cut','join'))


def run(_context):
    app=c.Application.get()
    doc=app.documents.add(c.DocumentTypes.FusionDesignDocumentType)
    doc.name='V6 upright bench fixture'
    try:
        design=f.Design.cast(app.activeProduct)
        design.designType=f.DesignTypes.DirectDesignType
        root=design.rootComponent
        # Main body rests on the bench at negative Z. The board is backed directly
        # opposite the contact row, with access to the amplifier components above.
        nest=box(44.8,104.5,-9.0,6.0,-7.2,-4.6)
        join(nest,box(46.2,103.5,.8,5.4,-5.0,8.3))
        for x in (60,90): cut(nest,yc(x,.7,5.5,4.55,1.1))
        # Left stop rejects the projecting right ear when the board is reversed.
        join(nest,box(44.8,46.8,-1.8,3.4,-5.2,30.75))
        # Shelves locate the two shoulders in Z while M1 and M2 clamp the board.
        for x0,x1 in ((56.8,59.0),(90.9,93.2)):
            join(nest,box(x0,x1,-.35,2.2,-4.75,2.4))
        # Two clamping towers align the FR4 plate. M3 through bolts draw the plate
        # against hard stop faces at Y=-8.0; set actual receptacle heights in a gauge.
        for x in (55.2,94.8):
            join(nest,box(x-1.95,x+1.95,-8,3.7,-4.8,3.85))
            # Relief keeps PCB shoulders and front face clear above the step.
            cut(nest,box(x-2.05,x+2.05,-8.1,.8,2.1,4.0))
            cut(nest,yc(x,-8.2,5.7,-.75,1.6))
        insert=box(52.7,97.3,-12,-8,-3.7,4.5)
        for x in (55.2,94.8): cut(insert,yc(x,-12.1,-7.9,-.75,1.6))
        for x in D['SEAM_X']: cut(insert,yc(x,-12.1,-7.9,1.35,.495))
        for name,body in [('Bench nest PETG',nest),('Precision contact plate FR4',insert)]:
            assert body.isSolid and body.lumps.count==1
            occ=root.occurrences.addNewComponent(c.Matrix3D.create())
            occ.component.name=name;occ.component.bRepBodies.add(body).name=name
        opts=design.exportManager.createSTEPExportOptions(str(SOURCE.parent/'Upright bench fixture.step'),root)
        if not design.exportManager.execute(opts): raise RuntimeError('STEP export failed')
        reopened=app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(str(SOURCE.parent/'Upright bench fixture.step')))
        try:
            check=f.Design.cast(app.activeProduct).rootComponent
            solids=[b for o in check.allOccurrences for b in o.component.bRepBodies]
            assert len(solids)==2
            assert all(abs(a-b)<.0001 for a,b in zip(sorted(body.volume for body in solids),sorted((nest.volume,insert.volume))))
        finally:reopened.close(False)
        print('Bench fixture STEP reopened. Both bodies and volumes matched.')
    finally:doc.close(False)
