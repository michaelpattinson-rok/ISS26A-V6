# V6 electrical workspace

Run the launcher from the V6 root. It prints the absolute run directory. Open its `index.html` in a browser. Every command reads production and works on a new private checkpoint. The [accepted review](../../Verification/Electrical/Baseline/index.html) is available offline.

```sh
./Tools/Electrical/ee bootstrap
./Tools/Electrical/ee doctor
./Tools/Electrical/ee review
./Tools/Electrical/ee render --board Motherboard --region ADC-reference
./Tools/Electrical/ee render --board Motherboard --region D11
./Tools/Electrical/ee render --board Daughterboard --region net=OUT1A
./Tools/Electrical/ee render --board Motherboard --region box=174,89,181,97
./Tools/Electrical/ee open --board Daughterboard --editor pcbnew
./Tools/Electrical/ee open --board Motherboard --editor eeschema
```

| Command | Result |
|---|---|
| `inventory` | Native netlist, qualified pin groups, footprint and pad coordinates, four layer stack, attached and missing model paths, source and dependency hashes |
| `baseline` | Inventory, both schematics and boards, region views, native ERC, DRC and schematic parity |
| `render` | SVG drawings, printable schematic PDF, PNG previews, front and underside assembly, four copper layers, three native 3D views. Use a board and a reference, net or box to select another region. |
| `check` | Native checks, connectivity, analog topology, CAM reconstruction and injected faults, assembly marks, joint and historical fit screens |
| `simulate` | Standalone RC and AC decks, joined receiver transient and operating points, analytical noise, detector and supply sweeps, signed waveform and all 128 conversion phases |
| `simulate --extended` | Power and SD transients, paired overload witnesses, rail and lead pickup, joined midpoint noise and an injected feedback fault. [Inputs and outputs](regression/README.md) |
| `bom` | Searchable offline parts and net table for each board, saved factory BOM and placements copied to the draft folder |
| `fabricate` | Draft Gerber, drill, assembly BOM and CPL in each board's folder. Use `check` to compare the saved order archives independently before release. |
| `demo` | Two annotation and two legend edits on private boards, byte identical no-op, before/after views, geometry, pin equivalence and deliberate copper opens |
| `compare --before DIR --after DIR` | Both directories must contain the two board folders. Replots both revisions at identical settings and reports added/removed pin groups, changed footprints, retained/resolved/new findings and visual deltas. |
| `review` | Baseline, assembly and draft exports, computational checks, simulation and an offline review gallery |

### Publish a navigable schematic PDF

Run `ee render` for the board and set `run` to its printed directory. Use the matching sheet in that checkpoint. Repeat for Daughterboard so its four output links reach the named motherboard destinations. Keep both project folder names when sharing the drawings. Use a Python interpreter with pypdf and ReportLab for the following command.

```sh
board=Motherboard
python3 Tools/Electrical/schematic_navigation.py \
  "$run/checkpoint/$board/$board.kicad_sch" "$run/$board/schematic.pdf" \
  "$run/checkpoint/$board/Schematic.pdf"
```

In the PDF, select S1 in the index, follow its shaper to the U6 input pins and use Index to return. Recheck the other stations when the schematic layout changes.

### Safe daily edits

1. Run `baseline`. Open both the full view and the applicable crop. Identify the board, sheet, reference and pad. For example, motherboard D11 is a lower detector. Daughterboard D11 is an upper detector. Motherboard J1 contact 17 is KEY. Daughterboard J1 and motherboard J2 contact 17 carry CAL.
2. Run `open --board Motherboard --editor eeschema` or `open --board Daughterboard --editor pcbnew`. Use `--before PATH/TO/RUN/checkpoint` to start from a saved Electrical copy. Save and close that editor before scripted comparison. To verify or simulate a saved edit, pass its checkpoint to `check --before PATH/TO/RUN/checkpoint` or `review --before PATH/TO/RUN/checkpoint`. These commands stage all dependencies from that checkpoint. The PID, version, exact document and private configuration path are recorded. Prefer native editors for general changes. The scripted demonstration accepts only one uniquely matched literal at its expected hash.
3. Compare both checkpoints. Read the ERC, DRC, parity and qualified connection differences. Compare like views at the same zoom, including the physical underside and both sides of a joint. Rerun the analog case for receiver or supply changes. The raw board files are authoritative for geometry. The footprint summary and raster difference are complementary screens.
4. Record the change, checks, visual evidence and outstanding physical tests. Compare live source hashes to the original checkpoint before applying an approved edit. The launcher writes to its checkpoint. Its advisory lock coordinates cooperating writers. Leave active locks and open documents in place.

Use readable left to right signal flow. Align repeated stations to the grid, keep junctions clear and label power domains, values, tolerances, injection assumptions and page revisions where they aid the reader. Treat hierarchy and instance changes as electrical edits. Verify sheet paths, pins, fields and stable identities. Review board text at actual size, including station, polarity, pin 1, access points, assembly boundaries, solder mask and supplier stroke limits. Protect summing nodes, feedback, decoupling and return paths when choosing text positions. Review both signed lead identities from the intended viewing face.

