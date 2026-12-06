"""Run the supplementary desktop probes on temporary copies. Pass a NEW output directory."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=False)
env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", VECLIB_MAXIMUM_THREADS="1")
with tempfile.TemporaryDirectory(dir=out) as tmp:
    work = Path(tmp)
    replay = work / "replay.py"
    shutil.copy2(ROOT / "Firmware/replay.py", replay)
    with (out / "replay.log").open("w") as log:
        subprocess.run([sys.executable, "-B", replay], check=True, cwd=work, env=env, stdout=log, stderr=subprocess.STDOUT)
    r = runpy.run_path(str(replay))
    def event(i):
        return r["EVENT"].pack(i, 32000*i, 101+i, 1<<i, 0)
    def row(i):
        return r["row"](b"E", 1, i, event(i), 32000*i)
    def read(data):
        state = r["History"]({}, {}, {}, {}, {}, set(), {})
        r["read_host"](io.BytesIO(data), state)
        return state
    cuts = [i for i in range(len(row(1))+1) if (1,2) not in read(row(1)[:i]+row(2)).events]
    invalid = r["row"](b"E", 1, 2, event(3)+event(1))
    decoded = read(row(1)+invalid)
    raw = r["samples"](1,1)
    swapped = b"".join(raw[i+3:i+6]+raw[i:i+3]+raw[i+6:i+24] for i in range(0,len(raw),24))
    code, first_bad, recovered = r["capture"](swapped,20000)
    result = {"row_bytes":len(row(1)), "cut_count":len(row(1))+1, "intact_second_row_lost_at_prefixes":cuts,
              "bad_batch":{"rejected_rows":decoded.bad_rows,"retained_events":sorted(decoded.events),"accepted_packet_numbers":sorted(decoded.host_packets[1])},
              "channel_swap":{"crc_or_index_error":code,"first_bad":first_bad,"bytes_match_swapped":recovered==swapped,"bytes_match_original":recovered==raw}}
    (out/"recovery.json").write_text(json.dumps(result,indent=2)+"\n")
    # Use only the explicitly selected, deterministic numeric drivers from the historical study.
    doc = (ROOT/"Verification/Engineering studies/03 Detector noise and sensitivity.md").read_text()
    sources = dict(re.findall(r"<summary><code>([a-z_]+\.py)</code></summary>\n\n```python\n(.*?)```\n",doc,re.S))
    used = {}
    for name in ("independent.py","midpoint.py","coincidence_covariance.py"):
        path=work/name
        path.write_text(sources[name])
        used[name]=hashlib.sha256(path.read_bytes()).hexdigest()
    for name in ("midpoint","coincidence_covariance"):
        with (out/(name+".log")).open("w") as log:
            subprocess.run([sys.executable,"-B",work/(name+".py")],cwd=work,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    (out/"drivers.json").write_text(json.dumps(used,indent=2)+"\n")
