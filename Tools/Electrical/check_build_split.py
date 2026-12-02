"""Check a completed ee check snapshot and write the assembly register to stdout."""
import argparse
import csv
import json
import sys
from pathlib import Path


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def register(run, board, layer, excluded):
    snapshot = run / "checkpoint"
    files = snapshot / board
    geometry = json.loads((run / board / "geometry.json").read_text())["parts"]
    assignments = {}

    def add(ref, owner, part):
        if ref in assignments or ref not in geometry:
            raise ValueError(f"{board} {ref} is duplicated or missing from the native PCB")
        assignments[ref] = owner, part

    for line in rows(files / "Factory BOM.csv"):
        for ref in line["Designator"].split(","):
            add(ref.strip(), "JLCPCB", line["Comment"])
    cpl = rows(files / "Factory CPL.csv")
    placed = {entry["Designator"] for entry in cpl}
    if len(placed) != len(cpl) or placed != set(assignments):
        raise ValueError(f"{board} factory BOM and CPL disagree")
    face = {"Top": "front", "Bottom": "back"}[layer]
    for entry in cpl:
        ref = entry["Designator"]
        if entry["Layer"].casefold() != layer.casefold() or geometry[ref]["side"] != face:
            raise ValueError(f"{board} {ref} factory face disagrees with the build")
    for line in rows(snapshot / "Hand BOM.csv"):
        if line["Board"] != board or line["References"] == "Removable card":
            continue
        refs = [ref.strip() for ref in line["References"].split(",")]
        if len(refs) != int(line["Quantity per instrument"]):
            raise ValueError(f"{board} hand BOM quantity disagrees for {refs}")
        for ref in refs:
            add(ref, "Team", line["Manufacturer part"])
    if set(geometry) - set(assignments) != excluded:
        raise ValueError(f"{board} unassigned native footprints differ from the mounts and seam")
    if board == "Motherboard" and assignments.get("J4") != ("JLCPCB", "0472192001"):
        raise ValueError("Motherboard J4 must be the factory fitted Molex socket")
    return [(board, ref, *assignments[ref], geometry[ref]["side"]) for ref in sorted(assignments)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="completed ee check directory")
    run = parser.parse_args().run
    records = register(run, "Motherboard", "Top", {"J2", *(f"H{i}" for i in range(1, 9))})
    records += register(run, "Daughterboard", "Bottom", {"J1", *(f"M{i}" for i in range(1, 5))})
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["Board", "Reference", "Installed by", "Manufacturer part", "Native footprint face"])
    writer.writerows(records)
