"""Save the verified local archive in the named Fusion project and confirm its cloud identity."""
from pathlib import Path
import json
import time
import adsk
import adsk.core as c
import adsk.fusion as f

REV=Path(__file__).resolve().parents[1]
NAME='V6 Rev 3 Mechanical'
def run(_):
    app=c.Application.get()
    proj=next(p for p in app.data.dataProjects if p.name=='ISS26A V6')
    folder=proj.rootFolder
    assert not any(file.name==NAME for file in folder.dataFiles),'A document with this name already exists in the target folder'
    im=app.importManager
    doc=im.importToNewDocument(im.createFusionArchiveImportOptions(str(REV/(NAME+'.f3d'))))
    valid=False
    try:
        assert doc.saveAs(NAME,folder,'Four station optical cassette with routed boards and registered MicroLab components.','')
        deadline=time.monotonic()+90
        while time.monotonic()<deadline:
            adsk.doEvents()
            if doc.dataFile and doc.dataFile.isComplete: break
            time.sleep(.15)
        item=doc.dataFile
        assert item and item.isComplete and item.parentFolder.id==folder.id
        result={'name':item.name,'project':proj.name,'folder':folder.name,'id':item.id,'version':item.versionNumber,
                'url':item.fusionWebURL,'complete':item.isComplete}
        doc.close(False)
        opened=app.documents.open(item)
        assert opened and opened.dataFile.id==item.id
        d=f.Design.cast(app.activeProduct)
        assert d.userParameters.itemByName('S1_coupon_thickness')
        result['cloud_reopen_occurrences']=d.rootComponent.allOccurrences.count
        result['cloud_reopen_parameters']=[p.name for p in d.userParameters]
        (REV/'Evidence'/'Fusion project.json').write_text(json.dumps(result,indent=2))
        valid=True
        print(result)
    finally:
        if not valid and doc.isValid: doc.close(False)
