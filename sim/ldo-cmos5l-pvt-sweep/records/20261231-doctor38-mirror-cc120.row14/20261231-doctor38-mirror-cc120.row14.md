# Row 14 grid, record 20261231-doctor38-mirror-cc120

Simulated, schematic level. XCc width x 1.2. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `eee00fab4a62aeba165dee07c73afb8869f37bc6272fde9db648a9b756a3f5d4`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Zero ESR is a direct connection. Local loop ac-damped-miller measured through 1e+09 Hz.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 83.0 | 70.0 | 1.27e+03 to 2.03e+03 | 55.5 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 83.1 | 67.6 | 1.27e+03 to 2.03e+03 | 55.5 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 78.0 | 79.6 | 422 to 680 | 55.5 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 78.1 | 68.7 | 422 to 680 | 55.5 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 53.4 | 93.0 | 101 to 176 | 55.5 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 53.5 | 69.1 | 101 to 176 | 55.5 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 54.0 | 30.0 | 7.12e+04 to 1.2e+05 | 54.2 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 58.2 | 30.5 | 7.13e+04 to 1.21e+05 | 54.2 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 54.6 | 39.6 | 3.43e+04 to 4.47e+04 | 54.4 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 61.0 | 31.7 | 3.45e+04 to 4.51e+04 | 54.4 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 71.5 | 53.0 | 1.07e+04 to 1.24e+04 | 54.5 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 80.9 | 32.1 | 1.08e+04 to 1.26e+04 | 54.5 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 51.5 | 11.5 | 3.96e+05 to 1.11e+06 | 52.1 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 76.6 | 12.5 | 4.26e+05 to 2.16e+06 | 52.0 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 58.9 | 21.1 | 1.56e+05 to 3.6e+05 | 53.6 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 87.7 | 13.7 | 1.73e+05 to 1.87e+06 | 53.6 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 52.1 | 34.5 | 5.22e+04 to 7.96e+04 | 54.2 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 96.0 | 14.1 | 6.42e+04 to 1.82e+06 | 54.2 |

V_OUT 1.7999 to 1.8005 V.
Ceiling (1e+08 Hz) loop gain at most -77.1 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 23.162 to 27.033 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 23.182 to 27.107 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 23.215 to 28.672 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.49 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 67.0 deg, GM 44.3 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 53.4 deg, GM 50.2 dB.
