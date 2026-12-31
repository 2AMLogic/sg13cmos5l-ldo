# Revised soft-start circuit (c2e8d56): settled mismatch and comparison sweeps

**Simulated**, schematic level. This adds to
[20261231-4f6aab8-first-start](../20261231-4f6aab8-first-start/README.md), which
recorded the mismatch sweep as unfinished. "Old" is the core at `cd33fee`
(main, without the soft start); "new" is the core at `c2e8d56`.

## Settled gate stress with mismatch, VIN 3.63 V, EN low

Fleet job `klt-sim-fe764203c671`: 45000/45000 draws within 3.3 V
(45 corners x 500 draws, ideal and bandgap references).

| Device | Worst (V) |
|---|---:|
| Mssreset, Mssxhold | 2.9082 |
| Msscas | 2.8066 |
| Msscharge | 1.8048 |
| Mssclamp | 1.3751 |
| Mssd | 0.6435 |
| Mssin | 0.5122 |

[Original fleet table](gate_settled.csv) covers mismatch in the settled
disabled state.

An independent replay with ngspice 47 and the pinned PDK passed all 45,000
reference-specific draws with the corrected reducer. The original fleet draw
files were unavailable on the replay host. The three ss/−40 °C resistor
corners used ten batches of 50 draws each with distinct seeds, replacing
their slower single-process runs. All other cases used the staged seeds.
The effective solver settings were checked for every accepted batch.

The replay maximum was 2.90823 V on Mssreset and Mssxhold against the 3.3 V
limit. Msscharge's standard deviation ranged from 2.54 to 9.25 mV across the
corner and reference groups. Every verdict agrees with the fleet table. The
largest per-group change in maximum stress was on the bandgap-fed Msscas at
ss/typ/−40 °C, from 2.76124 V in the fleet results to 2.27811 V in the replay.
[Replay table](gate_settled-replay.csv) · [Raw draws and provenance](gate_settled-replay.raw.tar.xz)

## DC grid, 405 points

[New](../20261231-c2e8d56-revised.dc.csv), [old](base.dc.csv), same benches.
Ideal-reference VOUT 1.7996 to 1.8003 V, joint 1.782 to 1.7979 V, no point
outside 1.764..1.836 V. VOUT moved by at most 0.56 mV. Regulator current rose
by at most 0.1 uA, to 25.4 uA maximum (limit 30).

## PSRR

[New joint bench](../20261231-c2e8d56-revised.psrr.csv) against the
[pre-change one](../20261231-130104-41c344c-psrr.psrr.csv), 7290 readings:
largest change 0.26 dB. Ideal reference: no miss at 1 kHz or 100 kHz.
Bandgap-fed: 16 of 810 no-load points at or below 50 dB at 1 kHz (worst 48.3 dB).

## Load step, 1 to 50 mA, 270 cases

[New](../20261231-c2e8d56-revised.loadstep.csv), [old](base.loadstep.csv).

| Edge, reference | Worst peak old / new (mV) | Over 150 mV old / new | Over 20 us or never old / new |
|---|---|---|---|
| up, joint | 140.5 / 145.2 | 0 / 0 | 27 / 28 |
| up, ideal | 132.1 / 138.4 | 0 / 0 | 26 / 26 |
| down, joint | 147.3 / 113.1 | 0 / 0 | 4 / 5 |
| down, ideal | 166.6 / 106.8 | 1 / 0 | 2 / 2 |

At the archived 100 ns timestep, the additional joint-reference rising-edge
miss is ff/wcs, 125 °C, 3.30 V, 0.33 µF, and 0 Ω ESR. The old core recovered
in 2.25 µs and the new core failed to recover within the 200 µs hold. With
both the printed and maximum timestep reduced to 50 ns and then 25 ns, both
cores missed recovery. The apparent extra rising-edge miss depends on the
timestep at this operating point.
[Timestep replay](loadstep-sensitivity.csv)

The replay used ngspice 47 and the pinned PDK with the same joint-bench
`ls-ff-wcs-125c-c0.33u-e0` deck and load-step reducer. The timestep and core
netlist are the only deck changes. An empty recovery field means the reducer
found no recovery within the hold.

Falling-edge recovery crossings at the archived 100 ns timestep all occur at
0.33 µF and 0 Ω ESR. The limit is 20 µs.

| Reference | MOS / resistor | Temperature (°C) | Old (µs) | New (µs) |
|---|---|---:|---:|---:|
| Joint | tt / wcs | −40 | 34.90 | 9.43 |
| Joint | ff / wcs | −40 | 31.88 | 5.87 |
| Joint | ff / wcs | 27 | 5.07 | 20.43 |
| Joint | sf / wcs | −40 | 17.05 | 27.74 |
| Joint | fs / typ | −40 | 0.73 | 20.64 |
| Ideal | tt / wcs | −40 | 7.70 | 25.63 |
| Ideal | ff / wcs | −40 | 0.28 | 29.27 |
| Ideal | sf / typ | −40 | 22.50 | 14.65 |
| Ideal | sf / wcs | −40 | 41.05 | 0.54 |

## Matched return ratio, 7,290 points

Replayed the full row 9 grid with ngspice 47, the pinned PDK and the ideal
reference. The repository's row 9 deck generator and `matched_return_row`
reducer retain the 45° phase-margin target, 10 dB gain-margin target and
the sweep-ceiling rules. All 7,290 revised points have a matching
[pre-change row](../../../ldo-cmos5l-softstart/records/20261231-125951-41c344c.row9.csv)
at the same compensation width, MOS and resistor corners, temperature,
supply, load, output capacitance and ESR.
[Revised per-point results](loopgain.csv) · [Raw logs, traces and provenance](loopgain.raw.tar.xz)

| Compensation width | Points | Pass | Fail | Unresolved |
|---|---:|---:|---:|---:|
| 0.8× | 2,430 | 1,051 | 1,349 | 30 |
| 1.0× | 2,430 | 1,052 | 1,340 | 38 |
| 1.2× | 2,430 | 1,085 | 1,320 | 25 |

All 3,173 previously passing points still pass, all 4,009 previous failures
still fail, and 15 previously unresolved points now pass, five at each
width. The remaining 93 points are unresolved.

## Cold holds

The 100 s cold and room-temperature holds on this circuit are in
[gate_long.csv](../20261231-4f6aab8-first-start/gate_long.csv) (60/60).
