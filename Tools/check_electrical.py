"""Check the board interfaces and reproduce the assembly lists from native KiCad netlists."""
import argparse
import csv
from collections import Counter, defaultdict
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

PROJECT = Path(__file__).resolve().parents[1]
BOARDS = ("Motherboard", "Daughterboard")
MAC_CLI = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
HOST = ["GP1", "GP0", "GP3", "GP2", "GP5", "GP4", "GP7", "GP6", "GP9", "GP8",
        "GP11", "GP10", "GP13", "GP12", "GP15", "GP14", None, "GND", None, None,
        None, None, "GP26", "GP27", "GP28", "GP29", "HOST_3V3", "HOST_3V3",
        "GND", "HOST_3V3", "GND", "HOST_12V", "HOST_12V", "HOST_12V"]
UPRIGHT = ["OUT1A", "OUT2A", "OUT3A", "OUT4A", "AVDD", "BIAS", "VMID", "TEMP_UP", "CAL"]
# Physical underside pin legends, in connector contact order.
HOST_PURPOSE = (
    "DBG GP1", "DBG GP0", "ADC DIN", "ADC CLK", "ADC CS", "ADC DOUT", "ADC RST/SYNC",
    "ADC DRDY", "CAL", "ACQ EN", "SD MOSI", "SD CLK", "SD CS", "SD MISO", "AVDD OK",
    "SD EN", "KEY", "GND", "RSV SWDIO", "RSV USB-", "RSV SWCLK", "RSV USB+",
    "TEMP NEAR", "TEMP FAR", "TEMP UP", "GP29 SPARE", "3V3", "3V3", "GND", "3V3",
    "GND", "12V", "12V", "12V",
)
CARD_PURPOSE = ("DAT2 PU", "CS", "MOSI", "3V3", "CLK", "GND", "MISO", "DAT1 PU")
FACTORY_SIDES = {"Motherboard": {"top": 223}, "Daughterboard": {"bottom": 15}}
HAND_SITES = {"Motherboard": set("D11 D12 D13 D14 J1 U41".split()),
              "Daughterboard": set("D11 D21 D31 D41 C203 C204 C205 C301 C403 C404 C405 R101 R203 R403 R404 TH1 U21 U41".split())}
GLOBAL_SOURCE = "Exact MPN global sourcing"
FEEDBACK_REFS = {"R103", "R303"}


def run_kicad(board, work, cli, env):
    # Keep editor preferences and sidecar files out of both live hardware projects.
    src = PROJECT / board
    copy = work / board
    shutil.copytree(src, copy, ignore=shutil.ignore_patterns(".*", "*.kicad_prl", "*-backups"))
    sch = copy / (board + ".kicad_sch")
    report = work / (board + ".rpt")
    subprocess.run([cli,"sch","erc","--exit-code-violations","-o",report,sch], env=env, check=True)
    xml = work / (board + ".xml")
    subprocess.run([cli,"sch","export","netlist","--format","kicadxml","-o",xml,sch], env=env, check=True)
    return xml


def pin_map(tree):
    pins = {}
    for net in tree.findall("./nets/net"):
        name = net.get("name").lstrip("/")
        for node in net.findall("node"):
            key = (node.get("ref"), node.get("pin"))
            if key in pins:
                raise ValueError(f"Duplicate net assignment for {key}")
            pins[key] = name
    return pins


