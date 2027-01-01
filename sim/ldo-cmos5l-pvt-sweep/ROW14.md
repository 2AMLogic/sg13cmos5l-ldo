# Row 14 stability evidence (issue #27)

## Production split-mirror bias

`Rbias` feeds the diode-connected `Mrbd` from VIN. This removes the
`Mrbp` gate-to-drain path that exceeded 3.3 V in shutdown and on enable
and disable. `Mrbd` uses the 0.6 µm minimum HV NMOS gate length and keeps
the earlier width-to-length ratio with twelve 8.5 µm fingers. The bias
sets the resistance of both damping branches.

The high-poly bias resistor uses 36 straight segments, each 380 µm × 0.5 µm.
Its straight stripes occupy 0.00684 mm², or about 0.00930 mm² with the PDK's
0.18 µm minimum spacing and before bends and contacts. The PCell allows
up to 100 bends and this resistor uses 35. Row 15 still requires placement,
routing, and extraction of the complete regulator.

Both loop decks start their DC iteration near regulation and use
`reltol=1e-6 vntol=1e-9 abstol=1e-14`. At TT/Bcs, −40 °C, 3.63 V and
50 mA, the default solver path differed by 180 µV between the two breaks.
The tighter solve preserves the 100 µV operating-point agreement check.

At SS/Bcs, 125 °C and 3.63 V with 1 µF and zero ESR, the 85 µm trial
exceeded the 1.818 V recovery limit. The 102 µm device brings the worst
post-recovery voltage for that 1→50→1 mA step to 1.81720 V.

The [10 GHz nominal grid](records/20270101-doctor38-resistor-bias.row14/20270101-doctor38-resistor-bias.row14.md)
passes all 2,430 points and both intermediate loads. The worst nominal
phase margin is 49.10° and the worst gain margin is 16.74 dB. At 10 GHz,
the largest regulator loop gain is −180.2 dB, and the final decade is
non-increasing at every point. The record retains both loops' traces,
the regulating operating points and all measured crossings.

The width sweeps scale all six on-chip compensation plates together and
cover the full matrix at each scale.

| Capacitor widths | Pass | Miss | Unresolved | Invalid | Worst PM | Worst GM |
|---|---:|---:|---:|---:|---:|---:|
| [Nominal](records/20270101-doctor38-resistor-bias.row14/20270101-doctor38-resistor-bias.row14.md) | 2,430/2,430 | 0 | 0 | 0 | 49.10° | 16.74 dB |
| [0.8×](records/20270101-doctor38-resistor-bias-cc080.row14/20270101-doctor38-resistor-bias-cc080.row14.md) | 2,430/2,430 | 0 | 0 | 0 | 48.37° | 17.47 dB |
| [1.2×](records/20270101-doctor38-resistor-bias-cc120.row14/20270101-doctor38-resistor-bias-cc120.row14.md) | 2,430/2,430 | 0 | 0 | 0 | 49.83° | 16.18 dB |

The [side screen](records/20270101-doctor38-resistor-bias.row14-side/20270101-doctor38-resistor-bias.row14-side.md) ran rows 7–11 and measured
gate stress at every added transistor terminal pair. The worst added-device
stress is 1.35455 V in settled shutdown and 1.63252 V during enable and
disable. The two row 8 misses occur at FS/Bcs, 125 °C, 4.7 µF and zero ESR.
After the rising load step, VOUT dips to 1.78197 V at 3.30 V and 1.78175 V
at 3.63 V inside the recovery window. Both dips reproduce at 50 ns and
25 ns maximum timesteps. The inherited gate-stress and startup limits and
the complete macro layout are still open. The closed-loop 49.95→50 mA
kick settles at 1.798990 V at both 5 ns and 2.5 ns maximum timesteps.

## Archived compact split-mirror compensation at `62d63b1`

The two long high-poly resistors are replaced by long-channel HV NMOS
devices biased in weak inversion. An HV PMOS bias device feeds a
diode-connected HV NMOS referenced to the mirror diode node. This sets the
gate voltage for the two high-resistance NMOS devices. The circuit keeps
the two AC dividers and the gate clamp. The coupling plates are 52 × 10 µm
and the shunt plates are 60 × 48 µm. An 8 × 1 µm high-poly resistor in series
with the amplifier input uses its input capacitance to roll off GHz
feedthrough. It carries essentially no DC current.

