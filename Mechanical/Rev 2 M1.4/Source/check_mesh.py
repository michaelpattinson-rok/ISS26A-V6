"""Run the established Rev 2 guide and straight line screens on the M1.4 assembly."""
from pathlib import Path
import sys

REV=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REV.parent/'Rev 2'/'Source'))
import mesh_checks

if __name__=='__main__':
    mesh_checks.WORK=REV/'.work'
    mesh_checks.run()