def verify_connectors(trees):
    mother, daughter = [pin_map(tree) for tree in trees]
    for pin, expected in enumerate(HOST, 1):
        name = mother["J1", str(pin)]
        if expected is None:
            if not name.startswith("unconnected-") or list(mother.values()).count(name) != 1:
                raise ValueError(f"Reserved or key contact J1.{pin} joined to {name}")
        elif name != expected:
            raise ValueError(f"Host J1.{pin}: expected {expected}, found {name}")
    seam_pins = {str(n) for n in range(1, 2 * len(UPRIGHT) + 1)}
    for pinout, ref in ((mother, "J2"), (daughter, "J1")):
        if {pin for part, pin in pinout if part == ref} != seam_pins:
            raise ValueError(f"{ref} must have exactly {len(seam_pins)} seam contacts")
    for index, name in enumerate(UPRIGHT):
        for pin, expected in ((index*2+1,name),(index*2+2,"GND")):
            ends = (mother["J2",str(pin)], daughter["J1",str(pin)])
            if ends != (expected,expected):
                raise ValueError(f"Seam contact {pin}: {ends}, expected {expected}")
    for j,gpio in enumerate(("GP26","GP27","GP28")):
        node=mother[f"R{510+j}","2"]
        expected=[((f"R{510+j}","1"),"HOST_3V3"), ((f"R{520+j}","1"),node),
                  ((f"R{520+j}","2"),gpio),((f"C{510+j}","1"),gpio),((f"C{510+j}","2"),"GND")]
        if j < 2:
            expected.extend([((f"RT{j+1}","1"),node),((f"RT{j+1}","2"),"GND")])
        elif node != "TEMP_UP":
            raise ValueError("Remote temperature divider does not reach the upright")
        for key, net in expected:
            if mother[key] != net:
                raise ValueError(f"Temperature divider pin {key}: expected {net}")
    print("Verified all 34 host contacts, all 18 solder joints and three temperature dividers.")


def verify_detector_assembly(trees):
    """Every optical path has a local first stage on the board that receives its leads."""
    for board, tree, detector in zip(BOARDS, trees, ("FDS1010", "FDS100")):
        parts = tree.findall("./components/comp")
        groups = {}
        for part in parts:
            fields = {f.get("name"): f.text for f in part.findall("./fields/field")}
            groups.setdefault(fields.get("MPN"), []).append(fields.get("Assembly"))
        for family in ("FDS100", "FDS1010"):
            expected = ["Hand"] * 4 if family == detector else []
            if groups.get(family, []) != expected:
                raise ValueError(f"{board}: incorrect board or hand assembly for {family}")
        expected_amps = ["JLCPCB"] * 4 if board == "Motherboard" else ["Hand"] * 2 + ["JLCPCB"] * 2
        if sorted(groups.get("OPA365AIDBVR", [])) != expected_amps:
            raise ValueError(f"{board}: verify all four first stage amplifiers")


def verify_power(tree):
    pins = pin_map(tree)
    def check(ref, expected):
        for pin, net in expected.items():
            actual = pins[(ref, str(pin))]
            if actual != net and actual not in ("Power/" + net, "Interfaces/" + net):
                raise ValueError(f"{ref}.{pin} is {actual}, expected {net}")

    check("U40",{8:"FUSED_12V",9:"FUSED_12V",10:"UV_SET",12:"OV_SET",14:"SHDN_N",15:"RTN",
                 17:"GND",19:"ILIM_SET",20:"SLEW",23:"PROTECTED",24:"PROTECTED",25:"RTN"})
    check("U41",{1:"LED_A",2:"LED_K",3:"RTN",4:"SHDN_N"})
    check("U42",{1:"BOOT",2:"GND",3:"BUCK_FB",4:"PROTECTED",5:"PROTECTED",6:"SW"})
    for ref,out,en in [(43,"AVDD","V5"),(44,"SD_3V3","SD_LDO_EN")]:
        check(f"U{ref}",{1:out,2:out,3:f"FB{ref}",4:"GND",5:en,6:f"NR{ref}",7:"V5",8:"V5",9:"GND"})
    for ref,rail,en,side_a,side_b in [
        ("U45","AVDD","GP15",["GP2","GP3","GP5","GP4"],["CLK_DRIVE","DIN_DRIVE","ADC_CS_N","ADC_DOUT"]),
        ("U46","AVDD","GP15",["GP7","GP9","GP14","GP6"],["ADC_RESET_N","CAL_CTL","SD_ENABLE","ADC_DRDY_N"]),
        ("U47","SD_3V3","GP14",["GP10","GP11","GP13","SD_RX"],["SD_CLK_DR","SD_CMD_DR","SD_CS_DR","CARD_DAT0"])]:
        check(ref, {1:"HOST_3V3",7:"GND",8:en,14:rail,**dict(zip([2,3,4,5],side_a)),**dict(zip([13,12,11,10],side_b))})
    check("U48",{1:"GP15",2:"GND",3:"GP8",5:"AVDD",6:"HOST_3V3"})
    check("J4",{1:"CARD_DAT2",2:"CARD_CS",3:"CARD_CMD",4:"SD_3V3",5:"CARD_CLK",6:"GND",7:"CARD_DAT0",8:"CARD_DAT1","SH":"GND"})
    for ref,pair in {"F1":("HOST_12V","FUSED_12V"),"L1":("SW","V5"),"D40":("PROTECTED","GND"),
                     "R420":("CLK_DRIVE","ADC_SCLK"),"R421":("DIN_DRIVE","ADC_DIN"),
                     "R430":("SD_CLK_DR","CARD_CLK"),"R431":("SD_CMD_DR","CARD_CMD"),
                     "R432":("SD_CS_DR","CARD_CS"),"R433":("SD_RX","GP12")}.items():
        check(ref, {1:pair[0],2:pair[1]})
    for ref,gate,drain in [("Q40","GP8","LED_K"),("Q41","SD_ENABLE","SD_INHIBIT"),("Q42","SD_INHIBIT","SD_LDO_EN")]:
        check(ref, {1:gate,2:"GND",3:drain})
    print("Verified protection, regulation, rail monitoring, partial power interfaces and SD socket pin maps.")


