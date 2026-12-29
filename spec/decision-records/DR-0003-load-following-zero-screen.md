# DR-0003: A load-following compensation zero does not fix the six screening points

**Status:** proposed
**Class:** unclear (changes no spec row or bound, but supplies evidence on the
stability row for issue #1), so it needs both reviews
**Issue:** #4

All figures are **simulated**, schematic level, VIN 3.30 V, 1.2 V core.

## Context

The inherited core has too little phase margin at 0 mA and at 50 mA with a
small output capacitor. `sg13g2-ldo` DR-0015 proposed replacing the fixed
series resistor of the compensation (`XRz`, about 1.7 MOhm nominal) with one
that falls as the load rises, and defined six operating points. Issue #4 asked
for that to be built and screened.

## What was screened

Test-only copies of the core
([`zero_track.py`](../../sim/ldo-cmos5l-pvt-sweep/zero_track.py)); the
committed netlist is unchanged. An NMOS in triode sits across the resistor,
driven three ways: a replica of the load current into two stacked diodes
(`dio`), the same replica into a resistor on a diode (`res`), and the pass gate
directly (`eaout`, which moves the resistance the wrong way for an NMOS and is
kept as a control). Fixed resistance was taken at 1, 2, 4 and 8 times `XRz`;
the tracking device was tried across 1 and 8 times. Both compensation capacitor values (1x, 0.65x),
six points, loop gain by single and by two-injection, PSRR, and a separate
two-injection measurement of the loop inside the amplifier (outer loop opened
at AC).

Records: [first screen](../../sim/ldo-cmos5l-pvt-sweep/records/20261229-065355-9720173.zero.md),
[second screen](../../sim/ldo-cmos5l-pvt-sweep/records/20261229-065404-9720173.zero.md),
[transient check](../../sim/ldo-cmos5l-pvt-sweep/records/20261229-034636-99f206e.zero.transient.txt).

The two screen records re-score the raw archives of `20261229-034636-99f206e`
and `20261229-040048-99f206e` with no new simulation. The earlier `.md` and
`.csv` files are kept as evidence, but their verdicts and totals are
superseded: they scored interpolated margins over ambiguous readings, counted
points whose inner loop was uncertified, and did not require complete sweeps
or model hashes.

## Verdict rule

- PM and GM are the verdicts of DR-0014 (`ac_metrics.classify_margins_trace`)
  at 45 deg and 10 dB, over every crossing from 1 Hz to 10 GHz. An ambiguous
  reading (including a trace that does not end 10 dB under unity) or a margin
  with no crossing is **not a pass**.
- PSRR at 1 kHz above 50 dB.
- The inner loop must be stable.
- Both loops' two-injection results must be certified: they agree with the
  single injection to within 1 % at low frequency. The tolerance was not
  widened.

A point is **ruled out** by a failed bar or an unstable inner loop, a **pass**
only if everything above holds, and otherwise **inconclusive**.

The two-injection result is the one scored. No reading on a row with a stable
inner loop is a pass with one method and a fail with the other; some are a pass
with one and ambiguous with the other. The outer loop is uncertified at P3 and
P4 for `base`, `fix2`, `fix4` and `fix8`. The inner loop is uncertified on
every P3, P4 and P6 row of every candidate (1.04 % to 1.41 %), and on some P2
rows.

## Result

**No candidate has a certified pass at any of the six points, the unmodified
control included. So none passes all six, none goes to the full window, and
none is kept.** P1, P2 and P5 have no pass because of failed bars or unstable
inner loops. At P3, P4 and P6 no pass can be claimed because the inner loop is
uncertified.

Points of six that are not ruled out (inconclusive), 1x / 0.65x:

| candidate | inconclusive | ruled out |
|---|---|---|
| `base` (unmodified, the control) | 1 / 1 | 5 / 5 |
| `dio-l30-r1` | 3 / 3 | 3 / 3 |
| `dio-l20-r1` | 3 / 2 | 3 / 4 |
| `res-l30-r1` | 3 / 2 | 3 / 4 |

### Heavy load (P3, P4): promising, inconclusive

`dio-l30-r1`, two-injection, PM / GM, 1x then 0.65x:

| point | `base` | `dio-l30-r1` |
|---|---|---|
| P3 (50 mA, 0.33 uF, ESR 0) | -44.4 deg / -11.4 dB; -44.2 / -11.4 | 51.2 / 21.2; 45.9 (ambiguous) / 20.8 |
| P4 (50 mA, 0.33 uF, ESR 500 mOhm) | 2.6 / 1.3; 3.1 / 1.6 | 85.8 / 19.1; 82.0 / 19.4 |

The outer loop goes from failing to passing at P4 and at P3 with the 1x
capacitor. P3 at 0.65x is not a resolved pass: the samples either side of unity
give 44.8 and 46.4 deg, across the 45 deg bar, so the 45.9 deg interpolation
claims no headroom. The inner loop reads 47 to 49 deg, but its two-injection
disagreement is 1.04 % to 1.07 %, over the 1 % limit. These are therefore not
passes. The triode is about 310 kOhm at 50 mA and off at 1 mA. It adds 4.9 uA
at 50 mA (27.1 uA total at P3, limit 30 uA; other corners and supplies not
measured).

### Zero load (P1, P2, P5) cannot be fixed with series resistance

A larger maximum resistance raises the outer loop's phase margin and lowers
that of the loop inside the amplifier. At P1 and P5 the inner loop is unstable
at 4x while the outer loop is still 15 to 18 deg short of 45 deg. P2 does reach
45 deg: between 2x (34 deg, inner 24 deg) and 4x (60 deg, inner -10 deg) there
may be a narrow stable window, which was not measured. It would not help P1 or
P5.

| resistance | P1 outer / inner PM | P2 | P5 |
|---|---|---|---|
| 1x | 10 / 70 | 18 / 65 | 15 / 67 |
| 2x | 17 / 31 | 34 / 24 | 19 / 29 |
| 4x | 30 / **-5** | 60 / **-10** | 27 / **-3** |
| 8x | 55 / **-29** | 90 / **-29** | 43 / **-15** |

(1x capacitor, degrees.) Every inner-loop reading at P1 and P5 is certified;
some at P2 are not. The instability is real and not a bench reading: in a
closed-loop transient at P1, a 1 uA load kick on the 8x circuit leaves a
sustained 0.18 Vpp oscillation on the pass gate, while the same kick on the
unmodified core decays (0.14 mVpp after 2.5 ms). The oscillation is only about
10 uVpp at VOUT, so an output-only transient would not show it.

Without the inner-loop check, `fix8` and `res-l20-r8` at P1, and several
circuits at P2, would have passed all three outer bars (0.65x or 1x).

### PSRR

At P5 the unmodified core gives 49.1 dB at 1x and 55.9 dB at 0.65x. The
candidates with a stable inner loop do not change this materially. The
capacitor value is the lever, not the zero.

## Decision

1. Do not change the committed core.
2. Do not pursue series resistance in the `XCc` branch, fixed or
   load-following, as the zero-load fix: no value screened passes P1, P2 or P5
   with a stable inner loop, and the trend at P1 and P5 does not point to one.
   Zero-load phase margin needs a different lever.
3. A load-following zero in parallel with the unchanged `XRz` remains a lead
   for the heavy-load failure only, to be combined with whatever fixes zero
   load. It is not shown to fix it: that needs an inner-loop measurement that
   certifies at P3 and P4, and a resolved PM at P3 with 0.65x. It is not
   adopted.

## Evidence for issue #1

As written, "PM >= 45 deg over 0 to 50 mA, 0.33 to 4.7 uF" is not met by the
unmodified core or by any screened candidate at 0 mA. Meeting it needs either a
change beyond this compensation branch or a different window (a minimum load,
or a narrower capacitor range). This record chooses neither and relaxes no bar.

## Limits

- Six points and one supply. **Nothing between 1 mA and 50 mA was measured**,
  where the triode is partly on. `dio-l8-r8` fails at 1 mA (P6) by being partly
  on against the wrong maximum, so a heavy-load candidate needs a load sweep
  before any use.
- The capacitor was taken at 1x and 0.65x only; no candidate was kept, so no
  wider sweep was run.
- No mismatch, layout parasitics, startup, transient response or area figure.
  The sense device is 0.5 um wide against the 2800 um pass device; its matching
  is not credible without Monte Carlo.
- Why the inner bench disagrees by just over 1 % at P3, P4 and P6 was not
  investigated.
- The rows with a two-injection GM above about 180 dB come from crossings in
  numerical noise. All of them are on circuits with an unstable inner loop.
