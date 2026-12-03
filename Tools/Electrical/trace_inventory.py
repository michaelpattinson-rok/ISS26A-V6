"""Export each native routed item in board coordinates for field extraction."""
import csv
from pathlib import Path
import sys

import pcbnew

ROOT = Path(__file__).resolve().parents[2]


def inventory():
    for name in ("Motherboard", "Daughterboard"):
        board = pcbnew.LoadBoard(str(ROOT / name / (name + ".kicad_pcb")))
        for item in sorted(board.GetTracks(), key=lambda t: t.m_Uuid.AsString()):
            kind = item.GetClass()
            if kind not in ("PCB_TRACK", "PCB_VIA"):
                raise ValueError(f"Add explicit geometry support for {kind}")
            start, end = item.GetStart(), item.GetEnd()
            via = kind == "PCB_VIA"
            layers = [item.TopLayer(), item.BottomLayer()] if via else [item.GetLayer()]
            width = item.GetWidth(layers[0]) if via else item.GetWidth()
            yield [name, item.m_Uuid.AsString(), item.GetNetname(), kind,
                   "/".join(board.GetLayerName(layer) for layer in layers),
                   *(pcbnew.ToMM(n) for n in (start.x, start.y, end.x, end.y, width)),
                   pcbnew.ToMM(item.GetDrillValue()) if via else ""]


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["Board", "UUID", "Net", "Kind", "Layer or span", "Start X mm", "Start Y mm",
                     "End X mm", "End Y mm", "Width or diameter mm", "Drill mm"])
    writer.writerows(inventory())
