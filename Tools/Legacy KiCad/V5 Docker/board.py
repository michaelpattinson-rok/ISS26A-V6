"""Read native geometry and verify the two mezzanine connector interfaces."""

from collections import Counter
import csv
import math
from pathlib import Path
import re

import pcbnew


MM = 1_000_000
GUARD = re.compile(r"GUARDB?_SRVO_[1357](?:_[0-9]+)?")
MODEL_PREFIX = "${KICAD10_3DMODEL_DIR}/"
MODELS_DIR = Path("/usr/share/kicad/3dmodels")


def board_inventory(path, project, results):
    board = pcbnew.LoadBoard(str(path))
    outline = pcbnew.SHAPE_POLY_SET()
    closed = board.GetBoardPolygonOutlines(outline, False)
    bounds = board.GetBoardEdgesBoundingBox()
    dimensions = [round(value / MM, 6) for value in (bounds.GetWidth(), bounds.GetHeight())]
    thickness = round(board.GetDesignSettings().GetBoardThickness() / MM, 6)
    tracks = list(board.GetTracks())
    vias = [item for item in tracks if isinstance(item, pcbnew.PCB_VIA)]
    routes = [item for item in tracks if not isinstance(item, pcbnew.PCB_VIA)]
    footprints = list(board.GetFootprints())
    pads = [pad for footprint in footprints for pad in footprint.Pads()]
    zones = [zone for zone in board.Zones() if not zone.GetIsRuleArea()]
    guards = []
    for zone in zones:
        if not GUARD.fullmatch(zone.GetZoneName()):
            continue
        layer = zone.GetFirstLayer()
        filled = zone.GetFilledPolysList(layer)
        guards.append({"zone": zone.GetZoneName(), "net": zone.GetNetname(),
                       "layer": board.GetLayerName(layer), "polygons": filled.OutlineCount(),
                       "area_mm2": round(filled.Area() / MM**2, 4)})

    models = {}
    for footprint in footprints:
        for model in footprint.Models():
            filename = model.m_Filename
            models.setdefault(filename, []).append(footprint.GetReference())
    missing_models = {
        name: sorted(references) for name, references in models.items()
        if not (MODELS_DIR / name.removeprefix(MODEL_PREFIX)).is_file()
        or not name.startswith(MODEL_PREFIX)
    }

    references = Counter(fp.GetReference() for fp in footprints)
    issues = []
    if not closed or outline.OutlineCount() != 1 or min(dimensions) <= 0:
        issues.append("Expected a single closed board outline.")
    if board.GetCopperLayerCount() != 6:
        issues.append("Expected six copper layers.")
    if any(count > 1 for count in references.values()):
        issues.append("Duplicate footprint references.")
    if missing_models:
        issues.append("Some referenced 3D models could not be resolved.")
    report = {
        "outline_closed": closed, "outline_count": outline.OutlineCount(),
        "outline_dimensions_mm": dimensions, "stackup_thickness_mm": thickness,
        "copper_layers": board.GetCopperLayerCount(),
        "footprints": len(footprints), "dnp_footprints": sorted(
            fp.GetReference() for fp in footprints if fp.IsDNP()),
        "duplicate_footprint_references": [ref for ref, count in references.items() if count > 1],
        "pads": len(pads), "tracks": len(routes), "vias": len(vias),
        "route_width_min_mm": min(item.GetWidth() for item in routes) / MM,
        "via_drill_diameters_mm": dict(Counter(via.GetDrillValue() / MM for via in vias)),
        "plated_pad_holes": sum(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in pads),
        "nonplated_pad_holes": sum(p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH for p in pads),
        "zones": len(zones), "filled_zones": sum(zone.IsFilled() for zone in zones),
        "guard_zones": sorted(guards, key=lambda guard: guard["zone"]),
        "distinct_model_paths": len(models), "missing_models": missing_models,
        "issues": issues,
    }
    with (results / f"{project}-footprints.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(("ref", "value", "footprint", "side", "x_mm", "y_mm", "angle_deg", "dnp"))
        for footprint in sorted(footprints, key=lambda item: item.GetReference()):
            position = footprint.GetPosition()
            writer.writerow((footprint.GetReference(), footprint.GetValue(),
                             footprint.GetFPID().GetLibItemName(), "back" if footprint.IsFlipped() else "front",
                             position.x / MM, position.y / MM, footprint.GetOrientationDegrees(),
                             footprint.IsDNP()))
    return report


def connector_pads(board, reference):
    footprint = board.FindFootprintByReference(reference)
    if footprint is None:
        raise ValueError(f"No footprint with reference {reference}")
    origin = footprint.GetPosition()
    pads = {}
    for pad in footprint.Pads():
        number = pad.GetNumber()
        if number.isdecimal():
            if number in pads:
                raise ValueError(f"Duplicate pad {reference}.{number}")
            offset = pad.GetPosition() - origin
            pads[number] = (offset.x / MM, offset.y / MM, pad.GetNetname())
    if set(pads) != {str(number) for number in range(1, 41)}:
        raise ValueError(f"Expected pads 1 through 40 on {reference}")
    return pads


def check_interfaces(boards, release, results):
    main, half = (pcbnew.LoadBoard(str(boards[name])) for name in ("main", "half"))
    half_contacts = connector_pads(half, "J7001")
    expected_path = release / "ORDER-READINESS-20261119-data/df40-mate-netmap.csv"
    with expected_path.open(newline="", encoding="utf-8-sig") as source:
        rows = list(csv.DictReader(source))
    expected = {(row["connector"], row["half_pad(plug, KiCad number)"]): row for row in rows}
    if len(expected) != 80 or len(expected) != len(rows):
        raise ValueError("Expected 80 unique rows in the released connector map.")

    issues = []
    intentional_nc = []
    output_rows = []
    for connector in ("J7001", "J7002"):
        main_contacts = connector_pads(main, connector)
        paired = set()
        for number, (x, y, half_net) in sorted(half_contacts.items(), key=lambda item: int(item[0])):
            # Reflect the mezzanine across X as specified in the release mating record.
            def distance(pad):
                return math.hypot(pad[0] + x, pad[1] - y)

            main_number = min(main_contacts, key=lambda key: distance(main_contacts[key]))
            main_net = main_contacts[main_number][2]
            gap = distance(main_contacts[main_number])
            row = expected[connector, number]
            if (main_number != row["main_pad(receptacle, KiCad number)"]
                    or half_net != row["half_net"] or main_net != row["main_net"]
                    or not math.isclose(gap, float(row["mirror_distance_mm"]), abs_tol=0.001)):
                issues.append(f"{connector} mezzanine pad {number} differs from the release map.")
            if connector == "J7001" and number == "29" and main_number == "35" and half_net == "DRDY_N":
                intentional_nc.append(f"{connector} half {number} {half_net} to main {main_number} {main_net}")
            paired.add(main_number)
            output_rows.append((connector, number, half_net, main_number, main_net, round(gap, 6)))
        if len(paired) != 40:
            issues.append(f"{connector} mating is not a one-to-one contact map.")

    with (results / "df40-mating.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output)
        writer.writerow(("connector", "half_pad", "half_net", "main_pad", "main_net", "pad_center_offset_mm"))
        writer.writerows(output_rows)
    return {"contacts": len(output_rows), "documented_no_connect": intentional_nc, "issues": issues}
