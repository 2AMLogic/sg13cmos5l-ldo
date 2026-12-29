# DR-0002: Target specification

- **Status**: proposed
- **Date**: 2026-12-28
- **Issue**: #1
- **Classification**: changes spec rows and bounds, so it needs an EE review and
  a market review.
- **Table**: [`../target-spec.md`](../target-spec.md)

## Decision

1. The table moves from `README.md` to `spec/target-spec.md`. `README.md` links
   to it, so there is one copy.
2. **Proposed for ratification: rows 3 (reference input) and 5 (dropout, target
   only).** All other rows stay open, each with its missing evidence named in
   the table file.
3. A row is proposed only if it is a fixed interface value, or a sibling ratified
   the same target with simulated evidence on the same PDK devices. Ratifying a
   target claims no compliance.
4. Every stretch value is carried over, unratified, and is not a pass gate.

## Changes from the draft table

No draft row is removed. No bound is loosened.

| Draft item | Change |
|---|---|
| Output | Split into 2a (regulator only) and 2b (with the real reference) |
| Input | Keeps "3.3 V (HV) devices only" (MOSFETs); adds the gate-stress limit (see below) |
| Dropout | Adds a measurement definition |
| Load regulation, Line regulation | State the V_IN points and loads |
| Load transient | States C_eff and ESR |
| PSRR | States load, C_eff and ESR: the stability window, at 0, 1 and 50 mA. This asks more than one operating point |
| Quiescent current | Says the 2 µA bias sink is counted |
| Shutdown current, Current limit, Startup | State test conditions |
| Temperature and corner paragraph | Moved to "Conditions that apply to every row" |

## Output: two rows

Row 2a is the regulator alone with an ideal 1.200 V source. It is what this
block can be designed and graded against.

Row 2b is what a user sees. The divider gain is 1.5, so the output carries the
reference's relative error one for one. The bandgap's untrimmed spread is
±5.59 % (3σ), and its simulated mean, 1.19485 V, is 0.43 % low. A ±2 % claim on
2b is not supportable without a trimmed reference, so no number is set. A later
record sets one. This record does not widen 2a to make room for the reference.

Row 9 is also regulator only. The reference's DC supply rejection (55.2 dB worst
corner, [BG]) reaches the output through the same gain of 1.5 (−3.5 dB). A system
PSRR row would need both.

## Stability: keep the full window

Row 14 keeps load 0–50 mA, C_eff 0.33–4.7 µF and ESR 0–500 mΩ. The reasons are
about use:

- **0 mA**: a load that sleeps draws almost nothing. The block assumes no
  external preload, and a user should not have to add one.
- **0.33 µF effective**: a small ceramic capacitor loses much of its nominal
  value to tolerance and DC bias.
- **0 mΩ**: ceramic capacitors have very low ESR. A minimum-ESR rule would force
  a series resistor or a particular capacitor type.
- **4.7 µF, 500 mΩ**: these cover a larger or older capacitor on the same rail.

[GF] narrowed its row to 0.1–50 mA, 1 µF nominal and at least 200 mΩ, after
results on its own circuit and process. That is not a user requirement and is
not adopted here. The inherited core's misses are not a reason to narrow or to
keep this window. A later narrowing needs a record that gives a use-based reason
and states what the user must then provide.

The margins are read worst case over every crossing:

- An observed crossing that misses its bound is a fail.
- A pass also needs evidence that no further crossing lies above the sweep. The
  sibling's proposed rule (its DR-0014, applied in [G2-CH]) asks for loop gain
  at or below −10 dB at the ceiling and not rising over the last decade.
- Without that evidence the result is unresolved, not a pass, even when every
  observed crossing clears its bound.
- A sweep with no −180° crossing does not by itself give a gain margin. It is
  recorded as unmeasured unless the ceiling is bounded as above.

## Short survival

Row 12 has two clauses. A forced-output sweep can establish the current window,
but not survival. At the 80 mA ceiling and V_IN = 3.63 V, a short to ground
dissipates about 290 mW for as long as it lasts. Closing the survival clause
needs:

- **Thermal**: either integration conditions (thermal resistance and maximum
  ambient temperature) that keep the junction at or below 125 °C during a
  continuous short, or a protection circuit, with its bench, that limits the
  temperature. [GF] delegates thermal resistance and sustained-short
  survivability to its package and integration spec.
- **Safe operating area**: foundry or PDK data showing that the pass device and
  its metal tolerate that voltage, current and temperature continuously. The
  short puts 3.63 V from source to drain.

Neither is held here, so row 12 stays open.

## Current: what is counted

