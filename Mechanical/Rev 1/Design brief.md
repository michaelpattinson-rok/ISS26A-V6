# V6 Rev 1 Mechanical

Build a new Fusion assembly in the existing V6 Fusion project. Use the routed boards and provider enclosure as fixed interfaces. The earlier cassette provides datums, assembly experience and clearance comparisons. Keep those files available alongside Rev 1.

### Reference geometry

Import the four enclosure bodies and PCB6019 host from the [registered host assembly](../MicroLab/MicroLab%20Host.f3d). Preserve the provider geometry and nominal seated pose. Use separate components for the enclosure, each populated board and each detector. Export fresh solids from the two current KiCad boards. Match board faces, edge cuts, plated holes, slots, connector key, joint lands, populated components, screw heads and solder protrusions. List missing package models and use dimensioned envelopes for fit. Use photographs for orientation and the dimensioned drawings for size. Record source, datum and uncertainty wherever physical fit depends on an assumed dimension.

| Interface | Starting geometry in mm |
| --- | --- |
| Card and upright | Motherboard length 112, guide lands 43.8 wide, reliefs 41.6 wide. Both boards are 1.6 thick. Upright solder face is negative Y. The 18 contacts begin at X 62.25 on 1.50 pitch. |
| Fixed mounts | Base bracket holes at X 55 and 95, Y ±4.1. Outer mounts at X 54 and 96, Y ±10.5. Upright lower holes at X 60 and 90, Z 4.55. Upper round hole and horizontal slot at X 50 and 101, Z 27. X is measured from the host nose and Z from the motherboard top. |
| Four paths | Detector centers at X 65 and 85, Y ±10.55. Keep the existing station and polarity map. Preserve the uncovered FAR sensor area beyond stations 3 and 4. |
| FDS100 | The drawing gives an 8.3 diameter can, 9.1 flange, 10.2 overall dimension across the tab, 3.5 height, 3.6 square active area and three 0.4 leads on a 5.1 pitch circle. Index the tab against the bottom view and verify each formed lead reaches the named PCB hole. [Drawing, page 3](../Detectors/FDS100/FDS100-Thorlabs-SpecSheet-RevM-2017-09-06.pdf) |
| FDS1010 | The package is 11.4 × 13.2 with a 10 × 10 active area and 1.2 overall thickness. The red 30 AWG wire is the anode. Model both stock and installed lead lengths. Measure jacket diameter, exit spacing and allowable bend near the ceramic on a sample. [Drawing, page 3](../Detectors/FDS1010/FDS1010-SpecSheet-RevJ-2025-02-07.pdf) |

### Printed assembly

Use PETG Basic Black. Join each pair of paths into one rigid tower with a continuous opaque divider and shared structural web. At each station seat the FDS1010 below the coupon and the FDS100 above it. Support the ceramic edges and metal flange. Keep the active faces, glass and wire bonds free of contact. Key the removable sensor retainers, coupon carriers and blank control so the assembly can be serviced one path at a time.

Print the lower bracket inverted. A broad flat face supports the first layers. Rounded rectangular feet take the existing motherboard fasteners, with short standoffs and printable gussets carrying the towers around the upright. Use M2 × 4 screws at the removable tower joints. Model the complete head, driver, nut pocket, engagement and tip travel before fixing boss depth. Keep the M2 × 8 locations where the existing board or bracket stack requires them. Use a removable upper cross bracket to locate both towers and trap their lids without loading the detector faces, thin roofs or PCB joint.

Give each path a continuous thin roof only over its useful aperture, with a thicker rim, sides, divider and floor. Prefer a lid printed roof face down so the thin region is laid directly on the bed. Start roof trials at 0.20, 0.40 and 0.60 mm using a compatible layer profile. Select the thinnest continuous specimen that meets both the dark response and handling tests. Use layer preview to check the actual number of lines and layers. Keep tape off the active aperture.

At each wire exit, use a split comb for strain relief, an offset passage with overlapping opaque lips, and an accessible flat shelf for black electrical tape. Leave room for the folded tape edge, trimmed wires and tools. A displaced tape edge should still face a baffle. Close coupon openings, the solder access window and empty station with stepped opaque plugs or lids. Retain a light barrier between neighboring stations through the full height.

### Assembly and acceptance

1. Trial the populated board pair, bracket and tower seats outside the host. Demonstrate the insertion order and access to every mounting screw, nut and all 18 solder joints. Show when the FDS100 leads are formed and soldered and when the lower detector tails can be inspected from below. Support detector bodies before bending or trimming leads.
2. Run installed interference and swept clearance tests with all four routes, eight detectors, retained coupons, wires, tape, fasteners and worst case component envelopes. Check both extremes of slot play, tool withdrawal, microSD lid opening, the full host insertion stroke, key seating, PCB edges and end cap closure. Record the limiting pair, location and clearance for each operation. Separate intended contacts from collisions.
3. Slice every printed piece in its documented orientation with supports disabled. Inspect islands, bridges, nut pockets, screw bores, thin roofs and layer adhesion at standoffs. Record the actual profile, minimum printed roof and wall, and longest bridge. Print representative roof, wire exit, seat and fastener samples for physical acceptance.
4. Screen outside entry and station to station light paths with the lid, drawers, tape and plugs installed. Test corners and oblique rays at every seam. On hardware, compare each detector's dark baseline and count rate against an opaque reference, then illuminate the roof, cable exits, seams and neighboring stations one at a time using visible and near infrared light. Repeat after removing and refitting tape and coupons. Record illumination, temperature and repeats. CAD ray checks cannot establish PETG transmission, pinholes or adhesive performance.

Deliver the reopened native Fusion assembly, individual support free print files, an installed and exploded view, and a short fit record. Keep measured results, CAD clearances, slicer results and pending hardware tests clearly identified. Use the [existing fit record](../README.md) as the comparison for any reduced clearance.
