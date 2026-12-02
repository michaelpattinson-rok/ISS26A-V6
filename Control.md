# V6 current status

The two routed four layer boards meet at a right angle. Four FDS100 inputs reach local OPA365 amplifiers on the upright. Their outputs cross the solder joint to the motherboard, which also hosts the four FDS1010 first stages, eight shapers and ADS131M08. MicroLab controls acquisition. The host plug retains 34 labeled positions with contact 17 keyed. Contact 17 on the 18 land board joint carries calibration. [Signal map](Motherboard/Parts%20and%20interfaces.md#microlab) · [Drawings and assembly](README.md)

## Verified from the files

| Area | Current evidence |
| --- | --- |
| Routed boards | KiCad ERC, refilled DRC and schematic parity passed on both projects. Plotted copper and drills reproduced 184 net groups and 780 terminals. The 26 packaged fabrication files matched fresh plots apart from timestamps. [Checks and evidence](Verification/Results/README.md) |
| Assembly | The motherboard has 223 top factory placements, including J4 and L1. The team fits J1, U41 and four FDS1010s. The upright has 15 rear factory placements, 14 front hand placements and four hand fitted FDS100s. The 18 joint fillets are a separate operation. [Register](Verification/Results/Assembly%20register.csv) · [Locator drawings](Cool%20Images/README.md) |
| Geometry | Rev 3 has two twin towers, four independent station frames and 29 printed pieces. Both detector windows face the lid. Twelve M1.4 screws attach the boards. The cassette uses twenty M2.5 screws, sixteen nuts and four keeper inserts. [Editable Fusion archive](V6%20Rev%203%20Mechanical.f3d) · [Rev 3 fit and assembly](Mechanical/Rev%203/Fit%20record.md) |
| Fit prints | The three PCB plates use 0.2 mm nozzles, 0.08 mm layers and Snug support. The replica reader glues into two blind pockets. The four cassette plates are black PLA at 0.16 mm with 0.4 mm nozzles. Production cassette plates specify black PETG. The seven saved toolpaths have recorded checksums. [Print projects and setup](Mechanical/Fit/Board%20replicas/README.md) |
| Acquisition | Desktop replay recovered 43,200 nominal windows with their events and temperatures. A five second writer stall dropped ten identified windows with a 32 KiB queue. In separate recovery cases, 48 of 63 torn row positions hid the following intact row and a rejected batch retained a partial event. The replay budgets 2 GB on MicroLab. Its usable quota, target firmware and timing still need confirmation. [Replay](Firmware/Data%20replay.md) · [Recovery tests](Verification/Session%20swarm/06%20Storage%20and%20data%20recovery.md) |
| Materials | On hand are four of each detector, one 256 GB Amazon Basics microSD and the reported fastener kit. The December 1 planning estimate was $834.68 to $924.64 delivered for five boards of each design with two pairs populated. Verify stock, supplier charges and freight at order time. [Inventory](AlreadyHaveParts.txt) · [Cost assumptions](Motherboard/Build%20budget.txt) |

## Detector bench checks

A simulated 0.5 fC FDS1010 input produced 1.82 to 2.02 mV peak. At 375 pF and 10 nA leakage the model predicts 2.40 mV RMS noise. An independent 0.5 fC trigger remains unproven. Measure leakage and first stage headroom warm as well as at room temperature. The lower returns are 3 MΩ, so even a 10 MΩ meter loads the circuit. Upper leakage shifts the ideal output by 20 mV per nA. Measure before its blocking capacitor. Compare quiet timed windows, independent singles and signed lower waveforms at upper triggers. Repeat with neighboring channels active, the cassette closed and the SD card writing. [Analog values](Motherboard/Analog.txt) · [Station 1 bench procedure](Verification/Electrical/Improvement%20review/Station%201%20bench.md)

## Assembly and power checks

The [bench assembly steps](Mechanical/Rev%203/Assembly.txt) give the order for the open board joint, detector frames and tower closures. The [fit record](Mechanical/Rev%203/Fit%20record.md) supplies the dimensions and hardware.

The model locates the card guide lands and absent host pin. The provider socket solid has 34 open mouths. A real socket must establish keying, seating depth, retention and cap clearance. Rehearse the joint and loaded repair access, especially pin 1 and the station 4 anode. Test both formed lead sets, light leakage and the printed fastener stacks. [Fit record](Mechanical/Rev%203/Fit%20record.md) · [Joint practice](Mechanical/Fit/Joint%20coupon/README.md)

Measure cold start and SD write peaks, fuse and regulator temperature, oscillator startup, the eFuse trip current and recovery. Published eFuse estimates differ. At 10.8 V and assumed 85% buck efficiency the budget predicts about 180 or 316 mA input for 250 or 500 mA card loads alongside 80 mA acquisition. Confirm the provider allocation. With the stock 48 MHz peripheral clock, an 8 MHz SPI read leaves just 1.25 µs per conversion for launch, select and gaps at 32 kS/s. Count actual DRDY edges and CRC or frame losses during writes and provider activity. [Power assessment](Verification/Session%20swarm/04%20Power%20and%20protection.md) · [Host timing](Verification/Session%20swarm/05%20ADC%20and%20MicroLab%20timing.md)

## Fabrication review

Seven motherboard and two upright lines need supplier allocation, including the exact upright 20 MΩ feedback resistor and 2.2 pF capacitor. Confirm the 20 selected 0.20 mm motherboard thermal drills have nonconductive epoxy fill and copper caps. The segmented paste overlaps the exposed pad drills at U40, U43 and U44. Check the keyed header coupon, placement previews, rails, cleaning, first article inspection and actual charge. [Supplier review](Verification/Factory%20review/Supplier%20review.md) · [Factory files](Verification/Factory%20review/README.md) · [Remaining work](Plan.md)
