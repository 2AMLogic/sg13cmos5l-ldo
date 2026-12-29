# DR-0005: Soft start with a slow-start bias and an enable kick

**Status:** proposed
**Class:** process record (no spec row or bound is set or changed)
**Issue:** #5
**Supersedes:** the candidate of [DR-0004](DR-0004-soft-start.md), not its record

## Context

DR-0004's candidate (a second reference input, ramped from the present
feedback voltage) removes the overshoot and the gate stress but fails the
start-up peak current at point 1: 15.0 mA against 10.3 mA. On the bench the
cause is the wake-up of the core's amplifier, not the ramp's slope:

- While disabled, `XMen` holds `EAOUT` at `VIN`. At every enable the
  amplifier must bring it down by about 0.87 V before the pass device
  conducts.
- That descent is slow when the reference stands still (about 0.05 V/us at a
  6 mV error) and fast when the reference moves: the `Rz`-`Cc` zero feeds the
  reference's slope through, so a 4 mV/us ramp gives 0.15 V/us on a cold
  amplifier and 0.4 V/us on a re-enable, and a 56 mV step over the enable
  edge drives `EAOUT` from `VIN` to 0.2 V in 0.3 us (209 mA).
- With a ramp from the first moment, the reference runs 36 mV ahead of the
  feedback by the time the output moves. The loop then over-corrects and the
  pass device takes 7.6 mA more than the ramp needs.

A ramp that is ten times slower cuts the excess to 1.3 mA, so the excess
follows the slope, but a uniform slow ramp cannot meet the 150 to 600 us
ramp clause.

## Candidate

Kept as a **test-only wrapper** (`sim/ldo-cmos5l-softstart/softstart2_core.spice`),
next to DR-0004's. `design/` is not changed. It is DR-0004's wrapper with its
soft-start cell changed in two places:

- **Slow-start bias.** The charging mirror `XMssi` keeps its size, but its
  gate is on `SSRBIAS`, tied to `IBIAS` through `XRsb` (4.5 Mohm as modelled)
  with `XCsb` (1 pF) to `VIN`. At an enable `SSRBIAS` falls from `VIN` with a
  4.5 us time constant, so the charging current starts after the threshold
  delay of `XMssi` (about 10 us) and reaches its full value about 15 us later.
  During the delay the amplifier completes its own descent with no error, and
  the reference then never runs more than about 10 mV ahead.
- **Enable kick.** `XCk` (about 17 fF as modelled) from `EN` to `SSR` lifts
  the reference by about 15 mV over the enable edge. Without it a re-enable
  onto a charged output takes 11 us to turn the pass device on, and a 1 mA
  load on 1 uF discharges the output by 3.3 mV (clause: 1 mV). With it the
  output turns within 2 us. The kick is a capacitive divider, so its size
  does not depend on a resistor or capacitor corner.

## Options not taken (all on the bench at point 1, DR-0004's wrapper otherwise unchanged)

| Option | Result | Why not |
|---|---|---|
| 10 pF on `IBIAS` (slow bias) | 14.5 mA | Barely helps: the amplifier wakes a little later, the ramp does not wait |
| PMOS pull-up on `EAOUT`, gate on `SSR` | 36.7 mA | Holds the output up, so more error accumulates before the output moves |
| Ramp capacitor x 2 (Tramp 560 us) | 8.2 mA against 6.3 mA | The excess falls with the slope, but the bound falls faster |
| Charging current x 0.1 (Tramp 2.8 ms) | 2.9 mA against 3.0 mA | Excess 1.3 mA, but far outside the ramp clause |
| Charging current x 10 | 150 mA | The slope feeds straight through |
| Slow-start bias with 0.25 to 1 Mohm | 12 to 13 mA | The resistor loads `IBIAS` while it charges (0.9 to 3.5 uA), so the amplifier wakes slowly and the error builds |
| Slow-start bias coupled through 10 pF, no delay | 12 to 13 mA | Without the delay the ramp runs during the descent |
| Slow-start bias alone (5 Mohm, 1 pF) | 7.2 mA start and re-enable | Passes the current clauses; re-enable drop 3.3 mV at 1 mA, fails |
| Kick 0.025 to 0.04 pF | 17 to 295 mA | The descent overshoots the equilibrium; at ss / -40 C 0.025 pF already gives 20 mA |
| Options rejected in DR-0004 | - | Unchanged |

## Consequences and open points

- **The kick has a narrow window.** At point 1 the re-enable drop is 0.89 mV
  with 0.02 pF and the clause is 1 mV; at ss / -40 C the re-enable peak is
  7.7 mA with 0.02 pF and 20.5 mA with 0.025 pF. The amplifier's response to
  the kick scales with its transconductance and with `Rz`, so a resistor
  corner can move it by about 20 %. This candidate is a bench result, not a
  circuit to integrate; an integrated design would need a kick that is
  closed-loop (for example a reference step that the loop itself removes).
