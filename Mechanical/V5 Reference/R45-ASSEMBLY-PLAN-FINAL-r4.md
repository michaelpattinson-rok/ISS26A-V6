# R45 build and assembly plan, r4 (lane M1, 19 Nov 2026)

From received parts to a flashed, closed, ready-for-bench sensor. Written for the final configuration. It replaces r3 (`../plans-r3/R45-ASSEMBLY-PLAN-FINAL-r3.md`). Numbers carried over from r3 keep their source in the step.

**Nothing in this plan is ordered, paid, flashed or sent to a supplier by an agent.** The owner does every one of those.

## 0. The final configuration

| Item | Final choice | Fallback | Source |
|---|---|---|---|
| Main board | **s7** (`nL3-d37-s7`, board 4135cb43) | s8 also fits (checked) | MECH-FINAL v3/v4 |
| Half mezzanine (two per sensor, same design) | **m9d101-OPA835** (`CANDIDATE-HALF-m9d101-OPA835-20261119`, in panel 1 with the main s7; D100 SX1M oscillator and D101/D102 OPA835 applied) | fallback `CANDIDATE-HALF-m9d100-20261119` with the OPA837 through Global Sourcing | CC-DECISIONS D82, D85, D100, D101, D102 |
| Fit of main + half | PASS. m9 has 0 footprint differences vs m8, m6 and m5 (checked from the boards), so the fit stands. Last full run: s7 + m5, 1,278 solids, 56 known contacts, Quest raw min 0.479 mm | rerun if a footprint moves | `MECH-FINAL-R45-20261118.md` v4 |
| Vias | **Every 0.20 mm via, the 28 wire-land holes and the 8 U9113 thermal vias filled and capped**: 1,735 main + 245 half (m9) (JLC "Epoxy Filled & Capped"). The 0.40 mm J9205, the 8 detector lead holes (0.50 mm), MH2 and all NPTH stay open | none: never order tented or open vias | `VIA-COVERING-REMARK.md` in each candidate |
| Oscillator | **Y8110 = SCTF SX1M8.192M10F30TNN (LCSC C54565074, 8.192 MHz, 2016)**, bottom side; **CPL rotation 0, board orientation 180; verify pin 1 at the JLC 3D preview and do not change it** (the SiT1602 C795559 has zero stock) | none | CC-DECISIONS D50, D51, D100 |
| 50 V parts | C8199, C2118, C2318, C2518 are 50 V (LCSC C307331) | none | m6 README |
| Firmware | **v4.21 FLIGHT artifacts as named in `artifacts-FLIGHT-v421/PROVENANCE` (F2)**: v4.21 with the front pedestal (F2 commits 37d1147 / 165fd0a); GOLDEN and update hashes are in the table in step 4.0 (copied from `artifacts-FLIGHT-v421/SHA256.txt`, which also lists the partition table sector). V1 re-review is closed per the independent audit's reading of the README and CC-DECISIONS (nothing flashed, not released). **Never flash the frozen v4.20** (`be371e2fc`, data-integrity defect D73) | none | D73 |
| Assembler | **JLCPCB only** | none | OWNER-LOG |
| Cassette, lid | Printed PETG with foil, no metal thermal frame (S2). The owner has PETG | none | OWNER-DECISIONS-20261022 |
| Probe | J-Link EDU Mini V2 (USB-C), 1.8 V target. The owner has it | none | OWNER-LOG 776 |

## 1. Who does what

| Tag | Meaning |
|---|---|
| **OWNER** | The owner, by hand. Soldering, wire work, anything with a hand tool. |
| **SHOP** | School machine shop or printer. Never laser-cut PEEK. |
| **BENCH** | Measurement at the owner's bench. |
| **AGENT-OK** | Paperwork or analysis that an agent may prepare. No order, payment, flash or supplier contact. |

Owner already owns, so they stay in the plan but off the buy list: desiccant, desiccant clip, bags, screws, washers, nuts, bench supplies, PETG filament, J-Link EDU Mini, FDS100 and FDS1010 photodiodes (5 + 5).

## 2. Hold points (stop until the check passes)

| ID | Where | Check | Pass |
|---|---|---|---|
| H0 | before Phase 1 | tube caliper | height >= 44.14 mm, width on ribs >= 43.0 mm (step 0.1) |
| H1 | before any assembly | board fit on the **released** boards | `MECH-FINAL` row PASS for the exact main + half; rerun `tools/run_fit.sh` and `half_fit.py` if a footprint moved |
| H-ORD | at order | JLC preview and via text (order sheet) | Y8110 pin 1 / rotation correct; fill-and-cap text in the remark |
| H-REC | receiving | boards, vias, oscillator, 50 V caps | steps 2.1 to 2.3 |
| H-PWR | first power | current and rails | at 12 V: expected about 70 mA (OPA835 build; 69 to 77 mA band) (typical 69 to 77 mA over 10.8 to 13.8 V), abs-WC 104 mA (110 mA at 10.8 V); **STOP above 114 mA at 12 V (121 mA at 10.8 V)**; investigate, do not stop, from 80 mA up to the stop (CC-DECISIONS "H-PWR stop, FINAL re-derivation"; `RELEASE-R45-20261112/POWER-LEDGER-S7-20261119/LEDGER-RECONCILED-20261119.md`); rails in range (step 3.3) |
| H-FW | before flash | image hash and version | hashes match `artifacts-FLIGHT-v421/PROVENANCE` (and `docs/gates-v421/SHA256.txt` where it lists the file); not v4.20 (step 4.1) |
| H-BOOT | after flash | readback and first boot | flash verify passes, host link reports v4.21 (step 4.3) |
| H2a | hoop | foil skin continuity | < 0.5 ohm lobe to lobe |
| H2b | closed assembly | 24 h at 45 C on the printer bed | same continuity afterwards |
| H-LIGHT | closed assembly | 940 nm test | baseline shift <= 0.25 keV, I_in/I_open <= 3.2e-7 |
| H-OUT | before bench plan | closed-unit checks | steps 9.1 to 9.5 |

