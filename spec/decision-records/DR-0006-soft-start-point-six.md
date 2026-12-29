# DR-0006 · The enabled loop at startup point 6

**Status** Proposed process record for issue #5. All measurements are schematic simulations.

**Decision** Keep candidate 2 in the testbench. At 3.63 V, tt/typ, 27 °C, 36 Ω, 0.33 µF and zero ESR, the bare core sustains output ripple with EN held high. Both existing soft starts have the same failure after their ramps finish. Meeting the present window requires correcting the enabled loop at this load, then retesting the charged-output re-enable. Issue #1 owns any decision to change the operating window.

## What the soft start changes

The staged circuits are the production netlist copied as `control.spice` (`c`), the reference ramp in `softstart_core.spice` (`ss`, candidate 1) and the slow bias plus enable kick in `softstart2_core.spice` (`s2`, candidate 2). Each saw the same resistor, both EN profiles and a 1 µs maximum timestep. Paired entries give first start / re-enable.

| EN off | Circuit | VOUT at second edge (V) | Peak VOUT (V) | Peak supply (mA) | Peak pass Vsg (V) | Late VOUT ripple (mVpp) |
|---|---|---:|---:|---:|---:|---:|
| 2 ms | Bare core | <0.001 | 2.501 / 2.484 | 568 / 568 | 3.63 / 3.63 | 71.8 / 68.9 |
| 2 ms | Candidate 1 | <0.001 | 1.848 / 1.848 | 148 / 148 | 2.29 / 2.29 | 72.8 / 74.1 |
| 2 ms | Candidate 2 | <0.001 | 1.848 / 1.848 | 147 / 148 | 2.29 / 2.29 | 72.3 / 72.7 |
| 5 µs | Bare core | 1.164 | 2.501 / 2.402 | 568 / 516 | 3.63 / 3.63 | 71.8 / 69.9 |
| 5 µs | Candidate 1 | 1.177 | 1.848 / 1.848 | 148 / 441 | 2.29 / 3.60 | 72.8 / 74.5 |
| 5 µs | Candidate 2 | 1.173 | 1.848 / 1.883 | 147 / 466 | 2.29 / 3.61 | 72.3 / 71.0 |

Candidate 2 reduces first-start current by 422 mA against the bare core. Its 280.9 µs ramp gives a 66.14 mA bound. Even 100–200 µs before disable and 100–200 µs before the end of the run, it peaks above 145 mA while SSR stays above 3.629 V. Candidate 1 has a 279.7 µs ramp and a 66.15 mA bound. Neither wrapper stays in band within 3 ms at this point. All six initial off-state VOUT readings pass the separate 50 mV check. The CSVs include both settling times, excursions, ramp-derived bounds and off-state measurements. [2 ms results][start] · [5 µs results][quick]

The quick re-enable adds an earlier failure. The supply peak arrives less than 0.7 µs after the second EN midpoint on all three circuits. Candidate 1 already draws 441 mA without candidate 2’s slow bias and explicit kick capacitor. Changing both together does not isolate either device’s contribution. The earlier fleet measurement for candidate 2 was 444 mA with 1.195 V at the edge, versus 466 mA with 1.173 V in this local run. The charged-output peaks differ across runs and both miss by a wide margin. [Matched fleet record][prior]

![Supply current on quick re-enable and output ringing with EN held high][plot]

## Test with EN held high

The AC deck uses the PR #13 feedback injection at the amplifier input, the 36 Ω startup load and a verified operating point near 1.80014 V. A separate closed-loop transient in the same deck starts at the DC operating point. It adds a 1 µA load pulse at 5 µs for 1 µs, then returns to the resistor alone. The 10 ns step cap and second-order Gear method resolve the ripple independently of the startup integration. [Enabled-loop measurements][loop]

| Circuit | First unity crossing (MHz) | First PM (°) | GM (dB) | VOUT ripple at 90–110 µs (mVpp) |
|---|---:|---:|---:|---:|
| Bare core | 1.707 | −17.62 | −3.27 | 68.30 |
| Candidate 1 | 1.707 | −18.03 | −3.33 | 69.00 |
| Candidate 2 | 1.706 | −17.97 | −3.33 | 69.08 |

All three traces have two unity crossings. The all-crossing grader flags both margins as failures and leaves the overall Nyquist class undetermined. Output variation was below 0.5 µVpp on each circuit in the 0.5–4.5 µs window before the pulse. The bare core and both wrappers ring long after the pulse ends, without an EN edge or a reference ramp.