- The threshold delay of `XMssi` is part of the design: at a corner where its
  threshold exceeds the `IBIAS` swing the ramp current falls exponentially.
  The DR-0004 wrapper has the same dependence.
- The enable edge's own coupling (about 5 mV) adds to the kick.
- `XMen`, `XMbdis` and the wrapper's inverter and switch devices see the full
  supply between gate and source, as in DR-0004. The bench does not measure
  or limit them.
- At 50 mA and 0.33 uF with ESR 0 the PR #13 loop gain of the unmodified core
  has negative margin (phase margin -18 deg). That bench loads the output with
  an ideal DC current sink; the start-up bench uses a 36 ohm resistor. The
  figure is a reason to investigate the core there. It does not show that every
  soft start fails that point.
- DR-0004's candidate has one loop-gain miss that the control does not, outside
  the 270 rows paired in its own record: at sf / typ / 125 C, 3.30 V, 50 mA,
  1 uF, ESR 0 the gain margin is 9.991 dB with it and 10.032 dB without
  (`20261229-091333-884724a.lg.csv` against the PR #13 record
  `20261229-114230-c941be7.loopgain.csv`; limit 10 dB).

## Results

Simulated on the batch fleet (ngspice 47, job `klt-sim-42133dfba506`, 28 decks,
every one reduced with its receipt): record
`sim/ldo-cmos5l-softstart/records/20261229-143400-cda9a4d.summary.md`; status
and the local probes that preceded it:
`sim/ldo-cmos5l-softstart/records/20261229-141500-cda9a4d.status.md`.

- **Six of the seven points pass with the limits unchanged.** Start and
  re-enable peak supply current 7.1 to 7.7 mA at the 1 mA points, against
  bounds of 10.2 to 10.8 mA (candidate 1: 13.5 to 15.2 mA; control, EN off
  2 ms: 485.5 to 680.8 mA at start and 470.6 to 660.2 mA at re-enable);
  pass-device Vsg at most 1.00 V there and 1.52 V at 50 mA / 4.7 uF
  (control at the 1 mA points 3.30 to 3.63 V, the supply); Tramp 262 to 284 us; re-enable drop 0.29 to 0.89 mV
  against 1 mV.
- **Point 6** (tt, 27 C, 3.63 V, 50 mA, 0.33 uF, ESR 0) **fails**: 148 mA,
  peak 1.848 V, 76 mV excursion, ringing at 1 MHz. The seven-point gate does
  not pass, so `grid` and `ext` were not submitted. The PR #13 loop gain of the
  unmodified core at the same corner, supply, load and capacitor is negative
  (phase margin -18 deg, gain margin -3.4 dB), with a current-sink load instead
  of this bench's resistor. An unfiled local probe of candidate 1 rang the same
  way (148.1 mA, 1.848 V).
- **Quick off-and-on: 6 of 7.** At 1 mA / 1 uF the re-enable peaks at 3.6 to
  3.9 mA with the output at 1.795 V on the edge; at 50 mA / 4.7 uF / 0.5 ohm
  62 mA against 101 mA and the output is back 28 us after the edge. At point 6
  the quick re-enable peaks at 444 mA with Vsg 3.61 V. Candidate 1 was not run
  in this case, so the kick's share of that peak is not known.
- **Ramp-capacitor sweep: 9 of 14.** At x 0.8 the ss / -40 C re-enable peaks at
  13.6 mA against 12.9 mA; at x 1.2 the tt and ff / 27 C re-enables drop 1.06
  and 1.32 mV against 1 mV. The kick is sized for one ramp capacitor value,
  which is the open point above.
- **Loop gain (`lg2`):** 810 conditions paired with the control rows of PR #13
  (VIN 3.30 V). Misses are 445 with and 445 without; candidate 2 adds none and
  removes none. Phase margin changes by -0.586 to +6.948 deg, gain margin by
  -0.147 to +0.549 dB. Record `20261229-163310-b4d4942`.
- **Matched controls** (record `20261229-163300-b4d4942`, 28 decks): the control
  passes 0 of 7 in each profile. With EN off 2 ms the output is at 0.591 V on the
  second edge at the 1 mA points. With EN off 5 us it is still at 1.795 V there,
  and the control's 1 mA re-enable is mild (peak 1.6 to 1.8 mA against 3.6 to
  3.9 mA with candidate 2); those points fail on the first start. At point 6 the
  quick re-enable fails without a soft start too: 515.7 mA, 929 mV drop, Vsg
  4.06 V (candidate 2: 443.9 mA, 582 mV, 3.61 V).
- **Settled current and output (`dc2`):** **not available.** No attempt ended with a
  certified report: the fleet refused launches (`batch_no_capacity`), see
  `sim/ldo-cmos5l-softstart/records/20261229-193700-b4d4942.status.md`. The
  < 30 uA and <= 1 mV limits are not judged for candidate 2, and DR-0004's
  figures do not carry over.

This record therefore states a bench result and its mechanism, not a circuit
to integrate.