## 3. What changed since r3

| # | Change | Where |
|---|---|---|
| 1 | Final boards: main s7 + half m9d101-OPA835 as panel 1 (fallback m9d100), carriers as panel 2 | 0, 2 |
| 2 | Every 0.20 mm via filled and capped, with a receiving check | 2.2 |
| 3 | Oscillator on the half, bottom side: preview check at upload, check at receiving | 2.3 |
| 4 | Firmware v4.21 only. Flash and verify step is explicit | 4 |
| 5 | The two halves each carry their own oscillator. The shared 8.192 MHz clock to the halves is gone (J7001/J7002 pin .31 is AGND, pin .20 is NC on main) | 3.1 |
| 6 | No oven (printer bed), FDM only, combs by JLC3DP SLA | 6.5, 8.4 |
| 7 | Hand-off to the bench plan r4 | 10 |

## 4. Phases

### Phase 0. Tube gate [BENCH]
| Step | Who | Do | Accept | Hold |
|---|---|---|---|---|
| 0.1 | BENCH | Caliper the real Quest tube: wall at 4 places, inside width on the ribs, inside height at 4 places on the flats. Tools: caliper 0.01 mm, depth gauge. | wall >= 1 mm Al; width on ribs 43.0 mm expected; height >= 44.14 mm (CAD bore 44.45 gives +0.204 mm; 44.04 mm is zero margin). The 44.00 mm bore case is a known report-only item (hard_bottom -0.0206 mm at S1). Record 12 readings and a photo. | **H0** |

### Phase 1. Orders (owner only; see `ORDER-INSTRUCTIONS-r4.md`)
No agent orders. The mechanical parts go through the vendors in the order sheet. The boards, the carriers and the combs go in one JLC cart. Owner checks every cart against the sheet before paying.

### Phase 2. Receive and inspect [OWNER / BENCH]
| Step | Who | Do | Accept | Hold |
|---|---|---|---|---|
| 2.1 | OWNER | Incoming board check. Tools: stereo microscope, caliper, camera. Count against the order. Check VEMD orientation (chamfer and tie bar at the anode end, W291 pin-1 images). | no tombstones or bridges; card thickness at J5001 pads 1.385-1.692 mm; MH2/MH3 hole sizes; lot codes recorded | H-REC |
| 2.2 | OWNER | **Via check.** Microscope on both faces. Every 0.20 mm via must look capped and flat. The 0.40 mm J9205, the 8 detector lead holes (0.50 mm), MH2 (2.60 mm) and the NPTH must be open; the 8 U9113 thermal vias (0.30 mm) are capped. | no open 0.20 mm via, no resin bulge over a pad; open holes are open. Photos. Fail: stop, report to the owner (JLC claim) | H-REC |
| 2.2b | OWNER | **Open-hole check** (V-INT D90). Pass a 0.40 mm pin gauge or a scrap detector lead through each of the 8 detector lead holes (0.50 mm: J1101, J1102, J1301, J1302, J1501, J1502, J1701, J1702). Look through J9205 (0.40 mm) with a light behind the board. The 8 thermal vias under U9113 are filled and capped on purpose (order sheet A1). | all 9 open; one filled lead hole means that board is rejected and the JLC claim is raised | H-REC |
| 2.2c | OWNER | **Conditional branch (M9): if the open-hole check 2.2b finds the 0.50 mm lead holes FILLED or capped** (JLC filled the plated component holes): **STOP and tell the integrator before any soldering.** The only assembly-side fallback is `FILLED-HOLE-FALLBACK-D99.md`: J9205 laps on its B-face land (acceptable); the 8 lead holes would need the in-bore end joint (steps 7.0c to 7.0e change as written there), which is NOT clearly acceptable at absolute worst and needs a CC-DECISIONS D90 entry plus the owner's decision (the clean fix is an ECAD unfreeze, a drill above 0.5 mm). Do not improvise. | filled holes reported before any joint | |
| 2.3 | OWNER | **Oscillator and caps.** Y8110 is on the bottom side of each half. Check pin-1 mark against the JLC preview image saved at upload. Check C8199, C2118, C2318, C2518 read 50 V on the reel label or the BOM line (LCSC C307331). | pin 1 matches the preview; four 50 V parts per half; no tombstone | H-REC |
| 2.3b | OWNER | **Y8110 incoming inspection (D100).** Y8110 on both halves is the SCTF **SX1M8.192M10F30TNN (LCSC C54565074)**, not the SiT1602. After JLC delivery check the reel label or JLC packing list for SX1M8.192M10F30TNN and 8.192 MHz, and photograph the part marking on each half (microscope or macro). Reference: `RELEASE-R45-20261112/OSC-SUPPLY-D100-20261119/README.md`. | label and marking match; 2 photos saved | |
| 2.4 | OWNER | **Depanelise.** Tools: flush cutters, fine file, caliper, school mill for the TMP coupon (1.0 mm cutter, >= 0.35 mm each side). Main + half panel (P1): two 5 mm tabs on the main +x edge. Carrier A/B panel: two 3.5 mm tabs. | main width <= 43.85 +0.05 mm at 3 places, no burr, no cut trace; carriers filed flush | |
| 2.4b | OWNER | **Depanelising per panel structure (D105).** **P1 (the order panel: main + one half): two 5 mm breakaway tabs on the main +x edge** (20 mouse-bite holes); cut each tab with flush cutters at the mouse-bites, file flush, caliper. Each of the 2 panels gives 1 main + 1 half; the sensor uses 1 main + 2 halves, and the second main is the owner's spare. **P1b (main + two halves) is NOT TO BE ORDERED (JLC PCBA minimum 2)**; its five-tab scheme is not used. Carrier panel P2: two 3.5 mm tabs per panel. Same acceptance as 2.4 (no burr, no cut trace). | no burr, no cut trace |

