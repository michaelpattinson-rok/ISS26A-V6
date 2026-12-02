# KiCad tools

The [shared V5 Docker runner](../../../Docker/R45%20V5%20Verification/README.md) is the runnable baseline in the ISS workspace. It pins KiCad 10.0.8, stages inputs and exports DRC, ERC, Gerber, drill, netlist and IPC-D-356 evidence. The image and full result history stay with the shared runner.

[V5 Docker](V5%20Docker/) holds the verifier sources. Its `run.sh` uses the original ISS layout. [Panel Verification](Panel%20Verification/) checks the V5 placement file and its correction table. [CAD Export](CAD%20Export/) illustrates SVG and GLB exports from an older archive checkpoint. Its archived board path and origin are specific to that revision. For the current boards use the [V6 electrical workspace](../Electrical/README.md).
