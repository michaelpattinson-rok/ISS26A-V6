"""Update the native Rev 2 PCB mounts while keeping the optics and housing as built."""
import importlib
import json
from pathlib import Path
import sys
import traceback

import adsk.core as c
import adsk.fusion as f

REV=Path(__file__).resolve().parents[1]
PROJECT=REV.parents[1]
PREV=REV.parent/'Rev 2'
WORK=REV/'.work'
NAME='V6 Rev 2 Mechanical M1.4'
sys.path[:0]=[str(REV/'Source'),str(REV.parent/'Rev 1'/'Source')]
import build as shared
from geometry import BREP,bounds,located,sidebox,subtract
import mounts
importlib.reload(mounts)
from mounts import bench, holder, read_mounts, restraint
import verify

def board_core(app,name):
    manager=app.importManager
    doc=manager.importToNewDocument(manager.createSTEPImportOptions(str(WORK/(name+'.step'))))
    try:
        root=f.Design.cast(app.activeProduct).rootComponent
        parts=[b for b in root.bRepBodies if b.isSolid] + [
            b for o in root.allOccurrences for b in o.bRepBodies if b.isSolid]
        assert len(parts)==1,(name,len(parts))
        transform=(shared.coordinate_system((-100,100,-1.6),(1,0,0),(0,1,0),(0,0,1))
                   if name.startswith(('Motherboard','Base coupon'))
                   else shared.coordinate_system((0,.8,70),(1,0,0),(0,0,1),(0,-1,0)))
        return located(parts[0],transform)
    finally:
        doc.close(False)

def group(name, body):
    if name.endswith(' populated'):
        return ('pcb' if body=='Routed FR4 core' else 'land' if ' land ' in body
                else 'plug' if body.startswith('J1 keyed') else 'package')
    if name.startswith('M2 ') or 'hardware' in name:
        return 'fastener'
    if name.startswith('Inverted tower'):
        return 'shell'
    if name[2:].startswith('FDS') and name.endswith('formed'):
        if body.endswith('solder envelope'):
            return 'detector solder'
        if body.startswith(('TO-5','3.6 mm','Ceramic','10 mm')):
            return 'detector'
        return 'upper wire' if 'FDS100 ' in name else 'lower wire'
    if name.endswith('seal'):
        return 'tape'
    if 'comb' in name:
        return 'seal'
    if name=='Eighteen solder fillet allowances':
        return 'solder'
    return 'structure'

def replace(a,boards,corpus):
    for occ in tuple(a.root.occurrences):
        name=occ.component.name
        if name in shared.MGMT_NAMES or 'Independent roof' in name:
            continue
        if name in ('Shared lower holder','Removable upper restraint'):
            assert occ.deleteMe(),name
            continue
        if name=='Inverted tower 1':
            # Open only the end cheek crossed by the near upper PCB screw.
            solid=BREP.copy(occ.bRepBodies.item(0))
            x=boards['Daughterboard']['M3'].x
            z=boards['Daughterboard']['M3'].transverse
            subtract(solid,sidebox(-1,x+1.04,x+1.46,3.39,19.78,z-1.48,z+1.48))
            assert occ.deleteMe(),name
            a.component(name,solid,'printed','shell',print_axis='-Z')
            continue
        for body in tuple(occ.bRepBodies):
            tag=body.name
            if name.startswith('M2 sleeves') and not tag.startswith('Removable tower joint'):
                assert body.nativeObject.deleteMe(),tag
                continue
            if name.endswith(' populated') and tag=='Routed FR4 core':
                assert body.nativeObject.deleteMe(),tag
                a.body(occ,tag,corpus[name.split()[0]],'plate','pcb')
            else:
                a.parts[(occ.fullPathName,tag)]=(BREP.copy(body),group(name,tag),'reference')
    main,up=boards['Motherboard'],boards['Daughterboard']
    a.component('Shared lower holder',holder(main,up),'printed','bracket',print_axis='-Z')
    a.component('Removable upper restraint',restraint(up),'lid','restraint',print_axis='-Z')
    fittings=a.create('M1.4 PCB screws and captive nuts')
    for m in list(main.values())+list(up.values()):
        a.body(fittings,m.ref+' M1.4 x 5 screw',m.screw(),'fastener','fastener')
        a.body(fittings,m.ref+' M1.4 nut',m.nut(),'fastener','fastener')

