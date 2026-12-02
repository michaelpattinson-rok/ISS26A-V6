"""Save the verified local archive to the existing V6 Fusion project."""
import json
from pathlib import Path

import adsk.core as core

REV=Path(__file__).resolve().parent.parent
NAME='V6 Rev 1 Mechanical'
PROJECT='ISS26A V6'

def run(_):
    app=core.Application.get()
    matches=[p for p in app.data.dataProjects if p.name==PROJECT]
    if len(matches)!=1:
        raise RuntimeError(f'Expected one {PROJECT} Fusion project, found {len(matches)}')
    folder=matches[0].rootFolder
    existing=[item for item in folder.dataFiles if item.name==NAME]
    if existing:
        raise RuntimeError(f'{PROJECT} already contains {NAME}. The existing design was preserved.')
    manager=app.importManager
    doc=manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(REV/(NAME+'.f3d'))))
    if not doc:
        raise RuntimeError('Fusion did not reopen the local archive for the project save')
    success=doc.saveAs(NAME,folder,
                      'Rev 1 detector cassette in the registered MicroLab, with editable bodies and formed leads.',
                      '')
    if not success:
        raise RuntimeError('Fusion reported that the project save failed')
    print(f'Save accepted for {PROJECT} / {NAME}.')
