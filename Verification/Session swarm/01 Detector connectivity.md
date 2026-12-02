# 01 Detector connectivity

## Verdict

**Pass for the reviewed V6 design files.** Both boards passed fresh ERC, refilled DRC and schematic parity. All 780 exported terminal assignments matched the routed copper groups, and all eight detector paths reached their intended station and signed ADS131M08 input pair. Deliberate opens, swapped station contacts and an exchanged differential pair were detected. The assembled lead polarity, solder joint and channel response still need bench verification.

## Inputs and fresh rule checks

KiCad CLI 10.0.8 and Python 3.14.10. Both schematic headers declare revision V6, file format 20260306 and generator 10.0. Both PCB headers declare file format 20260206 and generator 10.0. The table identifies the native KiCad inputs by SHA-256.

| Source | SHA-256 |
| --- | --- |
| [Motherboard schematic](../../Motherboard/Motherboard.kicad_sch) | `84483756c48a700dd670cabb52156844faafbff7a8f19d448fc54745a7fd9787` |
| [Motherboard PCB](../../Motherboard/Motherboard.kicad_pcb) | `931c4a99ce249761e82ca779796b69e47bb5e0ee371f6a3b9e3461040999160a` |
| [Motherboard project](../../Motherboard/Motherboard.kicad_pro) | `564b2441a25d62b829ef71bdfe5a6c676322f464ea00e7405ee7b6aabf8662c6` |
| [Daughterboard schematic](../../Daughterboard/Daughterboard.kicad_sch) | `7dee7010f1c9d67e92fe99b852e7f0daad00d7aabf217c94b2d8c5a3866674eb` |
| [Daughterboard PCB](../../Daughterboard/Daughterboard.kicad_pcb) | `019ab4263d2c60a71953d2bca7ffc7ddcb25107ff5277bcb8837370803f75533` |
| [Daughterboard project](../../Daughterboard/Daughterboard.kicad_pro) | `eaaf4e30c19a20d4200841d83e4d7386dc9a89f36bef66d12a0d3d7a6b9d8adb` |
| [Daughterboard custom rules](../../Daughterboard/Daughterboard.kicad_dru) | `2a69294448b1abbe492907eb3e1cefc66e05fc3ba2f0a0a06d8c4a0e4f10ba94` |

The 43 input hashes for the native boards, libraries, project checker and parts lists still matched the sources at the end of the review. The copied projects included their local footprint and symbol libraries and lookup tables. The copied electrical checker also had the motherboard factory BOM and CPL and the hand BOM. It ran with a private KiCad configuration seeded from the installed stock library tables. [Project checker](../../Tools/check_electrical.py)

| Board | ERC | Refilled DRC | Unconnected | Schematic parity |
| --- | ---: | ---: | ---: | ---: |
| Motherboard | 0 | 0 | 0 | 0 |
| Daughterboard | 0 | 0 | 0 | 0 |

A second native CLI pass included error, warning and exclusion severities, returned 0 for each command and produced empty finding lists. It used the project's ignore settings. ERC ignored single global labels, four way junctions, model issues and footprint filters. DRC ignored missing courtyards, track endpoints off via centers, tuning profile geometry, footprint filters and footprint type mismatches. The project check also reproduced the 218 factory placement coordinates, rotations and sides. KiCad emitted a Fontconfig diagnostic during several commands and completed the exports and checks.

## Independent detector paths

Compared the schematic KiCad XML and physical board IPC-D-356A exports using sets of `(reference, pin)` pairs. Decoded the IPC net aliases, omitted via records and unnumbered mechanical holes, and coalesced repeated records for the same terminal. Motherboard matched 680 terminals in 164 groups. Daughterboard matched 100 terminals in 20 groups. All 181 raw textual differences were case changes in automatically generated net names. No terminal moved between groups.

