"""Run inside Fusion through the V6 read only bridge."""
import gzip
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
REV = HERE.parent / 'Mechanical/Rev 3'


def run(_):
    import adsk.core as core
    import adsk.fusion as fusion

    app = core.Application.get()
    manager = app.importManager
    archive = REV / 'V6 Rev 3 Mechanical.f3d'
    doc = manager.importToNewDocument(manager.createFusionArchiveImportOptions(str(archive)))
    try:
        evidence = json.loads((REV / 'Evidence/Results.json').read_text())['opened']['instrument']
        groups = {name.split(' / ')[0] for name in evidence} | {'Hand fitted keyed J1'}
        items = []
        for occurrence in fusion.Design.cast(app.activeProduct).rootComponent.allOccurrences:
            group = occurrence.component.name
            if group not in groups:
                continue
            for body in occurrence.bRepBodies:
                calculator = body.meshManager.createMeshCalculator()
                calculator.surfaceTolerance = .00065  # Fusion uses cm
                mesh = calculator.calculate()
                items.append([group, body.name, [round(x*10, 5) for x in mesh.nodeCoordinatesAsDouble],
                              list(mesh.nodeIndices)])
        assert {item[0] for item in items} == groups
        path = HERE / 'Inputs/Rev 3 geometry.json.gz'
        with gzip.open(path.with_suffix('.tmp'), 'wt') as out:
            json.dump(items, out, separators=(',', ':'))
        path.with_suffix('.tmp').replace(path)
    finally:
        doc.close(False)
