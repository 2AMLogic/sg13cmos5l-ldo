# Load release with and without the amplifier soft start

**Both circuits exceed 150 mV and 20 µs.** The [270 integrated cases](../20270101-clamp-soft-start/loadstep.csv)
showed no peak misses at 100 ns with release at 250 µs. That result depends
on the timestep and the instant of release. The [control grid](../20270101-settled-clamp/clamp-only-loadstep.csv)
used the same settings. [Row 8](../../../../spec/target-spec.md) remains open.

The [paired measurements](matched.csv) cover the eight corners where
either circuit missed a falling-edge limit with either reference in those
grids. All use VIN = 3.30 V, 0.33 µF and zero ESR. The load rises from 1
to 50 mA at 50 µs and falls to 1 mA at the stated release time. Each edge
takes 1 µs. The ideal 1.200 V reference and the pinned bandgap run in the
same deck. The control has the pass-gate clamp. The integrated circuit
adds the amplifier soft start.

## Fixed release at 250 µs

At ff/wcs, −40 °C with the ideal reference, **only the integrated circuit
misses the peak limit at all three finest steps**. At tt/wcs the same
comparison goes the other way. Both circuits miss recovery at both corners
at those three steps. These are matched results for a specific stimulus.

| Maximum step (ns) | ff/wcs control (mV) | ff/wcs integrated (mV) | tt/wcs control (mV) | tt/wcs integrated (mV) |
|---:|---:|---:|---:|---:|
| 100 | 140.09 | 130.33 | 57.04 | 144.76 |
| 50 | 148.12 | 62.10 | 66.68 | 95.12 |
| 25 | 101.44 | 115.32 | 79.27 | 88.73 |
| 12.5 | 103.21 | **153.34** | **153.86** | 134.74 |
| 6.25 | 99.23 | **151.71** | **157.49** | 139.07 |
| 3.125 | 100.49 | **152.01** | **157.98** | 140.01 |

At sf/wcs, −40 °C with the bandgap, halving the step from 100 to 50 ns
changed the peak from 70.29 to 76.75 mV on the control and from 148.77
to **157.17 mV** on the integrated core. At 25 ns the same peaks were
71.88 and 77.07 mV. The integrated miss at 50 ns did not persist through
that refinement.

## Release phase

The high-load output is already oscillating. At ff/wcs, −40 °C with
the ideal reference and a 6.25 ns step, the last 20 µs before the nominal
release span 141.52 mV on the control and 141.62 mV on the integrated
core. The peak is the largest absolute departure from the last sample
strictly before release. Moving the release changes that baseline and the
state of the regulator. Equal release times need not give equal phases.

The following pairs use a 6.25 ns step at −40 °C. The change in the
ff/wcs bandgap result between adjacent release times illustrates why a
single phase cannot establish which circuit has the larger worst case.

| Corner | Reference | Release (µs) | Control (mV) | Integrated (mV) |
|---|---|---:|---:|---:|
| ff/wcs | Ideal | 250 | 99.23 | **151.71** |
| ff/wcs | Ideal | 250.4125 | 116.69 | 115.99 |
| ff/wcs | Ideal | 251.44375 | **165.77** | **153.95** |
| ff/wcs | Bandgap | 250.20625 | **158.21** | 147.79 |
| ff/wcs | Bandgap | 250.4125 | 143.22 | **162.29** |
| sf/wcs | Ideal | 250.825 | 117.27 | **160.77** |
| sf/wcs | Bandgap | 250 | 120.41 | 121.01 |
| sf/wcs | Bandgap | 251.03125 | **169.52** | **162.19** |
| fs/wcs | Ideal | 250.4125 | **155.29** | **150.83** |

The largest sampled integrated peaks were 160.77 mV with the ideal
reference and 162.29 mV with the bandgap. At the 251.03125 µs sf/wcs
release both bandgap-fed circuits also missed the recovery limit,
taking 38.92 µs on the control and 39.51 µs with soft start.

## Recovery

The joint reducer measures the last excursion beyond ±18 mV of the
mean output over the final 20 µs. An excursion in that final interval
counts as failure to settle. The 200 µs observation window always starts
at the actual release.

