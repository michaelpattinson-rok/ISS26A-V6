# What the simulation recovered

These controls preserve the original trigger results. The [preorder closeout](../../Verification/Electrical/End%20to%20end/Closeout.md#write-and-particle-controls) records the repeat using the revised trigger, including the modeled warm and polymer guide stops.

Four simulated seconds at 32 kS/s produced 24,800 incident primaries. Geant4 scored 89 deposits in the eight active volumes. Of the 79 FDS1010 deposits, 14 were below 0.5 fC and the median estimated charge was 0.88 fC. The assumed active depth and collection efficiency directly affect those numbers.

| Case | Live frames | Threshold events | Verified waveform windows |
| --- | ---: | ---: | ---: |
| Aluminum guide, particles and all disturbances | 128,000 | 682 | 687 |
| All disturbances, zero particles | 128,000 | 677 | 682 |
| Quiet electronics with particles | 128,000 | 10 | 15 |
| Quiet electronics, zero particles | 128,000 | 0 | 5 |
| Card writes alone, zero particles | 128,000 | 674 | 679 |
| Electric field alone, zero particles | 128,000 | 0 | 5 |
| Magnetic field alone, zero particles | 128,000 | 0 | 5 |
| Buck tone alone, zero particles | 128,000 | 0 | 5 |
| Warm electrical corner with particles | 3,247 | 333 | 322 |
| Polymer guide with particles | 909 | 249 | 232 |

**Interpretation.** Five of the ten upper deposits coincided with an upper crossing in the aluminum reference run. None of the 79 rear deposits coincided with a crossing on its own channel within the six conversion matching interval. The matched blank produced 677 events with zero particles. Card writes dominate this assumed disturbance. The model supports testing an upper trigger with signed rear waveform analysis. It provides no basis to claim independent 0.5 fC detection or an orbital event rate.

The five extra windows in each full run are control windows. At the warm corner and with the polymer guide, the host fixture recorded a gap and stopped accepting frames. Read the accepted prefix before computing efficiency. Waveform counts can then be lower than event counts. Every retained 64 × 8 window was compared sample by sample against the independent input array. [Case totals and channel matches](controls.json) · [Reference recorder exports, generated ADC words and truth](Reference.zip)

**Mesh sensitivity.** With a unit transverse field, the largest absolute field transfer among the eight detector centers was about 0.585 on a 4 mm grid, 0.058 on a 2 mm grid and 0.000040 on a 1 mm grid. The coarse grids can open fictitious gaps in the housing. At the finest grid the remaining signal is comparable to numerical residuals. Use measured field transfer or sweep the assumed leakage fraction. These values cannot establish shielding attenuation. [Field refinement](Refinement.json)

The finer particle mesh increased the number of material boxes from 1,730 to 3,994. It scored 105 deposits, including 90 rear deposits, from the same 24,800 primary launches. The change includes Monte Carlo fluctuations in particle interactions. More histories and several mesh spacings are needed to establish convergence.

**Reproduce the checks.** Run `test_models.py` for the three field orientations in empty space, oblique silicon chord, bulk stopping power, detector volumes, coupon registration and sinusoidal charge conversion. Run `controls.py` for the ten scenarios. The reference, quiet and warm runs must have identical particle truth. The project also exercised a signed 24 bit straight track run with an additional routed net excitation and a finer Geant4 transport grid. [Model and commands](../README.md)
