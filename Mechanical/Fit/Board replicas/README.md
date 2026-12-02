# H2D fit prints

Open the project for the nozzles installed on the H2D. Each file contains its editable models, printer settings, plate previews and sliced toolpaths.

| Project and plate | Contents | Studio time | Filament |
| --- | --- | ---: | ---: |
| [V6 PCB's](../../../V6%20PCB%27s.3mf) · 1 | Motherboard with keyed plug and relay | 12 h 50 min | 63.00 g |
| PCB · 2 | Populated daughterboard | 3 h 56 min | 19.36 g |
| PCB · 3 | MicroSD reader with two locating tabs | 3 h 35 min | 18.02 g |
| [V6 Mech](../../../V6%20Mech.3mf) · 1 | Two tower shells | 55 min | 12.39 g |
| Mech · 2 | Four station frames | 53 min | 6.79 g |
| Mech · 3 | Twenty retainers and lead guides | 16 min | 1.16 g |
| Mech · 4 | Lower holder, upper restraint and shutter | 32 min | 3.54 g |

Estimates include support and purge. The reader alone uses 35 filament changes to retain its black body, white cover and yellow contacts.

### Board setup

Use **two 0.2 mm nozzles** and **0.08 mm layers** on textured PEI. The 0.10 mm first layer forms the raft. Normal Snug supports use blue gray PETG Basic on nozzle 1, with two upper interface layers at zero top gap. Nozzle 2 prints green PLA Matte and black, yellow and white PLA Basic. All three plate names identify the nozzle diameter.

The motherboard outline is 112 × 43.8 × 1.60 mm. Plate 1 carries 224 packages. The glue in reader brings the fitted count to 225. The 57 × 36.4 × 1.60 mm upright carries 29 packages. Its 15 rear packages retain their footprint locations. Six resistors project 0.32 mm, seven capacitors 0.40 mm and two amplifiers 0.72 mm. Their roots extend 0.08 mm into the board. Use a real upright or the full height electrical models to check component clearance.

### Fit the reader and boards

1. Remove the raft and support. Dry fit the reader with the wide tab toward the nearest long motherboard edge. The 5.20 × 2.00 and 3.00 × 2.00 mm tabs enter two blind pockets. Each pocket gives 0.25 mm nominal clearance per wall, 0.24 mm beneath the tab and a 0.48 mm floor. Apply a small amount of glue in the pockets once the base seats flat. The printed lid and spring contacts are fixed.
2. Try a spare lead in each detector opening and a screw in each mount. The saved extrusion paths leave 0.68 to 0.75 mm across the 20 lead holes and 1.53 to 1.55 mm across the short dimension of the 12 mounting holes. J1 has 33 shafts and the yellow pad at the missing key position.
3. Seat the upright at 90° in the shared holder and check access to the 18 solder lands. Try the keyed plug in the real host. The assembly view in the PCB project shows both boards and the seated reader.

### Cassette setup

Use **0.4 mm nozzles**, **0.16 mm layers** and black PLA Basic. The towers print inverted with support off. The remaining plates retain the part settings for brims and support. The separate [production plates](../../Rev%203/Print/) use black PETG. The cassette uses 20 M2.5 × 6 mm screws, 16 nuts and four keeper inserts. The boards use 12 M1.4 × 5 mm screws with nuts. [Assembly sequence](../../Rev%203/Fit%20record.md)

### Checks and sources

The seven saved toolpaths matched their native slice outputs. Studio returned success with an empty warning field on every plate. Its console logged H2D tool selection commands T1001, T65279 and T65535 during path analysis. The assembled board meshes matched all 12 screw axes, 20 detector bores and 18 solder joints. The two reader pockets clear all 12 J4 lands and the original MicroSD lettering. Their narrowest clearance to the printed tabs measured 0.20 mm on a 0.025 mm toolpath grid. All 15 shortened rear packages had support under every sampled first strand. Removal force, seating and lettering finish still need a physical print. [File and plate checks](../../../Verification/Results/File%20checks.json)

The PCB project includes the print dimensions, toolpath measurements, a shaded view and the print override sources under `Auxiliaries/Others` inside the 3MF archive. Board shapes, lettering, pads and package centers come from the routed KiCad files. The MicroLab plug uses the registered Rev 3 template. The socket uses its [Molex drawing](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/472/47219/472192001_sd.pdf).

### Nozzle choice for the two boards

The earlier 0.4 mm PCB slices are the comparison for the fine lettering. Their file hashes and previews describe that earlier print. [Nozzle comparison](Nozzle%20detail.png) · [Earlier toolpaths](Sliced%20faces.png) · [Earlier measurements](Checks.json)
