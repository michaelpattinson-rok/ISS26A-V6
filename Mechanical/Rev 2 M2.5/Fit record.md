# V6 Rev 2 mechanical fasteners

[Editable Fusion assembly](V6%20Rev%202%20Mechanical%20M2.5.f3d) · [Fastener drawing](Drawings/Mechanical%20fasteners.svg) · [Digital evidence](Evidence/Results.json)

Use **M2.5 at every V6 screw joint between mechanical parts**. Use **M1.4 × 5 mm wherever the screw goes through a PCB**, including the PCB support and holder feet. The provider MicroLab assembly supplies the guide and enclosure geometry. The [PCB mount drawing](../Rev%202%20M1.4/Drawings/PCB%20mounts%20and%20screw%20stack.svg) covers the board drills and M4 upright slot.

## Installed hardware

| Joint | Quantity | Screw | Female thread | Nominal engagement | Tip past thread |
| --- | ---: | --- | --- | ---: | ---: |
| Tower to shared holder | 4 | M2.5 × 6 mm | Captive hex nut | 2.00 mm | 0.42 mm |
| FDS1010 sliding keeper | 4 | M2.5 × 6 mm | Heat set insert | 4.00 mm | 0.48 mm |
| Upper coupon yoke arm | 4 | M2.5 × 6 mm | Captive hex nut | 2.00 mm | 0.48 mm |
| Bench probe plate to nest | 2 | M2.5 × 10 mm | Captive hex nut | 2.00 mm | 0.46 mm |

The screws were modeled using a Ø4.50 mm by 2.50 mm head, Ø2.50 mm shank and a 2 mm hex drive. The nut reference is 5.00 mm across flats and 2.00 mm high. The driver approach gauge is Ø3.00 mm. The fit depends on the actual kit head and nut geometry. These stacks seat the head directly on the modeled surface. [Reference screw](https://eshop.wuerth.de/Hexagon-Socket-Head-Cap-Screw-ISO-4762-zinc-plated-88-steel-with-thick-layer-passivation-VZD-SCR-CYL-ISO4762-88-HS2-VZD-M25X8/41495258.sku/en/US/EUR/) · [Parts on hand](../../AlreadyHaveParts.txt)

The keeper uses a specified M2.5 heat set insert envelope, Ø4.0 × 4.0 mm, installed from underneath. The supplied frame 3MF has a Ø3.70 mm pilot. The assembly represents the seated insert. Source inserts to these dimensions and qualify the pilot on scrap PETG before seating one in a loaded frame. The inventory does not list these inserts. [Insert dimensional family](https://www.albanycountyfasteners.com/media/64/3d/5a/1764619189/heat-set-insert-specs.pdf?ts=1764619189#page=1)

## What changed at the stations

- **Coupon.** The previous lower screw axis cannot fit the stock M2.5 stack beside the ceramic. The lower arm now hooks beneath a frame ledge. The upper arm takes the M2.5 screw to the tower and locates the yoke and frame. Its head is recessed so the assembled cassette can move along the guide. The station stops retain the same sample height, active area coverage and thickness. Station 4 remains an empty control.
- **FDS1010.** The larger keeper screw moves to the edge opposite the lead exits. The guide in the printed frame allows vertical screw and driver access before loading the yoke or shell. The brass insert is inside the frame boss, and the tower wall remains opaque outside the keeper head relief.
- **FDS100.** Its keyed flange seat and screwless roof capture are used in this assembly. It seats before lead forming with the tower off. A separate flange clamp is a design proposal and its screw geometry still needs a local M2.5 fit check before release.
- **Bench fixture.** The M2.5 screws attach the mechanical FR4 probe plate to the nest. The board itself clamps through its existing M1.4 holes. Attach the PCB before bringing the probe plate forward.

## Assembly

1. Load the M1.4 board hardware and the four tower nuts with the shells removed. Join the boards in the holder and solder the 18 contacts with the tower shells and shutter off.
2. Fit the four keeper inserts into the frames. Insert the FDS1010s, seat the sliding keepers and drive their M2.5 screws from above. Slide in the yokes so their lower arms enter beneath the frame ledges. Use the matching station marks.
3. Seat the FDS100s. Form and solder both detector types with their bodies supported and the shells off. Seat the lead combs and opaque tape. Fit the shells from above, then install the four recessed side screws, the four tower screws, the shutter and upper restraint.
4. Outside the MicroLab, check the head seating and lead freedom. Check the installed travel and physical cap closure before accepting the build.

## Print files

| Parts | H2D plate | Supports |
| --- | --- | --- |
| Two inverted towers | [Tower plate](Print/M2.5%20inverted%20towers%20H2D%20PETG.3mf) | Off |
| Four frames, yokes and keepers | [Interior plate](Print/M2.5%20frames%20and%20yokes%20H2D%20PETG.3mf) | Tree supports |
| Shared holder and shutter | [Base and shutter plate](Print/M2.5%20base%20and%20shutter%20H2D%20PETG.3mf) | Off |
| Probe nest and practice bracket | [Bench and practice plate](Print/M2.5%20bench%20and%20practice%20H2D%20PETG.3mf) | Off |

Use the existing [upper PCB restraint](../Rev%202%20M1.4/Print/Removable%20upper%20restraint.3mf), [lead combs](../Rev%202/Print/) and [coupon samples](../Rev%202/Coupons/). The [fixture STEP](Fixtures/Upright%20bench%20fixture%20M2.5.step) includes the printable nest and a separate precision FR4 plate. The [fixture Fusion archive](Fixtures/V6%20practice%20and%20probe%20fixture%20M2.5.f3d) shows the hardware and the board references.

## Verified fit

- Fusion reopened 587 instrument solids, 11 fixture solids and both solids in the fixture STEP. The installed model and 124 sampled fit motions had zero positive overlaps. The motions include detector and yoke loading, formed wire envelopes, nut placement, screw insertion, driver approach and the M1.4 hardware paths.
- An intentional 0.24 mm uplift of each yoke met its lower hook ledge. The vertical guide accepts both loaded frames before the upper arm screws are installed. The installed upper arm heads extend to absolute Y 20.58 mm. The provider mesh found no intersections in 107,461 sampled full travel paths.
- No direct ray reached a detector in 45,648 closed shell trials. The open shell control admitted 14,701 rays. The test covers nominal straight rays and includes the new screw and shutter regions. Measure transmission and darkness on hardware.
- Bambu Studio sliced four H2D plates. The towers, base and shutter, and bench plate had zero support extrusion. The frame and yoke plate used the recorded tree supports. All 17 revised part meshes passed the closed edge test.

Bench checks still needed are actual kit heads and nut size, the driver, insert seating and pullout, nut retention, the hook and coupon fit after support removal, lead form and solder access, per station darkness and physical enclosure travel.

## Rebuild

Run from V6 with the installed tools and the running local Fusion bridge.

```sh
python3 'Mechanical/Rev 1/Source/fusion_run.py' 'Mechanical/Rev 2 M2.5/Source/build25.py'
python3 'Mechanical/Rev 1/Source/fusion_run.py' 'Mechanical/Rev 2 M2.5/Source/check25.py'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python 'Mechanical/Rev 2 M2.5/Source/mesh25.py'
python3 'Mechanical/Rev 2 M2.5/Source/slice25.py'
python3 'Mechanical/Rev 2 M2.5/Source/draw25.py'
python3 'Mechanical/Rev 2 M2.5/Source/record25.py'
```