- Row 10 counts everything the regulator takes from V_IN except the load.
- **The 2 µA bias sink is counted.** It flows from V_IN through the core's bias
  diode. The inherited 21.7–24.7 µA already includes it.
- **The reference is not counted** (41.085 µA simulated worst case, [BG]). It is
  a separate block with its own row.
- No block provides the 2 µA sink yet. Current spent generating it is not
  counted. If a generator is added inside this block, its current counts.
- For scale, regulator plus reference is about 66 µA at no load (41.085 + 24.7).
  This adds two simulated worst cases at different corners and is not a row.

Row 11 counts the same way. The sink alone takes 2 µA of the 3 µA.

## Gate rating: 3.3 V against a 3.63 V supply

**Finding.** [PDK] §2.1.4 and §2.1.5 give `VGS ≤ 3.3 V (Maximum) @ 27 °C`, for
L ≥ 0.6 µm (HV NMOS) and L ≥ 0.5 µm (HV PMOS). They state no allowance for
duration and no limit at 125 °C. The supply reaches 3.63 V, 10 % above.

The inherited core exceeds the limit in ordinary states, not only in a fault
[G2-SU], [G2]:

- disabled (EN = 0), the disable device has V_SG = V_IN;
- in startup, the pass device reaches V_SG = 3.628 V;
- any rail-to-rail gate on V_IN, including the EN inverter, sees V_IN;
- an output short with the gate driven fully on puts V_IN across the pass gate.

**Decision.** Keep the 2.97–3.63 V input range. Treat 3.3 V as a hard limit on
every HV device in every state, at every supply in that range. Gate-to-source is
the published rating. This record applies the same limit to gate-to-drain and
gate-to-body, which stress the same oxide. No overshoot waiver is granted.

**Consequences.** Row 1 stays open. The inherited core does not meet it, and
meeting it needs circuit work (gate clamps, or a different disable scheme) that
may cost area and current. The core migration (#3) did not include it. That work
belongs with soft start (#5) or a follow-up issue. New HV NMOS devices use L ≥ 0.6 µm.

**Rejected.**

- *Limit V_IN to 3.3 V*: the block could not sit on a 3.3 V ±10 % rail.
- *Waive the rating for 10 % overstress*: the PDK refers to a qualification
  report for lifetime data, and this record has not seen it.

A later record may adopt a higher limit if foundry reliability data supports it,
naming the duration and temperature it covers.

## Dropout

Row 5 takes the target that [G2-7] ratified, and the definition from [G2-12]:
loss of 1 % of the regulated output, measured as V_IN − V_OUT. The evidence is
258 mV (upper bound, 45/45 corners) against 300 mV [G2-DO].

**That evidence used a 0.90 V reference, and may not hold at 1.2 V.** The error
amplifier has a PMOS input pair. At the measured crossings V_IN is about
1.92–2.03 V, leaving about 0.7–0.8 V from V_IN to a 1.2 V input. The HV PMOS
threshold alone is 0.65–0.70 V typical [PDK], before the tail source. The
amplifier may stop working before the pass device does. This is a hand estimate,
not a simulation.

The 1.2 V bench takes these [G2-12] acceptance rules, with the reference
changed from 0.90 V to 1.200 V:

- A corner whose output at V_IN = 3.30 V, 50 mA is not within 1 % of 1.8 V has
  no valid baseline and no dropout value (clause 2).
- V_IN is swept from 3.30 V downward in 5 mV steps, to 1.70 V; the first
  crossing is interpolated (clauses 4, 5 and 7).
- The pass decision uses the upper end of the crossing bracket, so a bracket
  that straddles 300 mV is not a pass (clause 8).
- All 45 corners must resolve. A missing, malformed, out-of-regulation or
  upper-bound-only corner forbids a worst-corner claim, and the row passes only
  if the largest upper value is below 300 mV (clauses 9 and 10).

Ratifying the target says 300 mV is what this block should meet. It does not say
the inherited circuit meets it. The EE reviewer should decide whether this is
enough to ratify; if not, row 5 becomes open and its value does not change.

## Open items for reviewers

- Market: whether rows 8, 9 and 12 are the right bounds. The inherited
  [comparison data](https://github.com/2AMLogic/sg13g2-ldo/blob/300cf6612be73f5ca95165cdaf3dfd8053eab4c3/ratification/market-key/comps/ldo.md)
  was fetched on 2026-08-20 and has no entry for current limit, startup time or
  stability window.
- Row 12 may be too narrow for resistor spread; [GF] widened its own to
  62–95 mA. That is evidence from another process, so the value is unchanged and
  the row is open.

Source tags such as [G2-7] are defined in
[`../target-spec.md`](../target-spec.md#sources).
