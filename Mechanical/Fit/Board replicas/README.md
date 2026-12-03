# H2D fit prints

Open the project for the nozzles installed on the H2D. Each file contains its editable models, printer settings, plate previews and sliced toolpaths.

| Project and plate | Contents | Studio time | Filament |
| --- | --- | ---: | ---: |
| [V6 PCB's](../../../V6%20PCB%27s.3mf) · 1 | Motherboard with exposed host lands and relay | 8 h 27 min | 43.06 g |
| PCB · 2 | Populated daughterboard | 3 h 56 min | 19.36 g |
| PCB · 3 | Open MicroSD socket with two locating tabs | 1 h 36 min | 7.86 g |
| PCB · 4 | Removable microSD card gauge | 16 min | 0.43 g |
| [V6 Mech](../../../V6%20Mech.3mf) · 1 | Two tower shells | 55 min | 12.39 g |
| Mech · 2 | Four station frames | 53 min | 6.79 g |
| Mech · 3 | Twenty retainers and lead guides | 16 min | 1.16 g |
| Mech · 4 | Lower holder, upper restraint and shutter | 32 min | 3.54 g |

Estimates include support and purge. The socket uses nine filament changes for its black body, white rails and yellow terminal markings.

### At the printer

For a presentation, print the two boards, socket and card. For an assembly rehearsal, add the four cassette plates and use dummy leads and the actual fasteners. Both projects carry the assembly sequence in Studio’s project files. The PCB project includes the joint view. The cassette project includes assembled and exploded views. Record screw fit, card travel and tool access on the [workshop sheet](../Stage%203/Workshop%20sheet.md).

### Board setup

Use **two 0.2 mm nozzles** and **0.08 mm layers** on textured PEI. The 0.10 mm first layer forms the raft. Normal Snug supports use blue gray PETG Basic on nozzle 1, with two upper interface layers at zero top gap. Nozzle 2 prints green PLA Matte and black, yellow and white PLA Basic. All four plate names identify the nozzle diameter.

The motherboard outline is 112 × 43.8 × 1.60 mm. Plate 1 carries 223 packages. Adding the separate reader brings the printed count to 224. All 34 host lands are gold. The host plug body and pins are omitted for a later fit with the real connector. The 57 × 36.4 × 1.60 mm upright carries 29 packages. Its 15 rear packages retain their footprint locations. Six resistors project 0.32 mm, seven capacitors 0.40 mm and two amplifiers 0.72 mm. Their roots extend 0.08 mm into the board. Use a real upright or the full height electrical models to check component clearance.

### Fit the reader and boards

1. Remove the raft and support. Dry fit the reader with the wide tab toward the nearest long motherboard edge. The 5.20 × 2.00 and 3.00 × 2.00 mm tabs enter two blind pockets. Each pocket gives 0.25 mm nominal clearance per wall, 0.24 mm beneath the tab and a 0.48 mm floor. Apply a small amount of glue in the pockets once the base seats flat. Slide the narrow end of the plate 4 gauge between the rails from the long board edge. About 2.85 mm stays exposed at the stop. Check for easy withdrawal before trying a spare card. The printed guide has no electrical contacts. Production J4 uses a hinged lid.
2. Try a spare lead in each detector opening and a screw in each mount. The saved extrusion paths leave 0.68 to 0.75 mm across the 20 lead holes and 1.53 to 1.55 mm across the short dimension of the 12 mounting holes. Check the bare host nose from both faces. Each face has 17 gold lands, including the key land on the back. Dry fit the real plug on the plastic replica. Solder it only to the fabricated PCB.
3. Seat the upright at 90° in the shared holder and check access to the 18 solder lands. Check the populated electrical board and keyed plug in the real host. The assembly view in the PCB project shows both boards, the seated socket and the removable card.

### Cassette setup

Use **0.4 mm nozzles**, **0.16 mm layers** and black PLA Basic. The towers print inverted with support off. The remaining plates retain the part settings for brims and support. The separate [production plates](../../Rev%203/Print/) use black PETG. The cassette uses 20 M2.5 × 6 mm screws, 16 nuts and four keeper inserts. The boards use 12 M1.4 × 5 mm screws with nuts. [Assembly sequence](../../Rev%203/Fit%20record.md)

### Checks and sources

On December 2, the saved PCB project reproduced the package, mesh and toolpath measurements from the current KiCad inputs. An independent slice passed the same tests. All four cassette plates also resliced in Studio. Three of the eight plates reproduced identical machine commands. The saved toolpaths on all eight still match their recorded hashes. [December 2 print results](../../../Verification/Results/File%20checks.json)

Bambu Studio reopened the saved project. Both slices passed the board and card fit checks. The card gauge reproduced its machine commands exactly. Plates 1 to 3 had path differences, with less than five seconds difference in each estimate. The separate cassette file has four independently checked slices. Studio returned success with an empty warning field on every plate. Its console logged H2D tool selection commands T1001, T65279 and T65535 during path analysis. The slicer also reported a reversed wall segment. Inspect the [sliced PCB faces and reader](PCB%20toolpaths.png) and [front logo](Logo%20toolpath.png) for the expected result. The assembled board meshes matched all 12 screw axes, 20 detector bores and 18 solder joints. The two reader pockets clear all 12 J4 lands and the original MicroSD lettering. Their narrowest clearance to the printed tabs measured 0.20 mm on a 0.025 mm toolpath grid. All 15 shortened rear packages had support under every sampled first strand. Removal force, seating and lettering finish still need a physical print. [File and plate checks](../../../Verification/Results/File%20checks.json)

The PCB project includes the print dimensions, toolpath measurements, a shaded view and the print override sources under `Auxiliaries/Others` inside the 3MF archive. Board shapes, lettering, pads and package centers come from the routed KiCad files. The card gauge measures 15 × 11 × 1 mm. The installed socket and motherboard toolpaths cleared an 11.10 × 1.10 mm section along the insertion path on a 0.025 mm grid. Physical fit depends on the printed rails and raft cleanup. [Card and socket toolpaths](Card%20and%20socket.png) · [Kingston card dimensions, page 24](https://www.kingston.com/datasheets/SDCIT-specsheet-8gb-32gb_en.pdf#page=24) The socket uses its [Molex drawing](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/472/47219/472192001_sd.pdf).

### Nozzle choice for the two boards

The earlier 0.4 mm PCB slices are the comparison for the fine lettering. Their file hashes and previews describe that earlier print. [Nozzle comparison](Nozzle%20detail.png) · [Earlier toolpaths](Sliced%20faces.png) · [Earlier measurements](Checks.json)
