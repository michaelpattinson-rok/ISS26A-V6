# V6 assembly and solder inspection

**Verdict.** The current files agree on the factory and hand assembly split and the 18 joint positions. The production toe is still 1.80 mm. The 2.30 mm alternative extends only the exposed side. Both practice base variants and the upright passed the source and coupon checks. The final M2.5 model clears the staged iron at pin 1. The loaded configuration blocks the original iron approach. A finer sweep found narrow alternate paths for the tapered iron with the shutter off. Wick access remains open. Hold the factory release for exact part allocation, confirmed orientations and thermal via treatment. Hold the assembled instrument for a practice solder trial, keyed header fit and populated pin 1 rework access. This review used copied files and numerical geometry. It had no boards, parts, meter, iron or MicroLab attached.

## Factory BOM and CPL

I joined the exported schematic XML by reference, compared MPN, order code and footprint with the factory BOM, and checked the CPL reference, coordinates, rotation and side against both the PCB footprint and a fresh KiCad position export. The 218 placements map one to one to 42 order codes, 12 Basic and 30 Extended in the saved catalog. All are top side. The motherboard raw board has 238 footprints including eight mounts and the J2 solder joint. The 11 hand parts are excluded from positions and both paste layers. The upright has 38 footprints including four mounts and J1. Its position export is empty. [Factory BOM](../../Motherboard/Factory%20BOM.csv) · [Factory CPL](../../Motherboard/Factory%20CPL.csv) · [Hand BOM](../../Hand%20BOM.csv)

| Per instrument | Motherboard | Upright | Total |
| --- | ---: | ---: | ---: |
| Factory placements | 218 top | 0 | 218 |
| Purchased parts fitted by hand | 7 top | 14 front, 15 back | 36 |
| Detectors fitted from team stock for the first instrument | 4 FDS1010 | 4 FDS100 | 8 |
| Removable media from team stock for the first instrument | 1 | 0 | 1 |

The 44 hand fitted parts occupy physical footprints. Count the interboard joint once as an assembly operation with 18 fillets. The production order plan has five motherboards, two populated at the factory, and five bare uprights. A second complete instrument needs another four FDS100s, four FDS1010s and a card. The factory plan uses a top stencil for the motherboard. The upright's 29 hand electronic footprints still have paste apertures on their respective faces. Retain the bare upright order. The removable Kingston row describes the schematic reference media. The first build uses the owner reported Amazon Basics card. [Build budget](../../Motherboard/Build%20budget.txt) · [Parts on hand](../../AlreadyHaveParts.txt) · [Parts and connections](../../Motherboard/Parts%20and%20interfaces.md#assembly)

The saved cost table reproduced six allocation shortfalls. The stock column below is catalog availability for the model, recorded separately from warehouse display counts.

| Code | Exact MPN | Saved availability | Modeled buy quantity |
| --- | --- | ---: | ---: |
| C2167597 | C0805C103J5GACTU | 0 | 10 |
| C3934671 | ERA-3ARB5901V | 0 | 5 |
| C711059 | GRM32ER71C226KE18L | 0 | 11 |
| C22428435 | LMR51610YFDBVR | 0 | 3 |
| C728588 | RT0603BRD072KL | 0 | 20 |
| C3017930 | SCR0805J20M | 14 | 20 |

Direct public code page opens were unavailable during this audit. Obtain exact part allocations for the two fitted boards and attrition in the configured order before release. The catalog audit matches the routed BOM. The alternative capacitor in the budget remains an option. The quoted tier, via surcharge, feeder provisioning and delivery price remain open. [Factory cost input](../../Motherboard/Factory%20cost.csv) · [Build budget](../../Motherboard/Build%20budget.txt)

### Origin, rotation and views

Top position coordinates in millimetres are X = native X minus 100 and Y = 100 minus native Y. The motherboard auxiliary drill and place origin is (100,100). With the page origin, U6 exports (204.000, −98.900) and Y1 exports (201.500, −107.360). The delivered CPL gives U6 (104.000, +1.100, −90°, Top) and Y1 (101.500, −7.360, 0°, Top). Negative angles are valid modulo 360°. The top file was byte identical with KiCad's bottom X negation flag on or off. Register the factory preview to the outline and two distinct asymmetric landmarks. A page origin CAM export and drill origin CPL require that translation in the supplier view. The manufacturing preview still needs visual pin 1 review because a library model's zero orientation can differ from the KiCad footprint angle. [Native motherboard](../../Motherboard/Motherboard.kicad_pcb) · [JLC placement format](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly) · [JLC orientation FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs-part-2)

For top face references, use native Y increasing down in the plan view. For the motherboard solder face reference on page 8, hold the nose at right and mirror X while retaining the page's vertical order. In that view D14 and D13 are the left members of the top and bottom pairs, with D12 and D11 on the right. D14 and D13 have the red lead at the upper hole in their respective pair. D12 and D11 take red at the lower hole. The installed upright front faces negative cassette Y. For its reverse amplifier placements flip the real board to the matching BACK drawing. Use the pad and package IDs on that face. [Motherboard assembly, pages 7 and 8](../../Motherboard/Assembly.pdf) · [Upright assembly](../../Daughterboard/Assembly.svg)

## Joint pads and the three practice boards

| Source and joint | Native Y extent in mm | Front land in mm | Nominal exposed length or setback |
| --- | ---: | --- | --- |
| Motherboard J2 and 1.80 mm base J1 | 100.60 to 102.40 | 0.90 × 1.80 | 1.60 mm exposed from upright face Y = −0.80 |
| 2.30 mm base J1 | 100.60 to 102.90 | 0.90 × 2.30 | 2.10 mm exposed from the same face |
| Daughterboard J1 and upright coupon J1 | 67.55 to 69.75 | 0.90 × 2.20 | 0.25 mm from the native Y = 70.00 lower edge |

