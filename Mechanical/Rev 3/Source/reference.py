"""Build a fresh Fusion reference assembly from the installed board models and provider registration."""
from pathlib import Path
import csv
import json
import re
import sys

import adsk.core as c
import adsk.fusion as f

REV=Path(__file__).resolve().parents[1]
WORK=REV/'.work'
sys.path.insert(0,str(REV.parent/'Rev 1'/'Source'))
import build as base
from geometry import BREP, bounds, located

def group_host(root):
    original=[o for o in root.occurrences if o.component.name in base.MGMT_NAMES]
    assert len(original)==len(base.MGMT_NAMES)
    def signature(items):
        def tree(occ):
            yield occ
            for child in occ.childOccurrences:
                yield from tree(child)
        return sorted((o.component.name,b.name,tuple(v for point in bounds(b) for v in point),round(b.volume,6))
                      for item in items for o in tree(item) for b in o.bRepBodies if b.isSolid)
    before=signature(original)
    host=root.occurrences.addNewComponent(c.Matrix3D.create())
    host.component.name='MicroLab Host'
    for occ in original:
        child=occ.moveToComponent(host)
        assert child
        child.isLightBulbOn=True
    assert signature(host.childOccurrences)==before and len(before)==98
    host.isLightBulbOn=False
    return len(before)

def run(_):
    app=c.Application.get()
    manager=app.importManager
    prior=REV.parent/'Rev 2 M2.5'/'V6 Rev 2 Mechanical M2.5.f3d'
    doc=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(prior)))
    try:
        a=base.Assembly(app,doc)
        doc.name='Rev 3 registered interfaces'
        keep=set(base.MGMT_NAMES)|{'M1.4 PCB screws and captive nuts','Shared lower holder','Removable upper restraint','Solder access shutter','Eighteen solder fillet allowances','M2.5 tower fasteners'}
        source={o.component.name:o for o in a.root.occurrences}
        (WORK/'inventory.json').write_text(json.dumps(list(source)))
        plug=next(BREP.copy(b) for b in source['Motherboard populated'].bRepBodies if 'keyed provider plug' in b.name)
        assert keep.issubset(source), keep-set(source)
        for name,occ in source.items():
            if name not in keep:
                if not occ.deleteMe(): raise RuntimeError(name)
        pose={'Motherboard':base.coordinate_system((0,0,-1.6),(1,0,0),(0,1,0),(0,0,1)),
              'Daughterboard':base.coordinate_system((0,.8,0),(1,0,0),(0,0,1),(0,-1,0))}
        stats={}
        for name in pose:
            parent=a.create(name+' routed assembly')
            if not manager.importToTarget(manager.createSTEPImportOptions(str(WORK/(name+'.step'))),parent.component):
                raise RuntimeError('Cannot import '+name)
            parent.transform2=pose[name]
            occs=list(parent.childOccurrences)
            def descend(occ):
                yield occ
                for ch in occ.childOccurrences:
                    yield from descend(ch)
            rows=[(o.fullPathName,b.name,b.isSolid,bounds(b)) for o in descend(parent) for b in o.bRepBodies]
            (WORK/(name+' bodies.json')).write_text(json.dumps(rows))
            stats[name]={'bodies':len(rows),'silk':sum('silkscreen' in p.lower() for p,n,solid,bb in rows),
                         'mask':sum('soldermask' in p.lower() for p,n,solid,bb in rows)}
            assert rows
        plugs=a.create('Hand fitted keyed J1')
        a.body(plugs,'J1 keyed provider plug',plug,'electronics','plug')
        # Box references use current routed courtyards from KiCad, including parts with no 3D model.
        meta=json.loads((WORK/'footprints.json').read_text())
        proxy=a.create('Motherboard dimensioned package envelopes')
        heights={**base.MISSING,'U41':2.40,'Y1':1.35}
        for ref in sorted(heights):
            if ref not in meta['Motherboard']: continue
            row=meta['Motherboard'][ref]
            x0,x1,y0,y1=row['courtyard']
            a.body(proxy,ref+' package envelope',base.rounded((x0+x1)/2,(y0+y1)/2,x1-x0,y1-y0,0,heights[ref],.12),'reference','package')
        # Show the experiment initially. Registered provider components remain available in the browser.
        group_host(a.root)
        out=WORK/'reference.f3d'
        assert a.design.exportManager.execute(a.design.exportManager.createFusionArchiveExportOptions(str(out),a.root))
        (WORK/'reference.json').write_text(json.dumps(stats,indent=2))
        print(stats)
    finally:
        doc.close(False)
