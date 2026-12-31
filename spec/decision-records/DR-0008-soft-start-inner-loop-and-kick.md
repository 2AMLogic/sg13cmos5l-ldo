# DR-0008 · The loop inside the amplifier, and a larger enable kick

**Status** Proposed process record for issue #5. All measurements are schematic simulations.

**Decision** Take candidate 4 (`softstart4_core.spice`) as the test-only lead for the startup clauses. It is candidate 3 with only the enable-kick capacitor `XCk` enlarged (side 4.32 to 4.7 um). It passes 7/7 points with 2 ms off and 6/7 with 5 us off. It is **not accepted**: the point 6 quick re-enable peak is 71.1 mA against 66.14 mA, and the loop inside the amplifier has low margin at some corners because of the load-following zero it shares with candidate 3. `design/` and `LIMITS.md` are unchanged.

## The loop inside the amplifier

New bench (`testbench/inner_loopgain.spice.tmpl`, campaigns `inner2` and `inner3`): the outer loop is closed at DC and opened at AC, the inner loop is broken in the gate lead of `XMn3`, and the loop gain T comes from voltage and current injection (two-injection), 1 Hz to 100 GHz, with a resistor load.

This loop has no DC gain, so the DR-0014 low-end premise cannot hold and its all-crossing grader cannot certify it. The stability reading used here is the number of times 1 + T winds about zero (encirclements of -1); it is 0 for every unit below. PM and GM are the smallest over every crossing. As a negative control, a local probe of candidate 2 with `XRz` x 8 at no load (the kind of change DR-0003 found unstable) gave -2 encirclements and a sustained 0.92 Vpp on EAOUT; that probe is not a committed record. The single and two-injection results differ by up to 1.6 % below 1 kHz; the two-injection result is the one reported.

45 corners, VIN 3.63 V, 1, 5, 20 and 50 mA, each with 0.33 uF / 0 ohm and 4.7 uF / 0.5 ohm ([record](../../sim/ldo-cmos5l-softstart/records/20261230-043144-e80970b-inner.summary.md)). Candidate 2 has the same circuit without the zero.

| Circuit | Stable | Min PM (deg) | Min GM (dB) |
|---|---|---:|---:|
| Candidate 2 | 360/360 | 71.9 | 68.3 |
| Candidate 3 | 360/360 | 30.3 | 7.4 |

| Candidate 3 point | Load, Cout, ESR | PM (deg) | GM (dB) |
|---|---|---:|---:|
| Startup point 6, tt/typ/27 C | 50 mA, 0.33 uF, 0 ohm | 60.5 | 11.4 |
| Startup point 7, tt/typ/27 C | 50 mA, 4.7 uF, 0.5 ohm | 60.6 | 11.4 |
| Worst, ff/wcs/-40 C | 5 mA, 0.33 uF, 0 ohm | 30.3 | 7.4 |

**78 of the 360** candidate 3 units are under 45 deg or under 10 dB (50 under 45 deg, 46 under 10 dB). They are at 5, 20 and 50 mA and at 27 and -40 C, none at 1 mA or 125 C; the CSV lists each. The draft rows set 45 deg and 10 dB for the regulator loop; no limit is written for this inner loop, so no row is passed or failed here. In the time domain, a 1 uA kick into the gate node leaves only a slow one-way tail on EAOUT (at most 3.0 mVpp at 90 to 110 us), not ringing.

So the zero costs the inner loop most of the margin it had, although nothing sampled is unstable.

Candidate 4 was not run on this bench. `XCk` joins the `EN` source to `SSR`, outside the amplifier's loop, and the point 6 outer-loop results of candidates 3 and 4 are identical to the printed digits. That is an argument, not a measurement.

## The two startup clauses

[Candidate 4 record](../../sim/ldo-cmos5l-softstart/records/20261230-043144-e80970b-c4.summary.md): seven points in both profiles with the bare-core control, and point 6 with EN held high. Candidate 3 values are from [its record](../../sim/ldo-cmos5l-softstart/records/20261229-234533-53edb51.summary.md).

| | Candidate 3 | Candidate 4 |
|---|---|---|
| 2 ms off | 4/7 | **7/7** |
| 5 us off | 6/7 | 6/7 |
| 1 mA re-enable excursion, points 1 to 3 (mV, limit 1) | 1.09, 1.07, 1.0019 | 0.62, 0.47, 0.63 |
| Point 6 quick re-enable peak (mA, limit 66.14) | 69.2 | **71.1, fails** |
| Point 6 pass-device Vsg at quick re-enable (V) | 1.82 | 1.85 |
| Point 6 enabled loop, PM / GM | 57.55 deg / 15.27 dB, ambiguous | the same |

For candidate 4: largest peak supply 71.8 mA at start (point 7, bound 101.1 mA); pass-device Vsg at most 1.85 V; late output ripple at most 0.0021 mVpp over both profiles; ramp 263 to 284 us; off-state VOUT at most 0.74 mV. The bare core passes 0/7 in both profiles. The failing trace is kept as [`20261230-043144-e80970b-c4.quick4-s4-point6.wave.dat.gz`](../../sim/ldo-cmos5l-softstart/records/20261230-043144-e80970b-c4.quick4-s4-point6.wave.dat.gz).

## Rejected options

A fleet screen varied one or two values around candidate 3 before candidate 4 was chosen. Its driver was a scratch script and its outputs are **not committed records**, so read this as the reason for the choice, not as evidence.

- **A smaller kick** (side 2.8 or 3.3 um) brings point 6 under its bound (64.7 mA) but puts the 1 mA excursions at 2.4 to 2.9 mV.
- **A larger kick** (4.5, 4.7, 5.0 um) gives nearly the same result at all three: excursions under 0.65 mV and point 6 near 71 mA.
- **A longer `XMz`** (37 or 45 um) raises the point 6 peak (69 to 86 mA across the kicks tried).
- **A shorter `XMz`, another sense width or length, other diode lengths, or another `XCsb`**: no tried value passed both clauses; several added current failures at other points.

## Unresolved, and next

1. **Point 6 quick re-enable current**, 5.0 mA over. No screened value of one or two of these parts passes it together with the 1 mA excursion. It needs a way to set the heavy-load re-enable that does not act on the 1 mA one.
2. **Inner-loop margin** of the load-following zero (30 deg, 7.4 dB at worst). Loads between the four sampled, other supplies, and capacitor values between the two were not measured, so the true worst case can be lower. Whether to limit the zero, change it, or drop it is open.
3. Point 6 outer-loop margins remain ambiguous by the grader's ceiling premise.
4. Not run for candidate 4: the 270 settled conditions, the matched loop-gain comparison, the ramp-capacitor sweep, the 135-point grid and the 24 extension cases. `XCk` is a capacitor, so no settled change is expected, but none is certified. Candidate 3's 48 new loop-gain misses (DR-0007) have no reason to be gone.
5. The DR-0005 and DR-0007 gate-stress caveat carries over: devices other than the pass device, including the sense PMOS, can see the full 3.63 V rail.
