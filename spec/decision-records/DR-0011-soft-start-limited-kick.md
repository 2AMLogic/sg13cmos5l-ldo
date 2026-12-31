# DR-0011 · Limit the re-enable kick and retune the enabled regulator

**Decision.** Select candidate 7 for the test-only soft start in issue #5. It passes both seven-point profiles, all 159 wider startup cases and all 270 matched settled comparisons. It adds zero numerical regulator-loop misses and removes 168 relative to the bare core on the verified divider measurement. The 272 inherited misses and the ambiguous margin verdicts below limit the regulator's characterized operating range.

The selection is tied to the [original matched bare core](../../sim/ldo-cmos5l-softstart/fixtures/dr0011/ldo_core_cmos5l.spice) from revision `45e89d0831a7d59d5a783ade1b685dfe9588b0de` and the [qualified candidate 7 netlist](../../sim/ldo-cmos5l-softstart/softstart7_core.spice). The row 9 divider and compensation resize in issue #29 requires fresh qualification when integrated with soft start.

## Circuit and rejected options

Candidate 7 retains candidate 6's buffered shutdown clamps and residual-output kick. The smaller 40 µm square ramp capacitor follows the feedback divider faster while EN is low. Lengthening the charging PMOS from 20 to 44 µm reduces the enabled charging current. The kick capacitor now has an 8 µm side. An NMOS in its output-sampling path, with gate tied to VREF, limits the voltage applied to its bottom plate when the output retains charge. This device carries the kick capacitor's charging current. [Test-only circuit](../../sim/ldo-cmos5l-softstart/softstart7_core.spice)

Candidate 5 missed the regulation floor at the falling EN crossing and exceeded startup limits at 55 grid and seven extension conditions. Candidate 6 passed the startup sweeps but introduced 22 matched regulator-loop misses and left VOUT as high as 143.77 mV when disabled at hot no-load. Candidate 7 reduces the capacitor across the upper feedback resistor from 100 to 20 µm per side and lengthens the load-sense PMOS from 1.4 to 4.7 µm. A 0.5 µm wide, 20 µm long NMOS on the existing inverted enable discharges output leakage while disabled. [Candidate 5](DR-0009-soft-start-nmos-reset.md) · [Candidate 6](DR-0010-soft-start-output-kick.md)

## Startup and quick re-enable

Candidate 7 passed 7/7 with 2 ms off and 7/7 with 5 µs off. The bare control passed 0/7 in each profile. The two profiles retained the original 0.5 µs timestep cap at points 2 and 3 and 1 µs elsewhere. At 1 mA the three re-enable excursions were 0.116, 0.164 and 0.281 mV with 2 ms off, and 0.0054, 0.0032 and 0.0011 mV with 5 µs off. Peak VOUT on the initial disabled plateau was 0.136 mV across the seven points. [2 ms measurements](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-primary.seven7.csv) · [5 µs measurements](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-primary.quick7.csv)

| Point 6 at 3.63 V, tt/typ/27 °C, 36 Ω, 0.33 µF, zero ESR | 2 ms off | 5 µs off |
|---|---:|---:|
| Peak supply current, first start / re-enable (mA) | 50.13 / 50.13 | 50.13 / 61.29 |
| Measured first-start ramp (µs) / current bound (mA) | 214.50 / 66.96 | 214.50 / 66.96 |
| VOUT peak, first start / re-enable (V) | 1.800145 / 1.800145 | 1.800145 / 1.800145 |
| Settling, first start / re-enable (µs) | 260.65 / 260.62 | 260.65 / 93.20 |
| Graded excursion, first start / re-enable (mV) | 0.000265 / 0.000265 | 0.000265 / 0.000000 |
| Maximum pass Vsg, first start / re-enable (V) | 1.371 / 1.371 | 1.371 / 1.926 |
| VOUT at second rising EN half-supply crossing (V) | −0.00000010 | 1.186566 |
| VOUT at first falling EN half-supply crossing (V) | 1.800057 | 1.800137 |

At point 6 the quick re-enable current has 5.67 mA headroom under the candidate's measured-ramp bound. VOUT drops another 29.98 mV as the pass gate wakes. The quick-profile clause measures downward excursion from the post-edge minimum. The 2 ms clause covers the full window through the falling EN crossing. [Grading limits](../../sim/ldo-cmos5l-softstart/LIMITS.md)

At 0.8× and 1.2× nominal ramp-capacitor area, each seven-point 2 ms run passed 7/7. At point 6 the measured ramps were 175.86 and 262.64 µs. Re-enable peaks were 50.26 and 50.06 mA against bounds of 67.72 and 66.33 mA. Only the ramp capacitor changes in these sweeps. [Sensitivity measurements](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-primary.css7.csv)

