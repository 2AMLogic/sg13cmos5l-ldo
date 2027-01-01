# Row 14 grid, record 20261231-doctor38-mirror-cc080

Simulated, schematic level. XCc width x 0.8. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `eee00fab4a62aeba165dee07c73afb8869f37bc6272fde9db648a9b756a3f5d4`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Zero ESR is a direct connection. Local loop ac-damped-miller measured through 1e+09 Hz.

Points: 2430 (2430 unique); pass 2396, miss 19, unresolved 15, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 82.9 | 70.9 | 1.64e+03 to 2.62e+03 | 49.5 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 83.1 | 69.7 | 1.64e+03 to 2.62e+03 | 49.5 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 79.0 | 80.5 | 546 to 874 | 49.5 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 79.2 | 70.7 | 546 to 874 | 49.5 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 55.6 | 94.0 | 129 to 221 | 49.5 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 55.8 | 71.0 | 129 to 221 | 49.5 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 47.1 | 30.5 | 8.71e+04 to 1.43e+05 | 49.2 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 52.3 | 33.2 | 8.74e+04 to 1.45e+05 | 49.2 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 50.2 | 40.2 | 4.32e+04 to 5.61e+04 | 49.3 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 58.2 | 34.3 | 4.34e+04 to 5.68e+04 | 49.3 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 69.6 | 53.6 | 1.38e+04 to 1.6e+04 | 49.3 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 81.6 | 34.7 | 1.4e+04 to 1.65e+04 | 49.3 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 101 | 44.1 | 11.9 | 4.2e+05 to 1.14e+06 | 48.6 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 69.4 | 15.3 | 4.52e+05 to 2.03e+06 | 48.6 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 49.6 | 21.5 | 1.79e+05 to 4.14e+05 | 48.9 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 82.5 | 16.4 | 2.03e+05 to 1.77e+06 | 48.9 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 46.2 | 34.9 | 6.48e+04 to 9.72e+04 | 49.3 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 98.4 | 16.7 | 8.79e+04 to 1.72e+06 | 49.3 |

V_OUT 1.7999 to 1.8005 V.
Ceiling (1e+08 Hz) loop gain at most -74.5 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 23.162 to 27.033 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 23.182 to 27.107 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 23.215 to 28.672 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.49 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 62.2 deg, GM 45.1 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 48.3 deg, GM 50.6 dB.
