"""Check the routed upright against its electrical and Fusion datums.

Run with NumPy. Supply the KiCad Python executable as an optional argument.
The native board reader runs in that interpreter. Both stages are read only.
"""
import argparse
from collections import defaultdict
from heapq import heappop, heappush
import json
import math
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
BOARD = HERE / "Daughterboard.kicad_pcb"
MAC_KICAD = Path("/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9")


def mm(point):
    return (point.x / 1e6, point.y / 1e6)


def read_board():
    import pcbnew as pcb

    board = pcb.LoadBoard(str(BOARD))
    edges = {frozenset((mm(edge.GetStart()), mm(edge.GetEnd()))) for edge in board.GetDrawings()
             if edge.GetLayer() == pcb.Edge_Cuts}
    corners = [(47,33.6),(98,33.6),(98,39.5),(104,39.5),(104,46.5),(98,46.5),
               (98,67.6),(88.75,67.6),(88.75,70),(61.25,70),(61.25,67.6),(47,67.6)]
    assert edges == {frozenset((a,b)) for a,b in zip(corners, corners[1:]+corners[:1])}
    assert board.GetDesignSettings().GetBoardThickness() == 1600000
    parts = {}
    for fp in board.GetFootprints():
        pads = {pad.GetNumber(): (mm(pad.GetPosition()), mm(pad.GetDrillSize()), pad.GetNetname())
                for pad in fp.Pads()}
        parts[fp.GetReference()] = dict(xy=mm(fp.GetPosition()), angle=fp.GetOrientationDegrees(),
                                        back=fp.IsFlipped(), pads=pads)
    sys.path.insert(0, str(PROJECT / "Tools"))
    from check_hand_outlines import check_hand_outlines
    check_hand_outlines(board, "Daughterboard")
    joint = board.FindFootprintByReference("J1")
    for pad in joint.Pads():
        assert pad.GetAttribute() == pcb.PAD_ATTRIB_SMD
        assert set(pad.GetLayerSet().Seq()) == {pcb.F_Cu, pcb.F_Mask}
        assert mm(pad.GetSize()) == (.9, 2.2)
    markings = {item.GetText(): (item.GetLayerName(), mm(item.GetPosition()))
                for item in board.GetDrawings() if isinstance(item, pcb.PCB_TEXT)}
    for pin, label in [(1, "P2.1"), (2, "P2.2")]:
        layer, pos = markings[label]
        assert layer == "B.Silkscreen" and math.dist(pos, parts["C105"]["pads"][str(pin)][0]) < 3
    for index in range(18):
        layer, pos = markings[str(index+1)]
        assert layer == "F.Silkscreen" and pos == (62.25 + index*1.5, 65.8 if index < 9 else 66.4)
    ground = {}
    guards = []
    for zone in board.Zones():
        if zone.GetIsRuleArea():
            continue
        layer = zone.GetLayer()
        filled = zone.GetFilledPolysList(layer)
        if zone.GetNetname() == "GND":
            ground[layer] = filled
        if zone.GetNetname() == "VMID":
            assert filled.OutlineCount() and not any(zone.IsIsland(layer, idx) for idx in range(filled.OutlineCount()))
            guards.append((zone.GetZoneName(), board.GetLayerName(layer)))
    assert len(set(guards)) == 8 and set(ground) == {pcb.In1_Cu, pcb.In2_Cu}
    tracks = []
    vias = []
    for track in board.GetTracks():
        if isinstance(track, pcb.PCB_VIA):
            vias.append((track.GetNetname(), mm(track.GetPosition())))
        else:
            tracks.append((track.GetNetname(), board.GetLayerName(track.GetLayer()),
                           mm(track.GetStart()), mm(track.GetEnd())))
    # Check the ground below each driven output outside its plated launches.
    return_vias = [pos for name, pos in vias if name == "GND"]
    for net, pos in vias:
        if net.startswith("/OUT"):
            assert min(math.dist(pos, other) for other in return_vias) <= 1.83, (net, "return stitch", pos)
    for net, layer, start, end in tracks:
        if not net.startswith("/OUT"):
            continue
        adjacent = ground[pcb.In1_Cu if layer == "F.Cu" else pcb.In2_Cu]
        steps = max(1, math.ceil(math.dist(start, end) / .1))
        for i in range(steps):
            t = (i + .5) / steps
            x, y = [a + t * (b - a) for a, b in zip(start, end)]
            if adjacent.Contains(pcb.VECTOR2I(round(x*1e6), round(y*1e6))):
                continue
            at_via = any(n == net and math.dist((x, y), pt) < .57 for n, pt in vias)
            assert at_via, (net, "return plane gap", x, y)
    # Reserve the actual printed station rows, including mirrored text on the rear.
    detector_ink = []
    for ref in ("D11", "D21", "D31", "D41"):
        fp = board.FindFootprintByReference(ref)
        for layer in (pcb.F_SilkS, pcb.B_SilkS):
            rows = defaultdict(list)
            for item in fp.GraphicalItems():
                if item.GetLayer() != layer:
                    continue
                if isinstance(item, pcb.PCB_TEXT):
                    row = "caption" if item.GetText().startswith("FDS100 ") else "lead letters"
                    rows[row].append(item.GetEffectiveTextShape(False).BBox())
                else:
                    rows["quadrant"].append(item.GetBoundingBox())
            assert rows.keys() == {"caption", "lead letters", "quadrant"}, ref
            for boxes in rows.values():
                envelope = boxes[0]
                for box in boxes[1:]:
                    envelope.Merge(box)
                detector_ink.append((*mm(envelope.GetOrigin()), *mm(envelope.GetEnd())))
    return dict(parts=parts, tracks=tracks, vias=vias, guards=guards,
                detector_ink=detector_ink, layers=board.GetCopperLayerCount())