### Phase 3. Bare board, hand-fit and first power [OWNER / BENCH]
Rule: any failure is fixed on the bench before wires or combs go on. Rework is impossible afterwards.

| Step | Who | Do | Accept | Hold |
|---|---|---|---|---|
| 3.1 | OWNER | **Hand-fit J5001.** Tools: grounded iron (< 2 ohm), Sn63Pb37, RMA flux, 99 % IPA, swabs, microscope. Molex 87758-3416 header with pin 17 pulled (Quest). Form the 8 lower-row tails first (`../../MECH-PACKAGE-R45-20261106/W373-board-integration-updates/ASSEMBLY-PLAN-DELTA.md` section 2: feeler gauge, 0.10 mm go, 0.25 mm no-go). | no bridges; header seats; 8 tails pass the feeler | |
| 3.2 | OWNER / BENCH | **DF40 mate, per half, no power.** Seat each half by hand, perpendicular. DMM unpowered, 12 V NOT connected. Continuity main to half through the mate: +3V3_D, +3V3_AAD, +1V8_ADC_IO, VMID, +5V_A, ADC_SYNC_RESET_N, FADC_SCLK, FADC_DIN, FADC_DOUT, CS, DRDY (the pad pairs come from `../tools/mate_conn_nowx.py HALF.kicad_pcb MAIN.kicad_pcb out.json`; on main pin 31 is AGND and pin 20 is NC). | stack height 4.0 mm +-0.1 at four corners; every power net < 2 ohm, AGND < 1 ohm at two points; pin-1 marks agree; 180-degree mate ruled out | |
| 3.2b | BENCH (optional) | **AGND per-group check (D97).** J7001/J7002 each have 18 AGND and 6 static pins in parallel. If a 4-wire milliohm meter is available, read main AGND to half AGND through the mate and compare the four mates (two halves, reseated once). **Plain statement: a DMM cannot see one open contact among 18**: with an assumed contact resistance of the order of 50 mohm max each (Hirose datasheet value not read here) 18 in parallel is about 2.8 mohm and 17 is about 2.9 mohm, a 6 % shift that is below the plane and probe-contact spread of any bench tool. So this reading catches a gross failure (several contacts open, a half-seated mate) only; the S3a crosstalk analysis, not a measurement, covers a single open contact. | reseat gives the same reading within 10 %; no mate more than 2x the median | |
| 3.3 | BENCH | **First power, no detectors.** Bench supply 12 V, 0.3 A limit. Check +5V_A, +V_FE, 3V3, 1V8. | current at 12 V: **expected about 70 mA with the OPA835 (69 to 77 mA over 10.8 to 13.8 V)** (typical 69 to 77 mA over 10.8 to 13.8 V), **abs-WC 104 mA** (110 mA at 10.8 V). **STOP above 114 mA at 12 V (121 mA at 10.8 V).** **Investigate, do not stop, from 80 mA up to the stop**: record and compare with the ledger. Several loads are GUESS (RP2350A 9-18 mA, flash, oscillators, converter efficiency) and an unprogrammed MCU reads lower: write down the first reading and revisit. Bench supply 0.3 A limit is fine (eFuse ILIM >= 0.234 A; sensor cap 2.5 W). Source: CC-DECISIONS "H-PWR stop, FINAL re-derivation" and `RELEASE-R45-20261112/POWER-LEDGER-S7-20261119/LEDGER-RECONCILED-20261119.md`. Rails in range; 5V_A ripple at the buck burst below 0.13 keV equivalent | **H-PWR** |
| 3.3b | BENCH | **Y8110 clock check at first power (D100).** Record the firmware clock-check result (100 ms window, +-1 %) for each half. Then scope the duty at CLKIN_LOCAL of each half. | clock check PASS (a FAIL, or a reading near 8.000 MHz = -2.3 %, means the wrong part: **stop**, check the marking); duty 40 to 60 % required, 45 to 55 % expected | H-PWR |

