# V6 Rev 1 Mechanical

[Native Fusion archive](V6%20Rev%201%20Mechanical.f3d) · [Bambu plate and toolpaths](Rev%201%20H2D%20PETG.3mf) · [Individual print models](Print/) · [Installed](Views/Installed%20assembly.png) · [Exploded](Views/Exploded%20assembly.png) · [Detector seats and joint](Views/Detector%20seats%20and%20joint.png)

The assembly shares the nose, center and motherboard top of the [registered MicroLab](../MicroLab/MicroLab%20Host.f3d). The [earlier fit assembly](../Fit/ISS26A%20General%20Fit.f3d) remains available. Fusion reopened 575 native solids with matching face counts, bounds and volumes. The local editable archive includes the station marks and revised tape seats. Fusion project version 1 predates those two changes. The source scripts regenerate the printed parts, assembly gauges and formed leads from the dimensions in this folder and the current KiCad placements.

## Parts and interfaces

- Fit print pieces in PETG Basic Black. The 0.40 mm lids represent the assembly position. Use the three roof specimens to establish the thinnest acceptable option before selecting a flight lid. The roof spans a Ø6.76 mm relief. The main divider between chambers remains opaque across the full coupon stack. The four mouths have distinct key locations. Station 4 uses the same closed path and a carrier without a coupon.
- The lower bracket builds inverted on its broad top face. Mount the eight lower bracket and tower standoff points using M2 × 8 bolts and nuts from below. Join each tower at two offset bosses with M2 × 4 screws from above. The head diameter in CAD is 3.80 mm, the driver bore diameter is 4.26 mm and the 1.60 mm captive nut is fully engaged at nominal length. The tower screw projects 0.15 mm through the nut and has 0.07 mm nominal blind tip reserve. Check actual screw length and bore depth on a printed part. The upper restraint traps the lids at their rims with 0.19 mm nominal vertical float. Its upright uses the existing round and slotted M2 × 8 points.
- KiCad supplied 212 motherboard component solids and 29 upright component solids plus both routed FR4 cores. The four housing bodies and 94 PCB6019 solids are from the registered Fusion archive. J1 is the keyed 34 position plug from the provider STEP. It preserves the provider cut at contact 17. The modeled envelopes use PCB courtyards and height allowances in mm. F1 is 3.05, J4 is 2.15, U1 through U5 are 1.05, U6 is 1.60, U43 and U44 are 1.05, and RT1 and RT2 are 1.10. RT1 and RT2 have no assigned STEP. The exporter reported missing models for the other ten parts. Connector seating, the MicroLab key and J4 hinge travel need the actual hardware. [J4 manufacturer reference](https://www.molex.com/en-us/products/part-detail/0472192001)
- Each FDS100 seat bears on the flange. The keyed tab is indexed to the bottom view. The lens faces the coupon and A, G and K land in holes 1, 2 and 3 on the installed board. Each FDS1010 presents its 10 × 10 mm active face toward the coupon. The ceramic edges carry the load. The nominal 0.70 mm wire jacket and provisional 5 mm exit pitch use a 1.40 mm first bend. The red lead reaches A on every station. The visible leads are formed and trimmed. Hidden stock bodies preserve 38.1 and 69.3 mm nominal lengths. [FDS100 drawing, page 3](../Detectors/FDS100/FDS100-Thorlabs-SpecSheet-RevM-2017-09-06.pdf) · [FDS1010 drawing, page 3](../Detectors/FDS1010/FDS1010-SpecSheet-RevJ-2025-02-07.pdf)

## Station identity and tape seats

Each keyed drawer and its matching tower wall carry the same raised digit and filled quadrant. Use the board convention when looking from the end opposite MicroLab. Station 1 is top left, 2 is top right, 3 is bottom left and 4 is bottom right. The 0.52 mm maximum relief sits on exterior faces away from the roofs, drawer sealing steps and wire exits. The two edge slopes accommodate the opposite print directions of the drawers and towers. Fusion mesh checks identified the correct cell on all eight marks. The combined slicer project retained the filled relief in five inspected outer wall layers per mark, with supports disabled. [Station identity views](Views/Station%20identities.png)

Both halves of each upper comb now share one nominal 5.08 × 2.34 mm flat adhesive face. The face occupies absolute Y 3.24 mm on either side of the upright. The lower split combs retain their 2.70 × 7.64 mm flat underside at Z 7.11 mm. The plane samples found backing in 96.4% to 97.9% of the modeled tape footprints. The lead openings account for the unsupported area. The modeled tape leaves 0.01 mm upper and 0.02 mm lower nominal gaps to the adhesive faces. Those gaps are CAD allowances. Check the actual adhesive contact, fold around the wire, peel and refit, and visible and near infrared leakage on printed parts. [Station and tape check data](Evidence/Station%20identity%20and%20tape.json)

## Bench assembly order

1. Dry fit the eight underside screws, four upright screws, captive nuts and four tower joint screws with unpopulated gauges. Bolt the lower bracket and the hand soldered upright to the motherboard. Align the tongue and all 18 contacts with the slot centered. Leave the towers and shutter off for soldering.
2. Trial all 18 solder approaches before fitting the detectors. Tack the end contacts, verify seating, then solder and inspect the row. Check continuity and adjacent isolation. Lower the two empty towers onto the bracket after inspecting the joint. Use the [joint coupon](../Fit/Joint%20coupon/README.md) to qualify iron, wick and cleaning access.
3. Seat one ceramic at a time with its active side up. Support the body while forming the red and black tails. Feed the wires between the two lower comb pieces, install the strain relief and apply black electrical tape to the ledge. Check the tail reach and solder from below while the assembly remains outside MicroLab. Inspect the tails before closing the station.
4. Load the keyed upper flange seat and the supported FDS100. With the lids off, form and thread the three wires through their matching holes before trimming. Check that the case tab enters its seat. Solder on the opposite face, examine the fillets and assemble the split upper comb. Cover the accessible ledge with a folded piece of black electrical tape. Keep it clear of the aperture and check that it remains behind the offset baffle if the edge lifts.
5. Insert carriers 1 through 3 and the matching blank control in slot 4. Seat the shutter under the negative Y tower. Load the four roofs face up in the assembly, lower the upper restraint with a 0.65 mm offset toward positive Y, slide it against the upright and snug the two upper screws. Check that the restraint overlaps the lid rims and leaves the detector windows and thin areas free of load. Keep the FAR sensor area open. Slide the completed board into MicroLab from the distal end. Close the cap only after verifying the physical key, seating depth and clearance.

## Digital clearance and light screening

| Check | Observed minimum or result |
| --- | --- |
| Seated assembly | Fusion found zero new instrument interferences in the checked pairs. The provider plug still overlaps the PCB6019 socket solid by 9.37 mm³ at the nominal pose. The model preserves that registered reference condition. |
| Straight travel in the guide | Zero hits across 69,639 surface and gauge paths. The top restraint has 1.06 mm to the roof near X 97.76 mm. M2 screw heads have 1.62 mm to the floor. The 1.6 mm card gauge has 0.123 mm to the lower guide lip. The earlier cassette had 1.15 mm roof and 1.65 mm floor reserve at its reported sections. |
| End cap and microSD | The distal cap has 5.98 mm axial reserve to the card. The conservative microSD hinge box has at least 5.95 mm to the printed bracket and about 5.47 mm to all checked structures. |
| Carriers, lids and upright | The four carrier sweeps have 0.11 mm sampled minimum clearance at the stepped mouths. The lids seat intentionally on the towers. The swept 0.65 mm offset drop and final slide clear in CAD. The upright worst case package screen leaves 0.62 mm at R104 against the restraint at both ends of ±0.20 mm slot play. |
| Closed light paths | 44,100 direct rays from seams, cable exits, neighboring paths and outside surfaces found no route to either active face. Complete removal of all tape also left zero direct paths in this nominal mesh. Removing the carriers opened 4,744 paths as a positive control. |

Fusion screened 93 operations. It cleared all 18 iron approaches before fitting the towers and all 18 nominal rework approaches with the detectors installed and the shutter removed. The initial assembly leaves 0.157 mm beyond the 0.25 mm radial tool allowance at contact 6 near R601. The loaded approach at contact 10 used 0.337 mm of space inside the conservative C622 envelope. Qualify the loaded approach with the actual tool and populated board before using it for rework. The socket volume is the only remaining positive overlap in the native sweep.

The guide test used the original provider tube mesh registered by the native bounds and guide opening. Scattering, PETG transmission and seal leakage still require hardware measurements.

[Clearance results](Evidence/Clearance%20checks.csv) · [Iron paths and witnesses](Evidence/Iron%20approaches.csv) · [Inputs and test data](Evidence/Results.json)

## Print preparation

Bambu Studio 02.09.02.62 sliced the 40 closed mesh models for an H2D with a 0.40 mm nozzle and PETG Basic Black on textured PEI. The profile uses a 0.20 mm first layer, 0.10 mm subsequent layers, three walls, 25% infill and no support extrusions. The smallest emitted wall line is 0.376 mm. The longest bridge move is 18.74 mm on tower 2. Bambu flags a floating cantilever on the combined plate. Inspect the tower seats and mouth lintels on a first print.

The 0.20, 0.40 and 0.60 mm specimens have continuous center toolpaths on one, three and five layers respectively. The four installed lids retain the 0.40 mm geometry until the specimen tests establish the final roof thickness. [Layer preview](Views/Roof%20toolpaths.png) · [Per part print checks](Evidence/Print%20checks.csv)

## Hardware checks still open

No physical parts were available for this check. Measure the actual FDS1010 jacket, exit pitch and permissible lead bend. Trial the formed leads, PCB thickness, solder fillets, 18 iron and wick approaches, fastener engagement, SD hinge and keyed insertion on the bench. Check loaded card retention and cap closure in a real MicroLab. The provider archive shows housing overlaps and leaves positive axial retention unresolved. [MicroLab retention notes](../MicroLab/MicroLab%20Mechanical%20and%20Retention%20Notes.md)

Print the three roof thicknesses and one representative example of each comb, detector seat and tower joint. Check bridge sag, nut insertion, bore roundness, first layer adhesion, opposing retainers and repeated coupon travel. For every channel, log detector dark baseline and count rate with an opaque reference, then illuminate the roof, seam, wire exit and adjacent station individually with visible and near infrared sources. Repeat after removing and refitting the tape and carriers. Record light level, wavelength, temperature and repeat count. Inspect pinholes, seam gaps and adhesive lift before deciding which roof to keep.

## Repeat the digital checks

Run these from the V6 workspace using the installed KiCad, Fusion, Bambu Studio and Blender. For the slicer preview, use a Python environment with Pillow.

```sh
python3 'Mechanical/Rev 1/Source/prepare_inputs.py'
python3 'Mechanical/Rev 1/Source/fusion_run.py' 'Mechanical/Rev 1/Source/build.py'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python 'Mechanical/Rev 1/Source/access_mesh.py'
python3 'Mechanical/Rev 1/Source/fusion_run.py' 'Mechanical/Rev 1/Source/fit_sweeps.py'
python3 'Mechanical/Rev 1/Source/fusion_run.py' 'Mechanical/Rev 1/Source/refine_loaded.py'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python 'Mechanical/Rev 1/Source/access_mesh.py'
python3 'Mechanical/Rev 1/Source/fusion_run.py' 'Mechanical/Rev 1/Source/fit_sweeps.py'
python3 'Mechanical/Rev 1/Source/slice.py'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python 'Mechanical/Rev 1/Source/identity_mesh.py'
python3 'Mechanical/Rev 1/Source/identity_toolpaths.py'
python3 'Mechanical/Rev 1/Source/identity_view.py'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python 'Mechanical/Rev 1/Source/light.py'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python 'Mechanical/Rev 1/Source/guide_mesh.py'
python3 'Mechanical/Rev 1/Source/record.py'
```
