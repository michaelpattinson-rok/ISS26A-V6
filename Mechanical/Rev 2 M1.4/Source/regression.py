"""Verify that Rev 2 optics, fasteners and the guide envelope survive the PCB revision."""
import json
from pathlib import Path
import sys

import adsk.core as c
import adsk.fusion as f

REV=Path(__file__).resolve().parents[1]
PREVIOUS=REV.parent/'Rev 2'
WORK=REV/'.work'
sys.path[:0]=[str(REV/'Source'),str(REV.parent/'Rev 1'/'Source')]
from build import mesh
from geometry import BREP, bounds, union, subtract

REPLACED={'Shared lower holder','Removable upper restraint','Inverted tower 1'}
REFERENCE={'Guide tube','Processor end cover','Processor back cover','Distal end cap','PCB6019 host module'}

def load(app,path,*,export=False):
    manager=app.importManager
    doc=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(path)))
    try:
        root=f.Design.cast(app.activeProduct).rootComponent
        shapes={}
        optical={}
        envelope={}
        for occ in root.allOccurrences:
            name=occ.component.name
            ancestry=occ.fullPathName.rsplit(':',1)[0]
            for b in occ.bRepBodies:
                key=(ancestry,b.name)
                shapes[key]=(b.faces.count, round(b.volume*1000,5),bounds(b))
                if name in REPLACED:
                    envelope[name]=BREP.copy(b)
                if not export or '+' in ancestry or name in REFERENCE or name.endswith(' populated'):
                    continue
                if ('formed' in name or 'Rounded coupon' in name or 'fillet' in name):
                    continue
                label=name if len(occ.bRepBodies)==1 else (name+' '+b.name)
                optical[label]=mesh(b)
        return shapes,envelope,optical
    finally:
        doc.close(False)

def allowed(key):
    group,body=key
    return (group in REPLACED or
            (group.endswith(' populated') and body=='Routed FR4 core') or
            (group.startswith('M2 sleeves') and not body.startswith('Removable tower joint')) or
            group.startswith('M1.4 PCB'))

def mass(b):
    return round(b.volume*1000,5) if b.lumps.count else 0.

def run(_):
    app=c.Application.get()
    before,old,_=load(app,PREVIOUS/'V6 Rev 2 Mechanical.f3d')
    after,new,optical=load(app,REV/'V6 Rev 2 Mechanical M1.4.f3d',export=True)
    keep_before={k:v for k,v in before.items() if not allowed(k)}
    keep_after={k:v for k,v in after.items() if not allowed(k)}
    assert keep_before==keep_after,[k for k in keep_after if keep_before.get(k)!=keep_after[k]][:20]
    reductions={}
    for name in sorted(REPLACED):
        original,changed=old[name],new[name]
        assert bounds(original)==bounds(changed),name
        added=mass(subtract(BREP.copy(changed),original))
        removed=mass(subtract(BREP.copy(original),changed))
        reductions[name]={'bounds_mm':bounds(changed),'added_mm3':added,'removed_mm3':removed}
        if name=='Inverted tower 1':
            assert added==0 and removed>0
    (WORK/'preservation.json').write_text(json.dumps(
        {'matching_unchanged_solids':len(keep_after),'body_changes':reductions},indent=2))
    (WORK/'optical_mesh.json').write_text(json.dumps(optical,separators=(',',':')))
    print(len(keep_after),'unmodified solids match. Printed envelopes',reductions)
