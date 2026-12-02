"""Verify the printed station quadrants and lead letters against the routed detectors."""

import math

import pcbnew as pcb


def check_quadrant(caption, shapes, station, back):
    """Read the actual ink from the viewing face, including grids built from separate strokes."""
    near = [s for s in shapes if s.GetShape() in (pcb.SHAPE_T_RECT, pcb.SHAPE_T_SEGMENT)
            and math.dist(caption.GetPosition(), s.GetCenter()) < pcb.FromMM(4)]
    axes = [s for s in near if s.GetShape() == pcb.SHAPE_T_SEGMENT
            and pcb.FromMM(1.2) < math.dist(s.GetStart(), s.GetEnd()) < pcb.FromMM(3)]
    horizontal = [s for s in axes if s.GetStart().y == s.GetEnd().y]
    vertical = [s for s in axes if s.GetStart().x == s.GetEnd().x]
    centers = [(h.GetCenter(), abs(h.GetEnd().x - h.GetStart().x))
               for h in horizontal for v in vertical if h.GetCenter() == v.GetCenter()
               and abs(h.GetEnd().x - h.GetStart().x) == abs(v.GetEnd().y - v.GetStart().y)]
    assert len(centers) == 1, (caption.GetText(), "missing or ambiguous square grid")
    center, width = centers[0]
    strokes = [s.GetEffectiveShape() for s in near]

    def has_ink(x, y):
        point = center + pcb.VECTOR2I(round((-x if back else x) * width), round(y * width))
        return any(pcb.SHAPE.Collide(s, point) for s in strokes)

    for gridline in (-.5, 0, .5):
        for offset in (-.35, -.15, .15, .35):
            assert has_ink(gridline, offset) and has_ink(offset, gridline), (
                caption.GetText(), "incomplete grid")
    for row in range(2):
        for column in range(2):
            filled = station == 2 * row + column + 1
            for x in (.125, .25, .375):
                for y in (.125, .25, .375):
                    assert has_ink(x - .5 + column / 2, y - .5 + row / 2) == filled, (
                        caption.GetText(), "rear" if back else "front", "wrong filled quadrant")


def check_text_over_drills(board, name):
    """A tented routing via can leave a depression under the printed letters."""
    texts = [item for item in board.GetDrawings() if isinstance(item, pcb.PCB_TEXT)]
    for fp in board.GetFootprints():
        texts.extend(item for item in fp.GraphicalItems() if isinstance(item, pcb.PCB_TEXT))
        texts.extend(fp.GetFields())
    vias = [via for via in board.GetTracks() if isinstance(via, pcb.PCB_VIA)]
    for silk, copper in ((pcb.F_SilkS, pcb.F_Cu), (pcb.B_SilkS, pcb.B_Cu)):
        circles = [pcb.SHAPE_CIRCLE(v.GetPosition(), v.GetDrillValue() // 2)
                   for v in vias if v.IsOnLayer(copper)]
        drills = [(circle.BBox(), circle) for circle in circles]
        for text in texts:
            if text.GetLayer() != silk or not text.IsVisible():
                continue
            ink = text.GetEffectiveTextShape(False)
            bounds = ink.BBox()
            for box, drill in drills:
                if bounds.Intersects(box):
                    assert not pcb.SHAPE.Collide(ink, drill), (
                        name, board.GetLayerName(silk), text.GetShownText(False), "ink over via drill",
                        tuple(pcb.ToMM(v) for v in drill.GetCenter()))


def check_detector_marks(board, name):
    """Each printed lead letter must select its own pad, and each local grid must show its station."""
    mother = name == "Motherboard"
    family = "FDS1010" if mother else "FDS100"
    refs = [f"D1{i}" if mother else f"D{i}1" for i in range(1, 5)]
    footprints = [board.FindFootprintByReference(ref) for ref in refs]
    pads = [pad for fp in footprints for pad in fp.Pads()]
    for layer in (pcb.F_SilkS, pcb.B_SilkS):
        back = layer == pcb.B_SilkS
        graphics = [item for item in board.GetDrawings() if item.GetLayer() == layer]
        for fp in footprints:
            graphics.extend(item for item in fp.GraphicalItems() if item.GetLayer() == layer)
        labels = [item for item in graphics if isinstance(item, pcb.PCB_TEXT)]
        shapes = [item for item in graphics if isinstance(item, pcb.PCB_SHAPE)]
        letters = "AK" if mother else "AGK"
        for letter in letters:
            assert sum(t.GetText() == letter for t in labels) == 4, (name, layer, letter)
        for station, fp in enumerate(footprints, 1):
            captions = [t for t in labels if t.GetText() == f"{family} {station}"]
            assert len(captions) == 1 and captions[0].IsMirrored() == back, (name, layer, station)
            caption = captions[0]
            closest = min(footprints, key=lambda f: math.dist(f.GetPosition(), caption.GetPosition()))
            assert closest.GetReference() == fp.GetReference(), (caption.GetText(), "wrong landing")
            check_quadrant(caption, shapes, station, back)
            for pin, letter in enumerate(letters, 1):
                pad = fp.FindPadByNumber(str(pin))
                expected = f"Net-({fp.GetReference()}-{letter})"
                if not mother and letter != "A":
                    expected = "GND" if letter == "G" else ("/K12" if station < 3 else "/K34")
                assert pad.GetNetname() == expected, (name, fp.GetReference(), pin, expected)
                ink = min((t for t in labels if t.GetText() == letter),
                          key=lambda t: math.dist(t.GetPosition(), pad.GetPosition()))
                closest = min(pads, key=lambda candidate: math.dist(candidate.GetPosition(), ink.GetPosition()))
                assert closest.m_Uuid == pad.m_Uuid and ink.IsMirrored() == back, (
                    name, layer, fp.GetReference(), letter, "wrong marked pad")
                assert math.dist(ink.GetPosition(), pad.GetPosition()) < pcb.FromMM(3), (
                    name, layer, fp.GetReference(), letter, "too far from pad")
    check_text_over_drills(board, name)
    print(f"{name}: both faces show all four quadrants and the correct {family} lead at every pad. "
          "Printed letters clear routing drills.")