The pinned PDK PCell bounding boxes for the four damping transistors,
two pairs of MoM plates and input resistor sum to 7,295 µm² (0.00730 mm²).
`Mrbd` uses nine 9.44 µm fingers. This is unplaced device area. Row 15
still requires the complete routed macro, including the pass device,
protection and soft start, and an extracted replay.

The regulator bench measures the same loaded Middlebrook return ratio at
FB using two current drives and the complex port voltages. For port
admittances Y, the ratio is (Yab − Yba) / (Yaa + 2Yba + Ybb). The reciprocal
DC link adds equal diagonal admittances and subtracts equal cross
admittances, which cancel in that expression. In port-impedance form the
ratio is (Zba − Zab) / (Zaa + Zbb − 2Zba). This computes the small cross
terms directly, avoiding cancellation in the earlier voltage/current
form near its numerical floor. The bench uses ngspice's KLU solver for
the outer run. The regulator-loop ceiling, last-decade rule and limits
are the same as in the 10 GHz records below.

At 500 samples/decade, both review points regulate and retain two
critical-phase crossings. Over 1–10 GHz the gain is non-increasing.
At FF/Typ, 125 °C, 2.97 V, 0 mA, 0.33 µF and 0.5 Ω it falls 26.42 dB
to −189.63 dB. At FS/Bcs, 125 °C, 2.97 V, 0 mA, 4.7 µF and zero ESR
it falls 51.99 dB to −295.30 dB. Both results agree with the 50- and
200-sample replays to 0.001 dB at the ceiling and 0.002° on phase margin.
The closed-loop 49.95→50 mA kick settled at 1.799400 V at both maximum
timesteps in the 80–100 µs window.

### Verification

| Capacitor widths | Nominal points | Pass | Miss | Unresolved | Invalid | Worst PM | Worst GM |
|---|---:|---:|---:|---:|---:|---:|---:|
| [Nominal](records/20270101-doctor38-compact-mirror.row14/20270101-doctor38-compact-mirror.row14.md) | 2430 | 2430 | 0 | 0 | 0 | 48.66° | 16.27 dB |
| [0.8× screen](records/20270101-doctor38-compact-mirror-cc080-screen.row14/20270101-doctor38-compact-mirror-cc080-screen.row14.md) | 198 | 198 | 0 | 0 | 0 | 48.56° | 17.01 dB |
| [1.2× screen](records/20270101-doctor38-compact-mirror-cc120-screen.row14/20270101-doctor38-compact-mirror-cc120-screen.row14.md) | 198 | 198 | 0 | 0 | 0 | 48.42° | 15.72 dB |

The nominal record retains both loops' traces and per-point operating points
and crossings. The simulated source differs from the generated export by a
trailing blank line. Both digests are in the record provenance.

The width screens each use 11 selected PVT/supply corners spanning all
five MOS corners and both review points, with all 18 load, capacitance
and ESR combinations per corner. The full-grid width sweeps are pending.

The [side screen](records/20270101-doctor38-compact-mirror.row14-side/20270101-doctor38-compact-mirror.row14-side.md) compares both designs over all 135 corners.

## Archived split-mirror circuit at `a2bad21`

The review at `9c7450a` identified two circuit defects in this earlier design.

