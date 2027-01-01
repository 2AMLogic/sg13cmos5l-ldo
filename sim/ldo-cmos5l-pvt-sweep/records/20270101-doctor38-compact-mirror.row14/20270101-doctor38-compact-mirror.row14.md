# Row 14 grid, record 20270101-doctor38-compact-mirror

Simulated, schematic level. XCc width x 1.0. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `35ea78d9f3acd31b818d04207bae8976b23ab1c3bbe9c437b62392575cbc0c7c`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+10 Hz, 50 points per decade. Zero ESR is a direct connection. Local loop ac-damped-miller measured through 1e+09 Hz.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 84.7 | 75.3 | 1.59e+03 to 2.6e+03 | 50.0 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 84.9 | 71.6 | 1.59e+03 to 2.6e+03 | 50.0 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 85.2 | 85.0 | 527 to 858 | 50.0 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 85.3 | 72.0 | 527 to 858 | 50.0 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 73.1 | 98.4 | 114 to 183 | 50.0 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 73.2 | 72.1 | 114 to 183 | 50.0 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 51.2 | 35.1 | 7.79e+04 to 1.43e+05 | 49.6 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 55.8 | 35.7 | 7.81e+04 to 1.45e+05 | 49.6 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 51.0 | 44.8 | 3.87e+04 to 5.45e+04 | 49.7 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 58.1 | 36.2 | 3.89e+04 to 5.52e+04 | 49.7 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 68.1 | 58.2 | 1.28e+04 to 1.6e+04 | 49.8 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 79.2 | 36.4 | 1.29e+04 to 1.65e+04 | 49.8 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 48.7 | 16.3 | 4.2e+05 to 1.11e+06 | 49.2 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 84.1 | 17.9 | 4.58e+05 to 1.93e+06 | 49.2 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 58.2 | 25.9 | 1.65e+05 to 4.15e+05 | 49.2 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 89.3 | 18.4 | 1.85e+05 to 1.64e+06 | 49.2 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 49.0 | 39.3 | 5.77e+04 to 9.6e+04 | 49.7 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 97.3 | 18.6 | 7.36e+04 to 1.59e+06 | 49.7 |

V_OUT 1.7992 to 1.7998 V.
Ceiling (1e+10 Hz) loop gain at most -180.2 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 23.195 to 27.057 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 23.216 to 27.130 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 23.249 to 28.695 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.49 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 63.1 deg, GM 48.4 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 49.8 deg, GM 53.1 dB.
