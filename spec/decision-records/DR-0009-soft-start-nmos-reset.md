# DR-0009 · A smaller ramp capacitor and NMOS-only reset

**Status** Proposed process record for issue #5. All measurements are schematic simulations.

**Decision.** Keep candidate 5 as the test-only startup lead for issue #5. It passes 7/7 points with 5 µs off and 6/7 with 2 ms off, and all 270 matched settled comparisons. Point 6 with 2 ms off leaves the regulation band before the first enable window ends, which is an open gate. At point 6 its quick re-enable supply peak falls from 71.06 to 65.26 mA, below its 67.07 mA bound. Acceptance remains open on that point-6 first start, 55 startup grid misses, seven extension misses and 48 new regulator-loop margin misses.

## Startup verdicts were regraded

The first version of this record graded each enable window up to the last solver sample before the falling EN half-supply crossing. At point 6 that sample read 1.769024 V, while VOUT interpolated at the crossing is 1.759905 V, below the 1.764 V floor. `startup_eval.py` now closes each window with the interpolated crossing value, so a verdict no longer depends on where the adaptive steps fall. The copy of this evaluator in this bench therefore differs from the source's. The seven-point waveforms were regraded without re-simulation. `css5`, `grid5` and `ext5` were re-run on the batch fleet because most of their passing waveforms had not been retained. The new records supersede the startup tables of `20261230-051758-14aa769-primary` and `-wide`, which stay unchanged. [Seven-point regrade](../../sim/ldo-cmos5l-softstart/records/20261230-061900-f147a81-regrade.summary.md) · [Sweep re-run](../../sim/ldo-cmos5l-softstart/records/20261230-061900-f147a81-rerun.summary.md)

A later change also starts the peak supply-current and gate-stress channels at the value interpolated at the rising EN crossing, not at the first sample after it. Regrading the retained seven-point waveforms and the re-run sweep waveforms with it reproduces the values and verdicts of the tables above, so no record is superseded.

Candidates 1–4 and their records were graded with the earlier window and have not been regraded. Comparisons with them here use supply current only.

## Change and startup evidence

Candidate 5 removes `XMssswp` from candidate 4’s reset transmission gate. `XMssswn` still connects the ramp node `SSR` to the feedback divider while EN is low. Reducing the square `XCss` side from 68 to 58 µm lets the divider discharge it faster. The 4.7 µm enable kick and charging mirror retain their candidate 4 sizes. At the point-6 quick rising half-supply edge, `SSR − ⅔ VOUT` falls from 53.8 mV to 40.7 mV. The amplifier has less output voltage to recover when the pass device turns on. [Candidate 4 trace](../../sim/ldo-cmos5l-softstart/records/20261230-043144-e80970b-c4.quick4-s4-point6.wave.dat.gz) · [Candidate 5 traces](../../sim/ldo-cmos5l-softstart/records/20261230-051758-14aa769-traces.tar.xz)

| Candidate 5, point 6 | 2 ms off | 5 µs off |
|---|---:|---:|
| First-start / re-enable supply peak (mA) | 50.15 / 50.15 | 50.15 / 65.26 |
| First-start / re-enable VOUT peak (V) | 1.800146 / 1.800145 | 1.800145 / 1.800145 |
| First-start / re-enable settling time (µs) | not settled at window end / 228.9 | 229.1 / 81.0 |
| VOUT at the first falling EN crossing (V) | 1.759905, fails | in band, passes |
| VOUT at the second rising edge (V) | <0.000001 | 1.17835 |
| First-start / re-enable maximum pass-device Vsg (V) | 1.372 / 1.372 | 1.372 / 1.779 |
| First-start / graded re-enable excursion (mV) | 40.24, fails / 0.00033 | 0.00033 / 0.00000 |
| Measured ramp time (µs) / supply-current bound (mA) | 207.99 / 67.07 | 207.99 / 67.07 |

Point 6 uses tt/typ/27 °C, VIN 3.63 V, 36 Ω, 0.33 µF and zero ESR. At points 1–3 (1 mA), re-enable excursions were **0.468, 0.282 and 0.409 mV** with 2 ms off and **0.027, 0.017 and 0.048 mV** with 5 µs off. Both profiles use a 0.5 µs timestep cap at points 2 and 3 and 1 µs elsewhere. The quick-profile excursion is measured from the post-edge minimum per the existing limits. The bare core passed 0/7 in each matched profile. The separate cold off-state check passed at all seven points in both profiles, with maximum VOUT 0.7413 mV. [2 ms measurements](../../sim/ldo-cmos5l-softstart/records/20261230-061900-f147a81-regrade.seven5.csv) · [5 µs measurements](../../sim/ldo-cmos5l-softstart/records/20261230-061900-f147a81-regrade.quick5.csv)

