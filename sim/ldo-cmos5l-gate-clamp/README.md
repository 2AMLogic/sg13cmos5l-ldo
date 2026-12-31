# Pass-gate clamp campaign (issue #31)

Schematic-level simulation of the pass device `XMpass`. The campaign grades
peak `abs(V(VIN) - V(EAOUT))` against the **3.3 V** rating in row 1. The
regulating DC cases also verify the output window and the row 10 current limit.

## The repair

| Part | Where | What it does |
|---|---|---|
| `Mcl1`–`Mcl3` | `ldo_core_cmos5l` | Three diode-connected HV PMOS (12 µm / 0.5 µm) in series from VIN to EAOUT |
| `Rclamp` | `ldo_erramp_cmos5l` | `rhigh`, w 1 µm, l 12 µm (about 18 kΩ), between `Mn3`'s drain and EAOUT |

The narrower PMOS stack reduces quiescent current at hot fast corners. A
longer `Rclamp` reduces the saturated pull-down current the stack must supply.

## What is run

| Campaign | Units | Stimulus |
|---|---|---|
| `dc` | 135 PVT | Operating points: regulating at 0, 1, 50 mA; disabled; enabled with VOUT held at 0 V |
| `en` | 135 PVT × 3 loads × 6 networks | EN = 0, enable from VOUT = 0, disable, re-enable after 300 µs, 5 µs quick re-enable, then a 10 mΩ short to ground (1 µs) held for 300 µs |
| `step` | 135 PVT × 6 networks | 1 → 50 → 1 mA, 1 µs edges |
| `cc` | 45 PVT at 3.63 V × (C_eff/ESR 0.33 µF/0 Ω and 4.7 µF/0.5 Ω), Miller capacitor ×0.8 and ×1.2 | `en` at 0 and 50 mA, and `step` |
| `base` | 2 cases × 2 cores | The two baseline cases of issue #31 with the soft-start bench's own EN profile; `control` is the core before the repair |
| `conv` | worst 2 units per transient state, the worst two 0.33 µF units for EN-fall and both load-step edges, and the repaired baselines | Same stimuli with a maximum step of 0.125 µs and saved waveforms |
| `refine` | the `conv` units with a state that moved more than 5 mV | Maximum step cut again, to 0.031 µs |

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

`XCc` is the only capacitor in the core, so it is the value sweep the spec asks
for. The clamp holds no capacitor.

## From a clean checkout

Set up ngspice and the PDK as in [`../README.md`](../README.md) (PDK commit in
`../pdk.json`, simulator floor in `../toolchain.json`; fleet workers report
their ngspice version in every record). The commands below run from the repo
root. Use `sim/build/` for scratch on a host with a small `/tmp`.

```bash
source sim/env.sh
C=sim/ldo-cmos5l-gate-clamp/campaign.py
python3 $C stage  /tmp/gc dc en step cc base    # new, empty directory
python3 $C submit /tmp/gc dc en step cc base --local --workers 16
python3 $C reduce /tmp/gc <record-id> dc en step cc base

python3 $C select /tmp/gc en step cc base       # writes conv_select.json
python3 $C stage  /tmp/gcv conv
python3 $C submit /tmp/gcv conv --local --workers 16
python3 $C conv-record /tmp/gcv <record-id> /tmp/gc:en,step,cc,base

python3 $C select-refine /tmp/gcv /tmp/gc:en,step,cc,base   # writes refine_select.json
python3 $C stage  /tmp/gcr refine
python3 $C submit /tmp/gcr refine --local --workers 16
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

`submit` defaults to the batch fleet. `submit --local` uses the ngspice on
PATH and verifies local output hashes during reduction. Reduction expects the
entire campaign grid, including all three supply shards when staging with
`--vin`. An incomplete or failing record exits nonzero. Solver settings for
individual retries are recorded in `TRTOL` in `campaign.py`.

Run a single staged unit with `python3 $C probe /tmp/gc <unit-id>`. To reproduce
the resized, unclamped reference DC sweep on the same PDK, use the exact PR
base netlist:

```bash
git show cd33fee851b8735f01dc5d58da27819b23a05c5b:design/sg13cmos5l/netlist/ldo_core_cmos5l.spice > /tmp/resized-base.spice
python3 $C stage /tmp/gc-base dc --netlist /tmp/resized-base.spice
python3 $C submit /tmp/gc-base dc --local --workers 8
python3 $C reduce /tmp/gc-base <base-record-id> dc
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
- `<id>.refine.summary.md` and `<id>.refine-traces/`: the second step cut.

## Results

### Quiescent-current comparison after #33

The 135-corner [resized-base DC record](records/20261231-160200-resized-base.dc.summary.md)
measures 27.2201 µA worst at no load and 27.3631 µA worst at 50 mA. The revised
clamp measures 27.2198 µA and 28.8969 µA on the same grid. At FF / BCS / 125 °C /
2.97 V and 50 mA, the current is 27.3481 µA on the resized base, 31.1664 µA with
the wider reviewed clamp, and 28.8969 µA with the revised clamp. All 270
no-load and full-load values of the revised clamp are below 30 µA.

### Earlier records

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
