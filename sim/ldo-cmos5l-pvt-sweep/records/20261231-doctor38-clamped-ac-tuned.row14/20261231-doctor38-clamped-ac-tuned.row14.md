# Row 14 grid, record 20261231-doctor38-clamped-ac-tuned

Simulated, schematic level. XCc width x 1.0. PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14, netlist sha256 `ab7aee0cbb79c59ab047ac73e62725c037670489277db5a9a204b11eedd68db7`. PM >= 45 deg and GM >= 10 dB over every crossing, 0.01 Hz to 1e+08 Hz, 50 points per decade. Direct connection for zero ESR; local loop: ac-damped-miller.

Points: 2430 (2430 unique); pass 2430, miss 0, unresolved 0, invalid or missing 0.

| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | unity frequency (Hz) | inner loop max (dB) |
|---|---|---|---|---|---|---|---|---|
| 0 mA | 0.33 uF | 0 ohm | 135 | 135 | 81.0 | 72.1 | 1.1e+03 to 1.8e+03 | 52.5 |
| 0 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 81.1 | 70.1 | 1.1e+03 to 1.8e+03 | 52.5 |
| 0 mA | 1 uF | 0 ohm | 135 | 135 | 75.5 | 81.7 | 367 to 609 | 52.5 |
| 0 mA | 1 uF | 0.5 ohm | 135 | 135 | 75.6 | 71.3 | 367 to 609 | 52.5 |
| 0 mA | 4.7 uF | 0 ohm | 135 | 135 | 49.4 | 95.1 | 91.6 to 165 | 52.5 |
| 0 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 49.6 | 71.7 | 91.6 to 165 | 52.5 |
| 1 mA | 0.33 uF | 0 ohm | 135 | 135 | 50.1 | 31.8 | 5.53e+04 to 9.46e+04 | 52.3 |
| 1 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 53.4 | 33.1 | 5.54e+04 to 9.5e+04 | 52.3 |
| 1 mA | 1 uF | 0 ohm | 135 | 135 | 50.1 | 41.4 | 2.76e+04 to 3.63e+04 | 52.5 |
| 1 mA | 1 uF | 0.5 ohm | 135 | 135 | 55.1 | 34.4 | 2.76e+04 to 3.64e+04 | 52.5 |
| 1 mA | 4.7 uF | 0 ohm | 135 | 135 | 66.8 | 54.8 | 9.13e+03 to 1.06e+04 | 52.5 |
| 1 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 74.9 | 34.8 | 9.2e+03 to 1.07e+04 | 52.5 |
| 50 mA | 0.33 uF | 0 ohm | 135 | 135 | 56.1 | 13.2 | 2.95e+05 to 8.67e+05 | 51.3 |
| 50 mA | 0.33 uF | 0.5 ohm | 135 | 135 | 74.4 | 15.2 | 3.07e+05 to 1.47e+06 | 51.3 |
| 50 mA | 1 uF | 0 ohm | 135 | 135 | 57.0 | 22.8 | 1.18e+05 to 2.79e+05 | 52.1 |
| 50 mA | 1 uF | 0.5 ohm | 135 | 135 | 78.7 | 16.4 | 1.24e+05 to 6.43e+05 | 52.1 |
| 50 mA | 4.7 uF | 0 ohm | 135 | 135 | 48.2 | 36.2 | 4.12e+04 to 6.36e+04 | 52.6 |
| 50 mA | 4.7 uF | 0.5 ohm | 135 | 135 | 82.9 | 16.9 | 4.64e+04 to 1.29e+05 | 52.6 |

V_OUT 1.8001 to 1.8007 V.
Ceiling (1e+08 Hz) loop gain at most -79.8 dB; non-rising over the last decade at 2430 of 2430 points.
Points with no critical-phase crossing: 0.
V_IN current less load at 0 mA: 21.402 to 25.237 uA. 0/810 at or above 30 uA.
V_IN current less load at 1 mA: 21.420 to 25.317 uA. 0/810 at or above 30 uA.
V_IN current less load at 50 mA: 21.455 to 26.892 uA. 0/810 at or above 30 uA.
0 to 50 mA output shift at 0.33 uF and zero ESR: worst 0.48 mV. 0/135 measured corners at or above 18 mV.
3.30 V dropout baselines outside 1.8 V +-1 %: 0/45 measured corners.

Intermediate-load review regressions:
- tt-typ-27c-330-18, 15 mA, 4.7 uF, 0 ohm: pass, PM 63.4 deg, GM 47.6 dB.
- ff-bcs-125c-363-18, 22 mA, 4.7 uF, 0 ohm: pass, PM 49.2 deg, GM 54.7 dB.
