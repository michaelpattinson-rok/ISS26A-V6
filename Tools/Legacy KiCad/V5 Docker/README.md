# R45 V5 Docker verification

This verifier reads Neev Shah’s released s7 mainboard, corrected m9d101 OPA835 mezzanine, and D99 P1 and P2 fabrication packages. It reads the v4.21 firmware pin definitions for the mainboard interface check. All input mounts are read only. KiCad runs on temporary copies with networking disabled.

## Run

From the ISS workspace, load the included Linux ARM64 image and start the verifier.

```sh
cd "Docker/R45 V5 Verification"
shasum -a 256 -c image-sha256.txt
docker image load -i kicad-10.0.8-linux-arm64.tar
./run.sh run
```

The archive includes KiCad 10.0.8, its stock footprints, symbols and 3D model libraries, the KiCad Python bindings, and Gerbonara 1.5.0. The image contains the tools. The runner and board sources are mounted when it runs. Use `./run.sh build` to rebuild the image from the pinned Debian base and package versions. The rebuild contacts the Docker, Debian and PyPI registries.

The archive occupies about 1.1 GB. Each container is limited to 1,664 MiB and KiCad uses two workers. The mainboard refill runs in a fresh container after the other checks. Use `./run.sh run --skip-main-refill` to use the mainboard’s saved copper while keeping the other checks.

Each invocation creates a separate directory under `Runs`. Open `summary.json` for check status, then the individual rule reports, audit CSVs, render images and command logs. Exit 0 means all checks completed without an error or tracked finding. Exit 1 means completed checks found issues. Exit 2 means at least one check failed to execute or produce valid evidence. Raw KiCad warnings appear in the reports even when an individual check passes.

## Coverage

- Saved and recalculated copper DRC with schematic parity, schematic ERC, release hashes and before/after hashes of the source projects.
- Native outline and stackup checks, routing and hole inventories, rear guard polygon counts, and 3D model path resolution.
- Both 40 contact DF40 mappings and the v4.21 MCU pin assignments and input dividers.
- Schematic netlist and BOM, IPC-D-356, Gerber, Excellon, bare board STEP and four populated board views. Generated fabrication files are used for comparison and then discarded.
- D99 panel layer counts, translated graphic object bounds, drill coordinates and plating, closed outlines, mouse bite edge clearances, BOM part numbers, CPL positions and rotations. The P1 audit also compares the CPL directly to the native PCB footprints and the release rotation table.
- D29 top stencil comparison against the manufacturing board and released L8001 openings.

The verifier covers electronic design data and released fabrication files. Physical connector engagement, the actual assembly, analog performance, leakage, EMC and bench calibration require hardware or a separate engineering analysis.

[KiCad 10 CLI reference](https://docs.kicad.org/10.0/en/cli/cli.html) · [Debian KiCad packages](https://packages.debian.org/forky/kicad) · [Gerbonara 1.5.0](https://pypi.org/project/gerbonara/1.5.0/)

[November 26 review](../../PCB%27s/V5/Verification/R45%20V5%20Docker%20Review%202026-11-26.md)
