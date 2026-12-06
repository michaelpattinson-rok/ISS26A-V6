# 05 ADC and MicroLab timing

November 30, 2026 · V6 verification session 05

## Verdict

**32 kS/s is open on MicroLab.** The routed ADC and waveform card have distinct SPI peripherals on the documented header. A 12.5 MHz ADC clock and the stock 12 MHz equivalent both fail the documented return path worst case check. The compiled ISS300 1.4.0 provider clock routine selects a 48 MHz peripheral clock during the switch to a 50 MHz CPU. The expected stock ADC SCLK is therefore 8 MHz, shifting 240 bits in 30.00 µs. Only 1.25 µs remains in a nominal 31.25 µs conversion for launch, CS and wire gaps. The earlier 2.45 µs budget requires a confirmed 50 MHz peripheral clock. The software delivered in V6 includes a desktop replay and historical V5 sources. Host capture, scheduling under writes and acquisition continuity need a linked V6 build and a hardware trace.

## Desktop replay

I ran the unmodified replay from a private copy using `/usr/bin/time -p python3 -B "$scratch/inputs/replay.py"`. It took 7.56 seconds on this desktop. Recovery verified 43,200 events, 43,200 temperature sets and 43,200 windows. The host and waveform files occupied 5,622,269 and 34,764,472 bytes. Simulated 0.1, 1 and 5 second writer stalls peaked at 770, 7,615 and 32,731 queued bytes. The five second stall omitted ten waveforms and recovery identified each one. The code synthesizes the ADC bytes and their frame indices in the same function for two injected ADC faults. The nominal month bypasses that capture model. [Replay source](../../Firmware/replay.py) · [Replay record](../../Firmware/Data%20replay.md)

## Native connector and provider software

I rendered pages 6 and 7 of the original provider guide, transcribed the connector from the socket face and compared it with native motherboard pad nets. All 34 contact numbers match. Contact 17 and reserved contacts 19–22 have five distinct isolated pad nets. Verify the missing male key, mating orientation and continuity on hardware. J1 contacts 3, 4, 5 and 6 are GP3 TX, GP2 SCK, GP5 CS and GP4 RX for SPI0. Contacts 11, 12, 13 and 14 are GP11 TX, GP10 SCK, GP13 CS and GP12 RX for SPI1. GP7 is ADC RESET, GP6 is DRDY, GP15 is rail good, GP8 enables acquisition, GP14 enables SD and GP9 controls CAL. GP26–28 are thermistors. [Native motherboard](../../Motherboard/Motherboard.kicad_pcb) · [Provider guide](../../Mechanical/MicroLab/IRLD1-ISS%20Research%20Lab%20MicroLab-111026-234518.pdf) · [RP2350 datasheet §1.2.3](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf)

The provider board package index advertises ISS300 1.4.0 for architecture `rp2040`. The platform file inside that release's source declares 1.0.0. Its target is `microlab_rp2350`, Cortex M33, RP2350A and 50 MHz. The provider guide identifies an RP2354A and the team correction identifies an RP2350A. The selected physical host and its populated flash remain to be verified. The board configuration lists 2 MiB with no local flash filesystem or PSRAM. The package contains a custom linker script with a different flash span and 32 KiB start offset. The stock platform recipe uses its templated default script with the board's 2,088,960 byte flash span and 512 KiB main SRAM. Check the linked image's actual origin, size and reserved ranges against the received device and bootloader before release. [Board package index](https://raw.githubusercontent.com/MarkSkinner92/arduino-microlab/master/package_ISS300_index.json) · [Tagged board configuration](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/boards.txt) · [Tagged platform](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/platform.txt) · [Default linker template](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/lib/rp2350/memmap_default.ld) · [Alternate script](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/custom_memmap.ld) · [Team correction](../../Mechanical/MicroLab/MicroLab-Current-Guide-Team-Correction-20261011.pdf)

