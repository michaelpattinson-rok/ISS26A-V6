"""Check the assembled interface in native KiCad coordinates and screen the iron against fitted parts.

Run with KiCad's Python interpreter. All coordinates and distances below are millimetres.
For the fixture and printed obstacles use the mechanical fit check as well.
"""
import argparse
import csv
import json
import math
import os
from pathlib import Path
import re
import runpy
import subprocess
import tempfile

import pcbnew as pcb
from check_lower_fit import overhead
from check_hand_outlines import check_hand_outlines
from check_electrical import HOST_PURPOSE
from check_detector_marks import check_detector_marks

ROOT = Path(__file__).resolve().parents[1]
CLI = os.getenv("KICAD_CLI", "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
SIGNALS = ("OUT1A", "OUT2A", "OUT3A", "OUT4A", "AVDD", "BIAS", "VMID", "TEMP_UP", "CAL")
MM = 1_000_000
GEOMETRY = runpy.run_path(str(ROOT / "Mechanical/Fit/Source/dimensions.py"))
PITCH = 1.50
FIRST_X = 62.25


def pin_x(pin):
    return FIRST_X + (pin - 1) * PITCH


def check_joint_pads(board, name, gerber_dir):
    mother = name == "Motherboard"
    ref = "J2" if mother else "J1"
    fp = board.FindFootprintByReference(ref)
    pads = sorted(fp.Pads(), key=lambda p: int(p.GetNumber()))
    ink = [d for d in board.GetDrawings() if isinstance(d, pcb.PCB_TEXT) and d.GetLayer() == pcb.F_SilkS]
    assert [p.GetNumber() for p in pads] == [str(i) for i in range(1, 19)]
    assert not any(f.GetReference().startswith("TP") for f in board.GetFootprints())
    expected_flashes = set()
    for i, pad in enumerate(pads, 1):
        x, y = pad.GetPosition()
        numbers = [t for t in ink if t.GetText() == str(i) and t.GetPosition().x == x]
        assert len(numbers) == 1 and abs(numbers[0].GetPosition().y - y) < pcb.FromMM(4), (ref, i)
        purpose = SIGNALS[i // 2] if i % 2 else "GND"
        if mother:
            layer, caption = pcb.B_SilkS, f"{i} {purpose}"
        else:
            layer, caption = pcb.F_SilkS, purpose
        labels = [t for t in board.GetDrawings() if isinstance(t, pcb.PCB_TEXT)
                  and t.GetLayer() == layer and t.GetText() == caption and t.GetPosition().x == x]
        assert len(labels) == 1, (ref, i, "signal column")
        expected_flashes.add((x, -y))
        box = pad.GetBoundingBox()
        left, top = box.GetOrigin()
        right, bottom = box.GetEnd()
        assert abs(x / MM - (100 if mother else 0) - pin_x(i)) < 0.001, (ref, i, x)
        assert pad.GetNetname().lstrip("/") == (SIGNALS[i // 2] if i % 2 else "GND")
        assert pad.GetAttribute() == pcb.PAD_ATTRIB_SMD and not pad.GetDrillSize().x
        assert set(pad.GetLayerSet().Seq()) == {pcb.F_Cu, pcb.F_Mask}, (ref, i)
        # Native motherboard Y = 100 - cassette Y; upright Y = 70 - cassette Z.
        if mother:
            assert top / MM <= 100.8 + .001 and bottom / MM >= 101.8, (ref, i, top, bottom)
        else:
            edge_gap = 70 - bottom / MM
            assert .2 <= round(edge_gap, 4) <= .35 and top / MM < 68.6, (i, edge_gap)
        for other in board.GetPads():
            if other.IsOnLayer(pcb.B_Mask):
                back_opening = other.GetBoundingBox()
                back_opening.Inflate(other.GetSolderMaskExpansion(pcb.B_Mask))
                assert not box.Intersects(back_opening), (name, i, "reverse mask overlap")
        width = (right - left) / MM
        mask_expansion = pad.GetSolderMaskExpansion(pcb.F_Mask) / MM
        assert PITCH - width - 2 * mask_expansion >= .10 and width >= .65, (i, width)
    for layer in ("F_Cu", "F_Mask", "B_Mask", "F_Paste", "B_Paste"):
        file = gerber_dir / (name + "-" + layer + ".gbr")
        # KiCad is called with six fractional digits and its native page origin.
        data = file.read_text()
        assert "%FSLAX46Y46*%" in data and "%MOMM*%" in data
        flashes = {(int(x), int(y)) for x, y in re.findall(r"^X(-?\d+)Y(-?\d+)D03\*", data, re.M)}
        present = expected_flashes & flashes
        if layer in ("F_Cu", "F_Mask"):
            assert present == expected_flashes, (file.name, expected_flashes - present)
        else:
            assert not present, (file.name, present)
        if layer in ("F_Paste", "B_Paste"):
            for site in board.GetFootprints():
                if not site.HasField("Assembly") or site.GetFieldText("Assembly") != "JLCPCB":
                    continue
                if mother and site.GetReference() not in {"F1", "RT1", "RT2"}:
                    continue
                if site.IsFlipped() != (layer == "B_Paste"):
                    continue
                for pad in site.Pads():
                    x, y = pad.GetPosition()
                    assert (x, -y) in flashes, (file.name, site.GetReference(), pad.GetNumber())
    print(f"{name}: all 18 pads match assembly X, net order, mask webs and one face of copper. "
          "Gerber flashes verified on front copper and mask, clear of the reverse mask and both stencils.")


def check_host_and_card_legends(board):
    marks = [d for d in board.GetDrawings() if isinstance(d, pcb.PCB_TEXT)]
    rear = [t for t in marks if t.GetLayer() == pcb.B_SilkS]
    host = board.FindFootprintByReference("J1")
    for first_pin, header in ((2, "J1 HOST FRONT"), (1, "J1 HOST BACK")):
        column, = [t for t in rear if t.GetText() == header]
        for pin in range(first_pin, 35, 2):
            pad = host.FindPadByNumber(str(pin))
            caption = f"{pin} {HOST_PURPOSE[pin-1]}"
            matching = [t for t in rear if t.GetText() == caption and
                        abs(t.GetPosition().x - column.GetPosition().x) < pcb.FromMM(5.5)]
            assert len(matching) == 1, (header, pin, caption)
            assert abs(matching[0].GetPosition().y - pad.GetPosition().y) <= pcb.FromMM(.75), (header, pin)
    card = board.FindFootprintByReference("J4")
    title, = [t for t in marks if t.GetLayer() == pcb.F_SilkS and t.GetText() == "MicroSD"]
    assert card.GetCourtyard(pcb.F_CrtYd).BBox().Contains(title.GetBoundingBox()), "J4 title outside socket"


def check_probe_labels(board, name):
    """Check every service ID against its documented existing terminal and accessible face."""
    if name == "Motherboard":
        guide = ROOT / name / "Layout.txt"
        if guide.is_file():
            rows = re.findall(r"^(P1\.\d+)[ \t]+(\w+\.\w+)[ \t]+(\w+)$", guide.read_text(), re.M)
        else:
            # Earlier electrical checkpoints carry the same table in Markdown.
            text = (ROOT / name / "Layout.md").read_text()
            rows = re.findall(r"^\| (P1\.\d+) \| (\w+\.\w+) \| (\w+) \|$", text, re.M)
        assert len(rows) == 17, "Expected one row per motherboard service terminal"
        assert {label for label, _, _ in rows} == {f"P1.{i}" for i in range(1,18)}
    else:
        rows = [("P2.1","C105.1","AVDD"), ("P2.2","C105.2","GND")]
    marks = [d for d in board.GetDrawings() if isinstance(d,pcb.PCB_TEXT)]
    for fp in board.GetFootprints():
        marks.extend(d for d in fp.GraphicalItems() if isinstance(d,pcb.PCB_TEXT))
    leader_sites = ({f"P1.{n}" for n in (6, 7, 9, 11, 13, 15, 16, 17)}
                    if name == "Motherboard" else set())
    leaders = {g.GetName().removeprefix("Probe leader "): g for g in board.Groups()
               if g.GetName().startswith("Probe leader ")}
    assert leaders.keys() == leader_sites, (name, leaders.keys() ^ leader_sites)
    for label, terminal, expected in rows:
        ref, pin = terminal.split(".")
        pad = board.FindFootprintByReference(ref).FindPadByNumber(pin)
        assert pad.GetNetname().split("/")[-1] == expected, (label, terminal)
        copper = pcb.F_Cu if pad.IsOnLayer(pcb.F_Cu) else pcb.B_Cu
        silk = pcb.F_SilkS if copper == pcb.F_Cu else pcb.B_SilkS
        labels = [t for t in marks if t.GetText()==label and t.GetLayer()==silk]
        assert len(labels)==1, (label,terminal,"missing on accessible face")
        dx,dy = labels[0].GetPosition() - pad.GetPosition()
        assert math.hypot(dx,dy)/MM < 10, (label,terminal,"too far from terminal")
        point = labels[0].GetPosition()
        if label in leaders:
            segments = list(leaders[label].GetItems())
            assert len(segments) == 1, (label, "expected one terminal leader")
            line = segments[0]
            assert isinstance(line, pcb.PCB_SHAPE) and line.GetShape() == pcb.SHAPE_T_SEGMENT, label
            assert line.GetLayer() == silk and line.GetWidth() >= pcb.FromMM(.15), label
            near_pad, near_label = sorted((line.GetStart(), line.GetEnd()),
                                          key=pad.GetEffectiveShape(copper).Distance)
            assert pad.GetEffectiveShape(copper).Distance(near_pad) <= pcb.FromMM(1.0), label
            assert labels[0].GetBoundingBox().Distance(near_label) <= pcb.FromMM(.6), label
            point = near_pad
        # A label can be close to its nominal pad and still indicate the neighboring ground.
        mask = pcb.F_Mask if copper == pcb.F_Cu else pcb.B_Mask
        distances = sorted((p.GetEffectiveShape(copper).Distance(point),
                            f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}")
                           for p in board.GetPads() if p.IsOnLayer(mask) and p.IsOnLayer(copper))
        assert distances[0][1] == terminal and distances[0][0] < distances[1][0], (
            label, terminal, "ambiguous nearest exposed pad", distances[:2])
    print(f"{name}: all {len(rows)} service IDs identify the nearest intended pad on the correct face.")


def check_factory_assembly(board, name):
    """Independently read both assembly CSVs against native board fields, geometry and paste."""
    with (ROOT / name / "Factory BOM.csv").open(newline="") as stream:
        bom = {}
        for record in csv.DictReader(stream):
            for ref in record["Designator"].split(","):
                assert ref not in bom, ref
                bom[ref] = record
    with (ROOT / name / "Factory CPL.csv").open(newline="") as stream:
        placements = {}
        for record in csv.DictReader(stream):
            ref = record["Designator"]
            assert ref not in placements, ref
            placements[ref] = record

    factory = set()
    origin = board.GetDesignSettings().GetAuxOrigin()
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        placed = fp.HasField("Assembly") and fp.GetFieldText("Assembly") == "JLCPCB"
        assert bool(fp.GetAttributes() & pcb.FP_EXCLUDE_FROM_POS_FILES) != placed, ref
        side = pcb.B_Paste if fp.IsFlipped() else pcb.F_Paste
        opposite = pcb.F_Paste if fp.IsFlipped() else pcb.B_Paste
        paste = [pad for pad in fp.Pads() if pad.IsOnLayer(side)]
        assert not any(pad.IsOnLayer(opposite) for pad in fp.Pads()), ref
        assert bool(paste) == placed, (ref, "stencil assignment")
        if not placed:
            continue
        factory.add(ref)
        source = fp.GetFieldText("Source")
        order_code = bom[ref]["LCSC Part #"]
        assert source == (order_code or "Exact MPN global sourcing"), ref
        assert fp.GetFieldText("MPN") == bom[ref]["Comment"], ref
        assert fp.GetFPIDAsString() == bom[ref]["Footprint"], ref
        pos = placements[ref]
        dx, dy = fp.GetPosition() - origin
        assert abs(float(pos["Mid X"]) - dx / MM) < 1e-6, ref
        assert abs(float(pos["Mid Y"]) + dy / MM) < 1e-6, ref
        assert abs(math.remainder(float(pos["Rotation"]) - fp.GetOrientationDegrees(), 360)) < 1e-6, ref
        assert pos["Layer"] == ("Bottom" if fp.IsFlipped() else "Top"), ref
    assert factory == bom.keys() == placements.keys(), name
    print(f"{name}: independently matched {len(factory)} parts to both factory CSVs and checked stencil sides.")


def height_envelope(fp):
    """Maximum seated height allowance over the courtyard for packages within the iron corridor."""
    name = str(fp.GetFPID().GetLibItemName())
    if name.startswith(('C_0402', 'R_0402')):
        return .70
    if name.startswith(('C_0603', 'R_0603', 'R_0805')):
        return 1.05
    if name.startswith('C_0805'):
        return 1.55
    if name.startswith(('C_1206','C_1210')):
        return 3.00
    if name.startswith(('SOT-23', 'WSON-8')):
        return 1.80
    if name.startswith(("TQFP-", "TSSOP-", "Texas_", "YXC_")):
        return 2.00
    # Loose screen for the large parts away from the seam. A positive margin with
    # this envelope does not depend on a detailed vendor model.
    return 12.0


def board_obstacles(board):
    """Conservative top face courtyard boxes. The Fusion model supplies the detector bodies."""
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith(("H", "TP")) or ref in {"J2", "D11", "D12", "D13", "D14"}:
            continue
        box = fp.GetCourtyard(pcb.F_CrtYd).BBox()
        if box.GetWidth() <= 0:
            box = fp.GetBoundingBox(False, False)
        xa, ya = box.GetOrigin()
        xb, yb = box.GetEnd()
        yield ref, xa/MM-100, xb/MM-100, 100-yb/MM, 100-ya/MM, height_envelope(fp)


def check_installed_components(board):
    """Clip the seated cassette mesh against each populated site's courtyard, including the shutter."""
    mesh = json.loads((ROOT/"Mechanical/Fit/.work/mesh.json").read_text())
    bodies = []
    for obj in mesh:
        if obj["name"] == "Motherboard" or obj["group"] in {"ink", "land"}:
            continue
        xyz = obj["xyz"]
        bodies.append((min(xyz[::3]), max(xyz[::3]), min(xyz[1::3]), max(xyz[1::3]), obj))
    reserves = []
    for ref, x0, x1, y0, y1, h in board_obstacles(board):
        relevant = [obj for a,b,c,d,obj in bodies if x0 <= b and x1 >= a and y0 <= d and y1 >= c]
        gap, name = overhead(relevant, [(0,x0,1), (0,x1,-1), (1,y0,1), (1,y1,-1)])
        if math.isfinite(gap):
            reserves.append((gap-h, ref, name))
    gap, ref, part = min(reserves)
    print(f"{len(reserves)} populated motherboard sites underneath mechanical geometry. "
          f"Smallest height reserve {gap:.3f} mm over {ref} at {part}.")
    hits = [r for r in reserves if r[0] <= 0]
    if hits:
        raise ValueError(f"Components intersect the cassette: {hits}")


def iron_check(board, override_angle=None):
    obstacles = list(board_obstacles(board))
    results = []
    for pin in range(1,19):
        minimum = (float('inf'), '')
        el, yaw = GEOMETRY["TOOL_ANGLES"][pin-1]
        if override_angle is not None:
            el, yaw = override_angle, 0
        el, yaw = math.radians(el), math.radians(yaw)
        direction = (math.cos(el)*math.sin(yaw), -math.cos(el)*math.cos(yaw), math.sin(el))
        profile = GEOMETRY["TOOL_PROFILE"]
        for (start, ra), (end, rb) in zip(profile, profile[1:]):
            steps = round((end-start)*20)
            for n in range(steps+1):
                t = n/steps
                s = start+(end-start)*t
                x = pin_x(pin) + s*direction[0]
                y = GEOMETRY["TOOL_TIP"][0] + s*direction[1]
                z = GEOMETRY["TOOL_TIP"][1] + s*direction[2]
                # Include 0.25 radial tool allowance and half the sampling interval plus taper.
                radius = ra+t*(rb-ra)+GEOMETRY["TOOL_MARGIN"]+.03
                for ref,x0,x1,y0,y1,h in obstacles:
                    gap = math.sqrt(max(x0-x,0,x-x1)**2 +
                                    max(y0-y,0,y-y1)**2 + max(z-h,0)**2) - radius
                    minimum=min(minimum,(gap,ref))
        results.append((minimum[0],pin,minimum[1]))
    gap, pin, ref = min(results)
    print(f"Motherboard component courtyard/height screen: "
          f"limiting reserve {gap:.3f} mm, seam {pin}, {ref}.")
    if gap <= 0:
        raise ValueError("Tool gauge intersects a component envelope")
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--iron-only", action="store_true")
    ap.add_argument("--angle", type=float)
    args = ap.parse_args()
    for name in ("Motherboard","Daughterboard"):
        path = ROOT/name/(name+".kicad_pcb")
        board = pcb.LoadBoard(str(path))
        if name == "Motherboard":
            iron_check(board, args.angle)
        if args.iron_only:
            return
        if name == "Motherboard":
            check_installed_components(board)
        check_factory_assembly(board, name)
        check_hand_outlines(board, name)
        check_detector_marks(board, name)
        with tempfile.TemporaryDirectory(dir=ROOT/"Tools") as tmp:
            subprocess.run([CLI,"pcb","export","gerbers","--no-protel-ext","--precision","6",
                            "--layers","F.Cu,F.Mask,B.Mask,F.Paste,B.Paste","-o",tmp,str(path)],check=True)
            check_joint_pads(board,name,Path(tmp))
            check_probe_labels(board,name)
            if name == "Motherboard":
                check_host_and_card_legends(board)


if __name__ == "__main__":
    main()
