"""Compare released and regenerated manufacturing data without changing either."""

from collections import Counter, defaultdict
import csv
from decimal import Decimal
import hashlib
import math
from pathlib import Path
import re
import shutil
import zipfile

from gerbonara import GerberFile, LayerStack
from gerbonara.graphic_objects import Arc, Flash, Line
from gerbonara.utils import MM


CARRIER_ROOT = Path("/recovery/from-jlc")
RELEASE_TOOLS = Path("/recovery/tools")
ROTATION_RULES = Path("/fab-tools/jlc_rot_by_lcsc.json")
P1_AUDIT = Path("/r45/Panel Verification/check_p1.py")
PANEL_DATA = {
    "P1": {"size": (70.85, 127.0), "contours": 2, "bite_count": 20, "clearance": 0.45,
           "placement_count": 710, "plated": 1990, "nonplated": 41, "copper_layers": 6},
    "P2": {"size": (36.9, 17.4), "contours": 6, "bite_count": 16, "clearance": 0.30,
           "placement_count": 15, "plated": 45, "nonplated": 16, "copper_layers": 2},
}


def extract_plots(archive, target):
    target.mkdir()
    with zipfile.ZipFile(archive) as source:
        seen = set()
        for member in source.infolist():
            name = Path(member.filename)
            if name != Path(name.name) or member.is_dir() or name.name in seen:
                raise ValueError(f"Expected unique flat regular files in {archive.name}: {member.filename}")
            if member.file_size > 50_000_000:
                raise ValueError(f"Oversized fabrication entry in {archive.name}: {name}")
            seen.add(name.name)
            with source.open(member) as reader, (target / name).open("xb") as writer:
                shutil.copyfileobj(reader, writer)
    return target


def clean_plot_text(path):
    return [
        line for line in path.read_text(encoding="utf-8-sig").splitlines()
        if "CreationDate," not in line and not line.startswith(("; DRILL file KiCad", "%TF.GenerationSoftware,",
                                                                  "; #@! TF.GenerationSoftware,"))
    ]


def object_bounds(item):
    return (type(item).__name__, item.polarity_dark,
            *(round(value, 6) for corner in item.bounding_box(MM) for value in corner))


def box_records(layer):
    return Counter(object_bounds(item) for item in layer.objects)


def plot_comparison(staged, reference):
    a, b = LayerStack.open(staged), LayerStack.open(reference)
    keys_a, keys_b = set(a.graphic_layers), set(b.graphic_layers)
    issues = []
    if keys_a != keys_b:
        issues.append("Regenerated graphic layer set differs from the fabrication ZIP.")
    comparisons = {}
    for key in sorted(keys_a & keys_b):
        native, released = a.graphic_layers[key], b.graphic_layers[key]
        text_equal = clean_plot_text(native.original_path) == clean_plot_text(released.original_path)
        record = {"exact_except_headers": text_equal}
        if not text_equal:
            aa, bb = box_records(native), box_records(released)
            record["regenerated_only_objects"] = sum((aa - bb).values())
            record["released_only_objects"] = sum((bb - aa).values())
            if aa != bb:
                issues.append(f"Regenerated {key} object bounds differ from the released fabrication plot.")
        comparisons[" ".join(key)] = record
    holes_a, holes_b = drill_records(a), drill_records(b)
    if holes_a != holes_b:
        issues.append("Regenerated drill features differ from the released fabrication drills.")
    return {"layers": comparisons, "drill_features": sum(holes_a.values()),
            "drill_records_match": holes_a == holes_b, "issues": issues}


def stencil_overlay(run, working_plots, reference_plots, candidate, scratch):
    source = candidate / "fab-board"
    if any(path.is_symlink() for path in source.rglob("*")):
        raise ValueError("Symbolic link found in mainboard fabrication inputs.")
    copy = shutil.copytree(source, scratch / "fab-overlay")
    board = copy / "R45_owner_routed.kicad_pcb"
    with board.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    run.command("main-fab-stencil-overlay", [
        "kicad-cli", "pcb", "export", "gerbers", "--layers", "F.Paste",
        "-o", f"{copy}/", board,
    ])
    filename = "R45_owner_routed-F_Paste.gtp"
    native = GerberFile.open(working_plots / filename)
    fab = GerberFile.open(copy / filename)
    released = GerberFile.open(reference_plots / filename)
    a, b, c = (box_records(layer) for layer in (native, fab, released))
    additions = []
    remaining = c - a
    for item in released.objects:
        bounds = object_bounds(item)
        if remaining[bounds]:
            additions.append({"shape": bounds[0], "bounds_mm": bounds[2:],
                              "references": list(item.attrs.get(".C", ()))})
            remaining[bounds] -= 1
    issues = []
    if digest != "ef8826c17ba2fbf4ac6cf968224caffff3be8cae7cb71cf452275879e9ce447b":
        issues.append("Fabrication overlay board hash differs from the D29 release.")
    if b != c or a - c or len(additions) != 2 or any(
        item["shape"] != "Flash" or item["references"] != ["L8001"] for item in additions
    ):
        issues.append("Top stencil difference exceeds the two documented L8001 openings.")
    return {"fabrication_board_sha256": digest, "fab_bounds_match_release": b == c,
            "released_additions": additions, "working_only": sum((a - c).values()), "issues": issues}


