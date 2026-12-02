"""Run the released P1 placement audit with local script outputs."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
DOCKER = HERE.parents[1]
RELEASE = DOCKER.parent / 'ISS Main/ISS26-v1-Electrical-Mechanical-main 2/Reviews/FDS1010-Uncooled-Return-20261015/Performance-Plan-20261018'
PANELS = RELEASE / "RELEASE-R45-20261112/ORDER-PANELS-D99-20261119"
INPUTS = {
    "PANEL_P1_BOM.csv": PANELS / "PANEL_P1_BOM.csv",
    "PANEL_P1_CPL.csv": PANELS / "PANEL_P1_CPL.csv",
    "rules.json": RELEASE / "FAB-PACKAGE-20261112/tools/jlc_rot_by_lcsc.json",
    "main.kicad_pcb": RELEASE / "CLAUDE-ROUTE-20261110/codex-r45-20261111/nL3-d37-s7/R45_owner_routed.kicad_pcb",
    "half.kicad_pcb": RELEASE / "HALF-RECOVERY-20261117/half_BASE/m9/half_freeze5c.kicad_pcb",
}


def main():
    missing = [str(path) for path in INPUTS.values() if not path.is_file()]
    if missing:
        raise SystemExit("Missing release inputs:\n" + "\n".join(missing))
    runtime = DOCKER / "Runtime/Panel Verification"
    runtime.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="p1-audit-", dir=runtime) as scratch:
        run = Path(scratch)
        for name, source in INPUTS.items():
            (run / name).symlink_to(source)
        result = subprocess.run(
            [sys.executable, "-B", str(HERE / "check_p1.py")],
            cwd=run, capture_output=True, text=True, check=True,
        )
        print(result.stdout, end="")
        if "NO ISSUES" not in result.stdout.splitlines():
            raise SystemExit("The P1 audit reported findings.")
        output = runtime / "P1-Placement-Recomputed.csv"
        shutil.copyfile(run / "P1_placement_table.csv", output)
        print(output)


if __name__ == "__main__":
    main()
