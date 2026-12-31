# Row 14 grid, record 20261231-doctor38-clamped-ac-cc080

Simulated, schematic level. XCc width x 0.8. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `f48c1c7029d2d19f0cefaeb065dedaeea7423259856daf3e46155362e6d78816`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Direct connection for zero ESR; local loop: ac-damped-miller.

Points: 2430 (2430 unique); pass 2414, miss 15, unresolved 1, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 85.3 | 77.1 | 919 to 1.79e+03 | 51.3 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 85.3 | 75.3 | 919 to 1.79e+03 | 51.3 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 79.6 | 86.8 | 307 to 594 | 51.3 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 79.7 | 76.0 | 307 to 594 | 51.3 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 55.3 | 100.2 | 76.9 to 136 | 51.3 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 55.4 | 76.2 | 76.9 to 136 | 51.3 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 48.1 | 35.8 | 6.57e+04 to 1.07e+05 | 51.3 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 52.1 | 38.8 | 6.58e+04 to 1.08e+05 | 51.3 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 60.8 | 45.4 | 3.06e+04 to 4.45e+04 | 51.4 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 66.5 | 39.6 | 3.07e+04 to 4.48e+04 | 51.4 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 80.5 | 58.8 | 7.88e+03 to 1.17e+04 | 51.4 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 87.5 | 39.9 | 7.93e+03 to 1.19e+04 | 51.4 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 134 | 45.3 | 16.5 | 2.7e+05 to 8.4e+05 | 51.1 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 61.7 | 20.9 | 2.78e+05 to 1.13e+06 | 51.1 |
| 50 mA | 1 uF | 0 ohm | 135 | 120 | 43.9 | 26.1 | 1.28e+05 to 3.19e+05 | 51.0 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 67.0 | 21.7 | 1.35e+05 to 7.19e+05 | 51.0 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 50.6 | 39.5 | 4.82e+04 to 7.43e+04 | 51.4 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 89.8 | 22.0 | 5.78e+04 to 4.52e+05 | 51.4 |

V_OUT 1.8001 to 1.8007 V.
Ceiling (1e+08 Hz) loop gain at most -77.3 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 21.402 to 25.237 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 21.420 to 25.317 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 21.455 to 26.891 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.47 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 66.0 deg, GM 51.3 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 56.2 deg, GM 57.2 dB.
