# Row 14 grid, record 20261231-doctor38-ac-damped

Simulated, schematic level. XCc width x 1.0. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `939e5509be4f6b32ee66b33ef3015ce04c390e5ba1faee555be42fb0a7da2fbb`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Direct connection for zero ESR; local loop: ac-damped-miller.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 85.3 | 72.2 | 873 to 1.7e+03 | 52.1 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 85.4 | 70.2 | 873 to 1.7e+03 | 52.1 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 80.5 | 81.8 | 291 to 563 | 52.1 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 80.6 | 71.3 | 291 to 563 | 52.1 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 57.5 | 95.2 | 71.2 to 127 | 52.1 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 57.6 | 71.8 | 71.2 to 127 | 52.1 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 53.9 | 30.9 | 5.82e+04 to 1e+05 | 52.0 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 57.3 | 32.6 | 5.83e+04 to 1e+05 | 52.0 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 60.8 | 40.5 | 2.7e+04 to 3.93e+04 | 52.2 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 65.8 | 33.8 | 2.7e+04 to 3.95e+04 | 52.2 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 79.0 | 54.0 | 7.37e+03 to 1.09e+04 | 52.2 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 85.6 | 34.2 | 7.41e+03 to 1.1e+04 | 52.2 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 51.4 | 12.0 | 2.96e+05 to 8.36e+05 | 51.8 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 69.8 | 14.6 | 3.07e+05 to 1.23e+06 | 51.8 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 55.0 | 21.6 | 1.24e+05 to 2.89e+05 | 51.9 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 77.6 | 15.9 | 1.31e+05 to 6.25e+05 | 51.9 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 54.6 | 35.0 | 4.31e+04 to 6.8e+04 | 52.4 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 90.5 | 16.3 | 4.99e+04 to 1.63e+05 | 52.4 |

V_OUT 1.8001 to 1.8007 V.
Ceiling (1e+08 Hz) loop gain at most -90.8 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 21.402 to 25.237 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 21.420 to 25.303 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 21.455 to 25.358 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.26 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 67.2 deg, GM 46.1 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 57.8 deg, GM 51.5 dB.
