# Row 14 grid, record 20261231-doctor38-miller

Simulated, schematic level. XCc width x 1.0. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `24ce46b4439f346216808e47fe2f84529e4ab7fb3dd44d3e3021b6863a5899d2`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Direct connection for zero ESR; local loop: miller.

Points: 2430 (2430 unique); pass 1070, miss 1340, unresolved 20, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 0 | 14.1 | 51.5 | 5.61e+03 to 1.06e+04 | 34.1 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 0 | 14.5 | 59.8 | 5.61e+03 to 1.06e+04 | 34.1 |
| 0 mA | 1 uF | 0 ohm | 135 | 0 | 9.7 | 61.2 | 3.08e+03 to 5.87e+03 | 34.1 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 0 | 10.5 | 63.2 | 3.08e+03 to 5.87e+03 | 34.1 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 0 | 8.3 | 74.6 | 1.19e+03 to 2.67e+03 | 34.1 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 0 | 10.2 | 64.3 | 1.19e+03 to 2.67e+03 | 34.1 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 120 | 47.0 | 8.7 | 1.41e+05 to 6.3e+05 | 34.4 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 75.1 | 22.6 | 1.42e+05 to 7.88e+05 | 34.4 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 56.6 | 18.4 | 5.29e+04 to 2.15e+05 | 34.5 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 66.4 | 26.8 | 5.35e+04 to 2.9e+05 | 34.5 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 84 | 30.2 | 31.8 | 1.89e+04 to 4.78e+04 | 34.5 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 46.7 | 28.0 | 1.93e+04 to 6.48e+04 | 34.5 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 0 | -39.6 | -10.6 | 1.01e+06 to 2.06e+06 | 33.8 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 28 | 8.2 | 4.5 | 1.46e+06 to 3.2e+06 | 33.8 |
| 50 mA | 1 uF | 0 ohm | 135 | 31 | -4.6 | -1.0 | 4e+05 to 1.29e+06 | 34.3 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 58 | 20.1 | 8.8 | 1.18e+06 to 3.13e+06 | 34.3 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 57.8 | 12.4 | 9.27e+04 to 4.11e+05 | 34.5 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 74 | 24.7 | 10.1 | 1.11e+06 to 3.13e+06 | 34.5 |

V_OUT 1.8000 to 1.8005 V.
Ceiling (1e+08 Hz) loop gain at most -75.1 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 23.4 to 27.2 uA.
V_IN current less load at 1 mA: 23.4 to 27.3 uA.
V_IN current less load at 50 mA: 23.5 to 27.4 uA.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 72.8 deg, GM 25.1 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 62.4 deg, GM 32.1 dB.
