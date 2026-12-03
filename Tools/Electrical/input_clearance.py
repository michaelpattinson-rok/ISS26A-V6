"""Report outer layer copper separation at the eight V6 detector inputs.

Run with the project's KiCad Python. Distances include pads, tracks and
flashed vias on the amplifier face. They do not predict coupled charge.
"""
from collections import defaultdict
from pathlib import Path

import pcbnew as pcb


ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "SD": {"GP10", "GP11", "GP12", "GP13", "SD_3V3", "/SD_CLK_DR", "/SD_CMD_DR",
           "/SD_CS_DR", "/SD_RX", "/CARD_CLK", "/CARD_CMD", "/CARD_CS", "/CARD_DAT0",
           "/CARD_DAT1", "/CARD_DAT2"},
    "ADC": {"GP2", "GP3", "GP4", "GP5", "GP6", "GP7", "ADC_CS_N", "ADC_DIN",
            "ADC_DOUT", "ADC_DRDY_N", "ADC_RESET_N", "ADC_SCLK", "/DIN_DRIVE",
            "/CLK_DRIVE", "MCLK"},
    "Buck": {"/SW", "/BOOT"},
    "CAL": {"CAL", "CAL_CTL", "GP9"},
}


def outer_copper(board, layer):
    by_net = defaultdict(list)
    for track in board.GetTracks():
        if not track.IsOnLayer(layer):
            continue
        if isinstance(track, pcb.PCB_VIA) and not track.FlashLayer(layer):
            continue
        by_net[track.GetNetname()].append(track.GetEffectiveShape(layer))
    for footprint in board.GetFootprints():
        for pad in footprint.Pads():
            if pad.IsOnLayer(layer) and pad.FlashLayer(layer):
                by_net[pad.GetNetname()].append(pad.GetEffectiveShape(layer))
    return by_net


def station_rows(board_name):
    board = pcb.LoadBoard(str(ROOT / board_name / (board_name + ".kicad_pcb")))
    copper = {layer: outer_copper(board, layer) for layer in (pcb.F_Cu, pcb.B_Cu)}
    for station in range(1, 5):
        number = station * 10 + 1 if board_name == "Daughterboard" else 10 + station
        diode = board.FindFootprintByReference(f"D{number}")
        amp = board.FindFootprintByReference(f"U{number}")
        layer = amp.GetLayer()
        by_net = copper[layer]
        # The lower input includes both sides of its series coupling capacitor.
        inputs = {diode.FindPadByNumber("1").GetNetname(), amp.FindPadByNumber("4").GetNetname()}
        sensitive = [shape for name in inputs for shape in by_net[name]]
        if not sensitive or not all(by_net[name] for name in inputs):
            raise ValueError(f"{board_name} station {station} is missing input copper")
        cells = []
        for sources in SOURCES.values():
            nearest = min(((a.GetClearance(b), name) for name in sources
                           for b in by_net.get(name, ()) for a in sensitive), default=None)
            cells.append(f"{pcb.ToMM(nearest[0]):.3f} ({nearest[1]})" if nearest else "absent")
        yield [board_name, str(station), board.GetLayerName(layer), *cells]


if __name__ == "__main__":
    print("\t".join(("Board", "Station", "Amplifier face", *SOURCES)))
    for name in ("Motherboard", "Daughterboard"):
        for row in station_rows(name):
            print("\t".join(row))
