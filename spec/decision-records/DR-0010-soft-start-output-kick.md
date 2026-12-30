# DR-0010 · A startup kick proportional to residual output voltage

**Status** Proposed process record for issue #5. All results are schematic simulations on the pinned SG13CMOS5L PDK.

Candidate 6 passes both seven-point enable profiles, all 135 startup grid points, all 24 extensions and all 14 ramp-capacitor sensitivity cases. The bare core passes 0/7 in each matched profile. The 50 mV off-state check passes at every seven-point and grid condition. Four unloaded hot extension cases exceed it, reaching 143.77 mV. That check is reported separately under the original [limits](../../sim/ldo-cmos5l-softstart/LIMITS.md).

## Circuit

Candidate 5's pass-gate and bias clamps were driven directly by EN. At point 6 with a 1 µs falling edge, its output had already fallen to 1.759905 V at EN = VIN/2. Candidate 6 adds a second inverter after the existing reset inverter to buffer both clamp gates. The amplifier still receives external EN. Candidate 6 holds 1.800141 V at the same crossing. [Candidate 5 regrade](DR-0009-soft-start-nmos-reset.md) · [Candidate 6 waveforms and metrics](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-primary.seven6.csv)

Two NMOS switches connect the bottom plate of the 12 µm square kick capacitor to ground while disabled and to VOUT while enabled. A discharged output supplies almost no initial kick. A charged output raises the ramp input as the pass device wakes. The 58 µm ramp capacitor and its charging mirror keep their candidate 5 sizes. Increasing the mirror-bias capacitor side from 30.5175 to 53 µm delays the initial charging current. A 100 µm square capacitor spans the upper feedback resistor, allowing fast output changes to reach FB while the ramp reset switch tracks the divider. The load-following zero inside the amplifier retains its candidate 5 geometry. [Generated test-only circuit](../../sim/ldo-cmos5l-softstart/softstart6_core.spice)

## Startup and re-enable

Point 6 uses tt/typ, 27 °C, VIN 3.63 V, a 36 Ω load, 0.33 µF and zero ESR. The quick profile measures the re-enable excursion from the post-edge minimum. Both profiles use a 0.5 µs timestep cap at points 2 and 3 and 1 µs elsewhere.

| Point 6 measurement | 2 ms off | 5 µs off |
|---|---:|---:|
| Peak input current, start / re-enable (mA) | 50.14 / 50.14 | 50.14 / 63.02 |
| Measured ramp time (µs) / current bound (mA) | 205.34 / 67.12 | 205.34 / 67.12 |
| Peak VOUT, start / re-enable (V) | 1.800145 / 1.800145 | 1.800146 / 1.800145 |
| Settling time, start / re-enable (µs) | 251.58 / 251.59 | 251.58 / 83.32 |
| Graded excursion, start / re-enable (mV) | 0.00026 / 0.00026 | 0.00026 / 0.00010 |
| Maximum pass Vsg, start / re-enable (V) | 1.372 / 1.372 | 1.372 / 2.168 |
| VOUT at second rising EN crossing (V) | <0.000001 | 1.18701 |

At the three 1 mA points the 2 ms re-enable excursions were 0.266, 0.285 and 0.276 mV. The quick excursions were 0.0046, 0.0026 and 0.0003 mV. Each CSV includes first-start and re-enable metrics for each candidate and control, including Vsg. [2 ms profile](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-primary.seven6.csv) · [5 µs profile](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-primary.quick6.csv) · [0.8× and 1.2× ramp-capacitor area](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-primary.css6.csv)

The smallest current headroom in the 135-point grid was 1.20 mA at sf/bcs, 125 °C, 3.63 V. The first start drew 11.38 mA against a 12.58 mA bound. Maximum whole-run pass Vsg was 1.050 V in the grid and 1.680 V in the extensions. [Every grid point](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-wide.grid6.csv) · [Every extension](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-wide.ext6.csv)

## Enabled regulator at point 6

