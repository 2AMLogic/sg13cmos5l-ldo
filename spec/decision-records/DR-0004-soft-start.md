# DR-0004: Soft start by a second reference input, ramped from the present feedback voltage

**Status:** proposed
**Class:** process record (no spec row or bound is set or changed)
**Issue:** #5

## Context

The core has no soft start. On the unmodified 1.2 V core at tt / 27 C / 3.30 V,
1 mA, 1 uF the bench here gives a 2.062 V peak, 485 mA supply current and
3.296 V pass-device source-gate voltage (record
`sim/ldo-cmos5l-softstart/records/20261229-091333-884724a.probe.csv`).
`sg13g2-ldo` DR-0020 tested a reference ramp on the 0.90 V core and rejected
it: it dipped on re-enable, ramped too slowly and needed a second amplifier as
clamp.

## Candidate

Kept as a **test-only wrapper** (`sim/ldo-cmos5l-softstart/softstart_core.spice`).
It is not integrated into `design/`.

- One more PMOS in the amplifier, a copy of `XMinn` with its gate on a ramp
  node `SSR`. The lower of `VREF` and `SSR` steers the tail current.
- While `EN` is low a transmission gate holds `SSR` on `FB`, so a ramp starts
  from the present output.
- While `EN` is high a long PMOS mirroring `IBIAS` (nominally 20 nA) charges
  about 5 pF of MoM capacitor, up to `VIN`. The added input is then off.

## Options not taken

| Option | Why not |
|---|---|
| Minimum output capacitance or ESR only (DR-0020 candidate 1) | Does not stop the pass device being driven fully on, so the gate stress stays; the source's best network still failed 2 of 6 points |
| Reference ramp with a clamp amplifier (DR-0020 candidate 2 as run) | A second amplifier's static current; re-enable dip, because the ramp restarted from zero |
| Ramp from zero with no preload from `FB` | The pass device stays off until the ramp passes the charged output, which then decays: the dip the source measured |
| Current injection into `FB` (`gf180-ldo` DR-0023, DR-0026) | Any leftover injected current is an output error. That repo needed a cascode, then local feedback, to control it |
| Series switch that swaps the reference from `SSR` to `VREF` | Needs a comparator and has a hand-over step |
| Current limiter | Outside this issue |

## Consequences and open points

- No clamp: nothing drives the reference pin, and the ramp branch carries no
  current once `SSR` reaches `VIN`.
- The off switch leaks into `FB`; the DC record bounds the effect.
- At the disable edge `SSR` (at `VIN`) is dumped into `FB`. An off time much
  shorter than the few microseconds `SSR` needs to settle on `FB` starts the
  next ramp high.
- `XMen` and `XMbdis` still see `VIN - EN` = 3.63 V with `EN` low at 3.63 V.
  A soft start does not change that.
- The wrapper's added devices also see the full supply. At `VIN` = 3.63 V the
  inverter puts 3.63 V between gate and source of `XMssinvp` while disabled and
  of `XMssinvn` while enabled. By connectivity the switch NMOS `XMssswn` (gate
  on `RENB` = `VIN` while disabled) approaches the same as `FB` discharges.
  These exceed the 3.3 V figure used for the pass device; the bench does not
  measure or limit them.
- Integration needs schematic changes to the amplifier and the core, and then
  re-runs of loop gain and PSRR.

## Migrated files

From `2AMLogic/sg13g2-ldo` at `300cf6612be73f5ca95165cdaf3dfd8053eab4c3`:
`startup_eval.py` and `test_startup_eval.py` unchanged;
`tb_startup_cmos5l.spice.tmpl` as `testbench/startup.spice.tmpl`, with the
1.2 V reference, this repo's model and netlist includes, and a plain PWL for
`EN`. The source's campaign runner is not brought over; `run.py` uses
`sim/harness` for the PDK and submits `klt sim` deck lists.

## Results

**This candidate is not accepted.** It misses the start-up peak current clause
at point 1 (15.0 mA against 10.3 mA). The other six points, the quick
off-and-on case and the capacitor sweep have not run: the batch fleet had no
capacity. Details:
[status](../../sim/ldo-cmos5l-softstart/records/20261229-091333-884724a.status.md).

This record therefore chooses the topology to test, not a circuit to integrate.
