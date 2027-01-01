# Row 14 grid, record 20270101-doctor38-resistor-bias

Simulated, schematic level. XCc width x 1.0. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `c6f68c9a77b6fde3aab2c90578ac183ab3977e2d20510401e491a455afbeb169`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+10 Hz, 50 points per decade. Zero ESR is a direct connection. Local loop ac-damped-miller measured through 1e+09 Hz.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 82.6 | 75.6 | 1.56e+03 to 2.48e+03 | 50.4 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 82.7 | 71.6 | 1.56e+03 to 2.48e+03 | 50.4 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 79.2 | 85.2 | 522 to 821 | 50.4 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 79.4 | 72.1 | 522 to 821 | 50.4 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 56.5 | 98.7 | 114 to 203 | 50.4 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 56.7 | 72.2 | 114 to 203 | 50.4 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 51.1 | 35.4 | 7.78e+04 to 1.38e+05 | 50.0 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 55.8 | 35.7 | 7.8e+04 to 1.39e+05 | 50.0 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 51.2 | 45.1 | 3.86e+04 to 5.27e+04 | 50.1 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 58.2 | 36.2 | 3.88e+04 to 5.33e+04 | 50.1 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 68.2 | 58.5 | 1.26e+04 to 1.51e+04 | 50.2 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 79.3 | 36.4 | 1.28e+04 to 1.54e+04 | 50.2 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 50.0 | 16.7 | 4.17e+05 to 1.08e+06 | 49.4 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 83.6 | 18.0 | 4.53e+05 to 1.84e+06 | 49.4 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 57.9 | 26.3 | 1.65e+05 to 3.99e+05 | 49.7 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 88.9 | 18.5 | 1.85e+05 to 1.53e+06 | 49.7 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 49.1 | 39.8 | 5.76e+04 to 9.21e+04 | 50.2 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 97.2 | 18.6 | 7.34e+04 to 1.46e+06 | 50.2 |

V_OUT 1.7971 to 1.7996 V.
Ceiling (1e+10 Hz) loop gain at most -180.2 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 23.187 to 27.117 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 23.205 to 27.198 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 23.239 to 28.740 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.49 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 63.4 deg, GM 48.5 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 50.1 deg, GM 53.2 dB.
