# V6 Rev 2 PCB mounts

[Editable Fusion assembly](V6%20Rev%202%20Mechanical%20M1.4.f3d) · [Mount drawing](Drawings/PCB%20mounts%20and%20screw%20stack.svg) · [Digital evidence](Evidence/Results.json)

This is the current Rev 2 mechanical assembly for the M1.4 PCB drills. The [earlier Rev 2 archive](../Rev%202/Fit%20record.md) records the optical stack and the original PCB hardware. The five KiCad board files supply the mounting centers and drills. The Fusion assembly contains fresh bare PCB solids exported from the two production boards and the existing component and solder models.

### PCB hardware

Use M1.4 × 5 mm screws and matching hex nuts at all PCB attachment points. The screw head bears on the finished board without a washer. The nominal 1.60 mm board and 1.65 mm printed seat put the nut 3.25 mm below the head. The 1.20 mm nut has full engagement, with 0.55 mm of screw beyond it. A 4 mm screw reaches only 0.75 mm into the nut and a 3 mm screw stops short.

| Assembly | Board references | Hole and nut access |
| --- | --- | --- |
| Upright bracket to motherboard | H1 through H4 | Ø1.60 nonplated. Load the nuts from the top. Drive the screws from below. |
| Shared holder feet to motherboard | H5 through H8 | Ø1.60 nonplated. Slide the two nuts at each end in from that end before fitting the holder. Drive the screws from below. |
| Lower upright | M1 and M2 | Ø1.60 nonplated. Load the nuts from positive Y. Drive from negative Y with the towers off. |
| Upper upright | M3 and M4 | M3 is Ø1.60. M4 is a horizontal 2.20 × 1.60 mm nonplated slot. Load nuts into the restraint while it is off the cassette. Drive from negative Y after seating the restraint. |
| Solder practice bracket | H1 through H4 on either base and H1 and H2 on the upright coupon | Ø1.60 nonplated. Mount either base from below and clamp the upright from the front. |
| Upright bench nest | M1 and M2 | Load the nuts from the back and clamp the board from the front before installing the probe plate. |

The M4 slot retains the original 0.60 mm center travel. Locate the upright with M3 first and leave M4 loose until the board sits flat. The near upper screw now passes through a small relief in tower 1's end wall. The tower joints, coupon arms, detector keepers and the probe plate hardware use their existing fasteners.

The CAD uses a 2.50 mm head and a 3.00 mm hex nut across flats, based on catalog families. The PCB attachment kit is identified by thread and length only. Measure its head diameter, height, drive and nut size before printing. The larger head clearance gauge was Ø2.75 mm by 1.20 mm. The driver gauge was Ø2.00 mm. The printed bores are Ø1.82 mm, and the nut pocket is 3.24 mm across flats. [Reference screw](https://www.accu.co.uk/phillips-pan-head-screws/65355-SIP-M1-4-5-A2) · [Reference nut](https://www.nbk1560.com/en-US/products/specialscrew/nedzicom/miniaturescrew/SHNS/SHNS-M1.4/)

### Print files

| Use | File |
| --- | --- |
| Shared lower holder and upper restraint | [Instrument supports H2D plate](Print/M1.4%20instrument%20supports%20H2D%20PETG.3mf) |
| Both inverted towers in one print | [Tower H2D plate](Print/M1.4%20inverted%20towers%20H2D%20PETG.3mf) |
| Practice bracket and bench nest | [Practice and bench H2D plate](Print/M1.4%20practice%20and%20bench%20H2D%20PETG.3mf) |
| Editable practice and probe fixture | [Fixture Fusion archive](Fixtures/V6%20M1.4%20practice%20and%20bench.f3d) · [Bench fixture STEP](Fixtures/Upright%20bench%20fixture%20M1.4.step) |
| Optical frames, keepers, coupon yokes, shutter and combs | [Rev 2 print files](../Rev%202/Fit%20record.md#print-preparation) |

The three new plates are H2D, black PETG, 0.40 mm nozzle, 0.20 mm first layer and 0.10 mm subsequent layers. Bambu Studio generated toolpaths for all six plate objects with zero support extrusion. Inspect the horizontal nut entries, bore roundness and pocket bridges on the first print. Keep the probe contact plate as a precision drilled FR4 part.

### Fit and physical checks

- Fusion reopened 595 instrument solids and seven fixture solids. The fixture STEP also reopened with the expected two solids. The seated instrument screen and 110 sampled installation and fit operations found zero positive overlaps. The operations cover screw insertion, driver and larger head clearance, nut loading, both practice bases, and the upright nest.
- M4 accepted a nominal Ø1.40 mm shank at the center and both ends of ±0.30 mm relative travel. The smallest modeled FR4 contact area under the Ø2.50 mm head was 1.938 mm². This is geometry at the far ear with the near round datum held. Check that the real kit head seats flat without pulling the slot sideways.
- The archive comparison matched 566 unchanged solids by bounds, volume and face count. Across 105,295 sampled guide travel paths there were zero intersections, including a conservative larger underside screw envelope. The closed cassette had zero open paths in 34,200 sampled straight optical rays. These screens use the provider geometry and the nominal digital assembly.
- On hardware, check nut capture and rotation, screw length and actual protrusion, the selected driver, available filament clearance after printing, board flatness and clamp load. Repeat the practice solder joints and check insertion into the actual MicroLab with the fitted screws.

### Rebuild

Use the installed KiCad Python and the open Fusion desktop session. Commands run from the V6 workspace.

```sh
'/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3' 'Mechanical/Rev 2 M1.4/Source/inputs.py'
python3 'Mechanical/Rev 1/Source/fusion_run.py' 'Mechanical/Rev 2 M1.4/Source/build_m14.py'
python3 'Mechanical/Rev 1/Source/fusion_run.py' 'Mechanical/Rev 2 M1.4/Source/check_m14.py'
python3 'Mechanical/Rev 1/Source/fusion_run.py' 'Mechanical/Rev 2 M1.4/Source/regression.py'
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python 'Mechanical/Rev 2 M1.4/Source/check_mesh.py'
python3 'Mechanical/Rev 2 M1.4/Source/draw_views.py'
python3 'Mechanical/Rev 2 M1.4/Source/slice_m14.py'
python3 'Mechanical/Rev 2 M1.4/Source/record.py'
```
