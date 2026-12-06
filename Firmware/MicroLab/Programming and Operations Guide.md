# MicroLab programming and operations guide

MicroLab has 32 GB of onboard storage, per the team's December 3 hardware update. The experiment's usable allocation, sustained logging rate and retrieval behavior still need provider confirmation.

**Summary:** These eight original provider tutorials explain the development path from simulator startup through Arduino upload, dashboard controls, stored data, flags and debug serial. This guide gives their reading order and clarifies the difference between ground development and scheduled flight communication. The PDFs are retained source instructions; this documentation update does not run examples, install dependencies, change a simulator or alter dashboard data.

Updated **2026-10-20**. Hardware specifications and host pins are in the [electrical reference](../MicroLab%20Electrical%20and%20Pin%20Reference.md).

## Tutorial order

| Order | Original PDF | Pages / purpose |
| ---: | --- | --- |
| 1 | [Introduction to the ISS Research Lab system](IRLD1-1.%20Introduction%20To%20The%20ISS%20Research%20Lab%20System-170926-225524.pdf) | 3; MicroLab, simulator, dashboard and Arduino roles. |
| 2 | [How to use the simulator](IRLD1-2.%20How%20To%20Use%20The%20Simulator-170926-225540.pdf) | 3; startup, network connection and ground-development link. |
| 3 | [Configuring the Arduino IDE](IRLD1-3.%20Configuring%20Your%20Arduino%20IDE-170926-225318.pdf) | 2; provider environment/board configuration. Retained instructions, not permission to install software. |
| 4 | [Uploading a sketch](IRLD1-4.%20Upload%20A%20Sketch%20To%20Your%20MicroLab-170926-225601.pdf) | 2; provider programming workflow and experiment identity configuration. |
| 5 | [Dashboard control](IRLD1-5.%20Control%20Your%20MicroLab%20From%20Your%20Dashboard-170926-225645.pdf) | 4; topics, control values and outbound queue delivery. |
| 6 | [Viewing data and pictures](IRLD1-6.%20Viewing%20Data%20And%20Pictures%20In%20Your%20Dashboard-170926-225700.pdf) | 3; simulator retrieval, data sources, charts and camera results. |
| 7 | [Adding timeline flags](IRLD1-Adding%20Flags%20To%20Your%20Timeline-170926-225742.pdf) | 1; timestamp labels and timeline organization. |
| 8 | [Receiving serial logs](IRLD1-Receiving%20Serial%20Logs%20From%20Your%20MicroLab-170926-225717.pdf) | 2; temporary debug output and USB-to-UART adapter setup. |

## Programming and source archive

The experiment processor is programmed through the provider simulator/network and coprocessor bootloader path. Its reserved USB/SWD header contacts are not a documented substitute programming connector for the experiment. Check the current hardware/library configuration before copying an example's pin choices onto a custom board.

The unchanged [Microlab sketch-template ZIP](../Source%20Archives/Microlab-Template-main.zip) contains eight entries: directories plus a sketch, README, example identity configuration, gitignore and draft Arduino CI workflow. It is not a complete copy of `MicroLab.h`, its implementation or the installed board package. Inspect source as data and preserve provenance; this update does not execute the archive or configure CI. Never copy real identity credentials into shared notes.

## Controls and data are queued

The control tutorial distinguishes local simulator sending from flight: ground development can explicitly send a queue, while ISS delivery is administrator-managed. Do not depend on immediate dashboard commands, a continuous heartbeat or a guaranteed command cadence for essential protection or acquisition timing.

The data tutorial describes storage on the MicroLab memory card and ground-simulator retrieval before topics appear in the dashboard. A dashboard graph is downstream of data production, storage, transfer and topic selection. Check each stage separately. These tutorials do not establish sustained row/byte throughput, allocated storage, durable acknowledgements or a tested high-rate acquisition path.

The control PDF contains the spelling `recieved` in an API example. Verify the actual library revision and signature before implementation; do not propagate a tutorial typo as an API contract. Consume commands coherently rather than assuming a received-topic check can be repeated without changing state. Continue required background work during normal operation.

Debug serial is distinct from saved science telemetry. The example's baud rate and chosen adapter must agree; a working debug log alone does not show that experiment records were stored or retrieved. Timeline flags and data-deletion examples are retained documentation only, not instructions to delete project data.

For practice hardware, see the [demo-board guide](../Example%20Boards/IRLD1-MicroLab%20Experiment%20Demo%20PCB%20%28PCB6043%29-170926-225434.pdf) and [demo schematic](../Example%20Boards/ISS_Exp_Demo_P6043.pdf). Do not run its pin-driving examples against a custom detector PCB without checking that board's pin contract.
