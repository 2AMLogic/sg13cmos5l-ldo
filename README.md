# sg13cmos5l-ldo

A low-dropout voltage regulator on the [IHP SG13CMOS5L](https://github.com/IHP-GmbH/IHP-Open-PDK/tree/dev/ihp-sg13cmos5l) open PDK,
designed by AI agents driving
[klayout-tools](https://github.com/2AMLogic/klayout-tools) and the open-source
flow — xschem + ngspice, with layout, DRC, and LVS through klayout-tools.

The design target is a 1.8 V output from a 3.3 V supply at loads up to
50 mA. An on-chip pass transistor and an error amplifier regulate the output
against an external 1.2 V reference.

## Status

```
Area (measured, post-layout): not yet measured
Design stage: schematic-sim
```

<!-- These two fields are a fixed-location summary for chip-level integrators.
     Keep the keys, their spelling and their order.

     Area (measured, post-layout): the as-built area of a DRC-clean,
     LVS-matched layout, as a number with units (e.g. 1.059 mm²), taken from
     this repo's own committed measurement. Never a target, a plan, or an
     estimate — the area bound is the Area row of spec/target-spec.md. Until a
     layout exists, the literal "not yet measured".

     Design stage: exactly one token, from this ladder, in order —
     spec | schematic-sim | layout-DRC-LVS-clean | extracted-verified | silicon
     — describing what this repo has produced and recorded evidence for, never
     what it is aiming at. One token; not a range, not a hedge, not prose. -->

The [schematic](design/sg13cmos5l/) uses the SG13CMOS5L core migrated from
[sg13g2-ldo](https://github.com/2AMLogic/sg13g2-ldo) with its divider redrawn
for 1.2 V. The [corner simulations](sim/ldo-cmos5l-pvt-sweep/records/20261229-114230-c941be7.notes.md)
show stability failures at both load endpoints. Physical verification is pending.

### Integration limits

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

## Target specification

The target table is in [`spec/target-spec.md`](spec/target-spec.md), and only
there. Each row has a source, a test condition, a type and a status. The reasons
are in [`DR-0002`](spec/decision-records/DR-0002-target-spec.md). The record
ratifies only row 3, the nominal reference input, effective on merge after
the reviews below. Dropout and every other performance target remain open.

A separate EE reviewer and a separate market reviewer, neither the author of the
PR or of the design, read centrally pinned instructions and record their reviews
against the PR's current head. The operator then ratifies, and the
`2am/ratification` status turns green. The review instructions are not stored in
this repo, and a new push to the PR starts the reviews over.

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
