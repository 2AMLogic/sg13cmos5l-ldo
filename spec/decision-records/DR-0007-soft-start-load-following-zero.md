# DR-0007 · A load-following zero for the soft start at startup point 6

**Status** Proposed process record for issue #5. All measurements are schematic simulations.

**Decision** Keep candidate 3 (`softstart3_core.spice`) in the testbench as the lead. It makes the enabled loop at point 6 stop ringing and removes the large early current on quick re-enable there. It is **not accepted**: it passes 4/7 points with 2 ms off and 6/7 with 5 µs off. `design/` and `LIMITS.md` are unchanged.

## The tested change

Candidate 3 is candidate 2 plus four devices inside the error amplifier (`gen_softstart.py`, `ZERO`). An NMOS (0.5/30 µm) sits across the compensation resistor `XRz`. Its gate follows a PMOS (0.5/1.4 µm) that senses the pass gate and drives two diode-connected NMOS (1/5.6 µm). The resistance in the Miller branch then falls as the load rises. This is the `dio-l30-r1` circuit of [DR-0003](DR-0003-load-following-zero-screen.md), with the sense and diodes lengthened from 1 µm and 4 µm to take less current. DR-0003 kept it as a lead for heavy load only.

## Point 6, matched with the bare core and both earlier candidates

3.63 V, tt/typ, 27 °C, 36 Ω, 0.33 µF, zero ESR. One fleet job ran all four circuits ([record](../../sim/ldo-cmos5l-softstart/records/20261229-234533-53edb51.summary.md)). Paired entries are first start / re-enable.

| Circuit | First PM (°) | GM (dB) | Late ripple with EN high (mVpp) | Peak supply, 2 ms off (mA) | Peak supply, 5 µs off (mA) | Pass Vsg at quick re-enable (V) |
|---|---:|---:|---:|---:|---:|---:|
| Bare core | −17.62 | −3.27 | 68.30 | 568 / 566 | 568 / 516 | 4.06 |
| Candidate 1 | −18.03 | −3.33 | 69.00 | 148 / 149 | 148 / 431 | 3.60 |
| Candidate 2 | −17.97 | −3.33 | 69.08 | 148 / 148 | 148 / 444 | 3.61 |
| Candidate 3 | 57.55 | 15.27 | 0.00 | 50.2 / 50.1 | 50.2 / 69.2 | 1.82 |

- **Enabled loop.** The response to the 1 µA pulse decays. PM and GM are above 45° and 10 dB as numbers, but the all-crossing grader returns **ambiguous** for both (the trace does not end 10 dB under unity, `ceiling_unbounded`). Under the DR-0014 rule this is **unresolved**, not a pass.
- **2 ms off.** Candidate 3 passes every clause: peak VOUT 1.8002 / 1.8001 V, settling about 304 µs, no excursion, ramp 281 µs, bound 66.14 mA.
- **5 µs off.** VOUT is 1.177 V at the second edge. One clause fails: **current**, 69.2 mA against 66.14 mA. The peak is 1.3 µs after the edge. VOUT dips to about 1.14 V and is then brought up to the ramp node in about 1 µs.

## The seven points

| Profile | Candidate 3 | Failing clause |
|---|---|---|
| 2 ms off | 4/7 | re-enable downward excursion at the three 1 mA points: 1.09, 1.07 and 1.00 mV against 1 mV (candidate 2: 0.89, 0.80, 0.29 mV, pass) |
| 5 µs off | 6/7 | current at point 6, as above |

The 1 mA failure is **new with candidate 3**. The 1.00 mV entry is 1.0019 mV. The matched bare core passes 0/7 in both profiles.

## Settled current, output, loop-gain comparison and ramp capacitor

**Loop gain** ([record](../../sim/ldo-cmos5l-softstart/records/20261230-013505-c78968e-lg3.summary.md)): candidate 3 against the bare-core control rows of PR #13, 810 matched conditions at 3.30 V with current-sink loads, all run. Numeric misses fall from 445 to 387: **106 removed and 48 new**. Both margins are ambiguous on both circuits in 317 pairs.

| Load | Cout (µF) | New misses | Removed misses (of 90) |
|---|---|---:|---:|
| 0 mA | 0.33, 1, 4.7 | 0 | 0 |
| 1 mA | 0.33 | **14** | 0 |
| 1 mA | 1, 4.7 | 0 | 0 |
| 50 mA | 0.33 | 1 | 39 |
| 50 mA | 1 | 0 | 45 |
| 50 mA | 4.7 | **33** | 22 |

The change trades misses: it helps at 50 mA with a small capacitor and costs margin at 1 mA with 0.33 µF and at 50 mA with 4.7 µF. Candidate 2 added none.

**Settled, candidate 3** ([record](../../sim/ldo-cmos5l-softstart/records/20261230-013505-c78968e-rest.summary.md)): **120 of 270** conditions are certified. 116 are valid: added IQ up to 3.438 µA, total up to 27.54 µA (limit 30), output shift at most 48.0 µV (limit 1 mV). Four are invalid, because the bare core itself solved away from 1.8 V, all at 50 mA: ss/wcs/27 °C/3.30 V, sf/bcs/27 °C/3.30 V, fs/typ/−40 °C/2.97 V and fs/bcs/−40 °C/2.97 V. The other **150 were not run**: the fleet refused those shards for capacity (`batch_no_capacity`), and the retries did not produce a receipt in this step. These 120 are not the worst-case set.

**Ramp capacitor** (same record): 6/7 pass at ×0.8 and 2/7 at ×1.2 (2 ms off). At ×0.8 point 6 fails the start clause (36 mV excursion). At ×1.2 the failures are the three 1 mA re-enables (1.43 to 1.48 mV), point 6 start (39 mV) and the no-load 4.7 µF current clause.

**Settled, candidate 2** ([record](../../sim/ldo-cmos5l-softstart/records/20261230-003035-c78968e-dc2.summary.md)): all 270 conditions are now fleet-certified and valid. Total IQ is at most 24.65 µA and the largest output shift is 75.1 µV. This closes the DR-0006 certification gap, as the point-6 record above does for the nine point-6 decks.

## Unresolved, and next

1. Re-enable excursion at 1 mA (about 0.1 mV over). The new devices are the only change from candidate 2.
2. Quick re-enable current at point 6 (3.1 mA over). The enable kick `XCk` was sized for candidate 2's loop and has not been re-sized.
3. Margin verdicts are ambiguous by the grader's ceiling premise. A resolved verdict needs a loop-gain measurement that ends below −10 dB, such as two-injection.
4. **The loop inside the amplifier was not measured.** DR-0003 found that series resistance in this branch can leave that loop unstable while VOUT looks quiet, and could not certify it for this circuit at its heavy-load points. It must be measured before candidate 3 is accepted.
5. Zero load is not helped: the added NMOS is off there.
6. 150 settled conditions are missing and 4 are invalid.
7. The 135-point grid and 24 extension cases remain unrun. Their selectors still stage candidate 1.
8. The DR-0005 gate-stress caveat carries over: devices other than the pass device can see the full 3.63 V rail. The new sense PMOS has its gate on the pass gate and its drain on a diode stack; its stress has not been measured.
