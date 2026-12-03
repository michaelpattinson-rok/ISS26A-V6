# V6 mechanical files

[Assembly steps](Rev%203/Assembly.txt) · [Illustrated guide](Cassette.pdf) · [Dimensions, fasteners and fit](Rev%203/Fit%20record.md) · [Editable Fusion archive](../V6%20Rev%203%20Mechanical.f3d)

The [cassette fit project](../V6%20Mech.3mf) contains 29 parts on four black PLA plates. Use 0.4 mm nozzles and 0.16 mm layers. The [board print project](../V6%20PCB%27s.3mf) contains four plates for 0.2 mm nozzles, one each for the motherboard, upright, removable MicroSD reader model and card gauge. The [production plates](Rev%203/Print/) use black PETG. [Plate inventory and fasteners](Fit/Board%20replicas/README.md)

Start with the two root print projects for a presentation or cold assembly rehearsal. Use the black PETG production plates for darkness and jacket retention tests. Record the physical results on the workshop sheet below.

Use the isolated FR4 nose for the unpowered plug trial. The Rev 3 solder access checks give an assembly order for stations 1 and 4 and a service path for seam pins 1, 3 and 16. [Stage 3 measurements and fabrication file](Fit/Stage%203/README.md) · [Workshop sheet](Fit/Stage%203/Workshop%20sheet.md)

The underside seal trial uses four numbered frame and cap pairs. A separate station 1 frame and fork lower the FDS100 by 1.00 mm for comparison with the tallest coupon. Both H2D plates use black PETG at 0.16 mm. Physical fit and darkness are pending. [Fit archive, print plates and bench sequence](Fit/Underside%20seal%20and%20spacing/README.md)

<details>
<summary>Earlier cassette geometry and fit records</summary>


[Current Rev 3 Fusion assembly, printing and fit](Rev%203/Fit%20record.md) · [Rev 2 assembly and M2.5 hardware](Rev%202%20M2.5/Fit%20record.md) · [M1.4 PCB mount drawing](Rev%202%20M1.4/Drawings/PCB%20mounts%20and%20screw%20stack.svg) · [Rev 2 optical stack](Rev%202/Fit%20record.md) · [Rev 1 cassette and fit record](Rev%201/Fit%20record.md)

[Native Fusion assembly](Fit/ISS26A%20General%20Fit.f3d) · [Assembly views](Fit/Assembly.png) · [Motherboard stations](Fit/Motherboard%20holes.png) · [Upright holes](Fit/Daughterboard%20holes.png)

The general fit dimensions below document the earlier cassette and its M2 PCB hardware. Use the M1.4 PCB mount drawing above for the drilled boards.

The two 1.6 mm boards meet at a right angle. The black PETG bracket and tower screws support the upright before its 18 contacts are soldered. A lift out shutter on the negative Y side exposes the joint and is captured by the cover. The motherboard retains the 112 mm guide profile, 43.8 mm across the three guide lands and 41.6 mm through the reliefs.

### Mounts and stations

Dimensions are in millimetres. X starts at the host nose, Y at card center, and Z at the motherboard top. The nose faces left in both drawings.

| Feature | Installed datum |
| --- | --- |
| Upright | Main panel X 47 to 98, Z 2.4 to 36.4. Its tongue between X 61.25 and 88.75 seats at Z 0. A short ear at X 98 to 104 and Z 23.5 to 30.5 brings the maximum width to 57. |
| Solder row | Contact 1 is at X 62.25. The remaining 17 follow at 1.50 pitch toward the far end. Solder the negative Y face to the top of the motherboard. |
| Bracket | Four M2 × 8 screws at X 55 and 95, Y ±4.1, enter from below. Two M2 × 8 screws through the upright at X 60 and 90, Z 4.55, enter from negative Y. The spine runs behind the joint. |
| Upper tower ties | Two M2 × 8 screws at Z 27. X 50 uses a Ø2.2 round hole and X 101 uses a 2.8 × 2.2 horizontal slot. The tower shoulders support the back of the board and the nuts sit on positive Y. Center the slotted fastener before snugging it. |
| Tower feet and cover | Four M2 × 8 screws enter from below at X 54 and 96, Y ±10.5. Four M3 × 8 screws retain the cover at the top. |
| Detector seats | Stations 1 and 2 are at X 65, stations 3 and 4 at X 85. Y alternates −10.55 and +10.55. Each coupon sits between an upper FDS100 and a lower FDS1010. The FAR thermistor area remains at X 104 to 110, Y −17.8 to −11.8. |

