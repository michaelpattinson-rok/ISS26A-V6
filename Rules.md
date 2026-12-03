# V6 design rules

## Electrical

Both boards have four copper layers. The upright receives the four FDS100s and the motherboard receives the four FDS1010s. Each diode has a local first amplifier. Keep the summing node, feedback and guard on the amplifier face. Service markings identify existing terminals. Keep probe stubs off detector inputs. Keep one factory placement face per board. The upright uses its opposite face for hand assembly. The keyed edge connector and detector lead holes retain their mating and solder access. The assembly register defines the team fitted parts. [Parts and interfaces](Motherboard/Parts%20and%20interfaces.md) · [Assembly register](Verification/Results/Assembly%20register.csv)

The 18 contact solder joint carries amplified signals, bias, power, temperature, calibration and ground. Its contact 17 is CAL. On the independent MicroLab plug contact 17 is the unconnected key, with the land and marking retained. Preserve the provider’s reserved contacts. MicroLab owns acquisition, timestamps and storage. [MicroLab pin reference](Mechanical/MicroLab/MicroLab%20Electrical%20and%20Pin%20Reference.md)

GP29 on MicroLab contact 26 stays spare in ordinary operation. The optional bench strobe uses it as a high impedance 3.3 V input through a keyed breakout.

## Mechanical

Station numbering uses the view from the end opposite the MicroLab module. Both detector windows face the lid. The Rev 3 frame supports the detector bodies while their leads are formed. The closed control station has the same optical enclosure as the three specimen stations. M1.4 hardware passes through the instrument PCBs. Cassette fasteners outside the PCBs are M2.5. [Assembly and fasteners](Mechanical/Rev%203/Fit%20record.md)

Use the provider enclosure and card datums for fit. A modeled clearance, sliced path or simulated pulse is a design result. Physical fit, dark response, charge sensitivity and sustained acquisition require measurements. The [working instructions](AGENTS.md) cover project boundaries and session coordination.
