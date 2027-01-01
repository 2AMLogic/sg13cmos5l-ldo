# Row 14 grid, record 20261231-doctor38-local-feedback-cc120

Simulated, schematic level. XCc width x 1.2. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `69b3bfe19d1dc2c8ee615b63c91490e1630476118cee8edfad6ae0734b62d209`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Direct connection for zero ESR; local loop: resistive-miller.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 50.1 | 74.3 | 1.04e+03 to 2.53e+03 | 33.7 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 50.3 | 73.2 | 1.04e+03 to 2.53e+03 | 33.7 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 63.2 | 84.0 | 367 to 1.11e+03 | 33.7 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 63.4 | 74.1 | 367 to 1.11e+03 | 33.7 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 82.1 | 97.4 | 78.9 to 263 | 33.7 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 82.4 | 74.4 | 78.9 to 263 | 33.7 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 60.7 | 32.7 | 2.43e+04 to 1.02e+05 | 33.7 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 62.2 | 35.5 | 2.43e+04 to 1.02e+05 | 33.7 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 48.4 | 42.3 | 1.15e+04 to 3.43e+04 | 33.8 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 50.5 | 36.6 | 1.15e+04 to 3.45e+04 | 33.8 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 46.6 | 55.8 | 4.54e+03 to 9.24e+03 | 33.8 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 50.8 | 36.9 | 4.55e+03 to 9.3e+03 | 33.8 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 47.5 | 13.8 | 1.8e+05 to 7.89e+05 | 33.4 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 83.6 | 17.5 | 1.83e+05 to 1.06e+06 | 33.4 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 71.6 | 23.4 | 6.21e+04 to 3e+05 | 33.8 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 85.6 | 18.5 | 6.32e+04 to 5.82e+05 | 33.8 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 55.0 | 36.8 | 1.76e+04 to 6.6e+04 | 34.0 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 70.3 | 18.8 | 1.8e+04 to 2.18e+05 | 34.0 |

V_OUT 1.7658 to 1.8232 V.
Ceiling (1e+08 Hz) loop gain at most -91.1 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 22.6 to 28.3 uA.
V_IN current less load at 1 mA: 22.8 to 28.9 uA.
V_IN current less load at 50 mA: 23.3 to 30.3 uA.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 66.5 deg, GM 49.6 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 52.1 deg, GM 56.5 dB.
