# Row 14 grid, record 20261231-doctor38-replacement

Simulated, schematic level. XCc width x 1.0. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `b5eb688ee737865e3896da97b4a330a1fe0481b92bcbfe13bdd29c8480402023`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Direct connection for zero ESR; local loop: sense.

Points: 2430 (2430 unique); pass 2404, miss 0, unresolved 26, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 63.8 | 46.1 | 3.11e+03 to 8.04e+03 | -39.7 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 129 | 64.2 | 90.2 | 3.11e+03 to 8.04e+03 | -39.7 |
| 0 mA | 1 uF | 0 ohm | 135 | 134 | 79.1 | 55.7 | 1.04e+03 to 2.89e+03 | -39.7 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 129 | 79.5 | 95.0 | 1.04e+03 to 2.89e+03 | -39.7 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 128 | 76.2 | 69.2 | 241 to 627 | -39.7 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 129 | 76.5 | 96.3 | 241 to 627 | -39.7 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 58.3 | 23.9 | 4.52e+04 to 7.62e+04 | -22.9 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 62.7 | 50.5 | 4.52e+04 to 7.64e+04 | -22.9 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 73.3 | 33.5 | 1.49e+04 to 2.65e+04 | -22.9 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 76.0 | 58.1 | 1.49e+04 to 2.66e+04 | -22.9 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 49.4 | 47.0 | 4.04e+03 to 6.37e+03 | -22.9 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 52.8 | 59.8 | 4.05e+03 to 6.39e+03 | -22.9 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 45.5 | 14.4 | 1.32e+05 to 2.35e+05 | -26.2 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 57.1 | 35.3 | 1.33e+05 to 2.4e+05 | -26.2 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 66.1 | 24.0 | 4.71e+04 to 8.98e+04 | -26.2 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 75.5 | 40.8 | 4.76e+04 to 9.32e+04 | -26.2 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 46.0 | 37.4 | 1.3e+04 to 2.2e+04 | -26.2 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 57.8 | 42.1 | 1.32e+04 to 2.29e+04 | -26.2 |

V_OUT 1.7904 to 1.7993 V.
Ceiling (1e+08 Hz) loop gain at most -112.8 dB; non-rising over the last decade at 2404 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 18.1 to 22.0 uA.
V_IN current less load at 1 mA: 19.0 to 23.3 uA.
V_IN current less load at 50 mA: 33.8 to 49.1 uA.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: miss, PM 43.2 deg, GM 44.5 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: miss, PM 38.7 deg, GM 46.0 dB.
