# V6 render gallery

[Open the editable Blender gallery](../Visual%20Rendering/V6%20Gallery.blend) · [Render sources and instructions](../Visual%20Rendering/README.md)

Each of the 45 images has a 7680 pixel master and a matching [3840 pixel copy](4K/). The 4K folder mirrors the filenames and subfolders below.

## Boards

Open a PNG at full size to read the silk, component markings and individual joint numbers. The two views in each row use the same orthographic camera. The motherboard front looks down on the cassette. The upright front looks squarely at its solder lands.

| Board and face | As supplied by the factory | After hand soldering |
| --- | --- | --- |
| Motherboard front | [Factory](Hand%20assembly/Motherboard%20front%20before.png) | [Hand soldered](Hand%20assembly/Motherboard%20front%20after.png) |
| Motherboard back | [Factory](Hand%20assembly/Motherboard%20back%20before.png) | [Hand soldered](Hand%20assembly/Motherboard%20back%20after.png) |
| Daughterboard front | [Factory](Hand%20assembly/Daughterboard%20front%20before.png) | [Hand soldered](Hand%20assembly/Daughterboard%20front%20after.png) |
| Daughterboard back | [Factory](Hand%20assembly/Daughterboard%20back%20before.png) | [Hand soldered](Hand%20assembly/Daughterboard%20back%20after.png) |

The motherboard arrives with its hinged MicroSD socket J4 and buck inductor L1 fitted. Hand soldering adds the keyed MicroLab plug J1, PhotoMOS relay U41 and four FDS1010s. The upright arrives with its 15 back components fitted. Hand solder the 14 front components before fitting the four FDS100s. The isolated views show the detectors at their installed positions with their formed leads. The station frames that hold them there are visible in the assembly sequence. [Motherboard placements](../Motherboard/Factory%20CPL.csv) · [Daughterboard placements](../Daughterboard/Factory%20CPL.csv) · [Hand parts](../Hand%20BOM.csv)

## Rev 3 assembly

| View | What to look for |
| --- | --- |
| [1. Boards in the lower holder](Rev%203%20assembly/01%20Boards%20in%20the%20lower%20holder.png) | The holder fixes the upright at 90° to the motherboard. The M1.4 hardware and both populated boards are visible with the detector frames and shells off. |
| [2. The eighteen mating lands](Rev%203%20assembly/02%20The%20eighteen%20mating%20lands.png) | Follow the numbered front plates down to the gold toes on the motherboard. The row starts at the MicroLab end. |
| [3. Soldered joint](Rev%203%20assembly/03%20Soldered%20joint.png) | The same camera shows all 18 modeled fillets. In assembly, solder, clean and inspect this row while there is access from the front. |
| [4. Station one exploded](Rev%203%20assembly/04%20Station%20one%20exploded.png) | The fork retains the upper can. The lower keeper captures the ceramic, the rail closes the coupon pocket, and two caps support the wire exits. The loose parts have been moved apart for visibility. |
| [5. Four wired stations](Rev%203%20assembly/05%20Four%20wired%20stations.png) | The upper cans and lower ceramics face the lid. Three frames hold coupons. The fourth has the same retaining geometry around the empty control. Seat and lock each frame before soldering its detector leads. |
| [6. Cassette closed](Rev%203%20assembly/06%20Cassette%20closed.png) | Two engraved shells cover the four stations. The upper restraint and shutter are installed. |
| [7. Tower closures exploded](Rev%203%20assembly/07%20Tower%20closures%20exploded.png) | Both shells, the shutter and the restraint are separated to expose the closures around the upright. During assembly the shells lower over the frames, then the shutter and upper restraint go on last. |
| [8. Optical section](Rev%203%20assembly/08%20Station%20one%20optical%20section.png) | The Rev 3 meshes are cut at the native Fusion analysis plane through the detector centers, the specimen and its supports. |

Use the [Rev 3 fit record](../Mechanical/Rev%203/Fit%20record.md#assembly) for fastener sizes, lead forming, cap and tape placement, and the assembly order. The alternate cassette views in the gallery root show the same Rev 3 geometry.

## Geometry and markings

The PCB surfaces come from KiCad, including mask openings, copper, plated holes and both silk layers. Detector cases, lead paths and cassette positions come from Rev 3 Fusion. The images show seated terminals, curved solder fillets and threaded fasteners. All 18 board joint fillets are visible on the upright’s contact face. [Motherboard](../Motherboard/Motherboard.kicad_pcb) · [Daughterboard](../Daughterboard/Daughterboard.kicad_pcb) · [Fusion archive](../Mechanical/Rev%203/V6%20Rev%203%20Mechanical.f3d) · [Editable scene](../Visual%20Rendering/V6%20Gallery.blend)

The [detailed board renders](Boards/) use the same factory and hand populations as the board table. The alternate upright views in the gallery root show the fitted small components with the detector pads exposed. Package geometry substitutes for unavailable native bodies. The ADC, five dual op amps and two regulators use library packages with matching visible outlines and pin pitch. The socket, fuse, relay and oscillator use dimensioned visual models. Exact socket stamping, underside details, surface finishes and production lot markings can differ. The IC top marks use the selected device codes. [TI OPA365](https://www.ti.com/lit/ds/symlink/opa365.pdf) · [TI OPA2320](https://www.ti.com/lit/ds/symlink/opa320.pdf) · [TI ADS131M08](https://www.ti.com/lit/ds/symlink/ads131m08.pdf) · [Molex socket](https://www.molex.com/en-us/products/part-detail/0472192001)

The render registration was checked against the native pad centers. All 18 joints align by number along the row from X 62.25 to 87.75 mm at 1.50 mm pitch. All 20 detector lead landings match the Rev 3 reference coordinates. Fit, solder access and final markings on a delivered assembly still need physical inspection. [Fit evidence](../Mechanical/Rev%203/Evidence/Results.json)