Local screening rejected two simpler changes. Removing only the PMOS still drew 69.58 mA against 66.14 mA on quick re-enable. Reducing only the capacitor to 58 µm drew 67.88 mA against 67.07 mA and missed the first-start clause at point 6. Adding a 35 µm square capacitor across the upper feedback resistor instead reduced the quick peak to 64.55 mA but gave a 1.19 mV re-enable excursion at the cold 1 mA point. These screening probes informed selection. The campaign records cover candidate 5 and its specified controls.

## Enabled regulator and amplifier loops

The existing point-6 probe injects a voltage at the amplifier feedback input. With candidate 5 it reports two unity crossings, PM 57.60° and GM 15.29 dB. Both verdicts are ambiguous because the apparent gain is still +4.87 dB at the 10 GHz ceiling. The enabled pulse test shows 0.00 mVpp late ripple at the recorded precision. [Original probe](../../sim/ldo-cmos5l-softstart/records/20261230-051758-14aa769-primary.p6loop5.csv)

The second bench breaks only the connection from VOUT to the top feedback resistor. It keeps the load and output capacitor on VOUT and the amplifier connected to FB. A series voltage injection measures `Tv = −VOUT/VDIVIN`. A current injection at the same break measures `Ti = −I(Vbreak)/I(Vsense)`. The grader takes `(Tv × Ti − 1)/(Tv + Ti + 2)` over the same 1 Hz–10 GHz grid, accounting for impedances on both sides of the break. The unmodified margin grader finds a bounded ceiling on both circuits. The bare-core pulse response supplies a negative control. [Divider return ratio and closed-loop pulse](../../sim/ldo-cmos5l-softstart/records/20261230-051758-14aa769-settled.p6return5.csv)

| Point 6 circuit | Unity crossings | First crossing | PM / GM | Verdicts | VOUT ripple, 90–110 µs after simulation start |
|---|---:|---:|---|---|---:|
| Bare core | 1 | 1.677 MHz | −16.03° / −3.63 dB | fail / fail | 68.30 mVpp |
| Candidate 5 | 1 | 562.84 kHz | 57.08° / 21.55 dB | pass / pass | 0.00 mVpp |

For the loop inside the amplifier, the existing two-injection bench opens the regulator loop at AC and breaks the gate lead of `XMn3`. All 360 sampled conditions gave zero encirclements of −1. Its PM and GM are diagnostic. Coverage spans 45 corners at 3.63 V, four resistor loads and two output networks. Intermediate loads, other supplies and capacitor values between the two remain uncharacterized for this inner loop. [Inner-loop crossings and winding](../../sim/ldo-cmos5l-softstart/records/20261230-051758-14aa769-inner.inner5.csv)

| Condition | Rising / falling unity crossing | Critical-phase crossing | Min PM / GM | Winding verdict |
|---|---|---:|---|---|
| Point 6, 50 mA, 0.33 µF, 0 Ω | 100.54 Hz / 4.905 MHz | 13.675 MHz | 60.51° / 11.42 dB | 0, stable |
| Point 7, 50 mA, 4.7 µF, 0.5 Ω | 100.55 Hz / 4.903 MHz | 13.680 MHz | 60.61° / 11.42 dB | 0, stable |
| ff/wcs/−40 °C, 5 mA, 0.33 µF, 0 Ω | 133.89 Hz / 1.904 MHz | 3.518 MHz | 30.28° / 7.35 dB | 0, stable |

## Settled bias and remaining limits

