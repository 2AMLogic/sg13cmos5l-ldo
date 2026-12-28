# sg13cmos5l-ldo

A low-dropout voltage regulator on the [IHP SG13CMOS5L](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/dev/ihp-sg13cmos5l) open PDK,
designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools) and the open-source
flow — xschem + ngspice, with layout, DRC, and LVS through klayout-tools.

It takes a 3.3 V supply and holds a steady 1.8 V output for loads up to
50 mA, using an on-chip pass transistor and an amplifier that corrects the
output against a voltage reference.

## Status

```
Area (measured, post-layout): not yet measured
Design stage: spec
```

<!-- The two fields above are correct as they stand for a repo where nothing is
     built yet, so there is nothing to fill in here — only to keep current. They
     are a fixed-location summary a chip-level integrator reads without parsing
     the prose below, so the keys, their spelling, and their order do not change.

     Area (measured, post-layout): the as-built area of a DRC-clean,
     LVS-matched layout, as a number with units (e.g. 1.059 mm²), taken from
     this repo's own committed measurement. Never a target, a plan, or an
     estimate — the ratified bound is the AREA row of the target-specification
     table below. Until a layout exists, the literal "not yet measured".

     Design stage: exactly one token, from this ladder, in order —
     spec | schematic-sim | layout-DRC-LVS-clean | extracted-verified | silicon
     — describing what this repo has produced and recorded evidence for, never
     what it is aiming at. One token; not a range, not a hedge, not prose. -->

**Just opened, specification phase.** Nothing is designed yet, nothing has been
taped out, and nothing has been measured.

