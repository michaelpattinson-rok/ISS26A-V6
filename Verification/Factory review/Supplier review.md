# V6 factory review

Quote five motherboards and five uprights, 4 layer FR4, 1.6 mm, green mask, white silk, ENIG and lead free assembly. Populate two of each design. Supply three bare examples of each. The team fits 14 upright front parts, the detectors and two motherboard parts, then solders the 18 land joint. Please return marked CAM and placement previews, the component allocation, process selections, first article inspection coverage and the delivered quote before fabrication release. The panel drawing is the design reference for review. Factory acceptance and owner signoff are pending. [Panel review drawing](Panel%20review.pdf) · [Cost and purchasing split](../../Motherboard/Build%20budget.txt)

## Panel and placement approval

| Job | Factory fit, each | Leave for team assembly |
| --- | --- | --- |
| Motherboard | 223 top, including L1, J4, F1, RT1 and RT2. No bottom SMT. | J1 host header, U41 and D11/D12/D13/D14 FDS1010. Preserve both faces of the keyed host nose and the J2 solder lands. |
| Upright | 15 SMT on the back only. Check U11 and U31 pin 1. | All 14 front SMT parts, four FDS100s and the J1 solder lands. Keep the finished joint edge and cassette sliding edges clear. |

Review both [legend faces](Physical%20markings.md) at finished size in the fabrication preview. Confirm the hand site corners, key 17, seam numbers, rail labels and detector lead letters survive legend clipping.

Use the released BOM and CPL from each board folder. Show proposed panel rails, fiducials, tab positions, depanel method, orientation and resulting edge condition on the panel drawing. Put tooling on sacrificial material. Keep tabs, scoring, milling damage and residual nubs clear of the marked protected edges, keyed nose, detector lead slots and 18 lands. Keep production joint geometry and detector pads free of paste. The longer toe is a practice coupon only. Compare the top placement preview to two asymmetric native landmarks. Motherboard U6 and Y1 should appear at CPL (104.000, +1.100) and (101.500, −7.360) mm respectively, U6 rotated −90° and Y1 at 0°. For the upright compare both faces against the matching board view, including factory pin 1 on U11/U31 back and the empty U21/U41 front footprints. Confirm the viewer’s bottom side and rotation convention with the actual pad 1. [Motherboard BOM](../../Motherboard/Factory%20BOM.csv) · [Motherboard CPL](../../Motherboard/Factory%20CPL.csv) · [Upright BOM](../../Daughterboard/Factory%20BOM.csv) · [Upright CPL](../../Daughterboard/Factory%20CPL.csv)

**J4 MicroSD.** Fit Molex 0472192001, C164170, on top at CPL (36.500, −13.150) mm, 0°. Confirm pin 1, hinge orientation, eight contact apertures and four shell anchors in the placement and stencil previews. Its body clears the finished edge by 0.400 mm. Mark the rail, tabs and tool clearance and obtain approval before depaneling. Agree inspection of the concealed contacts. Check shell wetting, latch travel and a card write and read on the first article.

**L1 buck inductor.** Fit the exact Bourns SRP5030T-150M on the motherboard top. Inspect both reflowed terminations and verify the buck output under load.

**Upright M4 mounting slot.** M4 is a footprint reference for an M1.4 screw. The NPTH file uses a 1.60 mm cutter on a 0.60 mm horizontal path centered at packaged X101.00 Y−43.00 mm. Confirm a finished 2.20 × 1.60 mm oval and its tolerance in the returned CAM. JLC's published ±0.20 mm slot tolerance allows a width equal to the nominal screw diameter. Agree a minimum finished width against the measured screw, then check free entry and both adjustment limits on a bare board. [JLC slot capabilities](https://jlcpcb.com/capabilities/Capabilities) · [Bracket fit test](../../Mechanical/Fit/Stage%203/Workshop%20sheet.md)

## Parts to allocate

The 2 December 2026 check covers all 53 board order lines. Public stock counts parts in the catalog. The advance column counts pieces offered for preorder. The budget includes estimated process loss for two populated boards of each design. Obtain an order allocation and delivered price for both jobs. [Full parts check with live catalog links](Parts%20check.csv)

