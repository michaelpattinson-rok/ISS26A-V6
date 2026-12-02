"""Plot the native board surfaces and populated packages for the Blender scenes."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import subprocess

DEST = Path(__file__).resolve().parents[1]
KICAD = Path('/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')

def export(name, origin):
    work = DEST/'.work'
    scratch = work / name
    scratch.mkdir(parents=True, exist_ok=True)
    board = DEST.parent/name/(name+'.kicad_pcb')
    digest = sha256(board.read_bytes()).hexdigest()
    common = [str(KICAD),'pcb','export','glb','--force','--user-origin',origin,
              '--subst-models','--no-dnp']
    sets = {
        'surfaces':['--no-components','--include-pads','--include-tracks','--include-zones',
                    '--include-silkscreen','--include-soldermask','--cut-vias-in-body'],
        'packages':['--no-board-body'],
    }
    for kind,args in sets.items():
        artifact=scratch/f'{name} {kind}.glb'
        with (work/f'{name} {kind}.log').open('w') as log:
            subprocess.run(common+args+['-o',str(artifact),str(board)],cwd=scratch,
                           check=True, stdout=log, stderr=subprocess.STDOUT)
    if sha256(board.read_bytes()).hexdigest() != digest:
        raise RuntimeError(f'{name} changed during export')
    for kind in sets:
        name_glb=f'{name} {kind}.glb'
        (scratch/name_glb).replace(work/name_glb)
    (work/f'{name}.sha256').write_text(digest)

if __name__=='__main__':
    with ThreadPoolExecutor(2) as workers:
        for future in [workers.submit(export,'Motherboard','100x100mm'),
                       workers.submit(export,'Daughterboard','0x70mm')]:
            future.result()
