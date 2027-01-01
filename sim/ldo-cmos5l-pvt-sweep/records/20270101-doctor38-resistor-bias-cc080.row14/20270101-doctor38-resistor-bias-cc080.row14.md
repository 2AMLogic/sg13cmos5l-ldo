# Row 14 grid, record 20270101-doctor38-resistor-bias-cc080

Simulated, schematic level. XCc width x 0.8. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `c6f68c9a77b6fde3aab2c90578ac183ab3977e2d20510401e491a455afbeb169`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+10 Hz, 50 points per decade. Zero ESR is a direct connection. Local loop ac-damped-miller measured through 1e+09 Hz.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 82.6 | 76.3 | 1.56e+03 to 2.48e+03 | 50.1 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 82.8 | 72.8 | 1.56e+03 to 2.48e+03 | 50.1 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 77.2 | 85.9 | 524 to 820 | 50.1 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 77.3 | 73.2 | 524 to 820 | 50.1 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 51.9 | 99.4 | 114 to 216 | 50.1 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 52.1 | 73.3 | 114 to 216 | 50.1 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 49.5 | 36.2 | 8.45e+04 to 1.4e+05 | 49.7 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 54.5 | 37.2 | 8.47e+04 to 1.42e+05 | 49.7 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 52.3 | 45.8 | 4.17e+04 to 5.52e+04 | 49.8 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 60.0 | 37.7 | 4.2e+04 to 5.58e+04 | 49.8 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 71.2 | 59.3 | 1.31e+04 to 1.55e+04 | 49.8 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 82.6 | 37.9 | 1.33e+04 to 1.58e+04 | 49.8 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 49.8 | 17.5 | 4.22e+05 to 1.05e+06 | 49.3 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 80.7 | 19.5 | 4.58e+05 to 1.74e+06 | 49.3 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 54.1 | 27.1 | 1.74e+05 to 3.96e+05 | 49.4 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 86.6 | 20.0 | 1.96e+05 to 1.4e+06 | 49.4 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 48.4 | 40.5 | 6.29e+04 to 9.49e+04 | 49.9 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 99.5 | 20.1 | 8.37e+04 to 1.33e+06 | 49.9 |

V_OUT 1.7971 to 1.7996 V.
Ceiling (1e+10 Hz) loop gain at most -178.4 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 23.187 to 27.117 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 23.205 to 27.198 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 23.239 to 28.740 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.49 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 63.1 deg, GM 49.2 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 50.4 deg, GM 53.8 dB.