All five have 18 centers at 1.50 mm pitch, a 25.50 mm span and a 0.60 mm nominal copper gap and front mask web across the straight sides of the row. The centers align in the installed frame from X 62.25 to 87.75 mm, with the motherboard and practice bases offset +100 mm in native X. Each land is undrilled and uses front copper and front mask. I decoded the nominal RS274X aperture dimensions at each of the 90 centers from new Gerbers. Front mask and copper apertures had the same dimensions. No matching center flashed on reverse mask or either paste face. At 0.10 mm lateral registration error, the projected overlap between matching lands is 0.80 mm and the nearest gap to a different number is 0.50 mm. At 0.30 mm error both reduce to 0.60 mm and 0.30 mm respectively. These are geometric projections using the straight pad widths. The installed offset needs direct measurement. Production pin 1 is at the host nose end. The nine odd pins carry OUT1A to OUT4A, AVDD, BIAS, VMID, TEMP_UP and CAL in that order, and all nine even pins are ground. [Practice board instructions](../../Mechanical/Fit/Joint%20coupon/README.md) · [Production joint details](../../Motherboard/Parts%20and%20interfaces.md#direct-solder-joint)

All three coupons passed a fresh KiCad DRC with zone refill, all track errors and zero unconnected items. Each has 18 separate nets, 36 lands and 18 plated vias. Each routes 36 top segments and nine segments on each of the other three copper layers. I reconstructed independent point to point paths from segment endpoints, plated via layer spans and track entrance into the pad's central rectangle, without using track net names to decide connectivity. All 18 joint pads on each board reached only their matching meter land. Cross checking DRC addresses incidental copper contact outside that endpoint graph. All 54 meter legends matched the specified test land and coordinates. The base has an additional pin 1 orientation mark separate from meter land 1. The two bases have the same four Ø1.60 mm mounts at native X 155 and 195, Y 95.90 and 104.10. The upright has two Ø1.60 mm mounts at X 60 and 90, Y 65.45. [Coupon designs and edge rule](../../Mechanical/Fit/Joint%20coupon/README.md) · [Printed mount record](../../Mechanical/Rev%202%20M1.4/Fit%20record.md)

### Negative controls and check correction

- In a disposable CPL, I replaced U6's −90° with +90° while holding its designator, center and side. The independent position join rejected the exact altered row. In a disposable 2.30 mm base native file I exchanged only the silk texts 7 and 8 on the test row. The coordinate keyed check reported 8 on test land 7 even though the copper was intact. A separate modulo 360° comparison accepted equivalent +270° for U6 and still rejected +90°. A copied BOM with C602 and C603 exchanged, 10 nF and 2.2 pF respectively, differed from the schematic XML on exactly those two assignments.
- The first coupon graph assumed every incoming trace endpoint lay at its pad center. It flagged the 2.30 mm base because shifting the pad center to Y 101.75 left the trace at its original Y 101.50. Matching endpoints inside the pad's actual central rectangle resolved this check error, and the geometry plus refilled DRC then agreed for all three coupons.


## Package and hand fit review

Native KiCad coordinates below use the unmirrored board editor frame. Pad coordinates serve as landmarks for the package inspector. Confirm the actual top mark or cathode band and the corresponding physical terminal in the factory viewer and again on the fitted board.

| Factory reference | Manufacturer witness and native placement to check |
| --- | --- |
| U6 ADS131M08IPBSR | TI PBS top view shows pin 1 as AIN2P. The 0.50 mm pitch, 32 lead TQFP fits the routed PBS footprint. At CPL −90°, its mark goes at the upper right of the native board footprint beside pad 1 at (205.750,95.738). The pin 32 side turns the corner from pin 1. Verify both before using the ADC as the orientation reference. [TI Rev B, Figure 5-1](https://www.ti.com/lit/ds/symlink/ads131m08.pdf#page=4) |
| U40 TPS26601RHFR | RHF0024A is the 4 × 5 mm 24 terminal VQFN. At CPL 180°, pin 1 is at (113.950,109.850) toward the lower right in native top view. The center thermal land is pad 25 on RTN. [TI Rev G, RHF0024A](https://www.ti.com/lit/ds/symlink/tps2660.pdf#page=48) |
| U43 and U44 TPS7A8101DRBT | DRB0008A is the 3 × 3 mm VSON, with 0.65 mm pin pitch and center pad 9. In the native view each pin 1 mark belongs on the upper left, at (143.200,85.525) and (142.800,97.775), respectively. The center pads are GND. [TI Rev B, DRB0008A](https://www.ti.com/lit/ds/symlink/tps7a8101.pdf#page=25) |
| D40 B140HW-7 | The SOD-123 cathode band goes on pad 1, PROTECTED, at (115.400,95.650). Pad 2 goes to ground at (115.400,92.350). At CPL +90° the mark is below the center in the native top view. [Diodes B140HW drawing](https://www.diodes.com/datasheet/download/B140HW.pdf) |
| U42 LMR51610YFDBVR | Match pin 1 BOOT at (117.063,113.050), upper left in native top view. TI names the reel pocket quadrant Q3 for the exact YF suffix. CPL 0° by itself carries no promise that the manufacturer's reel view shares the board axis. [TI Rev B, DBV drawing and pack information](https://www.ti.com/lit/ds/symlink/lmr51610.pdf) |
| Y1 OT2JI-111-8.192M | Use the actual YXC top drawing with dot at lower left. Its bottom drawing puts pin 1 at upper left, and the separate function sketch is rotated. Route and footprint agree on pin 1 tri state tied to AVDD at (200.450,108.310), pin 2 GND, pin 3 OUT, pin 4 AVDD. The 3.2 × 2.5 mm part uses 1.30 × 1.20 mm board lands on 2.10 × 1.90 mm centers. YXC suggests 1.40 × 1.20 mm on 2.20 × 1.70 mm centers. The nominal package terminal drawing overlaps the board lands. Use the lot placement preview and first article X-ray or perimeter photos for actual registration and wetting. [YXC manufacturer drawing and marking, page 3](https://xonstorage.z8.web.core.windows.net/pdf/yangxing_ot2ji1118192m_apr22_xonlink.pdf#page=3) |

- **J1 host header.** Molex 0877583416 is a 34 circuit 2 mm pitch, 2.60 mm tail straight through hole header. The V6 mount repurposes it as a straddle joint. Native lands are 1.20 mm across pitch and 4.50 mm along insertion. Odd contacts are on the bottom with even contacts on top. Native pin 1 and pin 2 share X/Y at the first position, pin 17 is the isolated bottom key at the midpoint, and pad 18 is ground on the opposite face. Remove the entire male 17 and verify 18 remains present and straight. Confirm female obstruction and exact supplied connector variant, since MicroLab references name both straight and right angle families. At the intended 1.60 mm board thickness a nominal 2.00 mm row spacing and 0.50 mm square terminals leave 1.50 mm between nominal inner parallel faces, or about 0.10 mm nominal interference before tolerance and lead shape. This is a fit inference for the repurposed joint. Trial a sacrificial keyed nose at finished thickness before soldering the first instrument. Jig to parallel tails, inspect both faces for full contact and shorts, and record wipe, seat depth, withdrawal, retention and cap fit. [Molex exact header](https://www.molex.com/en-us/products/part-detail/877583416) · [Molex family geometry](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/877/87758/877581416_sd.pdf) · [MicroLab electrical reference](../../Mechanical/MicroLab/MicroLab%20Electrical%20and%20Pin%20Reference.md#connector-parts-and-dev1-features)
- **J4 hinged microSD.** Molex 0472192001 confirms eight contacts at 1.10 mm pitch. The top footprint has eight 0.80 × 1.50 mm lands, with J4.1 at (133.295,111.050) and J4.8 at (140.995,111.050), plus four grounded shell tabs on 13.75 × 8.30 mm centers. Manufacturer numbering and hinge direction should be confirmed at receiving with a sample and the top lands. The one page sales drawing returned through the web tool with no extractable text, and direct visual retrieval timed out. The exact part data sheet establishes the pitch and style. The 12 custom lands match the installed KiCad reference footprint exactly in size, position and identification. All 12 custom lands omit paste. Actual shell tab overlap, contact wetting, card seating and loaded lid travel remain physical checks. Inspect for skew under magnification before soldering the contacts and full closure after cooling. [Molex exact socket](https://www.molex.com/en-us/products/part-detail/472192001) · [Molex part data sheet](https://www.mouser.com/datasheet/2/276/3/0472192001_MEMORY_CARD_SOCKET-2877492.pdf) · [Sales drawing](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/472/47219/472192001_sd.pdf) · [KiCad reference footprint](https://gitlab.com/kicad/libraries/kicad-footprints/-/blob/master/Connector_Card.pretty/microSD_HC_Molex_47219-2001.kicad_mod)
- **F1 Littelfuse 0451.250MRL.** The 6.10 ±0.20 × 2.69 ±0.25 mm body and manufacturer pad pattern match the custom footprint's 1.96 × 3.15 mm pads, 2.95 mm inner gap and 6.87 mm span from the saved pad coordinates. The nonpolar ends run along native Y. R404 is only 0.18 mm from the nearest F1 end courtyard line, and C512/R512 are 0.19 mm from the adjacent long edge by line coordinates. The native KiCad courtyard bounding boxes give 0.09 and 0.10 mm, respectively. The gaps describe drawing envelopes. Dry fit the tip with factory parts installed, especially at the FUSED_12V end, then check both end fillets and actual clearance under magnification. A failed dry run triggers an owner decision on factory fit with revised stencil, BOM and CPL or a verified hand process. The cited fuse sheet restricts aerospace use unless expressly covered by applicable Littelfuse documentation. Record the flight part disposition with the program before release. [Littelfuse 451/453 drawing](https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533cd5cc-956c-4243-867f-6ab5a62f6ba1#page=4) · [Native fuse footprint](../Archive/Reviewed%20footprints/Fuse_Littelfuse-NANO2-451_453_Hand.kicad_mod) · [Factory placement cost option](../../Motherboard/Build%20budget.txt)
- **L1 and U41.** Bourns SRP5030T-150M is a 15 µH nonpolar device with nominal 5.7 × 5.2 × 2.8 mm body. Board pads are 2.00 × 1.80 mm, 2.50 mm apart edge to edge with 6.50 mm outside span, matching the drawing. Inspect both underside terminations from their exposed edges. Panasonic AQY410S is the normally closed four lead SOP. Board pad 1 is LED anode at (108.300,97.980), pad 2 is LED cathode, and pins 3 and 4 switch RTN to SHDN_N. Align the package mark with upper left pad 1, and observe the deployed enable/disable state on the bench. [Bourns SRP5030T drawing, page 1](https://www.bourns.com/docs/product-datasheets/srp5030t.pdf) · [Panasonic AQY410S](https://industry.panasonic.com/ap/en/products/control/relay/photomos/number/aqy410s) · [Panasonic package guide](https://industry.panasonic.com/ac/cdn/e/control/catalog/semi_eng_selection.pdf#page=20)
- **Upright amplifiers and detectors.** TI DBV pin 1 is OUT. U11 and U31 are on back, with their pad 1 at (56.014,44.197) and (76.014,44.197) in unmirrored native coordinates. U21 and U41 are on front, at (65.601,44.785) and (85.601,44.785). The Thorlabs FDS100 drawing numbers the TO-5 leads in the view from the lead side. Its keyed side is nearest pin 1 anode, pin 2 connects to the case and pin 3 is cathode. The board instead presents three formed leads in a straight row on 2.00 mm adjacent pitch and Ø0.80 mm plated drills. Verify with the package datum and preformed leads. Hold the can and flange without loading the glass or leads. Follow the current M2.5 assembly baseline with the window toward the coupon and the leads exiting above the window. The FDS1010 drawing calls out red = pin 1 anode, the assembly drawing uses the black lead as pin 2 cathode. The nominal ceramic is 11.4 × 13.2 mm and the 30 AWG leads are 69.3 ±2.5 mm before forming. The four lowest land pairs use Ø0.80 mm drills and 2.54 mm pitch. Seat the active surface toward the sample, support the ceramic and match the measured bend and solder access before trimming. [TI OPA365 package drawing](https://www.ti.com/lit/ds/symlink/opa365.pdf) · [Thorlabs FDS100 Rev M, page 3](../../Mechanical/Detectors/FDS100/FDS100-Thorlabs-SpecSheet-RevM-2017-09-06.pdf#page=3) · [Thorlabs FDS1010 Rev J, page 3](../../Mechanical/Detectors/FDS1010/FDS1010-SpecSheet-RevJ-2025-02-07.pdf#page=3) · [Current assembly order](../../Mechanical/Rev%202%20M2.5/Fit%20record.md#assembly)

## Stencil, mask and factory inspection

All five seam rows were checked against the full aperture bounds on reverse mask and both paste layers. Each of those layers had zero draw and region commands in its plotted file. The nearest motherboard paste bounding box was 3.170 mm from joint pad 17. Board side reverse mask clearances were at least 6.067 mm on the base and 1.640 mm on the upright. All three practice boards have empty paste on both sides and empty reverse mask. The merged drill export shows each has 18 Ø0.30 mm plated vias, and confirms four, four and two Ø1.60 mm nonplated mounts respectively. The absolute and auxiliary origin outline exports shifted by (−100,+100) in plotted X/Y. For example, (100,−80.10) became (0,+19.90). Match that coordinate convention across the staged manufacturing data.

| Factory thermal land | Gerber paste | Printed area relative to native exposed copper | Ø0.20 mm drills exposed by mask | Drill disks overlapping paste |
| --- | --- | ---: | ---: | ---: |
| U40 pad 25 (RTN) | Six rounded 1.15 × 1.05 mm openings | 71.58% | 12 | 10 |
| U43 pad 9 (GND) | One rounded 1.34 × 1.55 mm opening | 79.04% | 4 | 4 |
| U44 pad 9 (GND) | One rounded 1.34 × 1.55 mm opening | 79.04% | 4 | 4 |

TI illustrates 75% printed area for RHF and 84% for DRB at 0.125 mm stencil thickness. The reported percentages are planar aperture coverage before reflow. Actual transfer, wetting, voids and fill are assembly measurements. A direct Excellon comparison found all 20 coordinates under the Ø0.20 mm tool. Supply the exact 20 locations and ask the fabricator to confirm nonconductive epoxy fill plus copper caps on all of them, including both U40 holes outside paste. Request a marked CAM review and written process confirmation or a fabrication witness showing flush caps. The X-ray of the solder joint is its own check. For the first factory article capture the finalized top placement preview and first article photos with reference marks, AOI for populated top placement and visible pads, and named X-ray images of U40, U43 and U44. Five WSON amplifiers at U1 through U5 bring the budgeted hidden count to eight per board. Request coverage of their center pads and explicitly ask whether Y1 adds an inspection position. Agree coverage, reporting and acceptance criteria with the vendor before ordering. On receipt retain board ID, lot, Gerber/BOM/CPL revision, finish and stack from the traveler. Record every disposition for skew, shorts, opens, hidden pad solder issues and manufacturing deviations. [V6 fabrication status](../../Control.md#fabrication-review) · [TI U40 stencil](https://www.ti.com/lit/ds/symlink/tps2660.pdf#page=50) · [TI U43/U44 stencil](https://www.ti.com/lit/ds/symlink/tps7a8101.pdf#page=27) · [JLC via fill and cap process](https://jlcpcb.com/help/article/pcb-via-covering) · [JLC inspection capabilities](https://jlcpcb.com/help/article/smt-inspection-and-testing-capabilities)

The drill selection uses native KiCad X/Y in millimetres. U40 uses the Cartesian product X {110.925, 112.000, 113.075} and Y {106.775, 107.825, 108.875, 109.925}. The two positions outside paste are (112.000,107.825) and (112.000,108.875). U43 uses (144.100,86.500), (144.600,85.875), (144.600,87.125), (145.100,86.500). U44 uses (143.700,98.750), (144.200,98.125), (144.200,99.375), (144.700,98.750). To identify them in an auxiliary origin manufacturing file, subtract 100 from native X and subtract native Y from 100. Verify the marked process layer against the drill data before release.

## Pin 1 access on the released M2.5 cassette

I froze the production optical mesh at 16:36 Pacific on November 30, after the final M2.5 archive appeared. The 107-body mesh was exported from the reopened instrument archive whose SHA-256 starts with 3c42aa8e and agrees with the released evidence manifest. I added 253 native part courtyard envelopes, eight detector body envelopes, and 340 piecewise lead segments from the carried forward Fusion lead records. I used the recorded nominal detector body dimensions and provisional coated lead radii of 0.40 mm for FDS1010 and 0.22 mm for FDS100. The model includes the other 17 nominal fillet allowances when testing rework. The selected fillet defines the target and the nearby board surfaces are checked as planes. [Current M2.5 fit record](../../Mechanical/Rev%202%20M2.5/Fit%20record.md) · [Released M2.5 evidence](../../Mechanical/Rev%202%20M2.5/Evidence/Results.json) · [Mesh extraction from the archive](../../Mechanical/Rev%202%20M2.5/Source/check25.py) · [Carried forward lead records](../../Mechanical/Rev%201/Evidence/Results.json)

The installed world frame is in millimetres. Native motherboard (162.25,101.50) maps to seam X = 62.25, base pad center Y = −1.50 and top copper Z = 0. The upright front plane is Y = −0.80 and its pad lower edge is Z = +0.25. On the production toe the exposed negative Y edge is −2.40. The long practice toe extends to −2.90. The original modeled tip point is **(62.25, −1.15, +0.65)**. Positive elevation points up. Positive yaw points toward +X from the approach on the negative Y side. At elevation e and yaw a the tool axis from the tip outward is (cos(e) sin(a), −cos(e) cos(a), sin(e)). [Joint coordinates and tool profile](../../Mechanical/Fit/Source/dimensions.py)

The two screens use a 50 mm iron envelope with distance/radius sections (0,0.30), (4,0.70), (8,1.15), (18,1.15), (26,3.00) and (50,3.00), with 0.25 mm radial allowance. The conservative clearance screen subtracts the radius from the axis to obstacle distance every 0.05 mm on pin 1. Each sample is a sphere bound, including material axially beyond the corresponding circular tool section. The tapered screen constructs the actual circular cross sections from the same profile and allowance, checks triangle interference and containment, and verifies survivors at 64 sides per ring after a 24 side coarse test. PCB planes use the true radial projections of the section. The search allowed up to 0.005 mm of board plane touch at the tip to represent intended contact. This is a numerical model of the nominated iron. A braid is flexible, angle dependent and held independently. I used an added 0.25 mm of tool radius and tip Z = 0.85 for sensitivity, with actual wick reach still unmeasured.

| Assembly state | Fresh pin 1 findings |
| --- | --- |
| **Soldering stage**, shells, shutter, station frames and upper restraint off. Shared lower holder and lower PCB hardware fitted. | At the original +18° elevation and +36° yaw, the conservative component reserve is +0.155 mm at U11, 8.40 mm from the tip, world (66.946,−7.613,3.246). The taper missed all package and holder bodies. The flat tip grazes the upright plane by about 0.0013 mm at the nominal contact. A +22° elevation, 0° yaw straight approach had +0.507 mm conservative obstacle reserve near R11 at (62.250,−6.110,2.654), and +0.140 mm nominal base plane clearance in the model. Each of the 18 old staged directions cleared the conservative package and holder obstacles. |
| **Loaded with shutter off**, both towers, frames, detector bodies, leads, combs and hardware installed. | At +18°/+36° the conservative screen hits tower 1, −2.722 mm at axial 23.80 mm, world (75.555,−19.462,8.005). The taper also intersects tower 1, two frames, a comb, tape and the neighboring nominal fillet envelope. The earlier +16°/−12° loaded approach intersects the station 1 frame, keeper screw and heat insert. Its sphere limiting point was (58.752,−17.604,5.474), axial 17.50 mm. The coarse alternate +16°/+6° hits U11 and R11 in the tapered check. Sixteen of the 18 earlier loaded directions had nonpositive conservative obstacle reserve. This reused angles as inputs for the new geometry. |
| **Loaded and closed** | The shutter intersects the original taper and the four named test approaches. For +18°/+36° the sphere minimum is −2.891 mm at axial 24.00 mm, world (75.666,−19.616,8.066). Keep the shutter off for any physical trial. |
| **Loaded, shutter and tower 1 removed** | A static model with only tower 1 and its tower fasteners removed yielded 14 tapered candidates at the original contact, including +17° elevation and 0° yaw. The corresponding sphere minimum is negative. This is a narrow nominal opening. The larger radius test at (62.25,−1.55,+0.85) yielded five centered tapered candidates, five at X −0.25 mm and zero at X +0.25 mm. It does not establish service access, cleanability or loaded disassembly. |

The first search tested elevation +8° to +32° in 1° increments and yaw −42° to +42° in 2° increments, up to 1,075 directions per contact and state. Samples included Y = −1.15, −1.55 and −2.05 on the production toe and Y = −2.60 on the longer toe, with X = 62.00, 62.25 and 62.50 in the lateral runs. This grid found zero loaded tapered candidates at Z = 0.65. The staged model had hundreds, including at the longer toe. The additional toe gave no improvement at the sampled height and grid.

I then widened the loaded, shutter-off grid to +4° through +41° elevation and ±52° yaw, and tested five tip heights. At X = 62.25 with Y = −1.15, −1.55 and −2.05 it found zero candidates at Z = 0.45 or 0.65. At Z = 0.85 there were respectively 10, 7 and 11 tapered candidates. At Z = 1.05 there were 15, 21 and 20. A quarter-degree local grid from +13° to +21° elevation and −3° to +14° yaw then found 49 possible loaded positions at the original X/Y/Z, which the 1° elevation grid had missed. The same local grid found zero at (62.25,−1.55,+0.65). These numerical paths terminate within the nominal CAD volume reserved for the joint. The actual fillet shape sets the attainable contact height. A taper touching at a higher point still needs to heat both metal faces and accommodate wick, flux access and inspection.

At the original contact, +16.5° elevation and 0° yaw passed the 96-sided taper check. The sphere screen was −0.006 mm at R11 near world (62.250,−6.328,2.184). Only 12 of the 27 tests formed by ±0.10 mm and nominal offsets on each tip axis cleared with the same direction. Adding 0.05 mm of radius at nominal placement failed. For comparison, moving the tip to (62.25,−1.55,+0.85) with +16° elevation and +2° yaw gave +0.079 mm conservative reserve at R11, near (62.418,−6.353,2.228), and 21 of 27 clear shifted positions. At the same Y with Z = 1.05 and +14°/+2°, the same sphere test gave +0.104 mm and 24 of 27 shifts cleared. The extra 0.25 mm radial gauge had zero passes at the three tested Y values at Z = 0.85, one at Y = −1.15 and Z = 1.05, and several at Z = 1.25. The last points are high within the nominal fillet allowance. Test actual low toe wetting, braid pressure and removal on hardware.

For a search control I placed a disposable 0.40 mm cube centered at (62.25,−5.00,+2.205) fully inside the clear +22°/0° staged path. Triangle surface crossing alone missed it. After adding a containment witness the harness detected it and ignored the same cube shifted to X = 69.00. A separate check corrected misleading signed distances from mixed tessellation normals using skew ray parity. Both corrections were made in the disposable harness.

The released M2.5 assembly order and the current plan call for the original solder operation with both shells and the shutter off. The daughterboard guide and motherboard layout still describe upper tower supports before soldering. The 0.125 mm U11 reserve in the older cassette summary applies to that cassette geometry. With actual kit parts, trial a tool, separate wick, flux applicator and viewing angle at pin 1, then perform a dry run of the disassembly path before heating the loaded first article. If the assembled tool or braid cannot safely reach the seam, verify a staged rework procedure with tower 1 removed and supported detector leads, recording exactly which parts must come off. Both toe variants remain candidates for the coupon trial. [Current work sequence](../../Plan.md) · [Upright assembly sequence](../../Daughterboard/README.txt) · [Motherboard access record](../../Motherboard/Layout.txt) · [Earlier fabrication record](../../Control.md#fabrication-review)



### Independent mechanical comparison

Both reviews used the same released M2.5 archive and the same tessellation SHA-256, 05e4876a8d533a41b197877d6b7810d48c7ed5e4c60895ede60bed76d03ea829. Both start pin 1 at world (62.25, −1.15, +0.65) mm, using the same profile and 0.25 mm radial allowance. Both approach from negative Y. Positive elevation raises the outer shaft and positive yaw turns it toward +X. Both loaded cases retain the tower and frame geometry and remove the shutter. The mechanical test used exact mesh intersection at withdrawal offsets 0, 1, 2, 4, 8 and 16 mm. Its fitted obstacle set was the released mechanical tessellation. This review added PCB courtyard envelopes, detector bodies and formed lead envelopes, and used the seated taper for the quoted candidate. The additional contacts at Z = +0.85 and +1.05 mm are separate sensitivity cases. [Independent mechanical access check](07%20Mechanical%20fit%20and%20assembly.md#assembly-order-and-access-conflicts) · [Mechanical reproduction](07%20Mechanical%20fit%20and%20assembly.md#reproduction) · [World coordinate convention](../../Mechanical/Fit/Source/dimensions.py) · [Inherited motion direction](../../Mechanical/Rev%201/Source/fit_sweeps.py)

The mechanical candidate is +16° elevation and 0° yaw. The seated candidate that cleared this review's additional envelopes at the same tip is +16.5° and 0°. I independently replayed those exact directions with the native R11 and U11 courtyard boxes on a disposable motherboard copy. With KiCad 10.0.8 pcbnew and Python, I rotated each courtyard's YZ rectangle into the axial and radial tool frame, clipped it on 0.001 mm axial increments, and subtracted the local tapered ring radius from the nearest radial point. The package envelope heights were 1.10 mm at R11 and 1.80 mm at U11.

| Same tip (62.25, −1.15, +0.65), shutter off | R11 ring reserve | U11 ring reserve |
| --- | ---: | ---: |
| +16° elevation, 0° yaw | −0.046 mm at axial 5.291 mm | +0.601 mm |
| +16.5° elevation, 0° yaw | +0.001 mm at axial 5.282 mm | +0.630 mm |

The half degree difference raises the shaft center about 0.042 mm around R11. Both results can hold because the mechanical screen relied on the printed solids and the limiting R11 envelope comes from the board. The roughly 1 µm projected R11 gap is a numerical result for a nominal courtyard, with no practical tolerance margin. It agrees with the thin candidate found by the taper sweep. The conservative sphere value at +16.5° was −0.006 mm because that gauge also extends along the tool axis. The actual R11 body dimensions, installed offsets, tool shape and achievable rework approach need hardware.

### Minimum physical go/no-go

Use one unpowered, sacrificial assembly with the production 1.80 mm toe, the final M2.5 cassette in its installed pose with the shutter off, and the nearby R11 and U11 bodies, station 1 frame and keeper stack, comb and lead routing represented at finished dimensions. Keep both shells and the original holder datums. Use a production board pair or a coupon rig that places the same obstacles at the same world positions. Form only pin 1 and its neighboring pin 2 fillet for this access check. A bare practice pair alone qualifies wetting and wick handling with the shells off.

1. Under magnification, cold dry run the intended iron and the intended wick together at pin 1. Start near +16.5° elevation and 0° yaw from negative Y. Confirm approach and withdrawal, visible target and space to place and lift the braid without touching the neighboring component, lead, frame or fillet. If this fails, stop before heating and repeat with tower 1 and its fasteners removed while supporting the tethered parts.
2. If the dry run clears, wick and remake pin 1 once. Inspect both toe faces and pin 2 under magnification. A pass requires repeatable approach and withdrawal, solder removal and a sound rebuilt fillet with no bridge, lifted copper or contact damage. Confirm pin 1 continuity and pin 1 to pin 2 isolation on an isolated coupon using the bench criteria below. On a populated board compare against its unpowered baseline for those nets.
3. Record the tool, wick, view, contact height, disassembly needed and readings. If the loaded trial fails and the tower off trial passes, record tower removal as the demonstrated rework access condition. If both fail, leave pin 1 rework unqualified. The complete first article still needs the 18 continuity checks, full coupon isolation matrix, and trials at pins 3 and 16.


## First article workflow

1. **Freeze the articles and tool setup.** Use the same four layers, 1.60 mm finished thickness, solder mask, final finish and compatible Pb free alloy as the instrument. Use a fresh upright for each base so solder history and heating are comparable. Check both print fits with the actual hardware and verified length. Record operator, microscope magnification, actual tip and wick models and widths, flux, temperature settings, dwell, ambient conditions, print version, fastener head/driver clearance and measured board offset. Save images of pin 1 alignment and both toe surfaces before soldering. Use the current M2.5 assembly order for the instrument. The plan now agrees. The daughterboard guide and motherboard layout still describe earlier tower installation.
2. **Measure and solder each coupon pair.** With the setup discharged and the fixture clean, verify the meter lead short and meter open readings. On each bare half check 18 meter lands to the corresponding seam lands and the 153 isolation pairs. Use supported probes and match the two parts by their written numbers. Secure both halves with six M1.4 × 5 mm fasteners. Visually verify pin 1 at the same end and use the nominal 90° assembly. Document solder contact, toe coverage, buildup, bridges and accessibility for every position. Before and after cleaning, inspect under magnification for even wetting to both faces, cracks, bridges, solder beads, contamination, lifted copper, scored mask and overheated FR4.
3. **Test the joined practice set, then rework.** Measure 18 end to end connections, base test land i to upright test land i. Null lead and fixture resistance or use a four wire setup where practical. Record the readings, settling, probe pressure and a gentle repeatability check without flexing the PCB. Measure all 153 different joined positions once per unordered pair on the numbered meter lands. Wick and remake pins 1, 9 and 18, then repeat the same 18 readings, 153 pair matrix and visual record. Any intermittent open, unintended steady continuity, lifted land, cracked fillet or adjacent damage is a failed process trial. Agree the quantitative thresholds beforehand based on the actual meter and clean fixture. As a proposed bench screen, use at most 0.5 Ω above the lead and fixture baseline for each end to end path and at least 10 MΩ after settling between different coupon positions, with the open fixture demonstrated on that range. These are proposed coupon thresholds.
4. **Inspect the populated dry fit before joining.** Check exact parts, detector polarity, host contact numbering, mount seating, M4 travel and F1 access. Run the keyed nose test and card lid sweep. Populate the upper electronics with each face indexed. Use the M2.5 upright bench nest with the board clamped on M1.4 fasteners, where the 18 spring contacts remain individually addressable. Record fixture open/short and landing checks, steady rails, CAL function and all four outputs. Inspect detector leads with the supported bodies and the shells off at installation. Verify dark baselines before final closure. [Bench fixture](../../Mechanical/Fit/Bench%20fixture.md) · [M2.5 fit and assembly](../../Mechanical/Rev%202%20M2.5/Fit%20record.md#assembly)
5. **Join and test the instrument with the host and supplies disconnected.** With the PCB holder fixed and towers, shutter and detector frames removed, align, solder, clean and inspect the 18 fillets before the detectors tether the frames. Use both halves' accessible ends where the fixture and supports allow. Capture one straight view and one oblique view of each fillet. Confirm both toe surfaces before mounting the detector frames, and repeat top and back photographs after the rework access trial. Test fits with unpowered parts, and establish the actual iron, wick, grip and viewing path before any populated rework. Keep the isolated coupons as evidence for ground to ground bridge and individual-return opens. Record what was checked before and after removing parts for access.
6. **Power up and accept.** Measure each unpowered rail to ground in resistance and polarity before connecting a current limited supply. Record measured AVDD, BIAS, VMID, temperature inputs and CAL. Do four separate upper channel checks and common CAL while tracing every station to the expected ADC channel, then independently exercise the four lower detectors. Scope cold start, rail good, eFuse recovery, 8.192 MHz oscillator and SPI timing, then confirm CRC and missed frames during owned card writes. Check dark baseline and false triggers with writes, lid fully seated and optical paths sealed. Record warm leakage and measured sensitivity with calibrated pulses against the project receiver requirements. Preserve physical fit, joint images, resistance matrices, scope records, dark leakage and inspection results with the serial. Final hardware acceptance requires qualified prints, joint rework, continuity, thermal and dark performance, and MicroLab fit and retention. [Production bench checks](../../Control.md#assembly-and-power-checks) · [Detector acceptance measurements](../../Control.md#detector-bench-checks)

### Exactly which isolation pairs to log

For each first contact i from 1 through 17, measure it against every higher contact through 18. This covers 17 + 16 + … + 1 = 153 pairs per matrix. It includes 17 adjacent pairs, all 36 even/even pairs, all 36 odd/odd pairs and all 81 even/odd pairs. Keep separate matrices for each bare part and for each joined pair before and after the three reworked contacts. One CSV per stage can use this header and row generator.

```python
from itertools import combinations
print("first_contact,second_contact,resistance_ohm,range,pass,notes")
for first, second in combinations(range(1, 19), 2):
    print(f"{first},{second},,,,")
```

### What continuity proves on the instrument

The nine signal joints are individually measurable across the assembled interface with power off. Identify a terminal's exact side and end under magnification. The following points matched the fresh XML and copper net assignment. Use insulated fine tips and stage measurements before access is obstructed.

| Joint pin and net | Motherboard terminal | Upright terminal |
| --- | --- | --- |
| 1 OUT1A | C70.1 | R104.2 back |
| 3 OUT2A | C71.1 | R204.2 back |
| 5 OUT3A | C72.1 | R304.2 back |
| 7 OUT4A | C73.1 | R404.2 front |
| 9 AVDD | C54.1 / P1.6 | C105.1 / P2.1 back |
| 11 BIAS | C407.1 | R101.1 front |
| 13 VMID | C53.1 | U21.3 front |
| 15 TEMP_UP | R522.1 | TH1.1 front |
| 17 CAL | R82.2 | C104.1 back |
| GND group | Host J1.29 / P1.3 on bottom | C105.2 / P2.2 back |

The even pins are commoned on each board. The C105.2 to host J1.29 measurement establishes at least one joined ground route. Nine individually intact returns or the absence of an even to even bridge require the visual evidence and isolated coupon result. For distinct nets, measure unexpected low ohmic shorts against the unjoined board baselines and the schematic. Populated circuits contain intentional resistive, capacitive and semiconductor paths, so the coupon's 10 MΩ criterion applies only to its isolated wiring. On the instrument, retain the low test energy, expected settling, meter setup and polarity with the observed readings. Confirm channel function and power rail behavior independently on the powered bench. [Motherboard service map](../../Motherboard/Layout.txt) · [Upright assembly test](../../Daughterboard/README.txt)


## Inputs and reproducibility

The review ran November 30, 2026 Pacific. The production boards and three coupons use KiCad board format 20260206, generator tag 10.0. Exports and standalone coupon DRC ran on installed KiCad 10.0.8. Direct PCB queries used its bundled Python 3.9 and pcbnew bindings. The geometry screens ran in Blender 5.2.3 LTS, build e13b728c6880. The initial shell sandbox could not start against the symlink in the supplied workspace path. I used reviewed shell commands confined to the resolved V6 folder at .../ISS/V6, with a private scratch subdirectory there. I compared the archived Thorlabs manufacturer drawings, PCB assembly pages 7 and 8, and the YXC and Bourns drawings through locally rendered pages.

| Original input | SHA-256 |
| --- | --- |
| [Motherboard native board](../../Motherboard/Motherboard.kicad_pcb) | 931c4a99ce249761e82ca779796b69e47bb5e0ee371f6a3b9e3461040999160a |
| [Motherboard schematic](../../Motherboard/Motherboard.kicad_sch) | 84483756c48a700dd670cabb52156844faafbff7a8f19d448fc54745a7fd9787 |
| [Motherboard project](../../Motherboard/Motherboard.kicad_pro) | 564b2441a25d62b829ef71bdfe5a6c676322f464ea00e7405ee7b6aabf8662c6 |
| [Daughterboard native board](../../Daughterboard/Daughterboard.kicad_pcb) | 019ab4263d2c60a71953d2bca7ffc7ddcb25107ff5277bcb8837370803f75533 |
| [Daughterboard schematic](../../Daughterboard/Daughterboard.kicad_sch) | 7dee7010f1c9d67e92fe99b852e7f0daad00d7aabf217c94b2d8c5a3866674eb |
| [Daughterboard project](../../Daughterboard/Daughterboard.kicad_pro) | eaaf4e30c19a20d4200841d83e4d7386dc9a89f36bef66d12a0d3d7a6b9d8adb |
| [1.80 mm base coupon](../../Mechanical/Fit/Joint%20coupon/Base%20coupon.kicad_pcb) | b71d5493c7cb7a3f09a051df65dc22a25d929253d9b769fc468f7798354b8dcf |
| [2.30 mm base coupon](../../Mechanical/Fit/Joint%20coupon/Base%20coupon%202.30%20mm.kicad_pcb) | 06af4d1c9b147da0b01bfe30e11473c4e18dd91b94d81f04eb3ca4bbbd2e44fc |
| [Upright coupon](../../Mechanical/Fit/Joint%20coupon/Upright%20coupon.kicad_pcb) | 326118437cc565f6a0bcf17048a569c1b0471ed412acdd71cc061d20d0229ad3 |
| [Upright coupon local rule](../../Mechanical/Fit/Joint%20coupon/Upright%20coupon.kicad_dru) | 2a69294448b1abbe492907eb3e1cefc66e05fc3ba2f0a0a06d8c4a0e4f10ba94 |
| [Factory BOM](../../Motherboard/Factory%20BOM.csv) | f029ff156b8cc2445d525ee522ee405981e6a7bf61c5d363d333520b161ced77 |
| [Factory CPL](../../Motherboard/Factory%20CPL.csv) | d0dec0f5a70a6d99eb54fc88b5b3ac94272d625f6bfffc3ae2f70ad7dc504d5a |
| [Factory catalog audit](../../Motherboard/Factory%20cost.csv) | fa26d79b50314b60248e64909d89931a2e77d75552a32aa0374c70fa37682552 |
| [Hand BOM](../../Hand%20BOM.csv) | 4a2ec7a22c736590255ce0fbe5eb35375b42360bd7b12b9dce3ebc404fcee476 |
| [Custom hand fit microSD footprint](../Archive/Reviewed%20footprints/microSD_HC_Molex_47219-2001_Hand.kicad_mod) | 5265b517710428fa9cbaf018725e98f4907b6a5f70ef08c64f210488f3b74d33 |
| Installed KiCad microSD reference footprint | 24034fd5f02328bb1189f3d56230d69276583076c646149eea9270dbd76b7478 |
| [Motherboard assembly drawing](../../Motherboard/Assembly.pdf) | a5cbdc2cbf5a3d1e0c3cab9400a037080790e4b462768e996a22101ff6d8900a |
| [Daughterboard assembly drawing](../../Daughterboard/Assembly.svg) | beaaac5981aa5c3aa79b8f4482606fbaf12ce5588e9caf61beee7eac34aa0ff9 |
| [FDS100 manufacturer sheet, 0637-S01 Rev M](../../Mechanical/Detectors/FDS100/FDS100-Thorlabs-SpecSheet-RevM-2017-09-06.pdf) | 3a738203a65c1705c01d6926baaa652ae51a77bb045402455b24bdfdd70a97b3 |
| [FDS1010 manufacturer sheet, 2739-S01 Rev J](../../Mechanical/Detectors/FDS1010/FDS1010-SpecSheet-RevJ-2025-02-07.pdf) | 2ed1302a539797f6cab1710aa44f4d76053eded279206deb223011cd9ec1954c |
| [YXC exact manufacturer PDF mirror](https://xonstorage.z8.web.core.windows.net/pdf/yangxing_ot2ji1118192m_apr22_xonlink.pdf) | 146bffa47598128d6a591988eba9d8d5b5db027705beaa28c68253f16e7a2124 |
| [Bourns SRP5030T manufacturer PDF](https://www.bourns.com/docs/product-datasheets/srp5030t.pdf) | c52004cbb76ccf3275e5a94ca6c437fc5a0b81ca8c3643abf1fee902f83741d2 |
| [M2.5 Fusion archive](../../Mechanical/Rev%202%20M2.5/V6%20Rev%202%20Mechanical%20M2.5.f3d) | 3c42aa8e14cf4a13ac8a99dae442850c589a32133667a31512ed0f85bc5de9f5 |
| [M2.5 fit record](../../Mechanical/Rev%202%20M2.5/Fit%20record.md) | 6adb74a10794bc9664e6863953a3c00e9fcc9ed2162f135a76852476d8bc081c |
| [M2.5 release evidence](../../Mechanical/Rev%202%20M2.5/Evidence/Results.json) | 7e74ae2269a9a82b7c68ee8576bff97ab3b1c951024e7379fbf91bda5a9f48c3 |
| [M2.5 archive mesh exporter](../../Mechanical/Rev%202%20M2.5/Source/check25.py) | ab135999657d6cece2d90ab49a296c23cfa991095aed557dbaa6f58107a6e33f |
| M2.5 extracted optical mesh used for the screen | 05e4876a8d533a41b197877d6b7810d48c7ed5e4c60895ede60bed76d03ea829 |
| [Rev 1 formed lead and angle witnesses](../../Mechanical/Rev%201/Evidence/Results.json) | 8869be17fdd8f75cb0b9630405a6337e2c99d0eebda5f9b623b27e11265f6c74 |
| [Installed frame and iron profile constants](../../Mechanical/Fit/Source/dimensions.py) | e959d8e3d9b67a570dc5038159e2dc05606e926f60cf3df7af9246e95ea42da0 |

### Commands used for fresh PCB evidence

Run from the project root using a unique project scratch directory for board, project and local rule copies. The review used subprocess timeouts of 20 to 25 seconds per KiCad invocation. The following gives the command flags used, with destination paths shortened for replay. The position runs covered both boards, with and without the drill origin, and with the bottom X flag on the drill origin runs.

```sh
cli=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
ki_py=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3
work=$(mktemp -d 'Verification/Engineering studies/.08-replay.XXXXXX')
mkdir "$work/boards" "$work/gerbers" "$work/drills"
mkdir "$work/gerbers/aux"
cp -p 'Motherboard/Motherboard.kicad_pcb' 'Motherboard/Motherboard.kicad_sch' \
  'Motherboard/Motherboard.kicad_pro' 'Daughterboard/Daughterboard.kicad_pcb' \
  'Daughterboard/Daughterboard.kicad_sch' 'Daughterboard/Daughterboard.kicad_pro' "$work/boards/"
cp -p 'Mechanical/Fit/Joint coupon/'*.kicad_pcb \
  'Mechanical/Fit/Joint coupon/Upright coupon.kicad_dru' "$work/boards/"

"$cli" version
for name in Motherboard Daughterboard; do
  "$cli" sch export netlist --format kicadxml -o "$work/$name.xml" "$work/boards/$name.kicad_sch"
  "$cli" pcb export pos --side both --format csv --units mm \
    -o "$work/$name-page.csv" "$work/boards/$name.kicad_pcb"
  "$cli" pcb export pos --side both --format csv --units mm --use-drill-file-origin \
    -o "$work/$name-aux.csv" "$work/boards/$name.kicad_pcb"
  "$cli" pcb export pos --side both --format csv --units mm --use-drill-file-origin \
    --bottom-negate-x -o "$work/$name-mirrored.csv" "$work/boards/$name.kicad_pcb"
done
for board in "$work/boards/"*.kicad_pcb; do
  name=$(basename "$board" .kicad_pcb)
  mkdir "$work/gerbers/$name" "$work/drills/$name"
  "$cli" pcb export gerbers --precision 6 --no-protel-ext \
    --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,Edge.Cuts \
    -o "$work/gerbers/$name" "$board"
  case "$name" in
    *coupon*) "$cli" pcb drc --refill-zones --all-track-errors --severity-all \
      --exit-code-violations --format json -o "$work/gerbers/$name/drc.json" "$board" ;;
  esac
  case "$name" in
    *coupon*|Motherboard) "$cli" pcb export drill --format excellon --drill-origin absolute \
      -o "$work/drills/$name/" "$board" ;;
  esac
done
"$cli" pcb export gerbers --precision 6 --no-protel-ext --use-drill-file-origin \
  --layers Edge.Cuts,F.Cu,F.Paste -o "$work/gerbers/aux" "$work/boards/Motherboard.kicad_pcb"
cmp "$work/Motherboard-aux.csv" "$work/Motherboard-mirrored.csv"
```

I ran the disposable PCB harness with `"$ki_py" "$scratch/audit.py" "$scratch"` and `"$ki_py" "$scratch/detail.py" "$scratch"`. Schematic XML components were joined to BOM rows by inserting each distinct designator, then comparing MPN, source and footprint. For the CPL, each CSV value had to match the corresponding position export and the native footprint transformed to the auxiliary origin. The coupon graph joins track endpoints by (X,Y,layer), links the through via position across its four layers and attaches a land to track endpoints within its central copper region. Pair identity, expected layer and number marker were checked independently. Gerber aperture assignments came from ADD and aperture-select commands before D03 flashes. Rounded rectangle dimensions were derived from the four centers of the corner radii plus the radius. Negative test instances used the board copy and factory file copy described above. Native wx debug and PDF font configuration messages appeared. The numerical runs and visual renders completed.

### Reproduce the decisive pin 1 tower comparison

The temporary mesh derivative was copied from the M2.5 archive check's .work folder during the authorized overlapping verification. The mechanical session cleaned its own source .work folder after release. The rebuild procedure can recreate the mesh from the exact archived Fusion assembly in a separate copy, using the check25.py step. The fresh computations here used the frozen derivative from that step, outside the live Fusion document. The two full scratch sweeps were run with Blender background, factory startup, auto-execution disabled, a failure exit code and project-local user and temporary paths. The command below was also run with the minimal script that follows. Expected 64-sided surface intersections are 204 for tower 1, 197 for the shutter and zero for the shared lower holder. Pair counts are a triangulation diagnostic.

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup \
  --disable-autoexec --python-exit-code 1 --python "$work/pin1_witness.py" \
  -- "$work/optical_mesh.json"
```

```python
import json, sys
from math import cos, radians, sin, tau
from mathutils import Vector
from mathutils.bvhtree import BVHTree

mesh = json.load(open(sys.argv[sys.argv.index("--") + 1]))
names = ("Inverted tower 1", "Solder access shutter", "Shared lower holder")
axis_profile = ((0,.30), (4,.70), (8,1.15), (18,1.15), (26,3), (50,3))
N = 64
tip = Vector((62.25, -1.15, .65))
e, a = map(radians, (18, 36))
axis = Vector((cos(e)*sin(a), -cos(e)*cos(a), sin(e)))
u = axis.cross(Vector((0, 0, 1))).normalized()
v = axis.cross(u).normalized()
points = [
    tip + t*axis + (r+.25)*(cos(tau*j/N)*u + sin(tau*j/N)*v)
    for t, r in axis_profile for j in range(N)
]
faces = []
for i in range(0, len(points)-N, N):
    for j in range(N):
        k = (j+1) % N
        faces.extend(((i+j, i+k, i+j+N), (i+k, i+k+N, i+j+N)))
last = len(points)-N
faces += [(0,j+1,j) for j in range(1,N-1)]
faces += [(last,last+j,last+j+1) for j in range(1,N-1)]
tool = BVHTree.FromPolygons(points, faces, all_triangles=True)
results = {}
for name in names:
    xyz, fi = map(iter, mesh[name])
    body = BVHTree.FromPolygons(list(zip(xyz,xyz,xyz)), list(zip(fi,fi,fi)), all_triangles=True)
    results[name] = len(tool.overlap(body))
    print(name, results[name])
assert results["Inverted tower 1"] > 0 and results["Solder access shutter"] > 0
assert results["Shared lower holder"] == 0
```