def fixtures(app,boards, corpus,data):
    doc=app.documents.add(c.DocumentTypes.FusionDesignDocumentType)
    doc.name='V6 M1.4 practice bracket and probe fixture'
    try:
        a=shared.Assembly(app,doc)
        practice=holder(boards['Base coupon'],boards['Upright coupon'],practice=True)
        seam=sorted(v[0] for v in data['Daughterboard']['joint']['J1'].values())
        nest,plate=bench(boards['Daughterboard'],seam)
        a.component('Central bracket M1.4',practice,'printed','fixture',print_axis='-Z')
        a.component('Upright bench nest M1.4',nest,'printed','fixture',print_axis='+Z')
        a.component('Precision contact plate FR4',plate,'reference','fixture')
        reference=a.create('KiCad board references',hide=True)
        for name in ('Base coupon','Base coupon 2.30 mm','Upright coupon','Daughterboard'):
            a.component(name,corpus[name],'plate','pcb',parent=reference)
        print_report=export_prints(a)
        folder=REV/'Fixtures'
        folder.mkdir(exist_ok=True)
        exporter=a.design.exportManager
        name='V6 M1.4 practice and bench'
        candidate=WORK/(name+'.f3d')
        candidate.unlink(missing_ok=True)
        assert exporter.execute(exporter.createFusionArchiveExportOptions(str(candidate),a.root))
        count=shared.compare_reopen(a,candidate)
        candidate.replace(folder/(name+'.f3d'))
        bench_doc=a.create('Bench fixture STEP')
        a.body(bench_doc,'Bench nest PETG',nest,'printed','fixture')
        a.body(bench_doc,'Precision contact plate FR4',plate,'reference','fixture')
        path=WORK/'Upright bench fixture M1.4.step'
        path.unlink(missing_ok=True)
        assert exporter.execute(exporter.createSTEPExportOptions(str(path),bench_doc.component))
        check=app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(str(path)))
        try:
            root=f.Design.cast(app.activeProduct).rootComponent
            found=[b for b in root.bRepBodies if b.isSolid] + [
                b for occ in root.allOccurrences for b in occ.bRepBodies if b.isSolid]
            assert len(found)==2,[b.name for b in found]
            expected=sorted(body.volume for body in (nest,plate))
            actual=sorted(body.volume for body in found)
            assert all(abs(a-b)<.00005 for a,b in zip(expected,actual)),(expected,actual)
        finally:
            check.close(False)
            doc.activate()
        path.replace(folder/path.name)
        return {'prints':print_report,'reopened_solids':count,'step_solids':len(found)}
    finally:
        doc.close(False)

def export_prints(a):
    folder=REV/'Print'
    folder.mkdir(exist_ok=True)
    manifest={}
    for name,(body,axis) in a.prints.items():
        verts,tris=shared.mesh(body)
        shared.write_3mf(folder/(name+'.3mf'),name,verts,tris,axis)
        manifest[name]={'build_axis':axis,'triangles':len(tris)//3}
    return manifest

def run(_):
    app=c.Application.get()
    data=json.loads((WORK/'boards.json').read_text())
    boards=read_mounts(data)
    corpus={name:board_core(app,name) for name in boards}
    manager=app.importManager
    path=PREV/'V6 Rev 2 Mechanical.f3d'
    doc=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(path)))
    try:
        a=shared.Assembly(app,doc)
        for color in shared.COLORS:
            mat=a.design.appearances.itemByName('Rev 1 '+color)
            if mat:
                a.appearances[color]=mat
        doc.name=NAME
        replace(a,boards,corpus)
        found=verify.installed(a)
        result={'vers':app.version,'boards':{n:bounds(b) for n,b in corpus.items()},
                'overlaps':found,'hardware':{name:{ref:m.schedule() for ref,m in sites.items()}
                                              for name,sites in boards.items()}}
        (WORK/'build.json').write_text(json.dumps(result,indent=2))
        if found:
            print('CAD interferences',found)
        outputs=export_prints(a)
        candidate=WORK/(NAME+'.f3d')
        candidate.unlink(missing_ok=True)
        exporter=a.design.exportManager
        assert exporter.execute(exporter.createFusionArchiveExportOptions(str(candidate),a.root))
        result['reopened_solids']=shared.compare_reopen(a,candidate)
        candidate.replace(REV/candidate.name)
        result['prints']=outputs
        result['fixtures']=fixtures(app,boards,corpus,data)
        (WORK/'build.json').write_text(json.dumps(result,indent=2))
        print('Reopened',result['reopened_solids'], 'instrument solids and',result['fixtures']['reopened_solids'],'fixture solids.')
    except Exception:
        (WORK/'traceback.txt').write_text(traceback.format_exc())
        raise
    finally:
        doc.close(False)
