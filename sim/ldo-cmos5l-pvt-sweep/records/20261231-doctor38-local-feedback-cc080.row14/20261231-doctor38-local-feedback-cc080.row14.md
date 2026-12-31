# Row 14 grid, record 20261231-doctor38-local-feedback-cc080

Simulated, schematic level. XCc width x 0.8. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `69b3bfe19d1dc2c8ee615b63c91490e1630476118cee8edfad6ae0734b62d209`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Direct connection for zero ESR; local loop: resistive-miller.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 53.9 | 75.0 | 1.08e+03 to 2.88e+03 | 33.6 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 54.0 | 74.2 | 1.08e+03 to 2.88e+03 | 33.6 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 69.2 | 84.6 | 369 to 1.17e+03 | 33.6 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 69.5 | 75.1 | 369 to 1.17e+03 | 33.6 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 84.7 | 98.0 | 79 to 265 | 33.6 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 84.9 | 75.4 | 79 to 265 | 33.6 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 54.9 | 33.4 | 2.73e+04 to 1.02e+05 | 33.6 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 56.5 | 37.0 | 2.73e+04 to 1.03e+05 | 33.6 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 46.3 | 43.0 | 1.35e+04 to 3.53e+04 | 33.7 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 48.7 | 37.9 | 1.35e+04 to 3.55e+04 | 33.7 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 46.8 | 56.4 | 5.25e+03 to 1.05e+04 | 33.7 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 52.5 | 38.3 | 5.26e+03 to 1.06e+04 | 33.7 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 47.9 | 14.4 | 1.81e+05 to 7.89e+05 | 33.3 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 84.3 | 19.0 | 1.84e+05 to 1.05e+06 | 33.3 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 69.1 | 24.0 | 6.45e+04 to 3e+05 | 33.7 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 80.9 | 19.9 | 6.56e+04 to 5.82e+05 | 33.6 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 50.3 | 37.4 | 2.03e+04 to 6.66e+04 | 33.8 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 67.8 | 20.2 | 2.09e+04 to 2.2e+05 | 33.8 |

V_OUT 1.7658 to 1.8232 V.
Ceiling (1e+08 Hz) loop gain at most -88.3 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 22.6 to 28.3 uA.
V_IN current less load at 1 mA: 22.8 to 28.9 uA.
V_IN current less load at 50 mA: 23.3 to 30.3 uA.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 60.3 deg, GM 50.3 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 48.2 deg, GM 57.3 dB.