def drill_records(stack):
    result = Counter()
    for layer in stack.drill_layers:
        text = layer.original_path.read_text(encoding="utf-8-sig")
        designation = re.search(r"TF\.FileFunction,(Plated|NonPlated|MixedPlating),", text)
        if not designation:
            raise ValueError(f"Missing drill plating metadata in {layer.original_path.name}")
        plating = designation[1]
        if plating == "MixedPlating":
            # The carrier files use a combined export. Each tool explicitly declares plating.
            declarations = re.findall(r"TA\.AperFunction,(Plated|NonPlated),[^\r\n]*\r?\nT[0-9]+C", text)
            tool_count = len(re.findall(r"^T[0-9]+C", text, re.MULTILINE))
            if len(declarations) != tool_count or set(declarations) != {"Plated"}:
                raise ValueError(f"Unsupported mixed-plating drill tools in {layer.original_path.name}")
            plating = "Plated"
        for item in layer.objects:
            if not isinstance(item, Flash):
                raise ValueError("Routed drill feature requires explicit verification.")
            plated = plating == "Plated"
            diameter = item.aperture.unit.convert_to(MM, item.aperture.diameter)
            x, y = (item.unit.convert_to(MM, coordinate) for coordinate in (item.x, item.y))
            result[(plated, round(diameter, 4), round(x, 4), round(y, 4))] += 1
    return result


def shifted_holes(drills, offset):
    return Counter({(plated, d, round(x + offset, 4), y): count
                    for (plated, d, x, y), count in drills.items()})


def outline_geometry(outline):
    edges = []
    adjacent = defaultdict(list)
    for item in outline.objects:
        if not isinstance(item, (Line, Arc)):
            raise ValueError(f"Unexpected panel edge primitive {type(item).__name__}")
        points = [(round(item.unit.convert_to(MM, x), 4), round(item.unit.convert_to(MM, y), 4))
                  for x, y in ((item.x1, item.y1), (item.x2, item.y2))]
        a, b = points
        adjacent[a].append(b)
        adjacent[b].append(a)
        center = None
        if isinstance(item, Arc):
            center = a[0] + item.unit.convert_to(MM, item.cx), a[1] + item.unit.convert_to(MM, item.cy)
        edges.append((a, b, center, isinstance(item, Arc) and item.clockwise))
    if not adjacent or any(len(neighbors) != 2 for neighbors in adjacent.values()):
        raise ValueError("Panel outline has open ends or branches.")
    unseen = set(adjacent)
    contours = 0
    while unseen:
        contours += 1
        visit = [next(iter(unseen))]
        while visit:
            point = visit.pop()
            if point in unseen:
                unseen.remove(point)
                visit.extend(adjacent[point])
    (x0, y0), (x1, y1) = outline.bounding_box(MM)
    # The reported panel dimensions are the centerlines, rather than plotted edge stroke.
    widths = {round(item.aperture.unit.convert_to(MM, item.aperture.diameter), 6) for item in outline.objects}
    if len(widths) != 1:
        raise ValueError("Expected a uniform panel outline stroke width.")
    width = widths.pop()
    return contours, (round(x1 - x0 - width, 4), round(y1 - y0 - width, 4)), edges


def distance_to_edge(point, edge):
    a, b, center, clockwise = edge
    if center is None:
        dx, dy = b[0] - a[0], b[1] - a[1]
        if (length_squared := dx * dx + dy * dy) == 0:
            return math.dist(point, a)
        projection = ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / length_squared
        fraction = min(1, max(0, projection))
        return math.dist(point, (a[0] + fraction * dx, a[1] + fraction * dy))
    def angle(p):
        return math.atan2(p[1] - center[1], p[0] - center[0])
    start, end = (angle(b), angle(a)) if clockwise else (angle(a), angle(b))
    if a == b or (angle(point) - start) % math.tau <= (end - start) % math.tau:
        return abs(math.dist(point, center) - math.dist(a, center))
    return min(math.dist(point, a), math.dist(point, b))


