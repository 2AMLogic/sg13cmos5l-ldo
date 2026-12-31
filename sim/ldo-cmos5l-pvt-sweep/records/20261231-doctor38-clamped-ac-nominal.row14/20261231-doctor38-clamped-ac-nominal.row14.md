# Row 14 grid, record 20261231-doctor38-clamped-ac-nominal

Simulated, schematic level. XCc width x 1.0. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `f48c1c7029d2d19f0cefaeb065dedaeea7423259856daf3e46155362e6d78816`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Direct connection for zero ESR; local loop: ac-damped-miller.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 85.4 | 76.6 | 873 to 1.7e+03 | 52.2 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 85.5 | 74.5 | 873 to 1.7e+03 | 52.2 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 80.6 | 86.3 | 291 to 563 | 52.2 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 80.6 | 75.2 | 291 to 563 | 52.2 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 57.5 | 99.7 | 71.2 to 127 | 52.2 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 57.6 | 75.5 | 71.2 to 127 | 52.2 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 49.3 | 35.3 | 5.93e+04 to 1.02e+05 | 52.1 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 52.9 | 37.6 | 5.94e+04 to 1.02e+05 | 52.1 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 59.7 | 44.9 | 2.79e+04 to 4.07e+04 | 52.2 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 64.9 | 38.5 | 2.8e+04 to 4.09e+04 | 52.2 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 79.5 | 58.4 | 7.42e+03 to 1.1e+04 | 52.3 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 86.1 | 38.8 | 7.46e+03 to 1.11e+04 | 52.3 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 47.4 | 16.1 | 2.61e+05 to 8.34e+05 | 51.6 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 66.6 | 19.7 | 2.68e+05 to 1.13e+06 | 51.6 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 48.2 | 25.6 | 1.17e+05 to 3.14e+05 | 51.8 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 69.4 | 20.5 | 1.22e+05 to 6.97e+05 | 51.8 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 50.9 | 39.1 | 4.37e+04 to 6.91e+04 | 52.3 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 87.0 | 20.9 | 5.05e+04 to 3.68e+05 | 52.3 |

V_OUT 1.8001 to 1.8007 V.
Ceiling (1e+08 Hz) loop gain at most -79.0 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 21.402 to 25.237 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 21.420 to 25.317 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 21.455 to 26.891 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.47 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 65.9 deg, GM 50.7 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 55.6 deg, GM 56.6 dB.
