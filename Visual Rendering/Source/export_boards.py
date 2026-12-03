"""Run with KiCad Python to refresh the editable scene's PCB inputs."""
from hashlib import sha256
from pathlib import Path
import argparse
import gzip
import json
import os
import subprocess
import sys
import tempfile

import pcbnew

HERE = Path(__file__).resolve().parents[1]
CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
SUBSTITUTIONS = {
    'TQFP-32_5x5mm_P0.5mm.step': 'LQFP-32_5x5mm_P0.5mm.step',
    'WSON-8-1EP_3x3mm_P0.5mm_EP1.2x2mm.step': 'WSON-8-1EP_3x3mm_P0.5mm_EP1.6x2.0mm.step',
    'Texas_DRB0008A.step': 'DFN-8-1EP_3x3mm_P0.65mm_EP1.5x2.25mm.step',
}

def export_contacts(dest):
    """Gather exposed land contours and physical package geometry. Coordinates are millimetres."""
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE.parent/'Mechanical/Fit/Board replicas'))
    from boards import Board, THICK

    result = {}
    for name in ('Motherboard', 'Daughterboard'):
        board = Board(name)
        outlines = {}
        for fp in board.board.GetFootprints():
            lands = []
            for p in fp.Pads():
                for side, cu, mask in [('front', pcbnew.F_Cu, pcbnew.F_Mask),
                                       ('back', pcbnew.B_Cu, pcbnew.B_Mask)]:
                    if not p.GetNumber() or not p.IsOnLayer(cu) or not p.IsOnLayer(mask):
                        continue
                    if p.GetSolderMaskExpansion(mask) < 0:
                        raise ValueError(f'Inspect reduced mask opening at {name} {fp.GetReference()}.{p.GetNumber()}')
                    poly = p.GetEffectivePolygon(cu)
                    assert poly.OutlineCount() == 1
                    ring = poly.COutline(0)
                    lands.append(dict(pin=p.GetNumber(), face=side, center=board.xy(p.GetPosition()),
                                      boundary=[board.xy(ring.CPoint(i)) for i in range(ring.PointCount())],
                                      hole=round(pcbnew.ToMM(p.GetDrillSize().x), 5)))
            if lands:
                outlines[fp.GetReference()] = dict(package=str(fp.GetFPID().GetLibItemName()),
                                                   center=board.xy(fp.GetPosition()), lands=lands)
        data = result[name] = dict(board_hash=board.hash, footprints=outlines)
        if name == 'Motherboard':
            board.connector_and_discretes(for_print=False)
            data['dimensioned'] = {}
            for label, _, mesh, _ in board.parts:
                ref = label.split()[0]
                if ref in ('J4', 'Y1', 'U41'):
                    data['dimensioned'][ref] = dict(
                        vertices=[(round(x,5), round(y,5), round(z-THICK,5)) for x,y,z in mesh.vertices],
                        faces=mesh.faces, finish=mesh.colors, source=board.placements[ref]['source'])

    packed = json.dumps(result, separators=(',', ':'), sort_keys=True).encode()
    dest.write_bytes(gzip.compress(packed, mtime=0))


def export(work):
    for name, origin in [('Motherboard', '100x100mm'), ('Daughterboard', '0x70mm')]:
        board = HERE.parent / name / (name + '.kicad_pcb')
        display = board
        digest = sha256(board.read_bytes()).hexdigest()
        if name == 'Motherboard':
            source = board.read_text()
            for old, new in SUBSTITUTIONS.items():
                assert old in source, old
                source = source.replace(old, new)
            display = work / 'display.kicad_pcb'
            display.write_text(source)
        for kind, src, flags in [
            ('surfaces', board, ['--no-components', '--include-pads', '--include-tracks', '--include-zones',
                                 '--include-silkscreen', '--include-soldermask', '--cut-vias-in-body']),
            ('packages', display, ['--no-board-body']),
        ]:
            subprocess.run([CLI, 'pcb', 'export', 'glb', '--force', '--user-origin', origin,
                            '--subst-models', '--no-dnp', *flags, '-o', str(work / f'{name} {kind}.glb'),
                            str(src)], check=True, env={**os.environ, 'KICAD_CONFIG_HOME':str(work/'config'),
                                                        'KICAD_CACHE_HOME':str(work/'cache')})
        assert sha256(board.read_bytes()).hexdigest() == digest
        (work / (name + '.sha256')).write_text(digest)
    board = pcbnew.LoadBoard(str(HERE.parent/'Motherboard/Motherboard.kicad_pcb'))
    def center(p):
        return [pcbnew.ToMM(p.x)-100,100-pcbnew.ToMM(p.y)]
    placements = {}
    for ref in ('F1','J4','U41','Y1'):
        fp = board.FindFootprintByReference(ref)
        placements[ref] = {'center':center(fp.GetPosition()), 'angle':fp.GetOrientationDegrees(),
                           'pads':[{'name':p.GetNumber(), 'center':center(p.GetPosition())} for p in fp.Pads()]}
    (work/'placements.json').write_text(json.dumps(placements, indent=2))
    for path in work.iterdir():
        if path.suffix in {'.glb','.json','.sha256'}:
            path.replace(HERE/'Inputs'/path.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--contacts-only', action='store_true', help='Keep the registered KiCad GLBs')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        work = Path(tmp)
        if not args.contacts_only:
            export(work)
        contacts = work/'Contact geometry.json.gz'
        export_contacts(contacts)
        contacts.replace(HERE/'Inputs'/contacts.name)
