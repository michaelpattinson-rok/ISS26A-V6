"""Reopen the saved project and local archive and compare each editable instrument component."""
from pathlib import Path
import hashlib
import json
import sys
import adsk.core as c
import adsk.fusion as f
REV=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REV.parent/'Rev 1'/'Source'))
import geometry as g
NAME='V6 Rev 3 Mechanical'
def signature(design):
    m={o.component.name:o for o in design.rootComponent.occurrences}
    names=['Shared lower holder','Removable upper restraint','Solder access shutter','Tower 1 and 3','Tower 2 and 4']+[f'{i} '+k for i in range(1,5) for k in ('Sensor frame','Flange fork','Ceramic keeper','Coupon rail','Upper lead cap','Lower wire cap')]
    result={}
    for n in names:
        occ=m[n]
        assert occ.bRepBodies.count==1 and occ.bRepBodies.item(0).lumps.count==1
        b=occ.bRepBodies.item(0)
        result[n]={'bounds_mm':g.bounds(b),'volume_mm3':round(b.volume*1000,4),'faces':b.faces.count}
    labels={i:[t.textParameter.textValue for t in m['Tower '+('1 and 3' if i%2 else '2 and 4')].component.sketches.itemByName(f'Station {i} identification').sketchTexts] for i in range(1,5)}
    expected=[['PP'],['SPECTRUM HDPE'],['NEAT HDPE'],['EMPTY CONTROL']]
    assert list(labels.values())==expected
    return {'parts':result,'labels':labels,'params':[p.name for p in design.userParameters],
            'occurrences':design.rootComponent.allOccurrences.count,'host':[o.component.name for o in m['MicroLab Host'].childOccurrences],
            'envelopes':sorted(b.name for b in m['Motherboard dimensioned package envelopes'].bRepBodies)}
def run(_):
    app=c.Application.get()
    project=next(p for p in app.data.dataProjects if p.name=='ISS26A V6')
    matches=[v for v in project.rootFolder.dataFiles if v.name==NAME]
    assert len(matches)==1
    item=matches[0]
    assert item.isComplete
    evidence=REV/'Evidence'/'Fusion project.json'
    if evidence.exists():assert json.loads(evidence.read_text())['id']==item.id
    for doc in list(app.documents):
        if doc.isSaved and doc.dataFile and doc.dataFile.id==item.id:
            assert not doc.isModified
            doc.close(False)
    opened=app.documents.open(item)
    assert opened and opened.dataFile.id==item.id and not opened.isModified
    cloud=signature(f.Design.cast(app.activeProduct))
    archive=REV/(NAME+'.f3d')
    im=app.importManager
    local=im.importToNewDocument(im.createFusionArchiveImportOptions(str(archive)))
    try:
        native=signature(f.Design.cast(app.activeProduct))
        assert native==cloud
    finally:local.close(False)
    assert opened.activate() and app.activeDocument.dataFile.id==item.id
    result={'name':item.name,'project':project.name,'folder':item.parentFolder.name,'id':item.id,'version':item.versionNumber,'url':item.fusionWebURL,'complete':item.isComplete,
            'cloud_reopen_occurrences':cloud['occurrences'],'cloud_reopen_print_count':len(cloud['parts']),'cloud_reopen_parameters':cloud['params'],'cloud_reopen_legends':cloud['labels'],
            'registered_host_components':cloud['host'],'clearance_bodies':cloud['envelopes'],'matching_cloud_and_archive_parts':cloud['parts'],
            'local_archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'application':app.version}
    evidence.write_text(json.dumps(result,indent=2)+'\n')
    print(item.name,item.versionNumber,len(cloud['parts']),cloud['labels'])
