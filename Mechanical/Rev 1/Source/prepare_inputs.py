"""Prepare fresh STEP solids and local placement evidence from the routed boards."""
from pathlib import Path
import subprocess

REV=Path(__file__).resolve().parent.parent
ROOT=REV.parents[1]
WORK=REV/'.work'
KICAD=Path('/Applications/KiCad/KiCad.app/Contents')

def main():
    WORK.mkdir(exist_ok=True)
    for name in ('Motherboard','Daughterboard'):
        board=ROOT/name/(name+'.kicad_pcb')
        with (WORK/(name+'.log')).open('w') as log:
            subprocess.run([str(KICAD/'MacOS/kicad-cli'),'pcb','export','step','--force',
                            '--subst-models','--no-dnp','--user-origin','0x0','--output',
                            str(WORK/(name+'.step')),str(board)],check=True,
                           stdout=log,stderr=subprocess.STDOUT)
    subprocess.run([str(KICAD/'Frameworks/Python.framework/Versions/Current/bin/python3'),
                    str(REV/'Source/extract_board.py')],check=True)

if __name__=='__main__':
    main()
