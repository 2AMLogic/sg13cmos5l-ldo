# Row 14 grid, record 20270101-doctor38-compact-mirror-cc080-screen

Simulated, schematic level. XCc width x 0.8. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `35ea78d9f3acd31b818d04207bae8976b23ab1c3bbe9c437b62392575cbc0c7c`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+10 Hz, 50 points per decade. Zero ESR is a direct connection. Local loop ac-damped-miller measured through 1e+09 Hz.

Points: 198 (198 unique); pass 198, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 11 | 11 | 85.7 | 76.1 | 1.67e+03 to 2.52e+03 | 49.6 |
| 0 mA | 0.33 uF | 0.5 ohm | 11 | 11 | 85.9 | 72.7 | 1.67e+03 to 2.52e+03 | 49.6 |
| 0 mA | 1 uF | 0 ohm | 11 | 11 | 85.0 | 85.7 | 551 to 831 | 49.6 |
| 0 mA | 1 uF | 0.5 ohm | 11 | 11 | 85.2 | 73.1 | 551 to 831 | 49.6 |
| 0 mA | 4.7 uF | 0 ohm | 11 | 11 | 72.3 | 99.2 | 118 to 178 | 49.6 |
| 0 mA | 4.7 uF | 0.5 ohm | 11 | 11 | 72.4 | 73.3 | 118 to 178 | 49.6 |
| 1 mA | 0.33 uF | 0 ohm | 11 | 11 | 49.8 | 35.9 | 8.5e+04 to 1.45e+05 | 49.3 |
| 1 mA | 0.33 uF | 0.5 ohm | 11 | 11 | 54.9 | 37.2 | 8.53e+04 to 1.47e+05 | 49.3 |
| 1 mA | 1 uF | 0 ohm | 11 | 11 | 52.4 | 45.6 | 4.21e+04 to 5.71e+04 | 49.4 |
| 1 mA | 1 uF | 0.5 ohm | 11 | 11 | 60.1 | 37.7 | 4.23e+04 to 5.78e+04 | 49.4 |
| 1 mA | 4.7 uF | 0 ohm | 11 | 11 | 71.7 | 59.0 | 1.34e+04 to 1.62e+04 | 49.5 |
| 1 mA | 4.7 uF | 0.5 ohm | 11 | 11 | 83.0 | 37.9 | 1.36e+04 to 1.67e+04 | 49.5 |
| 50 mA | 0.33 uF | 0 ohm | 11 | 11 | 48.6 | 17.0 | 4.32e+05 to 1.08e+06 | 48.9 |
| 50 mA | 0.33 uF | 0.5 ohm | 11 | 11 | 81.5 | 19.4 | 4.72e+05 to 1.83e+06 | 48.9 |
| 50 mA | 1 uF | 0 ohm | 11 | 11 | 54.7 | 26.6 | 1.77e+05 to 4.12e+05 | 48.8 |
| 50 mA | 1 uF | 0.5 ohm | 11 | 11 | 87.9 | 19.9 | 2e+05 to 1.52e+06 | 48.8 |
| 50 mA | 4.7 uF | 0 ohm | 11 | 11 | 48.6 | 40.0 | 6.31e+04 to 9.88e+04 | 49.0 |
| 50 mA | 4.7 uF | 0.5 ohm | 11 | 11 | 100.5 | 20.1 | 8.55e+04 to 1.45e+06 | 49.0 |

V_OUT 1.7992 to 1.7997 V.
Ceiling (1e+10 Hz) loop gain at most -178.5 dB; non-rising over the last decade at 198 of 198 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 23.199 to 27.018 uA. 0/66 at or above 30 uA.
V_IN current less load at 1 mA: 23.216 to 27.130 uA. 0/66 at or above 30 uA.
V_IN current less load at 50 mA: 23.249 to 28.645 uA. 0/66 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.46 mV. 0/11 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/1 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 62.6 deg, GM 49.1 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 50.0 deg, GM 53.7 dB.
