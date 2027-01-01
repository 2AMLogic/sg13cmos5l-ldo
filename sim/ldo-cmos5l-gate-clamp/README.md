# Pass-gate clamp campaign (issue #31)

Schematic-level simulation of the pass device `XMpass`. The campaign grades
peak `abs(V(VIN) - V(EAOUT))` against the **3.3 V** rating in row 1. The
regulating DC cases also verify the output window and the row 10 current limit.

For row 11, [the shutdown record](records/20270101-142954-a4e0821.shutdown/README.md)
reports settled VIN current on the same 135-point grid, separates pass-device
and clamp-stack leakage and checks settling at the three highest currents.
It includes the local run command for `shutdown.py`.
The script copies the model and OSDI files once before simulating. Every deck
and recorded hash uses that copy, and a PDK that changes during the copy stops
the run.

## The repair

| Part | Where | What it does |
|---|---|---|
| `Mcl1`–`Mcl3` | `ldo_core_cmos5l` | Three diode-connected HV PMOS (12 µm / 0.5 µm) in series from VIN to EAOUT |
| `Rclamp` | `ldo_erramp_cmos5l` | `rhigh`, w 1 µm, l 7 µm (about 10.5 kΩ), between `Mn3`'s drain and EAOUT |

The 12 µm stack limits leakage at hot fast corners. Shortening `Rclamp` from
12 to 7 µm gives the amplifier more pull-down current near dropout. It also
raises the short-circuit gate stress, which the full transient sweep measures.

## What is run

| Campaign | Units | Stimulus |
|---|---|---|
| `dc` | 135 PVT | Operating points: regulating at 0, 1, 50 mA; disabled; enabled with VOUT held at 0 V |
| `en` | 135 PVT × 3 loads × 6 networks | EN = 0, enable from VOUT = 0, disable, re-enable after 300 µs, 5 µs quick re-enable, then a 10 mΩ short to ground (1 µs) held for 300 µs |
| `step` | 135 PVT × 6 networks | 1 → 50 → 1 mA, 1 µs edges |
| `cc` | 45 PVT at 3.63 V × (C_eff/ESR 0.33 µF/0 Ω and 4.7 µF/0.5 Ω), compensation capacitor widths ×0.8 and ×1.2 | `en` at 0 and 50 mA, and `step` |
| `base` | 2 cases × 2 cores | The two baseline cases of issue #31 with the soft-start bench's own EN profile; `control` is the core before the repair |
| `conv` | worst 2 units per transient state, the worst two 0.33 µF units for EN-fall and both load-step edges, the reviewed SS/WCS load release, and the repaired baselines | Same stimuli with a maximum step of 0.125 µs and saved waveforms |
| `refine` | the `conv` units with a state that moved more than 5 mV, plus the selected 0.33 µF falling edges | Maximum step cut to 31.25 ns. Finer steps and phase sweeps check unresolved edges. |

PVT is MOS tt/ff/ss/fs/sf, resistors typ/bcs/wcs, −40/27/125 °C and VIN
2.97/3.30/3.63 V. Networks are C_eff 0.33, 1, 4.7 µF × ESR 0, 0.5 Ω. Loads in
`en` are resistors sized at 1.8 V (none, 1.8 kΩ, 36 Ω); in `step` and `dc` they
are current sources. Reference 1.200 V ideal, bias 2 µA ideal sink. The DC current
check subtracts the applied load from VIN current at 0 and 50 mA.

For `en` and both `base` variants, the capacitor begins at 0 V and a 10 mΩ
path to ground holds it discharged until the first EN ramp starts. The
reducer checks |VOUT| ≤ 1 µV throughout the pre-enable window. The `en`, `step`
and `base` stress windows cover every sample through the end of the run.
ngspice computes extrema from its transient vectors and prints with
`numdgt=17` to preserve double precision for the inclusive 3.3 V comparison.

The original #31 core had one capacitor, `XCc`. On the #27 core the same
sweep scales the widths of all six compensation capacitors together. The
clamp itself has no capacitor.

## From a clean checkout

Set up ngspice and the PDK as in [`../README.md`](../README.md) (PDK commit in
`../pdk.json`, simulator floor in `../toolchain.json`; fleet workers report
their ngspice version in every record). For the original-step peak times, use
ngspice 47 and build the four models with the pinned OpenVAF-Reloaded
`v24.0.1mob` compiler. On Linux x86_64, these commands use the PDK and
compiler cache paths from that setup.

