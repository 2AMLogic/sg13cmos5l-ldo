# Row 14 side-effect screen, record 20261231-doctor38-local-feedback

Simulated. 45 PVT/supply corners per core at V_IN = 3.63 V. Both ESR cases at each corner.

| quantity | pre | new |
|---|---|---|
| PSRR 1 kHz, 0 mA: worst dB (points <= 50) | 53.7 (0/270) | 54.3 (0/270) |
| PSRR 100 kHz, 0 mA: worst dB (points <= 20) | 61.7 (0/270) | 79.4 (0/270) |
| PSRR 1 kHz, 1 mA: worst dB (points <= 50) | 58.0 (0/270) | 54.1 (0/270) |
| PSRR 100 kHz, 1 mA: worst dB (points <= 20) | 28.3 (0/270) | 40.8 (0/270) |
| PSRR 1 kHz, 50 mA: worst dB (points <= 50) | 58.0 (0/270) | 54.2 (0/270) |
| PSRR 100 kHz, 50 mA: worst dB (points <= 20) | 27.9 (0/270) | 27.5 (0/270) |
| step 0.33 uF 0 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % at 120/321 us | 33 / 138; 20/45 | 208 / 121; 45/45 |
| step 0.33 uF 0.5 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % at 120/321 us | 30 / 26; 0/45 | 201 / 117; 45/45 |
| step 1 uF 0 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % at 120/321 us | 30 / 24; 0/45 | 169 / 87; 45/45 |
| step 1 uF 0.5 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % at 120/321 us | 25 / 21; 0/45 | 160 / 81; 45/45 |
| step 4.7 uF 0 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % at 120/321 us | 23 / 17; 0/45 | 113 / 43; 45/45 |
| step 4.7 uF 0.5 ohm: worst droop / overshoot mV; runs outside 1.8 V +-1 % at 120/321 us | 19 / 13; 0/45 | 103 / 36; 45/45 |
| V_IN current at EN = 0, max uA | 2.26 | 8.81 |
| enable edge: V_OUT peak V (min to max) | 2.028 to 2.259 | 1.802 to 1.950 |
| V_OUT 4 ms after enable (min to max) | 1.9976 to 2.2415 | 1.8013 to 1.9195 |

- pre, off: 714/1890 terminal pairs above 3.3 V. Worst xmen.gs = 3.630 V at tt-typ--40c-363.
- pre, edges: 894/1890 terminal pairs above 3.3 V. Worst xamp.xmn3.gd = 3.664 V at sf-wcs--40c-363.
- new, off: 714/2025 terminal pairs above 3.3 V. Worst xmen.gs = 3.630 V at tt-typ--40c-363.
- new, edges: 804/2025 terminal pairs above 3.3 V. Worst xamp.xmpd.gs = 3.634 V at fs-typ-27c-363.