def verify_host_footprint(tree):
    directory = PROJECT / "Motherboard"
    parts = tree.findall("./components/comp")
    for part in parts:
        family, name = part.findtext("footprint").split(":",1)
        if family != "MotherboardV6":
            continue
        fp = (directory / (family + ".pretty") / (name + ".kicad_mod")).read_text()
        if part.get("ref") == "J4":
            apertures = re.findall(r'\(pad "([^"]+)" smd [^()]+\s+\(at [^)]*\)\s+\(size [^)]*\)\s+\(layers "F.Cu" "F.Paste" "F.Mask"\)', fp)
            if Counter(apertures) != Counter([str(n) for n in range(1, 9)] + ["SH"] * 4):
                raise ValueError("Expected eight contact apertures and four shell apertures on J4")
        elif part.get("ref") == "L1":
            pads = re.findall(r"""\(pad "([12])" smd [^()]+\s+\(at [^)]*\)\s+\(size [^)]*\)\s+\(layers "F.Cu" "F.Paste" "F.Mask"\)""", fp)
            if sorted(pads) != ["1", "2"]:
                raise ValueError("Expected two top stencil apertures on L1")
        elif "F.Paste" in fp or "B.Paste" in fp:
            raise ValueError(f"Unexpected stencil opening for {part.get('ref')}")
        if part.get("ref") == "J1":
            pads = re.findall(r'\(pad "(\d+)" smd rect\s+\(at ([^ ]+) ([^)]+)\)\s+\(size [^)]+\)\s+\(layers "([BF]).Cu"',fp)
            if len(pads)!=34:
                raise ValueError("Expected 34 surface lands on the host nose")
            for number,x,y,side in pads:
                pin=int(number)
                if float(x)!=2*((pin-1)//2)-16 or float(y)!=-2.25 or side!=("B" if pin%2 else "F"):
                    raise ValueError(f"Unexpected host land geometry for {pin}")
            if '"17 KEY"' not in fp:
                raise ValueError("Missing key identification on the physical footprint")
    print("Verified host landed pin order, contact 17 on the bottom face, and hand footprint stencil exclusions.")

def write_or_check(path, rows, update):
    data = io.StringIO(newline="")
    csv.writer(data,lineterminator="\n").writerows(rows)
    content = data.getvalue()
    if update:
        path.write_text(content)
    elif not path.exists() or path.read_text() != content:
        raise ValueError(f"{path.name} differs from the schematic. Review and run with --write-bom.")


def parts_lists(trees, update):
    hand = defaultdict(list)
    factory_refs = {}
    for board, tree in zip(BOARDS, trees):
        factory = defaultdict(list)
        factory_refs[board] = set()
        hand_refs = set()
        parts = tree.findall("./components/comp")
        def ref_key(part):
            ref = part.get("ref")
            return ref.rstrip("0123456789"), int(re.search(r"\d+$", ref)[0])

        for part in sorted(parts, key=ref_key):
            ref = part.get("ref")
            fields = {f.get("name"): f.text for f in part.findall("./fields/field")}
            assembly, mpn, source = (fields.get(k) for k in ("Assembly", "MPN", "Source"))
            footprint = part.findtext("footprint")
            if assembly == "PCB":
                continue
            if not mpn or not source or not footprint:
                raise ValueError(f"Missing source, MPN or footprint on {board} {ref}")
            if assembly == "Hand":
                hand[(board, mpn, source)].append(ref)
                hand_refs.add(ref)
                continue
            if assembly != "JLCPCB":
                raise ValueError(f"Unexpected assembly assignment on {board} {ref}")
            if source == GLOBAL_SOURCE and board == "Daughterboard" and ref in FEEDBACK_REFS and mpn == "CRCW080520M0JPEAHR":
                source = ""
            elif not re.fullmatch(r"C[0-9]+", source):
                raise ValueError(f"Unverified order code on {board} {ref}: {source}")
            factory[(mpn, footprint, source)].append(ref)
            factory_refs[board].add(ref)

        if hand_refs != HAND_SITES[board] or len(factory_refs[board]) != sum(FACTORY_SIDES[board].values()):
            raise ValueError(f"{board}: verify hand and factory assembly assignments")
        rows = [["Comment", "Designator", "Footprint", "LCSC Part #"]]
        for (mpn, footprint, code), refs in sorted(factory.items()):
            rows.append([mpn, ",".join(refs), footprint, code])
            if not code:
                if set(refs) != FEEDBACK_REFS:
                    raise ValueError(f"{board}: incomplete exact MPN sourcing group")
                print(f"ORDER HOLD: {board} {', '.join(refs)} require exact {mpn} allocation by JLCPCB.")
        write_or_check(PROJECT / board / "Factory BOM.csv", rows, update)
        print(f"{board}: {len(factory_refs[board])} factory placements, {len(factory)} order lines.")

    rows = [["Board", "Manufacturer part", "Source", "References", "Quantity per instrument"]]
    for (board, mpn, source), refs in sorted(hand.items()):
        rows.append([board, mpn, source, ", ".join(refs), len(refs)])
    card = trees[0].find('./components/comp[@ref="J4"]')
    media = card.findtext('./fields/field[@name="Media MPN"]')
    source = card.findtext('./fields/field[@name="Media source"]')
    if (media, source) != ("Amazon Basics 256 GB microSD", "Team stock"):
        raise ValueError("Check J4 media identification against AlreadyHaveParts.txt")
    rows.append(["Motherboard", media, source, "Removable card", 1])
    write_or_check(PROJECT / "Hand BOM.csv", rows, update)
    return factory_refs


def cpl(input_path, output_path, board, refs, update=True, strict=False):
    """Convert a millimetre KiCad position export using one origin for both faces."""
    with input_path.open(newline="") as f:
        reader = csv.DictReader(f)
        required = {"Ref", "PosX", "PosY", "Rot", "Side"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Expected KiCad position CSV with Ref, PosX, PosY, Rot and Side")
        rows = [["Designator", "Mid X", "Mid Y", "Rotation", "Layer"]]
        found = set()
        sides = Counter()
        for record in reader:
            ref, side = record["Ref"], record["Side"]
            if ref not in refs:
                if strict:
                    raise ValueError(f"{board}: unexpected position file reference {ref}")
                continue
            if ref in found or side not in FACTORY_SIDES[board]:
                raise ValueError(f"{board}: duplicated or unexpected placement of {ref} on {side}")
            found.add(ref)
            sides[side] += 1
            rows.append([ref, record["PosX"], record["PosY"], record["Rot"], side.title()])
    if found != refs or dict(sides) != FACTORY_SIDES[board]:
        raise ValueError(f"{board}: check factory placements {sorted(refs - found)} and side totals {dict(sides)}")
    if update:
        write_or_check(output_path, rows, True)
        return
    expected = {ref: (float(x), float(y), float(angle) % 360, side)
                for ref, x, y, angle, side in rows[1:]}
    with output_path.open(newline="") as f:
        saved = csv.DictReader(f)
        if saved.fieldnames != rows[0]:
            raise ValueError(f"Unexpected columns in {output_path.name}")
        seen = set()
        for row in saved:
            ref = row["Designator"]
            placement = (float(row["Mid X"]), float(row["Mid Y"]),
                         float(row["Rotation"]) % 360, row["Layer"])
            if ref in seen or placement != expected.get(ref):
                raise ValueError(f"{output_path.name}: check the placement of {ref} against the board")
            seen.add(ref)
    if seen != refs:
        raise ValueError(f"{output_path.name}: missing {sorted(refs - seen)}")


def verify_silk(work, cli, env, name, pcb):
    plots = work / (name + "_silk")
    layers = ["F.Silkscreen", "B.Silkscreen", "F.Fab", "B.Fab"]
    subprocess.run([cli, "pcb", "export", "svg", "--mode-multi", "--exclude-drawing-sheet",
                    "--layers", ",".join(layers), "-o", plots, pcb], env=env, check=True)

    def legends(layer):
        svg = ElementTree.parse(plots / f"{name}-{layer}.svg")
        return [group.findtext("{*}desc") for group in svg.findall(".//{*}g")
                if group.get("class") == "stroked-text" and group.find(".//{*}path") is not None]

    family = "FDS1010" if name == "Motherboard" else "FDS100"
    stations = {f"{family} {i}" for i in range(1, 5)}
    motherboard = name == "Motherboard"
    # Check what actually plots, including repeated numbers at the two connectors.
    for side, face in (("F", "FRONT"), ("B", "BACK")):
        expected = Counter({"V6 " + name: 1, face: 1})
        expected.update(stations)
        expected.update({"A": 4, "K": 4})
        if not motherboard:
            expected["G"] = 4
        if side == "F":
            expected.update(str(i) for i in range(1, 19))
        if motherboard and side == "F":
            expected.update(str(i) for i in range(2, 35, 2))
            expected.update(("J1", "J2", "J4", "MicroSD", "L1", "U41"))
            expected.update(f"P1.{i}" for i in (1, 4, 6, 7, 9, 11, 13, 15, 16, 17))
        elif motherboard:
            expected.update(f"H{i}" for i in range(1, 9))
            expected.update(("1", "17 KEY", "33", "J1 HOST BACK", "J1 HOST FRONT",
                             "J4 MicroSD SPI", "SH GND", "J2 UPRIGHT"))
            expected.update(f"{i} {purpose}" for i, purpose in enumerate(HOST_PURPOSE, 1))
            expected.update(f"{i} {purpose}" for i, purpose in enumerate(CARD_PURPOSE, 1))
            expected.update(f"{i} {UPRIGHT[i // 2] if i % 2 else 'GND'}" for i in range(1, 19))
            expected.update(f"P1.{i}" for i in (2, 3, 5, 8, 10, 12, 14))
        elif side == "F":
            expected.update(UPRIGHT)
            expected["J1"] = 1
            expected["GND"] = 9
        else:
            expected.update(("P2.1", "P2.2", "AVDD", "GND"))
            expected.update({"Tower": 1, "Bracket": 1})
        actual = Counter(legends(f"{side}_Silkscreen"))
        if actual != expected:
            raise ValueError(f"{name} {side} silk: missing {dict(expected - actual)}, "
                             f"unexpected {dict(actual - expected)}")
    service = set(legends("F_Fab")) | set(legends("B_Fab"))
    if name == "Motherboard":
        names = ["GP1","GP0","GP3","GP2","GP5","GP4","GP7","GP6","GP9","GP8",
                 "GP11","GP10","GP13","GP12","GP15","GP14","KEY","GND","NC",
                 "NC","NC","NC","GP26","GP27","GP28","GP29","3V3","3V3",
                 "GND","3V3","GND","12V","12V","12V"]
        missing = {f"{i} {net}" for i, net in enumerate(names,1)} - service
        if missing:
            raise ValueError(f"Missing MicroLab service pin names: {sorted(missing)}")
    parts = ElementTree.parse(work / (name + ".xml")).findall("./components/comp")
    missing = {p.get("ref") for p in parts} - service
    if missing:
        raise ValueError(f"{name}: references missing from plotted assembly artwork: {sorted(missing)}")


def verify_layout(work, cli, env, jlc_silk):
    failures = []
    for name in BOARDS:
        directory = work / name
        if jlc_silk:
            project = directory / (name + ".kicad_pro")
            settings = json.loads(project.read_text())
            rules = settings["board"]["design_settings"]["rules"]
            for key, minimum in (("min_text_height", 1.0), ("min_text_thickness", 0.15),
                                 ("min_silk_clearance", 0.15)):
                rules[key] = max(rules.get(key, 0), minimum)
            project.write_text(json.dumps(settings))
        pcb = directory / (name + ".kicad_pcb")
        verify_silk(work, cli, env, name, pcb)
        report = work / (name + ".drc.json")
        subprocess.run([cli, "pcb", "drc", "--refill-zones", "--schematic-parity",
                        "--severity-all", "--all-track-errors", "--format", "json",
                        "-o", report, pcb], env=env, check=True)
        data = json.loads(report.read_text())
        counts = {}
        for section in ("violations", "unconnected_items", "schematic_parity"):
            for item in data[section]:
                kind = item.get("type", section)
                counts[kind] = counts.get(kind, 0) + 1
        if counts:
            failures.append(f"{name}: {counts}")
    if failures:
        raise SystemExit("\n".join(failures))


def factory_positions(work, cli, env, refs, update):
    for name in BOARDS:
        raw = work / (name + "_pos.csv")
        pcb = work / name / (name + ".kicad_pcb")
        subprocess.run([cli, "pcb", "export", "pos", "--side", "both", "--units", "mm",
                        "--format", "csv", "--use-drill-file-origin", "-o", raw, pcb],
                       env=env, check=True)
        cpl(raw, PROJECT / name / "Factory CPL.csv", name, refs[name], update, strict=True)
        print(f"{name}: checked {len(refs[name])} positions, rotations and faces.")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-bom",action="store_true")
    parser.add_argument("--write-cpl", action="store_true", help="Regenerate factory positions for both boards")
    parser.add_argument("--layout", action="store_true",
                        help="Check refilled copper, schematic parity and the saved factory positions")
    parser.add_argument("--jlc-silk", action="store_true",
                        help="Include layout checks with JLCPCB text and pad spacing limits on temporary copies")
    parser.add_argument("--cpl",nargs=2,metavar=("KICAD_POS_CSV","JLC_CPL_CSV"),
                        help="Filter a top side, millimetre KiCad position export after layout")
    args=parser.parse_args()
    cli=os.environ.get("KICAD_CLI") or shutil.which("kicad-cli") or str(MAC_CLI)
    with TemporaryDirectory(prefix=".check-",dir=PROJECT/"Tools") as tmp:
        work=Path(tmp)
        env=os.environ.copy()
        # Start with stock libraries on a Mac without modifying the user's KiCad configuration.
        support=MAC_CLI.parents[1]/"SharedSupport"
        if Path(cli).resolve() == MAC_CLI and support.exists():
            major=subprocess.check_output([cli,"version"],text=True).split(".")[0]
            local=work/"config"/(major+".0")
            local.mkdir(parents=True)
            for name in ("fp-lib-table","sym-lib-table"):
                shutil.copyfile(support/"template"/name,local/name)
            env.update(KICAD_CONFIG_HOME=str(work/"config"),XDG_CACHE_HOME=str(work/"cache"))
        xml=[run_kicad(b,work,cli,env) for b in BOARDS]
        trees=[ElementTree.parse(p) for p in xml]
        verify_connectors(trees)
        verify_detector_assembly(trees)
        verify_power(trees[0])
        verify_host_footprint(trees[0])
        for script,path in [("check_analog.py",xml[0]),("check_upright.py",xml[1])]:
            subprocess.run([sys.executable,PROJECT/"Tools"/script,path],check=True)
        refs=parts_lists(trees,args.write_bom)
        if args.cpl:
            cpl(Path(args.cpl[0]), Path(args.cpl[1]), "Motherboard", refs["Motherboard"])
        if args.layout or args.jlc_silk:
            verify_layout(work, cli, env, args.jlc_silk)
        if args.write_cpl or args.layout or args.jlc_silk:
            factory_positions(work, cli, env, refs, args.write_cpl)


if __name__ == "__main__":
    main()
