# V6 Rev 2 Mechanical

[Native Fusion archive](V6%20Rev%202%20Mechanical.f3d) · [Exploded boards and towers](Views/Exploded%20boards%20and%20towers.png) · [One station](Views/Coupon%20arms%20and%20FDS1010%20keeper.png) · [Installed in MicroLab](Views/Installed%20in%20MicroLab.png)

The two tower shells lower over four independent optical frames. Each frame includes the lower floor, the side loaded FDS1010 seat and the FDS100 flange seat. A shared lower holder locates both shells. The motherboard, upright, solder lands and provider registration carry over from the [Rev 1 assembly](../Rev%201/Fit%20record.md).

## Coupon and detector retention

- The rounded coupon slides into its yoke. The yoke carries staggered upper and lower arms, each with a side loaded captive M2 nut. A screw through the outside of the shell secures each arm. The lower arm takes M2 × 3 and the upper arm takes M2 × 4. A vertical shell rib keys the frame and closes off the coupon entry at the installed position. Tower and yoke carry the same station number and filled quadrant.
- The FDS1010 enters from the outside along the ceramic edges. Its stock leads travel through an open side slot. A second sliding piece with a closed eye captures the ceramic after seating. A low head M2 × 4 screw through the eye engages the heat insert in the frame without loading the ceramic. The modeled head is 1.50 mm high and 3.80 mm in diameter. The FDS100 keys onto its flange seat from above. Two features inside the roof restrain the outside of the flange above the seat.
- The sample envelope is 14.60 × 12.85 mm with 0.68 mm corner radii. The lower sample face remains at Z 13.03 mm. Thicknesses are 8.3785, 6.8551 and 7.9375 mm for stations 1 through 3. Station 4 is an enclosed, empty control. The loaded samples still cover the full 10 × 10 mm active footprint. Rounding and trimming change the total sample volume outside that footprint. [Coupon STEP models](Coupons/)

## Assembly order

1. Fit the shared lower holder, secure the upright against its round and slotted datums, then align and solder the 18 interboard lands with the towers and shutter off.
2. Install each keeper heat insert and load the two yoke nuts. Slide the FDS1010 into the bare frame, slide its keeper into the guides and tighten the keeper screw. Slide the sample into its yoke, insert the yoke from the outside and seat the FDS100 from above. Match the quadrant marks. Station 4 uses the open yoke.
3. Dry fit, form and solder the leads with the frame and ceramic supported. Fit the split combs and apply opaque tape to the existing ledges. Keep tape, solder fillets and excess lead length inside the modeled envelope. The frames remain tethered after soldering and require desoldering for removal.
4. Lower each shell over its two frames. Fit the top and bottom coupon arm screws from the outside, and secure each shell at the shared holder with the two retained tower screws. Fit the solder access shutter and upper restraint. On the bench, check the interboard joints and optical baselines before sliding the cassette into MicroLab.

## Digital checks

| Check | Observed |
| --- | --- |
| Editable archive | Fusion reopened 595 solids with matching names, face counts, volumes and bounds. The installed pair screen reported zero interferences. |
| Assembly motions | Zero positive overlaps in 42 sampled operations. These include loose FDS1010 with straight leads, keeper, FDS100 flange, both yoke nuts, coupon, populated yoke, shell loading, drivers, upper restraint and shutter. Translation steps were 0.25 mm for the loose station parts and at most 0.50 mm for the tower strokes. |
| Nominal fit allowances | 0.09 mm between the ceramic envelope and each end stop. 0.125 mm beneath the ceramic rail lips. 0.025 mm beneath the keeper eye at the rear ceramic corner. 0.09 mm between the upper flange and roof restraints. 0.13 mm at the yoke outer guide and 0.17 mm between the coupon and shell stop. |
| Provider guide | 101,937 sampled straight travel paths with zero intersections. The closest probed roof and floor gaps were 1.063 mm and 1.617 mm. The closest card guide lip gap was 0.123 mm. |
| Optical paths | Zero open direct rays out of 34,200 with the shells fitted. The same sample had 8,200 open routes with the shells removed. All nine straight internal rays per station cleared the geometry with the sample material omitted. |

The optical test counts unobstructed straight lines between sampled points. It does not measure reflection, PETG transmission or tape leakage. The guide uses the original provider mesh with the nominal registered pose. [Test inputs and evidence](Evidence/Results.json)

## Print preparation

- [Two inverted towers on one H2D plate](Rev%202%20Towers%20H2D%20PETG.3mf). Both shells print roof down with a 0.40 mm nozzle, black PETG, a 0.20 mm first layer and 0.10 mm subsequent layers. Bambu emitted 286 layers per tower and zero support moves. The largest individual bridge moves were 8.131 and 8.023 mm. [Tower roof toolpaths](Views/Tower%20roof%20toolpaths.svg)
- [Frames, yokes and keepers](Rev%202%20Frames%20and%20Keepers%20H2D%20PETG.3mf). A separate H2D plate includes all 12 interior pieces and removable support where the slicer calls for it. The [33 individual print models](Print/) passed the closed mesh edge check and also include the shared holder, restraint, shutter and combs. Clear any support from seats, nut pockets and rails before inserting detectors.

The remaining bench checks need physical parts. Confirm ceramic dimensions and the permitted lead bend, insert and screw engagement, coupon insertion force, support removal, roof opacity, tape adhesion and per station darkness. Verify the solder access and guide fit with the populated boards and the actual MicroLab.

## Repeat the digital checks

Run these from the V6 workspace. The Fusion runner uses the open desktop session.

```sh
python3 'Mechanical/Rev 1/Source/fusion_run.py' 'Mechanical/Rev 2/Source/build_rev2.py'
python3 'Mechanical/Rev 1/Source/fusion_run.py' 'Mechanical/Rev 2/Source/motion_checks.py'
python3 'Mechanical/Rev 2/Source/slice_towers.py'
python3 'Mechanical/Rev 2/Source/slice_inserts.py'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python 'Mechanical/Rev 2/Source/mesh_checks.py'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python 'Mechanical/Rev 2/Source/render_views.py'
python3 'Mechanical/Rev 2/Source/record.py'
```
