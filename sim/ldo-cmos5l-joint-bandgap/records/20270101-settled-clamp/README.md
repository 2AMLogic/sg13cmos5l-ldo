# Disabled gate stress with the soft start and pass-gate clamp

VIN is 3.63 V and EN is low. Each static solve includes the ideal 1.200 V
reference and the pinned transistor-level bandgap. The seven-device test
measures absolute gate-to-drain, gate-to-source and gate-to-body voltage.
The limit is 3.3 V under DR-0002.

The core SHA-256 is `7a76d3858bb08e04ae0809f644b69f39fb925536d0543a1b457906a6a6dbde0a`.
It is the same netlist measured in the [integrated performance grids](../20270101-clamp-soft-start/README.md).
The [provenance manifest](../20270101-clamp-soft-start/provenance.json) identifies the
model files, OSDI binaries and reference netlist. Runs used ngspice 47 and
KLT at `a14b44f112950352b0c3ee8b27615917e21b952c`.

## Settled mismatch

All 45 nominal cases and all 22,500 mismatch operating points converged.
Both references passed on every draw (45,000/45,000 reference-specific
results). The largest stress was 2.90827 V on Mssreset and Mssxhold at
tt/wcs, −40 °C, bandgap reference. The [per-corner table](gate_settled.csv)
gives the maximum for each device and the draw and deck hashes.

At −40 °C the off-state PMOS clamp stack has two high-impedance junctions per
core. In a Newton diagnostic at tt/typ, only CL1 and CL2 in each core missed
convergence. For example, ideal-core CL1 moved from 3.62955 to 3.63021 V on
the last iteration. The [diagnostic deck and log](cold-diagnostics.tar.gz)
preserve that first draw. The earlier record shows how accepting transient OP
could return a bandgap voltage that was still moving.

The bench disables transient OP after every mismatch reset. Both cold runs
use the same seed and sequence of 500 draws per corner, models, bias, current
tolerance (1 fA), relative tolerance (1e-5) and minimum conductance (1e-18 S).
The primary absolute Newton voltage tolerance is 1 mV at cold, rising to
1.5 mV for slow/slow MOS. At 1 mV, slow/slow worst-resistor draw 82 failed
static convergence. The independent cold run uses 2 mV. Room and hot
corners retain the default 1 µV. The reducer verifies both receipts,
compares all 17 recorded node voltages draw by draw within 1 mV, and
requires identical verdicts on each device for each reference.

Across all 15 cold corners, the largest difference between the two static
solutions on any measured voltage was 0.169 mV (ss/bcs). Every individual
device verdict agreed.

A further replay at the default 1 µV tolerance converged at the three
fast/fast cold corners. Across the three nominal points and 1,500 paired
mismatch solves, the largest recorded voltage difference from the primary
run was 20 µV. At every cold corner, the nominal 100 s power-up-and-hold
trace also reached the static bandgap solution within 0.537 mV. Across
all 17 measured voltages the largest difference was 0.622 mV.
[Default-tolerance comparison](cold-ff-default-vntol.csv) ·
[100 s endpoint comparison](cold-hold-comparison.csv)

## Transient gate stress

| Condition | Passing reference traces | Largest gate stress |
|---|---:|---:|
| Enable and disable | 180/180 | 2.9074 V |
| Reference power-down, three timings | 270/270 | 2.9074 V |
| 200 ms disabled hold, 45 corners | 90/90 | 2.9079 V |
| 100 s disabled hold, cold and room, 30 corners | 60/60 | 2.9079 V |

At both hold lengths the ss/typ, −40 °C case needed Gear integration.
Each archive contains the effective decks, KLT receipts, simulator logs and
complete waveforms. [Enable/disable table](gate_stress.csv) · [Raw](stress-raw.tar.zst) ·
[Reference power-down table](gate_refoff.csv) · [Raw](refoff-raw.tar.zst) ·
[200 ms table](gate_hold.csv) · [Raw](hold-raw.tar.zst) ·
[100 s table](gate_long.csv) · [Raw](long-raw.tar.zst)

The earlier enabled line-rise sweep remains the limiting measured transient
at 3.0538416 V. Spec row 1 still requires coverage of every HV device across
the full operating window. [Line-rise results](../20270101-clamp-soft-start/gate_line.csv)

## Matched regulation and stability

On the integrated circuit, all 405 DC points met the regulation window with
both references. Regulator-only PSRR met both limits throughout the matched
grid. The bandgap-fed grid missed 50 dB at 1 kHz at 16 points. In the 270
load-step cases at **100 ns maximum step and 250 µs release**, neither edge
exceeded 150 mV with either reference. At that setting the 20 µs recovery
limit was missed on 27 ideal and 28 bandgap rising edges, and on 3 ideal
and 5 bandgap falling edges. Finer steps expose peak violations below.