The upper lead groups center at X 60.5, 69.5, 80.5 and 89.5, Z 32.1. Each has three Ø0.8 holes at 2 mm pitch. The lower ceramic leads turn toward the center web and pass through two Ø0.8 holes at 2.54 mm pitch. Their land centers are at X 73.2 for stations 1 and 2 and X 76.8 for stations 3 and 4. The modeled lower wires use a 0.70 mm jacket, 5 mm exit pitch and 1.6 mm forming radius. Measure the supplied detectors, trial the opaque strain relief and check solder access. [Detector package drawing](Detectors/FDS1010/FDS1010-SpecSheet-RevJ-2025-02-07.pdf)

### Assembly

For the current board pair, inspect the clean factory assemblies on the bench, then join them in the holder with the shells, shutter and detector frames removed. Fit the supported detectors after inspecting the 18 solder fillets. [Current assembly order](Rev%203/Fit%20record.md#assembly) · [Electrical receiving checks](../Control.md#assembly-and-power-checks)

**Earlier general fit procedure**

1. Hand assemble and electrically check the upright in the [bench fixture](Fit/Bench%20fixture.md). Fit the motherboard electronics, bracket and towers outside MicroLab. Leave the shutter and cover out. Lower the supported upright and its upper detectors into the towers, using the split combs around the leads.
2. Start both lower screws and both upper ties. Seat the tongue squarely against the motherboard, gently snug the hardware, and inspect all 18 pad pairs for alignment. Work through the open side. Tack the end contacts, recheck seating, then solder the remaining contacts. Inspect the heels, check continuity to the intended end terminals and check adjacent signal isolation. Verify ground using the electrical map because nine contacts share ground by design.
3. Support and seat each lower ceramic, feed the formed leads down its passage and solder the tails from below. Verify polarity against the station square. The side window also provides modeled rework access with all four lower detectors installed. Trial the actual iron, wick and board cleaning method on the [joint coupon](Fit/Bench%20fixture.md) before soldering the instrument.
4. Fit the four coupon drawers and check their travel. Stations 1 through 3 use the 8.38, 6.86 and 7.94 mm reference samples. Station 4 is empty. Lower the shutter into its guides and install the cover. Check light leakage at each lead exit, the shutter, drawers and cover before sliding the board into the host. [Coupon reference](V5%20Reference/R45-ASSEMBLY-PLAN-FINAL-r4.md)

### Verification

The earlier general fit Fusion assembly reopened with all 110 solid volumes matching. Its installed intersection check found no overlapping solids. The 28 sampled insertion and withdrawal paths include the board, tower and bracket screws, drivers, drawers, lid and shutter. The separate iron check clears a tip, shank and 6 mm diameter barrel at each contact with a 0.25 mm radial allowance. It includes installed fasteners, ceramic packages and formed wire gauges. The approach angles are per contact, measured from horizontal; yaw rotates toward positive X from negative Y. [Tool envelope and angles](Fit/Source/dimensions.py) · [Motherboard component check](../Tools/check_joint.py)

The raised bracket span clears the C73 and R76 courtyards. Across the motherboard footprints under printed parts, the limiting overhead allowance is 0.40 mm at the shutter. The expanded upper pockets leave 0.50 mm for the limiting solder envelope at C103 when centered, or 0.30 mm after the full 0.20 mm lateral slot play. The minimum amplifier body reserve is 1.10 mm. The socket lid service volume clears the printed parts.

The independent mesh check matched the mounting and detector drills, end slot and visible contact row. Ninety front sight lines from the joint pass through the open window and intersect the installed shutter. At four sampled host sections the floor and roof margins were at least 1.65 and 1.15 mm respectively. These checks use nominal geometry. Probe landing repeatability, hot iron and wick access, print tolerances, opacity, lead fatigue, fastener retention and actual MicroLab seating require hardware tests. [Fit check](Fit/Source/check_fit.py) · [Host template](MicroLab/ISS300_Exp_Template.step)

</details>