The divider return-ratio bench puts the upper resistor, its parallel capacitor and the output-sampling NMOS on the sensing side of the break. The pass drain, load and output capacitor stay on VOUT. Candidate 6 crosses unity once at 768.0 kHz with PM 55.67° and GM 22.30 dB. Both verdicts pass. Its late load-pulse ripple is 0.00 mVpp at the recorded precision. The matched control fails both margins (−16.03° / −3.63 dB) and has 68.30 mVpp late ripple. [Divider injection and closed-loop pulse](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-primary.p6return6.csv)

The amplifier-input voltage probe gives 55.83° / 22.69 dB. Its trace ends at −50.84 dB but rises within the final frequency decade, so both verdicts are ambiguous under the existing ceiling test. [Voltage-injection result](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-primary.p6loop6.csv)

## Settled output and margin regressions

All 270 matched DC comparisons reached the requested 0 or 50 mA at all three supplies and 45 corners. Total IQ ranged from 22.06 to 27.54 µA. Signed added IQ ranged from +0.000105 to +3.466 µA, and the settled output shift ranged from −5.192 to +0.591 µV. [Settled comparisons](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-settled.dc6.csv)

At VIN 3.30 V the historical amplifier-input probe found 23 new and 105 removed numerical misses against the archived control, with 342 pairs ambiguous on both margins for both circuits. A fresh divider measurement at every current-sink condition checked that the load and VOUT matched the regulated DC solution for both AC injections. It found 22 new and 165 removed numerical misses across 810 pairs. The control missed at 440 conditions and candidate 6 at 297. Both circuits had ambiguous PM and GM together in two pairs. The CSV records the reason for each individual ambiguous margin. [Historical probe](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-lg.summary.md) · [Matched divider comparisons](../../sim/ldo-cmos5l-softstart/records/20261230-0826-31c8e23-returns.return6.csv)

Eleven new divider misses occurred with the 50 mA load, 4.7 µF and zero ESR. The other eleven used 1 mA and 0.33 µF. For example, at tt/typ/−40 °C, 1 mA and zero ESR, candidate 6 had 51.84° PM but only 6.88 dB GM. These regressions and the hot off-state output rule out selecting candidate 6. High gate voltage on other devices, including the sense PMOS, still requires separate verification. [Divider results](../../sim/ldo-cmos5l-softstart/records/20261230-0826-31c8e23-returns.summary.md)

## Amplifier loop

The two-injection bench opens the external FB and SSR paths at AC and measures the loop at the gate of XMn3. All 360 conditions had zero encirclements of −1. At points 6 and 7 the unity crossings were 100.5 Hz and about 4.90 MHz. PM / GM were 60.51° / 11.42 dB at point 6 and 60.61° / 11.42 dB at point 7. At ff/wcs/−40 °C, 5 mA, 0.33 µF and zero ESR, unity crossings were 133.9 Hz and 1.90 MHz. This was also the sample minimum at 30.28° / 7.35 dB. These inner margins are diagnostic. [Crossings, margins and winding for every condition](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-inner.inner6.csv)

## Reproduction

All 2,545 candidate and control decks produced usable results on local KLT `0.10.15.dev615+ga14b44f11295`, ngspice 47 and PDK `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`. The fleet refused submission before launch because its provisioning script was unavailable. Each record includes its manifest and netlist digests. Restaging all six groups reproduced their manifests byte for byte. The candidate netlist SHA-256 is `73799390ffbfba7a697573437d2a7f7dbc8b39778ea74d8e5fe5e718f80adc83`. [Bench commands](../../sim/ldo-cmos5l-softstart/README.md#candidate-6-and-7-campaigns) · [Manifests, requests, receipts and KLT reports](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-provenance.tar.xz) · [Raw traces and DC outputs, including all failing control and off-state startup traces](../../sim/ldo-cmos5l-softstart/records/20261230-082100-9fb2ba4-traces.tar.xz)