| Campaign | Result |
|---|---|
| Settled DC, 45 corners × three VIN × two loads | All 270 valid. Signed added IQ +0.000095 to +3.466 µA. Total IQ 22.06–27.54 µA. Signed VOUT shift −5.35 to +0.26 µV. [Settled measurements](../../sim/ldo-cmos5l-softstart/records/20261230-051758-14aa769-settled.dc5.csv) |
| Matched regulator loop, 3.30 V | 810 pairs against the existing PR #13 control. Candidate 5 has 386 numerical misses and the control has 445, with 48 new and 107 removed. Both margin verdicts are ambiguous for candidate 5 in 424 cases, for the control in 365, and for both circuits in 317 pairs. The resolved divider measurement above covers only the resistor-loaded point 6. [Loop comparison](../../sim/ldo-cmos5l-softstart/records/20261230-051758-14aa769-lg.summary.md) |
| Ramp-capacitor area at 0.8× and 1.2× nominal, 2 ms off | 6/7 pass at each. In both, point 6 leaves the regulation band at the end of the first window (39.44 mV excursion at 0.8×, 40.21 mV at 1.2×). [Sensitivity](../../sim/ldo-cmos5l-softstart/records/20261230-061900-f147a81-rerun.css5.csv) |
| Startup grid, 1 mA | 80/135 pass. Of the 55 misses, 32 failed current alone, two re-enable alone and 21 both. At sf/bcs/125 °C, 2.97 V, the first start drew 20.85 mA against 12.37 mA. The maximum pass-device Vsg was 1.115 V. [Every grid point](../../sim/ldo-cmos5l-softstart/records/20261230-061900-f147a81-rerun.grid5.csv) |
| Startup extensions | 17/24 pass. Five heavy-load cases left the band at the first falling EN edge. Two no-load, 4.7 µF, zero-ESR cases exceeded the current bound. Maximum pass-device Vsg was 1.675 V. The separate off-state check exceeded 50 mV at all four hot no-load cases, reaching 143.78 mV. [Every extension](../../sim/ldo-cmos5l-softstart/records/20261230-061900-f147a81-rerun.ext5.csv) |

A direct 50 mA operating-point solve can converge to a nonregulating branch even on the bare core. The settled bench sweeps both ideal load currents from zero in 1 mA steps and checks the actual final load before recording the two supply currents. The next circuit must hold point 6 in regulation until EN falls, address the startup current across corners while retaining the light-load excursion limit. The 48 new numerical regulator-loop misses also need disposition. As in DR-0005, DR-0007 and DR-0008, devices other than the pass device, including the sense PMOS, can see the full 3.63 V rail and need separate gate-stress verification.

## Reproduction and retained data

The five campaign groups used ngspice 47, KLT `0.10.15.dev615+ga14b44f11295` on the local host and PDK `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`. Fleet credentials were unavailable. All 925 decks produced usable results. Staging the groups from commit `14aa769` reproduced the five manifests byte for byte on this host. The archive includes the requests, manifests, model provenance, receipts and original KLT reports with per-unit input and output hashes. [Bench commands](../../sim/ldo-cmos5l-softstart/README.md#candidate-5-campaigns) · [Provenance archive](../../sim/ldo-cmos5l-softstart/records/20261230-051758-14aa769-provenance.tar.xz)

The original trace archive contains all nominal seven-point waveforms, including matched controls, and the failing capacitor-sensitivity, grid and extension waveforms of the local campaign. The fleet re-run's failing waveforms are in the failing-trace archive below. It also contains the 270 settled outputs, both point-6 loop methods and their pulses, the 810 candidate regulator-loop traces and the three inner-loop measurements tabulated above. Entries are named by campaign and unit ID. [Trace archive](../../sim/ldo-cmos5l-softstart/records/20261230-051758-14aa769-traces.tar.xz)

The re-run used the batch fleet (jobs `klt-sim-710fe10b95cb` and `klt-sim-9d40b14d1a4a`, ngspice 47, 173 decks, all usable). Its requests, manifest, receipt and reports are in the [re-run provenance archive](../../sim/ldo-cmos5l-softstart/records/20261230-061900-f147a81-rerun-provenance.tar.xz). The [re-run trace archive](../../sim/ldo-cmos5l-softstart/records/20261230-061900-f147a81-rerun-traces.tar.xz) holds the two waveforms whose verdict changed. The [failing-trace archive](../../sim/ldo-cmos5l-softstart/records/20261230-061900-f147a81-rerun-failing-traces.tar.xz) holds the waveform of every re-run row that fails or exceeds the off-state limit (67 units), each matching its sha256 in [the re-run digest list](../../sim/ldo-cmos5l-softstart/records/20261230-061900-f147a81-rerun.waves.sha256). They were collected again from the two fleet jobs with `klt sim --attach`, without re-simulation. The regraded seven-point inputs remain in the original trace archive.
