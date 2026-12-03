# Interference physics simulations

Follow one incident ion from the MicroLab housing to a deposit in any of the eight diodes, then to an ADC sample and the recovered MicroLab and waveform card records. The same run can produce a real deposit without a trigger and a trigger without a deposit. [Scenario](scenario.json) · [Checked runs](Evidence/README.md)

## Run locally

From V6, use the project electrical Python and a passing extended electrical run. Its saved schematics and board hashes must match the current boards. The Mac setup uses Python 3.14, NumPy, the project KiCad image and the existing native compiler. Geant4 and its tables occupy about 912 MB under `.tools/physics`. The two installation commands are only needed on a fresh setup.

```sh
./Tools/Electrical/ee bootstrap
extended="$(./Tools/Electrical/ee simulate --extended | tail -n 1)"
p=.tools/electrical/venv/bin/python
sim='Interference Physics Simulations'
UV_CACHE_DIR=.tools/electrical/cache/uv .tools/electrical/bin/uv pip install --python "$p" --no-python-downloads --only-binary :all: --no-deps --target .tools/physics/geant4 geant4-pybind==0.1.3
"$p" -B "$sim/fetch_tables.py"

"$p" -B "$sim/run.py" "$extended" .tools/physics/exposure
"$p" -B "$sim/controls.py" "$extended" .tools/physics/comparison
```

Each output directory must be new. Use `--scenario path.json` for other conditions or `--transport straight` for a quick primary only mean loss comparison. The default uses Geant4. The code verifies each detector volume and the controls check station registration against the three coupons and the empty path.

## What the instrument model includes

| Stage | Model and assumptions |
| --- | --- |
| Environment | The editable case assumes isotropic hydrogen, helium and carbon from 300 MeV/n to 10 GeV/n. Integrated intensity is 0.8 per cm² per sr per second and the differential power law index is 2.2. Particles illuminate the entire projected disk of the surrounding shell. Mean incident count is intensity × time × 4π × πr² with r in cm. An 8 g/cm² aluminum shell approximates surrounding mass. Mission epoch, attitude, geomagnetic cutoff, trapped populations and directional shielding remain inputs for an orbital estimate. |
| Mass and geometry | 98 registered provider bodies include the guide, end caps, socket, camera and host PCB. Rev 3 supplies the towers, four detector pairs, conductors, screws, fillets, coupons and open path. Both KiCad laminate meshes include drill walls. The library package exports supply component envelopes. Unknown host package internals use bulk material proxies. Compare the aluminum guide with the polymer case because provider geometry and the saved scene leave its material uncertain. |
| Particle transport | Geant4 FTFP_BERT follows primaries and secondaries, including primaries that miss all diodes. Disjoint material boxes use a nominal 2 mm mesh with exact detector edges and selected material boundaries. Small features can disappear between cells. The secondary production range cut is 10 µm. PET substitutes for PETG at 1.27 g/cm³. FR4 uses a silica and organic mixture. The two HDPE coupons share one composition pending actual composition and density. [Geant4 physics list](https://geant4.web.cern.ch/documentation/dev/plg_html/PhysicsListGuide/reference_PL/FTFP_BERT.html) |
| Charge | Upper and lower active areas are 3.6 × 3.6 and 10 × 10 mm². Assumed collection depths are 90 and 30 µm. Ionizing energy uses 3.6 eV per electron hole pair and 90% collection. At these settings 1 keV gives 0.040 fC. All deposits in one die from a primary and its descendants arrive as one prompt pulse. Slow collection, delayed secondaries, dead layers and bias dependence need characterization. |
| Interference | A dielectric finite volume solver applies a transverse field to the provider housing. The default assumes bonded metal, 1 V/m at 3.7 kHz, an extra 1% field amplitude for imperfect shielding, and a magnetic field of 0.05 µT normal to assumed 16 and 8 mm² loops. Set `field_axis` to X, Y or Z to align the source and effective receiving lead with that cassette axis. These are independent scenario inputs. Finite grid leakage is large enough to affect comparisons. |
| Boards and acquisition | Routed segment and via coordinates estimate coupling to each input from the buck node. Card writes add simulated rail, direct edge and common return disturbances. The joined ngspice model supplies all eight impulse responses, cross channel noise and ADC filtering. The desktop fixture runs production frame decoding, triggering, compression and storage. Real ADC timing, card latency, nonlinear overload recovery and low frequency drift still need measurements. [Electrical chain and corner cases](../Verification/Electrical/End%20to%20end/README.md) |

## Reading the outputs

`primaries.csv.gz` records every Geant4 launch. `truth.csv` records ionizing MeV, estimated fC and depositing step length per primary and diode. `secondary.csv` identifies the share from secondary tracks. Channels 0/1 are station 1 upper/lower, continuing through 6/7 at station 4. `adc.npz` contains the complete signed, left aligned sample array, conversion rate and control markers. `host.csv`, `card/` and `recovered-both/` are the separate exports and their joint recovery. Each retained waveform is checked against 64 × 8 generated samples.

`trace_coupling.csv` gives eight approximate mutual capacitances for every native trace and via UUID. The calculation uses a local return image and 1 mm maximum source segments. Same input net entries are excluded. To impose an additional net tone, add an entry such as `{"board":"Motherboard","net":"/SW","Hz":100000,"peak_V":0.25}` in an `additional_net_tones` list. Use the exact net name from the CSV. Limit tones to below half the modulator rate. GHz fields, plane resonances, nonlinear RF demodulation and actual bus edge emissions need a different field or circuit model. The table prioritizes routes for measurement.

`results.json` counts threshold crossings within six conversions after each live deposit. A noise crossing can fall in that interval by chance. Compare the matched blank and quiet controls before interpreting it. Check live conversions and the stop reason first. A deposit outside recorded live time cannot measure efficiency.

## Measurements that change the answer

Measure the eight diodes' leakage and capacitance at operating bias and temperature. Measure electronic response by charge injection, then constrain the active depth and collection using a characterized particle exposure. Record closed cassette dark data on the real host with quiet and writing cards. Measure seam bonding, supply and return transients, and pickup with a known applied field. Replace the assumed spectrum and shielding with mission inputs before estimating a 30 day yield. [Bench sequence](../Verification/Electrical/Improvement%20review/Station%201%20bench.md) · [NASA space radiation modeling](https://ntrs.nasa.gov/citations/20110015028)
