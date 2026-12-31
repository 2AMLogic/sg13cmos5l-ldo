# Pass-gate clamp campaign (issue #31)

Simulated, schematic level. It grades one thing: the peak
`abs(V(source) - V(gate))` of the pass device `XMpass` (`V(VIN) - V(EAOUT)`)
against **3.3 V**, the rating in row 1.

## The repair

| Part | Where | What it does |
|---|---|---|
| `Mcl1`–`Mcl3` | `ldo_core_cmos5l` | Three diode-connected HV PMOS (30 µm / 0.5 µm) in series from VIN to EAOUT |
| `Rclamp` | `ldo_erramp_cmos5l` | `rhigh`, w 1 µm, l 6 µm (about 9 kΩ), between `Mn3`'s drain and EAOUT |

Without them `Mn3` pulls EAOUT to ground whenever the loop saturates.

## What is run

| Campaign | Units | Stimulus |
|---|---|---|
| `dc` | 135 PVT | Operating points: regulating at 0, 1, 50 mA; disabled; enabled with VOUT held at 0 V |
| `en` | 135 PVT × 3 loads × 6 networks | EN = 0, enable from VOUT = 0, disable, re-enable after 300 µs, 5 µs quick re-enable, then a 10 mΩ short to ground (1 µs) held for 300 µs |
| `step` | 135 PVT × 6 networks | 1 → 50 → 1 mA, 1 µs edges |
| `cc` | 45 PVT at 3.63 V × (C_eff/ESR 0.33 µF/0 Ω and 4.7 µF/0.5 Ω), Miller capacitor ×0.8 and ×1.2 | `en` at 0 and 50 mA, and `step` |
| `base` | 2 cases × 2 cores | The two baseline cases of issue #31 with the soft-start bench's own EN profile; `control` is the core before the repair |
| `conv` | worst 2 units of every transient state (`cc` included), plus the repaired `base` cases | The same decks with the maximum step cut from 0.5 to 0.125 µs, waveforms kept |
| `refine` | the `conv` units with a state that moved more than 5 mV | Maximum step cut again, to 0.031 µs |

PVT is MOS tt/ff/ss/fs/sf, resistors typ/bcs/wcs, −40/27/125 °C and VIN
2.97/3.30/3.63 V. Networks are C_eff 0.33, 1, 4.7 µF × ESR 0, 0.5 Ω. Loads in
`en` are resistors sized at 1.8 V (none, 1.8 kΩ, 36 Ω); in `step` and `dc` they
are current sources. Reference 1.200 V ideal, bias 2 µA ideal sink.

`XCc` is the only capacitor in the core, so it is the value sweep the spec asks
for. The clamp holds no capacitor.

## From a clean checkout

Set up ngspice and the PDK as in [`../README.md`](../README.md) (PDK commit in
`../pdk.json`, simulator floor in `../toolchain.json`; fleet workers report
their ngspice version in every record). Then, from the repo root:

```bash
source sim/env.sh
C=sim/ldo-cmos5l-gate-clamp/campaign.py
python3 $C stage  /tmp/gc dc en step cc base    # new, empty directory
python3 $C submit /tmp/gc dc en step cc base    # batch fleet
python3 $C reduce /tmp/gc <record-id> dc en step cc base

python3 $C select /tmp/gc en step cc base       # writes conv_select.json
python3 $C stage  /tmp/gcv conv
python3 $C submit /tmp/gcv conv
python3 $C conv-record /tmp/gcv <record-id> /tmp/gc:en,step,cc,base

python3 $C select-refine /tmp/gcv /tmp/gc:en,step,cc,base   # writes refine_select.json
python3 $C stage  /tmp/gcr refine
python3 $C submit /tmp/gcr refine
python3 $C refine-record /tmp/gcr <record-id> /tmp/gcv:conv

python3 sim/ldo-cmos5l-gate-clamp/psrr_compare.py stage /tmp/gcp   # see its header
```

If the fleet leaves units without a result, stage only those into a new
directory and give every command both, comma separated:

```bash
python3 $C stage /tmp/gc2 dc en step cc base --done /tmp/gc --chunk 700
python3 $C submit /tmp/gc2 dc en step cc base
python3 $C reduce /tmp/gc,/tmp/gc2 <record-id> dc en step cc base
```