```bash
openvaf="$SG13G2_TOOLS_CACHE/openvaf-r-v24.0.1mob-linux-x86_64/bin/openvaf-r"
export LD_LIBRARY_PATH="$SG13G2_TOOLS_CACHE/libllvm21_21.1.8-noble_amd64/usr/lib/x86_64-linux-gnu"
va="$PDK_ROOT/$PDK/libs.tech/verilog-a"
osdi="$PDK_ROOT/$PDK/libs.tech/ngspice/osdi"
mkdir -p "$osdi"
for model in psp103 psp103_nqs r3_cmc cap_cmomi; do
  (cd "$va/${model%_nqs}" &&
    "$openvaf" -D__NGSPICE__ --target_cpu sapphirerapids -o "$osdi/$model.osdi" "$model.va")
done
sha256sum "$osdi/"*.osdi
```

Compare the model hashes with the [original-step waveform record](records/20261231-2013-doctor36-original.winners.summary.md).
The commands below run from the repo root and write append-only records under
`sim/ldo-cmos5l-gate-clamp/records/`. Choose a fresh record ID for each run.

```bash
source sim/env.sh
mkdir -p sim/build
scratch=$(mktemp -d "$PWD/sim/build/gate-clamp.XXXXXX")
record_id=local-gate-clamp
C=sim/ldo-cmos5l-gate-clamp/campaign.py
build=(--openvaf v24.0.1mob --target-cpu sapphirerapids)
python3 "$C" stage "$scratch/full" dc en step cc base "${build[@]}"
python3 "$C" submit "$scratch/full" dc en step cc base --local --workers 16
python3 "$C" reduce "$scratch/full" "$record_id" dc en step cc base

python3 "$C" select "$scratch/full" en step cc base --selection "$scratch/conv.json"
python3 "$C" stage "$scratch/conv" conv --selection "$scratch/conv.json" "${build[@]}"
python3 "$C" submit "$scratch/conv" conv --local --workers 16
python3 "$C" conv-record "$scratch/conv" "$record_id" "$scratch/full:en,step,cc,base"

python3 "$C" select-refine "$scratch/conv" "$scratch/full:en,step,cc,base" --selection "$scratch/refine.json"
python3 "$C" stage "$scratch/refine" refine --selection "$scratch/refine.json" "${build[@]}"
python3 "$C" submit "$scratch/refine" refine --local --workers 16
python3 "$C" refine-record "$scratch/refine" "$record_id" "$scratch/conv:conv" \
  --bound-work "$scratch/bounds" --workers 16

# Original-step waveforms of the worst peak in each state.
python3 "$C" select-winners "sim/ldo-cmos5l-gate-clamp/records/$record_id.dc-en-step-cc-base.summary.md" \
  --selection "$scratch/winners.json"
python3 "$C" stage "$scratch/winners" winners --selection "$scratch/winners.json" "${build[@]}"
python3 "$C" submit "$scratch/winners" winners --local --workers 8
python3 "$C" winners-record "$scratch/winners" "$record_id"

P=sim/ldo-cmos5l-gate-clamp/psrr_compare.py
python3 "$P" stage "$scratch/psrr"
(cd "$scratch/psrr" && klt sim request.json --backend local --max-workers 4 -o out --format json > report.json)
python3 "$P" compare "$scratch/psrr"
python3 sim/ldo-cmos5l-gate-clamp/dropout.py "$scratch/psrr" "$scratch/dropout.csv"
```

A peak sampled at one edge time on a ripple moves with the compiled-model build.
When a winner record shows an edge peak that did not reproduce, use that record
as the input to `select-bounds`. The following commands replay the sweep for the
three discrepancies in the historical `20261231-1855-doctor36` winner record.

```bash
python3 "$C" select-bounds sim/ldo-cmos5l-gate-clamp/records/20261231-1855-doctor36.winners.summary.md \
  --selection "$scratch/edges.json"
python3 "$C" stage "$scratch/phases" bounds --selection "$scratch/edges.json" --chunk 14 "${build[@]}"
python3 "$C" submit "$scratch/phases" bounds --local --workers 8
python3 "$C" bounds-record "$scratch/phases" "$record_id" --bound-work "$scratch/phase-runs"
```

The edge bound uses 4, 8 and 16 phases at 31.25, 7.8125 and 1.953125 ns.
`step_up` starts from a DC operating point, so it uses one phase per timestep.
The reducer grades all three levels, checks convergence at the finest level,
and verifies a waveform from the timestep and phase with the largest envelope.
Each new record lists the `.osdi` hashes. Pass `stage --openvaf VERSION --target-cpu CPU`
to record how they were built.