The tagged MicroLab library remaps its 500 kbaud UART to internal GP20/21 before opening it. Generic board defaults would put that UART on GP8/9 and SPI1 clock and TX on GP14/15. Both would collide with V6 control pins if used with the generic defaults. The actual MicroLab library leaves the SPI instances to the sketch. Before enabling either rail, explicitly remap both SPI instances, bind the waveform driver to SPI1 and set software CS and safe GPIO levels. Library debug TX is GP0 and RX GP1, in conflict with the words Tx and Rx in the connector PDF. Preserve GPIO identities. [Tagged MicroLab implementation](https://github.com/MarkSkinner92/MicroLabLibrary/blob/v1.0.0/src/microlab.cpp#L229-L281) · [Tagged variant pin defaults](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/variants/generic_rp2350/pins_arduino.h)

The release SD wrapper defaults to SPI0 unless the sketch passes SPI1 explicitly. The SDFS mount uses the selected bus and defaults autoformat off. Its `format()` path omits the selected SPI instance and uses the FAT formatter. Keep formatting outside acquisition and verify mount, writes, close and recovery on the selected bus. The exact release's SdFat config defaults to FAT plus exFAT on Cortex M33. That establishes source support, pending a mount and storage test with the team card. [Tagged SD wrapper](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/libraries/SD/src/SD.h#L32-L47) · [Tagged SDFS mount](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/libraries/SDFS/src/SDFS.h#L126-L155) · [Tagged format source](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/libraries/SDFS/src/SDFS.cpp#L142-L155)

## Independent wire checks

The test vector used STATUS `01FF`, then eight signed 24 bit samples `[-8388608, -8388607, -65537, -1, 0, 1, 1193046, 8388607]`. The resulting hex wire frame was `01ff00800000800001feffffffffff0000000000011234567fffffaec200`. Independent bitwise CRC and Python's `binascii.crc_hqx` agreed on `AEC2` for the 27 protected bytes and on 2,193 seeded random payloads. Omitting the response pad produced `6F96`, omitting the response word produced `4480`, and the alternate ANSI polynomial produced `2DB7`. The standard text vector `123456789` yielded CCITT `29B1` and ANSI `AEE7` with initial state `FFFF`.

All 232 single bit changes through the last CRC bit failed the CRC check. All eight changes in the final pad passed that check and failed a distinct pad check. All 26,796 pairs in the first 232 bits and 3,592 contiguous runs of one to sixteen flipped bits failed CRC. A deliberately constructed four bit error spanning 17 bits, at zero based wire bits 120, 124, 131 and 136, passed CRC and changed a channel. All 45 distinct one word swaps, ten one word omissions with or without zero fill, three byte rotations, two one bit shifts and every truncated length from 0 through 29 failed the strict check for this vector. Swapped channels with a recomputed CRC also passed. Independent pulser identity and alignment still matter. [TI ADS131M08, §§8.3.12, 8.5.1.7 and 8.5.1.8](https://www.ti.com/lit/ds/symlink/ads131m08.pdf)

The same test removed a complete frame at the first, middle and last positions of an eight frame block crossing `2^32`. CRC remained valid on the survivors. An independently supplied index and exclusive end identified the lost slots. Renumbering the successes shifted each diagnosis to the tail, and shortening the end watermark concealed the omission. Replacing one payload with an earlier frame at the current index passed CRC and the run count. An acquisition index must be tied to physical time and recovery state. A replay counter or a count of received SPI frames cannot establish that link.

A direct negative control of desktop `capture()` accepted raw payload lengths 0, 1, 23, 24, 1,535 and 1,537 bytes with success. Empty input produced 192 decoded bytes and a 1,535 byte input produced a full 1,536 byte output containing trailer bytes. The function generates a fresh CRC over whatever slice was supplied before parsing it. It also supplies STATUS `00FF`, which encodes the 16 bit length setting, while generating 24 bit words. Its test of the `BAD_ADC` reason injects an output bit flip. It does not validate the ADC STATUS flags. These are limitations of synthetic replay coverage. [Capture source](../../Firmware/replay.py#L290)

## Register and conversion contract

| Item | Datasheet derived V6 check |
| --- | --- |
| Initialization | Keep GP8 and GP14 low, GP9 and GP7 low, and both chip selects high through pin setup. Enable the ADC branch and wait for GP15 plus confirmed CLKIN and rail stability. The board holds ADC reset low while the translators are disabled. Hold hardware reset for at least 2,048 stable CLKIN cycles, 250 µs nominal, before making transactions. TI lists 5 µs register acquisition and 250 µs POR as typical. Check readiness and read back registers. Suppress science through startup, filter and analog settling. |
| Reset defaults | 24 bit words, MODE `0510`, CLOCK `FF0E`, GAIN1 and GAIN2 zero. At 8.192 MHz the HR default OSR 1024 gives 4 kS/s, so successful wire communication alone does not establish the planned data rate. ID at address `00` has high byte `28`. A complete SPI RESET `0011` gives reset response `FF28` in the following frame. |
| Proposed readback for bring up | MODE `0110` keeps 24 bit words, CCITT, SPI timeout, lagging channel DRDY and active low level output, and clears RESET. Input CRC and register map CRC are initially disabled. CLOCK `FF82` is the 32 kS/s candidate with all channels enabled, HR, OSR 128, driven CLKIN, internal reference and the on chip crystal amplifier disabled. CLOCK `FF86` gives 16 kS/s and `FF8E` gives 4 kS/s with the same choices. GAIN1 and GAIN2 remain zero for gain one. Keep CH0_CFG through CH7_CFG at zero for equal phase and normal analog inputs, and verify that global chop and current detection are disabled. Verify actual write, response and readback on the target. |
| Command serialization | One owner holds the ADC bus from the WREG or RREG request through the following response frame. Prior command determines word zero. A single RREG returns its register at word zero. A multiple register read returns its own acknowledgment, register words and CRC as a special frame. Decode it as such. Preserve reserved bits, use full RESET, check acknowledgement, CRC and readback, and document any acquisition interval consumed by commands. TI says WREG may execute even with failed DIN CRC. |
| Normal capture | Mode 1, MSB first, CS held through all 240 clocks. DOUT is prior NULL response/STATUS, then CH0 through CH7 signed two's complement, then CRC. Status and CRC are left aligned and their lowest wire byte is zero. Check the distinct STATUS conditions, including length and CRC type, RESET, resync, register map and DIN CRC error, when response context is NULL. Register map CRC is a separate optional mode over register addresses `02h` through `30h`. |
| Loss and recovery | TI specifies two FIFO entries per channel, DRDY can disappear when a read crosses conversion completion, and a FIFO recovery can emit a narrow transition. Pulse format can also skip an indication after an unread result. Use the conversion timebase and explicit gaps. After startup or a discontinuity, use a deliberate SYNC and new phase epoch or TI's two quick flush reads, prove recovery on the trace and exclude ambiguous conversions from science. |

[ADS131M08 §§6.6, 6.7, 8.3.5, 8.3.12, 8.3.13, 8.5.1 and 8.6](https://www.ti.com/lit/ds/symlink/ads131m08.pdf) · [V6 analog contract](../../Motherboard/Analog.txt)

Example MOSI byte prefixes generated from the TI command bit fields are `610000011000` for WREG MODE, with delayed ACK `410000`, and `618000ff8200` for WREG CLOCK, with delayed ACK `418000`. Pad the remainder of each ordinary frame with zero bytes if DIN CRC is off. A four register read from MODE sends `a10300` at the start of the request. With the candidate register data, the 18 byte response through its CRC word is `e10300011000ff820000000000000026c100`. These are desktop register vectors. TI's optional SPI timeout is 32,768 CLKIN cycles, about 4 ms, and cannot substitute for the conversion deadline.

The conversion clock is the active Y1 oscillator feeding U6 pin 23 through R81, with XTAL2 isolated. The native 2.490 and 2.292 mm segments agree with the layout note. Y1 pin 1 and VDD connect to AVDD. The YXC family sheet specifies 1.8 to 3.3 V, up to 3 ms startup and 45 to 55 percent duty at its stated load. The short part of an ideal 8.192 MHz cycle would be 54.93 ns, only 5.93 ns above TI's 49 ns minimum at the ADC pin. The documented steady rail corner of 3.260 V leaves 40 mV below Y1's operating ceiling before transient and temperature effects. Observe rail, startup, thresholds and duty at the receiver. U6 uses the same AVDD for analog and digital power. Y1 and host SCLK have independent clock sources; TI recommends a synchronous master and SPI clock for best performance. Verify noise, false coincidences and pulser response at changing phase with both card states. A sustained 20 ppm error alone moves a projection from one nominal anchor by about 52 seconds over 30 days. Timestamp against measured anchors and calibrated conversion cadence. [YXC YSO110TR, pp. 1 to 3](https://datasheet.lcsc.com/datasheet/pdf/b336a5b52993e15e0134a8f3d7decec7.pdf?productCode=C7425393) · [TI ADS131M08](https://www.ti.com/lit/ds/symlink/ads131m08.pdf) · [V6 status](../../Control.md#assembly-and-power-checks)

## Timing and contention

I independently compared 186 schematic and PCB pad assignments across the header, ADC, clock, signal translation and SD path using a fresh KiCad XML export from the copied schematic. The ADC serial clock is GP2 through U45 and R420 to U6, with 30.379, 2.848 and 80.592 mm of track on those three nets. ADC DOUT is 83.832 mm to U45 plus 33.397 mm total on GP4 after U45, including its pull branch. Neither trace sum includes the host, connector or via barrels. U45 OE and U46 OE use GP15. GP14 enters U46 to enable the SD regulator and directly enables U47, whose B rail is SD_3V3. SD SCK is GP10 through U47 and R430. There is no copper sharing between ADC SCLK and SD SCK. [Native schematic](../../Motherboard/Motherboard.kicad_sch) · [Native routing](../../Motherboard/Motherboard.kicad_pcb) · [Service map](../../Motherboard/Layout.txt)

| Actual SCLK and format | 240 bit wire time | Time left at 32 kS/s before overhead | Nominal half cycle minus 42 ns |
| --- | ---: | ---: | ---: |
| 12.5 MHz, 50 MHz / 4 | 19.20 µs | 12.05 µs | −2 ns |
| 12 MHz, 48 MHz / 4 | 20.00 µs | 11.25 µs | −0.33 ns |
| 8.333333 MHz, 50 MHz / 6 | 28.80 µs | 2.45 µs | +18 ns |
| 8 MHz, 48 MHz / 6 | 30.00 µs | 1.25 µs | +20.5 ns |
| 6.25 MHz, 50 MHz / 8 | 38.40 µs | −7.15 µs | +38 ns |
| 6 MHz, 48 MHz / 8 | 40.00 µs | −8.75 µs | +41.33 ns |

The same data bit crosses U45 outbound for SCLK, U6 clock to output and U45 return. The 42 ns component sum is 11 + 20 + 11 ns for the stated voltage and laboratory loads. TXU delay uses 5 pF and a 10 kΩ load and measures at half the supply. TI uses 20 pF and 100 kΩ on ADC DOUT. Actual load, threshold, return flight time, host receive setup, clock skew and ringing reduce confidence in the positive residual. At the ADC, check CS low at least 16 ns before first SCLK rising, CS rising at least 10 ns after final falling, CS high at least 15 ns, SCLK high and low at least 20 ns, DIN setup 5 ns and hold 10 ns. Check first DOUT separately against TI's up to 50 ns from CS to output driven. Both 12.5 MHz and 12 MHz fail the return path at rated delays before board and receiver allowance. [TI ADS131M08 §§6.6 and 6.7](https://www.ti.com/lit/ds/symlink/ads131m08.pdf) · [TI TXU0304 §7.11 and Table 8-1](https://www.ti.com/lit/ds/symlink/txu0304.pdf)

RP2350 SPI derives SCLK by dividing its peripheral clock by an even prescaler and an integer postdivider. Read back `clk_peri`, actual SPI divider and SCLK. The packaged SDK rounds down to an attainable rate: if the clock is 50 MHz, a request of 8,333,000 Hz selects 6.25 MHz, whereas 8,333,333 Hz selects the divide by six setting. Verify the linked provider version's behavior and measured SCLK. A 24 bit word uses three consecutive 8 bit transfers or correctly aligned hardware packing under one CS. A 32 bit software slot adds no wire clocks, but switching the ADC to 32 bit words takes 38.40 µs at 8.333 MHz, which cannot sustain 32 kS/s. At 16 kS/s the stock 8 MHz wire time leaves 32.50 µs for overhead, and a slower 6 MHz trial leaves 22.50 µs. A lower science rate needs pulser and threshold requalification. [RP2350 datasheet §12.3](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf) · [Pico SDK SPI divider](https://github.com/raspberrypi/pico-sdk/blob/master/src/rp2_common/hardware_spi/spi.c)

**The released core points to 48 MHz `clk_peri`.** The ISS300 1.4.0 startup calls `set_sys_clock_khz(F_CPU / 1000, true)` because its 50 MHz target differs from RP2350's 150 MHz default. In the provider's ARM `libpico.a` the last call from `set_sys_clock_pll` is `clock_configure_undivided(6, 0, 2, 48000000)`. The instruction at 0x46 loads the 48 MHz literal `0x02dc6c00` at 0x54. SDK enum 6 is `clk_peri` and auxiliary source 2 is PLL_USB. The release ZIP matches the published SHA-256. Its ARM archive is byte identical to the inspected tagged archive, and the release link recipe explicitly links it. The packaged SDK SPI divider uses `clock_get_hz(clk_peri)`. I compiled that exact function with a desktop register shim and checked nine requests on both clocks. A 12.5 MHz request returns 12 MHz at 48 MHz peripheral clock. At stock dividers, both 8,333,000 and 8,333,333 Hz requests select 8 MHz on 48 MHz; a request one hertz below 8 MHz drops to 6 MHz. A firmware clock change needs provider compatibility and renewed UART/SPI timing verification. Use the stricter 1.25 µs budget until a linked build and scope establish different clock settings. [Tagged startup](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/cores/rp2040/main.cpp#L91-L126) · [Tagged ARM library](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/lib/rp2350/libpico.a) · [Pinned clock source](https://github.com/raspberrypi/pico-sdk/blob/8fcd44a1718337861214ba5499a8faceea2bfa1d/src/rp2_common/hardware_clocks/clocks.c#L353-L402) · [Pinned SPI divider](https://github.com/raspberrypi/pico-sdk/blob/8fcd44a1718337861214ba5499a8faceea2bfa1d/src/rp2_common/hardware_spi/spi.c#L42-L80)

The 50 MHz core has 1,562.5 cycles per conversion. Polling a synchronous 30 µs transfer at stock speed occupies about 1,500 cycles of wall clock and leaves about 62.5 cycles on that same service path. At 8.333 MHz those figures are 1,440 and 122.5. DMA removes much of that CPU occupancy when it is already armed. The tagged Arduino async SPI claims and sets up both channels on each transfer and requires completion handling. It offers no automatic DRDY launch or full frame CS guarantee. The two buses still contend for memory, DMA service, task or IRQ time and power. The current checkout includes no V6 target entry point, ADC driver, waveform SD driver, scheduler or linked map to verify those resources. The installed Arduino IDE has a CLI, with ISS300 absent from the normal local package directory. The V5 ADC copy expects 16 bit words and refers to its V5 compile configuration. A syntax check of the copied V5 ADC source stops at its missing V5 `r45_cfg.h`. The V5 host sketch talks to the separate V5 processor in mode 3 and drives GP13 as reset. GP13 is SD CS in V6. [V5 ADC header](../../Firmware/V5%20ADC/r45_ads131.h) · [V5 host code](../../Firmware/V5%20Host/R45Host/src/R45Host.cpp) · [Tagged provider SPI](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/libraries/SPI/src/SPI.cpp)

I compiled the provider MicroLab v1.0.0 C and C++ sources on the desktop with an instrumented UART and virtual clock. Startup consumed 1,005 virtual ms and initialized UART GP20/21 at 500 kbaud with a 1,024 byte RX FIFO request. The duplicate begin was a no-op. A partial packet used 23 virtual clock reads under a 1 ms incrementing clock stub. The real source has a roughly one second startup wait and a 20 ms midpacket timeout within background service. It also serializes each flush synchronously through the released platform's `SerialUART::write`, which feeds `uart_putc_raw` in a loop. Twenty legal maximum length test rows produced 3,060 CSV bytes and 3,128 framed bytes. That is 62.56 ms at 500 kbaud, 8N1, with CPU waiting for much of it once the hardware TX FIFO fills. Four bodies of 88 characters, the replay's three event packet length, took 531 framed bytes or 10.62 ms on the wire. Stack a long flush and partial packet wait when sizing buffers. The 21st queued write was refused, and a row accepted by `write()` disappeared after an injected UART failure and repeat flush. The 88 character body must be sent as the `data` argument with the topic separately. The replay writes a complete synthesized CSV row straight to disk. [Provider library](https://github.com/MarkSkinner92/MicroLabLibrary/blob/v1.0.0/src/microlab.cpp#L305-L415) · [Tagged UART implementation](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/cores/rp2040/SerialUART.cpp#L442-L467) · [Replay row code](../../Firmware/replay.py#L132)

## Independent scheduling and memory checks

I used integer nanosecond conversion ticks and blocked launch windows with an independent interval count to check results. A frame is clean only if CS and its 240 clocks complete strictly before the following conversion. The gated model records a deadline miss and skips the late read. The blind model clocks it and suppresses the next edge if the transfer crosses a conversion. Physical conversion values and exact FIFO overwrite order were outside the model. The fixed framing allowance was 100 ns. The random seed was 13108.

| Stimulus | Result |
| --- | --- |
| 50 MHz peripheral clock / 6, one second, launch delays 0 to 2 µs | 32,000 clean modeled slots, minimum 350 ns headroom. |
| Same wire rate, fixed 2,349 ns or 2,350 ns launch | 32,000 clean with 1 ns remaining at 2,349 ns. Zero clean at 2,350 ns. One added nanosecond of transfer cost also eliminates the boundary pass. |
| Same wire rate, uniform seeded launch delays 0 to 3 µs | Gated model. 25,060 clean, 6,940 late. Blind model. 20,550 clean, 5,725 late, 5,725 next edges suppressed. |
| Same wire rate, 3 µs blocked launch every 10 ms | 90 late slots at phase 0, 1 or 31,249 ns. Zero late with blockers centered 15,625 ns after the conversion tick. |
| Stock 48 MHz / 6, fixed 1.50 µs launch | All 32,000 modeled slots late even with no SD traffic. At 1,149 ns the margin is 1 ns and a 1 ns shorter conversion period removes it. At 500 ns launch delay, 29 interbyte gaps of 20 ns leave 70 ns. Gaps of 125 ns fail every slot. |
| 50 MHz / 8 with 24 bit data | Zero clean slots at 32 kS/s even with zero launch delay. At 16 kS/s a fixed 3 µs launch still leaves 21.0 µs. |
| 0.1 ms, 1 ms, 20 ms, 100 ms, 1 s and 5 s blackout on the same capture service path | At /6 of 50 MHz, the isolated test lost guaranteed reads in 4, 32, 640, 3,200, 32,000 and 160,000 scheduled slots. Independent interval arithmetic matched every count. A writer running independently of capture has different effects. |

A 64 KiB buffer holds 1,638 complete 40 byte slots, or 51.1875 ms. In the model with autonomous capture and paused consumption, a 51.2 ms pause can overflow one slot, and a 100 ms or five second pause can overflow 1,562 or 158,362 slots, respectively. A 63.7 ms producer interval produces 2,039 slots at the worst phase and overflows 401. A 32 byte slot extends the same memory to 64 ms, if timestamps and metadata fit the layout. RP2350 DMA address ring wrapping tops out at 32 KiB for a channel. A 64 KiB logical ring needs deliberate buffer turnover or chaining. ADC TX/RX on SPI0 and SD TX/RX on SPI1 can use separate DREQs. Inspect actual channels, buffer bounds, stack, static data, heap, XIP stalls and ownership in the linked 512 KiB main SRAM configuration, with its two 4 KiB scratch banks accounted for separately. A bigger buffer cannot restore conversions missed before transfer launch. [RP2350 datasheet, SRAM and DMA chapters](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf) · [Provider link template](https://github.com/MarkSkinner92/arduino-microlab/blob/1.4.0/lib/rp2350/memmap_default.ld)

A second combined run used stock 8 MHz, a 500 ns launch cost, a 20 ms provider packet wait, the mock's calculated UART serialization time and a following 1 ms SD pause as adjacent launch blockers. With four rows it left 1,012 slots without a guaranteed clean read on a shared capture service path. With twenty maximum rows it left 2,674. If an independently armed producer kept acquiring and only its consumer stalled, the respective 40 byte slot high water marks were 1,013 and 1,638, with zero and 1,037 ring drops. This conservative model admits an arriving slot before same tick consumption and permits a two slot drain on each unblocked tick.

The separate waveform queue test starts empty, assumes capture and event service continue, enqueues before draining at the exact stall end, and retires one record every 5 ms after release. At ten evenly spaced events/s, 1,563 byte raw records fill 31,260 of 32,768 bytes with 20 records. Across arrival phases 0, 25 and 99 ms, five seconds blocked omitted 30 or 31 records. Fifty arrivals alone need 78,150 bytes, with 79,713 bytes needed if one more record arrives before service at release, before bookkeeping. At 805 bytes per window, five seconds omitted ten or eleven. An intentionally clustered 100 windows across 100 ms lost 80 raw windows when the writer was paused for the full burst. These are schedule bounds. Real event bursts, filesystem allocation, card busy time, compression cost and recovery latency require measurement. Long run storage must also cross the 4 GiB file boundary by supporting larger files or rotating segments. [Replay capacity and stall assumptions](../../Firmware/Data%20replay.md#capacity-and-timing)

Thirty days at 32 kS/s spans 82,944,000,000 conversions. A 32 bit frame index wraps after 37.28 hours. A five second timestamp replay with an ideal anchor, known ±20 ppm rate error and independent ±1 µs timestamp jitter found false index shifts by about 0.74 s on a nominal 32 kHz grid. Matching the modeled rate recovered all four injected gaps, including the first and last slots, with zero wrong indices at each of −20, 0 and +20 ppm. Record a calibrated phase and rate with each run epoch, preserve a 64 bit index, and interval-tag exposure that becomes uncertain during reanchoring or rollback.

## Hardware acceptance protocol

1. Inspect the exact MicroLab processor marking and card seating. With the SD rail disabled, capture HOST_3V3, AVDD, Y1 output or the ADC side of R81, GP15, GP7 and ADC DRDY through a cold start and power recovery. Confirm safe pin directions, oscillator duty at U6, valid supply throughout acquisition and reset after the oscillator has started. P1.10 and P1.13 expose GP15 and GP6. Use a low capacitance probe with a short return at an existing digital terminal. [Motherboard access map](../../Motherboard/Layout.txt)
2. Start with 4 kS/s and a slow stable SCLK, such as 2 MHz. Save a complete mode 1, 240 clock trace from J1 GP2/3/4/5/6 and, for margin measurements, both sides of U45 and U6 SCLK, DIN, DOUT and CS. Check the CS/DIN limits above and host data validity including first and last bits. Verify the startup register and response sequence and two known internal input levels per channel. Follow with distinct signed, timed injections at each detector path to prove station order, sign, phase and correct readback after returning to normal inputs. Discard startup transients before setting thresholds.
3. Record measured `clk_sys`, `clk_peri`, SCLK divider, actual secondary bus state, image identifier and linked resource map. Progress through 16 kS/s to 32 kS/s at the verified SPI rate. Use an independently captured conversion timebase. For 32 kS/s, divide CLKIN by 256 and establish conversion phase from SYNC and valid conversions. Collect ADC side DRDY, host side DRDY, both CS signals, ADC and SD SCLK, and an independent pulser marker. Count expected conversion slots from that timebase. Checking only observed DRDY edges can miss a conversion when a read straddles its boundary. Use continuous edge or hardware counters with segmented fast traces so the analyzer can prove its own capture continuity. Use a deskewed oscilloscope for setup, thresholds, rail droop, ringing and clock duty. Resolve intervals well below the 5.93 ns modeled CLKIN duty margin. Account for the probe load when judging a pass.
4. Repeat under concurrent maximum planned capture and compression work, SD block writes, file rotation and nearly full media, provider UART traffic and telemetry flush, temperature reads and dark acquisition. Sweep pulse phase and writer burst phase so a favorable alignment cannot mask the failure. Check at relevant supply and operating temperature corners. At each required operating point, retain a continuous 30 minute run with zero CRC failures or unexplained frame, index, phase, payload or telemetry loss. Record a positive worst case electrical setup and conversion margin that exceeds measurement uncertainty, plus linked RAM, CPU and queue high water. Run a separate long retention and retrieval test on the real card and provider allocation. [Earlier qualification outline](../../Archive/Acquisition.md#what-runs-on-microlab)
5. On bench media, separately induce a known missed acquisition, an incomplete frame, an output corruption, a slow or rejected write, and abrupt power interruption. Catch any interval whose identity is ambiguous, recover with the FIFO procedure, and reconcile expected conversions, successful frame transfers, valid samples, reported CRC errors, gaps, stalls, produced event IDs, admitted rows and retrieved records. Check the persisted run ID and end watermark after restart. Keep the final unknown tail explicit when both media lose their end record. Record dark and pulser baselines with the card enabled and disabled. Authorize hardware work separately.

## Sample freshness after restart

**The format cannot distinguish a new equal conversion from an earlier equal conversion assigned the new run and sample index.** I tested the first slot of a 64 frame window under run IDs 18 and 19, with sequence 2 and trigger index 32 in each run. An untouched run 18 record has a different run ID. When both histories produce the same ADC word bytes with STATUS `01FF` and CRC16 `3F79`, relabeling the earlier frame at capture makes the run 19 event row and waveform record byte identical at 59 and 68 bytes. The waveform CRC32 protects the attached run, event, trigger frame and payload as encoded. The provider payload CRC32 protects its topic, run and packet sequence along with the event data. Neither identifies the conversion that originally supplied those bytes. The waveform holds eight channel codes per slot. It carries no per slot ADC status, CRC, timestamp or hardware conversion number. A clean STATUS can repeat after startup flags are cleared. This is a counterexample in the available format, with no claim that silicon reused a frame after a clean reset. [Replay format and parser](../../Firmware/replay.py) · [TI ADC, §§8.3.12, 8.5.1 and 8.6.2](https://www.ti.com/lit/ds/symlink/ads131m08.pdf)

The tagged MicroLab API exposes no DRDY event or ADC conversion counter. Its time methods use processor milliseconds plus a coprocessor RTC offset, and mission time can freeze. Calls to `write()` use the queue admission time. Later time synchronization can patch pending rows. At 32 kS/s, one millisecond corresponds to 32 conversions. In the replay format, replacing both leading CSV timestamp fields left the checksum and parsed event unchanged. An RTC anchor can orient a run in UTC. It supplies no independent conversion timestamp. A future firmware capture of GP6 with a hardware timer or PIO could log observed edges separately from SPI completion, pending resource and timing validation. The ADC can suppress a DRDY indication during an overlapping read, so even a separate GP6 edge counter needs a measured cadence model to account for missing slots. [Provider API header](https://github.com/MarkSkinner92/MicroLabLibrary/blob/1c90416f03f2cd0b7cce6b4c382cf16071d15487/src/MicroLab.h) · [Provider time implementation](https://github.com/MarkSkinner92/MicroLabLibrary/blob/1c90416f03f2cd0b7cce6b4c382cf16071d15487/src/microlab.cpp#L283-L303) · [Provider write timestamp](https://github.com/MarkSkinner92/MicroLabLibrary/blob/1c90416f03f2cd0b7cce6b4c382cf16071d15487/src/microlab.cpp#L628-L631) · [TI DRDY behavior](https://www.ti.com/lit/ds/symlink/ads131m08.pdf)

**Least invasive bench check.** Passively log GP6 at P1.13 and ADC CS at P1.12 on one independent logic analyzer timebase. This shows whether a restart or pause lacked an expected read or straddled the next ready slot. For suppressed edges or loss of phase, add CLKIN at the ADC side of R81 and SYNC/RESET to recover the slot count. For a direct freshness challenge add ADC SCLK and DOUT and record an external pulser marker on the same analyzer. Use distinct signed levels on one channel before and after the restart, allow filter settling and compare the independently observed SPI payload with the first retained payload. A deliberately repeated equal level is the passing control. My signed fixture changed CH0 from +100,000 to −100,000. Both CRC16 values were valid, `3F79` and `BF3C`. A stale first slot remained detectable against the independent sign expectation while leaving the unrelated CH1 event row identical. Timing traces alone can establish when a transaction occurred, with the marker needed to challenge stale data when the transferred samples might legitimately be equal. [Existing access pads](../../Motherboard/Layout.txt)

<details>

<summary>Restart counterexample reproduction</summary>

Copy `Firmware/replay.py` and the following program into a fresh private directory under V6. I ran `python3 -B "$scratch/freshness.py" "$scratch/replay.py"`. Expected output is CRCs `3f79 bf3c`, lengths `59 68`, and 32 frames per millisecond.

```python
from binascii import crc_hqx
from io import BytesIO
from runpy import run_path
from sys import argv

m = run_path(argv[1])
before, after = 18, 19
event, trigger = 1, 32
steady = bytes.fromhex("a08601") + bytes(21)  # CH0 = +100000, other channels zero
changed = (-100000).to_bytes(3, "little", signed=True) + bytes(21)

def adc(sample):
    data = bytes.fromhex("01ff00") + b"".join(sample[i:i+3][::-1] for i in range(0,24,3))
    return data + crc_hqx(data,0xffff).to_bytes(2,"big") + bytes(1)

def stored(run, first, remaining):
    def payload(wire):
        assert crc_hqx(wire[:29],0xffff)==0
        return b"".join(wire[i:i+3][::-1] for i in range(3,27,3))
    raw = payload(first) + payload(remaining)*63
    body = m["EVENT"].pack(event, trigger, 0, 2, 0)  # Trigger metadata on CH1
    return (m["row"](b"E",run,2,body,trigger),
            m["waveform"](run,event,trigger,raw))

old, fresh_equal = adc(steady), adc(steady)
assert old == fresh_equal
assert stored(before,old,old) != stored(after,old,fresh_equal)
assert stored(after,fresh_equal,fresh_equal) == stored(after,old,fresh_equal)

marked = adc(changed)
assert marked != old and all(crc_hqx(w[:29],0xffff)==0 for w in (old,marked))
fresh_row,fresh_wave = stored(after,marked,marked)
stale_row,stale_wave = stored(after,old,marked)
assert fresh_row==stale_row and fresh_wave!=stale_wave
assert int.from_bytes(old[3:6],"big",signed=True)==100000
assert int.from_bytes(marked[3:6],"big",signed=True)==-100000

line = stored(after,old,fresh_equal)[0]
later = b"9999999999999,99999," + line.split(b",",2)[2]
a,b = (m["History"]({}, {}, {}, {}, {}, set(), {}) for _ in range(2))
m["read_host"](BytesIO(line),a)
m["read_host"](BytesIO(later),b)
assert a==b and a.bad_rows==b.bad_rows==0
assert {i*1000//m["RATE"] for i in range(32,64)}=={1}
print("ADC CRCs",old[27:29].hex(),marked[27:29].hex())
print("Store row bytes / waveform bytes",*[len(v) for v in stored(after,old,fresh_equal)])
print("Equal and stale bytes alias. Marker changes CH0 sign. 32 frames share a millisecond.")
```

</details>

## Source versions and hashes

Observed November 30, 2026, on the V6 checkout. The physical working directory resolves to `ISS/V6`. SHA-256 identifies bytes read. The current schematic, PCB and replay still matched their private copies after testing.

| Input | SHA-256 or immutable reference |
| --- | --- |
| [V6 motherboard PCB](../../Motherboard/Motherboard.kicad_pcb) | `931c4a99ce249761e82ca779796b69e47bb5e0ee371f6a3b9e3461040999160a` |
| [V6 motherboard schematic](../../Motherboard/Motherboard.kicad_sch) | `84483756c48a700dd670cabb52156844faafbff7a8f19d448fc54745a7fd9787` |
| [V6 replay](../../Firmware/replay.py) | `bc5dcf59fe4fc440d18609801fe4b53fab5789017208b8b117601a257a6c266c` |
| [Original provider guide](../../Mechanical/MicroLab/IRLD1-ISS%20Research%20Lab%20MicroLab-111026-234518.pdf) | `5a1069a6a166c4219daf0f670178662131a606cc62baa74fb13b78a91fd65ee8` |
| [Provider DEV1 schematic](../../Mechanical/MicroLab/ISS300_Exp_DEV1_PCB6047.pdf) | `48ed2b863ebb2beb824820bc5ac1e160abb61c871239af213d4aa9f8fb9e05d5` |
| [Team processor correction](../../Mechanical/MicroLab/MicroLab-Current-Guide-Team-Correction-20261011.pdf) | `d9488b7a9ffa7ab900952393a7f47106d153ecdb4bb27385f828ad2b2be36d8a` |
| [Provider toolchain instructions](../../Firmware/MicroLab/IRLD1-3.%20Configuring%20Your%20Arduino%20IDE-170926-225318.pdf) | `3e4b6a244245edfdd0ffebae615c630f8146dff3d2d7875c11f360d35b086c37` |
| [V5 ADC C source](../../Firmware/V5%20ADC/r45_ads131.c) | `f36dc545ba61d3cfbea70de92ced7e57655b7499c8d6c9c69bd58e712d260e2e` |
| [V5 ADC header](../../Firmware/V5%20ADC/r45_ads131.h) | `1600591ff712f8bdef0e2c820d5eb87c1c663f088b19a22fd44bd8748c0764dd` |
| [V5 host C++](../../Firmware/V5%20Host/R45Host/src/R45Host.cpp) | `9891a815683aa96df20ced46e24816e49e405fcb630c240b87d28589590d0773` |
| [Provider template](../../Firmware/MicroLab/Provider%20Example/Microlab-Template.ino) | `64c312451bb9a424b27594406fc75b1bcfff72d4c7ee5e5459a6986eff54672a` |
| [TI ADS131M08 SBAS950B](https://www.ti.com/lit/ds/symlink/ads131m08.pdf) | `ce4fc7801d21b70154cad7a105b832065ae949a6bad8f90903a1e9f9fbebbbcd` |
| [TI TXU0304 SCES935A](https://www.ti.com/lit/ds/symlink/txu0304.pdf) | `425338d941c0f63da7c2f9dc23136161de457e137394d9b10e38bb0bd602550f` |
| [RP2350 datasheet release 9](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf) | `b048edd5bed92643912697e04c70f3e482c9b7db88375863d21faf1cae09c537` |
| [YXC YSO110TR sheet](https://datasheet.lcsc.com/datasheet/pdf/b336a5b52993e15e0134a8f3d7decec7.pdf?productCode=C7425393) | `d155dd2bc59fe81f90c6c434328061beb8159ce3c6d0538de4ce96c34d44b8e5` |
| [ISS300 platform 1.4.0 asset](https://github.com/MarkSkinner92/arduino-microlab/releases/tag/1.4.0) | `86b492aafa3fe353156ff16fcb2a54af860d32a479e7a5e892c53b88ad8787bc` · tag commit `a1277666dfb80b9b7c7fad4063ce7d89ba495358` |
| ISS300 package ARM SDK library | `110eae82e417264d230e601437e6c1f916cc7c30f01c8ca61aa25b25301058e6` · SDK source `8fcd44a1718337861214ba5499a8faceea2bfa1d` |
| ISS300 package SdFat configuration | `7889975cad262158e1623c873730210c41c55c2198830d668952b82e588ff7cc` · submodule `cda057318bec196183d4cc92b01bc1dd64bbfb02` |
| [MicroLab library v1.0.0 asset](https://github.com/MarkSkinner92/MicroLabLibrary/releases/tag/v1.0.0) | `fb9e52f4c14ef53d42de00b7fcda70f34d1abb101a21a1486dea4fd4c8fcfc66` · tag commit `1c90416f03f2cd0b7cce6b4c382cf16071d15487` |
| MicroLab library `microlab.cpp` | `20c4b169a305f8b87c903bc35253fb663b92fc4b21a2678c7de853384eba85a3` · all twelve compiled sources matched the library release asset byte for byte |

## Reproduction

The checks ran on macOS using Python 3.14.10, Apple Clang 21.0.0, KiCad 10.0.8 and the bundled Poppler. The replay was unmodified. The wire and scheduler tests are independent test programs. The provider mock runs the exact provider library source with a desktop UART stub and has no MCU or card timing fidelity.

<details>

<summary>Commands and test programs</summary>

Start from V6 and use a fresh disposable directory. Save the named snippets below at the corresponding paths. The downloaded archives are evidence inputs and need no installation. Use their recorded hashes, and remove the fresh scratch directory after the rerun.

```sh
scratch=$(mktemp -d 'Verification/Engineering studies/.05-recheck.XXXXXXXX')
mkdir -p "$scratch/inputs" "$scratch/vendor/library/src" "$scratch/mock/pico"
mkdir -p "$scratch/kicad/config" "$scratch/kicad/cache"
cp -p Firmware/replay.py 'Firmware/V5 ADC/r45_ads131.c' 'Firmware/V5 ADC/r45_ads131.h' "$scratch/inputs/"
cp -p Motherboard/Motherboard.kicad_pcb Motherboard/Motherboard.kicad_sch "$scratch/inputs/"
cp -p Motherboard/Analog.kicad_sym Motherboard/PowerParts.kicad_sym Motherboard/LowerSensors.kicad_sym Motherboard/sym-lib-table "$scratch/inputs/"
cp -p 'Mechanical/MicroLab/IRLD1-ISS Research Lab MicroLab-111026-234518.pdf' "$scratch/inputs/"
pdftoppm -f 6 -l 7 -r 120 -png "$scratch/inputs/IRLD1-ISS Research Lab MicroLab-111026-234518.pdf" "$scratch/provider-pin"
/usr/bin/time -p python3 -B "$scratch/inputs/replay.py"
KICAD_CONFIG_HOME="$scratch/kicad/config" XDG_CACHE_HOME="$scratch/kicad/cache" \
  /Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli sch export netlist \
  --format kicadxml -o "$scratch/kicad/native.xml" "$scratch/inputs/Motherboard.kicad_sch"
python3 -B "$scratch/pcb_pins.py" "$scratch/inputs/Motherboard.kicad_pcb" "$scratch/kicad/native.xml"
python3 -B "$scratch/crc_check.py"
python3 -B "$scratch/register_epoch.py"
python3 -B "$scratch/schedule.py"
# Expected missing V5 configuration diagnostic
clang -std=c11 -fsyntax-only "$scratch/inputs/r45_ads131.c"
```

For the architecture check, extract the ARM library and SDK SPI source from the public archive. I normalized member separators and validated the asset SHA-256 first. The real `platform.txt`, `boards.txt`, `SdFatConfig.h`, `main.cpp` and SDK `spi.c` were read the same way.

```sh
curl --connect-timeout 5 --max-time 50 -fsSL --max-filesize 110000000 \
  'https://github.com/MarkSkinner92/arduino-microlab/releases/download/1.4.0/microlab-1.4.0.zip' \
  -o "$scratch/vendor/platform-1.4.0.zip"
shasum -a 256 "$scratch/vendor/platform-1.4.0.zip"
python3 -B - "$scratch/vendor" <<'PY'
from pathlib import Path
import hashlib, sys, zipfile
d = Path(sys.argv[1])
p = d / 'platform-1.4.0.zip'
assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest() == '86b492aafa3fe353156ff16fcb2a54af860d32a479e7a5e892c53b88ad8787bc'
with zipfile.ZipFile(p) as z:
    by_path = {n.replace(chr(92),'/'): n for n in z.namelist()}
    for name in ('lib/rp2350/libpico.a','pico-sdk/src/rp2_common/hardware_spi/spi.c'):
        n = by_path['microlab-1.4.0/' + name]
        (d / Path(name).name).write_bytes(z.read(n))
PY
objdump -dr -s --section=.text.set_sys_clock_pll "$scratch/vendor/libpico.a"
python3 -B "$scratch/check_divider.py" "$scratch/vendor/spi.c"
```

For the provider test, copy the tagged library source files to `$scratch/vendor/library/src` and save the hosts below. The library source files can also be read directly from the published library ZIP after checking its hash. The executable used a simulated clock, received no credentials and never connected to a coprocessor.

```sh
src="$scratch/vendor/library/src"
for f in MicroLab.h command_reader.cpp command_reader.h control_data_cache.cpp control_data_cache.h http_request_helper.cpp http_request_helper.h microlab.cpp outbound_data_cache.cpp outbound_data_cache.h tiny-json.c tiny-json.h; do
  curl --connect-timeout 4 --max-time 10 -fsSL \
    "https://raw.githubusercontent.com/MarkSkinner92/MicroLabLibrary/v1.0.0/src/$f" -o "$src/$f"
done
clang -std=c11 -O2 -c "$src/tiny-json.c" -o "$scratch/mock/tiny-json.o"
clang++ -std=c++17 -O2 -I "$scratch/mock" -I "$src" "$src/"*.cpp \
  "$scratch/mock/tiny-json.o" "$scratch/mock/check_provider.cpp" -o "$scratch/mock/check_provider"
"$scratch/mock/check_provider"
```

#### `$scratch/pcb_pins.py`

```python
from pathlib import Path
import re
import sys

source = Path(sys.argv[1]).read_text()
parts = {}
for block in re.split(r'^\t\(footprint ', source, flags=re.M)[1:]:
    block = block.split("\n\t)\n", 1)[0]
    ref = re.search(r'\(property "Reference" "([^"]+)"', block).group(1)
    value = re.search(r'\(property "Value" "([^"]+)"', block).group(1)
    pads = {}
    for p in re.split(r'^\t\t\(pad ', block, flags=re.M)[1:]:
        p = p.split("\n\t\t)\n", 1)[0]
        num = int(re.match(r'"(\d+)"', p).group(1)) if re.match(r'"(\d+)"', p) else None
        net = re.search(r'\(net "(.*?)"\)', p)
        if num is not None and net:
            pads[num] = net.group(1)
    parts[ref] = (value, pads)

host = [f"GP{i}" for i in [1,0,3,2,5,4,7,6,9,8,11,10,13,12,15,14]]
host += [None,"GND",None,None,None,None,"GP26","GP27","GP28","GP29",
         "HOST_3V3","HOST_3V3","GND","HOST_3V3","GND","HOST_12V","HOST_12V","HOST_12V"]
j1 = parts['J1'][1]
seen_isolated = set()
for pad, expected in enumerate(host,1):
    actual = j1[pad]
    assert actual == expected or (expected is None and 'unconnected-' in actual)
    if expected is None:
        assert actual not in seen_isolated
        assert sum(actual in p.values() for _,p in parts.values()) == 1
        seen_isolated.add(actual)
print("provider header comparison 34/34 with five isolated lands")
for ref in ('U6','U43','U44','U45','U46','U47','Y1','R81','J4','Q40'):
    val,pads = parts[ref]
    print(ref,val,sorted(pads.items()))
for ref,(val,pads) in parts.items():
    if any(re.search(r'OSC|REG_?PG',n) for n in pads.values()):
        print(ref,val,sorted(pads.items()))

from collections import defaultdict
from math import dist
from xml.etree import ElementTree
if len(sys.argv)>2:
    all_nets = ElementTree.parse(sys.argv[2]).findall("./nets/net")
    xml = {(n.get('ref'),int(n.get('pin'))): net.get('name')
           for net in all_nets for n in net.findall('node') if n.get('pin').isdigit()}
    checked = 0
    for ref in ('J1','J4','U6','U43','U44','U45','U46','U47','Y1','R81','R420','R421','R422',
                'R423','R424','R425','R426','R427','R428','R429','R430','R431','R432','R433',
                'R434','R435','R436','R437','R438','R439','R440','R441','R442'):
        for pn, net in parts[ref][1].items():
            assert net == xml[(ref,pn)], (ref,pn,net,xml.get((ref,pn)))
            checked += 1
    print("native schematic / PCB pad assignments agreed", checked)
members = defaultdict(set)
for ref,(value,pads) in parts.items():
    for pin, net in pads.items():
        members[net].add((ref,pin))
lengths = defaultdict(float)
via = defaultdict(int)
for typ, block in re.findall(r'^\t\((segment|via)\s+(.*?)^\t\)',source,re.M|re.S):
    net = re.search(r'\(net "(.*?)"\)',block).group(1)
    if typ=='via':
        via[net] += 1
    else:
        endpoints = [tuple(float(n) for n in re.split(r'\s+',re.search(r'\('+tag+r' (.*?)\)',block).group(1))) for tag in ('start','end')]
        lengths[net] += dist(*endpoints)

assert lengths['MCLK'] > 0 and lengths['ADC_SCLK'] > 50
for net in ['GP2','/CLK_DRIVE','ADC_SCLK','GP3','/DIN_DRIVE','ADC_DIN','GP4','ADC_DOUT','GP5','ADC_CS_N','GP6','ADC_DRDY_N','GP7','ADC_RESET_N','GP15','GP8','GP9','GP14','GP13','GP12','/SD_RX','/SD_CLK_DR','MCLK','Net-(Y1-OUT)']:
    print(f"{net:15} {lengths[net]:7.3f} mm {via[net]} vias", sorted(members[net]))
```

#### `$scratch/crc_check.py`

```python
from binascii import crc_hqx
from itertools import combinations
from pathlib import Path
from random import Random
from runpy import run_path

POLY, SEED = 0x1021, 0xFFFF
CRC_BITS = 232
CHANNELS = [-8388608, -8388607, -65537, -1, 0, 1, 0x123456, 8388607]
STATUS = bytes.fromhex("01ff00")
DATA = STATUS + b"".join(n.to_bytes(3, "big", signed=True) for n in CHANNELS)

def bit_crc(data, poly=POLY):
    rem = SEED
    for b in data:
        for bit in range(7, -1, -1):
            feedback = ((rem >> 15) ^ (b >> bit)) & 1
            rem = (rem << 1) & 0xFFFF
            if feedback:
                rem ^= poly
    return rem

def make_wire(data):
    return data + bit_crc(data).to_bytes(2, "big") + b"\x00"

def matches(frame):
    return len(frame) == 30 and bit_crc(frame[:27]) == int.from_bytes(frame[27:29], "big")

def strict(frame):
    return matches(frame) and frame[2] == frame[29] == 0

def decode(frame):
    assert strict(frame)
    return [int.from_bytes(frame[k:k+3], "big", signed=True) for k in range(3, 27, 3)]

assert bit_crc(b"123456789") == crc_hqx(b"123456789", SEED) == 0x29B1
assert bit_crc(b"123456789", 0x8005) == 0xAEE7
assert bit_crc(b"\x00" * 27) == crc_hqx(b"\x00" * 27, SEED)
r = Random(13108)
for size in range(129):
    for repeat in range(17):
        payload = r.randbytes(size)
        assert bit_crc(payload) == crc_hqx(payload, SEED)
wire = make_wire(DATA)
assert decode(wire) == CHANNELS
assert bit_crc(DATA[:2] + DATA[3:]) != bit_crc(DATA)
assert bit_crc(DATA[3:]) != bit_crc(DATA)
assert bit_crc(wire[:29]) == 0
print("vectors wire / CCITT / ANSI / omit status pad / omit status", wire.hex(), hex(bit_crc(DATA)), hex(bit_crc(DATA, 0x8005)), hex(bit_crc(DATA[:2]+DATA[3:])), hex(bit_crc(DATA[3:])))
print("independent CRC cross-check", 129*17, "random payloads")

def changed(frame, positions):
    out = bytearray(frame)
    for i in positions:
        out[i//8] ^= 1 << (7 - i%8)
    return bytes(out)

for bit in range(240):
    corrupt = changed(wire, [bit])
    assert matches(corrupt) == (bit >= CRC_BITS)
    assert not strict(corrupt)
for a, b in combinations(range(CRC_BITS), 2):
    assert not matches(changed(wire, [a,b]))
bursts = 0
for length in range(1, 17):
    for start in range(CRC_BITS-length+1):
        assert not matches(changed(wire, range(start,start+length)))
        bursts += 1
undetected = changed(wire, [120, 124, 131, 136])
assert matches(undetected) and decode(undetected) != CHANNELS
print("single bits detected by CRC / pad rule", CRC_BITS, 8, "double faults", 232*231//2, "contiguous runs", bursts, "known 17-bit span polynomial multiple accepted")

swap_count = 0
words = [wire[i:i+3] for i in range(0, 30, 3)]
for a, b in combinations(range(10), 2):
    altered = list(words)
    altered[a], altered[b] = altered[b], altered[a]
    assert not matches(b"".join(altered))
    swap_count += 1
for start in range(10):
    short = b"".join(words[:start]+words[start+1:])
    assert not strict(short)
    assert not strict(short+b"\0"*3)
for cut in range(30):
    assert not strict(wire[:cut])
for offset in (1, 2, 3):
    assert not strict(wire[offset:] + wire[:offset])
n = int.from_bytes(wire, "big")
assert not strict(((n << 1) % (1 << 240)).to_bytes(30, "big"))
assert not strict((n >> 1).to_bytes(30, "big"))
assert strict(make_wire(wire[:3] + words[2] + words[1] + wire[9:27]))
print("alignment controls", swap_count, "word swaps, 10 omitted words with/without zero fill, 30 truncated lengths, three byte rotations, two bit shifts")

def index_gaps(items, first, end):
    seen = set()
    duplicate, crc_bad = 0, 0
    for index, frame in items:
        if index in seen:
            duplicate += 1
        if not strict(frame):
            crc_bad += 1
        seen.add(index)
    return sorted(set(range(first,end)) - seen), duplicate, crc_bad

first = 2**32 - 3
end = first + 8
items = [(i,make_wire(STATUS + i.to_bytes(6,"big") + DATA[9:])) for i in range(first,end)]
for pos in (0, 1, 3, 7):
    remaining = items[:pos] + items[pos+1:]
    assert all(strict(b) for _, b in remaining)
    assert index_gaps(remaining, first,end) == ([first+pos],0,0)
    renumbered = list(zip(range(first,first+len(remaining)),[b for _,b in remaining]))
    assert index_gaps(renumbered,first,end) == ([end-1],0,0)
    assert index_gaps(renumbered,first,first+len(remaining)) == ([],0,0)
assert index_gaps(items+[items[2]],first,end) == ([],1,0)
assert index_gaps(items[:2]+[(items[2][0],items[1][1])]+items[3:],first,end) == ([],0,0)
print("index controls first, mid, last, wrap and duplicates; a CRC-valid stale payload at a fresh index passes; renumbering obscures omissions")

replay = run_path(str(Path(__file__).parent / "inputs" / "replay.py"))
raw = replay["samples"](5,17)
for what in (0, 1,23,24,1535,1536,1537):
    given = (raw+b"\xab")[:what]
    reason,index,decoded = replay["capture"](given,5*32000,0)
    assert (reason,index) == (0,None)
    print("replay capture raw supplied / decoded",what,len(decoded))
good = replay["capture"](raw,32000,0)
assert good == (0,None,raw)
for fault in replay["MISSING"],replay["BAD_ADC"]:
    assert replay["capture"](raw,32000,fault) == (fault,31993,None)
```

#### `$scratch/register_epoch.py`

```python
from binascii import crc_hqx
from fractions import Fraction
import random

def command(op, addr=0, count=1):
    assert 1 <= count <= 128 and 0 <= addr <= 63
    assert addr+count <= 64
    return op | addr<<7 | (count-1)

def word(value):
    return value.to_bytes(2,"big")+b"\x00"

def frame(words, nwords=10):
    fields=b"".join(word(w) for w in words)
    assert len(fields)<=nwords*3
    return fields.ljust(nwords*3,b"\x00")

def response(words):
    fields=b"".join(word(w) for w in words)
    return fields+word(crc_hqx(fields,0xffff))

for label,addr,val in (("MODE",2,0x0110),("CLOCK 4k",3,0xff8e),("CLOCK 16k",3,0xff86),
                       ("CLOCK 32k",3,0xff82),("GAIN1",4,0),("GAIN2",5,0)):
    wr=command(0x6000,addr)
    rd=command(0xa000,addr)
    ack=command(0x4000,addr)
    assert len(frame([wr,val]))==30 and len(frame([rd]))==30
    print(label, "WREG MOSI prefix",frame([wr,val])[:6].hex(),"WREG ACK",word(ack).hex(),"RREG MOSI prefix",word(rd).hex())
assert frame([0x0011]) == bytes.fromhex("001100")+bytes(27)
assert word(0xff28).hex()=="ff2800"
assert frame([0xa000])[:3].hex()=="a00000"
assert frame([0xa080])[:3].hex()=="a08000"
assert command(0xa000,2,4)==0xa103
multi=response([0xe103,0x0110,0xff82,0,0])
assert len(multi)==18 and crc_hqx(multi[:-1],0xffff)==0
assert multi[:3].hex()=="e10300"
print("4-register (MODE..GAIN2) special response wire",multi.hex())
print("at nominal clock, timeout us",32768*1e6/8_192_000,
      "sync max us",2047*1e6/8_192_000,"hard reset min us",2048*1e6/8_192_000)

# Integer nanoseconds on the host reference timebase. The conversion model
# uses an exactly known start, uniform physical rate error and timestamp noise.
def time_ns(index,ppm):
    return index*31_250*1_000_000//(1_000_000+ppm)

def nearest(t_ns,ppm):
    a=t_ns*(1_000_000+ppm)
    b=31_250*1_000_000
    return (2*a+b)//(2*b)

for ppm in [-20,0,20]:
    misses = {0, 8003, 80_009, 159_999}
    randomizer = random.Random(2350)
    observed=[(i, time_ns(i,ppm)+randomizer.randint(-1000,1000))
              for i in range(160000) if i not in misses]
    fixed=[(i, nearest(t,0)) for i,t in observed]
    calibrated=[(i,nearest(t,ppm)) for i,t in observed]
    wrong=sum(i!=index for i,index in fixed)
    delta=next((i for i,index in fixed if i!=index),None)
    assert all(i==index for i,index in calibrated)
    recovered=set(range(160000))-{index for i,index in calibrated}
    assert recovered==misses
    print("epoch ppm/wrong fixed indices/first mismatch/calibrated missing",ppm,wrong,delta,sorted(recovered))

for days in [1,30]:
    samples=days*86_400*32_000
    exact_time=Fraction(samples,32_000)
    computed_time=Fraction(time_ns(samples,20),10**9)
    print("nominal days / sample index / 20 ppm error seconds",days,samples,float(exact_time-computed_time))
assert 2**32//(32_000*3600)==37
assert nearest(15_624,0)==0 and nearest(15_625,0)==1
```

#### `$scratch/schedule.py`

```python
from bisect import bisect_right
from collections import deque
from math import ceil
import random

P = 31_250
RATE = 32_000
WIRE = 28_800
CS = 100
DOC_MIN_CS = 16 + 10 + 15

def first_free(t, intervals, starts):
    i = bisect_right(starts,t) - 1
    return intervals[i][1] if i >= 0 and t < intervals[i][1] else t

def schedule(total, period, latency, blocks, wire=WIRE, gate=True):
    starts = [a for a,b in blocks]
    blocked_edge = no_launch = late = clean = 0
    active_until = -1
    headroom = period
    emitted = 0
    for i in range(total):
        t = i*period
        if t <= active_until:
            blocked_edge += 1
            continue
        emitted += 1
        begin = first_free(t+latency[i], blocks, starts)
        end = begin+wire+CS
        if begin >= t+period:
            no_launch += 1
            continue
        if end >= t+period:
            late += 1
            if not gate:
                active_until = end
            continue
        clean += 1
        active_until = end
        headroom = min(headroom,t+period-end)
    assert emitted == clean + late + no_launch
    assert total == emitted + blocked_edge
    return clean,late,no_launch,blocked_edge,headroom if clean else None

def jitter(n, bound, seed=13108):
    random_generator = random.Random(seed)
    return [random_generator.randrange(bound+1) for i in range(n)]

def report(label, j, blocks=(), wire=WIRE, duration=1, period=P, gate=True):
    n = int(duration*10**9//period)
    latencies = [j]*n if isinstance(j,int) else j
    print(label, schedule(n,period,latencies,blocks,wire=wire,gate=gate))

for j in [0,2_000,2_349,2_350,2_351,2_500]:
    report("fixed launch ns "+str(j), j)
assert schedule(9,P,[2349]*9,[]) == (9,0,0,0,1)
assert schedule(9,P,[2350]*9,[]) == (0,9,0,0,None)
assert schedule(9,P,[2351]*9,[],gate=False) == (0,5,0,4,None)
assert schedule(9,P,[2349]*9,[],wire=28_801) == (0,9,0,0,None)
report("uniform draw 0..2000 ns", jitter(RATE,2000))
report("uniform draw 0..3000 ns, gate", jitter(RATE,3000))
report("uniform draw 0..3000 ns, blind", jitter(RATE,3000),gate=False)
for j in (500,1_000,1_149,1_150,1_500):
    report("48 MHz / 6, fixed launch ns "+str(j), j, wire=30_000)
report("48 MHz / 6, 500ns launch, 29 gaps of 20ns", 500, wire=30_000+29*20)
report("48 MHz / 6, 500ns launch, 29 gaps of 125ns", 500, wire=30_000+29*125)
assert schedule(10,P,[1149]*10,[],wire=30_000)==(10,0,0,0,1)
assert schedule(10,P,[1150]*10,[],wire=30_000)==(0,10,0,0,None)
assert schedule(10,P-1,[1149]*10,[],wire=30_000)==(0,10,0,0,None)
assert schedule(10,P,[500]*10,[],wire=30_580)==(10,0,0,0,70)
assert schedule(10,P,[500]*10,[],wire=33_625)==(0,10,0,0,None)
report("50 MHz / 8, zero latency", 0, wire=38_400)
report("50 MHz / 8, 16k, 3us launch", 3_000, wire=38_400, period=62_500)
for slip in [0,1,15_625,31_249]:
    off=50_000_000+slip
    report(f"IRQ 3us every 10ms, phase {slip}", 500,[(off+i*10_000_000,off+i*10_000_000+3_000) for i in range(90)])
for ms in (0.1,1,20,63.7,83.7,100,1000,5000):
    b = int(ms*10**6)
    t0=31_250_000
    duration=5.1 if ms==5000 else 1.1 if ms>=1000 else 1
    n = int(duration*10**9//P)
    margin = schedule(n,P,[500]*n,[(t0,t0+b)])
    independent_unsafe = sum(t0<=i*P+500<t0+b and t0+b+WIRE+CS >= (i+1)*P for i in range(n))
    assert margin[1]+margin[2] == independent_unsafe
    print(f"same service path blackout {ms}ms:", margin, "closed check",independent_unsafe)

def arrivals(start,end,period,phase):
    return (end-1-phase)//period - (start-1-phase)//period

for slot in [30,32,40,48]:
    limit = 65536//slot
    print("slot bytes, complete records, ms buffer:",slot,limit,limit*P/1e6)
    for duration in [20_000_000,51_200_000,63_700_000,83_700_000,100_000_000,5_000_000_000]:
        worst = max(arrivals(0,duration,P,x) for x in [0,1,P//2,P-1])
        assert worst==ceil(duration/P)
        print("  blocked ms / produced / overflow", duration/1e6,worst,max(0,worst-limit))

def wave_queue(block_ms, window_size, arrivals_ms, drain_period=5):
    queues = deque()
    used = max_use = dropped = written = 0
    incoming = set(arrivals_ms)
    assert len(incoming)==len(arrivals_ms)
    times = sorted(incoming | set(range(block_ms,max(arrivals_ms)+1001,drain_period)))
    for t in times:
        if t in incoming:
            if used + window_size <= 32768:
                used += window_size
                queues.append(t)
                max_use = max(used,max_use)
            else:
                dropped += 1
        if t >= block_ms and (t-block_ms)%drain_period==0 and queues:
            queues.popleft()
            used -= window_size
            written += 1
    assert used==len(queues)==0 and written+dropped==len(arrivals_ms)
    return max_use,dropped,written

for sz in [805,1563,1579]:
    for phase in [0,25,99]:
        for t in [100,1000,2000,5000]:
            result = wave_queue(t,sz,list(range(phase,6000,100)))
            print("wave 10/s phase/blackout/bytes peak/drop/write",phase,t,sz,*result)
    result=wave_queue(100,sz,list(range(100)))
    print("wave burst 100 before 100ms, bytes peak/drop/write",sz,*result)
    assert result[1] == 100-32768//sz
assert wave_queue(5000,1563,list(range(0,6000,100))) == (31260,31,29)

def merge_intervals(items):
    out=[]
    for start,end in sorted(items):
        if out and start<=out[-1][1]:
            out[-1]=(out[-1][0],max(out[-1][1],end))
        else:
            out.append((start,end))
    return out

def independently_armed_capture(n,period,blocks,slots):
    occupancy=high_water=drops=0
    starts=[a for a,b in blocks]
    for i in range(n):
        t=i*period
        if occupancy==slots:
            drops+=1
        else:
            occupancy+=1
        high_water=max(high_water,occupancy)
        if first_free(t,blocks,starts)==t:
            occupancy=max(0,occupancy-2)
    return high_water,drops,occupancy

origin=200_000_000
for uart_ms in [10.62,62.56]:
    t_uart=round(uart_ms*1e6)
    blocks=merge_intervals([(origin,origin+20_000_000),
                           (origin+20_000_000,origin+20_000_000+t_uart),
                           (origin+20_000_000+t_uart,origin+21_000_000+t_uart)])
    onsite=schedule(3*RATE,P,[500]*(3*RATE),blocks,wire=30_000)
    buffered=independently_armed_capture(3*RATE,P,blocks,65536//40)
    count=arrivals(blocks[0][0],blocks[0][1],P,0)
    assert onsite[1]+onsite[2]==count
    # Arrival is intentionally placed before same-slot consumer service.
    assert buffered==(min(count+1,1638),max(count+1-1638,0),0)
    print("combined partial packet + UART + SD blackouts, uart ms:",uart_ms,"same-path",onsite,"autonomous capture",buffered)
```

#### `$scratch/mock/Arduino.h`

```cpp
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <deque>
#include <string>

class Stream {
public:
    std::string output;
    bool fail_writes = false;
    size_t write(uint8_t byte) { return write(&byte, 1); }
    size_t write(const uint8_t *p, size_t size) {
        if (fail_writes) return 0;
        output.append((const char *)p, size);
        return size;
    }
};
class HardwareSerial : public Stream {
public:
    int tx=-1, rx=-1, queue=0, baud=0, begin_calls=0;
    std::deque<uint8_t> incoming;
    bool setTX(uint8_t p) { tx=p; return true; }
    bool setRX(uint8_t p) { rx=p; return true; }
    bool setFIFOSize(size_t n) { queue=n; return true; }
    void begin(int speed) { baud=speed; ++begin_calls; }
    int available() const { return incoming.size(); }
    int read() { int byte=incoming.front(); incoming.pop_front(); return byte; }
    operator bool() const { return baud; }
    template <class... T> void print(T...) {}
    template <class... T> void println(T...) {}
};
extern HardwareSerial Serial1, Serial2;
```

#### `$scratch/mock/pico/time.h`

```cpp
#pragma once
#include <cstdint>
extern uint64_t fake_ms;
inline uint64_t get_absolute_time() { return fake_ms++; }
inline uint32_t to_ms_since_boot(uint64_t time) { return (uint32_t)time; }
```

#### `$scratch/mock/check_provider.cpp`

```cpp
#include "MicroLab.h"
#include <algorithm>
#include <cassert>
#include <iostream>

HardwareSerial Serial1, Serial2;
uint64_t fake_ms = 0;
extern void syncAbsoluteTime(uint64_t);
extern void syncMissionTime(uint64_t);

static std::string body() {
    const std::string &wire=Serial2.output;
    assert(wire.size()>3 && (unsigned char)wire[0]==0x11);
    auto size=(unsigned char)wire[1]+256*(unsigned char)wire[2];
    assert(wire.size()==size+3);
    size_t begin=wire.find("\r\n\r\n");
    assert(begin!=std::string::npos);
    auto data=wire.substr(begin+4);
    assert(wire.find("Content-Length: "+std::to_string(data.size())+"\r\n")!=std::string::npos);
    return data;
}

int main() {
    assert(!MicroLab.write("E","pre-init"));
    MicroLab.beginDebugSerial();
    MicroLab.begin();
    assert(fake_ms>=1000 && fake_ms<1030);
    assert(Serial1.tx==0 && Serial1.rx==1 && Serial1.baud==115200);
    assert(Serial2.tx==20 && Serial2.rx==21 && Serial2.queue==1024 && Serial2.baud==500000);
    MicroLab.begin();
    assert(Serial2.begin_calls==1);
    assert(Serial2.output.find("getDateRTC.json")!=std::string::npos);
    std::cout<<"begin consumed "<<fake_ms<<" virtual ms, UART 20/21 and debug 0/1\n";
    Serial2.output.clear();
    Serial2.incoming.push_back(0x10);
    auto mark=fake_ms;
    MicroLab.doBackgroundTasks();
    assert(!is_packet_in_progress() && fake_ms>=mark+21 && fake_ms<mark+28);
    std::cout<<"partial incoming packet consumed "<<fake_ms-mark<<" virtual clock calls\n";

    fake_ms=2592000000ULL;
    syncAbsoluteTime(1800000000000ULL);
    syncMissionTime(2592000000ULL);
    assert(!MicroLab.write("bad,data","allowed"));
    assert(!MicroLab.write("E","bad\ndata"));
    assert(!MicroLab.write("E","bad\rdata"));
    assert(!MicroLab.write("E",std::string(126,'x').c_str()));
    for (int i=0;i<20;++i) {
        auto data=std::string(125,'A'+i);
        assert(MicroLab.write("E",data.c_str()));
    }
    assert(!MicroLab.write("E","ROW_21_MUST_NOT_APPEAR"));
    MicroLab.flush();
    auto data=body();
    assert(std::count(data.begin(),data.end(),'\n')==20);
    size_t at=0;
    for (int i=0;i<20;++i) {
        const std::string needle=",E,"+std::string(125,'A'+i)+"\n";
        auto found=data.find(needle,at);
        assert(found!=std::string::npos);
        at=found+needle.size();
    }
    assert(data.find("ROW_21")==std::string::npos);
    auto wire_size=Serial2.output.size();
    std::cout<<"20 maximum rows: "<<data.size()<<" CSV bytes, "<<wire_size<<" framed bytes, "<<wire_size*20/1000.0<<" ms at 500000 8N1\n";

    Serial2.output.clear();
    int v6_row_count=4;
    for (int i=0;i<v6_row_count;++i) assert(MicroLab.write("E",std::string(88,'x').c_str()));
    MicroLab.flush();
    data=body();
    assert(std::count(data.begin(),data.end(),'\n')==v6_row_count);
    wire_size=Serial2.output.size();
    std::cout<<"four 88-character bodies: "<<data.size()<<" CSV bytes, "<<wire_size<<" framed bytes, "<<wire_size*20/1000.0<<" ms at 500000 8N1\n";

    Serial2.output.clear();
    assert(MicroLab.write("E","accept_then_fail"));
    Serial2.fail_writes=true;
    MicroLab.flush();
    Serial2.fail_writes=false;
    assert(Serial2.output.empty());
    MicroLab.flush();
    assert(Serial2.output.empty());
    std::cout<<"accepted row absent after scripted UART write failure and retry\n";
}
```

#### `$scratch/check_divider.py`

```python
from pathlib import Path
import subprocess
import sys

src = Path(sys.argv[1]).read_text()
begin = src.index('uint spi_set_baudrate(spi_inst_t *spi, uint baudrate) {')
end = src.index('\nuint spi_get_baudrate',begin)
test = '''
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
typedef unsigned int uint;
typedef struct { uint32_t cr0, cr1, cpsr; } spi_inst_t;
static uint peri;
static int clk_peri;
#define SPI_SSPCR1_SSE_BITS 2u
#define SPI_SSPCR0_SCR_LSB 8u
#define SPI_SSPCR0_SCR_BITS 0xff00u
#define invalid_params_if(category, test) assert(!(test))
static uint clock_get_hz(int clock) { assert(clock==clk_peri); return peri; }
static spi_inst_t *spi_get_hw(spi_inst_t *spi) { return spi; }
static void hw_clear_bits(uint32_t *reg, uint32_t bits) { *reg &= ~bits; }
static void hw_set_bits(uint32_t *reg, uint32_t bits) { *reg |= bits; }
static void hw_write_masked(uint32_t *reg,uint32_t value,uint32_t mask) {
    *reg = (*reg & ~mask) | (value & mask);
}
''' + src[begin:end] + '''
int main(void) {
    uint settings[][3] = {
        {48000000,12500000,12000000}, {48000000,8333333,8000000},
        {48000000,8333000,8000000}, {48000000,8000000,8000000},
        {48000000,7999999,6000000}, {50000000,12500000,12500000},
        {50000000,8333333,8333333}, {50000000,8333332,6250000},
        {50000000,8333000,6250000},
    };
    for (unsigned i=0; i<sizeof settings/sizeof settings[0]; ++i) {
        spi_inst_t spi={.cr1=SPI_SSPCR1_SSE_BITS};
        peri=settings[i][0];
        uint output=spi_set_baudrate(&spi,settings[i][1]);
        assert(output==settings[i][2]);
        uint div=spi.cpsr*(1+(spi.cr0>>SPI_SSPCR0_SCR_LSB));
        assert(output==peri/div && spi.cr1==SPI_SSPCR1_SSE_BITS);
        printf("%u clock %u request -> %u actual, divisor %u\\n",peri,settings[i][1],output,div);
    }
}
'''
p = Path(__file__).with_name("divider-host.c")
exe = p.with_suffix("")
p.write_text(test)
subprocess.run(["clang","-std=c11","-O2",str(p),"-o",str(exe)],check=True)
subprocess.run([str(exe.resolve())],check=True)
```

</details>
