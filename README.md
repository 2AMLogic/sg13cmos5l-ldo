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
     estimate — the area bound is the Area row of spec/target-spec.md. Until a
     layout exists, the literal "not yet measured".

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

## Target specification (partially ratified: rows 3 and 5)

The target table is in [`spec/target-spec.md`](spec/target-spec.md), and only
there. Each row has a source, a test condition, a type and a status. The reasons
are in [`DR-0002`](spec/decision-records/DR-0002-target-spec.md), which ratifies
the targets of rows 3 and 5 only, effective when merged after the reviews below.
Every other row is open. No row has compliance evidence in this repo.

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
