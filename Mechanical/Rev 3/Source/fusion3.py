"""Build and inspect a complete Rev 3 assembly in a serialized Fusion session."""
from pathlib import Path
import runpy
import sys
import time

HERE=Path(__file__).resolve().parent
def run(context):
    sys.path.insert(0,str(HERE))
    stages=('build3','features3','mounting3','check3','tools3','views3')
    with (HERE.parent/'.work'/'native_run.log').open('w') as log:
        for name in stages:
            start=time.monotonic()
            print(name, file=log, flush=True)
            runpy.run_path(str(HERE/(name+'.py')))['run'](context)
            print(round(time.monotonic()-start,2),'seconds',file=log,flush=True)
