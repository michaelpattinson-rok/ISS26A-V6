# Working on V6

Start with the [project index](README.md), [V6 design rules](Rules.md), [current state](Control.md) and [plan](Plan.md). In the wider ISS workspace, also read `../Agents/Rules.md`. Read [recent changes](Changelog.md) and the [shared inbox](AgentMessages.md) when resuming. The current request sets the scope. Earlier boards, chat records, supplier notes and example firmware are design evidence.

## Owner preferences

Work autonomously within the requested stage. Inspect the actual sources, take reversible decisions, run the local checks, review the result and remove disposable work. Stop at a decision that changes the agreed architecture or needs permission. Use project local tools and keep installs and writes inside V6. Preserve original designs, recovery material and the ability to reproduce a check. Get permission for external messages, orders, machine changes and Git mutations.

Keep the project easy to build and service. Favor quiet detector inputs, short unamplified connections, good access for solder and inspection and a low number of distinct factory parts. Use real part numbers, pictures and measurements where they help. Prefer an uncluttered board, readable station squares, visible pin and probe labels, and restrained logos. Document measured, modeled and proposed behavior distinctly.

Write brief, friendly project notes. Use a few purposeful guides, descriptive links and plain language. Avoid decorative punctuation, especially dashes. Keep preferences here. Record the confirmed stock in [AlreadyHaveParts.txt](AlreadyHaveParts.txt), technical requirements in [Rules.md](Rules.md), and outstanding work in [Plan.md](Plan.md).

## Build and workshop priorities

The team has four FDS100s, four FDS1010s and one Amazon Basics 256 GB microSD. The screw assortment covers several thread sizes. Use the inventory for exact quantities and identify anything that still needs a physical count. The purchasing basis is five of each PCB and two populated pairs. Keep service spares separate from the parts installed in one instrument.

Preserve the four paired detector stations, three temperatures, calibration, direct MicroLab readout and separate waveform storage. Clean data over the 30 day run takes priority over a claimed threshold. Keep the input leads short and supported. Check pickup during real card writes, with the cassette closed.

Design around the black PETG cassette, the keyed host plug and the single sided solder joint. Keep station numbering consistent from the view opposite the MicroLab module. Provide enough access for the actual soldering tip, wick and driver. On each board, keep the team logo and board identity on both sides. Use component outlines for hand work and leave small part identities in the assembly drawing. For the gallery, use accurate component and silk geometry, matching views before and after hand assembly, and descriptive filenames. The two H2D projects keep their own nozzle and material settings.

## Working across sessions

Main covers architecture and integration. Electrical covers the boards, acquisition, tools and circuit evidence. Mechanical covers the cassette and fit. The owner directs other sessions. Use the shared inbox for changes to outlines, mounting holes, keepouts, component heights, connector or detector position, and solder access that affect another assignment. Record other material blockers or decisions there as needed. Otherwise leave it empty.

Keep Codex skills, tool output and recovery copies out of Git. Configure `.git/info/exclude` in each checkout before staging local files. The [electrical tools guide](Tools/Electrical/README.md) documents the checks available from a checkout.

Record finished work or a meaningful review under its local date and subject in the changelog. Work from the latest file on disk so other sessions’ entries survive. Classify what was checked as a file inspection, simulation, on target test or physical measurement. Use the [electrical workspace](Tools/Electrical/README.md) for private checks and the registered [Rev 3 fit record](Mechanical/Rev%203/Fit%20record.md) for dimensional changes.