## Enabled point-6 regulator

The divider-top return ratio measures 51.43° PM and 13.10 dB GM with a single unity crossing at 986.5 kHz. Both margins pass. The late 90–110 µs closed-loop load-pulse ripple is 0.00 mVpp at the recorded precision. The matched bare regulator measures −16.03° / −3.63 dB and 68.30 mVpp. The resistor, feedforward capacitor and residual-output sensor are on the sensing side of the break. The output discharger and load stay on VOUT. [Divider return ratio and ripple](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-primary.p6return7.csv)

At the amplifier input the voltage-only probe gives 52.98° / 12.40 dB. Its 10 GHz endpoint reaches −21.07 dB with an unbounded high-frequency tail, so both verdicts are ambiguous on that probe. The two-injection divider measurement combines the voltage and current ratios at the same regulated bias. Its tail meets the ceiling test and the Nyquist verdict is stable. [Voltage probe](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-primary.p6loop7.csv)

## Startup across corners

All 135 grid and all 24 extension cases passed. Maximum whole-run pass-device Vsg was 1.042 V in the grid and 1.667 V in the extensions. Grid first-start settling ranged from 245 to 276 µs. The least grid current headroom was 1.40 mA at sf/bcs, 125 °C, 3.63 V, with 10.76 mA against 12.16 mA. All cases met the separate initial disabled-plateau limit, including the four hot no-load extensions. Maximum off-state VOUT was 34.99 mV. The CSVs give each case's Vsg and verdict. [135 grid points](../../sim/ldo-cmos5l-softstart/records/20261230-0906-a049169-refinedwide.grid7.csv) · [24 extensions](../../sim/ldo-cmos5l-softstart/records/20261230-0906-a049169-refinedwide.ext7.csv)

On the initial grid, ngspice stopped at 7.00059 ms on the falling EN edge at ff/typ/−40 °C, 2.97 V. The other 134 points passed. At the interrupted condition, independent 0.5 µs and 0.25 µs max-step runs agreed on both current peaks to within 0.1 µA. The final grid uniformly tightened the transient truncation-error setting to `trtol=3` and retained the 1 µs timestep cap. The interrupted trace and simulator error are retained with the initial results. [Initial grid](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-wide.summary.md) · [Initial simulation evidence](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-initial-attempts.tar.xz)

## Matched regulator-loop comparison

At VIN 3.30 V the divider return-ratio bench measured both circuits at each of 810 combinations of MOS, resistor and temperature corners, 0/1/50 mA current-sink loads, 0.33/1/4.7 µF capacitors and 0/0.5 Ω ESR. All 1,620 decks produced complete 1 Hz–10 GHz traces. Both AC operating points in every deck were in regulation at the requested current. Applying the same numerical 45° PM and 10 dB GM thresholds gives 440 misses for the bare core and 272 for candidate 7. **Zero new misses and 168 removed.** At the 48 conditions that were new numerical misses on candidate 5's historical probe, candidate 7's divider PM ranged from 47.71° to 84.04° and GM from 14.73 to 40.08 dB. Forty-four received two passing verdicts and four received two ambiguous verdicts. [All matched rows and reasons](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-returns.return7.csv) · [Candidate 5 comparison](../../sim/ldo-cmos5l-softstart/records/20261230-051758-14aa769-lg.summary.md)

The formal classifier also checks frequency resolution and whether the high-frequency tail is bounded. Candidate 7 has at least one ambiguous margin in 281 conditions, the bare core in 40. Of the 348 bare-core pass/pass conditions, candidate 7 keeps 213 pass/pass and receives 135 ambiguous/ambiguous. In those 135 the 10 GHz gain lies between −154.47 and −139.09 dB, but the tail fails the ceiling test. The candidate's 272 numerical misses all occur at conditions already missed by the bare core. These results limit the claim to the tested startup function and the reported relative margin comparison. [Matched counts](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-returns.summary.md)

The historical amplifier-input comparison reports 329 numerical misses against 445 on its archived bare control, with five new and 121 removed. On both circuits both margins are ambiguous in 350 pairs. The five new rows all use 50 mA, 4.7 µF and zero ESR. Repeating those exact decks with `set keepopinfo` and printing the final AC operating point reproduced each original gain/phase file byte for byte. Their VOUT biases ranged from −0.5422 V to −0.4245 V. Those five PM values describe a nonregulating solution. At the same five conditions the verified divider measurement gives 54.43–59.74° PM and 35.33–38.01 dB GM, with both verdicts passing throughout. [Historical probe results](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-lg.summary.md) · [Matched divider data](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-returns.return7.csv)

