"""Run with KiCad Python to refresh the editable scene's PCB inputs."""
from hashlib import sha256
from pathlib import Path
import json
import os
import subprocess
import tempfile

import pcbnew

HERE = Path(__file__).resolve().parents[1]
CLI = '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
SUBSTITUTIONS = {
    'TQFP-32_5x5mm_P0.5mm.step': 'LQFP-32_5x5mm_P0.5mm.step',
    'WSON-8-1EP_3x3mm_P0.5mm_EP1.2x2mm.step': 'WSON-8-1EP_3x3mm_P0.5mm_EP1.6x2.0mm.step',
    'Texas_DRB0008A.step': 'DFN-8-1EP_3x3mm_P0.65mm_EP1.5x2.25mm.step',
}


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
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        export(Path(tmp))
