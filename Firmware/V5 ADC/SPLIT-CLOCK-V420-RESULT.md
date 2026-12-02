# fw_v4p20_splitclk_20261118 (v4.20.0), lane F1, D46 split clock

Copy of fw_v4p19p4_r45_20261117 (untouched). Both ADS131M08 run on their own 8.192 MHz crystal (CLOCK.XTAL_DIS = 0: R45_CLOCK_VALUE 0xFF02 already has the bit clear, no register change; the datasheet bit meaning is NOT re-read here, bench-confirm). Build switch `R45_SPLIT_CLOCK` (default 1; 0 = v4.19.4 shared clock).

## Design (the "pick the robust option" call)
Chip A has no DRDY (D35), and restoring the net is a board change, so the reader is unchanged: chip B's DRDY triggers, A then B are read in the frame. Chip A's freshness comes from its STATUS word (DRDY bits), the one witness that needs no pin and no extra bus time. Why not the others: an extra STATUS poll costs 13.2 us of a 31.25 us frame that already carries 26.4 us of reads; a timer PLL is fragile. The cost of this choice, said plainly:
- A slower than B (+ppm): one duplicate A sample per slip. Detected (STATUS stale), the A heads of that frame are flagged bad (`a_slip_dup`).
- A faster than B (-ppm): chip A's FIFO fills and one A sample is DROPPED per slip. Silent: STATUS cannot show it. Skew stays <= 1 frame (model).
- Slip rate = frames per second x |ppm| = 32,000 x 50e-6 = 1.6 slips per second (one per 0.625 s, R6's figure); 80 ppm gives 2.6 per second.
- Rate gate: more than R45_SLIP_RATE_MAX (4) stale A frames in a window of R45_SLIP_RATE_WIN_FRAMES (32,768 = 1.05 s; 3 at most at 80 ppm) is not drift: sticky R45_FAULT_ADC_SYNC + resync request; flagging stops at the budget so a wrong premise (STATUS bits do not mean what we think) cannot kill chip A's heads.
- The v4.19 B-lag window (256 frames, 48..224) is unchanged and still catches a real lag.

## Changes
core/include/r45_cfg.h (version 4.20.0, R45_SPLIT_CLOCK, R45_XSKEW_MAX_FRAMES = 1, R45_ADC_XTAL_START_MS = 20, slip rate constants, guard-margin comment), core/include/r45_app.h and core/src/r45_app.c (slip counters, chip A flagging, rate gate), hal/hal_r45.c (hal_adc_clock_start: GPIO23 no longer driven, input/pull-down, 20 ms crystal start-up), CMakeLists.txt (golden comparators target 4.20.0), tests/test_r45.c (3 new tests).

## Guard / veto (W401, W400)
Guard window stays +-4 frames (R45_XC_WIN_FRAMES; no event-behaviour change, golden frames identical). Hazard = coupled error <= 50 us (1.6 frames) +-1 frame onset estimate: 2.6 + skew(<=1) = 3.6 < 4, margin 0.4 frame. Widening the late side needs a later record cut (xc_guard hi = min(onset+window, cut)), a science/latency decision: open item R45-SKEW-1. W400 (offline 7-frame veto): the one-frame skew is covered by R6's arithmetic; records carry B-frame numbers, no packet layout change, so no per-record skew tag was added (counters only, `a_slip_dup`, `a_slip_rate_faults`, `a_slip_win_max`, SWD-visible; telemetry exposure is a follow-up because it changes the status layout and goldens).

## Verification and what is NOT done
Host: see CHANGELOG / ctest line in the integrator message. New tests: isolated duplicates flag only A heads and raise nothing; over-rate window faults and stops flagging; two-crystal FIFO model at +-20/50/80 ppm (bounded lag, slip rate matches |ppm|, drops only for a faster A).
NOT done: (1) RP2350 build: no pico-sdk, no arm-none-eabi-gcc in this container, so the target image, the PIO/pad/ELF gates and tools/frame_walk.py (registered only with a real image) were not run. The loop is unchanged (B-first trigger, A then B, CS_B rise 28.3 us after B's own edge), so the existing B budget proof still applies, but it was not re-run. (2) A's conversion edge now lands inside A's read about 42 % of the time; the datasheet (8.5.1.5) blocks only the DRDY pulse in that case, and chip A's DRDY is unused, but that A DATA stays valid in that case is an assumption to confirm on the bench (scope + a known ramp). (3) FIFO depth 2 and the STATUS-bit meaning come from the firmware notes. (4) Silent A drops under -ppm are a design limitation; restoring FADC_DRDY_N would fix it (board change).
