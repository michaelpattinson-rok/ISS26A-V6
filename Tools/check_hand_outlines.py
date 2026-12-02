"""Check retained assembly outlines against the corresponding native footprints."""

import pcbnew as pcb


def check_hand_outlines(board, name):
    mother = name == "Motherboard"
    parts = {fp.GetReference(): fp for fp in board.GetFootprints()}
    roles = {ref: fp.GetFieldText("Assembly") for ref, fp in parts.items() if fp.HasField("Assembly")}
    hand = {ref for ref, role in roles.items() if role == "Hand"}
    joint = "J2" if mother else "J1"
    assert parts[joint].GetFieldText("Assembly") == "PCB"
    on_silk = (hand if mother else {ref for ref in hand if ref.startswith("D")}) | {joint}
    # Factory inspection outlines are available in the editor's fabrication layers.
    on_fab = ({"F1", "J4", "L1", "RT1", "RT2"} if mother else
              {ref for ref, role in roles.items() if role in {"JLCPCB", "Hand"} and ref not in on_silk})
    expected = on_silk | on_fab
    groups = [g for g in board.Groups() if g.GetName().startswith("Assembly outline ")]
    assert len(groups) == len(expected)
    assert {g.GetName().split()[-1] for g in groups} == expected
    for group in groups:
        ref = group.GetName().split()[-1]
        fp = parts[ref]
        back = fp.IsFlipped() or (not mother and ref in {"D11", "D31"})
        if ref in on_silk:
            layer = pcb.B_SilkS if back else pcb.F_SilkS
        else:
            layer = pcb.B_Fab if back else pcb.F_Fab
        # Use the pad envelope for the host straddle connector, which has no courtyard.
        courts = [s.GetBoundingBox() for s in fp.GraphicalItems()
                  if s.GetLayer() == (pcb.B_CrtYd if fp.IsFlipped() else pcb.F_CrtYd)]
        boxes = courts or [pad.GetBoundingBox() for pad in fp.Pads()]
        box = boxes[0]
        for item in boxes[1:]:
            box.Merge(item)
        left, top = box.GetOrigin()
        right, bottom = box.GetEnd()
        sides = set()
        for line in group.GetItems():
            assert isinstance(line, pcb.PCB_SHAPE) and line.GetShape() == pcb.SHAPE_T_SEGMENT, ref
            assert line.GetLayer() == layer and line.GetWidth() >= pcb.FromMM(.15), ref
            x, y = line.GetStart()
            xx, yy = line.GetEnd()
            assert (x == xx) != (y == yy), ref
            assert abs(x - xx) + abs(y - yy) >= pcb.FromMM(.3), ref
            tol = pcb.FromMM(.5)
            assert all(left - tol <= a <= right + tol and top - tol <= b <= bottom + tol
                       for a, b in ((x, y), (xx, yy))), ref
            boundaries = [(abs(x-left), 'left'), (abs(x-right), 'right')] if x == xx else [
                (abs(y-top), 'top'), (abs(y-bottom), 'bottom')]
            distance, side = min(boundaries)
            assert distance <= tol, (ref, side)
            sides.add(side)
        assert len(sides) >= 2, (ref, sides)