## Amplifier inner loop

The two-injection bench measures return ratio at the XMn3 gate. DC feedback stays closed while both the FB and ramp-input feedback paths are opened at AC. The 1 Hz–100 GHz sweep gives the following crossings at the three requested conditions. At points 6 and 7 the trace has no critical-phase crossing in that band, so the measurement supplies no finite gain-margin value.

| Condition at 3.63 V | Unity crossings | PM | GM | Encirclements of −1 | Winding verdict |
|---|---|---:|---:|---:|---|
| Point 6, 36 Ω / 0.33 µF / zero ESR | 99.71 Hz, 2.881 MHz | 68.90° | No crossing | 0 | Stable |
| Point 7, 36 Ω / 4.7 µF / 0.5 Ω | 99.72 Hz, 2.877 MHz | 69.03° | No crossing | 0 | Stable |
| ff/wcs/−40 °C, 5 mA / 0.33 µF / zero ESR | 132.16 Hz, 1.230 MHz | 55.36° | 34.30 dB at 28.73 MHz | 0 | Stable |

All 360 conditions gave zero winding and a stable verdict. The lowest sampled PM was 51.47° at ss/wcs/−40 °C. The lowest finite GM was 33.53 dB at ff/wcs/27 °C. Both used 5 mA, 0.33 µF and zero ESR. There were 128 traces with no critical-phase crossing. The 45° and 10 dB thresholds are for the regulator loop. [All inner-loop crossings and verdicts](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-inner.inner7.csv)

## Settled current and output shift

All 270 matched comparisons passed at 0 and 50 mA across 45 corners and VIN 2.97, 3.30 and 3.63 V. Total IQ, including the 2 µA bias sink, was 22.06–25.46 µA against the 30 µA limit. Signed added IQ was +0.000062 to +0.97605 µA. The settled output shift ranged from −5.193 to +0.591 µV against the ±1,000 µV limit. Each row records both measured load currents and the final continuation fraction. [All settled measurements](../../sim/ldo-cmos5l-softstart/records/20261230-0909-37587e8-refinedsettled.dc7.csv)

The initial 0–50 mA DC sweep stopped early at three sf/−40 °C conditions and found a nonregulating solution at ss/typ/27 °C, 3.30 V. The final bench begins at a resistor load sized for the specified current at 1.8 V. It varies the load continuously to the exact ideal current sink, verifies the endpoint and measures the current separately in each branch. All control and candidate outputs finished in the regulation band. [Initial results and excluded cases](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-settled.summary.md) · [Final settled summary](../../sim/ldo-cmos5l-softstart/records/20261230-0909-37587e8-refinedsettled.summary.md)

## Coverage and reproduction

The inner-loop sweep covers 45 corners at 3.63 V, four resistor loads (1, 5, 20 and 50 mA), and two output networks (0.33 µF / 0 Ω and 4.7 µF / 0.5 Ω). Its margins describe the amplifier with the external feedback opened at AC. Other supplies, intermediate loads and other capacitor/ESR combinations remain uncharacterized for this loop. All measurements are schematic simulations. Gate stress on devices other than the pass transistor, including the sense PMOS, needs separate verification at 3.63 V. Production integration and pass-current limiting remain outside this test-only decision.

The six final groups contain 2,545 usable KLT/ngspice decks. Each record summary identifies its exact request reports, staged manifest and netlists. Local KLT `0.10.15.dev615+ga14b44f11295` ran ngspice 47 against PDK `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`. The fleet provisioning script was unavailable. The candidate SHA-256 is `5b86f752093f5db16355bdd389502f108e965b7e1f030cf828deb881ba437ad2`, and the bare control SHA-256 is `d9301d125a82206ca598f0661fd0188ca2c62e1fa9ca950d22c3a6ea12d2b7bd`. Restaging the six groups reproduced their manifests byte for byte. [Reproduction commands](../../sim/ldo-cmos5l-softstart/README.md#candidate-6-and-7-campaigns) · [Manifests, input provenance, requests, receipts and original reports](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-provenance.tar.xz)

The trace archive includes all nominal seven-point, bare-control and capacitor-sensitivity waveforms, all settled outputs, both point-6 measurements and their load pulses, the historical probe traces and the five operating-point rechecks, all 1,620 matched divider traces, and all inner-loop AC traces with the kicks for the three detailed conditions. The earlier interrupted grid and discarded DC solutions have a separate archive, including the failed simulator outputs and the two finer-grid checks. [Final traces](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-traces.tar.xz) · [Initial attempts](../../sim/ldo-cmos5l-softstart/records/20261230-0844-ef9c671-initial-attempts.tar.xz)
