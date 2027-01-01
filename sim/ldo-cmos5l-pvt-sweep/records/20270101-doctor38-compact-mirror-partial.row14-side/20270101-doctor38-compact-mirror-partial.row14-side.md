# Row 14 side-effect screen, record 20270101-doctor38-compact-mirror-partial

Simulated. 114 PVT/supply corners per core at V_IN = 2.97, 3.3, 3.63 V. Both ESR cases at each corner.

| quantity | pre | new |
|---|---|---|
| PSRR 1 kHz, 0 mA: worst dB (points <= 50) | 53.7 (0/684) | 62.2 (0/684) |
| PSRR 100 kHz, 0 mA: worst dB (points <= 20) | 61.7 (0/684) | 66.3 (0/684) |
| PSRR 1 kHz, 1 mA: worst dB (points <= 50) | 58.0 (0/684) | 61.7 (0/684) |
| PSRR 100 kHz, 1 mA: worst dB (points <= 20) | 28.3 (0/684) | 25.9 (0/684) |
| PSRR 1 kHz, 50 mA: worst dB (points <= 50) | 57.8 (0/684) | 59.7 (0/684) |
| PSRR 100 kHz, 50 mA: worst dB (points <= 20) | 27.7 (0/684) | 22.4 (0/684) |
| step 0.33 uF 0 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 35 / 137; 0/114; 72/114 | 72 / 45; 0/114; 0/114 |
| step 0.33 uF 0.5 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 31 / 26; 0/114; 0/114 | 64 / 40; 0/114; 0/114 |
| step 1 uF 0 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 30 / 25; 0/114; 0/114 | 57 / 32; 0/114; 0/114 |
| step 1 uF 0.5 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 26 / 21; 0/114; 0/114 | 49 / 25; 0/114; 0/114 |
| step 4.7 uF 0 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 23 / 18; 0/114; 0/114 | 37 / 16; 0/114; 0/114 |
| step 4.7 uF 0.5 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 19 / 14; 0/114; 0/114 | 31 / 9; 0/114; 0/114 |
| 0 to 50 mA voltage shift, worst mV (row 7 misses) | 0.43 (0/114) | 0.49 (0/114) |
| 3.30 V dropout baselines outside 1.8 V +-1 % | 0/38 | 0/38 |
| enabled input current less load at 0 mA, max uA (points >= 30 uA) | 27.220 (0/114) | 27.057 (0/114) |
| enabled input current less load at 50 mA, max uA (points >= 30 uA) | 28.897 (0/114) | 28.695 (0/114) |
| V_IN current at EN = 0, max uA (points >= 3 uA) | 2.26 (0/114) | 2.26 (0/114) |
| enable edge: V_OUT peak V (min to max) | 1.884 to 1.977 | 1.950 to 2.071 |
| V_OUT 4 ms after enable (min to max) | 1.8633 to 1.9614 | 1.9291 to 2.0486 |

- pre, off: 604/5814 terminal pairs above 3.3 V. Worst xmen.gs = 3.630 V at tt-typ--40c-363.
- pre, edges: 948/5814 terminal pairs above 3.3 V. Worst xamp.xmn3.gd = 3.664 V at sf-wcs--40c-363.
- new, off: 624/7866 terminal pairs above 3.3 V. Worst xmen.gs = 3.630 V at tt-typ--40c-363.
- new, edges: 981/7866 terminal pairs above 3.3 V. Worst xamp.xmn3.gd = 3.662 V at sf-wcs--40c-363.

Side-effect checks on the staged new circuit (failures over the measured cases):
- Row 7: 0 failures.
- Row 8: 0 failures.
- Row 9: 0 failures.
- Row 10: 0 failures.
- Row 11: 0 failures.