At 250 µs the four apparent recovery regressions on the 100 ns grid
all changed classification at 25 ns. The times below are in µs at −40 °C.

| Corner | Reference | Control, 100 ns | Integrated, 100 ns | Control, 25 ns | Integrated, 25 ns |
|---|---|---:|---:|---:|---:|
| tt/typ | Bandgap | 0.35 | **22.98** | 7.16 | 11.41 |
| ff/wcs | Bandgap | 3.62 | **31.56** | **25.29** | **29.66** |
| ss/wcs | Bandgap | 4.82 | **22.15** | **20.84** | **24.71** |
| sf/wcs | Ideal | 0.45 | **23.49** | **34.56** | **26.69** |

At tt/typ, −40 °C with the bandgap, the control
and integrated times were 18.59 and 20.55 µs at 6.25 ns, and 19.39 and
21.30 µs at 3.125 ns. Delaying release by 1.03125 µs at 6.25 ns put
both outside the limit at 22.52 and 21.19 µs.

Two ideal-reference recovery regressions persist at **all three finest
steps** with release at 250 µs and −40 °C. At fs/wcs only the control
misses at those same steps. Each cell gives control → integrated in µs.

| Corner | 12.5 ns | 6.25 ns | 3.125 ns |
|---|---:|---:|---:|
| fs/typ | 17.74 → **21.13** | 18.39 → **21.39** | 18.78 → **21.53** |
| ss/wcs | 19.71 → **24.13** | 17.67 → **22.29** | 17.53 → **22.03** |
| fs/wcs | **22.01** → 14.46 | **23.62** → 16.38 | **23.95** → 16.65 |

At 6.25 ns, delaying release by 0.4125 µs put both circuits inside
the limit at fs/typ and ss/wcs. The regressions apply to specific
release times. They do not establish a worse maximum across all phases.

## Coverage and replay

The sweep halves both `tran` timestep arguments from 100 to 3.125 ns.
At 6.25 ns it also delays release by 0.4125, 1.03125 and 1.44375 µs.
At cold ff/wcs and sf/wcs it uses all seven delays in 0.20625 µs
increments through 1.44375 µs. These samples do not bound every phase
or replace the full supply and capacitor grid.

Each of the 80 matched pairs produces two rows in [matched.csv](matched.csv).
`high_pp_mv` is the peak-to-peak output during the last 20 µs at 50 mA.
`peak_mv` and `recover_us` measure the falling edge. The two miss columns
identify the circuit or circuits outside each limit at that setting.
The case ID identifies the deck and its results directory in each archive.

The [control archive](control-raw.tar.xz) and [integrated archive](integrated-raw.tar.xz)
contain the effective decks, core netlists, KLT receipts, logs, full
waveforms and input hashes. The control comes from `0f6e557b` and the
integrated netlist from `0d644f8e`. The [pinned models and compiled binaries](../20270101-clamp-soft-start/provenance.json)
match the original sweep. Use ngspice 47, GNU tar with zstd and xz, and
the [joint-bench setup](../../README.md#first-start-replay-for-issue-30).

From the repository root, regrade the archived results in a fresh directory.

```bash
source sim/env.sh
bench=sim/ldo-cmos5l-joint-bandgap
archive=$bench/records/20270101-loadstep-refinement
work=sim/build/regrade-loadstep
python3 "$bench/loadstep_refine.py" stage "$work"
tar -xJf "$archive/control-raw.tar.xz" -C "$work"
tar -xJf "$archive/integrated-raw.tar.xz" -C "$work"
python3 "$bench/loadstep_refine.py" reduce "$work" "$work/record"
cmp "$work/record/matched.csv" "$archive/matched.csv"
```

For a fresh simulation, use a new work directory and replace the two
extraction commands with this loop. The reducer checks each receipt
against the expected deck, circuit, model inputs and waveform before
pairing the results.

```bash
for core in control integrated; do
  klt sim "$work/$core/loadstep0.request.json" --backend local-parallel \
    --max-workers 4 -o "$work/$core/results" --format json > "$work/$core/report.json"
done
```