## Settled current and output

Each `dc2` deck pairs the bare core with `softstart2_renamed.spice`, the same candidate 2 with a distinct top-level subcircuit name. It uses matched ideal DC current loads. Supply current excludes that load and includes the 2 µA bias sink. The 45 MOS/resistor/temperature corners at 2.97, 3.30 and 3.63 V give 135 pairs per load. All 270 local pairs produced regulating operating points. [Per-condition DC results][dc]

| Load (mA) | Bare IQ (µA) | Candidate 2 IQ (µA) | Added IQ (nA) | Largest absolute output shift (µV) |
|---|---:|---:|---:|---:|
| 0 | 22.058–24.485 | 22.058–24.485 | −0.0644 to +0.0582 | 75.11 |
| 50 | 22.179–24.655 | 22.179–24.655 | +0.0389 to +0.0960 | 75.14 |

All local comparisons clear the 30 µA and 1 mV limits. The largest shift is at ff/wcs, 125 °C, 3.63 V and 50 mA. The tiny added currents are signed differences between the paired model solutions.

At ss/typ, −40 °C, 2.97 V and 50 mA, an unseeded solve returned 2.226 V for the control and −0.405 V for candidate 2. The new deck seeds both outputs and bias nodes and the charged ramp node for Newton iteration. It tightens the DC tolerances to resolve the current difference. After the solver releases its starting guesses, the outputs are 1.80002831 V and 1.80002814 V. An independent sweep from 0 to 50 mA in 5 mA steps, using the same current load on both circuits, gives 1.80002822 V and 1.80002805 V. Both diagnostic decks and logs are in the [raw archive][raw].

## Remaining decisions and evidence

- The existing fleet gate remains **6/7 in each profile** for candidate 2. The 135-point grid and 24 extension cases remain unrun. A stable core at point 6 would still need a measured quick re-enable below the current and pass-Vsg limits. [Limits][limits] · [Fleet gate][prior]
- Changing only ramp capacitance has already failed at point 6. Across the seven points, 9/14 capacitor cases pass. At 3.30 V the previous candidate-2 AC sweep has 445 numeric misses in each circuit across 810 matched conditions, zero new or removed misses and 365 pairs with both margins ambiguous on both circuits. DR-0003 records the limits of the heavy-load compensation experiment. [Capacitor sweep][css] · [AC comparison][ac] · [DR-0003][dr3]
- The startup Vsg column covers the pass device. The enable pull-up, bias discharge, inverter and switch devices can see the full 3.63 V rail. Their gate stress needs separate verification. [DR-0005][dr5]
- These nine point-6 runs and 270 DC pairs used local ngspice 47 with the pinned PDK. Both staged fleet submissions returned `batch_launch_credentials` and zero submitted jobs. All 279 new results await fleet certification. The archive contains the staged manifests, input decks, model hashes, complete local outputs and both empty fleet receipts. The bench README gives the submission and reduction commands. [Raw archive][raw] · [Bench commands][bench]

[start]: ../../sim/ldo-cmos5l-softstart/records/20261229-205108-2b04562.local.p6start.csv
[quick]: ../../sim/ldo-cmos5l-softstart/records/20261229-205108-2b04562.local.p6quick.csv
[loop]: ../../sim/ldo-cmos5l-softstart/records/20261229-205108-2b04562.local.p6loop.csv
[dc]: ../../sim/ldo-cmos5l-softstart/records/20261229-205108-2b04562.local.dc2.csv
[plot]: ../../sim/ldo-cmos5l-softstart/records/20261229-205108-2b04562.local.point6.png
[raw]: ../../sim/ldo-cmos5l-softstart/records/20261229-205108-2b04562.local.raw.tar.xz
[bench]: ../../sim/ldo-cmos5l-softstart/README.md#reproduce-point-6-and-the-settled-comparison
[limits]: ../../sim/ldo-cmos5l-softstart/LIMITS.md
[prior]: ../../sim/ldo-cmos5l-softstart/records/20261229-163300-b4d4942.summary.md
[css]: ../../sim/ldo-cmos5l-softstart/records/20261229-143400-cda9a4d.css2.csv
[ac]: ../../sim/ldo-cmos5l-softstart/records/20261229-163310-b4d4942.summary.md
[dr3]: DR-0003-load-following-zero-screen.md
[dr5]: DR-0005-soft-start-slow-bias-kick.md
