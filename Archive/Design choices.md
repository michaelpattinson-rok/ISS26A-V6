# Previous V6 design

The first V6 motherboard was routed. The upright was placed and had 499 connections left to route. Both were retired before a physical fit or noise test. These notes preserve the reasons for the old choices and the alternative under discussion when the projects were reset.

| Area | Earlier choice and what was learned |
| --- | --- |
| Cassette and brackets | A 112 × 43.8 mm base carried a 79 × 36 mm upright along its width centerline, spanning x = 30 to 109 mm from the host nose. Four M2 × 8 screws through the base held two black PETG jaws. The upright had two edge seats. The modeled jaw came within 0.37 mm of a component. Seating height, screw access, detector lead forming and retention still needed physical checks. |
| MicroLab fit | Sections of the provider model gave 39.253 mm from the top of the base to the bare roof and 3.647 mm below the base. The host tails overlapped 2.033 mm of copper in the model. These figures exclude manufacturing tolerances and cassette material. The socket key is contact 17, opposite ground 18. Contacts 19 through 22 are reserved. |
| Assembly | The base took 37 hand fitted pieces including the regulator header. The upright took 265 factory placements across 47 part numbers, plus a hand fitted header and eight detectors. A digital interface allowed all charge amplification, shaping and conversion to stay on the upright. Its size and assembly density prompted reconsideration. |
| Detector access | The earlier build used separate landings for each detector, with family, station, polarity and the station quadrant on both faces. From the end opposite the MicroLab module, stations 1 through 4 read top left, top right, bottom left, bottom right. The target was at most 6 mm of input copper from each landing to its first amplifier. Actual lead lengths also matter. |
| Electrical checks | KiCad reported zero motherboard ERC, DRC, open connections and schematic mismatches on the retired files. The daughter passed placement and schematic parity checks. These results applied to that geometry. Receiver timing, dark noise during card writes and usable host storage were still open. |

### Assembly split considered at reset

The alternative was a factory assembled motherboard carrying pulse shaping, conversion, power and storage. The upright would keep the first charge amplifier beside each detector and send eight amplified analog signals through a keyed connector. The prior 20 contact digital pin map would need replacement. A 60 mm dimension could run along the base. Available roof height and actual detector lead exits govern the vertical dimension.

The earlier charge circuit used seven passives per input. Eight inputs, four dual amplifiers and four local bypasses would already total 64 placements before the connector, thermometer and calibration parts. A target of about 20 placements calls for a different circuit. At the proposed lower test charge of 0.5 fC, a 2.2 pF feedback capacitor gives an ideal 0.23 mV step before shaping. A comparison through the actual connector during SD writes would help decide whether to move the shaper. Neither the assembly split nor a new part list was finalized.

[Component rationale and previous parts list](Components.md) · [Pin assignments and acquisition budget](Acquisition.md) · [Earlier cost estimate](Build%20cost.md)
