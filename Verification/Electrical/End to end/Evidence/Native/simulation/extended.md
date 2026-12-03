# Extended electrical simulation

Values below describe the saved decks. Each analysis directory contains its assumptions, signed arrays or noise spectra, and results.json.

## Power at the 12 V input

| Event | Peak mA across corners | Minimum AVDD across corners, V |
| --- | ---: | ---: |
| cold | 135 to 229 | -5.13e-22 to -4.69e-22 |
| card enable | 86.6 to 137 | 3.16 to 3.16 |
| write | 186 to 415 | 1.53e-09 to 3.16 |
| loaded restart | 135 to 241 | 5.22e-16 to 1.09 |

8 of 16 scenarios latched, after 4 to 4.04 ms. Cold and restart minima include the disabled interval.

## Detector bias during card writes

| R409 population | Cathode change, mV | Supply step to 1%, ms |
| --- | ---: | ---: |
| Fitted | -2.46 to -1.11 | 22.5 to 50.1 |
| Trial | -1.02 to -0.458 | 46.5 to 103 |

The trial uses the R415 resistor value. Each comparison replays the same buck output and assumes steady detector leakage.

## Witness recovery at station 1

| ADC | Leakage, nA | Overload, fC | Shaper through 1.45 ms | First sampled gap staying within both bands, µs |
| ---: | ---: | ---: | --- | ---: |
| 0 | 1 | 250 | TI | 25000 |
| 0 | 1 | -250 | TI | 25000 |
| 0 | 75 | 500 | bounded | 25000 |
| 0 | 75 | -500 | TI | 25000 |
| 1 | 10 | 250 | TI | 160000 |
| 1 | 10 | -250 | TI | 160000 |
| 1 | 600 | 500 | TI | 160000 |
| 1 | 600 | -500 | TI | 160000 |

Bands are ±5% amplitude at every arrival phase and a baseline displacement below 5% of the nominal minimum peak. The 25 and 160 ms points use the bounded shaper and TI first stage. These bands are comparison settings.

## Pickup at the nominal detector corner

| Injection | Channel | Equivalent signed fC across arrival phases |
| --- | ---: | ---: |
| corner0-edge0.05 | 0 | 0.165 to 0.165 |
| corner0-edge0.3 | 0 | 0.989 to 0.991 |
| corner0-cathode | 2 | 0.471 to 0.487 |
| corner0-return0.003 | 2 | 0.105 to 0.163 |
| rails-write-short_write | 1 | -75.2 to -67.8 |

Fault detected at R1_R103. The 2 MΩ substitution changed the measured DC feedback slope to -2.000 MΩ.

## Shared midpoint noise

| ADC | Temperature, °C | Joined RMS, mV | U5A contribution, mV | Analytical RMS, mV |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 25 | 0.867 | 0.090 | 0.863 |
| 1 | 25 | 2.546 | 0.853 | 2.404 |
| 0 | 55 | 2.166 | 0.153 | not compared |
| 1 | 55 | 10.201 | 1.630 | not compared |
