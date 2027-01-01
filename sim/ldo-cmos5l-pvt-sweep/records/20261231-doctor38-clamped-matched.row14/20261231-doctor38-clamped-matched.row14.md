# Row 14 grid, record 20261231-doctor38-clamped-matched

Simulated, schematic level. XCc width x 1.0. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `bf981c8912c7013a6346e969a24e43371d8d0265bb8b6441cca691e9794bb5d3`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Direct connection for zero ESR; local loop: clamped-miller.

Points: 2430 (2430 unique); pass 1043, miss 1336, unresolved 51, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 0 | 14.0 | 50.8 | 5.61e+03 to 1.06e+04 | 34.1 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 0 | 14.5 | 59.1 | 5.61e+03 to 1.06e+04 | 34.1 |
| 0 mA | 1 uF | 0 ohm | 135 | 0 | 9.7 | 60.5 | 3.08e+03 to 5.87e+03 | 34.1 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 0 | 10.5 | 62.9 | 3.08e+03 to 5.87e+03 | 34.1 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 0 | 8.3 | 73.9 | 1.18e+03 to 2.67e+03 | 34.1 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 0 | 10.2 | 64.1 | 1.18e+03 to 2.67e+03 | 34.1 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 120 | 45.3 | 8.0 | 1.41e+05 to 6.38e+05 | 34.3 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 72.7 | 21.7 | 1.42e+05 to 8.03e+05 | 34.3 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 56.6 | 17.6 | 5.29e+04 to 2.15e+05 | 34.4 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 66.4 | 26.4 | 5.35e+04 to 2.92e+05 | 34.4 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 84 | 30.2 | 31.1 | 1.89e+04 to 4.78e+04 | 34.4 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 46.7 | 27.8 | 1.93e+04 to 6.49e+04 | 34.4 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 0 | -42.5 | -11.3 | 9.84e+05 to 2.02e+06 | 32.6 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 9 | 6.2 | 3.6 | 1.41e+06 to 3.08e+06 | 32.6 |
| 50 mA | 1 uF | 0 ohm | 135 | 33 | -8.2 | -1.7 | 3.88e+05 to 1.28e+06 | 33.1 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 54 | 18.5 | 8.4 | 1.11e+06 to 3.01e+06 | 33.1 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 57.1 | 11.7 | 8.99e+04 to 4.14e+05 | 33.3 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 68 | 23.4 | 9.8 | 1.03e+06 to 3e+06 | 33.3 |

V_OUT 1.7999 to 1.8004 V.
Ceiling (1e+08 Hz) loop gain at most -76.0 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 23.396 to 27.220 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 23.418 to 27.311 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 23.460 to 28.897 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.43 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 72.7 deg, GM 24.6 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 62.3 deg, GM 32.0 dB.