### Phase 4. Flash firmware v4.21 and first boot [OWNER with the J-Link EDU Mini]
Follow `fw_v4p21_syncdefer_20261118/docs/FIRST-PROGRAMMING.md`, sections 0 to 5. No command is invented here.

**Flight image identity (v4.21 FLIGHT, F2, `Software/FDS1010-RP2354A-firmware/fw_v4p21_syncdefer_20261118/artifacts-FLIGHT-v421/`; hashes copied from its `SHA256.txt`; STATUS: V1 re-review closed per the independent audit, not flashed, not released):**

| File | Role | SHA256 | Source |
|---|---|---|---|
| `fds1010_r45_golden.bin` | partition `GOLDEN` at 0x10001000 (programmed once through SWD) | `026b52236b810237d6ff2aea1ca6cfefc39e48f7b7c50be8bd749fccd469e209` | SHA256.txt; PROVENANCE table; firmware commit 37d1147 |
| `fds1010_r45_golden.uf2` | same image, UF2 | `bc44e45fa762ef161c85af7bf6c62f84888e704804a8529c0e068cc26c268eaf` | SHA256.txt |
| `fds1010_r45_update.bin` | slot A, first in-flight update (TBYB flag) | `e526eafcfee66480744df6a23e73ace003ffdc296e1294e38c4ac1984e311be7` | SHA256.txt |
| `fds1010_r45_update.uf2` | same image, UF2 | `69748700060a1c06bb94ca3d5d491ebf4d6131a0812b0003b8f0888f2fe47203` | SHA256.txt |
| `docs/partition_table_r45_sector0.bin` | partition table sector at 0x10000000 | `63bef7b3094c98fc7f63b6e096641e89bd9dce82b0079a5a81c0e5249ab292fe` | listed in F2's `artifacts-FLIGHT-v421/SHA256.txt` with this hash (file `docs/partition_table_r45_sector0.bin`); equals the v4.19.3 and v4.19.4 files |

Frozen v4.20 (be371e2fc) must NOT be flashed (D73). Compare each file on the PC with `shasum -a 256` before any flash (step 4.1).

| Step | Who | Do | Accept | Hold |
|---|---|---|---|---|
| 4.0 | AGENT-OK | **Before this phase (F2):** publish `artifacts-FLIGHT-v421/PROVENANCE` naming the flight variant, the GOLDEN image and the update image, each with its SHA256. Then fill the table below. The earlier v4.21 gate folders (`default_off`, `default_on`, `final_p24_p45_xtfix`, `phase24_p45`) are NOT the flight image and must not be flashed. Until the table is filled, step 4.1 does not start. | table filled from F2's PROVENANCE file, with the commit it names | **H-FW** |
| 4.1 | OWNER | **Hash check, on the PC, before any flash.** `shasum -a 256` each file to be flashed and compare with the hashes in `artifacts-FLIGHT-v421/PROVENANCE` (and `docs/gates-v421/SHA256.txt` where it lists the file). Also confirm the file is not from `fw_v4p20_*` and its hash is not the frozen v4.20 artifact hash (`artifacts-FROZEN-be371e2fc`). Record folder commit, variant, hashes. | every hash matches; none is v4.20 | **H-FW** |
| 4.2 | OWNER | **Flash.** Probe on the 1.8 V SWD pads (J8001, +1V8_D). `JLinkExe -device RP2350_M33_0 -if SWD -speed 4000 -autoconnect 1`. Then the doc's section 2: erase the three regions, then `loadbin` the partition table sector and the image at the offsets the doc gives. VTref must read about 1.8 V. | J-Link finds the core; VTref near 1.8 V | |
| 4.3 | OWNER | **Verify and boot.** Doc section 3: `verifybin` both files, `savebin` the 2 MB readback, run the doc's Python check (table sector equal, image equal, slots erased). Then section 4 (boot) and section 5 (first boot check over the host link). Read the version string. | verify passes; five partitions listed; host link reports **v4.21**. Anything saying 4.20: stop, do not run the unit, report | **H-BOOT** |
| 4.4 | BENCH | **Smoke test and noise.** Read TMP117 x3, TLA2528 and both ADS131M08 IDs. Confirm each half's oscillator runs (8.192 MHz on its own clock pin). CAL_EN on each channel: record the single-amplitude response and the baseline RMS per channel with detectors absent. Clock on versus standby changes baseline <= 1 keV. | all IDs read; both clocks present; any channel with pickup > 1 keV: stop | |
| 4.5 | BENCH | **Latch-up recovery rehearsal.** Record the result. | recovers | |

