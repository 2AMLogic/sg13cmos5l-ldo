# Soft start with the pass-gate clamp

Schematic simulation of the integrated core at `4acbac6fbea50a0a8bd182ab0a0a9c69155f62e9`.
Both xschem 3.4.7 exports match the committed netlists byte for byte. The core SHA-256 is
`7a76d3858bb08e04ae0809f644b69f39fb925536d0543a1b457906a6a6dbde0a`.
Runs used ngspice 47, KLT `a14b44f112950352b0c3ee8b27615917e21b952c`, the pinned
IHP PDK and the pinned bandgap. The [provenance](provenance.json) identifies the
netlists, models and OSDI binaries. All bounds are those of DR-0002.

## Settled disabled gate stress

The [completed mismatch campaign](../20270101-settled-clamp/README.md) supersedes
the partial coverage below. It also records the 200 ms and 100 s holds on this core.

At VIN = 3.63 V and EN = 0, the campaign requests one nominal solve and 500
mismatch solves at each of 45 MOS/resistor/temperature corners. Each solve includes
both references and grades the seven soft-start devices. 33/45 nominal
corners produced static operating points. 17/45 mismatch groups produced all
500 draws. Of 17,000 reference-specific mismatch results graded, 17,000 met the 3.3 V limit.
The largest stress across all graded groups was 2.907660 V.
12 mismatch groups failed static convergence.
16 further mismatch groups had no completed receipt in this record.
The full 45,000-draw claim remains open.

The former bench allowed ngspice to accept a short transient as the operating
point after static convergence failed. At tt/typ, −40 °C, the first mismatch
draw returned VREFJ = 0.117962 V. The same seed with a 100 s transient-assisted
initialization returned 1.14359 V. The archived short and long decks include
their raw outputs. These diagnostic runs do not count toward static coverage.
The corrected bench disables transient OP after every reset, retaining the
Newton, gmin and source-stepping attempts, the model inputs and the tolerances.
[Diagnostic replay](dc-fallback-probe.tar.gz) · [All requested cases](settled-cases.csv) ·
[Verified group measurements](settled-grades.csv) · [Decks, receipts, logs and draws](settled-raw.tar.gz)

## Regulation and supply rejection

The 405-point DC grid covers three supplies (2.97, 3.30 and 3.63 V) and three
loads (0, 1 and 50 mA) at each corner. Ideal-reference VOUT ranges from
1.79981 to 1.80033 V. Bandgap-fed VOUT ranges from 1.78199 to 1.79791 V.
At 0 and 50 mA the largest regulator current including the 2 µA bias sink is
28.9 µA for either reference. The table separates the regulator and bias currents.
[DC grid](dc.csv)

The joint bench recorded 7,290/7,290 rows across both ESR endpoints and three
capacitances. The worst bandgap-fed rejection was 48.3216 dB at 1 kHz and
27.3093 dB at 100 kHz. 16 bandgap-fed readings miss the strict 50 dB
limit at 1 kHz. The regulator-only matched bench clears both limits at all
7,290 points. At nominal Cc its minima are 53.6984 dB and 27.6771 dB.
[Joint PSRR](psrr.csv) · [Joint-bench receipts and logs](joint-raw.tar.gz)

## Matched return ratio

Both circuits use the same 7,290 ideal-reference decks and the same
`matched_return_row` grader. The control is the pass-gate clamp on
`main` at `0f6e557bbdd2f225866564d5762d5a4b69cec518`. Every corner,
temperature, supply, load, capacitance, ESR and compensation width has
one corresponding result for each circuit.

| Cc width | Pass | Fail | Unresolved | Control unresolved → pass |
|---|---:|---:|---:|---:|
| 0.8× | 1,030 | 1,344 | 56 | 7 |
| 1.0× | 1,030 | 1,336 | 64 | 4 |
| 1.2× | 1,064 | 1,318 | 48 | 4 |

All 3,109 clamp-only passes still pass. All 3,998 failures still fail.
Fifteen previously unresolved points pass on the integrated circuit.
[Integrated grid](loopgain.csv.gz) · [Clamp-only grid](clamp-only-loopgain.csv.gz) ·
[Staging manifest, actual core variants and 7,290 traces with logs](loopgain-raw.tar.zst)

## Load step and startup

At VIN = 3.30 V, the 270 cases step between 1 and 50 mA with 1 µs edges,
three output capacitances and two ESRs. The table reports the **100 ns**
transient step and maximum step, with the load released at **250 µs**.
At those settings no peak exceeded 150 mV. Recovery misses include
traces still outside the band at the end of the 200 µs hold.
[Per-case load steps](loadstep.csv)

| Reference | Rising peak (mV) | Rising recovery misses | Falling peak (mV) | Falling recovery misses |
|---|---:|---:|---:|---:|
| Ideal | 119.39 | 27 | 144.76 | 3 |
| Bandgap | 129.59 | 28 | 148.77 | 5 |

**Row 8 misses both limits.** At −40 °C, 0.33 µF and zero ESR, VOUT was
oscillating at 50 mA before release. At sf/wcs the bandgap-fed falling peak
rose from 148.77 to **157.17 mV** when the step was halved to 50 ns.
At ff/wcs the ideal-reference falling peak was **153.34 mV** at 12.5 ns.
Changing the release time also changes the pre-edge voltage from which
the peak is measured. At 6.25 ns, delaying the sf/wcs release by
1.03125 µs raised the integrated bandgap-fed peak from 121.01 to
**162.19 mV**. The control also missed at **169.52 mV**.
The [matched timestep and release checks](../20270101-loadstep-refinement/README.md)
compare these misses with the clamp-only control.

All 90 ideal-reference first starts pass at 3.30 V, no load, 1 µF and zero ESR.
The highest peak was 1.8074925 V and the longest settling time was 58.5757 µs.
For the enabled 5 ns transition from 2.97 to 3.63 V, all 90 reference traces
passed the seven-device gate limit. The worst stress was 3.0538416 V. The
other transient stress campaigns in the earlier record predate the pass-gate
clamp. The full row 13 window and all-device row 1 stress remain open.
[First starts](cases.csv) · [Peak waveform](su-ss-bcs-125c-supply-first-r200-noload.dat.xz) ·
[Settling waveform](su-ff-wcs-125c-supply-first-r10-noload.dat.xz) ·
[Line stress](gate_line.csv) · [Startup and line receipts](startup-line-receipts.tar.gz)

## Reproduction

Use the [joint bench setup](../../README.md) with a separate empty directory
per campaign. Stage the settled bench with `gate_settled.py stage`, simulate
its `startup0.request.json` with local KLT, then use `gate_settled.py reduce`.
A failed static group prevents a whole-grid pass. Each graded group in
the table uses `CampaignInputs.verify`, `read_draws` and `summarize`.
Stage DC, PSRR and load step with `run.py stage` and run the `dc*`, `psrr*`
and `loadstep*` requests. The tables use the joint reducer's `dc_rows`,
`psrr_rows` and `loadstep_rows` on the receipt-verified output.

For loop gain, use the [row 9 staging and reduction instructions](../../../ldo-cmos5l-softstart/README.md#regulator-only-psrr-row-9).
The local replay ran `ngspice -n -b <staged-deck>` in a fresh directory per
point with the staged includes. Both circuits used the same generator and grader.