### Sources and limits

Open the matching project, schematic and board filenames under Motherboard or Daughterboard. Each schematic has one sheet. Both projects include local libraries and symbol and footprint tables. The upright adds a project design rule file.

The [initial source manifest](../../Verification/Electrical/setup-source-hashes.json) predates Git history. It records the BOMs, both factory artwork archives and two earlier PCB copies with a `2` suffix. Use the [current factory review](../../Verification/Factory%20review/README.md) for the V6 build. The [handbook](../../Everything.md) describes the earlier V5 R45 hardware and the separate Devboard E.1 bench recordings.

KiCad SVG and 3D views read the saved fills. Draft Gerbers explicitly request an in-memory fill check. The existing project validator independently refills a disposable copy. CAM reconstructs the released Gerbers and checks them against native plots. The standalone copper layer views use editor coordinates. Only the combined underside views are mirrored. PNG backgrounds distinguish the pad and legend colors. SVGs are zoomable in a browser. Model availability is listed per part in geometry.json. Unmodeled detector bodies, packages and the absent cassette limit native 3D inspection.

The fit scripts here use an earlier mesh. Use the [Rev 3 fit record](../../Mechanical/Rev%203/Fit%20record.md) for current dimensions and check clearances on the first physical assembly.

### Installation and tool selection

The launcher keeps configuration, documents, caches, temporary files, builds and runs under `.tools/electrical`. Each editor gets a separate configuration copy. macOS manages trust checks, disk image mounting, Launch Services, process accounting and filesystem metadata. Keep the checkout available on disk. After reboot, run `bootstrap` to remount the pinned image before offline use. The recorded build uses Apple build tools and the CPython 3.14 interpreter listed by `doctor`.

| Tool | Choice and provenance |
|---|---|
| KiCad 10.0.8 universal | Official complete disk image, local read-only mount. Bootstrap checks the pinned SHA256, strict signature and Gatekeeper assessment. Loose copies on this iCloud volume gained Finder metadata. Stock libraries come from the signed bundle, custom libraries from the staged project. KiCad is GPL licensed; its libraries have their own licenses. [Official macOS download](https://www.kicad.org/download/macos/) · [CLI reference](https://docs.kicad.org/10.0/en/cli/cli.html) |
| uv 0.13.5 and Python 3.14.10 | Local Apple Silicon uv, pinned binary digest. Locked wheel hashes and URLs in uv.lock. This Mac already provides the base interpreter. The virtual environment and dependency caches are local. uv is MIT or Apache 2.0. [uv releases](https://github.com/astral-sh/uv/releases/tag/0.13.5) · [settings](https://docs.astral.sh/uv/reference/environment/) |
| ngspice 46 | Standalone local native batch build. Official distribution source via the MacPorts distfile mirror, SHA256 verified before building. Build paths containing spaces need a quote fix in the generated Darwin libtool. Numerical decks use the batch executable. Joined transient verification uses KiCad's supplied shared ngspice. Modified BSD with exceptions in the source archive's COPYING. [ngspice](https://ngspice.sourceforge.io/) · [source archive](https://distfiles.macports.org/ngspice/ngspice-46.tar.gz) |
| Python packages | NumPy handles arrays and phase filtering. Gerbonara parses artwork, resvg rasterizes CAM and board SVG, pypdfium2 renders the native schematic PDF, Pillow compares pixels. Licenses and exact installed package versions are recorded with the verification evidence. |
| Editing and optional tools | General editing uses the two native editors. The KiCad 10 IPC API requires a running PCB Editor and lacks schematic editing and plotting. The read-only geometry adapter uses the matching signed bundle's pcbnew interpreter. Native plotting, the local parts table and bounded token edits cover this workflow without another editing MCP, server, SPICE wrapper or schematic round trip. [IPC capabilities](https://dev-docs.kicad.org/en/apis-and-binding/ipc-api/for-addon-developers/) · [Python bindings](https://gitlab.com/kicad/code/kicad-python) |
| Existing Konnect | The original repository was archived November 2, 2026. The wider ISS workspace keeps an Orchis v0.15.0 beta binary under its own license, configuration and check launcher in `Docker/Konnect EDA`. Its executable SHA256 is 2f334d566dcac5b73adda9d98f19a581927238578765b9015766d2fe9df40243. V6 uses its own launcher. [Public archive](https://github.com/mixelpixx/Konnect) |

Each run records commands, source and dependency hashes, exit status, logs, results and model limits. Missing tools block the checks that use them. Keep selected evidence in Verification/Electrical. Ordinary runs and working copies can be cleared after closing their editors.

The local recovery file `Verification/Archive/Electrical development.tar.gz` preserves the November and December scripts, checkpoints, logs and authoring inputs. Its member names are relative to `.tools/electrical`. Extract it into an empty directory for inspection. Identical archived files may share a hard link, so make an independent copy before editing one.
