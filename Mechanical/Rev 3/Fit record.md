# V6 Rev 3 mechanical fit record

## Assembly at a glance

Join and inspect the boards in the open holder. Prepare each detector frame, lock it to the holder, then solder its leads. Fit all upper lead caps after solder inspection. Seat the tower shells before installing the shutter and upper restraint. The bench sheet includes the 18 contact inspection record, shell lift trial and light test for all eight detectors. [Bench sequence and inspection record](Assembly.txt) · [Detailed assembly and lead forming](#assembly) · [Assembly stage clearances](#assembly-stage-checks) · [Screw sizes and quantities](#installed-parts-and-fasteners)

[Open the Fusion design](https://warriorlife196.autodesk360.com/g/projects/202611291175906531/data/dXJuOmFkc2sud2lwcHJvZDpmcy5mb2xkZXI6Y28uT21WbWJpcnlRTkM4enBaRWxyZDVJZw/dXJuOmFkc2sud2lwcHJvZDpkbS5saW5lYWdlOjJ1alpqcFFOU0p5LWs3T0g1TWp2eXc) · [Cloud and archive comparison](Evidence/Fusion%20project.json) · [Editable Fusion archive](V6%20Rev%203%20Mechanical.f3d) · [Individual models and H2D plates](Print/) · [Native assembly and section views](Views/) · [Measured digital evidence](Evidence/Results.json)

Two removable black PETG towers enclose four wired stations. The negative Y tower covers stations 1 and 3. The positive Y tower covers 2 and 4. Both detector windows face the lid. A single 1.60 mm wide, 1.20 mm deep bridge spans each frame along X and widens around the upper flange. Its normal projection adds 18.26 mm² of plastic over the 100 mm² lower active square. The Rev 2 deck added 41.4 mm². The upper package, fasteners, corner supports and samples have separate entries in the material path check.

## References and editing

The root [Fusion archive](../../V6%20Rev%203%20Mechanical.f3d) is the project entry point. The revision archive linked above is the copy used for the comparison with cloud version 5. The reopened cloud design and that archive matched for all 29 printed components by name, solid volume, bounds and face count. They also matched for station parameters, engraved text and reference component identities.

**Assembly update, 1 December 2026.** The CAD inventory below describes the captured STEP models. For the build, JLCPCB fits J4 and L1 on the motherboard and 15 rear parts on the upright. Use the [current assembly register](../../Verification/Results/Assembly%20register.csv) for each footprint.

The motherboard and daughterboard come from fresh populated KiCad STEP exports with mask, pads and current silk. The STEP imports contain 1,958 and 505 bodies respectively, including lettering and surfaces. All 221 motherboard factory placements and 29 upright placements were reconciled individually.

The motherboard has 211 imported package models. F1, U1 through U6, U43, U44 and Y1 have courtyard clearance envelopes. All 29 upright packages have imported models. RT1 and RT2 also carry conservative clearance envelopes around their imported packages. Of the four hand fitted motherboard components, J1 uses the registered keyed plug, L1 uses its imported package, and the J4 card socket and U41 PhotoMOS use closed package envelopes. The eight hand fitted detectors have separate package and conductor solids. Envelope heights for U41 and Y1 are 2.40 and 1.35 mm including modeling margin.

The native evidence identifies the representation of every placement and the pad, mask and legend geometry on each face. [Panasonic relay](https://industry.panasonic.com/ap/en/products/control/relay/photomos/number/aqy410s) · [YXC package drawing](https://xonstorage.z8.web.core.windows.net/pdf/yangxing_ot2ji1118192m_apr22_xonlink.pdf#page=3)

The motherboard, daughterboard and MicroLab Host are separate Fusion components. Expand MicroLab Host to select its guide, three covers and provider electronics. All 98 original host solids kept their registered world position. The 18 interboard contacts match by pin, net and installed X. Five void samples and four surrounding laminate samples confirmed each of the twelve mounting bores in the imported native board cores. Upright M3 is the round Ø1.60 mm datum. M4 provides 0.60 mm horizontal travel in a 2.20 × 1.60 mm slot. Both optical center sections are under Analysis. The outward facing tower marks read upper left, upper right, lower left and lower right for stations 1 through 4. The PCB native files and Rev 2 archives are independent of Rev 3.

Change the station thickness under **Modify > Change Parameters**. The specimen and its four corner stops follow the station thickness parameter. The empty control has its own stop height and no specimen body. After changing a dimension, check the complete stack and regenerate affected prints. The supplied meshes and plates represent the values below.

| Station | Center X, Y (mm) | Material | Parameter | Nominal mm |
| --- | --- | --- | --- | ---: |
| 1 | 65, −10.55 | PP | `S1_coupon_thickness` | 8.3785 |
| 2 | 65, +10.55 | SPECTRUM HDPE | `S2_coupon_thickness` | 6.8551 |
| 3 | 85, −10.55 | NEAT HDPE | `S3_coupon_thickness` | 7.9375 |
| 4 | 85, +10.55 | EMPTY CONTROL | `S4_control_pocket_height` | 8.3785 |

Each outer wall shows a square station diagram beside the material name. Stations 1 through 4 read `PP`, `SPECTRUM HDPE`, `NEAT HDPE` and `EMPTY CONTROL`, respectively. Regenerating the four engravings from source reproduced both saved tower solids. [Negative Y face](Views/Tower%20markings%201%20and%203.png) · [Positive Y face](Views/Tower%20markings.png)

The mass series reference supplies the centered 15.50 × 15.50 mm octagon with 3.00 mm corner chamfers. Its lower face is at Z 13.03 mm, 2.93 mm above the lower active face. All three specimens cover the 10 × 10 mm lower area. Each pocket has a diagonal lower shelf and upper lip with 0.18 mm nominal vertical clearance. The fourth lower support is relieved by 0.07 mm. The rail screw sits outside the material. Actual outline, thickness, mass, flatness and corner finish require measurement.

The upper header sits at Z 25.00 mm. The model places the front window surface at Z 28.47 mm, with a Ø5.8 mm opening. The 3.6 × 3.6 mm sensitive square shares the lower detector axis. The manufacturer's package drawing does not establish a measured location for the buried die. The modeled flange rests on a 0.29 mm nominal radial ledge. The fork clears the can by 0.14 mm radially and the flange by 0.15 mm axially. Measure both metal diameters, print error, tab fit and retention with a dummy before forming actual leads. [FDS100 package drawing](../Detectors/FDS100/FDS100-Thorlabs-SpecSheet-RevM-2017-09-06.pdf)

## Installed parts and fasteners

There are 29 individual prints. The five shared parts are both twin chamber shells, the combined lower holder and PCB bracket, the upper restraint and the solder shutter. Each of the four stations has six parts. These are the frame with integral bridge and two fixed corner pockets, flange fork, ceramic keeper, two finger coupon rail, upper lead cap and lower wire cap. The fork secures the can during forming. Opaque tape secures the lead caps at their shoulders. The roof locates on the holder independently of the detectors.

| Joint | Quantity | Kit screw | Female thread | Nominal seat Z (mm) |
| --- | ---: | --- | --- | ---: |
| Motherboard feet and bracket, upright bracket and restraint | 12 | M1.4 × 5 mm | M1.4 nut | PCB drawing |
| Tower to holder | 4 | M2.5 × 6 mm | M2.5 nut | 9.18 |
| Frame to holder | 4 | M2.5 × 6 mm | M2.5 nut | 9.20 |
| Upper flange fork to frame | 4 | M2.5 × 6 mm | M2.5 nut | 27.73 |
| Lower ceramic keeper to frame | 4 | M2.5 × 6 mm | Ø4.0 × 4.0 mm M2.5 insert | 10.36 |
| Coupon rail to frame | 4 | M2.5 × 6 mm | M2.5 nut | 19.53 |

One instrument takes twenty of the forty listed 6 mm M2.5 screws and sixteen M2.5 nuts. Four heat set inserts are additional stock to confirm. The seated insert is modeled at Ø4.00 mm. Each frame print has a Ø3.70 mm pilot. The kit also lists forty M2.5 × 8 and thirty M2.5 × 10. The separate Rev 2 probe plate uses two of the 10 mm screws. All twelve fasteners through the production boards still take M1.4 × 5. The near and far tower screw axes moved to X 50.70 and 99.30, at absolute Y 11.65. The holder and shells must come from the same revision.

Nominal thread engagement is 2.00 mm for each nut and 4.00 mm for each insert. Screw tips extend 0.42 mm past the tower nut, 0.50 mm past the frame nut, 0.52 mm past the fork and rail nuts, and 0.48 mm past the keeper insert. The native evidence records the complete screw and nut loading checks. The CAD gauges use a Ø4.50 × 2.50 mm head, 5 mm nut across flats and 32 mm of exposed Ø3.00 mm driver shank above the head. Use a measured slim bit and verify the kit drive, nut thickness, engagement and bottom clearance before tightening. [PCB mounting drawing](../Rev%202%20M1.4/Drawings/PCB%20mounts%20and%20screw%20stack.svg)

## Assembly

1. Fit the four lower inserts from below. Load the holder's frame nuts from the nearest X end and the tower nuts from the outside in Y. Fit motherboard H1 through H8 and upright M1 and M2 to the common bracket with M1.4 × 5 mm hardware. Solder, clean and inspect all 18 interboard joints while the shutter, shells, upper restraint and station frames are off. The nine signal readings and common ground reading on the populated boards complement individual visual inspection of every fillet. [Isolated practice coupon checks](../Fit/Joint%20coupon/README.md) · [Instrument meter points](Assembly.txt)
2. Slide the lower ceramic into its seat with its original red and black wires straight. Fit the keeper and its vertical screw before the sample, upper hardware and rail nut restrict access. Support the terminations, then form the two jacketed wires into the lower channels. Each 90° turn bears on the insulation. The split guide has a Ø0.87 mm passage around the nominal Ø0.70 mm jacket. The tape bonds the jackets to the fixed shoulder when the lower cap is fitted in step 4.
3. With the frame supported, seat the lid facing FDS100. Engage its tab, fit the flange fork from the X end and drive the fork screw against the frame stops. Support the three factory legs at the seals. The modeled routes leave 1.25 mm straight at the header, turn below it, and approach the board in separate lanes. Pin 1 goes to A, pin 2 to case ground G and pin 3 to K. The nominal lengths including tails are 19.80 to 28.44 mm, within the 38.1 mm stock. At stations 1 and 3 the grounded case lead goes around the upper active footprint. The upper anode routes retain the same shape. The smallest nominal clearance between bare legs is 0.638 mm. All twelve upper legs clear the 3.6 × 3.6 mm normal projection of the upper active area in exact CAD. The lower factory wires use about 12.70 mm including the stripped tail. Trim after dry fitting. [Detector pad map](../../Daughterboard/README.txt)
4. With the shell off, support the sample by hand as it enters. At an 8 mm outboard offset both loading ledges support the coupon, and both continue supporting it to the seated position. Slide it to the stops, insert the rail nut from outboard, engage the rail and tighten its vertical screw. Fit the same rail in the empty control. Support the populated frame while presenting its upper legs to the upright. Slide the lower wire cap onto the jacket channels from the X end and tape its underside while the frame is accessible. Park the lower flexible tails, feed them down through the motherboard, then seat and lock the frame before soldering either detector. Inspect the upper opposite face and the lower underside. Frame removal after soldering requires releasing those leads.
5. After inspecting all the detector joints, slide each upper lead cap horizontally toward the board from the outer side of its frame. Tape across the cap and the fixed shoulders. With both caps on each frame, hand seat and lift each shell over its two wired frames. Compare the leads and tape with their positions before closure. Refit and fasten the shells, seat the shutter, then install the upper restraint with its M3 round datum and M4 slotted mount. Both take M1.4 × 5 mm hardware.

## Digital checks and bench work

The reopened Fusion model was used to screen installed solid pairs, shell travel on both sides, detector and coupon insertion, keeper and rail insertion, screw and nut loading, insert seating, driver access and four corner capture. Editing each station parameter by 0.25 mm moved its stops by the same amount. All three specimens grew by 0.25 mm during the test and returned to nominal. The four engraved names stayed fixed.

The installed Fusion screen checked 118,552 body pairs. The 34 motion studies covered 323 sampled positions, including the loaded frames, both lead caps and the shutter. Both towers completed their sampled vertical stroke. Across the loaded stations, two supporting ledges contacted the coupons throughout the last 8 mm of insertion. Both guide caps closed with the routed conductors present at each station. The shutter cleared both populated boards with the shells installed. All twelve corner lips contacted their specimens at an intentional 0.23 mm lift. The provider STL returned zero intersections in 252,743 sampled travel paths, including the imported PCB package envelopes.

The directional direct light screen used both upward facing detectors, including the adjacent path, roof, screw wells and board seams. The closed geometry admitted zero of 26,856 direct rays. Removing the towers admitted 11,646. For the separate particle material inventory, nine normal entrance paths per station intersected the PETG roof and FDS100 window. Between the detector faces those paths intersected the upper metal header and, at stations 1 through 3, the specimen. Ground and signal leads can enter oblique paths.

The tape removed case also admitted zero direct rays. The screen only sampled sources above each upward facing detector plane. Its underside and lower wire exit source group contributed **zero tested rays** for both detector families. Printed wall transmission, reflected light, tape adhesion and as fitted seams need the localized lamp and opaque cover trials in the bench sheet. The open model is a geometry control. Establish an optical response separately for each real detector. [Ray selection](Source/mesh3.py) · [Physical light test](Assembly.txt) · [Station 1 electrical capture conditions](../../Verification/Electrical/Improvement%20review/Station%201%20bench.md)

Read from each outer face, the four square diagrams match the PCB. In the slice, four samples near each cell center measured 0.28 mm of recess in the marked quadrant and zero in the other three. A 0.10 mm face grid found at least 1.14 mm of material behind the station engravings. The rail nut pockets have tapered outer walls reaching absolute Y 20.34 mm. Nine normal sections per pocket measured 0.79 mm of material over the pocket. The shutter rebate clears the lower edge. Exact counts and individual witnesses are in the [evidence record](Evidence/Results.json).

All 29 individual meshes share indexed vertices across adjoining faces. Every edge belongs to two oppositely directed triangles. The four sliced projects retain that connectivity for all 29 embedded meshes. Both towers share one inverted H2D PETG plate. The frame plate, retainer and guide plate, and holder and closures plate carry the other 27 parts. The actual extrusion covers the 0.20, 0.30 and 0.40 mm roof layers, both bridge necks, all 16 corner lips, both chamber dividers and the four rail pocket walls at the sampled locations.

The engraved side view compares the CAD recess on the left with the sliced outer perimeter on the right, in station order from top to bottom. On the 0.10 mm sampling grid, 6,234 of 6,234 engraved points in the material names and square diagrams showed at least 0.09 mm of recess in the modeled bead surface. Across the four former thickness fields, all 20,672 sampled points were flat in both CAD and the slice. Fine strokes appear wider in the slice. Check legibility on black PETG under actual lighting. [CAD and sliced engravings](Views/CAD%20and%20sliced%20tower%20engravings.png) The modeled roof over the upper windows is 0.40 mm. [H2D plates](Print/)

Physical checks remain for the kit hardware, lead bend radius and tooling, hand and iron access with the last station installed, upper slot travel, printed bridge stiffness, hook and lip retention, tape adhesion, black PETG transmission, interstation pickup and actual MicroLab retention. Compare each station's illuminated and dark response under controlled light, temperature, bias and SD activity. Quantify clamping and sample motion under representative loads. Electrical noise, dark current, particle efficiency and mechanical holding force require instrument measurements.

The soldering screen used the project's 50 mm tapered iron envelope, 0.25 mm radial allowance and 0.5 mm samples along its axis. It found an approach for all twelve upper joints with the opposite frames present, all eight lower tails and the 18 interboard lands with the frames off. The tightest is the station 4 FDS100 anode beside daughterboard C301. Its modeled tip clears the package envelope by 0.254 mm, leaving 0.004 mm beyond the allowance. Practice that joint with the actual iron before installing detectors. Wick and hot tool behavior still require a physical trial.

### Assembly stage checks

On 1 December a separate check used the saved Rev 3 bounds to cover hardware omitted from the original shell travel and solder access screens. These figures are geometric lower bounds for the indicated parts in their nominal positions.

| Assembly stage | What was compared | Nominal result |
| --- | --- | --- |
| Lower either shell vertically | Shell bottom against H1 through H8 and M1/M2 screws and nuts, plus four preloaded tower nuts | The shell bottom at Z 6.45 mm stands 0.168 mm above the highest lower upright nut at Z 6.28205 mm. The gap grows as the shell lifts. |
| Lower the second shell | Shell side against the two screws already installed on the opposite tower | At least 12.02 mm separation across Y in either order. |
| Solder the open board seam | All 18 recorded iron poses against the four frame nuts and four tower nuts preloaded in the holder | At least 2.73 mm beyond the inflated taper. The lowest bound is at J2 pin 2. |
| Solder the detectors with lower caps taped | All 20 recorded iron poses against the four lower caps and four tape pieces | The upper iron stays at least 23.53 mm above these parts. The lower iron stays at least 8.81 mm below them. |

The upper caps stay off until all detector fillets have been inspected. The original sampled solder screen recorded 0.0038 mm extra at the station 4 anode and 0.0058 mm at the station 1 case lead. In the later check against the fitted board models the continuous inflated taper touches C301 and frame 2 in those poses. Install stations 1 and 4 first. With the opposite frame absent, a tip normal to the upright reaches both fillets and clears the model even at 0.75 mm radial allowance. The six later upper joints clear with the opposite frame present. Check the real tip, wick, tape and driver on the workshop build. [Measured access and service order](../Fit/Stage%203/README.md)

All 18 J2/J1 net identities and X positions, and the bench sheet's remote meter terminals, also matched the two native KiCad boards. The Rev 3 seam poses apply to initial assembly in the open holder. Record loaded rework separately on a sacrificial assembly at contacts 1, 3 and 16. To repeat the geometry checks from V6, run `python3 "Mechanical/Rev 3/Source/check_assembly_stages.py"`. [Stage check](Source/check_assembly_stages.py) · [Soldering model](Source/solder3.py) · [Native board pin map](../../Motherboard/Parts%20and%20interfaces.md#direct-solder-joint)

## Rebuild

The production PETG set has four H2D plates. The twin tower plate uses shells 1 and 3 and 2 and 4. Use the separate root PLA project for the cassette fit trial. [Twin towers](Print/Rev%203%20Twin%20towers%20H2D%20PETG.3mf) · [Station frames](Print/Rev%203%20Station%20frames%20H2D%20PETG.3mf) · [Retainers and guides](Print/Rev%203%20Retainers%20and%20guides%20H2D%20PETG.3mf) · [Holder and closures](Print/Rev%203%20PCB%20holder%20and%20closures%20H2D%20PETG.3mf)

Run from the V6 root with the installed KiCad, Fusion, Blender and Bambu Studio. Keep the original release before regenerating. The source writes scratch files under this revision's `.work` folder.

```sh
python3 "Mechanical/Rev 3/Source/prepare.py"
"/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3" "Mechanical/Rev 3/Source/footprints.py"
python3 "Mechanical/Rev 1/Source/fusion_run.py" "Mechanical/Rev 3/Source/reference.py"
python3 "Mechanical/Rev 1/Source/fusion_run.py" "Mechanical/Rev 3/Source/fusion3.py"
"/Applications/Blender.app/Contents/MacOS/Blender" -b -noaudio --factory-startup -P "Mechanical/Rev 3/Source/mesh3.py"
"/Applications/Blender.app/Contents/MacOS/Blender" -b -noaudio --factory-startup -P "Mechanical/Rev 3/Source/solder3.py"
python3 "Mechanical/Rev 3/Source/slice3.py"
python3 "Mechanical/Rev 3/Source/layers3.py"
python3 "Mechanical/Rev 3/Source/slicefeatures3.py"
python3 "Mechanical/Rev 3/Source/boardcheck3.py"
python3 "Mechanical/Rev 3/Source/record3.py"
```
