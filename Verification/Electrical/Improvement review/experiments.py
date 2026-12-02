"""Stage two distinct review experiments from a saved ee run. Never edits inputs."""
from pathlib import Path
import shutil
import re
import json
import sys
import hashlib

base, dest = map(lambda x: Path(x).resolve(), sys.argv[1:])
if dest.exists():
    raise ValueError("Choose a new experiment directory")
dest.mkdir(parents=True)
notes = {
    "Motherboard": {
        "Once PGOOD rises, MicroLab can configure U6 over SPI.":"After PGOOD, verify MCLK and U6 register readback.",
        "On DRDY, clock out the eight channels as a single frame.":"At 8 MHz, 240 bits take 30 µs of the 31.25 µs at 32 kS/s.",
        "Hold GP9 low for detector runs. Toggle it to measure calibration response.":"Hold GP9 low for data. Pulse one landing to identify its ADC.",
        "The separate card bus carries waveform windows during logging.":"Compare DRDY, valid frames and saved windows during SD writes."},
    "Daughterboard":{
        "CAL enters J1 pin 17. Each 2.2 pF injection capacitor":"Seam J1.17 is CAL. A nominal step injects 6.94 fC.",
        "passes the same voltage step to its amplifier input.":"Identify each ADC by pulsing one detector landing."}}
proof={}
for kind in ("presentation","fault"):
    for board in notes:
        src = base/board
        if any(p.is_symlink() for p in src.rglob("*")) or list(src.glob("~*.lck")):
            raise ValueError("Select a closed checkpoint")
        folder=dest/kind/board
        shutil.copytree(src,folder)
        for ext in ("kicad_sch","kicad_pcb"):
            p=folder/f"{board}.{ext}"
            old=p.read_bytes()
            changed=old
            if kind=="presentation" and ext=="kicad_sch":
                for old_text,new_text in notes[board].items():
                    a,b=[('(text "'+t+'"').encode() for t in (old_text,new_text)]
                    assert changed.count(a)==1
                    changed=changed.replace(a,b)
            if kind=="fault" and board=="Daughterboard":
                changed,count=re.subn(rb'(\(property "Reference" "R103"(?:(?!\(property "Reference").)*?\(property "Value" ")20M(")',rb'\g<1>2M\2',old,count=1,flags=re.S)
                assert count==1
            assert old==(src/p.name).read_bytes()
            if old!=changed:p.write_bytes(changed)
            proof[f"{kind}/{board}/{p.name}"]=[hashlib.sha256(v).hexdigest() for v in (old,changed)]
(dest/"edit-hashes.json").write_text(json.dumps(proof,indent=2)+"\n")
