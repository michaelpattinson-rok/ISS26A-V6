"""Tessellate the verified Rev 1 Fusion archive without editing its design."""
import gzip
import json
from pathlib import Path

import adsk.core as core
import adsk.fusion as fusion

DEST = Path(__file__).resolve().parents[1]
ARCHIVE = DEST.parent / 'Mechanical/Rev 1/V6 Rev 1 Mechanical.f3d'

def triangulate(body):
    calculator = body.meshManager.createMeshCalculator()
    calculator.surfaceTolerance = .001  # 0.010 mm
    calculator.normalTolerance = .12
    mesh = calculator.calculate()
    return {
        'vertices': [round(x * 10, 5) for x in mesh.nodeCoordinatesAsDouble],
        'indices': list(mesh.nodeIndices),
        'normals': [round(x, 5) for v in mesh.normalVectors for x in (v.x, v.y, v.z)],
    }

def run(_):
    app = core.Application.get()
    mgr = app.importManager
    doc = mgr.importToNewDocument(mgr.createFusionArchiveImportOptions(str(ARCHIVE)))
    try:
        root = fusion.Design.cast(app.activeProduct).rootComponent
        items = []
        for occ in root.allOccurrences:
            ancestry = [part.rsplit(':', 1)[0] for part in occ.fullPathName.split('+')]
            for body in occ.bRepBodies:
                if body.isSolid:
                    item = triangulate(body)
                    item.update(path=ancestry, name=body.name, material=body.appearance.name,
                                volume_mm3=body.volume * 1000)
                    items.append(item)
        if len(items) != 575:
            raise RuntimeError(f'Expected 575 solids from the verified archive, imported {len(items)}')
        work = DEST / '.work'
        work.mkdir(exist_ok=True)
        with gzip.open(work/'geometry.json.gz', 'wt', compresslevel=4) as f:
            json.dump({'fusion': app.version, 'parts': items}, f, separators=(',', ':'))
        print('Exported', len(items), 'independent bodies and', sum(len(i['indices'])//3 for i in items), 'triangles.')
    finally:
        doc.close(False)