def panel_geometry(run, name, panel_archive, dirs, offsets, panel_dir):
    expected = PANEL_DATA[name]
    stack = LayerStack.open(panel_dir)
    reference_stacks = [LayerStack.open(directory) for directory in dirs]
    expected_keys = set().union(*(ref.graphic_layers for ref in reference_stacks))
    issues = []
    if set(stack.graphic_layers) != expected_keys:
        issues.append("Panel graphic layers differ from the union of constituent plots.")
    if sum(key[1] == "copper" for key in stack.graphic_layers) != expected["copper_layers"]:
        issues.append("Panel copper layer count differs from the release record.")
    contours, dimensions, edges = outline_geometry(stack.outline)
    if contours != expected["contours"] or dimensions != expected["size"]:
        issues.append("Panel outline dimensions or contour count differ from the release record.")
    panel_holes = drill_records(stack)
    source_holes = sum((shifted_holes(drill_records(ref), offset)
                        for ref, offset in zip(reference_stacks, offsets, strict=True)), Counter())
    extra = panel_holes - source_holes
    if source_holes - panel_holes:
        issues.append("Panel is missing constituent drill hits.")
    extras = list(extra.elements())
    plated_count = sum(count for (plated, *_), count in panel_holes.items() if plated)
    if plated_count != expected["plated"] or sum(panel_holes.values()) - plated_count != expected["nonplated"]:
        issues.append("Panel PTH or NPTH count differs from the release record.")
    correct_bites = len(extras) == expected["bite_count"] and all(
        not plated and diameter == 0.5 for plated, diameter, _, _ in extras)
    clearance = None
    if correct_bites:
        clearance = min(min(distance_to_edge((x, y), edge) for edge in edges) - diameter / 2
                        for _, diameter, x, y in extras)
    if clearance is None or clearance < expected["clearance"] - 0.001:
        issues.append("Mouse-bite drill count, size, plating or outline clearance differs from the release.")
    arguments = ["python3", RELEASE_TOOLS / "verify_panel.py", panel_archive, dirs[0],
                 dirs[1], str(offsets[1]), "0"]
    if run.command(f"{name}-translated-plots", arguments, expected=(0, 1)):
        issues.append("Translated layer object or drill comparison failed.")
    return {"dimensions_mm": dimensions, "contours": contours, "layers": sorted(stack.graphic_layers),
            "plated_drills": plated_count, "nonplated_drills": sum(panel_holes.values()) - plated_count,
            "mouse_bite_drills": len(extras), "min_mouse_bite_edge_mm": round(clearance, 4) if clearance is not None else None,
            "issues": issues}


def placement_tables(bom_file, cpl_file, offset=0, ref_offset=0):
    def designator(reference):
        if ref_offset:
            match = re.fullmatch(r"([A-Z]+)([0-9]+)", reference)
            if match is None:
                raise ValueError(f"Unexpected designator {reference}")
            return f"{match[1]}{int(match[2]) + ref_offset}"
        return reference

    bom = {}
    with bom_file.open(newline="", encoding="utf-8-sig") as source:
        for row in csv.DictReader(source):
            for part in row["Designator"].split(","):
                ref = designator(part.strip())
                code = row.get("JLCPCB Part #", row.get("LCSC Part #"))
                if ref in bom or not code or not re.fullmatch(r"C[0-9]+", code.strip()):
                    raise ValueError(f"Duplicate reference or invalid LCSC code on {ref} in {bom_file.name}")
                bom[ref] = (code.strip(), row["Footprint"].strip())
    cpl = {}
    with cpl_file.open(newline="", encoding="utf-8-sig") as source:
        for row in csv.DictReader(source):
            ref = designator(row["Designator"].strip())
            if ref in cpl:
                raise ValueError(f"Duplicate placement on {ref} in {cpl_file.name}")
            cpl[ref] = (Decimal(row["Mid X"].removesuffix("mm")) + Decimal(str(offset)),
                        Decimal(row["Mid Y"].removesuffix("mm")), row["Layer"],
                        Decimal(row["Rotation"]) % 360)
    return bom, cpl