The trace started at the anode of each detector and selected the next terminal by component type, value and package pin role. It then matched the destination physical U6 input to the TI PBS package table. An arrow within a component crosses the component or follows an amplifier's signal transfer. An arrow between components is a shared net. The arrows across the vertical solder joint pair the same physical contact in the baseline. Upper rows use daughterboard references through J1 and motherboard references starting at J2. Lower rows are entirely on the motherboard. [OPA365 pin functions](https://www.ti.com/lit/ds/symlink/opa365.pdf#page=4) · [OPA2320 pin functions](https://www.ti.com/lit/ds/symlink/opa2320.pdf#page=4) · [ADS131M08 Table 5-1](https://www.ti.com/lit/ds/symlink/ads131m08.pdf#page=5)

| Station | Detector and board path to positive input | ADC | Reference path from U5.7 | Capacitor across P and N |
| --- | --- | ---: | --- | --- |
| 1 upper left | FDS100 D11.1 → U11.4→1 → R104.1→2 → J1.1 → J2.1 → C70.1→2 → R1.1→2 → U1.2→1 → R3.1→2 → U6.29 | 0 | R4.1→2 → U6.30 | C2 |
| 1 upper left | FDS1010 D11.1 → C602.1→2 → U11.4→1 → R604.1→2 → R11.1→2 → U1.6→7 → R13.1→2 → U6.32 | 1 | R14.1→2 → U6.31 | C7 |
| 2 upper right | FDS100 D21.1 → U21.4→1 → R204.1→2 → J1.3 → J2.3 → C71.1→2 → R21.1→2 → U2.2→1 → R23.1→2 → U6.1 | 2 | R24.1→2 → U6.2 | C12 |
| 2 upper right | FDS1010 D12.1 → C612.1→2 → U12.4→1 → R614.1→2 → R31.1→2 → U2.6→7 → R33.1→2 → U6.4 | 3 | R34.1→2 → U6.3 | C17 |
| 3 lower left | FDS100 D31.1 → U31.4→1 → R304.1→2 → J1.5 → J2.5 → C72.1→2 → R41.1→2 → U3.2→1 → R43.1→2 → U6.5 | 4 | R44.1→2 → U6.6 | C22 |
| 3 lower left | FDS1010 D13.1 → C622.1→2 → U13.4→1 → R624.1→2 → R51.1→2 → U3.6→7 → R53.1→2 → U6.8 | 5 | R54.1→2 → U6.7 | C27 |
| 4 lower right | FDS100 D41.1 → U41.4→1 → R404.1→2 → J1.7 → J2.7 → C73.1→2 → R61.1→2 → U4.2→1 → R63.1→2 → U6.9 | 6 | R64.1→2 → U6.10 | C32 |
| 4 lower right | FDS1010 D14.1 → C632.1→2 → U14.4→1 → R634.1→2 → R71.1→2 → U4.6→7 → R73.1→2 → U6.12 | 7 | R74.1→2 → U6.11 | C37 |

Each OPA365 receives the detector at inverting pin 4, gets VMID at pin 3, and sends pin 1 through 33 Ω. Each shaper receives the signal through 3.16 kΩ into its inverting input, with VMID on pin 3 or 5. Both signs of each ADC pair have 1 kΩ series and 2 kΩ ground legs. Each 1 nF cross capacitor has pin 1 on AINxP and pin 2 on AINxN. U5A buffers the 2 kΩ / 2 kΩ AVDD midpoint, with its feedback taken before R86. U5B takes VMID on pin 5 and sends its pin 7 output back to pin 6 and out as ADC_MID. ADC_MID biases the negative input legs. U6.14 is REFIN and has C50, 100 nF to ground, for the intended continuous acquisition configuration with the internal reference. U6.24 is the regulator output and has C51, 220 nF to ground. [Receiver design](../../Motherboard/Analog.txt)

