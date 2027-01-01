# Row 14 side-effect screen, record 20270101-doctor38-resistor-bias

Simulated. 135 PVT/supply corners per core at V_IN = 2.97, 3.3, 3.63 V. Both ESR cases at each corner.

| quantity | pre | new |
|---|---|---|
| PSRR 1 kHz, 0 mA: worst dB (points <= 50) | 53.7 (0/810) | 56.6 (0/810) |
| PSRR 100 kHz, 0 mA: worst dB (points <= 20) | 61.7 (0/810) | 66.4 (0/810) |
| PSRR 1 kHz, 1 mA: worst dB (points <= 50) | 58.0 (0/810) | 56.2 (0/810) |
| PSRR 100 kHz, 1 mA: worst dB (points <= 20) | 28.3 (0/810) | 26.0 (0/810) |
| PSRR 1 kHz, 50 mA: worst dB (points <= 50) | 57.8 (0/810) | 57.0 (0/810) |
| PSRR 100 kHz, 50 mA: worst dB (points <= 20) | 27.7 (0/810) | 22.5 (0/810) |
| step 0.33 uF 0 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 35 / 132; 0/135; 81/135 | 73 / 50; 0/135; 0/135 |
| step 0.33 uF 0.5 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 31 / 26; 0/135; 0/135 | 65 / 45; 0/135; 0/135 |
| step 1 uF 0 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 30 / 25; 0/135; 0/135 | 57 / 36; 0/135; 0/135 |
| step 1 uF 0.5 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 26 / 21; 0/135; 0/135 | 49 / 30; 0/135; 0/135 |
| step 4.7 uF 0 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 23 / 18; 0/135; 0/135 | 37 / 20; 0/135; 2/135 |
| step 4.7 uF 0.5 ohm: worst droop / overshoot mV; runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge until the next edge or end | 19 / 14; 0/135; 0/135 | 31 / 14; 0/135; 0/135 |
| 0 to 50 mA voltage shift, worst mV (row 7 misses) | 0.43 (0/135) | 0.49 (0/135) |
| 3.30 V dropout baselines outside 1.8 V +-1 % | 0/45 | 0/45 |
| enabled input current less load at 0 mA, max uA (points >= 30 uA) | 27.220 (0/135) | 27.117 (0/135) |
| enabled input current less load at 50 mA, max uA (points >= 30 uA) | 28.897 (0/135) | 28.740 (0/135) |
| V_IN current at EN = 0, max uA (points >= 3 uA) | 2.26 (0/135) | 2.37 (0/135) |
| enable edge: V_OUT peak V (min to max) | 1.883 to 1.977 | 1.946 to 2.071 |
| V_OUT 4 ms after enable (min to max) | 1.8623 to 1.9614 | 1.9252 to 2.0482 |

- pre, off: 714/6885 terminal pairs above 3.3 V. Worst xmen.gs = 3.630 V at tt-typ--40c-363.
- pre, edges: 1123/6885 terminal pairs above 3.3 V. Worst xamp.xmn3.gd = 3.664 V at sf-wcs--40c-363.
- new, off: 717/8910 terminal pairs above 3.3 V. Worst xmen.gs = 3.630 V at tt-typ--40c-363.
- new, edges: 1137/8910 terminal pairs above 3.3 V. Worst xamp.xmn3.gd = 3.645 V at sf-wcs-27c-363.

Side-effect checks on the staged new circuit (failures over the measured cases):
- Row 7: 0 failures.
- Row 8: 2 failures.
- Row 9: 0 failures.
- Row 10: 0 failures.
- Row 11: 0 failures.

Gate stress on devices added relative to the staged baseline:

| terminal pair | state | worst V | corner | points above 3.3 V |
|---|---|---:|---|---:|
| xamp.xmac.gb | edges | 0.888513 | ss-bcs--40c-363 | 0/135 |
| xamp.xmac.gb | off | 0.634825 | ss-bcs--40c-363 | 0/135 |
| xamp.xmac.gd | edges | 0.873151 | ss-bcs--40c-363 | 0/135 |
| xamp.xmac.gd | off | 0.00546348 | ff-wcs--40c-297 | 0/135 |
| xamp.xmac.gs | edges | 0.888513 | ss-bcs--40c-363 | 0/135 |
| xamp.xmac.gs | off | 0.634825 | ss-bcs--40c-363 | 0/135 |
| xamp.xmac2.gb | edges | 0.830795 | ss-bcs--40c-363 | 0/135 |
| xamp.xmac2.gb | off | 0.634826 | ss-bcs--40c-363 | 0/135 |
| xamp.xmac2.gd | edges | 1.41717 | fs-wcs--40c-297 | 0/135 |
| xamp.xmac2.gd | off | 0.634826 | ss-bcs--40c-363 | 0/135 |
| xamp.xmac2.gs | edges | 0.830795 | ss-bcs--40c-363 | 0/135 |
| xamp.xmac2.gs | off | 0.634826 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp1.gb | edges | 1.63252 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp1.gb | off | 1.35455 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp1.gd | edges | 0.801505 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp1.gd | off | 0.717343 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp1.gs | edges | 1.16629 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp1.gs | off | 0.719723 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp2.gb | edges | 1.63252 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp2.gb | off | 1.35455 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp2.gd | edges | 0.801505 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp2.gd | off | 0.717343 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp2.gs | edges | 0.985308 | ss-bcs--40c-363 | 0/135 |
| xamp.xmhp2.gs | off | 0.719723 | ss-bcs--40c-363 | 0/135 |
| xamp.xmrbd.gb | edges | 1.63252 | ss-bcs--40c-363 | 0/135 |
| xamp.xmrbd.gb | off | 1.35455 | ss-bcs--40c-363 | 0/135 |
| xamp.xmrbd.gd | edges | 0 | tt-wcs-27c-363 | 0/135 |
| xamp.xmrbd.gd | off | 0 | tt-wcs-27c-363 | 0/135 |
| xamp.xmrbd.gs | edges | 0.801505 | ss-bcs--40c-363 | 0/135 |
| xamp.xmrbd.gs | off | 0.717343 | ss-bcs--40c-363 | 0/135 |
