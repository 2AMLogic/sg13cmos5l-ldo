# Row 14 grid, record 20270101-doctor38-resistor-bias-cc120

Simulated, schematic level. XCc width x 1.2. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `c6f68c9a77b6fde3aab2c90578ac183ab3977e2d20510401e491a455afbeb169`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+10 Hz, 50 points per decade. Zero ESR is a direct connection. Local loop ac-damped-miller measured through 1e+09 Hz.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 82.4 | 75.1 | 1.55e+03 to 2.45e+03 | 50.8 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 82.5 | 70.8 | 1.55e+03 to 2.45e+03 | 50.8 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 80.4 | 84.7 | 516 to 813 | 50.8 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 80.5 | 71.3 | 516 to 813 | 50.8 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 59.8 | 98.2 | 113 to 194 | 50.8 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 60.0 | 71.4 | 113 to 194 | 50.8 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 52.9 | 34.9 | 7.29e+04 to 1.36e+05 | 50.4 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 57.3 | 34.6 | 7.3e+04 to 1.37e+05 | 50.4 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 50.9 | 44.5 | 3.62e+04 to 5.07e+04 | 50.5 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 57.4 | 35.2 | 3.63e+04 to 5.12e+04 | 50.5 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 66.1 | 58.0 | 1.21e+04 to 1.46e+04 | 50.6 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 76.7 | 35.3 | 1.23e+04 to 1.49e+04 | 50.6 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 49.8 | 16.2 | 4.14e+05 to 1.1e+06 | 49.5 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 85.6 | 16.9 | 4.5e+05 to 1.9e+06 | 49.5 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 60.9 | 25.8 | 1.59e+05 to 4e+05 | 50.1 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 90.9 | 17.4 | 1.77e+05 to 1.6e+06 | 50.1 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 50.1 | 39.2 | 5.37e+04 to 8.99e+04 | 50.6 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 95.8 | 17.6 | 6.65e+04 to 1.54e+06 | 50.6 |

V_OUT 1.7971 to 1.7996 V.
Ceiling (1e+10 Hz) loop gain at most -181.6 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 23.187 to 27.117 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 23.205 to 27.198 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 23.239 to 28.740 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.49 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 64.3 deg, GM 47.9 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 50.5 deg, GM 52.6 dB.
