# Row 14 grid, record 20270101-doctor38-mirror-10g-traces

Simulated, schematic level. XCc width x 1.0. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `eee00fab4a62aeba165dee07c73afb8869f37bc6272fde9db648a9b756a3f5d4`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+10 Hz, 50 points per decade. Zero ESR is a direct connection. Local loop ac-damped-miller measured through 1e+09 Hz.

Points: 2430 (2430 unique); pass 2403, miss 0, unresolved 27, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 82.9 | 70.4 | 1.42e+03 to 2.27e+03 | 52.2 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 126 | 83.1 | 68.6 | 1.42e+03 to 2.27e+03 | 52.2 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 78.4 | 80.0 | 474 to 761 | 52.2 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 126 | 78.5 | 69.6 | 474 to 761 | 52.2 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 54.3 | 93.5 | 113 to 195 | 52.2 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 126 | 54.4 | 69.9 | 113 to 195 | 52.2 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 50.9 | 30.3 | 7.78e+04 to 1.3e+05 | 51.5 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 55.6 | 31.7 | 7.8e+04 to 1.31e+05 | 51.5 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 52.7 | 39.9 | 3.8e+04 to 4.94e+04 | 51.6 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 59.7 | 32.8 | 3.82e+04 to 4.99e+04 | 51.6 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 70.6 | 53.3 | 1.2e+04 to 1.39e+04 | 51.7 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 81.2 | 33.2 | 1.21e+04 to 1.42e+04 | 51.7 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 48.3 | 11.7 | 4.06e+05 to 1.13e+06 | 49.9 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 73.6 | 13.8 | 4.37e+05 to 2.11e+06 | 49.9 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 55.0 | 21.3 | 1.65e+05 to 3.84e+05 | 51.0 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 85.5 | 14.8 | 1.85e+05 to 1.83e+06 | 51.0 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 49.5 | 34.7 | 5.74e+04 to 8.7e+04 | 51.6 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 97.1 | 15.2 | 7.34e+04 to 1.79e+06 | 51.6 |

V_OUT 1.7999 to 1.8005 V.
Ceiling (1e+10 Hz) loop gain at most -156.6 dB; non-rising over the last decade at 2403 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 23.162 to 27.033 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 23.182 to 27.107 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 23.215 to 28.672 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.49 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 64.9 deg, GM 44.8 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 51.1 deg, GM 50.6 dB.
