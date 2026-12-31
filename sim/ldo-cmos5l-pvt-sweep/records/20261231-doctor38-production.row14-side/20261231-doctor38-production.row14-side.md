# Row 14 side-effect screen, record 20261231-doctor38-production

Simulated. 135 PVT/supply corners per core at V_IN = 2.97, 3.3, 3.63 V. Both ESR cases at each corner.

| quantity | pre | new |
|---|---|---|
| PSRR 1 kHz, 0 mA: worst dB (points <= 50) | 53.7 (0/810) | 62.7 (0/810) |
| PSRR 100 kHz, 0 mA: worst dB (points <= 20) | 61.7 (0/810) | 66.8 (0/810) |
| PSRR 1 kHz, 1 mA: worst dB (points <= 50) | 58.0 (0/810) | 62.3 (0/810) |
| PSRR 100 kHz, 1 mA: worst dB (points <= 20) | 28.3 (0/810) | 26.2 (0/810) |
| PSRR 1 kHz, 50 mA: worst dB (points <= 50) | 57.8 (0/810) | 59.8 (0/810) |
| PSRR 100 kHz, 50 mA: worst dB (points <= 20) | 27.7 (0/810) | 22.7 (0/810) |
| step 0.33 uF 0 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 35 / 137; 0/135; 81/135 | 79 / 45; 0/135; 0/135 |
| step 0.33 uF 0.5 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 31 / 26; 0/135; 0/135 | 69 / 39; 0/135; 0/135 |
| step 1 uF 0 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 30 / 25; 0/135; 0/135 | 59 / 30; 0/135; 0/135 |
| step 1 uF 0.5 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 26 / 21; 0/135; 0/135 | 50 / 23; 0/135; 0/135 |
| step 4.7 uF 0 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 23 / 18; 0/135; 0/135 | 37 / 13; 0/135; 0/135 |
| step 4.7 uF 0.5 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 19 / 14; 0/135; 0/135 | 31 / 7; 0/135; 0/135 |
| 0 to 50 mA voltage shift, worst mV (row 7 misses) | 0.43 (0/135) | 0.49 (0/135) |
| 3.30 V dropout baselines outside 1.8 V +-1 % | 0/45 | 0/45 |
| enabled input current less load at 0 mA, max uA (points >= 30 uA) | 27.220 (0/135) | 27.033 (0/135) |
| enabled input current less load at 50 mA, max uA (points >= 30 uA) | 28.897 (0/135) | 28.672 (0/135) |
| V_IN current at EN = 0, max uA (points >= 3 uA) | 2.26 (0/135) | 2.26 (0/135) |
| enable edge: V_OUT peak V (min to max) | 1.883 to 1.977 | 1.965 to 2.102 |
| V_OUT 4 ms after enable (min to max) | 1.8623 to 1.9614 | 1.9435 to 2.0787 |

- pre, off: 714/6885 terminal pairs above 3.3 V. Worst xmen.gs = 3.630 V at tt-typ--40c-363.
- pre, edges: 1123/6885 terminal pairs above 3.3 V. Worst xamp.xmn3.gd = 3.664 V at sf-wcs--40c-363.
- new, off: 717/7695 terminal pairs above 3.3 V. Worst xmen.gs = 3.630 V at tt-typ--40c-363.
- new, edges: 1131/7695 terminal pairs above 3.3 V. Worst xamp.xmn3.gd = 3.662 V at sf-wcs--40c-363.

Side-effect checks on the staged new circuit (failures over the measured cases):
- Row 7: 0 failures.
- Row 8: 0 failures.
- Row 9: 0 failures.
- Row 10: 0 failures.
- Row 11: 0 failures.