The grounded U6.27 deserves a symbol clarification. KiCad calls it AGND in the current export. TI calls it NC and permits tying it to AGND. Both actual AGND pins 13 and 28 are also grounded. Pin 27 therefore creates no electrical mismatch in the routed choice. [ADS131M08 Table 5-1](https://www.ti.com/lit/ds/symlink/ads131m08.pdf#page=5)

The four FDS100s ground pad 2 and use pad 3 for the reverse bias. Stations 1 and 2 share R101/C101 and stations 3 and 4 share R301/C301. The four FDS1010 pad 2 cathodes each have a separate 10 kΩ / 1 µF bias filter, R601/C601, R611/C611, R621/C621 or R631/C631. Their pad 1 anodes each have a 3 MΩ ground return and a 10 nF series capacitor. All eight OPA365s have 20 MΩ and 2.2 pF feedback in parallel. These connections give the intended reverse bias. For current delivered into the anode summing path, the first stage initially moves negative and the inverting shaper initially moves positive. The ADC reads the shaper contribution at its positive input. Actual waveform sign and recovery remain hardware checks. [Upright receiver](../../Daughterboard/README.txt) · [Lower receiver](../../Motherboard/Analog.txt)

GP9 reaches U46.3, with shifted CAL_CTL from U46.12 through R82 100 kΩ. R83 100 Ω terminates CAL to ground. The attenuated net joins both boards at J2.17/J1.17. Each of C604, C614, C624 and C634 on the motherboard and C104, C204, C304 and C404 on the daughterboard goes from local CAL on pin 1 to its OPA365 inverting input on pin 2. The 100 kΩ and 100 Ω divider gives about 3.16 mV from a 3.16 V step. The ideal step transfers about 6.9 fC through each 2.2 pF injection capacitor, with the same nominal sign as detector current into the summing node. CAL fanout tests all eight front ends in parallel and gives no independent station identity. The other odd joint pads are four outputs at 1, 3, 5 and 7, then AVDD, BIAS, VMID and TEMP_UP at 9, 11, 13 and 15. All nine even contacts are ground.

## Wire connectivity without labels

Copied both native schematics again. Removed the complete top level S-expression records for every local, global and hierarchical electrical label. The script removed 411 global and 108 local labels from the motherboard, and 64 global and 21 local labels from the daughterboard. Both drawings exported in KiCad after the removal. No terminals disappeared or moved onto an unrelated baseline group. The motherboard retained 98 complete groups and split 66. The daughterboard retained 15 complete groups and split five. Those counts include singleton groups. Global supply, ground, midpoint and CAL fanout are among the groups that properly split. Explicitly compared 60 distinct motherboard signal groups and 14 distinct daughterboard groups, each with at least two terminals. All 74 kept the same members. These included all 16 AINxP/AINxN groups, all eight motherboard OUTxA/OUTxB groups, the four upright outputs at J1, all local first stage and shaper links, and the two paired cathode groups. A forward trace on the stripped exports again found all eight physical ADC pairs. The local negative legs still reached their ADC pins. The full shared reference and supply networks were checked in the original exports. Of the 24 ways to assign the four upper signal contacts, only the intended one preserved all four station identities.

## Deliberate failure controls

As a separate mating error, changed the join in the independent trace from J1.1→J2.1 and J1.3→J2.3 to J1.1→J2.3 and J1.3→J2.1. Both native baseline exports stayed as inputs. The trace failed with S1 FDS100 at ADC 2 instead of 0 and S2 FDS100 at ADC 0 instead of 2. All other channels retained their destinations. This control exercises a crossboard permutation that isolated board checks cannot see.

Four further controls changed native files in separate disposable copies.

| Control | Change | Fresh result |
| --- | --- | --- |
| Schematic open, S3 lower anode | Removed wire `f9639355-1327-515f-8631-b71deb2fc48e` from (568.96, 674.37) to (582.93, 674.37) mm in the motherboard schematic | The XML showed D13.1 alone and C622.1/R622.1 on a second group. ERC flagged D13.1 and parity flagged D13.1, C622.1 and R622.1. The independent trace stopped at D13.1. |
| Swapped native pin numbers | Exchanged 1 and 3 in the upright schematic's embedded SolderJoint18 symbol and J1 instance pin metadata, retaining the wires, text, local library and PCB | KiCad exported J1.1 with R204.2 and J1.3 with R104.2. ERC flagged the symbol library mismatch and parity flagged J1.1 and J1.3. The independent trace again reported S1→ADC 2 and S2→ADC 0. |
| ADC 7 P/N exchanged | Exchanged U6.11 and U6.12 in the motherboard schematic embedded ADS131M08 PBS symbol and U6 instance pin metadata | AIN7P still appeared by name, but its shaper output was on physical U6.11, which TI assigns to AIN7N. The independent trace rejected the path from R73.2. ERC flagged the symbol change and parity flagged both U6 pads. |
| Copper open, S3 lower anode | Removed F.Cu segment `5fae485a-a77b-41fe-bf08-67a4731db1d9` from (176.8, 109.28) to (178.85, 109.28) mm in the motherboard PCB copy | Refilled DRC flagged one missing connection at the D13.1 plated pad. Schematic parity still reported zero issues because the pad assignments remained intact. |

The successful baseline and the negative controls were exported anew. Rule commands with findings returned exit code 5. The case with a copper open demonstrates why terminal parity and routed copper connectivity are both necessary.

## Physical station and joint convention

The station grid is read looking toward MicroLab from the opposite end. In cassette coordinates X increases away from the host nose. Y is negative on the viewer's left and positive on the right. The near host row at X 65 carries stations 1 and 2. The farther row at X 85 carries stations 3 and 4. The station icons use those rows as upper and lower. Checked the eight schematic station glyphs, 12 family headings and 16 board silkscreen quadrant marks. Rear PCB glyphs reflect the face view so the indicated cell stays the same when a reader turns the board over. [Station convention](../../Motherboard/Parts%20and%20interfaces.md#path-markings) · [Cassette datums](../../Mechanical/Fit/Source/dimensions.py) · [Raised cassette marks](../../Mechanical/Rev%201/Source/geometry.py#L193)

| Station | Detector seat X, Y in mm | Upright A, G, K at Z 32.10, X in mm | Motherboard A then K, X and Y in mm |
| --- | --- | --- | --- |
| 1 | 65, −10.55 | 58.50, 60.50, 62.50 | 73.20 / −11.82, −9.28 |
| 2 | 65, +10.55 | 67.50, 69.50, 71.50 | 73.20 / +9.28, +11.82 |
| 3 | 85, −10.55 | 78.50, 80.50, 82.50 | 76.80 / −9.28, −11.82 |
| 4 | 85, +10.55 | 87.50, 89.50, 91.50 | 76.80 / +11.82, +9.28 |

Computed from the native PCB footprint and terminal positions using motherboard `(X,Y) = (x−100,100−y)` and upright `(X,Z) = (x,70−y)` in mm. Checked all 40 printed polarity letters against pads on the two faces. Compared all 20 formed lead endpoints from the model record with the newly read native pad positions. Each endpoint agreed in its PCB plane. The M2.5 build source imports the prior assembly and reuses the recorded detector lead paths. In a separate geometry check, the 14 native silkscreen triangles for the eight OPA365s, five OPA2320s and U6 each point closest to their package pad 1. This comparison establishes nominal model correspondence. [Modeled lead records](../../Mechanical/Rev%201/Evidence/Results.json) · [M2.5 build source](../../Mechanical/Rev%202%20M2.5/Source/build25.py#L153) · [M2.5 assembly sequence](../../Mechanical/Rev%202%20M2.5/Fit%20record.md#assembly)

Thorlabs shows the FDS100 pinout from the bottom. With the V6 window facing the coupon, rotating that diagram 90° clockwise into the installed lead side view places A at −X, G at +Y, and K at +X. The reference tab sits on the A side opposite G, consistent with the keyed model. On the negative Y stations 1 and 3, the leads enter from the front and solder on the rear. Stations 2 and 4 enter from the rear and solder on the front. The station captions below each assembly panel correspond to the amplifier and solder face. The mirrored rear view reads the four landing groups in reverse visual order and keeps each A, G and K beside its own hole. [FDS100 Rev M package drawing, page 3](../../Mechanical/Detectors/FDS100/FDS100-Thorlabs-SpecSheet-RevM-2017-09-06.pdf#page=3) · [Upright assembly drawing](../../Daughterboard/Assembly.svg)

Thorlabs marks the FDS1010 red wire as anode, pad 1. With each active face pointing up and the leads toward the center web, the vendor layout turns red toward smaller Y for stations 1 and 2 and larger Y for stations 3 and 4, exactly as in the routed pad order. The CAD record calls the other lead “black cathode.” The package drawing specifies red for the anode and the cover photograph depicts the other wire as light colored. Identify the part by the red lead and the manufacturer pin drawing on the bench. The motherboard solder view places the MicroLab nose to the right and agrees with the native pad orientation. [FDS1010 Rev J package drawing, pages 1 and 3](../../Mechanical/Detectors/FDS1010/FDS1010-SpecSheet-RevJ-2025-02-07.pdf#page=3) · [CAD lead appearance](../../Mechanical/Rev%201/Source/build.py#L218) · [Motherboard solder view, page 8](../../Motherboard/Assembly.pdf#page=8)

I sampled four cell centers in each of the four station glyphs in the saved M2.5 tower and yoke meshes. The expected tower cell was 0.52 mm proud of its neighbors and the corresponding yoke cell was 0.24 mm recessed. All eight glyphs agreed with the PCB station map. The two towers and four yokes in the H2D plate archives had the same triangle indices and vertex coordinates within 0.000002 mm after translation. The checks used the tower plate SHA-256 `f2451f1b415f06db3da29003bdbfcbe172e685782c5cd02f9db86f39e0bf2f5b` and frame and yoke plate SHA-256 `029634bd76f6f0d734adb3fbf5b282c2eea676b955b81df7ce3806b187642345`. [Tower plate](../../Mechanical/Rev%202%20M2.5/Print/M2.5%20inverted%20towers%20H2D%20PETG.3mf) · [Frame and yoke plate](../../Mechanical/Rev%202%20M2.5/Print/M2.5%20frames%20and%20yokes%20H2D%20PETG.3mf)

The 18 front copper and mask lands on each board agree in assembled X at 62.25 through 87.75 mm, 1.50 mm apart. Motherboard J2 lands are 0.90 × 1.80 mm. Upright J1 lands are 0.90 × 2.20 mm. Pin 1 is the end closest to MicroLab. Fresh Gerber plots had all 18 seam center flashes on front copper and front mask for each board and zero corresponding flashes on back mask or either paste layer. In the mapping control, an end for end reversal lined up each odd signal with an even ground. A one contact shift did the same to the 17 contacts still overlapping, leaving one end unmatched. Verify pin 1 and both end lands before soldering. [Daughterboard joint drawing](../../Daughterboard/README.txt)

## Routed copper

A second PCB export, IPC-2581, independently matched the same 680 and 100 copper terminal assignments, with original net names unchanged. A direct trace of native segments and vias found all eight short detector input paths, all eight half paths from upper amplifier output resistors through J1 or from J2 to input capacitors, all eight CAL routes between joint and injection capacitor, all 16 ADC series resistor to input routes, and all 16 input to differential capacitor routes. S1 and S3 upper anodes use B.Cu. S2 and S4 upper anodes use F.Cu. Each lower anode to C602/C612/C622/C632 and capacitor to OPA365 pin 4 stays on F.Cu, with approximately 2.05 and 2.45 mm of planar path respectively. Every ADC input to its local differential capacitor stays on F.Cu. The copper graph followed pad centers, track junctions, endpoints inside copper lands and via spans. The independent Gerber drill check covered full copper shapes and zone fill.

The project CAM checker reconstructed all 164 and 20 groups from the four copper layers and Excellon drill exports at 40 and 60 pixels/mm. Both passed the checker’s ±0.05 mm copper offset at five sampled drill positions. Its synthetic open at upright J1.1 and short across J1.1/J1.2 were each detected. A separate pass saved freshly refilled boards in private copies. All 47 motherboard filled contours across 16 zones and all 19 upright contours across 18 zones matched the original stored contours by layer and zone UUID. CAM reconstruction and stress checks passed again against those boards. This checks plotted geometry. [CAM checker](../../Tools/check_cam.py)

## Signed receiver response

The joined receiver simulation used the same fresh KiCad XML. Individually pulsing each detector at +0.5 fC made the corresponding signed ADC input dominant and positive. The modeled phase ranges were 2.0574 to 2.3993 mV on upper channels and 1.8140 to 2.0163 mV on lower ones. The shared CAL command excited channels 0 to 7 in order with 33.316 and 29.083 mV peaks alternating. A separate run applied both signs of charge to all eight channels and checked the signed raw differential voltage as well as the filtered magnitude. All 16 pulses reached the expected pair with the matching sign. With the S1/S2 contacts swapped in the exported upright schematic, individual pulses moved between ADC 0 and 2, while the largest difference in the modeled CAL peak envelopes was only 0.00000012 mV. Reversing the ADC 7 differential observation made a positive input fail the sign check. The model uses single pole linear amplifiers and simplified ADC loading and filtering. Actual clipping, pickup and triggering thresholds remain hardware measurements. [Receiver model](../../Tools/check_receiver_spice.py)

## Reproduce on project copies

Copy the two native board directories, their local libraries and library tables, the project scripts, and the BOM/CPL inputs to a new location below V6. Exclude editor locks and user preference files. Keep the schematic, PCB, project and daughterboard rules in their original relative positions. From the copy, these are the commands used for the project check and native exports. Each direct command had a 90 second timeout. The complete electrical check had a 180 second timeout.

```sh
cli=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
"$cli" version
python3 -B Tools/check_electrical.py --layout

mkdir -p output/config/10.0
cp /Applications/KiCad/KiCad.app/Contents/SharedSupport/template/fp-lib-table output/config/10.0/
cp /Applications/KiCad/KiCad.app/Contents/SharedSupport/template/sym-lib-table output/config/10.0/
export KICAD_CONFIG_HOME="$PWD/output/config"
export XDG_CACHE_HOME="$PWD/output/cache"
for b in Motherboard Daughterboard; do
    sch="$b/$b.kicad_sch"
    pcb="$b/$b.kicad_pcb"
    "$cli" sch erc --format json --severity-all --exit-code-violations -o "output/$b.erc.json" "$sch"
    "$cli" pcb drc --refill-zones --schematic-parity --severity-all --all-track-errors \
        --format json --exit-code-violations -o "output/$b.drc.json" "$pcb"
    "$cli" sch export netlist --format kicadxml -o "output/$b.xml" "$sch"
    "$cli" pcb export ipcd356 -o "output/$b.d356" "$pcb"
    "$cli" pcb export ipc2581 -o "output/$b.ipc.xml" "$pcb"
    "$cli" pcb export svg --mode-multi --exclude-drawing-sheet \
        --layers F.Silkscreen,B.Silkscreen,F.Fab,B.Fab -o "output/$b-silk" "$pcb"
done

model_python="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python3"
"$model_python" -B Tools/check_receiver_spice.py output/Motherboard.xml output/Daughterboard.xml
"$model_python" -Bu Tools/check_cam.py --stress
```

The simulation used NumPy 2.3.5 and KiCad's installed ngspice library. To run the CAM script from a relocated disposable copy, provide Gerbonara on `PYTHONPATH` if it is unavailable there. The run read the existing wheel from the archived project verification image, checked its SHA-256 `6dfb7d6be49f081654fcc271161458aaeadbe19f9db23e57042eb3032570326b`, and used the wheel directly in disposable storage. The CAM run had a 240 second timeout. [Tool requirements](../../Tools/README.md)

For the terminal comparison, group schematic XML `nets/net/node` records by parent net. For IPC-D-356A, resolve `P  NNAME` aliases and collect 317 and 327 records, excluding via records. The one based columns are 4–17 for the net alias, 21–26 for the reference and 27–31 for the dash followed by pin. For IPC-2581, restrict to the four copper `LayerFeature` elements, then collect each `Set[@net]/Pad/PinRef` and deduplicate across layers. In each comparison, equality of the terminal group sets checks both opens and merges in the exported assignments. The end to end audit uses the package pin table for the ADC destination and the trace table above for the station expectation.

For the wire only check, edit a new copy of each native schematic. Parse the S-expressions with quoted strings intact. Delete root children of type `label`, `global_label` and `hierarchical_label` while retaining drawing text, wires, symbols and junctions. Re-export the two XML files and compare member sets by terminal instead of by name. For the native controls, use the UUID or symbol changes in the table and rerun the equivalent native commands. For the refill comparison, add `--save-board` to the DRC command on a new copy and compare `filled_polygon` point sequences by layer and zone UUID, allowing cyclic starting points. Use a fresh baseline copy for each control. For the seam face plots, run `kicad-cli pcb export gerbers --precision 6 --no-protel-ext --layers F.Cu,F.Mask,B.Mask,F.Paste,B.Paste -o output/gerber BOARD.kicad_pcb` for each copy. Count `D03` flashes at the native pad centers using the Gerber coordinate format. Common CAL can be rechecked in both the nominal and the swapped exports with `receiver` and `simulate` from the existing receiver script.

## Station identity in saved waveforms

The physical station map above agrees with the serialization contract in the timing and storage reports. ADC CH0 through CH7 are S1 upper, S1 lower, S2 upper, S2 lower, S3 upper, S3 lower, S4 upper and S4 lower. The wire frame has a status word, then those eight signed 24 bit sample words in big endian order, then the CRC word. The desktop replay reverses the bytes within each word into signed little endian storage. Each window has 64 frames with the eight slots interleaved in channel order. The compressed record shuffles byte planes and restores them on decode. The raw record stores the same interleaving directly. [Timing contract](05%20ADC%20and%20MicroLab%20timing.md#register-and-conversion-contract) · [Storage checks](06%20Storage%20and%20data%20recovery.md#independent-byte-stream-and-recovery-checks) · [Replay source](../../Firmware/replay.py)

I ran a separate desktop fixture twice against the unmodified replay, SHA-256 `bc5dcf59fe4fc440d18609801fe4b53fab5789017208b8b117601a257a6c266c`. Trigger row 32 used eight distinct signed amplitudes and row 40 used their exact opposites. The other rows used `(row - 31) * (channel + 3)`. The fixture independently constructed big endian ADC frames with status `01FF` and a fresh CCITT CRC, then ran the same input values through `capture`, `Writer.event`, `waveform` and `block` on a private copy. Each case used events 1 through 8 so the replay's `eid % 8` selector covered every slot. Four records used normal compression and four forced the raw record kind. The original `scan_card` and `decode_wave` recovered all 32 saved windows byte for byte. `recover` reported zero rejected host rows or card blocks with matching inputs. Repeated runs produced identical results.

| Case | Decoded signed counts at trigger, CH0 through CH7 | What the known signature detects |
| --- | --- | --- |
| Nominal | 74565, −144470, 214375, −284280, 354185, −424090, 493995, −563900 | All slots and signs agree. |
| S1 and S3 exchanged | 354185, −424090, 214375, −284280, 74565, −144470, 493995, −563900 | The four distinct magnitudes moved between slots 0/1 and 4/5. Each retained its original sign. |
| ADC 5 P/N exchanged | 74565, −144470, 214375, −284280, 354185, 424090, 493995, −563900 | All magnitudes stayed in their slots. Both polarities reversed on slot 5. |
| Both faults | 354185, −424090, 214375, −284280, 74565, 144470, 493995, −563900 | The same four magnitudes moved. Slot 5 also reversed relative to its source, slot 1. |

The saved reader preserves enough signed data to distinguish the faults with a known stimulus. First identify the origin of each slot by its absolute amplitude. Then compare the observed sign with that origin's expected sign at both test rows. All four cases passed recovery when the supplied oracle and provider peaks reflected the same input as the waveform writer. With the nominal byte oracle, `recover` rejected each faulty case. With nominal provider peaks and a waveform oracle matching the faulty card, the host cross check exposed slots 0, 1, 4 and 5 for the station swap, slot 5 for the sign change, and 0, 1, 4 and 5 for the combined fault. A provider event checks only its selected slot. Valid CRCs and agreeing provider and waveform records cannot establish the physical channel order or polarity when both media receive the same mapping.

The disposable fixture ran with `python3 -B check_signature.py RECORDINGS` against a copy of `Firmware/replay.py`. To recreate the fixture, construct the nominal signature from the first row in the table and the opposite at row 40, then apply output slot order `(4,5,2,3,0,1,6,7)` for the station exchange, negate slot 5 for the sign exchange, or both. Use run 71, trigger frame `2**32 + 512 + 128*eid`, `Writer.event` and `waveform` for event IDs 1–4, and `block(ENTROPY, run, eid, trigger, raw)` for waveform IDs 5–8. Use the same `Writer.event` path for every ID. Decode with `scan_card` and `decode_wave`, then compare each signed 3 byte little endian value at offset `3*(8*row+slot)`. For the metadata comparison, read nominal host rows with `read_host` and use its single bit event mask to locate the corresponding card sample. This exercised the synthetic desktop capture and the saved waveform reader. The independent wire frames were checked separately, since `capture` builds its own wire bytes from raw input. A linked V6 MicroLab capture and retrieval from the populated instrument remain unverified.

## Hardware acceptance

- With the shells and shutter off, inspect lead identity, the FDS100 tab position and the lower red anode before soldering. Confirm both joint ends against the MicroLab nose, inspect all 18 fillets and measure continuity and isolation between adjacent distinct nets before applying power. The modeled fit and copper registration cannot measure the installed joint. [Assembly sequence](../../Mechanical/Rev%202%20M2.5/Fit%20record.md#assembly) · [Bench sheet](../../Mechanical/Fit/Detector%20bench/Bench%20sheet.md)
- Stimulate one detector at a time with CAL quiet and record all eight signed ADC channels. A local optical stimulus also checks the installed detector and its wiring. Retain the signed, uniquely sized stimulus sequence and its physical station labels with the retrieved waveform so order and polarity can be checked independently of the writer. Check that the initial differential pulse is on the specified pair, has the expected sign, and leaves the other stations quiet at the chosen stimulus level. Test CAL separately. A shared pulse can pass after a station swap because it excites all eight channels together. It injects at the amplifier summing nodes, so it also bypasses the detector leads.
- Measure dark reverse bias and amplifier headroom before the upper blocking capacitors, including warm operation and recovery after bright exposure. Compare quiet neighbors on the shared cathode filters. Repeat controlled injection and dark measurements during SD writes to establish the thresholds and cross-channel pickup on hardware. [Detector bench checks](../../Control.md#detector-bench-checks)