A unit listed in `TRTOL` in `campaign.py` is rendered with that `trtol`. When
only a unit or two is left, `submit --local` runs them on this host.

One unit runs locally with `python3 $C probe /tmp/gc <unit-id>`.
The records name the netlist hash and PDK commit they were staged from.

## Reading the records

- `<id>.<campaigns>.summary.md`: the worst case per state, DC regulation, the
  VOUT seen in transients, and every unit without a valid result.
- `<id>.<campaigns>.csv.gz`: one row per unit and state: stimulus, corner,
  peak, peak time (or DC) and verdict. A transient unit's VOUT windows are in
  its first row.
- `<id>.conv.summary.md` and `<id>.conv-traces/`: the timestep check and the
  worst-case waveforms per state (time, VIN, EN, VOUT, EAOUT).
- `<id>.refine.summary.md` and `<id>.refine-traces/`: the second step cut.

## Results

> **Outstanding.** The full records below were run before #33 changed the
> divider and the Miller capacitor. On the merged netlist there are only
> [five spot checks](records/20261231-154200.merged-spot-checks.md). The
> campaign, the timestep check and the before/after comparisons still need to
> be rerun on it. `XCc` is now 24 µm long, so `cc` sweeps ×0.8 and ×1.2 of the
> new value. `--vin` on `stage` splits a campaign by supply.

Record `20261231-150500` ([summary](records/20261231-150500.dc-en-step-cc-base.summary.md)):
3,919 units, all with a valid result, 23,177 graded rows, none over 3.3 V. The
worst peak is **2.949 V** (short application, ss / bcs / −40 °C, 3.63 V, no
load, 4.7 µF / 0.5 Ω, Miller capacitor ×1.2). DC regulation at 0, 1 and 50 mA
stays within 1.79967–1.80052 V.

**Timestep convergence** ([conv](records/20261231-150500.conv.summary.md),
[refine](records/20261231-150500.refine.summary.md)). The peaks that set the
worst case are limited by the clamp and agree within a few mV across step
sizes (startup, EN rise, quick re-enable, short application and held short).
**Some `en_fall`, `step_up` and `step_down` values do not converge.** They are
on 0.33 µF units, and the sampled peak moves with the step, by up to about 1 V
on an edge and in either direction. The likely cause is that the loop is
oscillating there (row 14), so the edge lands at a step-dependent phase; this
was not shown separately. Across 0.5, 0.125 and 0.031 µs none of the rerun
units exceeds 2.71 V, but those three states' exact worst values should not be
quoted as converged.

**The old core's quick re-enable figure depends on the time step.** On the
`control` core, the TT baseline case peaks at 3.628 V with a 0.5 µs maximum
step, 3.764 V with 0.125 µs and 4.060 V with 1 µs (the 1 µs value is the one in
this record). All exceed the limit. The repaired core gives 2.7308–2.7312 V
over the same three steps.

**Side effects** (details in
[`../ldo-cmos5l-pvt-sweep/records/20261231-140800-gc31.notes.md`](../ldo-cmos5l-pvt-sweep/records/20261231-140800-gc31.notes.md)):
worst supply current at 50 mA rises from 24.7 to 28.5 µA, worst dropout from
240 to 270 mV (that reducer's convention), and 10 loop-gain grid points that
passed now miss gain margin by at most 0.35 dB while 4 that missed now pass.
[PSRR](records/20261231-142000.psrr.summary.md) does not move by more than
0.06 dB in any worst case.

## Limits

- Only the pass device's gate-to-source voltage is graded. Row 1 also needs
  gate-to-drain, gate-to-body, every other HV device and reliability evidence
  at −40 and 125 °C. Devices on rail-to-rail gates (the EN devices) still see
  VIN.
- The short is a stress on the gate node only. There is no current limit, the
  transistor models do not self-heat, and survival is row 12 (issue #32).
- No layout, extraction or supply-ramp stimulus. VIN is a DC source.
- A regulating DC point shows the loop can hold 1.8 V. It does not show
  stability: row 14 is open, and some output networks oscillate.