def shortest(graph, start, end):
    queue = [(0.0, tuple(start))]
    done = set()
    while queue:
        dist, point = heappop(queue)
        if point == tuple(end):
            return dist
        if point in done:
            continue
        done.add(point)
        for other, length in graph[point]:
            if other not in done:
                heappush(queue, (dist + length, other))
    raise ValueError(f"No routed centerline between {start} and {end}")


def verify(data):
    import numpy as np

    sys.path.insert(0, str(PROJECT / "Tools"))
    import check_upright_fit as fit

    parts = data["parts"]
    assert data["layers"] == 4
    assert not any(ref.startswith("TP") for ref in parts)
    assert [parts["C105"]["pads"][str(pin)][2] for pin in (1,2)] == ["AVDD","GND"]
    d = fit.DIMENSIONS

    def check_hole(ref, pad, x, z, drill):
        pos, diameters, _ = parts[ref]["pads"][str(pad)]
        assert np.allclose(pos, (x, 70-z), atol=.001) and np.allclose(diameters, drill), (ref, pad)

    for i, (x, z) in enumerate(d["UP_SCREWS"], 1):
        check_hole(f"M{i}", "", x, z, 1.6)
    for ref, (x, z), drill in zip(("M3", "M4"), d["UPPER_FIXINGS"], (1.6, (2.2, 1.6))):
        check_hole(ref, "", x, z, drill)
    signals = ["/OUT1A", "/OUT2A", "/OUT3A", "/OUT4A", "AVDD", "BIAS", "VMID", "TEMP_UP", "CAL"]
    joint = parts["J1"]["pads"]
    assert len(joint) == 18
    for i, x in enumerate(d["SEAM_X"]):
        position, drill, net = joint[str(i+1)]
        assert np.allclose(position, (x, 68.65)) and drill == [0,0]
        assert net == ("GND" if i % 2 else signals[i//2])
    for station, x, side, _ in d["STATIONS"]:
        detector, amp = f"D{station}1", f"U{station}1"
        for pin, (xx, zz) in enumerate(d["upper_leads"](x, side), 1):
            check_hole(detector, pin, xx, zz, .8)
        assert parts[amp]["back"] == (side < 0)
        net = parts[detector]["pads"]["1"][2]
        graph = defaultdict(list)
        for name, layer, a, b in data["tracks"]:
            if name == net:
                assert layer == ("B.Cu" if parts[amp]["back"] else "F.Cu")
                graph[tuple(a)].append((tuple(b), math.dist(a, b)))
                graph[tuple(b)].append((tuple(a), math.dist(a, b)))
        assert all(name != net for name, _ in data["vias"])
        distance = shortest(graph, parts[detector]["pads"]["1"][0], parts[amp]["pads"]["4"][0])
        print(f"Station {station} anode land to amplifier input {distance:.3f} mm")
        for ref, pin in [(f"C{station}03", "1"), (f"R{station}03", "1"), (f"C{station}04", "2")]:
            shortest(graph, parts[ref]["pads"][pin][0], parts[amp]["pads"]["4"][0])

    gaps = fit.gap_maps(json.loads(fit.MESH.read_text()))
    mask = fit.keepouts(data["detector_ink"])
    packages = []
    residuals = []
    body_reserves = []
    for ref, part in parts.items():
        if ref[0] not in "URCT" or ref.startswith("TP"):
            continue
        dims = fit.AMP if ref[0] == "U" else (fit.RES if ref[0] == "R" else fit.CAP)
        if ref.startswith("R") and ref.endswith("03"):
            dims = (dims[0], (2.20, 1.40, .85))
        x, y = part["xy"]
        z = 70-y
        rotated = abs(round(part["angle"])) % 180 == 90
        face = int(part["back"])
        for idx, (width, height, thickness) in enumerate(dims):
            if rotated:
                width, height = height, width
            ix = int(abs(fit.X-x).argmin())
            iz = int(abs(fit.Z-z).argmin())
            rx, rz = np.ceil(np.array([width, height]) / (2*fit.PITCH)).astype(int)
            region = np.s_[iz-rz:iz+rz+1, ix-rx:ix+rx+1]
            margin = float(gaps[face][region].min()) - thickness
            assert margin >= 0, (ref, "swept collision", margin)
            residuals.append((margin, ref))
            if idx > 0:
                body_reserves.append((margin, ref))
            if idx == 0:
                assert not mask[region].any(), (ref, "assembly reservation")
                packages.append((ref, face, x, z, width, height))
    assert len(packages) == 29
    spacing = float("inf")
    for i, (ref, face, x, z, w, h) in enumerate(packages):
        for other, f, xx, zz, ww, hh in packages[:i]:
            if face == f:
                gap = max(abs(x-xx)-(w+ww)/2, abs(z-zz)-(h+hh)/2)
                assert gap >= .6-1e-6, (ref, other, gap)
                spacing = min(spacing, gap)
    margin, ref = min(residuals)
    print(f"29 packages clear the swept mesh. Minimum envelope reserve {margin:.3f} mm at {ref}.")
    worst = min(v for v, _ in body_reserves)
    limiting = sorted(name for v, name in body_reserves if abs(v-worst) < 1e-6)
    print(f"Minimum body plus solder reserve {worst:.3f} mm at {', '.join(limiting)}.")
    critical = [(v, name) for v, name in body_reserves if name.startswith("R") and name.endswith(("03", "04"))]
    assert len(critical) == 8
    resistor_clearance, resistor = min(critical)
    print(f"Feedback and isolation resistor bodies have at least {resistor_clearance:.3f} mm reserve ({resistor}).")
    print(f"Minimum same face rectangular courtyard spacing {spacing:.3f} mm.")
    print("Four mounts, twelve detector drills, 18 single face lands and C105 probe identities checked.")
    print("Eight guard pours and the reference planes beneath the four output trunks checked.")


def routed_board_data(kicad_python=MAC_KICAD):
    raw = subprocess.check_output([str(kicad_python), "-B", __file__, "--native"], text=True)
    return json.loads(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kicad_python", nargs="?", default=str(MAC_KICAD))
    parser.add_argument("--native", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.native:
        print(json.dumps(read_board()))
    else:
        verify(routed_board_data(args.kicad_python))
