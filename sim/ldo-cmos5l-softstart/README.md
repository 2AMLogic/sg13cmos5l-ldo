# ldo-cmos5l-softstart

Seven test-only soft starts around the original 1.2 V core (issue #5,
[DR-0004](../../spec/decision-records/DR-0004-soft-start.md) and
[DR-0005](../../spec/decision-records/DR-0005-soft-start-slow-bias-kick.md)).
Every figure is **simulated**, at schematic level.

| Path | What |
|---|---|
| `fixtures/dr0011/ldo_core_cmos5l.spice` | Original bare core used to evaluate candidates 1–7 |
| `gen_softstart.py`, `softstart_core.spice` | Candidate 1: fixture core plus one amplifier input and six devices |
| `softstart2_core.spice` | Candidate 2: candidate 1 with a slow-start bias and an enable kick (nine devices) |
| `softstart3_core.spice` | Candidate 3: candidate 2 with a load-following compensation zero (four devices, [DR-0007](../../spec/decision-records/DR-0007-soft-start-load-following-zero.md)) |
| `softstart4_core.spice` | Candidate 4: candidate 3 with a larger enable kick `XCk` ([DR-0008](../../spec/decision-records/DR-0008-soft-start-inner-loop-and-kick.md)) |
| `softstart5_core.spice` | Candidate 5 uses an NMOS-only reset and a smaller ramp capacitor ([DR-0009](../../spec/decision-records/DR-0009-soft-start-nmos-reset.md)) |
| `softstart6_core.spice` | Candidate 6 buffers the shutdown clamps and switches the kick capacitor to the residual output voltage ([DR-0010](../../spec/decision-records/DR-0010-soft-start-output-kick.md)) |
| `softstart7_core.spice` | Candidate 7 limits the kick, drains off-state leakage and retunes the enabled loop ([DR-0011](../../spec/decision-records/DR-0011-soft-start-limited-kick.md)) |
| `LIMITS.md` | Pass limits, committed before the candidate was simulated |
| `run.py`, `testbench/`, `reduce.py` | Decks, fleet submission, records |
| `startup_eval.py` | The source's startup evaluator, changed to grade each window through the falling EN crossing (DR-0009) |
| `records/` | Append-only results |

The candidate generators and matched soft-start controls all use the
[DR-0011 bare-core fixture](fixtures/dr0011/ldo_core_cmos5l.spice), an exact
copy of `design/sg13cmos5l/netlist/ldo_core_cmos5l.spice` at
`45e89d0831a7d59d5a783ade1b685dfe9588b0de`. Its SHA-256 is
`d9301d125a82206ca598f0661fd0188ca2c62e1fa9ca950d22c3a6ea12d2b7bd`.
Regenerating candidates 1–7 reproduces their historical circuit files,
including the qualified candidate 7
(`5b86f752093f5db16355bdd389502f108e965b7e1f030cf828deb881ba437ad2`).
The row 9 campaign uses the evolving design netlist. A future integration
of soft start with the resized divider and compensation capacitor requires
its own candidate identity and qualification.

```bash
source sim/env.sh
cd sim/ldo-cmos5l-softstart
python3 run.py stage  /tmp/ss seven quick css        # render; new directory
python3 run.py submit /tmp/ss seven quick css        # same list; batch fleet
python3 run.py reduce /tmp/ss <record-id> seven quick css
python3 -m unittest                                   # evaluator and wrappers
```

Then, only if all seven points pass, `grid` (135 points) and `ext` (24).
Candidate 2 (core `s2`) has its own campaigns at the same points:
`seven2`, `quick2` (both with their controls), `css2`, and for its settled state and loop gain `dc2`
and `lg2`. Each `dc2` deck solves the bare and wrapped cores together. Initial
voltage guesses help ngspice find the regulating DC solution at cold, heavy
load. The `lg2` comparison uses the `ldo-cmos5l-pvt-sweep` control rows
from PR #13.
A work directory is staged once: `stage` writes `manifest.json` over every
deck, netlist and model, and `submit`, `probe` and `reduce` refuse changed
files. Each fleet `submit` snapshots its staged inputs and writes its KLT logs,
member reports and receipt to a fresh directory under `out/fleet/`. The
receipt binds those reports to the staging manifest. `reduce` keeps the
verified results from partial attempts and lists each unusable output with
its reason. Runs that predate these per-attempt receipts need a new submit
to be reduced. `reduce` refuses a record id already used in `records/`.
`probe` runs in its own directory and files output only after ngspice succeeds.