- **The grid was read only to 100 MHz on the regulator loop.** Read to 10 GHz,
  each nominal trace has one more critical-phase crossing. Margins still pass,
  but the review counted 27 no-load points whose gain rises in the final decade,
  which leaves them unresolved. FF/Typ, 125 °C, 2.97 V, 0 mA, 0.33 µF, 0.5 Ω
  also crosses at 2.401 GHz and −163.72 dB. The bench now reads to 10 GHz. The
  [10 GHz nominal record](records/20270101-doctor38-mirror-10g.row14/20270101-doctor38-mirror-10g.row14.md)
  has **2,403 passes, 0 misses and 27 unresolved points**, all unresolved ones
  at 0 mA and 0.5 Ω. It keeps every crossing in its CSV, without trace files.
  A [rerun with both loops' traces](records/20270101-doctor38-mirror-10g-traces.row14/20270101-doctor38-mirror-10g-traces.row14.md)
  (batch job `klt-sim-3aef2a6a74e3`) produced a byte-identical CSV and
  provenance. Its header reports the 10 GHz ceiling; the first record's header
  says 100 MHz, although its data extend to 10 GHz.
  The records further down predate the change and their pass counts cover
  100 MHz only, including the 0.8× and 1.2× width sweeps.
- **The damping resistors do not fit row 15 (< 0.1 mm²).** Rhp1 and Rhp2 each
  request 239 bends; the pinned PDK lists 100 as the maximum. With 0.18 µm
  spacing the straight runs of the two take about 0.124 mm². Splitting each into
  three series sections changes the response: the review measured 44.896° at
  FS/Bcs, 125 °C, 2.97 V, 0 mA, 4.7 µF, 0 Ω, below the 45° limit. The network
  has to be redesigned with the devices that will be drawn.

The side screen's row 8 gate measured only the droop while loaded and the
overshoot after release. It now takes both extremes over both edges
(measurement version 4). The records below are version 3; the review checked
both polarities on their 810 production transients and found at most 79.22 mV.

### Earlier production results

The gate-clamped two-stage amplifier uses AC-coupled feedback through a split
NMOS mirror. The pass gate drives one auxiliary gate and VIN drives the
corresponding gate on the other leg. At DC each gate returns to the mirror
bias. The wider PMOS input pair and larger tail current give the amplifier
more drive during a load step. The Cdiv bypass across Rtop supplies phase
lead. All capacitor instances use integer multiplicities.

| On-chip capacitor widths | Pass | Miss | Unresolved | Invalid | Worst PM | Worst GM |
|---|---:|---:|---:|---:|---:|---:|
| [0.8×](records/20261231-doctor38-mirror-cc080.row14/20261231-doctor38-mirror-cc080.row14.md) | 2396 | 19 | 15 | 0 | 44.06° | 11.87 dB |
| [Nominal](records/20261231-doctor38-mirror.row14/20261231-doctor38-mirror.row14.md) | 2430 | 0 | 0 | 0 | 48.34° | 11.69 dB |
| [1.2×](records/20261231-doctor38-mirror-cc120.row14/20261231-doctor38-mirror-cc120.row14.md) | 2430 | 0 | 0 | 0 | 51.49° | 11.47 dB |

The nominal grid includes 135 corners at each load, capacitance and ESR.
All 405 cases at 0.33 µF and zero ESR pass, as do the two additional 15
and 22 mA cases. The regulator-loop sweep covers 0.01 Hz to 100 MHz. The
local-loop sweep opens Mn3's gate, checks its DC operating point against
the outer bench, and covers 0.01 Hz to 1 GHz at 50 samples per decade.
With a 100 MHz local ceiling, 18 no-load cases at FF/WCS and 125 °C had
a local gain minimum in the final decade. Extending every local trace by
one decade retains those samples and grades all crossings and the new
100 MHz–1 GHz upper bound. Each nominal point has 501 outer and 551 local
samples in the trace archive. For sweeps run in overlapping segments, the
operating-point rows matched and the gain and phase agreed at 100 MHz.

The [side screen](records/20261231-doctor38-production.row14-side/20261231-doctor38-production.row14-side.md) compares the generated production netlist
with the byte-identical gate-clamped base at `51cf252`. Each column uses
135 PVT/supply corners.

| Measurement | Base | Repaired |
|---|---:|---:|
| Worst DC load shift, 0–50 mA | 0.43 mV | 0.49 mV |
| Worst peak load-step excursion | 136.9 mV | 79.2 mV |
| Steps outside the ±1% recovery window | 81/810 | 0/810 |
| Minimum 1 kHz / 100 kHz PSRR, all loads | 53.70 / 27.68 dB | 59.83 / 22.70 dB |
| Maximum enabled / shutdown current | 28.897 / 2.26 µA | 28.672 / 2.26 µA |

The 49.95→50 mA kick at TT/Typ, 27 °C, 3.30 V, 0.33 µF and zero ESR
settled at 1.800090 V at both maximum timesteps. The side screen still
finds gate stress up to 3.662 V and enable overshoot up to
2.102 V. Rows 1 and 13 remain open.

The two 240-stripe damping resistors each use 0.5 µm × 380 µm straight
segments, together 0.0912 mm² of resistor stripes before bends and spacing;
see the open findings above. Extracted parasitics and mismatch remain
unverified.

## Replay

Use ngspice 47 with KLU and the SG13CMOS5L PDK at `f7bca326`. Build the four OSDI
models using the [simulation setup](../README.md). From a clean checkout:

```bash
source sim/env.sh
cd sim/ldo-cmos5l-pvt-sweep
work=$(mktemp -d)
for scale in 1.0 0.8 1.2; do
    python3 row14.py local "$work/loop-$scale" --cc "$scale"
    if [ "$scale" = 1.0 ]; then
        python3 row14_kick.py "$work/loop-$scale"
        python3 row14.py reduce "$work/loop-$scale" "replay-$scale"
    else
        python3 row14.py reduce "$work/loop-$scale" "replay-$scale" --no-traces
    fi
done
python3 row14_side.py local "$work/side" --clamped-baseline
python3 row14_side.py reduce "$work/side" replay --check-reviewed-rows --check-new-device-stress
```

## Archived gate-clamped core at `1ada6f5`

At that reviewed head the production schematic and netlists matched the #36 gate-clamped core. The
inner-loop bench opens the second-stage NMOS gate and leaves its drain at N3D
with Rclamp between N3D and the pass gate. An unexcited replica provides the
DC feedback voltage. At each point the reducer checks the load and compares
the local and outer loop operating points to within 100 µV.

The [nominal loop grid](records/20261231-doctor38-clamped-matched.row14/20261231-doctor38-clamped-matched.row14.md)
on ngspice 47 and pinned SG13CMOS5L models has 1,043 passes, 1,336 misses and
51 unresolved points. Both intermediate-load review cases pass. The worst
nominal phase and gain margins are −42.5° and −11.3 dB, respectively.

The [full side screen](records/20261231-doctor38-clamped-reviewed.row14-side/20261231-doctor38-clamped-reviewed.row14-side.md)
covers all three supplies and finds zero misses for load regulation, quiescent
current and shutdown current. The worst 0–50 mA shift is 0.43 mV. Worst enabled
current above load is 28.897 µA and shutdown current is 2.26 µA. Every load step
stays within the 150 mV excursion limit. At 0.33 µF and 0 Ω, 81 of 135 cases
leave the ±1% band during the recovery window. The TT/Typ 3.30 V, 27 °C
49.95→50 mA transient kick also oscillates at both 5 and 2.5 ns maximum steps.

### Gate-clamped AC-damping trial

The [trial netlist](fixtures/row14-clamped-ac/ldo_core_cmos5l.spice) combines
the split mirror of the earlier AC-damped experiment with the pass-gate
clamp. The Miller zero resistor is shorter and a MoM capacitor across the top
divider leg adds phase lead. The damping branches are AC-coupled, which
removes the direct current paths of the resistive-feedback circuit.

The [nominal trial grid](records/20261231-doctor38-clamped-ac-nominal.row14/20261231-doctor38-clamped-ac-nominal.row14.md)
passes 2,430 of 2,430 points and both intermediate-load regressions. The
worst margins are 47.4° and 16.1 dB. The closed-loop kick settles to 1.800190 V
at both timesteps. The [0.8× width sweep](records/20261231-doctor38-clamped-ac-cc080.row14/20261231-doctor38-clamped-ac-cc080.row14.md)
has 2,414 passes, 15 misses and one unresolved point. The
[1.2× sweep](records/20261231-doctor38-clamped-ac-cc120.row14/20261231-doctor38-clamped-ac-cc120.row14.md)
passes all 2,430 nominal points.

The [trial side screen](records/20261231-doctor38-clamped-ac-reviewed.row14-side/20261231-doctor38-clamped-ac-reviewed.row14-side.md)
shows a 0.47 mV worst DC load shift, 26.891 µA full-load current above load,
and 2.26 µA shutdown current. Peak load-step droop is 125 mV and all 810
steps miss the 20 µs recovery limit. At 50 mA, 57 of 810 cases miss the
100 kHz PSRR target. This trial remains in the fixtures. Row 14 and load-transient recovery were
open on the production circuit at `1ada6f5`.

A [second trial](fixtures/row14-clamped-ac-tuned/ldo_core_cmos5l.spice) reduces
the AC feedback by narrowing each auxiliary mirror leg from 2.5 to 0.68 µm
and retuning its capacitor divider. The
[nominal retuned grid](records/20261231-doctor38-clamped-ac-tuned.row14/20261231-doctor38-clamped-ac-tuned.row14.md)
again passes all 2,430 points and both intermediate loads. The worst margins
are 48.23° and 13.16 dB. Stage this version with `--clamped-ac-tuned`.

The [retuned side screen](records/20261231-doctor38-clamped-ac-tuned.row14-side/20261231-doctor38-clamped-ac-tuned.row14-side.md)
passes all 270 load-step cases at 0.33 µF and stays within the 150 mV peak
limit across the grid. Recovery still misses in 94 of 810 cases at 1 or
4.7 µF. The 100 kHz PSRR limit is missed in 45 of 810 full-load cases.
Width sensitivity was measured for the first trial above.

## Historical resistive-feedback circuit

The simulations use the pinned SG13CMOS5L PDK, ngspice 47, an ideal
1.200 V reference and a 2 µA bias sink. The pass device, output divider and
two-stage amplifier topology are inherited. The schematic at `695d420`
used resistive local feedback around the second stage. Rlocal limits the
gain from the first-stage drain to the pass gate. Rmatch biases the opposite
mirror leg through a diode-connected PMOS. The two series RC paths shape the
local feedback and couple supply changes into the opposite leg. Both MoM
arrays use eight parallel plates each. Rpull connects the pass gate to VIN.

### Results at the reviewed historical head

The [nominal record](records/20261231-doctor38-local-feedback.row14/20261231-doctor38-local-feedback.row14.md)
reports **2,430 passes from 2,430 unique points**. Every operating point
regulated at the requested current. The worst PM was 46.71° and the worst
GM was 14.10 dB. Every trace was non-increasing over 10–100 MHz and the
largest gain at 100 MHz was −89.78 dB. The 15 and 22 mA regressions passed
at 63.76° and 50.18° respectively. The CSV and both loops' traces accompany
the report in the same directory.

The [3.63 V side screen](records/20261231-doctor38-local-feedback.row14-side/20261231-doctor38-local-feedback.row14-side.md)
found regressions outside row 14. With 0.33 µF and zero ESR, the worst
1→50 mA droop increased from 33 to 208 mV against the 150 mV limit. All
45 corners missed the sampled recovery window. Settled shutdown current
reached 8.81 µA, up from 2.26 µA. Enabled supply current less load reached
30.35 µA on the nominal grid, against a limit of 30 µA. At 3.63 V, all
810 PSRR readings cleared both frequency limits. Existing gate-stress and
startup failures remain. No layout, parasitic or mismatch qualification
was performed.

The width sensitivity sweep scales both MoM arrays together. Each run uses the full grid.

| Width | Pass | Miss | Unresolved | Invalid | Worst PM |
|---|---:|---:|---:|---:|---:|
| [0.8×](records/20261231-doctor38-local-feedback-cc080.row14/20261231-doctor38-local-feedback-cc080.row14.md) | 2,430 | 0 | 0 | 0 | 46.30° |
| [1.2×](records/20261231-doctor38-local-feedback-cc120.row14/20261231-doctor38-local-feedback-cc120.row14.md) | 2,430 | 0 | 0 | 0 | 46.55° |

### Local-loop and transient checks

Rlocal gives the local loop negative feedback at DC. The inner bench breaks
the second-stage gate and drives FBAMP from the divider of an unexcited
closed-loop copy at the same load, voltage and bias. This holds the outer
loop open for AC down to DC. The reducer compares the two benches' output,
feedback and pass-gate voltages to within 100 µV and checks the requested
current. It evaluates the double-injection expression in cross-multiplied
form so a zero DC gate current is allowed. The local archive starts with
11 linearly spaced samples from DC to 0.01 Hz, followed by the 501-point
log sweep, including its starting point. The low-frequency samples must
lie in the right half of the return-ratio plane. All local unity crossings
must have positive bracketed margin, all critical crossings must remain below
unity, and the last decade must bound the local gain. The regulator-loop
margin criteria and 100 MHz ceiling are the same as in the preceding review.

The [closed-loop transient regression](row14_kick.py) raises the load from
49.95 to 50 mA in 100 ns at 10 µs, at TT/Typ, 27 °C, 3.30 V, 0.33 µF and
0 Ω. At maximum timesteps of 5 and 2.5 ns the inherited circuit ranged from
1.77279 to 1.83620 V over 80–100 µs. The repaired circuit held at 1.78242 V
to the simulator's printed precision at both timesteps. The regression
checks regulation and a late peak-to-peak excursion below 1 mV.

### Transient completion check

ngspice can end a transient early, exit 0 and still return finite minima and
maxima. Measurement version 3 records the last time of each load-step run
(500 µs) and enable run (4.1 ms), and the side reducer rejects a shortened one.
It also refuses version 1 and 2 stages, which carry no end time. Earlier side
records therefore hold no evidence that their transients finished; reduce
those stages with their original revision.

The [version 3 screen at 3.63 V](records/20261231-doctor38-endtime-363.row14-side/20261231-doctor38-endtime-363.row14-side.md)
reran the inherited and production circuits on the fleet with every transient
reaching its stop time. Production load-step, shutdown-current and
enabled-current misses remain. The 2.97 and 3.30 V supplies were not rerun.

### AC-damped amplifier experiment

The review at `c5e611b` found that the resistive feedback and mirror-bias
branches load the amplifier at DC and continue drawing current in shutdown.
The updated side bench reproduced the 57.29 mV load-induced shift at SS/Bcs,
125 °C and 2.97 V, 8.808 µA shutdown current at FF/Bcs, 125 °C and 3.63 V,
and 30.346 µA enabled current above load at FS/Bcs, 125 °C and 3.63 V.
At SS/Bcs, 125 °C and 3.63 V, the output dropped by 208.37 mV and measured
1.75385 V and 1.88762 V 20 µs after the rising and falling load edges.
The side bench now checks the full recovery window after each edge, validates
the DC load current and reports endpoint regulation and enabled current.

The [test-only amplifier](fixtures/row14-ac-damped/ldo_core_cmos5l.spice)
uses AC coupling into a split first-stage mirror. The pass gate drives the
reference-side half-mirror through a capacitive divider. A matching divider
from VIN drives the other leg to reduce supply feedthrough. High-value
resistors return both control gates to the mirror's diode node at DC.
The second stage retains Miller compensation and uses five bias mirror
units. In the local test the outer feedback path stays closed at DC and
opens for AC. The two injection points must reproduce the outer bench's
operating point.

- The [nominal grid](records/20261231-doctor38-ac-damped.row14/20261231-doctor38-ac-damped.row14.md)
  passed 2,430/2,430, with worst PM 51.37° and GM 11.96 dB. Both intermediate
  loads passed. The worst 0–50 mA output shift was 0.26 mV, all 45 dropout
  baselines were valid, and enabled current above load was at most 25.358 µA.
- The [3.63 V screen](records/20261231-doctor38-ac-damped-363.row14-side/20261231-doctor38-ac-damped-363.row14-side.md)
  measured at most 2.259 µA in shutdown and 114 mV droop at 0.33 µF and
  zero ESR. All 810 PSRR points passed both limits. All 270 load-step cases
  still missed the 20 µs recovery requirement. The no-load enable transient
  peaked at up to 2.640 V and remained above the regulation band at 4 ms.

At `695d420`, the production design used the resistive-feedback circuit. The fixture
captures the stability and DC results while recovery and startup remain open.
The experiment used nominal on-chip capacitor values. Capacitor sensitivity,
layout area and parasitics have yet to be verified for this fixture.

Replay both measurements from the simulation directory after sourcing
`sim/env.sh` from the repository root.

```bash
python3 row14.py local /tmp/row14-ac-damped --ac-damped-amp
python3 row14.py reduce /tmp/row14-ac-damped <record-id>
python3 row14_side.py local /tmp/row14-ac-damped-363 --ac-damped-amp --vin 3.63
python3 row14_side.py reduce /tmp/row14-ac-damped-363 <record-id>
```

The tables below record earlier designs. Their source revision is
`1962a25` for the exact-ESR comparison and `adc9118` for the earlier
replacement experiment.

## Historical exact-zero-ESR replay

| Amplifier | Pass | Margin miss | Unresolved | Invalid | Bounded at 100 MHz |
|---|---:|---:|---:|---:|---:|
| [Inherited Miller](records/20261231-doctor38-miller.row14.md) | 1,070 | 1,340 | 20 | 0 | 2,430 |
| [Replacement amplifier](records/20261231-doctor38-replacement.row14.md) | 2,404 | 0 | 26 | 0 | 2,404 |

The inherited core establishes the last-decade gain bound at all 2,430 grid
points. In-band margins still miss the spec, including at zero load and
0.33 µF / 0 Ω. The worst measured PM is −39.59° and GM is −10.57 dB.
The replacement has no in-band margin miss at the nominal grid loads, but
26 points lack the upper bound, including the previously passing FF/Typ,
125 °C, 3.30 V, 0 mA, 4.7 µF case at exact 0 Ω.

The intermediate-load regression cases use 4.7 µF and exact zero ESR.
Both replayed operating points were within the regulating window.

| Case | Replacement PM | Inherited PM |
|---|---:|---:|
| FF/Bcs, 125 °C, 3.63 V, 22 mA | 38.75° | 62.39° |
| TT/Typ, 27 °C, 3.30 V, 15 mA | 43.18° | 72.78° |

The live row 9 bench verified the operating points for all 810 nominal
full-load cases. The minimum small-signal rejection was 57.81 dB at 1 kHz
and 27.69 dB at 100 kHz. Quiescent current ranged from 23.46 to 27.36 µA.
The loop screen classified 83 of those equilibria as unstable and 37 as
undetermined, which leaves operating PSRR unqualified. The
[full-load CSV](records/20261231-doctor38-row9-full-load.csv.xz) records both
the readings and their loop classifications. At the FF/Bcs, 125 °C, 3.63 V, 0.33 µF zero-ESR load-step
regression point, the inherited amplifier dropped 29.8 mV and the replacement
dropped 347.3 mV.

The shutdown and edge probes include gate-to-source, gate-to-drain and
gate-to-body voltages for every HV transistor in both variants. At TT/Typ,
27 °C and 3.63 V, the replacement's Mdis gate–source and Mbuf gate–drain
measure 3.630 V with EN = 0. The replacement's Mp4 gate–drain reaches 3.476 V
during the edge run at SF/Bcs, 125 °C and 3.63 V. The inherited disable and
start-up gate stress remains open under row 1.

The [3.63 V side-effect screen](records/20261231-doctor38-363.row14-side.md)
covers both amplifier variants across all 45 MOS, resistor and temperature
corners at that supply. The inherited circuit still exceeded the gate-voltage
limit and was outside the load-step recovery band at one of the two sampled
times in 20 of 45 cases for 0.33 µF / 0 Ω. The replacement missed that recovery
screen at all 45 cases.

## Method and replay

The nominal grid crosses five MOS corners, three resistor corners, −40/27/125 °C,
2.97/3.30/3.63 V, 0/1/50 mA, 0.33/1/4.7 µF and 0/0.5 Ω ESR. Each ESR has its
own deck. At 0 Ω the capacitor connects directly to ground. The two
intermediate-load points appear separately from the 2,430 nominal grid points.

The regulator loop runs from 0.01 Hz to 10 GHz at 50 samples per decade
(100 MHz for records before the review at `9c7450a`). The reducer checks every crossing and applies
the PM ≥ 45° and GM ≥ 10 dB limits and the non-increasing last-decade bound.
The earlier inherited amplifier's local Miller loop uses double injection at the
second-stage NMOS gate. The replacement's local loop is broken at the sense
gate and must stay below unity. The operating-point checks cover output and
feedback voltage, pass-gate voltage and load current. The CSV records the
margins, crossings, operating points, ceiling checks and verdicts. The trace
archive contains both loops' gain and phase at the fixed frequency axis.

From the repository root, after installing the pinned PDK and OSDI models
with [the simulation setup](../README.md):

```bash
source sim/env.sh
cd sim/ldo-cmos5l-pvt-sweep
python3 row14.py local /tmp/row14-production
python3 row14_kick.py /tmp/row14-production
python3 row14.py reduce /tmp/row14-production <loop-record-id>
python3 row14_side.py local /tmp/row14-side-production --clamped-baseline
python3 row14_side.py reduce /tmp/row14-side-production <side-record-id> --check-reviewed-rows --check-new-device-stress
python3 row14.py local /tmp/row14-replacement --replacement-amp
python3 row14.py reduce /tmp/row14-replacement <record-id>
```

`run` submits the same decks to the batch fleet. Each stage needs a fresh
directory. Reduction exits 1 if any point misses a margin, is unresolved, or
has invalid evidence. `--cc 0.8` and `--cc 1.2` scale the widths of all six production MoM capacitors together. Use a fresh stage per scale.
New reductions publish all files in one directory under `records/<record-id>.row14/`
or `records/<record-id>.row14-side/`. The side-effect checks publish the
measurements even when a limit fails. `--check-reviewed-rows` gates rows 7
through 11. `--check-new-device-stress` gates the 3.3 V limit for every
gate-to-source, gate-to-drain and gate-to-body pair on devices added relative
to the staged baseline. The report gives each pair's worst corner in
settled shutdown and during enable and disable.
The local runs in the exact-zero-ESR table use nominal
width and ngspice 47.

```bash
python3 row14_side.py run /tmp/row14-side-363 --vin 3.63
python3 row14_side.py reduce /tmp/row14-side-363 <record-id>
```

`fixtures/pre-row14/` is the frozen inherited core used by the zero screen
and optional historical row 9 replay. `fixtures/row14-replacement/` is the
replacement netlist reviewed at `adc9118`. Standard row 9 always stages the
live design unless historical replay is requested. Both row 14 runners accept
`--resistive-amp` to replay `695d420` and `--clamped-ac-trial` to stage the
clamped AC-damping experiment. The width sweep scales XCc, the four damping
capacitors and the divider bypass together in the clamped trial and production
design. `--clamped-baseline` uses the unmodified `51cf252` netlist as the
comparison column in the side screen.

## Earlier replacement-amplifier results

The table records the earlier replacement-amplifier campaign. Its 0 Ω cells
used a 1 µΩ series resistor. At 100 MHz, 24 sampled points lack the sweep-ceiling
bound. The exact-zero-ESR replay above supersedes these verdicts.

| XCc width | read to | pass of 2,430 | worst PM | worst GM | record |
|---|---|---|---|---|---|
| nominal | 100 MHz | 2,406 (24 unresolved) | 45.5 deg | 14.4 dB | [20261231-161635-cd33fee](records/20261231-161635-cd33fee.row14.md) |
| nominal | 10 GHz | 1,285 (1,145 unresolved) | 45.5 deg | 14.4 dB | [20261231-165421-b2db3d6-10g](records/20261231-165421-b2db3d6-10g.row14.md) |
| nominal | 10 MHz, **withdrawn** | 2,430 | 45.5 deg | 14.4 dB | [20261231-161635-cd33fee-10meg](records/20261231-161635-cd33fee-10meg.row14.md) |
| x 0.8 | 10 MHz, **withdrawn** | 2,395 (35 miss) | 41.9 deg | 14.8 dB | [20261231-161635-cd33fee-cc080](records/20261231-161635-cd33fee-cc080.row14.md) |
| x 1.2 | 10 MHz, **withdrawn** | 2,417 (13 miss) | 43.4 deg | 14.2 dB | [20261231-161635-cd33fee-cc120](records/20261231-161635-cd33fee-cc120.row14.md) |

The 10 MHz readings were chosen after seeing the 100 MHz result and discard
measured critical-phase crossings (for example at 98 MHz), so they certify
nothing. The records are kept. The `--ceiling-hz` option that produced them is
removed; it exists at commit `71b9e93`.

Extending the sweep to 10 GHz (run with `row14.py` at commit `b2db3d6`, traces
not archived) does not settle the bound: loop gain at the new ceiling is at most
-192 dB, but it is not non-increasing over 1..10 GHz at 1,145 points. The cause
of the high-frequency behaviour has not been investigated. The committed bench
reads to 100 MHz. The capacitor sweeps have no 100 MHz or 10 GHz reading.

### Replacement circuit

The pass device, divider and enable devices of the core are unchanged. Inside
`ldo_erramp_cmos5l` the experiment replaced the two-stage Miller amplifier with:

- a single-stage mirror OTA with its transconductance divided by 6;
- a PMOS source follower that drives the pass gate, so the gate pole stays high;
- one series R-C from the OTA output to VIN. Its resistor is mainly a PMOS
  (`Mz`) whose gate follows a copy of the load current, so the zero moves up
  with the output pole. At no load it is very large;
- extra follower current at load (`Mad`), from the same copy.

At 0 mA the output pole is a few hertz. The series-resistance screen in
DR-0003 found that increasing the resistor could destabilise the amplifier's
local loop before meeting the regulator-loop margins.

The replacement topology uses 3.3 V MOSFETs, `rhigh` and MoM capacitors. It has
three 170 × 29 µm compensation plates. The inherited amplifier has one
170 × 24 µm plate.

### Earlier side effects

Screen over the same 135 PVT/supply corners, before and after:
[20261231-161635-cd33fee side effects](records/20261231-161635-cd33fee.row14-side.md).

- **Row 8 (load step) gets much worse.** The old amplifier stayed within a 150 mV
  peak; the new one reaches about 350 mV droop at 0.33 uF and misses the 20 us
  recovery in every run. The OTA slews its capacitor with under 1 uA.
- **Row 9 (PSRR) regresses at 50 mA**: some points fall below 50 dB at 1 kHz and
  20 dB at 100 kHz. The old core passed all of them in this screen.
- **Row 10 (quiescent current) is missed at 50 mA**: 34 to 49 uA against
  < 30 uA. At 0 mA it is 18 to 22 uA.
- **Row 13 (startup)** overshoot is lower than before and still exceeds 2 %.
- **Row 1**: gate voltages in the off state were not screened. During the enable
  run one pair (`Mp4`, drain to gate) reaches 3.48 V, above the 3.3 V rating.
  Row 1 was already open for the inherited devices.

No mismatch Monte Carlo was run. The load-current copy (0.5 um sense device
against 2800 um) and the 9:2 mirror are untested against it, and so is the
margin above 45 deg. No layout or parasitics.
