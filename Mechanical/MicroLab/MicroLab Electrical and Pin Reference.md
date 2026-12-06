# MicroLab electrical and pin reference

MicroLab has 32 GB of onboard storage, per the team's December 3 hardware update. The experiment's usable allocation, sustained logging rate and retrieval behavior still need provider confirmation.

**Summary:** This note records the shared MicroLab processor roles, documented electrical limits, complete original-number 34-contact header and the distinction between provider hardware and each experiment's custom wiring. It highlights the processor/connector source discrepancies, 3.3 V input requirements, shared power budget and programming/data-service limits. It is a reference guide, not a schematic, measured host specification or released V4 pin assignment.

Updated **2026-10-20**. Start with the [library index](MicroLab%20Hardware%20and%20Interface%20References.md).

## Processor roles and source identities

| Role | Team-corrected identification | Function |
| --- | --- | --- |
| Experiment Processor | RP2350A | Runs the team's experiment program and controls the exposed experiment IO. |
| Coprocessor | RP2350B, supplied preprogrammed | Handles camera, networking, storage, timekeeping, power services and experiment programming. |

The [team reading edition](MicroLab-Current-Guide-Team-Correction-20261011.pdf), p1, explicitly labels this a user-specified correction. Its p10 has the supplied architecture diagram. The [unchanged provider guide](IRLD1-ISS%20Research%20Lab%20MicroLab-111026-234518.pdf), p4, instead says RP2354A and reports 2 MB FLASH and 520 KB RAM. Those are retained provider statements, not a checked linker map or confirmation of in-package flash on an RP2350A. Actual populated part/stepping and board memory implementation remain hardware-identification questions.

## Electrical limits to carry into a custom board

| Property | Provider statement / interpretation |
| --- | --- |
| Experiment clock | 50 MHz, provider guide p5. Do not budget firmware using the chip family's higher advertised maximum clock. |
| Exposed IO | 20 GPIO: GP0–GP15 and GP26–GP29. The four analog-capable pins are included in 20, not additional pins. |
| Digital logic | 3.3 V. Provider p7 explicitly excludes 5 V logic. |
| Header supplies | 3.3 V and nominal 12 V. A 12 V power contact is not a 12 V-tolerant GPIO. |
| Power | 4.2 W for the **whole MicroLab**, including provider services; experiment allocation and actual rail/current limits need confirmation. |
| ADC contacts | Four analog-capable inputs, ADC0–ADC3. They do not imply four independent simultaneous converters or a validated eight-detector waveform path. |

The [DEV1 schematic](ISS300_Exp_DEV1_PCB6047.pdf), p3, labels the high rail `12.8-EXP`, whereas the guide says 12 V. Treat actual range, startup, source impedance and available current as unresolved; do not silently choose one number as a measured rail. Scale and protect analog inputs against actual supply/reference limits, including startup and faults. Photodiode current needs an appropriate analog front end; the header does not directly interpret radiation pulses.

## Complete original-number header

Source: provider guide pp5–7, corresponding to pp6–8 of the team reading edition. This table gives host contacts, **not RP package pins or a replacement connector's arbitrary numbering**. Look toward the host socket/camera face: pin1 upper-left, pin2 upper-right; odd and even columns descend. The mating plug view can be mirrored.

| Position | Host signal | Position | Host signal |
| ---: | --- | ---: | --- |
| 1 | GP1; guide labels Debug Serial Tx | 2 | GP0; guide labels Debug Serial Rx |
| 3 | GP3 | 4 | GP2 |
| 5 | GP5 | 6 | GP4 |
| 7 | GP7 | 8 | GP6 |
| 9 | GP9 | 10 | GP8 |
| 11 | GP11 | 12 | GP10 |
| 13 | GP13 | 14 | GP12 |
| 15 | GP15 | 16 | GP14 |
| 17 | NC / connector key | 18 | GND |
| 19 | Reserved SWDIO | 20 | Reserved USB DN |
| 21 | Reserved SWCLK | 22 | Reserved USB DP |
| 23 | GP26 / ADC0 | 24 | GP27 / ADC1 |
| 25 | GP28 / ADC2 | 26 | GP29 / ADC3 |
| 27 | HOST 3.3 V | 28 | HOST 3.3 V |
| 29 | GND | 30 | HOST 3.3 V |
| 31 | GND | 32 | HOST 12 V nominal |
| 33 | HOST 12 V nominal | 34 | HOST 12 V nominal |

For the keyed custom-card construction, the **complete male contact17 must be absent**, with contact18 and all remaining numbers preserved. An unconnected copper net is not a physically removed key pin. A missing male pin alone does not prove reverse insertion is prevented; verify the actual female obstruction and orientation.

Provider debug Tx/Rx wording and DEV1 UART direction labels differ. Preserve GP identities and establish actual signal direction from the selected configuration and received interface rather than wiring by the word Tx alone. Likewise, GPIO availability does not make every UART/SPI/I2C alternate function valid on every pin; PIO-based custom maps need their own implementation and timing proof. Reserved contacts19–22 are not spare experiment IO or an approved USB programming port.

## Connector parts and DEV1 features

The provider guide names **Molex 0791077016**, a 2×17 female header at 2.00 mm pitch, and mating **87760-3416**. DEV1 p3 instead names **0877583416**. The right-angle and straight connector choices are not interchangeable by part-number similarity. Verify actual family, mounting style, seating, board thickness, solder geometry and mechanical restraint before fabrication.

The [DEV1 hardware guide](IRLD1-MicroLab%20Experiment%20DEV1%20PCB%20%28PCB6047%29-170926-225457.pdf) identifies an SHT30, QWIIC interface, LED/current drivers, low-side drivers, stepper-driver circuits, debug connector and prototype pads. They are features of **DEV1 PCB6047**, not permanent services automatically available after replacing DEV1 with a custom PCB. Its prototype area has existing copper/circuits; consult the schematic before using pads.

## Programming, capture and data handling

The provider guide describes a custom bootloader: Arduino tools send the program through the simulator/network and coprocessor to the experiment processor. That is separate from flashing an independently added RP chip by USB/SWD. See the [programming and operations guide](Setup%20and%20Operation/Programming%20and%20Operations%20Guide.md).

Preserve background servicing while acquiring data. Dashboard commands are queued; flight delivery timing is administrator-managed. A local queue admission is not proof that data is durably stored or retrieved. Available capture resources, sustained service rates, storage quota and loss handling must be established for the particular experiment/library revision; tutorial examples do not validate high-rate waveform acquisition.

V1/V3/V4 signal assignments belong in those projects. In particular, the latest [V4 FDS100 integration note](../../V4/Agents/01%20Requirements%20and%20Sources/FDS100%20Reference%20and%20Integration%20Notes.md) is a proposed two-bank custom map, not a change to the shared MicroLab contact identities above.
