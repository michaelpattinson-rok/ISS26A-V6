"""Export the pinned R45 artwork and geometry using the installed KiCad CLI."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "_work"
SOURCE = (
    Path("/Volumes/External4TB/ISS Archived/Workspace Archive 2026-11-24")
    / "Archive/Main/V5-Original/Agents/Engineering Evidence/Repository Link Recovery 2026-11-18/November 12 Claude snapshot/Reviews/FDS1010-Uncooled-Return-20261015/Performance-Plan-20261018/CLAUDE-ROUTE-20261110/codex-r45-20261111/cc-v03-shinb/R45_owner_routed.kicad_pcb"
)
BOARD_SHA = "c3f3244f37a51f68d25a6892b23d4b715318c4f4122785474438231fd8a5e577"
CLI = Path("/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli")
MODELS = CLI.parents[1] / "SharedSupport/3dmodels"
MODES = {
    "substrate": ["--no-components", "--cut-vias-in-body"],
    "packages": ["--no-board-body", "--no-dnp"],
    "artwork": None,
    "legend": None,
}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def export(mode):
    with tempfile.TemporaryDirectory(prefix=f"kicad-{mode}-", dir=WORK) as temporary:
        runtime = Path(temporary)
        staged = runtime / SOURCE.name
        for suffix in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
            item = SOURCE.with_suffix(suffix)
            shutil.copyfile(item, runtime / item.name)
        if sha(staged) != BOARD_SHA:
            raise ValueError("Staged board checksum mismatch")

        env = os.environ.copy()
        for key, folder in (("TMPDIR", "tmp"), ("TMP", "tmp"), ("TEMP", "tmp"),
                            ("XDG_CONFIG_HOME", "config"), ("XDG_CACHE_HOME", "cache"),
                            ("XDG_DATA_HOME", "data"), ("KICAD_CONFIG_HOME", "kicad")):
            path = runtime / folder
            path.mkdir(exist_ok=True)
            env[key] = str(path)
        command = [str(CLI), "pcb", "export"]
        if mode in {"artwork", "legend"}:
            output = WORK / mode
            output.mkdir(exist_ok=True)
            layers = "Edge.Cuts,F.Mask,B.Mask,F.Cu,B.Cu"
            command.append("svg")
            if mode == "legend":
                layers = "F.SilkS,B.SilkS"
                command.append("--subtract-soldermask")
            command += ["--mode-multi", "--fit-page-to-board", "--exclude-drawing-sheet",
                        "--drill-shape-opt", "0", "--layers", layers,
                        "-o", str(output), str(staged)]
        else:
            output = WORK / f"{mode}.glb"
            partial = runtime / output.name
            command += ["glb", "-D", f"KICAD10_3DMODEL_DIR={MODELS}", "--min-distance", "0.001mm",
                        "--user-origin", "120.4x193.54mm", "-o", str(partial), *MODES[mode], str(staged)]

        with (WORK / f"{mode}.log").open("w") as log:
            subprocess.run(command, env=env, cwd=runtime, stdout=log, stderr=subprocess.STDOUT, check=True)
        if mode not in {"artwork", "legend"}:
            with partial.open("rb") as stream:
                if stream.read(4) != b"glTF":
                    raise ValueError(f"Invalid GLB from {mode}")
            partial.replace(output)
        elif any(not (output / f"{staged.stem}-{layer.replace('.', '_')}.svg").is_file()
                 for layer in layers.replace("SilkS", "Silkscreen").split(",")):
            raise ValueError("Missing independent artwork plots")
        print(f"Exported {mode}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modes", nargs="*")
    args = parser.parse_args()
    modes = list(dict.fromkeys(args.modes or MODES))
    if any(mode not in MODES for mode in modes):
        parser.error(f"Choose from {', '.join(MODES)}")
    if sha(SOURCE) != BOARD_SHA:
        raise ValueError("Source does not match the owner handoff")
    WORK.mkdir(exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(export, modes))