def panel_placements(run, name, panels, candidates, boards, scratch, results):
    panel_bom, panel_cpl = placement_tables(panels / f"PANEL_{name}_BOM.csv",
                                            panels / f"PANEL_{name}_CPL.csv")
    if name == "P1":
        sources = [(candidates["main"] / "R45_BOM.csv", candidates["main"] / "R45_CPL.csv", 0, 0),
                   (candidates["half"] / "half_BOM.csv", candidates["half"] / "half_CPL.csv", 33.85, 20000)]
    else:
        sources = [(CARRIER_ROOT / f"carrier_{label}_gerbers_JLC/carrier_{label}_BOM_JLC.csv",
                    CARRIER_ROOT / f"carrier_{label}_gerbers_JLC/carrier_{label}_CPL_JLC.csv",
                    offset, ref_offset) for label, offset, ref_offset in (("A", 0, 0), ("B", 19.5, 100))]
    bom_a, cpl_a = placement_tables(*sources[0])
    bom_b, cpl_b = placement_tables(*sources[1])
    issues = []
    if set(panel_bom) != set(panel_cpl) or len(panel_cpl) != PANEL_DATA[name]["placement_count"]:
        issues.append("Panel BOM and CPL membership or placement count differs.")
    if set(bom_a) & set(bom_b) or set(cpl_a) & set(cpl_b):
        issues.append("Translated designators collide in the panel.")
    expected_bom = bom_a | bom_b
    expected_cpl = cpl_a | cpl_b
    bom_diff = {}
    footprint_notes = {}
    for ref in sorted(panel_bom.keys() | expected_bom.keys()):
        actual, original = panel_bom.get(ref), expected_bom.get(ref)
        if actual is None or original is None or actual[0] != original[0]:
            bom_diff[ref] = {"panel": actual, "constituent": original}
        elif actual[1] != original[1]:
            footprint_notes[ref] = {"panel": actual[1], "constituent": original[1], "lcsc": actual[0]}
    cpl_diff = sorted(ref for ref in panel_cpl.keys() | expected_cpl.keys() if panel_cpl.get(ref) != expected_cpl.get(ref))
    if bom_diff:
        issues.append("Panel part assignments differ from constituent BOMs.")
    if cpl_diff:
        issues.append("Panel placements differ from the translated constituent CPLs.")
    if name == "P1":
        local = scratch / "placement-audit"
        local.mkdir()
        for filename, source in {
            "PANEL_P1_BOM.csv": panels / "PANEL_P1_BOM.csv",
            "PANEL_P1_CPL.csv": panels / "PANEL_P1_CPL.csv",
            "rules.json": ROTATION_RULES,
            "main.kicad_pcb": boards["main"],
            "half.kicad_pcb": boards["half"],
        }.items():
            (local / filename).symlink_to(source)
        run.command("P1-native-placements", ["python3", P1_AUDIT], cwd=local)
        if "NO ISSUES" not in (results / "P1-native-placements.log").read_text().splitlines():
            issues.append("P1 placements differ from native footprints or recorded LCSC rotation rules.")
        shutil.copyfile(local / "P1_placement_table.csv", results / "P1-placement-audit.csv")
    return {"bom_references": len(panel_bom), "cpl_references": len(panel_cpl),
            "top": sum(row[2] == "Top" for row in panel_cpl.values()),
            "bottom": sum(row[2] == "Bottom" for row in panel_cpl.values()),
            "bom_part_number_differences": bom_diff, "bom_footprint_text_differences": footprint_notes,
            "cpl_differences": cpl_diff, "issues": issues}


def check_fabrication(run, scratch, boards, plots, candidates, release, results):
    panels = release / "ORDER-PANELS-D99-20261119"
    fab = scratch / "release-plots"
    fab.mkdir()
    constituent = {
        "main": extract_plots(candidates["main"] / "R45_gerbers_JLC.zip", fab / "main"),
        "half": extract_plots(candidates["half"] / "half_gerber_drill.zip", fab / "half"),
    }
    for name in ("main", "half"):
        run.check(f"{name}-regenerated-vs-fab", lambda: plot_comparison(plots[name], constituent[name]))
    run.check("main-fab-stencil-overlay", lambda: stencil_overlay(
        run, plots["main"], constituent["main"], candidates["main"], scratch))
    for name, dirs, offsets in (
        ("P1", list(constituent.values()), (0, 33.85)),
        ("P2", [CARRIER_ROOT / f"carrier_{label}_gerbers_JLC/carrier_{label}_gerbers_JLC_unpacked"
                for label in ("A", "B")], (0, 19.5)),
    ):
        def verify_panel():
            archive = fab / f"PANEL_{name}_gerbers_JLC.zip"
            shutil.copyfile(panels / archive.name, archive)
            return panel_geometry(run, name, archive, dirs, offsets, extract_plots(archive, fab / name))
        run.check(f"{name}-panel-geometry", verify_panel)
        run.check(f"{name}-bom-cpl", lambda: panel_placements(
            run, name, panels, candidates, boards, scratch, results))
