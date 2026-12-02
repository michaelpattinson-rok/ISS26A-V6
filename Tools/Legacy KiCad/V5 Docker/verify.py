"""Run the R45 verification checks and retain machine-readable evidence."""

import argparse
import csv
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from time import monotonic
import warnings
import xml.etree.ElementTree as ET

from board import board_inventory, check_interfaces
from fabrication import check_fabrication


RESULTS = Path("/results")
RELEASE = Path("/release")
INPUTS = {"main": Path("/input/main"), "half": Path("/input/half")}
FIRMWARE = Path("/firmware")
CANDIDATES = {
    "main": RELEASE / "CANDIDATE-s7-20261118-CPLFIX",
    "half": RELEASE / "CANDIDATE-HALF-m9d101-OPA835-20261119-CPLFIX",
}
PROJECTS = {"main": "R45_owner_routed", "half": "half_freeze5c"}
EXPECTED_BOARD_HASHES = {
    "main": "4135cb43e5b2319d05ca3100904779667a9911d39571f4c04037ffb2f498cf94",
    "half": "58f731b26f7024199d66a402650e257934f79fe8bee159aec29fd76fa78afeb5",
}
FAB_LAYERS = (
    "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,"
    "F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts"
)


def sha256(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


class Verification:
    def __init__(self, previous=None):
        self.checks = previous["checks"] if previous else {}
        self.started = monotonic() - (previous["elapsed_seconds"] if previous else 0)

    def record(self, name, status, **details):
        self.checks[name] = {"status": status, **details}
        write_json(RESULTS / "summary.json", {
            "checks": self.checks, "elapsed_seconds": round(monotonic() - self.started, 2),
        })
        print(f"{status.upper():8} {name}", flush=True)

    def check(self, name, operation):
        with warnings.catch_warnings(record=True) as caught:
            try:
                details = operation()
                status = "findings" if details.get("issues") else "pass"
            except (OSError, ValueError, TypeError, KeyError, RuntimeError,
                    ET.ParseError, subprocess.SubprocessError) as error:
                details, status = {"message": str(error)}, "error"
        if caught:
            warning_log = RESULTS / f"{name}-warnings.log"
            warning_log.write_text("\n".join(str(item.message) for item in caught) + "\n", encoding="utf-8")
            details["parser_warnings"] = len(caught)
        self.record(name, status, **details)
        return details if status != "error" else None

    def command(self, name, args, *, expected=(0,), cwd=None, timeout=300):
        output = RESULTS / f"{name}.log"
        with output.open("w", encoding="utf-8") as log:
            log.write(subprocess.list2cmdline([str(arg) for arg in args]) + "\n\n")
            log.flush()
            result = subprocess.run(args, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                                    timeout=timeout, check=False)
        if result.returncode not in expected:
            raise ValueError(f"Exit {result.returncode}. See {output.name}")
        return result.returncode

    def finish(self):
        statuses = {check["status"] for check in self.checks.values()}
        code = 2 if "error" in statuses else int("findings" in statuses)
        (RESULTS / "completed.txt").write_text(f"{code}\n", encoding="utf-8")
        return code


def design_files(directory):
    return {
        str(path.relative_to(directory)): sha256(path)
        for path in sorted(directory.rglob("*"))
        if path.is_file() and (
            path.name in ("fp-lib-table", "sym-lib-table")
            or path.suffix in (".kicad_pcb", ".kicad_pro", ".kicad_sch", ".kicad_dru",
                               ".kicad_sym", ".kicad_mod")
        )
    }


def stage(project, scratch):
    source = INPUTS[project]
    target = scratch / project
    if any(path.is_symlink() for path in source.rglob("*")):
        raise ValueError(f"Symbolic link found in {source}")
    shutil.copytree(source, target, ignore=shutil.ignore_patterns(".DS_Store", "*.kicad_prl"))
    return target / (PROJECTS[project] + ".kicad_pcb")


def rule_check(run, key, source, *, refill=False):
    name = f"{key}-{'erc' if source.suffix == '.kicad_sch' else 'drc'}"
    report = RESULTS / f"{name}.json"
    schematic = source.suffix == ".kicad_sch"
    command = ["kicad-cli", "sch" if schematic else "pcb", "erc" if schematic else "drc",
               "--format", "json", "--severity-all", "--exit-code-violations"]
    if not schematic:
        command += ["--schematic-parity", "--all-track-errors"]
    if refill:
        command += ["--refill-zones"]
    code = run.command(name, [*command, "-o", report, source], expected=(0, 5),
                       timeout=240 if refill else 120)
    data = json.loads(report.read_text())
    sections = {
        "rules": [item for sheet in data["sheets"] for item in sheet["violations"]],
    } if schematic else {
        "rules": data["violations"],
        "unconnected": data["unconnected_items"],
        "parity": data["schematic_parity"],
    }
    counts = Counter()
    types = {}
    for label, items in sections.items():
        counts.update(item["severity"] for item in items)
        types[label] = dict(Counter(item["type"] for item in items))
    issues = [
        {"section": label, "description": item["description"],
         "items": [entry["description"] for entry in item["items"]]}
        for label, items in sections.items() for item in items
        if item["severity"] == "error" and not item.get("excluded", False)
    ]
    return {"exit_code": code, "counts": dict(counts), "types": types, "issues": issues}


def compare_refill(project):
    def fingerprint(path):
        report = json.loads(path.read_text())
        entries = [
            (section, item)
            for section in ("violations", "unconnected_items", "schematic_parity")
            for item in report[section]
        ]
        profile = Counter((section, item["type"], item["severity"], item.get("excluded", False))
                          for section, item in entries)
        errors = Counter(
            (section, item["type"], item["description"],
             tuple(sorted(detail.get("uuid", "") for detail in item["items"])))
            for section, item in entries if item["severity"] == "error" or section != "violations"
        )
        return profile, errors

    saved = fingerprint(RESULTS / f"{project}-drc.json")
    refill = fingerprint(RESULTS / f"{project}-refill-drc.json")
    changes = [
        {"section": key[0], "type": key[1], "severity": key[2], "excluded": key[3],
         "saved": saved[0][key], "refilled": refill[0][key]}
        for key in sorted(saved[0].keys() | refill[0].keys()) if saved[0][key] != refill[0][key]
    ]
    errors_changed = saved[1] != refill[1]
    return {"profile_changes": changes, "error_or_connectivity_items_changed": errors_changed,
            "issues": ["Refill changed the report profile or error locations."]
            if changes or errors_changed else []}


def validate_export(kind, destination):
    paths = sorted(path for path in destination.rglob("*") if path.is_file()) if destination.is_dir() else [destination]
    if not paths or any(not path.stat().st_size for path in paths):
        raise ValueError(f"Empty {kind} export")
    details = {"files": {path.name: {"bytes": path.stat().st_size, "sha256": sha256(path)}
                         for path in paths}}
    if kind == "netlist":
        data = ET.parse(destination).getroot()
        for tag, singular in (("components", "comp"), ("nets", "net")):
            details[tag] = len(data.findall(f"{tag}/{singular}"))
            if not details[tag]:
                raise ValueError(f"No {tag} in netlist")
    elif kind == "bom":
        with destination.open(newline="", encoding="utf-8-sig") as source:
            details["rows"] = len(list(csv.DictReader(source)))
        if not details["rows"]:
            raise ValueError("Empty BOM")
    elif kind == "step":
        data = destination.read_bytes()
        if not data.startswith(b"ISO-10303-21;") or not data.rstrip().endswith(b"END-ISO-10303-21;"):
            raise ValueError("Incomplete STEP envelope")
        details["manifold_solid_breps"] = data.count(b"MANIFOLD_SOLID_BREP(")
        if not details["manifold_solid_breps"]:
            raise ValueError("No manifold solids in STEP output")
    elif kind == "ipc-d-356":
        lines = destination.read_text().splitlines()
        details["test_feature_records"] = sum(line[:3] in ("317", "327", "367") for line in lines)
        if not details["test_feature_records"] or lines[-1].strip() != "999":
            raise ValueError("Missing IPC test features or end record")
    elif kind in ("top", "bottom"):
        with destination.open("rb") as image:
            header = image.read(24)
        if header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
            raise ValueError("Invalid PNG header")
        details["pixels"] = [int.from_bytes(header[offset:offset + 4], "big") for offset in (16, 20)]
    return details


def exports(run, project, board, location):
    fab = location / "fab"
    fab.mkdir()
    schematic = board.with_suffix(".kicad_sch")
    entries = (
        ("netlist", ["sch", "export", "netlist", "--format", "kicadxml"], location / "netlist.xml", schematic),
        ("bom", ["sch", "export", "bom"], location / "bom.csv", schematic),
        ("ipc-d-356", ["pcb", "export", "ipcd356"], location / "bare-board.d356", board),
        ("gerbers", ["pcb", "export", "gerbers", "--layers", FAB_LAYERS], fab, board),
        ("drill", ["pcb", "export", "drill", "--excellon-separate-th"], fab, board),
        ("step", ["pcb", "export", "step", "--board-only"], location / "board.step", board),
        ("top", ["pcb", "render", "--side", "top", "--width", "1600", "--height", "1400"],
         RESULTS / f"{project}-top.png", board),
        ("bottom", ["pcb", "render", "--side", "bottom", "--width", "1600", "--height", "1400"],
         RESULTS / f"{project}-bottom.png", board),
    )
    for kind, args, destination, source in entries:
        name = f"{project}-{kind}"
        def export():
            before = set(fab.iterdir()) if destination == fab else None
            output = str(destination) + "/" if destination == fab else destination
            run.command(name, ["kicad-cli", *args, "-o", output, source])
            if before is not None:
                paths = sorted(set(fab.iterdir()) - before)
                expected = 13 if kind == "gerbers" else 2
                if kind == "gerbers":
                    paths = [path for path in paths if path.suffix != ".gbrjob"]
                if len(paths) != expected or any(not path.stat().st_size for path in paths):
                    raise ValueError(f"Expected {expected} {kind} files, found {[path.name for path in paths]}")
                marker = b"M02*" if kind == "gerbers" else b"M30"
                if any(not path.read_bytes().rstrip().endswith(marker) for path in paths):
                    raise ValueError(f"Incomplete {kind} file")
                return {"files": {path.name: sha256(path) for path in paths}}
            return validate_export(kind, destination)
        run.check(name, export)
    return fab


def setup_libraries():
    config = Path.home() / ".config/kicad/10.0"
    config.mkdir(parents=True)
    for filename in ("sym-lib-table", "fp-lib-table"):
        shutil.copyfile(Path("/usr/share/kicad/template") / filename, config / filename)
    (config / "kicad_advanced").write_text("MaximumThreads=2\n")


def firmware_pinmap(run, board):
    code = run.command("firmware-pinmap", [
        "python3", FIRMWARE / "tools/check_pinmap.py", board,
    ], expected=(0, 1))
    lines = (RESULTS / "firmware-pinmap.log").read_text().splitlines()
    checks = [line for line in lines if line.startswith(("OK ", "FAIL "))]
    if not checks or not any(line.startswith("pin map: ") for line in lines):
        raise ValueError("Firmware pin map checker exited before reporting a result.")
    return {"checks": len(checks),
            "issues": [line for line in checks if line.startswith("FAIL ")] if code else []}


def main_refill():
    run = Verification(json.loads((RESULTS / "summary.json").read_text()))
    with tempfile.TemporaryDirectory(prefix="r45-refill-") as temp:
        board = stage("main", Path(temp))
        original = json.loads((RESULTS / "input-sha256.json").read_text())["main"]
        if design_files(board.parent) != original:
            run.record("main-refill-drc", "error", message="Mainboard inputs changed since the saved check.")
        else:
            report = run.check("main-refill-drc", lambda: rule_check(
                run, "main-refill", board, refill=True))
            if report is not None and (RESULTS / "main-drc.json").is_file():
                run.check("main-refill-comparison", lambda: compare_refill("main"))
    return run.finish()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main-refill", action="store_true",
                        help="Run the mainboard refill after saved-file verification.")
    args = parser.parse_args()
    setup_libraries()
    if args.main_refill:
        return main_refill()

    run = Verification()
    run.check("toolchain", lambda: {
        "kicad": subprocess.check_output(["kicad-cli", "version"], text=True).strip(),
        "gerbonara": "1.5.0",
        "platform": f"{os.uname().sysname}/{os.uname().machine}",
    })
    inputs = {project: design_files(INPUTS[project]) for project in PROJECTS}
    write_json(RESULTS / "input-sha256.json", inputs)

    with tempfile.TemporaryDirectory(prefix="r45-") as tmp:
        scratch = Path(tmp)
        boards = {}
        plots = {}
        for project, stem in PROJECTS.items():
            board = stage(project, scratch)
            boards[project] = board
            run.check(f"{project}-release-identity", lambda: {
                "sha256": inputs[project][board.name],
                "expected_sha256": EXPECTED_BOARD_HASHES[project],
                "issues": ["PCB differs from the documented release source."]
                if inputs[project][board.name] != EXPECTED_BOARD_HASHES[project] else [],
            })
            run.check(f"{project}-drc", lambda: rule_check(run, project, board))
            run.check(f"{project}-erc", lambda: rule_check(run, project, board.with_suffix(".kicad_sch")))
            run.check(f"{project}-geometry", lambda: board_inventory(board, project, RESULTS))
            location = scratch / f"{stem}-exports"
            location.mkdir()
            plots[project] = exports(run, project, board, location)

        run.check("df40-mating", lambda: check_interfaces(boards, RELEASE, RESULTS))
        run.check("firmware-pinmap", lambda: firmware_pinmap(run, boards["main"]))
        check_fabrication(run, scratch, boards, plots, CANDIDATES, RELEASE, RESULTS)
        report = run.check("half-refill-drc", lambda: rule_check(
            run, "half-refill", boards["half"], refill=True))
        if report is not None:
            run.check("half-refill-comparison", lambda: compare_refill("half"))

    run.check("source-integrity", lambda: {
        "files_hashed": sum(map(len, inputs.values())),
        "issues": [project for project in PROJECTS
                   if inputs[project] != design_files(INPUTS[project])],
    })
    return run.finish()


if __name__ == "__main__":
    raise SystemExit(main())