| Board and positions | Exact MPN | JLC code | Public stock | Advance | Budget |
| --- | --- | --- | ---: | ---: | ---: |
| Motherboard C602, C612, C622, C632 | C0805C103J5GACTU | C2167597 | 413 | 0 | 10 |
| Motherboard R410 | ERA-3ARB5901V | C3934671 | 0 | 0 | 5 |
| Motherboard C405, C406, C410, C413, C425 | GRM32ER71C226KE18L | C711059 | 0 | 0 | 11 |
| Motherboard U42 | LMR51610YFDBVR | C22428435 | 162 | 0 | 3 |
| Motherboard R411 | RT0603BRD072KL | C728588 | 4 | 0 | 20 |
| Motherboard R603, R613, R623, R633 | SCR0805J20M | C3017930 | 14 | 14 | 20 |
| Motherboard L1 | SRP5030T-150M | C1518025 | 0 | 0 | 13 |
| Motherboard RT1, RT2 | NTCS0805E3103FMT | C3195196 | 21 | 0 | 5 |
| Upright C103/C104, C303/C304 | C0805C229C5GACTU | C2172402 | 0 | 0 | 13 |
| Upright R103, R303 | CRCW080520M0JPEAHR | Await exact match | Unknown | Unknown | 10 |

Confirm usable stock and feeder loss first. For uncovered quantities, quote the full requirement for that MPN through global sourcing or accepted consignment. JLC separates its own inventory from global or consigned inventory for the same part. Preserve the rear input 10 nF C0G dielectric and the two distinct 20 MΩ MPNs. DigiKey lists the exact upright KEMET capacitor and Vishay resistor. Keep the loose hand assembly quantities separate. [JLC sourcing terms](https://jlcpcb.com/help/article/consignment-part-terms-conditions) · [KEMET 2.2 pF](https://www.digikey.com/en/products/detail/kemet/C0805C229C5GACTU/3522727) · [Vishay 20 MΩ](https://www.digikey.com/en/products/detail/vishay-dale/CRCW080520M0JPEAHR/3232299)

**22 µF supply capacitors.** DigiKey lists the specified Murata GRM32ER71C226KE18L as discontinued there. Murata GRM32ER71E226KE15L, JLC C21397, is a candidate with the same 1210 case, 2.70 mm maximum height, X7R dielectric and ±10% tolerance at a 25 V rating. JLC showed 73,440 available for preorder on 2 December. Murata requests consultation for aerospace use. [Original distributor listing](https://www.digikey.com/en/products/detail/murata-electronics/GRM32ER71C226KE18L/1033260) · [Murata candidate specification, p. 9](https://datasheet.lcsc.com/datasheet/pdf/e260ed09f17fa4c3c70af8bd58d1e74a.pdf?productCode=C21397#page=9) · [JLC candidate](https://jlcpcb.com/partdetail/GRM32ER71E226KE15L/C21397)

Scaling Murata's typical 25 °C bias curve to 22 µF gives about 35 µF across C405/C406 at 5 V, 21 µF at C410 on AVDD and 42 µF across C413/C425 on the card rail. The zero bias ESR curve reads about 3 mΩ per part at 1.1 MHz. These estimates exceed the TPS7A8101's 4.7 µF minimum on both LDO outputs. Check lot and temperature variation, buck response to a load step, and card rail inrush and settling before approving the change for the instrument. [Murata curves, p. 3](https://static.chipdip.ru/lib/973/DOC031973527.pdf#page=3) · [TI LDO limits](https://www.ti.com/lit/ds/symlink/tps7a8101.pdf#page=14) · [Buck output sizing](https://www.ti.com/lit/ds/symlink/lmr51610.pdf#page=19)

**F1 application review.** The 250 mA Littelfuse 0451.250MRL is available for assembly. Page 4 restricts aerospace use to applications expressly covered by applicable Littelfuse documentation. Obtain manufacturer documentation covering this use and program parts acceptance, or qualify a replacement. The datasheet’s 25% continuous derating gives 187.5 mA before temperature derating. At the historical 10.8 V low line and 85% efficiency, the detailed 250 mA card load case draws 185.3 mA through F1. The 500 mA case draws 326.3 mA and would exceed the screen if sustained. Verify the actual current waveform and fuse body temperature during cold start, sustained acquisition, card write bursts and restart. Compare steady current to the temperature curve and repetitive pulse energy and duty cycle to the manufacturer’s fuse selection limits. Verify clearance under an input fault within the approved protection plan. [Littelfuse 451/453 datasheet](https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533cd5cc-956c-4243-867f-6ab5a62f6ba1#page=4)

## Selective fill and copper caps on all five motherboards

Page 3 of the [panel and drill drawing](Panel%20review.pdf) identifies each selected hole in the packaged coordinate system. In the packaged **drill/place origin** plated drill file `Motherboard-PTH.drl` paired with the unmirrored X2 artwork, select all 20 holes of the Ø0.200 mm T1 component drill. Apply nonconductive epoxy fill and copper caps to the twenty selected plated holes, with the component pad surface planar for soldering. Retain the plotted back mask. Exclude the Ø0.250 mm routing vias, other plated holes and all unplated holes. The scope includes the two U40 holes outside the paste apertures. Please return a marked CAM view identifying the 20 sites before fabrication and process evidence before assembly obscures them.

JLC treats component holes separately from the ordinary via finish selector. Eighteen of these twenty drill disks intersect a top paste aperture. Obtain written acceptance of this exact drill group and the marked production file. If JLC cannot supply the process, hold the motherboard for a thermal footprint and stencil review. [JLC via and pad definitions](https://jlcpcb.com/help/article/pcb-via-covering)

| Package, pad, net | Count | Absolute KiCad editor X and Y, mm, Y increases down |
| --- | ---: | --- |
| U40 pad 25, RTN | 12 | At each X of 110.925, 112.000 and 113.075, apply Y of 106.775, 107.825, 108.875 and 109.925. |
| U43 pad 9, GND | 4 | (144.100, 86.500), (144.600, 85.875), (144.600, 87.125), (145.100, 86.500) |
| U44 pad 9, GND | 4 | (143.700, 98.750), (144.200, 98.125), (144.200, 99.375), (144.700, 98.750) |

The packaged motherboard artwork, drill file and CPL share the KiCad (100, 100) mm drill/place origin. Convert the editor coordinates in the table to the packaged file as (X − 100, 100 − Y). For example, the first U40 hit is X10.925 Y−6.775, the first listed U43 hit is X44.100 Y13.500 and the first listed U44 hit is X43.700 Y1.250. Check the drill tool definition, pad locations and 20 hits together if the factory regenerates or renumbers tools. [Verified drill registrations](../Engineering%20studies/02%20Fabrication%20artwork.md#factory-datum-and-selection-check) · [JLC plated over filled vias](https://jlcpcb.com/help/article/pcb-via-covering)

## Cleaning and first article

1. Agree the flux, cleaning and drying process and inspection coverage before reflow. These boards include sensitive high impedance detector and feedback nodes. Inspect both upright faces and all motherboard input stations for residue, solder balls and handling contamination. Protect the detector holes, joint edge and contact finishes during processing and depaneling. Document any residual flux or rework before delivery.
2. On the first populated example of each design, return top photos and upright back photos registered to the approved placement views. Inspect pin 1 on U6, Y1, U40, U43/U44 and the upright amplifiers, D40 cathode, wetting at both F1 and L1 ends and seating of RT1 and RT2. Check all 223 motherboard placements and all 15 back upright placements against the BOM and CPL. Provide X-rays for hidden motherboard joints, including U40, U43/U44 and U1 through U5. Record bridging, voiding and any rework against agreed assembly acceptance criteria. Identify each inspected board.
3. Check the 18 lands visually for a flat finish, the keyed nose and smooth cassette mating edges, and verify the empty hand sites. At receiving, the team verifies the thermal pad connections and absence of unintended shorts with the circuit topology in mind. It also checks keyed host fit, joint practice, dry and warm dark leakage, common CAL response and eight channel readout before fitting the instrument for flight. Supplier inspection and these bench records have separate signoffs. [Bench and fit gates](../../Control.md#assembly-and-power-checks)

**Provider answers before release.** Record minimum and maximum connector voltages, allowed source impedance, sustained current on each rail, allowable peak current and duration, power sharing with host services, permitted restart behavior and the usable event storage quota. The historical 2.5 W experiment figure needs confirmation for V6. On the first article, measure cold enable and loaded restart as well as card writes, then compare measured peaks and F1 temperature with the confirmed limits. [Power envelope and test points](../Engineering%20studies/04%20Power%20and%20protection.md)

The guide calls the input nominally 12 V, while the DEV1 drawing labels it 12.8 V. Obtain the hardware revision, usable rail range, contact current ratings, temperature and current limits for launch and operation, and allowed peak duration and duty cycle. Confirm the physical plug and socket drawing with key 17, permitted insertion depth and measured retention, and the provider export and restart behavior under its normal workload. The 4.2 W system number alone does not establish the experiment allocation. [MicroLab source register](../../Mechanical/MicroLab/MicroLab%20Electrical%20and%20Pin%20Reference.md)
