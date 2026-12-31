# Revised soft-start circuit (c2e8d56): settled mismatch, DC, PSRR, load step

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

[Table](gate_settled.csv). This covers the settled disabled state only, not
mismatch during transients.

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

**Changes:** one more joint-reference case misses the recovery limit on each
edge. The rising-edge worst peak grew by about 5 to 6 mV, 4.8 mV under the
limit. The falling-edge worst peak fell. The recovery misses exist without the
soft start too.

## Loop gain: full grid not run

The row 9 loop-gain grid was submitted to the fleet but got no capacity in the
time available, and was stopped. **No loop-gain result is claimed for the grid.**
One local operating point was run on each circuit: ss/wcs, 125 C, VIN 2.97 V,
no load, 4.7 uF, ESR 0, Cc nominal. Both cross 0 dB at 1.564 kHz with 11.64 deg
of phase margin (below the 45 deg target, unchanged).
Traces: [old](loopgain-old.dat.xz), [new](loopgain-new.dat.xz).

## Cold holds

The 100 s cold and room-temperature holds on this circuit are in
[gate_long.csv](../20261231-4f6aab8-first-start/gate_long.csv) (60/60).
