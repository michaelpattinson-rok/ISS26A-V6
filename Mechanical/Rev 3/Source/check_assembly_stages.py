"""Check staged clearances in millimetres from the reopened Rev 3 assembly record."""
import json
from math import ceil, cos, hypot, radians, sin, tan
from pathlib import Path


def seam_nut_gap(row, nut_boxes, solder):
    elevation, yaw = map(radians, row["elevation_and_yaw_deg"])
    direction = (cos(elevation) * sin(yaw), -cos(elevation) * cos(yaw), sin(elevation))
    profile = solder["profile_mm"]
    gap = float("inf")
    for (a, ra), (b, rb) in zip(profile, profile[1:]):
        steps = ceil((b - a) / solder["axial_sampling_mm"])
        for i in range(steps):
            start = a + (b - a) * i / steps
            end = a + (b - a) * (i + 1) / steps
            segment = [sorted((p + start * v, p + end * v)) for p, v in zip(row["tip"], direction)]
            radius = max(ra + (rb - ra) * j / steps for j in (i, i + 1))
            # The segment box contains the whole axis interval. Subtracting
            # its largest inflated radius gives a lower bound over the taper.
            for low, high in nut_boxes:
                distance = hypot(*(max(0, lo - y, x - hi)
                                   for (x, y), lo, hi in zip(segment, low, high)))
                gap = min(gap, distance - radius - solder["radial_reserve_mm"])
    return gap


def check_stages(evidence):
    bodies = evidence["opened"]["instrument"]
    negative, positive = (bodies[tower]["bounds_mm"] for tower in ("Tower 1 and 3", "Tower 2 and 4"))
    tower_floor = min(negative[0][2], positive[0][2])
    # These screws and nuts are in place while the shells descend vertically.
    # M3 and M4 fasten the upper restraint after both shells have seated.
    sites = [f"H{i}" for i in range(1, 9)] + ["M1", "M2"]
    board_hardware = [f"M1.4 PCB screws and captive nuts / {site} M1.4 {part}"
                      for site in sites for part in ("x 5 screw", "nut")]
    tower_nuts = [name for name in bodies
                  if name.startswith("M2.5 tower fasteners /") and name.endswith("captive nut")]
    if len(tower_nuts) != 4:
        raise ValueError("Expected four seated tower nuts")
    highest = max(board_hardware + tower_nuts, key=lambda name: bodies[name]["bounds_mm"][1][2])
    shell_gap = tower_floor - bodies[highest]["bounds_mm"][1][2]
    screws = [body["bounds_mm"] for name, body in bodies.items()
              if name.startswith("M2.5 tower fasteners /") and name.endswith("M2.5 x 6")]
    left = [hi[1] for lo, hi in screws if hi[1] < 0]
    right = [lo[1] for lo, hi in screws if lo[1] > 0]
    if len(left) != 2 or len(right) != 2:
        raise ValueError("Expected two screws for each tower")
    opposite_gap = min(min(right) - negative[1][1], positive[0][1] - max(left))

    closures = [bodies[f"{station} {part}"]["bounds_mm"] for station in range(1, 5)
                for part in ("Lower wire cap", "Detector packages and conductors / Lower wire exit tape")]
    bottom = min(a[2] for a, b in closures)
    top = max(b[2] for a, b in closures)
    solder = evidence["soldering"]
    profile = solder["profile_mm"]
    margin = solder["radial_reserve_mm"]
    readings = [row for row in solder["checks"] if "station" in row]
    expected = {(s, j) for s in range(1, 5)
                for j in ("FDS100 A", "FDS100 G", "FDS100 K", "FDS1010 1", "FDS1010 2")}
    if len(readings) != len(expected) or {(r["station"], r["joint"]) for r in readings} != expected:
        raise ValueError("Expected one approach for each of the 20 detector joints")
    gaps = {"FDS100": [], "FDS1010": []}
    for row in readings:
        family = row["joint"].split()[0]
        if family == "FDS100":
            ax, ay = row["slope_degrees_from_vertical"]
            dz = 1 / hypot(1, tan(radians(ax)), tan(radians(ay)))
        else:
            direction = row["direction"]
            dz = direction[2] / hypot(*direction)
        # Each cross section fits inside a sphere of the inflated radius.
        # The Z bounds are linear between successive taper stations.
        z = row["tip"][2]
        if family == "FDS100":
            gap = min(z + t * dz - radius - margin for t, radius in profile) - top
        else:
            gap = bottom - max(z + t * dz + radius + margin for t, radius in profile)
        gaps[family].append(gap)

    seam = [row for row in solder["checks"] if row["joint"].startswith("J2 ")]
    if len(seam) != 18 or {r["joint"] for r in seam} != {f"J2 {pin}" for pin in range(1, 19)}:
        raise ValueError("Expected all 18 open seam approaches")
    frame_nuts = [f"{s} Station fasteners / Frame captive nut" for s in range(1, 5)]
    nut_boxes = [bodies[name]["bounds_mm"] for name in frame_nuts + tower_nuts]
    seam_gap, limiting_joint = min((seam_nut_gap(r, nut_boxes, solder), r["joint"]) for r in seam)

    results = {"Descending shells above lower PCB hardware and tower nuts": shell_gap,
               "Descending shells across from opposite shell screws": opposite_gap,
               f"Open seam iron to preloaded nuts, limiting joint {limiting_joint}": seam_gap,
               "Upper iron above lower caps and tape": min(gaps["FDS100"]),
               "Lower iron below lower caps and tape": min(gaps["FDS1010"])}
    for condition, gap in results.items():
        print(f"{condition}: {gap:.5f} mm")
    if min(results.values()) <= 0:
        raise ValueError("Overlapping bounds require a detailed shape or access check")


if __name__ == "__main__":
    record = Path(__file__).resolve().parents[1] / "Evidence" / "Results.json"
    check_stages(json.loads(record.read_text()))