`winners-record` writes unrounded grid and replay peaks to `<id>.winners.csv`.
`select-bounds` grades the larger of the two, and sweeps an edge when they differ
by more than 5 mV or the larger one plus 5 mV is over the rating. For older
records without the CSV it reads the grid peak from the source table and takes
the replay at the top of its rounding interval.

`refine-record` also replays the largest phase-sweep envelope of each state and
saves its waveform in `<id>.phase-traces/`. For a committed `.bounds.csv`, stage
the `refine` units from its selection file and run
`campaign.py phase-traces <work> <new-id> <bounds.csv> --bound-work <dir>`.

`select`, `select-refine`, `select-winners` and `select-bounds` write the file named by
`--selection` and refuse to replace one. `stage` takes `conv`, `refine`, `winners`
and `bounds` units only from the file it is given, so another run in the same
checkout cannot change them. It copies the selection, with the peaks it was
chosen from, into the staged directory under the run manifest, and reduction
reads that copy. For `bounds`, it also stages the pre-edge samples and measured
period with the hashes of the models used to measure them. A `--done` retry
reuses the earlier directory's selection and phase evidence.
The selections behind the `20261231-1711` and `-1825` records are kept as
`records/*-selection.json`.

If the fleet leaves units without a result, stage only those into a new
directory and give every command both, comma separated:

```bash
python3 "$C" stage "$scratch/retry" dc en step cc base --done "$scratch/full" --chunk 700 "${build[@]}"
python3 "$C" submit "$scratch/retry" dc en step cc base
python3 "$C" reduce "$scratch/full,$scratch/retry" "$record_id" dc en step cc base
```

`submit` defaults to the batch fleet. `submit --local` uses the ngspice on
PATH and verifies local output hashes during reduction. Reduction expects the
entire campaign grid, including all three supply shards when staging with
`--vin`. An incomplete or failing record exits nonzero. Solver settings for
individual retries are recorded in `TRTOL` in `campaign.py` and apply to the
first run and to every `--done` retry. Whether a marginal unit converges at the
default factor depends on the compiled models and the host.

Run a single staged unit with `python3 "$C" probe "$scratch/full" dc-tt-typ-27c-330`. To reproduce
the resized, unclamped reference DC sweep on the same PDK, use the exact PR
base netlist:

```bash
git show cd33fee851b8735f01dc5d58da27819b23a05c5b:design/sg13cmos5l/netlist/ldo_core_cmos5l.spice > /tmp/resized-base.spice
python3 $C stage /tmp/gc-base dc --netlist /tmp/resized-base.spice
python3 $C submit /tmp/gc-base dc --local --workers 8
python3 "$C" reduce /tmp/gc-base local-resized-base dc
```

The bare base exceeds the gate-stress limit during 3.63 V shorts. Its DC
record supplies the quiescent-current comparison.

## Reading the records

- `<id>.<campaigns>.summary.md`: the worst case per state, DC regulation, the
  VOUT seen in transients, and every unit without a valid result.
- `<id>.<campaigns>.csv.gz`: one row per unit and state: stimulus, corner,
  peak, peak time (or DC), quiescent current where measured and verdict. A transient unit's VOUT windows are in
  its first row.
- `<id>.conv.summary.md` and `<id>.conv-traces/`: the timestep check and the
  worst-case waveforms per state (time, VIN, EN, VOUT, EAOUT).
- `<id>.winners.summary.md` and `<id>.winners-traces/`: the original-step
  waveform of the unit behind the worst peak of each transient state.
- `<id>.refine.summary.md` and `<id>.refine-traces/` contain the second step cut.
  `<id>.bounds.csv` records the original event maximum and the wider envelope
  for each phase and timestep used by the final check.
- `<id>.bounds.summary.md` links the saved maximum-envelope traces,
  `<id>.edge-bounds.csv` lists every completed phase, and
  `<id>.edge-bounds-evidence.json.gz` holds the period measurements.

## Results

### 7 µm pull-down resistor on the resized core

The [full gate-stress campaign](records/20261231-1711.dc-en-step-cc-base.summary.md)
completed all 3,919 units. All 23,177 graded rows passed. Peak |V_SG| was
3.112798 V during short application at SS / BCS / −40 °C, 3.63 V, no load and
4.7 µF / 0.5 Ω. VOUT across the regulating DC cases was 1.799919–1.800440 V.
The maximum full-load quiescent current was 28.8969 µA at FF / BCS / 125 °C,
2.97 V. The corresponding [resized base](records/20261231-160200-resized-base.dc.summary.md)
measured 27.3481 µA there. At no load the new worst case was 27.2199 µA.

