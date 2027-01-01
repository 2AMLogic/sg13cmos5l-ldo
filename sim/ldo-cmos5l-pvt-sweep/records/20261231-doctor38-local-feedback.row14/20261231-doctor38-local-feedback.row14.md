# Row 14 grid, record 20261231-doctor38-local-feedback

Simulated, schematic level. XCc width x 1.0. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `69b3bfe19d1dc2c8ee615b63c91490e1630476118cee8edfad6ae0734b62d209`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Direct connection for zero ESR; local loop: resistive-miller.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 51.6 | 74.6 | 1.06e+03 to 2.69e+03 | 33.6 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 51.8 | 73.7 | 1.06e+03 to 2.69e+03 | 33.6 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 65.9 | 84.3 | 368 to 1.14e+03 | 33.6 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 66.1 | 74.6 | 368 to 1.14e+03 | 33.6 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 83.4 | 97.7 | 79 to 264 | 33.6 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 83.6 | 74.9 | 79 to 264 | 33.6 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 58.0 | 33.0 | 2.55e+04 to 1.02e+05 | 33.7 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 59.6 | 36.2 | 2.55e+04 to 1.02e+05 | 33.7 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 47.3 | 42.7 | 1.24e+04 to 3.47e+04 | 33.7 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 49.5 | 37.2 | 1.24e+04 to 3.49e+04 | 33.7 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 46.7 | 56.1 | 4.85e+03 to 9.75e+03 | 33.8 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 51.3 | 37.5 | 4.86e+03 to 9.82e+03 | 33.8 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 47.7 | 14.1 | 1.8e+05 to 7.89e+05 | 33.4 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 84.0 | 18.2 | 1.83e+05 to 1.05e+06 | 33.4 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 71.5 | 23.7 | 6.3e+04 to 3e+05 | 33.7 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 83.7 | 19.1 | 6.4e+04 to 5.82e+05 | 33.7 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 52.8 | 37.1 | 1.87e+04 to 6.62e+04 | 33.9 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 69.0 | 19.5 | 1.92e+04 to 2.19e+05 | 33.9 |

V_OUT 1.7658 to 1.8232 V.
Ceiling (1e+08 Hz) loop gain at most -89.8 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 22.6 to 28.3 uA.
V_IN current less load at 1 mA: 22.8 to 28.9 uA.
V_IN current less load at 50 mA: 23.3 to 30.3 uA.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 63.8 deg, GM 50.0 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 50.2 deg, GM 56.9 dB.