Across all 7,290 matched loop-gain points the integrated circuit retained
all 3,109 clamp-only passes. Fifteen previously unresolved cases passed,
3,998 failures persisted and 168 cases remained unresolved.
[Integrated and clamp-only grids](../20270101-clamp-soft-start/README.md#matched-return-ratio)

### Effect of the amplifier soft start

The matched control is the pass-gate-clamp core on `main` at
`0f6e557bbdd2f225866564d5762d5a4b69cec518`. The 675 joint-bench decks use
the same stimuli, models, references and ngspice version. On the 405 DC
points, adding the soft start lowered VOUT by at most 0.12 mV for either
reference. Regulator current rose by at most 0.10 µA at the reported precision.

At 1 kHz the largest absolute PSRR shift was 0.0016 dB with the ideal reference and 0.0017 dB with the bandgap. Limit verdicts changed at 0 and 0 points respectively.
At 100 kHz the largest absolute PSRR shift was 0.0046 dB with the ideal reference and 0.0069 dB with the bandgap. Limit verdicts changed at 0 and 0 points respectively.

Each load-step comparison below has 270 matched points at 100 ns with
release at 250 µs. The arrows compare the clamp-only and integrated cores
at that setting. A recovery miss includes failure to settle within the
simulated hold.

| Reference | Edge | Peak pass → fail | Peak fail → pass | Recovery pass → fail | Recovery fail → pass |
|---|---|---:|---:|---:|---:|
| Ideal | Rising | 0 | 0 | 0 | 0 |
| Ideal | Falling | 0 | 0 | 1 | 1 |
| Bandgap | Rising | 0 | 0 | 0 | 0 |
| Bandgap | Falling | 0 | 1 | 3 | 3 |

The four falling-edge recovery changes from pass to fail at 100 ns occurred
at −40 °C, 0.33 µF and zero ESR. They were tt/typ, ff/wcs and ss/wcs with
the bandgap, and sf/wcs with the ideal reference. Four other cases moved
inside 20 µs. These counts depend on the phase of the high-load oscillation.
At ff/wcs the bandgap recovery times were 3.62 and 31.56 µs at 100 ns.
At 25 ns **both** cores missed, taking 25.29 and 29.66 µs respectively.
At that step three of the four pairs missed on both cores and one passed
on both. At the original release time, two ideal-reference regressions
persisted at 12.5, 6.25 and 3.125 ns. At 3.125 ns recovery at fs/typ
took 18.78 µs on the control and 21.53 µs with soft start. At ss/wcs
the times were 17.53 and 22.03 µs.

The [matched refinement record](../20270101-loadstep-refinement/README.md)
shows a peak regression at the original 250 µs release. At ff/wcs with
the ideal reference the integrated core exceeded 150 mV at 12.5, 6.25
and 3.125 ns while the control stayed below 104 mV. At 6.25 ns delaying
release by 1.44375 µs made **both** miss (165.77 and 153.95 mV).
At sf/wcs with the bandgap and a 50 ns step the control reached 76.75 mV
and the integrated core reached 157.17 mV. At 6.25 ns with a 251.03125 µs
release they reached 169.52 and 162.19 mV respectively. Row 8 remains
open for peak and recovery.

[Clamp-only DC](clamp-only-dc.csv) · [PSRR](clamp-only-psrr.csv) ·
[Load steps](clamp-only-loadstep.csv) · [Control decks, receipts, logs and load-step waveforms](clamp-only-raw.tar.zst)

## Reproduction

Follow the [joint-bench setup and commands](../../README.md#first-start-replay-for-issue-30).
Stage the settled bench into an empty work directory. Run both
`startup0.request.json` and `cold-check/startup0.request.json`, each with its own
`results` directory, then run `gate_settled.py reduce <work> <record>`.
To regrade the recorded runs, stage the bench, extract
[the settled archive](settled-raw.tar.zst) into that work directory and run
the same reducer. It reconstructs the decks and verifies the models, circuit
and output bytes against the receipts. The archive includes the successful
room and hot receipts from the earlier campaign wherever the deck and
inputs matched exactly. Regrade each transient archive in its own staged
work directory using the corresponding mode of `gate_stress.py reduce`.


To repeat the matched control, use the integrated joint-bench staging inputs,
extract the control archive into a separate directory with those model files,
OSDI binaries and `bandgap_wrapped.spice`, then run KLT on `matched.json`.
The archive supplies the clamp-only core and the exact decks. Use the joint
reducer's `dc_rows`, `psrr_rows` and `loadstep_rows` on each successful case.
