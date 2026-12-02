# V6 factory review package

Quote five boards of each design and populate two of each. One populated pair has 238 factory placements. Team assembly adds the 14 upright front parts, eight detectors, motherboard J1 and U41, and the 18 solder fillets. The available detectors and card complete one instrument. Nine material allocations and the supplier's process confirmation remain open. [Supplier instructions](Supplier%20review.md) · [Delivered estimate and loose parts](../../Motherboard/Build%20budget.txt) · [Parts on hand](../../AlreadyHaveParts.txt)

| Design | Fabrication | Factory assembly files | Placements per board |
| --- | --- | --- | --- |
| Motherboard | [Gerbers and drills](Motherboard%20fabrication.zip) | [BOM](../../Motherboard/Factory%20BOM.csv) · [CPL](../../Motherboard/Factory%20CPL.csv) | 223 top, 46 order codes |
| Upright | [Gerbers and drills](Daughterboard%20fabrication.zip) | [BOM](../../Daughterboard/Factory%20BOM.csv) · [CPL](../../Daughterboard/Factory%20CPL.csv) | 15 back, 7 order lines |

Each ZIP contains the finished board profile, four copper layers, both mask, paste and legend layers, and separate plated and nonplated Excellon drill files. Use the ZIP with its own BOM and CPL. The upright BOM carries the exact Vishay 20 MΩ MPN with an empty LCSC field pending allocation. The purchase quantities and spares are in the budget. [Hand assembly list](../../Hand%20BOM.csv)

## Drawing and coordinate checks

The [panel and thermal drill drawing](Panel%20review.pdf) locates every flagged factory component, protected edges and proposed carrier envelopes. The close bodies include 18 on the motherboard and five factory sites and five later hand sites on the upright. Marker positions are projected onto the front view. The nominal KiCad fabrication body clearance reaches 0.400 mm at motherboard J4 and 1.222 mm at eight upright sites. JLCPCB publishes a 2.5 mm component body clearance. Obtain their marked panel, return-file rotations and edge acceptance before approving production. [JLCPCB assembly terms](https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service) · [Rail and fiducial guidance](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order)

The ZIPs use the same unmirrored drill/place origin as the corresponding CPL. Convert KiCad editor coordinates to file coordinates as (X − 100, 100 − Y) on the motherboard and (X, −Y) on the upright, in mm. Page 3 of the drawing shows all 20 motherboard Ø0.200 mm holes in the packaged drill file coordinate system. Confirm selective epoxy fill and copper caps at these positions on all five motherboards. Review top and bottom component orientation, panel removal, cleaning and first article X-rays with the supplier. [Drill definitions and inspection request](Supplier%20review.md)

## Production layout and first article

Both AIN0N traces meet the existing motherboard via at its center, KiCad (208.4026, 98.0774) mm. The exact YXC datasheet linked to oscillator C7425393 specifies 1.30 × 1.20 mm lands on 2.10 × 1.90 mm centers, matching Y1. Keep the pin 1 preview and first article orientation check. [YXC drawing, page 3](https://datasheet.lcsc.com/datasheet/pdf/b336a5b52993e15e0134a8f3d7decec7.pdf?productCode=C7425393#page=3)

Production R11 stays at (163.00, 107.30) mm and J2 uses the 1.80 mm toe. The separately routed R11 trial improved loaded pin 1 clearance while obstructing the recorded first assembly approaches at pins 1 through 4. It adds four vias and lengthens the shaper inverting input segment from 0.47 to 8.42 mm. A straight approach at 26° elevation and zero yaw cleared all 18 staged joints in the model, with a minimum package reserve of 0.640 mm on production and 0.202 mm on the trial. Test that approach on the practice pair, then qualify the actual iron and wick on a sacrificial loaded assembly. The longer 2.30 mm toe is available only on the practice coupon. [Route and tool comparison](R11%20rework%20trial.md) · [R11 trial patch](R11%20rework%20trial.patch) · [Practice coupon designs](../../Mechanical/Fit/Joint%20coupon/README.md)

Fit the 14 front upright components first. Inspect both boards, clean and dry their sensitive inputs and record their electronics baselines warm and at room temperature before fitting detectors. After fixture testing, secure the boards to the shared holder with the shells, shutter and detector frames removed, solder and inspect all 18 joints, then form the detector leads with each body supported. [Assembly sequence](../../Mechanical/Rev%203/Fit%20record.md#assembly) · [Electrical first article checks](../../Control.md#assembly-and-power-checks)

The [physical markings guide](Physical%20markings.md) identifies printed hand assembly frames, probe targets and lettering visibility through assembly.

## Checks performed

- Both production designs passed KiCad 10.0.8 ERC, refilled DRC and schematic parity. All 238 factory positions, orientations and faces matched the native footprints. Packaged stencil reference sets matched all 223 top, zero bottom, zero front and 15 back placements. The 18 lands on each half are on front copper and front mask and clear of both stencils. The motherboard plated drill file contains precisely the specified 20 thermal holes.
- All 26 archived files matched fresh native plots in the placement datum, apart from generation timestamps. Both legends on each board cleared the packaged solder mask openings at 80 pixels/mm. Only the motherboard front paste and front silkscreen and the upright front paste differ from the preceding issue. Reconstructing the packaged copper and drills matched 680 motherboard terminals on 164 nets and 100 upright terminals on 20 nets at 40 and 60 pixels/mm. The sampled 0.05 mm copper and drill offsets retained connectivity. Deliberate opens, shorts, a missing drill file and altered paste artwork were detected in test copies.
- The joined schematic simulation routed eight individual injected pulses and the common calibration step to the expected ADC inputs. Hardware tests still have to establish detector efficiency, warm noise, a 0.5 fC independent lower threshold, real host timing and pickup during card writes. The 25 released mechanical files matched their saved hashes, and native mount positions and dimensions matched the fit record for all 12 PCB mounts. [Bench procedure](../../Control.md#detector-bench-checks) · [Earlier Rev 2 fixture evidence](../../Mechanical/Rev%202%20M2.5/Evidence/Results.json) · [Current Rev 3 fit record](../../Mechanical/Rev%203/Fit%20record.md)

Repeat the native checks with `python3 Tools/check_electrical.py --layout --jlc-silk`. Run `python3 Tools/check_cam.py --factory-archives --stress` in the documented NumPy and Pillow environment to repeat the archive comparison and copper reconstruction. [Local tools](../../Tools/README.md)

### Archive identity

| ZIP | SHA256 |
| --- | --- |
| Motherboard | `0798393fa4c9418b45bace8e7c549987e87b5b809d14cde7630b6fcb7bb9ef37` |
| Daughterboard | `13e94a1682c35289e2ddc2d6029170c934d00e457a2f289187e80e4891fff962` |
