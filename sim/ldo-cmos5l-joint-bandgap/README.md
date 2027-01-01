# ldo-cmos5l-joint-bandgap

The regulator core with the real
[`sg13cmos5l-bandgap`](https://github.com/2AMLogic/sg13cmos5l-bandgap) as its
reference (issue #6). Every figure is **simulated**, at schematic level.

| Path | What |
|---|---|
| `run.py` | Renders decks, checks the bandgap hash, submits to the batch fleet |
| `reduce.py` | Raw outputs to `records/` |
| `testbench/` | Bench templates (`head.spice.tmpl` is shared) |
| `first_start.py`, `gate_stress.py` | Startup grading; 3.63 V gate stress of the soft-start devices |
| `loadstep_refine.py` | Matched timestep and release-time sweep of the limiting load steps |
| `trim_study.py` | Ideal trim applied to the Monte Carlo parts |
| `records/` | Append-only results |

```bash
source sim/env.sh
cd sim/ldo-cmos5l-joint-bandgap
python3 run.py stage  /tmp/joint                 # render every deck
python3 run.py probe  /tmp/joint dc-tt-typ-27c-330   # one unit, local ngspice
python3 run.py submit /tmp/joint                 # all benches, batch fleet
python3 run.py reduce /tmp/joint <record-id>     # write records/<record-id>.*
```

## First-start replay for issue #30

With the amplifier soft start and the pass-gate clamp from #31, all 90
ideal-reference first starts pass at 3.30 V, no load, 1 µF and zero ESR.
Worst peak is 1.8074925 V, and latest settling is 58.58 µs. The
[integrated-circuit record](records/20270101-clamp-soft-start/README.md)
includes the DC, loop-gain, PSRR and load-step grids. The 100 ns load-step
grid missed peak violations revealed by the [timestep and release-time sweep](records/20270101-loadstep-refinement/README.md).
The [settled mismatch
and transient stress record](records/20270101-settled-clamp/README.md) covers
the seven soft-start devices on the same circuit.
The [earlier line-step record](records/20261231-line-step/README.md) used
the core before the pass-gate clamp.

From the repo root, install the pinned PDK and compiled models using the
[simulation setup](../README.md#from-a-clean-checkout). The local deck runner
is KLT at the commit in [layout/toolchain.json](../../layout/toolchain.json).
Install KLT in a fresh Python environment with `uv`.

```bash
uv venv sim/build/klt-env
uv pip install --python sim/build/klt-env/bin/python \
  'git+https://github.com/2AMLogic/klayout-tools@a14b44f112950352b0c3ee8b27615917e21b952c'
export PATH="$PWD/sim/build/klt-env/bin:$PATH"
```

Use a fresh work directory for each run. These commands stage the historical
decks, simulate all 90 locally, and write the per-case CSV and compressed
ngspice traces under `sim/build/first-start/record/`. On a shared dispatch
host, use `--backend batch --wait-for-capacity 600` instead of
`--backend local-parallel --max-workers 6`.

```bash
source sim/env.sh
python3 sim/ldo-cmos5l-joint-bandgap/run.py stage sim/build/first-start first-start
mkdir sim/build/first-start/results
klt sim sim/build/first-start/startup0.request.json --backend local-parallel \
  --max-workers 6 -o sim/build/first-start/results --format json \
  > sim/build/first-start/results/report.json
python3 sim/ldo-cmos5l-joint-bandgap/first_start.py sim/build/first-start \
  sim/build/first-start/record
```

Use a separate work directory for each gate-stress campaign. Stage it with
`gate_stress.py stage <work> [mode]`, run KLT on its `startup0.request.json`
as above, then run `gate_stress.py reduce <work> <record> [mode]`.

| Mode | Gate-stress stimulus |
|---|---|
| default | Enable and disable at 3.63 V |
| `--line` | Start in regulation at 2.97 V with EN tied to VIN, then raise VIN to 3.63 V in 5 ns |
| `--hold` | Hold disabled at 3.63 V for 200 ms |
| `--long` | Hold disabled for 100 s at cold and room temperatures |
| `--refoff` | Switch off the reference supplies before or during disable |

For settled disabled operating points, stage both KLT requests with
`gate_settled.py stage <work>`. Run each into its own results directory, then
grade with `gate_settled.py reduce <work> <record>`.

```bash
for campaign in "$work" "$work/cold-check"; do
  mkdir -p "$campaign/results"
  klt sim "$campaign/startup0.request.json" --backend local-parallel --max-workers 6 \
    -o "$campaign/results" --format json > "$campaign/report.json"
done
```

At −40 °C, each nominal point and each mismatch draw gets two static solves
with identical seeds. The primary Newton voltage tolerance is 1 mV (1.5 mV at
the slow/slow MOS corner). The second solve uses 2 mV. The reducer
requires agreement within 1 mV on every recorded voltage and the same 3.3 V
verdict for every device in both cores. All temperatures use `gmin=1e-18`,
`abstol=1e-15`, `reltol=1e-5` and disable transient operating-point fallback.

Both reducers require each KLT `results/<case>/unit.json`, its output, and the
original staged inputs. Keep the whole work directory until reduction. A
single-case solver retry can replace the failed unit in a batch result. For
example, from the bench directory with `$work` pointing to a staged hold
campaign and `$case` to its failed case ID, run the following commands.

```bash
python3 gate_stress.py retry-gear "$work" "$case" --hold
klt sim "$work/$case.gear.request.json" --backend local -o "$work/results" \
  --format json > "$work/$case.gear.report.json"
python3 gate_stress.py reduce "$work" "$work/record" --hold
```

KLT writes the retry receipt under the original case ID. The CSV identifies
the effective deck and its digest for each trace. Reduction retains each Gear
deck under the record alongside that CSV.

## Historical result (record [20261229-045414-751b8a4](records/20261229-045414-751b8a4.summary.md))

Against the draft limits in the repo README. Simulated.

| row | with the real bandgap |
|---|---|
| Output at 45 corners | inside +/-2 %: 1.782 to 1.798 V (ideal reference 1.800 to 1.8005 V) |
| Output with mismatch and process draws | **miss**: 1210 of 2000 parts outside +/-2 % untrimmed; sigma 70 mV, of which the regulator is 7.7 mV |
| Quiescent current | regulator 20.0 to 22.6 uA (< 30), bandgap 19.4 to 40.7 uA, bias 2 uA |
| PSRR 1 kHz > 50 dB | met at 1 and 50 mA (worst 51.6 dB). **Miss** at no load: 103 of 810 points (ideal reference 34), worst 41.5 dB |
| PSRR 100 kHz > 20 dB | met (worst 27.3 dB) |
| PSRR at DC (no limit) | worst 53.8 dB joint, 73.4 dB ideal |
| Startup, overshoot <= 2 % | **miss**, with the real and the ideal reference; at no load the output stays high (up to 2.18 V). Monotonicity misses in 2 of 90 (together, 50 mA; real reference only) |
| Load step, 1 to 50 mA | **miss** at 0.33 uF, ESR 0 (peaks to 173 mV; rising edge never settles in 31 of 45 corners, ideal 30); met at every other C and ESR |
| Reference pin | no DC current; under 36 fF; under 2 mV kick in the load step |

Trim the reference would need:
[record](records/20261229-045414-751b8a4.trim.md), sent as
[sg13cmos5l-bandgap#340](https://github.com/2AMLogic/sg13cmos5l-bandgap/issues/340).
Bias source: [record](records/20261229-045414-751b8a4.bias-source.md).

## The joint netlist

`design/reuse/sg13cmos5l-bandgap/bandgap_top.spice` is a byte copy of the
bandgap's netlist at the commit in [`reuse.lock.json`](../../reuse.lock.json).
`run.py` refuses to stage if its sha256 differs. The export leaves the top
`.subckt` commented out, so `run.py` writes a wrapped copy that changes those
two lines and drops `.end`. No device card changes. The resistors' substrate
node is the global `sub!`, tied to 0 V.

Outside the Monte Carlo both netlists are used as committed. For the Monte
Carlo a generated bandgap copy adds `mm_ok=1` to each MOS and resistor card,
and the control copy of the regulator sets `mm_ok=0`. The full diff is
`netlist-diffs.patch` in each record's raw archive.

## Benches

| Bench | What | Grid |
|---|---|---|
| `dc` | VOUT and supply currents, one ammeter per block, bandgap-fed (J) and ideal 1.2 V (I) in one deck. Also two bias-source study circuits | 45 corners x VIN 2.97/3.30/3.63, loads 0/1/50 mA |
| `psrr` | J and I, and VIN to VREF; capacitance into the reference pin | 45 x VIN x ESR 0/0.5, loads 0/1/50 mA, C 0.33/1/4.7 uF, at 1 Hz / 1 kHz / 100 kHz |
| `startup` | Supply first then enable, and both together | 45 x 2 orders x 10/200 us ramp x no load/36 ohm, VIN 3.30 |
| `loadstep` | 1 to 50 mA and back, 1 us edges, with the reference pin | 45 x C 0.33/1/4.7 uF x ESR 0/0.5, VIN 3.30 |
| `mc` | Draws by `reset` with `setseed`, 100 per deck | see the record |

Corners: MOS tt/ff/ss/sf/fs x res typ/bcs/wcs x -40/27/125 C, the same 45 as
`ldo-cmos5l-pvt-sweep`. `cornerPNP.lib` takes the section with the resistor's
name.

## Method notes and limits

- **Bias sink.** DC, PSRR, load step and Monte Carlo use an ideal 2 uA sink.
  Startup uses a sink that fades to zero below 0.2 V on its node, so it draws
  nothing from an unpowered pin.
- **Monte Carlo MOS section.** The PDK has no MOS section with both global and
  per-device terms. `run.py` generates `mos_tt_stat_mm` from `mos_tt_stat` by
  swapping in the mismatch device library.
- **Missing mismatch terms.** `pnpMPA` has no per-instance mismatch model, so
  the bandgap's bipolar matching is not in any draw. Statistical sections exist
  at typ only. No layout gradients or parasitics. The 2 uA sink does not vary.
  The MoM capacitor has one value (no effect at DC).
- No phase margin is measured here. The joint loop differs from the
  ideal-reference loop only by the reference's output impedance on a gate.
