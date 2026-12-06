# V6 electrical improvement review

November 30, 2026 · Electrical · First article decision

**Keep the present board layout for first article testing.** The two native projects agree with the fabrication files and station map. A 0.5 fC lower pulse is scientifically interesting but has a predicted known arrival signal to noise ratio below one. A quite different risk is already reproducible in software: a torn host record can hide the intact record immediately following it. Neither issue is resolved by exchanging components or increasing the SPI clock.

| Order | Next action | Decision it enables |
|---|---|---|
| 1 | Measure one assembled, dark station with randomized, independently tagged pulses into each actual detector landing. Compare zero lag and delayed coincidences while writing to the card. | Set a measured lower singles threshold and quantify signed lower estimates at upper trigger times. [Bench procedure](Station%201%20bench.md) |
| 2 | Have Main harden the desktop recovery oracle and define run metadata, independent conversion counts and live time before evaluating flight firmware. | Distinguish a material effect from a swapped channel, lost interval, biased selection or decoder error. [Recording and attribution](Findings.md#2-recording-and-material-attribution) |
| 3 | Run actual MicroLab capture during simultaneous provider logging and waveform writes. Separate writer stalls from rail transients and test both together. | Establish a sustainable conversion rate, startup behavior and a safe card load on the allocated host supply. [Timing](Findings.md#3-microlab-acquisition) · [Power](Findings.md#4-startup-and-card-power) |
| 4 | Rehearse the Rev 3 station 4 anode and both seam toes on sacrificial hardware. Obtain the supplier's exact parts allocation, marked panel, via process and assembly rotations. | Decide whether any copper change is justified and whether to release the first articles. [Build decision](Findings.md#6-assembly-and-fabrication) |
| 5 | Add separate presentation and component change gates to the harness. Include both converter pins in each ADC crop and carry the source fingerprint into indexed views. | Prevent a future “passed” comparison from approving a tenfold feedback change. [Two reproduced gaps](Findings.md#7-review-tools-and-drawing-clarity) · [Visual index](Views/index.html) |

### Scope and revision

The input was the resolved V6 workspace. Three independent read only reviews covered analog and science, power and acquisition, and layout and build. Electrical reconciled their claims against the native exports, fresh simulation or the identified prior and supplier evidence. Native sheets are Motherboard/Motherboard.kicad_sch and Daughterboard/Daughterboard.kicad_sch, one editable signal flow sheet each, with their same named PCBs and project settings. There is no Git repository at this path or its parents, so Git revision and dirty state are unavailable. SHA-256 identifies this review. All 59 tracked production inputs matched the snapshot at close. Local KiCad 10.0.8, ngspice 46 standalone, Python 3.14.10 and uv 0.13.5 ran on arm64 macOS 27.2.1. The supplementary joined noise probe used KiCad's shared ngspice library. Exact inputs, binary hashes, executable paths, parameters and logs are retained. [Source hashes](Evidence/Native/sources.json) · [Additional evidence hashes and closing comparison](Evidence/source-verification.json) · [Run manifest](Evidence/Native/report.json) · [Doctor](Evidence/Doctor/environment.json)

| Evidence | What governs this review |
|---|---|
| V6 electrical | Four layers per board, 221 motherboard factory placements over 44 order lines and 29 upright factory placements over 8 lines. Older 218 placement and fully hand populated upright descriptions predate the factory changes. Four upper and four lower detector landings remain hand fitted. [Native verification](Evidence/Native/electrical.log) |
| Rev 3 cassette | Current fit record identifies Fusion version 5, 12 M1.4 × 5 mm PCB screws, 20 separate M2.5 × 6 mm mechanical screws, and two wired frames per tower. The older fit checks still run against their own referenced fixtures. Rev 1/2 fit instructions, older Blender images and the older version 4 changelog entry cannot qualify Rev 3. [Current fit and station table](../../../Mechanical/Rev%203/Fit%20record.md) |
| Host | Use the released provider core evidence for 48 MHz peripheral clock and nominal 8 MHz ADC SCLK. The often quoted 8.333 MHz case requires a different clock configuration. Firmware/replay.py and the provider example are available. The V6 deployed acquisition binary, its link map, live registers and device traces were unavailable. [Provider timing evidence](../../Engineering%20studies/05%20ADC%20and%20MicroLab%20timing.md) |
| Predecessors | V5 R45 mainboard/mezzanine and V4 acquisition studies inform the history. Devboard E.1 UNO captures are physical evidence for that detector, board, readout and saved sample prefix. None establishes V6 noise, temperature leakage or a V6 threshold. No new predecessor hardware tests formed part of this pass. [Handbook history](../../../Everything.md#earlier-designs-and-recordings) |

### What was checked

Fresh ERC, DRC, schematic parity, fill checks on copies, CAM connectivity, physical markings and placement comparison passed on both boards. Reconstructed artwork covered 164 motherboard nets and 680 terminals, plus 20 upright nets and 100 terminals. All 26 archived artwork files and 250 placements matched. Both sheets, both faces of both boards, all eight copper layers, front and underside assembly, six native 3D views and all 54 front/underside critical region views were reviewed. The visual package includes native full resolution images, four annotated service locations and two schematic note proposals rendered from edited copies. Numerical results, fault results and equipment still needed are identified separately. [Run summary](Evidence/Native/report.md) · [Artwork checks](Evidence/Native/CAM.log) · [Visual index](Views/index.html) · [Visual coverage and hashes](Evidence/visual-coverage.json) · [Note equivalence](Evidence/Presentation/fields-and-nets.json)

### Release sequence

1. **Software now.** Main can fix and regression test recovery, define the immutable run manifest and counter semantics. Electrical can improve the component comparison and crop checks separately from any native design change.
2. **Procurement and rehearsal in parallel.** Request the flagged allocations, panel drawing, selected via treatment and inspection agreement. Rehearse the original seam and the longer coupon toe, and dry fit station 4 using the actual iron and supported lead.
3. **First article.** With acceptable supplier and fixture evidence, proceed to limited assembly, current limited bring up, individual landing identification and the dark station test. Keep the present 3 MΩ return, local feedback, plane structure and production seam for that comparison.
4. **Conditional changes.** Consider a reference or bias alteration only if measured covariance or headroom accounts for a material sensitivity loss. Rework a footprint or lead guide only after a failed physical trial identifies which clearance matters. Main and Mechanical own acceptance assumptions, cassette changes and shared interfaces. Full production and a 30 day scientific performance claim require target power, timing, usable storage and repeatable station data.

### Reproduce

Run from V6. The first two commands print their timestamped run directories. Supply a new output directory to each supplemental study and use the reviewed run's checkpoint for experiments.

```sh
./Tools/Electrical/ee doctor
./Tools/Electrical/ee review
review='Verification/Electrical/Improvement review'
py=.tools/electrical/venv/bin/python
"$py" -B "$review/reproduce.py" .tools/electrical/runs/review-studies-new
"$py" -B "$review/stability.py" .tools/electrical/runs/review-studies-new/stability.csv
"$py" -B "$review/probes.py" "$run" .tools/electrical/runs/review-studies-new/probes.json
"$py" -B "$review/experiments.py" "$run/checkpoint" .tools/electrical/runs/review-experiments-new
./Tools/Electrical/ee compare --before "$run/checkpoint" --after .tools/electrical/runs/review-experiments-new/presentation
./Tools/Electrical/ee compare --before "$run/checkpoint" --after .tools/electrical/runs/review-experiments-new/fault
```

Set `run` to the directory printed by `ee review` before running the probes. The selected native results and sources for this review are in [Evidence](Evidence/) and the [offline views](Views/index.html). [Ranked engineering findings](Findings.md) · [First station test](Station%201%20bench.md)
