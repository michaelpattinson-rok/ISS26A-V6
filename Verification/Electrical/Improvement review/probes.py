"""Reproduce native XML noise, capture length and crop-containment probes on a completed ee run."""
import io
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import sys
import tempfile

here=Path(__file__).resolve().parent
root=here.parents[2]
run=Path(sys.argv[1]).resolve()
dest=Path(sys.argv[2]).resolve()
sys.dont_write_bytecode=True
os.environ["NGSPICE_LIBRARY"]=str(root/".tools/electrical/mount/KiCad/KiCad.app/Contents/Frameworks/libngspice.0.dylib")
doc=(root/"Verification/Engineering studies/03 Detector noise and sensitivity.md").read_text()
driver=re.search(r"<summary><code>spice_noise\.py</code></summary>\n\n```python\n(.*?)```\n",doc,re.S)[1]
results={}
with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
    work=Path(scratch)
    for board,name in [("Motherboard","mother"),("Daughterboard","daughter")]:
        shutil.copyfile(run/board/"nets.xml",work/(name+".xml"))
    shutil.copyfile(run/"checkpoint/Tools/check_receiver_spice.py",work/"check_receiver_spice.py")
    (work/"spice_noise.py").write_text(driver)
    sys.path.insert(0,scratch)
    os.chdir(work)
    import spice_noise as sn
    for T,Cu,Cl,Iu,Il in [(25,24,375,1,10),(55,48,750,20,600)]:
        deck=sn.deck(T,Cu,Cl,Iu,Il,"full")
        control=[line.rsplit(" ",1)[0]+" 0" if line.startswith("EvolsU50 ") else line for line in deck]
        assert sum(a!=b for a,b in zip(deck,control))==1
        results[f"{T}C_{Cu}_{Cl}pF_{Iu}_{Il}nA"]={"full_mV_RMS":[sn.one(deck,c,180)[0] for c in (0,1)],"U5A_voltage_noise_muted_mV_RMS":[sn.one(control,c,180)[0] for c in (0,1)]}
    os.chdir(root)
r=runpy.run_path(str(root/"Firmware/replay.py"))
results["input_length"]={}
for length in [0,23,1535,1536,1537]:
    err,_,raw=r["capture"](bytes(length),1000)
    results["input_length"][length]={"error":err,"output_bytes":len(raw) if raw is not None else None}
board=run/"Motherboard"
geo=json.loads((board/"geometry.json").read_text())["parts"]
regions=json.loads((board/"regions.json").read_text())["views"]
results["clipped_pin_centers"]=[]
for ch in range(8):
    box=regions[f"ADC-{ch}-input"]["editor_box_mm"]
    for pin,net,x,y in geo["U6"]["pad_instances"]:
        if net in (f"AIN{ch}P",f"AIN{ch}N") and not(box[0]<=x<=box[2] and box[1]<=y<=box[3]):
            results["clipped_pin_centers"].append([ch,pin,net,x,y,box])
with dest.open("x") as f:json.dump(results,f,indent=2);f.write("\n")
