# Row 14 side-effect screen, record 20261231-doctor38-ac-damped-363

Simulated. 45 PVT/supply corners per core at V_IN = 3.63 V. Both ESR cases at each corner.

| quantity | pre | new |
|---|---|---|
| PSRR 1 kHz, 0 mA: worst dB (points <= 50) | 53.7 (0/270) | 59.5 (0/270) |
| PSRR 100 kHz, 0 mA: worst dB (points <= 20) | 61.7 (0/270) | 67.7 (0/270) |
| PSRR 1 kHz, 1 mA: worst dB (points <= 50) | 58.0 (0/270) | 57.5 (0/270) |
| PSRR 100 kHz, 1 mA: worst dB (points <= 20) | 28.3 (0/270) | 27.4 (0/270) |
| PSRR 1 kHz, 50 mA: worst dB (points <= 50) | 58.0 (0/270) | 58.5 (0/270) |
| PSRR 100 kHz, 50 mA: worst dB (points <= 20) | 27.9 (0/270) | 20.5 (0/270) |
| step 0.33 uF 0 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 33 / 119; 25/45 | 114 / 52; 45/45 |
| step 0.33 uF 0.5 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 30 / 26; 0/45 | 102 / 45; 45/45 |
| step 1 uF 0 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 30 / 24; 0/45 | 84 / 30; 45/45 |
| step 1 uF 0.5 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 25 / 21; 0/45 | 73 / 23; 45/45 |
| step 4.7 uF 0 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 23 / 17; 0/45 | 53 / 8; 45/45 |
| step 4.7 uF 0.5 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 19 / 13; 0/45 | 45 / 3; 45/45 |
| 0 to 50 mA voltage shift, worst mV (row 7 misses) | 0.25 (0/45) | 0.26 (0/45) |
| enabled input current less load at 0 mA, max uA (points >= 30 uA) | 27.219 (0/45) | 25.237 (0/45) |
| enabled input current less load at 50 mA, max uA (points >= 30 uA) | 27.363 (0/45) | 25.358 (0/45) |
| V_IN current at EN = 0, max uA | 2.26 | 2.26 |
| enable edge: V_OUT peak V (min to max) | 2.028 to 2.259 | 2.264 to 2.640 |
| V_OUT 4 ms after enable (min to max) | 1.9976 to 2.2415 | 2.2387 to 2.6062 |

- pre, off: 714/1890 terminal pairs above 3.3 V. Worst xmen.gs = 3.630 V at tt-typ--40c-363.
- pre, edges: 894/1890 terminal pairs above 3.3 V. Worst xamp.xmn3.gd = 3.664 V at sf-wcs--40c-363.
- new, off: 714/2160 terminal pairs above 3.3 V. Worst xmen.gs = 3.630 V at tt-typ--40c-363.
- new, edges: 894/2160 terminal pairs above 3.3 V. Worst xamp.xmn3.gd = 3.661 V at sf-wcs--40c-363.
