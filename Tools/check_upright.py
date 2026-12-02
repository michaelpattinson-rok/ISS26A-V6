"""Check every physical pin in an exported daughterboard KiCad XML netlist."""

import argparse
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree


def check(netlist):
    tree = ElementTree.parse(netlist)
    parts = {c.get("ref"): c for c in tree.findall("./components/comp")}
    actual = {}
    for net in tree.findall("./nets/net"):
        pins = frozenset((node.get("ref"), int(node.get("pin"))) for node in net.findall("node"))
        name = net.get("name").lstrip("/")
        actual[pins] = {"Near FDS100 inputs/K12": "K12",
                        "Far FDS100 inputs/K34": "K34"}.get(name, name)

    expected = defaultdict(set)
    fitted = {"TH1": "NTCS0805E3103FMT"}
    for pin in range(2, 19, 2):
        expected["GND"].add(("J1", pin))
    for pin, name in [(9, "AVDD"), (11, "BIAS"), (13, "VMID"), (15, "TEMP_UP"), (17, "CAL")]:
        expected[name].add(("J1", pin))
    expected["TEMP_UP"].add(("TH1", 1))
    expected["GND"].add(("TH1", 2))

    for station in range(1, 5):
        detector = f"D{station}1"
        amp = f"U{station}1"
        group = 100 * station
        rf, ro = [f"R{group + i}" for i in (3, 4)]
        cf, ct, cd = [f"C{group + i}" for i in (3, 4, 5)]
        out = f"OUT{station}A"
        pin = 2 * station - 1
        expected[out].update(((ro, 2), ("J1", pin)))
        expected["CAL"].add((ct, 1))
        expected["AVDD"].update(((amp, 5), (cd, 1)))
        expected["VMID"].add((amp, 3))
        expected["GND"].update(((cd, 2), (amp, 2), (detector, 2)))
        # Internal nets are identified by complete pin sets. Their names are free to change.
        expected[out + ":input"].update(((detector, 1), (amp, 4), (rf, 1), (cf, 1), (ct, 2)))
        expected[out + ":output"].update(((amp, 1), (rf, 2), (cf, 2), (ro, 1)))
        fitted.update({
            detector: "FDS100", amp: "OPA365AIDBVR",
            rf: "CRCW080520M0JPEAHR", ro: "RC0805FR-0733RL",
            cf: "C0805C229C5GACTU", ct: "C0805C229C5GACTU", cd: "CC0805KRX7R9BB104",
        })
        if parts[detector].findtext("footprint") != f"SensorLandings:FDS100_Path{station}":
            raise ValueError(f"{detector}: wrong lead group or station legend")

    for first in (1, 3):
        last = first + 1
        rb, cb = f"R{first}01", f"C{first}01"
        cathodes = f"K{first}{last}"
        expected[cathodes].update(((f"D{first}1", 3), (f"D{last}1", 3), (rb, 2), (cb, 1)))
        expected["BIAS"].add((rb, 1))
        expected["GND"].add((cb, 2))
        fitted.update({rb: "RC0805FR-0710KL", cb: "GRM219R71E105KA88D"})

    if set(parts) != set(fitted) | {"J1"}:
        raise ValueError("Component references differ from the four upper charge channels and solder interface")
    front_hand = set("C203 C204 C205 C301 C403 C404 C405 R101 R203 R403 R404 TH1 U21 U41".split())
    for ref, mpn in fitted.items():
        fields = {f.get("name"): f.text for f in parts[ref].findall("./fields/field")}
        assembly = "Hand" if mpn == "FDS100" or ref in front_hand else "JLCPCB"
        if fields.get("MPN") != mpn or fields.get("Assembly") != assembly:
            raise ValueError(f"{ref}: expected {assembly} assembly of {mpn}")
    if len(actual) != len(expected):
        raise ValueError(f"Expected {len(expected)} electrical nets, found {len(actual)}")
    for name, pins in expected.items():
        found = actual.get(frozenset(pins))
        if found is None or (":" not in name and name != found):
            raise ValueError(f"{name}: net or connectivity differs; expected {sorted(pins)}")
    print(f"Upright: {len(actual)} nets, {sum(map(len, expected.values()))} pins, "
          f"{len(fitted) - 4} electronic parts, four FDS100 detectors and 18 solder lands verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("netlist", type=Path)
    check(parser.parse_args().netlist)