The [50 mA dropout scan](records/20261231-1711.dropout.csv) covers all 45
corners on both the resized unclamped base and the revised core. The worst
upper bounds were 257.877 and 282.959 mV respectively. At SS / WCS / 125 °C
the 12 µm resistor previously gave 307.970 mV. The scan uses the first crossing
on the DR-0002 downward 5 mV grid and each corner's own 99% threshold.
The [PSRR comparison](records/20261231-1711.psrr.summary.md) pairs every
load/capacitor trace on the two cores. Both circuits meet the draft limits at
1 and 100 kHz at all 2,430 operating points.

The [first timestep reduction](records/20261231-1711.conv.summary.md) includes
both baseline replays. The 0.125 µs whole-wave peaks were 2.842807 V at FF
and 2.941251 V at TT. The TT quick re-enable itself reached 2.937891 V.
The [final refinement](records/20261231-1711.refine.summary.md)
checks the oscillatory edges across a ripple cycle. It measures the ripple
period from the last five rising-crossing intervals before the nominal edge.
Cycle lengths must be within 10% of their median and the cycle extrema must
agree within 5% of the ripple span. If VOUT is flat, the same check uses the
gate-stress waveform. A swing below 0.1 mV in both signals is treated as stationary.
Each run delays the edge by a fraction of that period and measures both the
post-edge maximum and a conservative envelope that also includes the last
pre-edge cycle. For a load step starting from a DC operating point, the edge
time is fixed. The final check quarters the maximum timestep and doubles the
phase density. The upper estimate includes the largest peak observed for the
unit and state at any timestep or phase, plus a 5 mV allowance. A missing run,
unresolved ripple period, envelope over the
rating including its 5 mV allowance, or unresolved change after the final
refinement returns a nonzero exit status. These are sampled simulation bounds.

At the reviewed SS / WCS / −40 °C, 3.63 V, 0.33 µF / 0 Ω load release,
the ripple period was 1.5894 µs. Across 16 edge phases at a 1.953125 ns step,
the event peaks ranged from 0.822240 to 2.699411 V. The maximum envelope
changed by 0.612 mV from the 7.8125 ns step. Its upper estimate including
the allowance was **2.704411 V**.

The [phase-sweep waveforms](records/20261231-2058-doctor36.phase-traces.summary.md)
are the largest refinement measurements per state, from units other than the
original-step winners. Load application reaches 2.715220 V and load release
2.701371 V at SS / WCS / −40 °C, 3.63 V, 0.33 µF / 0 Ω and 0.8× Cc. These
exceed the 59-run figures below. With the 5 mV allowance they give
**2.720220 V** and **2.706371 V**.

The [replacement rows](records/20261231-1845-doctor36.replaced.summary.md)
supersede the `1711` rows of the one unit that now runs with `trtol=3`.
The [original-step rerun](records/20261231-2013-doctor36-original.winners.summary.md)
reproduces all eleven transient state maxima, including the three 0.33 µF
edge peaks that differed on other model builds. It records the four OSDI hashes
and links a waveform for every state.
The [59-run edge sweep](records/20261231-2022-doctor36-edges.bounds.summary.md)
covers the original-step winner units only. Its upper estimates are 2.699092 V
for EN fall, 2.718846 V for load application and 2.549973 V for load release,
including the 5 mV allowance. All three maxima occur at the finest 1.953125 ns step.

### Earlier records

The [12 µm resistor campaign](records/20261231-161700-doctor36.dc-en-step-cc-base.summary.md)
fixed the wider clamp's quiescent-current regression. Its
[second timestep cut](records/20261231-161700-doctor36.refine.summary.md)
still showed up to 1.640 V variation at a fixed load-release time.

The [first full campaign](records/20261231-150500.dc-en-step-cc-base.summary.md),
[convergence checks](records/20261231-150500.conv.summary.md),
[PSRR comparison](records/20261231-142000.psrr.summary.md), and
[loop-gain and dropout comparisons](../ldo-cmos5l-pvt-sweep/records/20261231-140800-gc31.notes.md)
used the wider clamp on the design before #33 changed the divider and Miller
capacitor. The [five post-#33 spot checks](records/20261231-154200.merged-spot-checks.md)
used the wider clamp with those changes.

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