If a board does not boot, use section 6 of the programming doc. Do not try another image.

### Phase 5. Coupons [OWNER] (parallel to Phases 2 to 4)
| Step | Who | Do | Accept |
|---|---|---|---|
| 5.1 | OWNER | Make three coupons: 15.5 mm chamfered square, equal mass and equal areal mass 1.6759 g each. Nominal thickness PP 8.3785, Spectrum 6.8551, neat HDPE 7.9375 mm. The open head has none. Tools: 1 mg balance, caliper, 0-25 mm micrometer 0.001 mm, school mill or printer. Print oversize, face, cut. Weigh 3 times; caliper both sides; micrometer 3 x 3 map; one cut-up test piece per material. | per coupon: map spread <= 0.2 % of thickness (PP 0.017, Spectrum 0.014, HDPE 0.016 mm); areal mass from measured area; four chamfer legs +-0.1 mm; head-to-head areal-mass mismatch <= 0.20 %; test piece shows the same spread. Fail: re-face or re-cut |
| 5.2 | OWNER | Density of every coupon; lot, date, temperature and humidity at weighing; dry PP and HDPE alike before the final weight. | all numbers recorded (analysis inputs) |

### Phase 6. Parts, tape, foil [SHOP / OWNER]
| Step | Who | Do | Accept | Hold |
|---|---|---|---|---|
| 6.1 | SHOP | **Print** (FDM, owner PETG; CF-PETG parts need a hardened 0.4 mm nozzle: the shop may not have one; a brass nozzle works for these short prints but wears, so inspect it). **Print the R45P parts, NOT the W373 or W370 originals:** `printability-r45/cad/stl` and `cad/step` (lid `lid_with_optical_overlap_spigot_R45P`, carrier `INTEGRATED_CARRIER_PETG_W54C_R45P`), the plates `printability-r45/cad/plates` (spacer frames x4, pillars x4, cradles x2, one plate each), the **body `printability-r45/cad/stl/BODY_6061_shroud_cassette_merged_R45P.stl`** (the release body: three open-head legs merged in as integral posts and the W373 C1501 relief pocket cut, 8,507.805 mm3, step.gz sha b7d5f98d...6555; the old `plans-r4/printfiles/` copy is retired), and the saddle `half/saddle_m9_sx1m_lip/MEZZ_SADDLE_PETG.stl`. CF-PETG: body, lid, X01 halves, saddle, hoop core. Plain PETG (not CF) for anything near wires: carrier, spacer frames, pillars, cradles, the jig frame and wedge (`printability-r45/cad/jig`). There are no separate legs any more. Settings per part: `../../W370-mech-final-cad-20261106/deliverables/parts/PRINT-SETTINGS.md`. | parts match the R45P files (sizes, no stringing) | |
| 6.2 | SHOP / OWNER | **Hoop.** CF-PETG core: flat, 0.2 mm layers, 4 walls, 100 % infill, XY compensation -0.1 mm, window up, no supports. Skin with 3M 1170 foil: strips over top and bottom and the lobes, overlap >= 3 mm, no air under the lobes. | total about 2.56 mm at each lobe (2.54 +-0.114); flatness 0.10; foil flat, no lifted edge | **H2a**: lobe-to-lobe < 0.5 ohm for every pair; no lift under a spudger. Fail twice: fallback laser-cut 6061 hoop (not PEEK) |
| 6.3 | OWNER | **Combs** (JLC3DP SLA, 9600 white, 0.90 mm, 8 + 2 spares). Micrometer each; test every slot with a scrap of 28SNSP wire (0.348 mm; B_BIAS neck 0.368 mm, other slots 0.328 mm). Trim a tight neck with a #11 blade only. | thickness 0.90 +-0.2 (above 1.0 mm is a reject); wire seats and stays | before step 7.4 |
| 6.4 | OWNER | **Standoffs, shims, washers.** 8 aluminium M2 female-female 16 mm hex standoffs: check 4 mm across flats and threads both ends (M2 screw trial), length 16.00 +-0.05. Stack per station: 2 x 16.00 + 10 mm stud + 0.08 shim = 32.08 mm. Cut S1 and both header retainers from the 0.008 in 301 half-hard sheet with the W370 templates. | all 8 pass; if not, stop and report | |
| 6.5 | OWNER | **Cut tape, foil, foam, Cu foil, transfer tape** with the 1:1 cut maps (`../../W370-mech-final-cad-20261106/deliverables/cutmaps/`, r3 Appendix A for tape strips). Tools: #11 blade, steel rule, mat, micrometer, 1 mg balance. | tape total 0.064 mm (reject above 0.070); Cu foil 0.076 +-0.005 mm; 50 x 50 mm foam weighs about 0.51 g +-10 %; 966 islands about 505 mm2 | |