This is a port. The starting circuit is the SG13CMOS5L branch that
[sg13g2-ldo](https://github.com/2AMLogic/sg13g2-ldo) already carries: a
transistor-level core, simulation records and a layout. None of it has been
copied here yet, and none of its results count as results of this repo.

Not here, and what each item waits on:

- **No schematic, testbench or layout.** The first schematic waits on the
  simulation setup (issue #2) and on the reference change (issue #3).
- **No current limiter.** `sg13g2-ldo` has a standalone limiter cell checked at
  one operating point only. Integrating it is parked there
  ([sg13g2-ldo#190](https://github.com/2AMLogic/sg13g2-ldo/issues/190)), so it
  is not planned here until that is settled.
- **No voltage reference of its own.** The reference is
  [sg13cmos5l-bandgap](https://github.com/2AMLogic/sg13cmos5l-bandgap), used by
  pinned reference. That block is not finished: its supply rejection misses its
  own target and it has no trim.
- **No bias current source.** The inherited core needs an external 2 µA sink.
  No block here or in the bandgap provides one.
- **No capacitor-less version, no adjustable output, no 5 V input.**

## Built agent-native

Every specification, decision record, testbench, and line of documentation in
this repo is produced by AI agents working from a ratified spec and an
append-only evidence trail — not human-authored work that agents merely
assisted with. Verification is the product: every claim traces to a recorded
result. Where the agents hit friction with the open-source tooling — most often
[klayout-tools](https://github.com/2AMLogic/klayout-tools) — that friction gets
filed as a public issue against the tool itself, so the fix benefits everyone
using IHP SG13CMOS5L, not just this repo.

## Target specification (DRAFT — engineering to ratify, see issue #1)

| Parameter | Target | Stretch | Source, and what must be re-derived |
|---|---|---|---|
| Input | 3.3 V ±10 % (2.97–3.63 V) | — | [sg13g2-ldo], [gf180-ldo]. 3.3 V (HV) devices only. The process rates HV gate-source voltage at 3.3 V, so 3.63 V needs a decision |
| Output | 1.8 V ±2 %, fixed, regulator only (ideal reference) | — | [sg13g2-ldo]. Statistical row; needs Monte Carlo on this core |
| Output with the real reference | OPEN | — | The bandgap's simulated untrimmed spread is ±5.59 % (3σ), wider than ±2 % by itself |
| Reference input | 1.2 V nominal, from sg13cmos5l-bandgap | — | [bandgap]: 1.197 V simulated, typical, 27 °C, 3.30 V. The inherited core assumes 0.90 V and must be changed |
| Load | 0–50 mA, no external preload assumed | 100 mA | [sg13g2-ldo], [gf180-ldo] |
| Dropout at 50 mA | < 300 mV, worst corner | < 200 mV | [sg13g2-ldo] ratified the target. Re-measure on this core |
| Line regulation | < 5 mV/V over the input range, at 1 mA and 50 mA | — | [gf180-ldo] |
| Load regulation, 0–50 mA | < 1 %, inside the output window | — | [sg13g2-ldo], [gf180-ldo] |
| Load transient, 1 ↔ 50 mA, 1 µs edges | ≤ 150 mV peak; back within ±1 % in ≤ 20 µs | ≤ 100 mV peak | [gf180-ldo]. No SG13CMOS5L evidence exists |
| Supply rejection (PSRR) | > 50 dB at 1 kHz; > 20 dB at 100 kHz | > 60 dB at 1 kHz | [sg13g2-ldo], [gf180-ldo]. Regulator only; the reference's own rejection adds to it |
| Quiescent current, excluding load | < 30 µA at no load and at 50 mA | < 10 µA | [sg13g2-ldo], [gf180-ldo]. Excludes the bandgap (41.0 µA simulated worst case) and the bias source |
| Shutdown current | < 3 µA | — | [gf180-ldo]. Leakage must be re-derived here |
| Current limit | 65–80 mA; survives a shorted output | — | [sg13g2-ldo] target, not met anywhere yet. [gf180-ldo] had to widen its window to 62–95 mA for resistor spread |
| Startup | monotonic; inside ±2 % within 3 ms of enable; overshoot ≤ 2 % | — | [sg13g2-ldo]; the overshoot clause is from [gf180-ldo]. The inherited core fails this at 135 of 135 points |
| Stability | phase margin ≥ 45°, gain margin ≥ 10 dB over 0–50 mA, 0.33–4.7 µF effective, ESR 0–500 mΩ | — | [sg13g2-ldo]. The inherited core fails at 0 mA and at heavy load with small capacitors. Review must decide whether the window stands |
| Area | < 0.1 mm², pass device included, pads excluded | — | [gf180-ldo]. For scale, the sg13g2-ldo SG13CMOS5L layout is 212.98 × 281.18 µm, without a limiter or soft start |
| Signoff | DRC and LVS clean; all rows re-checked on the extracted netlist | — | Practice of the sibling blocks |

Temperature is −40 to 125 °C on every row. Grids cover the five MOS corners and
the three resistor corners. The compensation capacitor has no corner models on
this process, so every row that depends on it needs a stated capacitance sweep.

[sg13g2-ldo]: https://github.com/2AMLogic/sg13g2-ldo#target-specification-1-of-10-rows-ratified-9-open
[gf180-ldo]: https://github.com/2AMLogic/gf180-ldo#target-specification-ratified-2026-07-31
[bandgap]: https://github.com/2AMLogic/sg13cmos5l-bandgap

Issue #1 takes this target spec through review. A separate EE reviewer and a
separate market reviewer, neither the author of the PR or of the design, read centrally pinned
instructions and record their reviews against the PR's current head; the
operator then ratifies, and the `2am/ratification` status turns green. The
review instructions are not stored in this repo, and a new push to the PR
starts the reviews over.

## Repo layout

```
design/        schematics (xschem)
layout/        physical verification (DRC/LVS) + its tooling; artifact locations set by the adopted flow
measurements/  silicon characterization (empty until tape-out)
sim/           analog testbenches + PVT corner results
spec/          ratified spec + decision records
```

## License

Apache License 2.0 — see [LICENSE](LICENSE).
