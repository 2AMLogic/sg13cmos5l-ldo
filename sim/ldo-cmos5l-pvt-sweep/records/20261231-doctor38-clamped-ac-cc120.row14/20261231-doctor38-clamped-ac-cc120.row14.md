# Row 14 grid, record 20261231-doctor38-clamped-ac-cc120

Simulated, schematic level. XCc width x 1.2. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `f48c1c7029d2d19f0cefaeb065dedaeea7423259856daf3e46155362e6d78816`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Direct connection for zero ESR; local loop: ac-damped-miller.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 85.5 | 76.1 | 838 to 1.63e+03 | 53.2 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 85.6 | 73.9 | 838 to 1.63e+03 | 53.2 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 81.4 | 85.8 | 279 to 539 | 53.2 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 81.4 | 74.7 | 279 to 539 | 53.2 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 59.5 | 99.2 | 67 to 121 | 53.2 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 59.6 | 74.9 | 67 to 121 | 53.2 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 50.4 | 34.8 | 5.46e+04 to 9.85e+04 | 53.0 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 53.7 | 36.7 | 5.47e+04 to 9.9e+04 | 53.0 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 58.9 | 44.4 | 2.59e+04 to 3.8e+04 | 53.1 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 63.8 | 37.6 | 2.6e+04 to 3.82e+04 | 53.1 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 78.7 | 57.9 | 7.08e+03 to 1.05e+04 | 53.2 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 84.9 | 37.9 | 7.11e+03 to 1.06e+04 | 53.2 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 48.1 | 15.6 | 2.56e+05 to 8.29e+05 | 52.0 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 70.0 | 18.7 | 2.64e+05 to 1.12e+06 | 52.0 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 51.7 | 25.2 | 1.09e+05 to 3.09e+05 | 52.6 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 71.6 | 19.6 | 1.14e+05 to 6.79e+05 | 52.6 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 51.3 | 38.6 | 4.04e+04 to 6.57e+04 | 53.1 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 85.0 | 19.9 | 4.56e+04 to 2.83e+05 | 53.1 |

V_OUT 1.8001 to 1.8007 V.
Ceiling (1e+08 Hz) loop gain at most -80.5 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 21.402 to 25.237 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 21.420 to 25.317 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 21.455 to 26.891 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.47 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 66.1 deg, GM 50.2 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 55.4 deg, GM 56.0 dB.
