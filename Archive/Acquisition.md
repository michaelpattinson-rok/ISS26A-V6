# Earlier V6 acquisition and pin assignments

Archived at the V6 reset. The parts, assignments and estimates below belong to the retired design. See [design choices](Design%20choices.md) for context.

MicroLab is the sole acquisition processor. One ADS131M08 on the upright daughterboard sends all eight simultaneous samples over 3.3 V SPI mode 1 to the host SPI0 pins. MicroLab supplies commands, timestamps and event processing. A local 8.192 MHz oscillator clocks the converter. One chip provides a common sampling clock for the eight shaped signals. V5 used two independent clocks and observed only one DRDY. Its model allows an undetected drop on the faster device. [V5 clock study](../Firmware/V5%20ADC/SPLIT-CLOCK-V420-RESULT.md) · [TI converter timing, §§6.6 to 6.8 and 8.5](https://www.ti.com/lit/ds/symlink/ads131m08.pdf)

## MicroLab connector

Numbers refer to the original host socket, viewed from the camera face, pin 1 upper left. Directions are from MicroLab. Present all 20 GPIOs on labeled inboard lands. Keep probes on fast lines inline or at the receiver. Preserve the two debug pins and the provider’s internal Serial2 service on GP20/21. Those processor numbers differ from connector positions 20 and 21. [Provider pin map, pp5 to 7](../Mechanical/MicroLab/IRLD1-ISS%20Research%20Lab%20MicroLab-111026-234518.pdf)

| Contact | GPIO or rail | Proposed use |
| --- | --- | --- |
| 1, 2 | GP1, GP0 | Debug pair available |
| 3, 4, 5, 6 | GP3, GP2, GP5, GP4 | SPI0 TX to DIN, SCLK out, software CS active low out, RX from DOUT |
| 7, 8 | GP7, GP6 | SYNC/RESET active low out, DRDY active low in |
| 9, 10 | GP9, GP8 | Calibration pulse out, protected rail enable out, both default low |
| 11, 12 | GP11, GP10 | Acquisition rail status in, motherboard SD power enable out (default off) |
| 13, 14 | GP13, GP12 | Proposed I²C0 SCL and SDA respectively for the three temperature sensors |
| 15, 16 | GP15, GP14 | Two spares |
| 17, 18 | Key, GND | Isolated pad 17 on B.Cu, KEY on back silk. Remove its male contact. Opposite pad 18 is GND on F.Cu |
| 19, 20, 21, 22 | SWDIO, USB DN, SWCLK, USB DP | Retain reserved positions electrically isolated |
| 23, 24, 25, 26 | GP26, GP27, GP28, GP29 | SPI1 SCLK, MOSI/CMD, MISO/DAT0, software CS/DAT3 respectively |
| 27, 28, 30 | Host 3.3 V | All three contacts available on their common rail |
| 29, 31 | GND | Bond both to common ground |
| 32, 33, 34 | Host 12 V nominal | All three feed protected entry |

The ADC and power controls use ten GPIOs including SD enable. I²C uses two and the storage bus uses four. GP14 and GP15 remain free along with the GP0/GP1 debug pair. All 20 GPIOs have inboard probe lands. Use 3.3 V logic and defined card side pulls for idle CS high, SCLK low and calibration off. Hold the host interface isolated while the card is off. GP11 goes low when acquisition power is unavailable. Its high state qualifies the supervised rails. Firmware checks converter identity, configuration and settling before counting exposure. Allow both supervisor delays and the rail ramps during startup. Poll GP11 and then apply the measured analog settling interval. After rails and clock settle, reset, read the ID and configuration back, enable the intended channels and reject unsettled samples. Time exposure from the conversion cadence and account for analog and digital filter delay. Record each reset or loss of readiness as an exposure gap. The provider sketch drives GP6 as an LED. V6 uses it as an input. [Provider example](../Firmware/MicroLab/Provider%20Example/Microlab-Template.ino)

## Motherboard waveform storage

The selected motherboard uses a hinged Molex socket, a Pololu D24V5F3 regulator and two 74LVC125AS14-13 buffers. The card powered buffer drives CLK, CMD and CS. The host powered buffer returns DAT0. Contacts 23 to 26 run SPI1 independently of the ADC. GP10 controls card power and permits recovery with the acquisition bus intact. Enable GP8 first, wait for GP11 and analog settling, then enable GP10 with CS high. Verify SD rail discharge and card initialization before restarting writes. Both converters share the daughter’s protected 12 V output. A trip there also removes acquisition power. [RP2350 alternate functions](https://datasheets.raspberrypi.com/rp2350/rp2350-datasheet.pdf) · [Storage components](Components.md)

MicroLab stores timestamped events, periodic temperatures and exposure gaps. Each event identifies the run, frame index, detector pair and optional waveform record. The 256 GB card holds compressed waveform windows, codec version, sample rate, channel mask, length and checksum. Duplicate the compact event index on the waveform card. Use lossless delta compression with a raw block fallback and bounded output size. Benchmark actual compression on dark and pulsed data. When the card stalls, fills or disappears, keep acquisition and host event logging active where power allows. Count missing waveform IDs. Confirm that the team can retrieve the local card.

At 32 kS/s, full 30 byte frames occupy 61.4% of the ADC bus at 12.5 MHz. Sending those frames to a card would occupy at least 61.4% of a separate 12.5 MHz SPI1 bus, or 30.7% at a verified 25 MHz. These are wire times. Card busy periods, filesystem operations, CPU work and DMA contention come on top. A 250 ms write stall accumulates 240,000 bytes at the packed raw rate, or 320,000 bytes in padded DMA format. A 64 KiB packed queue lasts only 68 ms at that rate. Give the ADC capture ring and card write queue separate ownership. Preallocate segmented files, append sector aligned batches with sequence and integrity checks, and give acquisition priority while the card is busy. Count dropped optional records and continue core telemetry if the card is missing, full or fails. [SD Association physical specification](https://www.sdcard.org/cms/wp-content/themes/sdcard-org/dl.php?f=Part1_Physical_Layer_Simplified_Specification_Ver7.10.pdf)

At 32 kS/s eight packed 24 bit samples consume 768 kB/s before file overhead. Continuous uncompressed samples would fill a nominal 256 GB in 3.86 days. At ten events/s, 64 samples from two channels per event occupy 9.95 GB per 30 days before headers or compression. All eight channels would use 39.81 GB. Event window duty, compression and free filesystem space determine the real interval. Exercise SDXC addressing, SPI initialization and the chosen filesystem on the actual 256 GB card. Keep the card writer out of the capture interrupt.

## Internal connector

The straight socket on the base mates to the right angle header on the back of the upright. Pin numbers below apply to the mated pair. SPI0 carries the ADC samples. SPI1 and the waveform card stay on the base.

| Pin | Net | Pin | Net |
| --- | --- | --- | --- |
| 1 | FUSED_12V | 2 | GND |
| 3 | GND | 4 | GND |
| 5 | SCLK | 6 | DIN |
| 7 | DOUT | 8 | CS_N |
| 9 | SYNC_RESET_N | 10 | DRDY_N |
| 11 | SDA | 12 | SCL |
| 13 | HOST_3V3 | 14 | CAL |
| 15 | GP8_ENABLE | 16 | GP11_PGOOD |
| 17 | GND | 18 | GND |
| 19 | GND | 20 | PROTECTED_12V |

Pin 1 takes fused host power to the daughter. Pin 20 brings the protected supply back to the SD regulator. Their nearest contacts are ground. GP8 enables the shared breaker and GP10 enables the card locally. A breaker trip removes both acquisition and waveform power. The host still owns the event log. The missing metal key at position 17 belongs to the separate MicroLab connector.

Pair each station's FDS100 and FDS1010 into consecutive words, starting at CH0/CH1 for station 1 and ending at CH6/CH7 for station 4. Interrogate ADC identity, configuration and CRC. Use level DRDY, timestamp conversions against the sample clock, and account for the two sample FIFO on recovery. Fill gaps explicitly. [Station map](Design%20choices.md) · [Part selection](Components.md)

## Three temperature channels

Use TMP75AIDR for FAR at 0x48 at the distal base end and NEAR at 0x49 at the host end. Keep TMP117 for AFE at 0x4A on the upright. Decode each part with its own register format and temperature scale. The NEAR field replaces the historical CARRIER field. Record revision and location with the temperature data. Power all sensors and both bus pullups from host 3.3 V. Include the sensor identity, timestamp and validity in telemetry. A missing device or stalled transaction should flag stale temperatures while capture continues.

Budget about 337.5 µs on the bus for three pointer and two byte register reads at 400 kHz, before software and any bus stalls. At one update per second this is about 0.034% bus occupancy. That spans nearly eleven ADC periods at 32 kS/s. Schedule telemetry outside the capture interrupt, use bounded transactions and check frame sequence across stalled reads and ring wrap. Confirm the proposed pin mux and read cadence on the received host. [R45 timing study, section 8](../../ISS%20Main/R45%20electrical%20and%20physics%20design.docx)

## Timing and output budget

Use SPI mode 1. Trial 12.5 MHz SCLK at the actual daughter DVDD of 3.16 V nominal. At the data sheet test condition, a 40 ns half cycle leaves 20 ns after TI’s 20 ns maximum clock to DOUT delay. Verify that timing at the selected rail, load and temperature. Allowing about 5 ns per buffer on the outgoing clock and returning data leaves roughly 10 ns before connector delays and host setup. Scope both ends and verify PIO input synchronization and sample edge. Start with ten 24 bit words per frame, including the response, eight channel words and output CRC. At 240 clocks, wire time is 19.2 µs. V5’s 16 bit parser truncates eight result bits and checks CRC over a different byte stream. [TI data sheet](https://www.ti.com/lit/ds/symlink/ads131m08.pdf) · [V5 parser](../Firmware/V5%20ADC/r45_ads131.c)

| Trial rate per channel | Frame period | Time left after shifting | Full wire frames into RAM | CPU cycles per frame at 50 MHz |
| --- | ---: | ---: | ---: | ---: |
| 16 kS/s | 62.50 µs | 43.30 µs | 480 kB/s | 3,125 |
| 32 kS/s | 31.25 µs | 12.05 µs | 960 kB/s | about 1,563 |

These margins precede interrupt latency, CS timing and gaps between bytes. A main loop poll cannot cover a provider service stall of up to about 20 ms in the audited library. Use hardware paced capture with DMA, or PIO and DMA for autonomous DRDY, CS and framing. A DMA buffer alone cannot launch each frame. A 64 KiB ring holds about 68 ms at the higher rate when packed, or 51 ms with ten 32 bit slots per frame. Verify actual peripheral clock, driver access, memory after linking, service stalls and ring high water mark on the installed 50 MHz core. The team identifies RP2350A while the original provider guide says RP2354A. [Host source audit](../Firmware/V5%20Host/MICROLAB-RULES-AUDIT-REAL-API-20261104.md) · [Pin and processor references](../Mechanical/MicroLab/MicroLab%20Electrical%20and%20Pin%20Reference.md)

At 32 kS/s, the ideal sinc³ response at OSR 128 gives about 8.4 kHz at half power and about 47 µs group delay. Check both pulse families against a calibrated pulser across phase and separation. At 16 kS/s, verify coincidence efficiency again before accepting the additional CPU margin. [V4 acquisition study](V4/MicroLab%20Pin%20and%20Acquisition%20Plan.md)

## What runs on MicroLab

Start with one experiment CPU core at the provider's 50 MHz setting. PIO waits for DRDY, clocks a complete frame with CS asserted and hands it to DMA. Process completed blocks while the next block fills. Give each frame an index and a time tied to the ADC cadence. Check CRC, update eight fixed point baselines and thresholds, then estimate a peak and test the paired detector only on a candidate. Batch counts, amplitudes, coincidence times and exposure. Cap optional waveform snippets first during a burst. Keep full calibration fits, material comparisons and reporting on the ground. The V5 science pipeline exercised these later stages on simulated data. V5 host software polled a separate acquisition MCU. V6 needs its own capture path on the experiment processor. [V5 host loop](../Firmware/V5%20Host/R45Host/examples/FlightHost/FlightHost.ino) · [Ground processing](../../ISS%20Main/ISS26-v1-Electrical-Mechanical-main%202/Software/FDS1010-RP2354A-firmware/science_r45_20261117/README.md)

At 32 kS/s eight channels yield 256,000 values/s. Each frame has about 1,563 total cycles on one core, equivalent to 195 cycles per value before CRC, events and services. DMA overlaps wire time with processing. Benchmark cycles and backlog for quiet data and the highest required event burst. Budget RAM from the linked provider build. The chip has 520 KiB in total. A second core on the experiment processor is an option only after confirming provider ownership and interrupt behavior. The separate provider coprocessor already handles its own services. [RP2350 memory, PIO and DMA](https://pip-assets.raspberrypi.com/categories/1214-rp2350/documents/RP-008373-DS-4-rp2350-datasheet.pdf)

Call provider background tasks frequently and pace output outside capture. A 20 ms service stall accumulates about 25.6 kB in a padded ring at 32 kS/s. Camera commands in the audited library can block the caller for 2 to 5 seconds, far longer than the ring can absorb. Complete camera setup before arming. For a required camera command during acquisition, record a timed exposure gap or demonstrate concurrent draining on a provider supported core. Test normal coprocessor traffic during continuous acquisition. [Provider library audit](../Firmware/V5%20Host/MICROLAB-RULES-AUDIT-REAL-API-20261104.md)

Use 2 GB as a planning scenario for MicroLab event storage. Reserving 20% leaves 617 bytes/s across 30 days. Packing three events in each 160 byte stored row uses about 1.38 GB/month at ten events/s, before the temperature, status and gap records. The provider describes a memory card behind its storage service. Published material gives no usable experiment quota or guaranteed write bandwidth. Its listed 2 MB program flash and 520 KB RAM serve other functions. Obtain the retained byte allowance and verify retrieval with the received host. Keeping every packed frame at 32 kS/s would produce 82.94 GB/day, or 66.36 GB/day for just the eight 24 bit samples. By comparison, one 100 byte summary each second is 8.64 MB/day before framing and metadata. Set a daily allowance including event bursts, diagnostic rows and the longest gap between downloads. The audited library accepts 20 queued lines and about one flush per second, with a suffix shorter than 128 bytes. Even 19 lines/s at 126 bytes is under 2.4 kB/s of formatted payload before encoding and metadata. Keep servicing background tasks. Count produced frames, CRC failures, lost exposure, ring overflow, rejected records and admitted records independently. Compare sequence numbers with retrieved storage because admission can precede a silent loss. [Provider adapter](../Firmware/V5%20Host/R45Host/src/quest_iface.cpp) · [Operations guide](../Firmware/MicroLab/Programming%20and%20Operations%20Guide.md)

A second processor could relieve a measured CPU bottleneck. It would still encounter the same provider storage service. Continuous raw retention would require measured sustained bandwidth and a separate time and power allocation. [V5 daily exchange assessment](../../ISS%20Main/ISS26-v1-Electrical-Mechanical-main%202/Software/FDS1010-RP2354A-firmware/MICROLAB-DAILY-EXCHANGE-ASSESSMENT-20261118.md)

**Bench decision.** With an evaluation ADC, real MicroLab and known pulser, sweep both rates for a proposed 30 minutes each, including all three temperature reads, normal storage, dashboard traffic and camera service. Count DRDY independently on a logic analyzer, compare frame counts and CRC, measure worst DRDY to final CS time, buffer peak and CPU headroom. Require every conversion accounted for, positive worst case timing margin and no unreported loss. Inject a deliberate stall and reset to verify explicit gap reporting and recovery. Compare admitted and retrieved event sequences. At each rate include dark data and calibrated pulses at the required burst rate. Proposed engineering margins are at least 25% spare CPU and ring usage below 75% during ordinary uninterrupted capture. Check storage over the required retrieval interval as a separate test. Keep the PCB free of an added MCU unless both the required science mode and measured host limits justify one after trying batching, provider supported resources and a science acceptable lower sample rate.
