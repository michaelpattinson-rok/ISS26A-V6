"""Measure overhead clearance for the four top face FDS1010 amplifier areas in the Fusion mesh."""
import json
from pathlib import Path
import runpy


FIT = Path(__file__).resolve().parents[1] / "Mechanical" / "Fit"


def clip_polygon(points, axis, edge, sign):
    """Clip a 3D polygon to a vertical plane while preserving its vertex heights."""
    result = []
    for a, b in zip(points, points[1:] + points[:1]):
        da = sign * (a[axis] - edge)
        db = sign * (b[axis] - edge)
        if (da >= 0) != (db >= 0):
            t = da / (da - db)
            result.append(tuple(old + t * (new - old) for old, new in zip(a, b)))
        if db >= 0:
            result.append(b)
    return result


def overhead(mesh, bounds):
    nearest = (float("inf"), "")
    for body in mesh:
        if body["name"] == "Motherboard" or body["group"] == "ink":
            continue
        xyz = body["xyz"]
        vertices = list(zip(xyz[::3], xyz[1::3], xyz[2::3]))
        indices = iter(body["tri"])
        for triangle in zip(indices, indices, indices):
            polygon = [vertices[i] for i in triangle]
            if all(point[2] < 0 for point in polygon):
                continue
            for axis, edge, sign in bounds:
                polygon = clip_polygon(polygon, axis, edge, sign)
                if not polygon:
                    break
            if polygon and max(p[2] for p in polygon) >= 0:
                nearest = min(nearest, (max(0, min(p[2] for p in polygon)), body["name"]))
    return nearest


def main():
    dimensions = runpy.run_path(str(FIT / "Source" / "dimensions.py"))
    mesh = json.loads((FIT / ".work" / "mesh.json").read_text())
    for station, center, side, _ in dimensions["STATIONS"]:
        landing_x, y, direction = dimensions["lower_landing"](center, side)
        # Start beyond the solder pads and fan toward this detector's ceramic seat.
        x1, x2 = sorted((landing_x - direction * 1.5, landing_x - direction * 10.5))
        bounds = ((0, x1, 1), (0, x2, -1), (1, y - 4, 1), (1, y + 4, -1))
        height, limiting_body = overhead(mesh, bounds)
        if height < 1.8 or not limiting_body:
            raise ValueError(f"Station {station}: inspect the 9 × 8 × 1.8 mm top face reserve, clearance {height}")
        print(f"Lower station {station}: {height:.2f} mm to {limiting_body} over its 9 × 8 mm reserve.")


if __name__ == "__main__":
    main()
