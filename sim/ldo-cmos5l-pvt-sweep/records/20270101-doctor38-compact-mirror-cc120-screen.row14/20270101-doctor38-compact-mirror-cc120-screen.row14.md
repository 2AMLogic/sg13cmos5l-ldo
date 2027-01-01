# Row 14 grid, record 20270101-doctor38-compact-mirror-cc120-screen

Simulated, schematic level. XCc width x 1.2. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `35ea78d9f3acd31b818d04207bae8976b23ab1c3bbe9c437b62392575cbc0c7c`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+10 Hz, 50 points per decade. Zero ESR is a direct connection. Local loop ac-damped-miller measured through 1e+09 Hz.

Points: 198 (198 unique); pass 198, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 11 | 11 | 84.4 | 74.9 | 1.65e+03 to 2.49e+03 | 50.2 |
| 0 mA | 0.33 uF | 0.5 ohm | 11 | 11 | 84.5 | 70.8 | 1.65e+03 to 2.49e+03 | 50.2 |
| 0 mA | 1 uF | 0 ohm | 11 | 11 | 85.9 | 84.5 | 546 to 825 | 50.2 |
| 0 mA | 1 uF | 0.5 ohm | 11 | 11 | 86.0 | 71.2 | 546 to 825 | 50.2 |
| 0 mA | 4.7 uF | 0 ohm | 11 | 11 | 77.5 | 98.0 | 117 to 176 | 50.2 |
| 0 mA | 4.7 uF | 0.5 ohm | 11 | 11 | 77.6 | 71.4 | 117 to 176 | 50.2 |
| 1 mA | 0.33 uF | 0 ohm | 11 | 11 | 53.3 | 34.6 | 7.34e+04 to 1.41e+05 | 49.8 |
| 1 mA | 0.33 uF | 0.5 ohm | 11 | 11 | 57.7 | 34.6 | 7.36e+04 to 1.42e+05 | 49.8 |
| 1 mA | 1 uF | 0 ohm | 11 | 11 | 51.0 | 44.3 | 3.62e+04 to 5.24e+04 | 50.0 |
| 1 mA | 1 uF | 0.5 ohm | 11 | 11 | 57.7 | 35.1 | 3.64e+04 to 5.3e+04 | 50.0 |
| 1 mA | 4.7 uF | 0 ohm | 11 | 11 | 66.4 | 57.7 | 1.24e+04 to 1.53e+04 | 50.0 |
| 1 mA | 4.7 uF | 0.5 ohm | 11 | 11 | 76.9 | 35.3 | 1.26e+04 to 1.56e+04 | 50.0 |
| 50 mA | 0.33 uF | 0 ohm | 11 | 11 | 48.4 | 15.7 | 4.25e+05 to 1.13e+06 | 49.0 |
| 50 mA | 0.33 uF | 0.5 ohm | 11 | 11 | 86.3 | 16.8 | 4.65e+05 to 1.99e+06 | 49.0 |
| 50 mA | 1 uF | 0 ohm | 11 | 11 | 61.5 | 25.3 | 1.62e+05 to 4.17e+05 | 49.0 |
| 50 mA | 1 uF | 0.5 ohm | 11 | 11 | 92.1 | 17.3 | 1.82e+05 to 1.71e+06 | 49.0 |
| 50 mA | 4.7 uF | 0 ohm | 11 | 11 | 50.3 | 38.8 | 5.44e+04 to 9.38e+04 | 49.6 |
| 50 mA | 4.7 uF | 0.5 ohm | 11 | 11 | 96.9 | 17.5 | 6.78e+04 to 1.66e+06 | 49.6 |

V_OUT 1.7992 to 1.7997 V.
Ceiling (1e+10 Hz) loop gain at most -181.7 dB; non-rising over the last decade at 198 of 198 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 23.199 to 27.018 uA. 0/66 at or above 30 uA.
V_IN current less load at 1 mA: 23.216 to 27.130 uA. 0/66 at or above 30 uA.
V_IN current less load at 50 mA: 23.249 to 28.645 uA. 0/66 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.46 mV. 0/11 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/1 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 63.9 deg, GM 47.8 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 50.2 deg, GM 52.5 dB.