`dc` (settled current and output error) and `lg` (loop gain, reusing
`ldo-cmos5l-pvt-sweep`'s bench) stand alone.

## Regulator-only PSRR (row 9)

The `row9` campaign uses the current bare design core in the matched divider-return
bench. To replay a record made before issue #27, add `--row9-pre-row14` to
`stage`; that selects the frozen `../ldo-cmos5l-pvt-sweep/fixtures/pre-row14/`
core. Standalone runs retain the recorded `control.spice` filename.
Mixed stages use `row9_control.spice` for nominal row 9 and `control.spice`
for the historical soft-start control. At each operating point the bench
measures two loop injections, sets both injections to zero, then applies
1 V AC at VIN with EN tied to VIN. VREF is
an ideal, AC-quiet 1.200 V source and IBIAS is a 2 µA sink. The load is a
1 S controlled current source driven by a DC voltage. At 0 mA the divider
draws the entire preload. The reducer compares the load and VOUT of all three
AC operating points with the completed DC load sweep. It requires VOUT in
1.764–1.836 V and agreement within 1 mV.

Each compensation width (136, 170 and 204 µm; three 29 µm long plates on the
live core, one 24 µm plate on the pre-#27 core) has 2,430
points covering 5 MOS corners × 3 resistor corners × −40/27/125 °C ×
2.97/3.30/3.63 V × 0/1/50 mA × 0.33/1/4.7 µF × 0/0.5 Ω ESR. Sweeping
the drawn width varies the modeled MoM capacitance. At 27 °C the three
isolated pre-#27 devices measure 3.489, 4.384 and 5.256 pF respectively at 1 kHz
with MINUS grounded (susceptance at PLUS divided by 2πf). The CSV grades
`−20 log10 |VOUT/VIN|` at 1 and 100 kHz before display rounding. The two
return-ratio injections include loading on both sides of the break. The
201-point trace runs from 1 Hz to 10 GHz. The reducer uses every crossing
and requires a bounded ceiling to certify the margins. Each PSRR result
carries the margin verdict, Nyquist class and in-band crossing count.
[DR-0002 stability rules](../../spec/decision-records/DR-0002-target-spec.md#stability-keep-the-full-window)

From the repository root, install the pinned PDK and its four OSDI models
as described in the [simulation setup](../README.md#from-a-clean-checkout).
Use ngspice 47 with OSDI and KLT at the commit in
[`layout/toolchain.json`](../../layout/toolchain.json). To replay locally
with a fresh working directory and record ID, run

```bash
source sim/env.sh
cd sim/ldo-cmos5l-softstart
record="$(date -u +%Y%m%d-%H%M%S)-$(git rev-parse --short HEAD)-row9"
work="../build/$record"
python3 run.py stage "$work" row9
python3 run.py submit "$work" row9 --local
python3 run.py reduce "$work" "$record" row9 --local
```

The summary gives the worst corner at each frequency and counts the failed
and unresolved margin cases separately. The CSV retains simulator precision.
The raw archive contains the staged core variants, model and input hashes,
simulation logs and loop-gain traces for every operating point.

## Reproduce point 6 and the settled comparison

From this bench directory, stage each comparison in a fresh directory.

```sh
record=$(date -u +%Y%m%d-%H%M%S)-$(git rev-parse --short HEAD)
python3 run.py stage  /tmp/ss-point6 p6start p6quick p6loop
python3 run.py submit /tmp/ss-point6 p6start p6quick p6loop
python3 run.py reduce /tmp/ss-point6 "$record-point6" p6start p6quick p6loop
python3 run.py stage  /tmp/ss-dc2 dc2
python3 run.py submit /tmp/ss-dc2 dc2
python3 run.py reduce /tmp/ss-dc2 "$record-dc2" dc2
```

Candidate 3 has `seven3`, `quick3` (both with their controls), `css3`,
`dc3` and `lg3`. Candidate 4 has `seven4` and `quick4` (both with their
controls).

`inner2` and `inner3` measure the loop inside the amplifier (broken in the
gate lead of `XMn3`, outer loop opened at AC) without and with the
load-following zero: 45 corners, four loads and two capacitors, 360 units
each. The verdict is the number of encirclements of -1, because this loop has
no DC gain.

All fifteen point-6 decks use 36 Ω, 0.33 µF, zero ESR, tt/typ, 27 °C and 3.63 V.
`p6start` (2 ms off) and `p6quick` (5 µs off) each run the bare core (`c`),
candidate 1 (`ss`), candidate 2 (`s2`), candidate 3 (`s3`) and
candidate 4 (`s4`). Their CSVs include late output
ripple in each enable window. `p6loop` holds EN high, measures feedback loop
gain and applies a 1 µA load pulse to the closed loop. Its resistor-loaded AC
results have their own control. The startup verdicts use the original limits.

## Candidate 5 campaigns

Candidate 5 uses `s5` in every deck ID. `seven5` and `quick5` also stage the bare
control (`c`). Use `grid5` and `ext5` for its wider startup sweeps after both
profiles pass. The unsuffixed `grid` and `ext` stage candidate 1.

Run from this directory after sourcing `sim/env.sh` at the repository root.
Submit campaign groups to the batch fleet. Each group gets a fresh staging
directory and record. The submit command waits up to 600 seconds for capacity.
If submission fails, report the failure with the log at `out/fleet/<attempt>/klt.log`.

```bash
record=$(date -u +%Y%m%d-%H%M%S)-$(git rev-parse --short HEAD)
run_group() {
    group=$1
    shift
    work="../build/$record-$group"
    python3 run.py stage "$work" "$@" &&
        python3 run.py submit "$work" "$@" --wait 600 &&
        python3 run.py reduce "$work" "$record-$group" "$@"
}
run_group primary seven5 quick5 p6loop5 css5
run_group settled dc5 p6return5
run_group inner inner5
run_group lg lg5
```

Once `seven5` and `quick5` each pass 7/7 on `s5`, run the wider fleet sweeps.

```bash
run_group wide grid5 ext5
```

For a small local reproduction, add `--local` to both `submit` and `reduce`
and identify the local backend in the record. KLT runs up to two workers.
The bench writes receipts under `out/klt-local/`. The local reducer reads those receipts
and verifies stdout and data files against the SHA-256 digests in the KLT report.

`p6loop5` repeats the voltage-injection test at the amplifier input.
`p6return5` measures the return ratio at the divider top with voltage and
current injection. Both run the same closed-loop load pulse and bare-core
control. `inner5` measures all 360 amplifier-loop points. `dc5` compares the
two cores at matched loads reached by DC continuation. `lg5` uses the PR #13
control rows at 3.30 V. `css5` scales candidate 5's nominal 58 µm capacitor
side by the square root of each area factor.

## Candidate 6 and 7 campaigns

From this bench directory, use the `run_group` function above. The commands
below stage candidate 7. Set `candidate=6` to reproduce the rejected option.
For local KLT, add `--local` to both `submit` and `reduce`. The nominal profiles
include fresh matched bare controls.

```bash
candidate=7
record="$(date -u +%Y%m%d-%H%M%S)-$(git rev-parse --short HEAD)-c$candidate"
run_group primary "seven$candidate" "quick$candidate" "css$candidate" "p6loop$candidate" "p6return$candidate"
# After both nominal profiles pass
run_group wide "grid$candidate" "ext$candidate"
run_group settled "dc$candidate"
run_group lg "lg$candidate"
run_group inner "inner$candidate"
run_group returns "return$candidate"
```

`lg7` repeats the historical amplifier-input measurement against the PR #13
control rows. `return7` measures both circuits at the same 810 current-sink
conditions. It uses the point-6 divider break with voltage and current injection,
including every branch sensing VOUT. Each deck sweeps the load from zero and
uses the resulting node voltages as initial guesses for the AC solves. The
reducer checks the final load, both AC operating points and the full frequency
grid before comparing margins. The CSV gives the voltage of each operating point
and the reason for each ambiguous verdict. The candidate 6 campaigns use the
same conditions and procedure.

`grid7` uses a tighter transient truncation-error tolerance at all 135 points.
`dc7` varies each load from the resistor sized for the requested current at
1.8 V to an ideal constant-current sink. The reducer checks the final sweep
parameter and independently measured currents on the control and wrapper.

## Result so far

- **Candidate 7 is selected for the test-only soft start.** Both seven-point
  profiles, all 14 ramp-capacitor variants, all 159 wider startup cases and
  all 270 matched settled cases pass. At point 6 quick re-enable draws
  61.29 mA against 66.96 mA. Divider PM / GM are 51.43° / 13.10 dB.
  Across 810 matched pairs the regulator has zero new numerical misses,
  168 removed and 272 inherited. All 360 inner-loop winding verdicts are stable.
  [Decision, measurements and coverage limits](../../spec/decision-records/DR-0011-soft-start-limited-kick.md)
- **Candidate 6 passes the startup campaigns.** Both seven-point profiles,
  both capacitor-area factors, all 135 grid points and all 24 extensions pass.
  Four hot no-load extensions exceeded the off-state limit, and the divider
  comparison found 22 new numerical regulator-loop misses.
  [Decision and measured limits](../../spec/decision-records/DR-0010-soft-start-output-kick.md)
- **Candidate 5: not passed.** 7 of 7 points with 5 us off, 6 of 7 with 2 ms
  off: point 6 leaves the regulation band before EN falls. Point 6 quick
  re-enable now draws 65.26 mA against 67.07 mA. All 270 settled comparisons meet the IQ and
  output-shift limits. The wider startup sweeps pass 80/135 grid points and
  17/24 extension cases.
  [Decision, evidence and remaining gates](../../spec/decision-records/DR-0009-soft-start-nmos-reset.md)
- **Candidate 4: not passed**
  ([DR-0008](../../spec/decision-records/DR-0008-soft-start-inner-loop-and-kick.md),
  [record](records/20261230-043144-e80970b-c4.summary.md)). 7 of 7 points with 2 ms off, 6 of 7 with 5 us off:
  point 6 quick re-enable draws 71.1 mA against 66.14 mA. The loop inside the
  amplifier, measured on candidate 3, is stable in all 360 units but falls to
  30 deg / 7.4 dB (5 mA, 0.33 uF, ESR 0, ff/wcs/-40 C).
- **Candidate 3: not passed**
  ([DR-0007](../../spec/decision-records/DR-0007-soft-start-load-following-zero.md)).
  Point 6 no longer rings. It passes 4 of 7 points with 2 ms off and 6 of 7
  with 5 us off: a re-enable excursion about 0.1 mV over at the three 1 mA
  points, and 69.2 mA against 66.14 mA on quick re-enable at point 6. The
  loop inside the amplifier is not yet measured, and the loop-gain comparison
  has 48 new misses against 106 removed.
- **Candidate 1: not passed**: see
  [records/20261229-091333-884724a.status.md](records/20261229-091333-884724a.status.md).
  It misses the start-up peak current at point 1 (15.0 mA against 10.3 mA).
- **Candidate 2: 6 of the 7 points pass on the batch fleet**
  ([record](records/20261229-143400-cda9a4d.summary.md), 28 decks; the quick
  case 6 of 7; the ramp-capacitor sweep 9 of 14): see
  [records/20261229-141500-cda9a4d.status.md](records/20261229-141500-cda9a4d.status.md).
  Point 6 (50 mA, 0.33 uF, ESR 0) fails; the PR #13 loop-gain record shows
  negative margin for the unmodified core there (current-sink load, not the
  resistor used here). The matched controls pass 0 of 7 in each profile
  ([record](records/20261229-163300-b4d4942.summary.md)). Loop gain adds no new
  miss in 810 paired conditions
  ([record](records/20261229-163310-b4d4942.summary.md)).
  The kick is
  sized for one ramp capacitor value: at x 0.8 the ss / -40 C re-enable peaks
  at 13.6 mA, at x 1.2 the tt and ff re-enable drop 1.1 to 1.3 mV. The new
  point-6 probes find ripple with EN held high on the bare core and both
  wrappers. Candidate 2 meets the settled limits in 270 local DC comparisons.
  The fleet has since certified point 6 and the 270 comparisons (DR-0007). [Measurements and decision
  (DR-0006)](../../spec/decision-records/DR-0006-soft-start-point-six.md).

## How it works

The amplifier gets a second reference-side PMOS in parallel with the first,
gated by a ramp node `SSR`. The lower of `VREF` and `SSR` sets the reference.

- Disabled: a switch holds `SSR` on `FB`, so the next ramp starts from the
  present output.
- Enabled: the switch opens and a mirror of `IBIAS` charges `SSR` to `VIN`.
- Done: the added PMOS is off. There is no clamp and no hand-over event.

Candidate 2 adds two things to that. The charging mirror's gate sits on
`SSRBIAS`, an RC on `IBIAS` (4.5 Mohm, 1 pF), so the charging current starts
after about 10 us and grows over the next 15 us: the amplifier, which must
bring its output down by 0.87 V at every enable, finishes that descent before
the reference moves. And a 17 fF capacitor from `EN` to `SSR` lifts the
reference by about 15 mV over the enable edge, which turns the pass device on
within 2 us of a re-enable onto a charged output.