### Phase 7. Card wiring [OWNER]
| Step | Who | Do | Accept | Hold |
|---|---|---|---|---|
| 7.0a | OWNER | **Rear FDS1010 receiving check (4 of the 5 owned).** ESD strap. Caliper each lead: length >= 66.8 mm (datasheet 69.3 +-2.5); micrometer the insulated lead OD at 3 points (it must be <= 0.85 mm to pass the 1.10 mm carrier bore; record it); red wire = anode. Photo of each chip. | all 8 leads long enough and <= 0.85 mm | |
| 7.0b | OWNER | Cut 4 rings of 3M 8810 tape (0.25 mm) with the W370 cutmap; micrometer. | 0.25 +-0.03 mm | |
| 7.0c | OWNER | With the integrated carrier already on the card (S3): thread each chip's two leads (anode, cathode) down their carrier bores and through the card PTH holes from above, seat the chip on its 8810 ring (press 10 s, no epoxy), check red = ANODE hole and the other = BIASK hole against the netlist. | chip flat, leads not kinked, ceramic 0.48 mm clear of carrier ridges | |
| 7.0d | OWNER | Form the strain relief inside each bore: strip the last 5.6 mm of insulation, wind 3 turns on a 0.65 mm mandrel (the CAD break coil, 3.2 mm tall), leave a 2.4 mm tail through the hole. No splice, no sleeve. | coil inside the bore, no contact with the chip or other leads | |
| 7.0e | OWNER | From the F face (shield tray not fitted yet), solder the 8 tails with the same iron, tip, flux and timing as 7.4c/7.4d; trim the tail <= 0.5 mm below the F face. Practice on the 7.4a coupon first. | 8 clean joints | |
| 7.0g | OWNER | **If the branch 2.2c was approved (filled lead holes):** replace 7.0c to 7.0e by the in-bore end joint of `FILLED-HOLE-FALLBACK-D99.md` (carrier on the card, chip NOT yet seated; tin the capped land through the bore with a 0.4 mm tip; solder the lead end; then seat the chip), skip the F-face tail trim and the 7.8(b) disks, and add the per-lead check to 7.0f (diode test anode to cathode, then B7 pedestal and noise per channel). | per-lead check passes | |
| 7.0f | OWNER / BENCH | IPA clean (7.5), continuity, isolation > 10 Mohm between anode and cathode of each chip, leakage log, photo. | pass | |
| 7.1 | OWNER | **Wire micrometer, every spool** (28SNSP): 10 readings. | every reading 0.338-0.356 mm, mean <= 0.352 mm; any above 0.356 mm: reject the spool | |
| 7.2 | OWNER | Lay the two black PI window layers from the 1/2 in roll as butt strips. Layer 1: 12.7 + 12.7 + 11.04 mm. Layer 2: 6.35 + 12.7 + 12.7 + 4.69 mm. Then cut the windows so all 28 lands are bare. | butt gap <= 0.1 mm, no overlap, no seam over a land, seams of the two layers >= 3 mm apart | |
| 7.3 | OWNER | Carrier stack per head: carrier B on the coupon (open head: on the three integral posts of the R45P body), spacer frame, carrier A. Check pin 1 against W291. | die plane 1.10 mm above the coupon top | |
| 7.4a | OWNER | **Practice coupon before any flight joint (D98).** Use scrap FR4 with round pads of 0.6 to 0.8 mm (the carrier panel waste, or a cut-off main-panel edge), the same 28SNSP wire and the same iron, flux and tip as 7.4c. Make joints until you have **7 good joints in a row** (one head's worth); a bad joint resets the count. Good = bright concave fillet wetting the pad and the wire, no bridge, wire does not move under tweezers, passes 10x look and a 0.5 N pull for 5 s. | 7 in a row, at room humidity RH > 30 % | before 7.4d |
| 7.4b | OWNER | **Holding jig (files exist: `printability-r45/cad/jig`: `JIG_frame_PETG` and `JIG_wedge_PETG` printed in plain PETG at step 6.1, the four `JIG_insert_SLA_J30*x` from JLC3DP, order instructions section 7; spec `JIG-SPEC.md`).** It clamps one carrier and the card region of its head, and fans the 7 wires of the head to their 7 lands in order (BIAS, GND, SIG on B; BIAS, GND, SIG1, SIG2 on A), each wire resting in its own slot so both hands stay free for iron and solder. Until the jig exists, use tape-free clamps (spring clips on the card edge) and tweezers. Nothing conductive touches the HZ lands; no tape on a land. | each wire sits on its land without being held | |
| 7.4c | OWNER | **Tinning, tip, temperature, flux.** Wrist strap, ESD mat, grounded iron (< 2 ohm), RH > 30 %. Iron 380 to 400 C (28SNSP enamel needs this), bevel or chisel tip 0.8 to 1.0 mm (never larger than the pad), Sn63Pb37 0.5 mm, RMA flux pen or gel, a pin-head amount on HZ lands only. **Pre-tin each wire end:** 2 to 3 s on a solder pad or in a dab, until the enamel is gone and the last 1 mm is bright. **Pre-tin each land:** touch 0.5 s with a 0.2 mm dome of solder, no more (dome height < 0.3 mm). | tinned wire end bright, land dome smooth | |
| 7.4d | OWNER | **Solder the 28 wires.** Keep every wire of a head shorted until its last joint. Order: bias-side ground first, then BIAS, signal wires last. Per joint: wire on the tinned land, iron on the land and wire together for 1 to 2 s, remove the iron, hold still 2 s. Never above 4 s on one land. | joints clean; wire-to-wire gap >= 0.12 mm; no wire touches card or tape | |
| 7.4e | OWNER | **Inspection photo per head.** A close photo (phone macro or microscope) of the 7 joints of each head under the microscope light, head label and date in the frame, saved as `HEAD-n-joints.jpg` with the hand-off package (4 photos). Look for: bridge, cold (dull) joint, flux spatter on neighbours, wire off its land. | 4 photos, no defect | |
| 7.5 | OWNER | IPA-clean every hand-soldered HZ land. 99 % IPA, lint-free swabs, brush flux away from the joint, repeat until the swab stays clean, dry >= 10 min. | microscope clean | |
| 7.6 | OWNER / BENCH | Continuity wire to land (unpowered); isolation > 10 Mohm between SIG and BIAS/GND. Pull test: one wire per head, 0.5 N for 5 s; never above 0.5 N on a flight joint. | holds; second failure stops that head | |
| 7.7 | OWNER | Press each head's wires into its comb. No epoxy. Fit the two mezzanine hold-down saddles per half, clear of pads and screws. Re-run the leakage log. | no wire under strain | |
| 7.8 | OWNER | **Light seal of the card (D96, no PCB change; H-LIGHT-PATH-MODEL-D96.md section 6).** (a) **Card rails:** on both faces and over the edge of the two side rails (x 19.8 to 21.93 on each side, 2.1 mm wide, 93 mm long: y -67.96 to 24.84 in the card frame), lay black PI tape, then 3M 1170 foil over the PI, lapping the shroud foot gasket edge and the stainless shield edge by >= 1 mm. Never foil on bare copper: PI first, every time. 389.7 mm2 per face per both sides. (b) **Hole disks:** after the rear-chip lead joints are made (see open item O1), on the F face of each of the 8 lead holes and of J9205, one black PI disk (8 mm) then one 1170 foil disk (8 mm), PI toward the board; B-face PI layers stay. No epoxy anywhere. | tape flat, no lifted edge, no foil touching a land; 940 nm test positions: rails, each lead hole, J9205 | H-LIGHT |

### Phase 8. Cassette and closure [SHOP / OWNER]
| Step | Who | Do | Accept | Hold |
|---|---|---|---|---|
| 8.1 | OWNER | Standoff stacks: one bare metal bond at MH2, the other three stations insulated by FR4 washers. S1 with its 3-strip liner (gap <= 0.1 mm). Liners and two captures (M1.6 x 8 with FR4 washers, nuts). Header endplay 0.015-0.025 mm by feeler or shim. No thread locker. | endplay in range | |
| 8.2 | OWNER | Lower the body over the frame; seat the coupons; fit head pads and pillar (pad gap 2.381 +-0.05 mm, centred +-0.2 mm). Do not clamp the coupon stack and do not strain wires. | closed later by the tap-and-drop (9.4) | |
| 8.3 | OWNER | Desiccant: the owner's clip over the south columns before the lid closes; three 1 g silica gel packets and one humidity card in the Quest pockets. | clip in place | |
| 8.4 | OWNER | Lower the lid; fit the printed hoop (foil skin lobe to lid foil, foil under each washer), four M2 DIN 433 washers and four M2 x 12 screws, snug by feel, no invented torque. Foil continuity lobe to lobe and lobe to lid foil < 0.5 ohm. **Soak:** 24 h at 45 C on the printer's heated bed (no oven). Assembly closed, power off, on a foil-faced sheet, inverted foil-lined box over it, probe thermometer beside the lid foil. Adjust the bed until the part reads 45 +-3 C. Log at start, +1 h and every few hours. Stop and report above 50 C at the part (my working limit). Then re-measure continuity, check adhesion, re-snug each screw once. | same continuity after the soak; fail means the fallback hoop | **H2b** |
| 8.5 | OWNER | Foil seams (overlap >= 3 mm), vents and grounding per the cut map. Single bond at MH2: frame to AGND continuity through MH2 only; MH1, MH3, MH4 > 1 Mohm to AGND. | no second bond | |

### Phase 9. Closed-unit checks [BENCH]
| Step | Who | Do | Accept | Hold |
|---|---|---|---|---|
| 9.1 | BENCH | Bias-on settling and leakage log. BIAS_EN only after the rails settle (the firmware waits >= 5 s). Log per-channel leakage and baseline for 10 min, TMP117 x3 with it. | drift < 5 % per minute; 6-die channels reported apart | |
| 9.2 | BENCH | **940 nm light test** in a dark box. TSAL6200 with series resistor, current set from the BPW34 reference. One position at a time, 60 s each, 5 mm from the surface: every seam, the lid, tape windows, the hoop and its foil seams, hold-down regions, the X01 cap, the flap edge, each comb. | baseline shift <= 0.25 keV and noise rise <= 0.1 keV on every channel; I_in/I_open <= 3.2e-7 per cell. Rework order: line the bare face with 1170 foil, re-fold or add a flap layer, add a tape seam cover | **H-LIGHT** |
| 9.3 | BENCH | Tube fit: slides in with <= 8 N including the flap. Feeler at the floor over each S1 liner seam. DMM from S1/frame to tube wall: only the MH2 path conducts. | no contact for \|x\| <= 19.90 mm | |
| 9.4 | BENCH | Tap-and-drop: 3 min hand tap, one 30 cm drop of the bagged, powered-off unit onto foam. Then leakage and baseline log. | baseline shift <= 0.25 keV per channel, leakage change <= 5 %, no wire or comb moved | |
| 9.5 | OWNER | X01 cap and flap. Two CF-PETG halves around the card; foil rim by conductive adhesive. Insertion test: force <= 8 N total; flap adds <= 2 N or trim the overhang to 2.9 mm minimum; replace the flap after 5 cycles. Torch check from the cap end: no straight view of the card side. | as stated | **H-OUT** |

### Phase 10. Hand-off and stowage
| Step | Who | Do |
|---|---|---|
| 10.1 | OWNER | Record masses: assembled sensor and each added piece (`MASS-LIST-QUEST-W370.md`: 69.41 g known without the card; carry 112 g until weighed). |
| 10.2 | OWNER / BENCH | **Hand-off to the bench plan:** `R45-BENCH-CALIBRATION-PLAN-r4.md` (F1) starts here with a closed unit that is built, flashed with the v4.21 flight image and has passed 4.4 and 9.1 to 9.5. Its step 0 re-checks the firmware version. Order is build, flash, bench. **The owner will meet these bench items from F1's plan (B1 to B15 are the standard set; the new ones are below):** see the table after this one. |
| 10.3 | OWNER | Final inspection: stop gaps, thread engagement, header endplay, bond continuity, desiccant card colour, cap closed, label, log complete. Bag with indicator card and desiccant; foam; no powered storage. |

### Bench items the owner should expect (F1 plan, B16 to B20)

| Item | What it is | When (F1 phase) | Owner action |
|---|---|---|---|
| **B16** front floor table | Front-only trigger floor table per channel (12 front channels, 16 age bins), from at least 2 h of pedestal reads. Gives the table loaded as N+2 (owner release) | P4, day 2, no source | Release the loaded table after the check |
| **B17** pedestal check | SPI-on minus SPI-off frame-locked pedestal offset (the DF40 SCLK term), checked after the per-channel pedestal subtraction | P4, day 2, no source | none beyond the setup (a bench mode that suspends ADC reads) |
| **B18** CAL phase | CAL pulses against the frame grid: the phase must be uniform | P4, day 2, no source | none |
| **B19 / B19r** Cs-137 front offset | Front amplitude offset from the **Cs-137 32 keV Ba K x-ray line** (D95). Source: **10 uCi = 370 kBq**, sealed, holder closed. Distance sets the rate (about 20 mm; 30 min per head). **Handling steps are in F1's B19r**: source stays locked away in another room, comes out only for the run, goes back after, and every step is logged. Owner handles the source. Result: 12 front offsets (keV) for the analysis | P4/P5, after B12 step 3, B16 and B18 pass | Owner handles and locks away the source |
| **B20** overnight rear background | Rear background bound for the 1,200 net bar: 4 heads, at least 6 h each (12 h preferred), ambient and +40 C, one run with host load steps | P6b, nights of day 2 and 3, **no source in the room** | About 3 h of attendance in total; the +40 C run uses the printer-bed method |

Everything about those items (setup, steps, pass criteria) is in F1's plan; this table only tells the owner what is coming.

## 5. Open items that can still change this plan
| Item | Owner of the answer |
|---|---|
| **O1 (rear FDS1010 install): resolved by `../REAR-FDS1010-INSTALL-O1.md`, steps 7.0a to 7.0f added; integrator to confirm.** The factory 30 AWG leads (69.3 +-2.5 mm) reach the existing 8 PTH holes with 2.7x margin, no splice and no PCB change (the CAD sleeve and coil are one continuous conductor, not a joint); the 'thermal adhesive ring' is 3M 8810 tape (M017), not epoxy. Open: insulated lead OD to be measured at receiving (<= 0.85 mm) | integrator |
| Exact flight variant, GOLDEN and update file names with hashes | F2 / V1 |
| Order panels P1 and P2 verified by V1 (hashes) before upload | H1 / V1 |
| Y8110 envelope is CLOSED for the SX1M (D100): max body 2.15 x 1.75 x 0.85 mm; the print saddle is `half/saddle_m9_sx1m_lip` (pocket 0.40 deep, absolute worst +0.135 mm in x, board fit PASS), see `Y8110-STACKUP-D96.md` | none |
| JLC preview: Y8110 (shown as Y28110 on panel 1) pin 1; CPL rotation is 0 (board 180): check, do not change | owner at upload |
| Hardened nozzle at the shop | owner |
| JLC3DP comb parcel: separate or combined (the cart shipping line) | owner at checkout |
| Hirose receptacle land pattern against the drawing (not mechanical) | ECAD lanes |
