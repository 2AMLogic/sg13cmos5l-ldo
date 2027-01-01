# Enabled VIN step and first-start replay

These schematic simulations use the circuit in `7f260c1f01a724b7a9733d3ba0ec5e4530878d68`.
They supersede the [10 × 10 µm capacitor measurements](../20261231-geometry-first-start/README.md)
because the VIN-to-SSX capacitor changed. The previous circuit exceeded the
3.3 V gate limit during an enabled line rise. Reducing `Cssx` to 4 × 4 µm
reduces the charge coupled from VIN into SSX while retaining the power-up
connection. Both schematic exports reproduce the committed simulation netlists.

## Enabled line rise

At no load, 1 µF and zero ESR, each regulator starts in regulation with EN tied
to VIN at 2.97 V. VIN rises to 3.63 V at 2 µs. The table gives peak
|V(SSX) − V(SSEN)| in volts at ss/wcs, −40 °C. This is the gate-to-source
stress of both `Msscas` and `Mssxhold`. Each pre/post pair used the same deck
and model files. Trapezoidal integration used a 0.25 ns maximum step, with
`gmin=1e-18` and `reltol=1e-5`.

| Rise | 10 × 10 µm, ideal | 4 × 4 µm, ideal | 10 × 10 µm, bandgap | 4 × 4 µm, bandgap |
|---|---:|---:|---:|---:|
| 5 ns | 3.307338 | 3.053788 | 3.303377 | 3.049632 |
| 10 ns | 3.301603 | 3.049533 | 3.297553 | 3.045161 |
| 20 ns | 3.291050 | 3.041873 | 3.286850 | 3.037210 |

With Gear and a 0.125 ns maximum step, all four 5 ns peaks agreed within
1 µV. On the revised circuit the 5 ns sweep crossed all 45 MOS, resistor/PNP
and temperature corners with both references. All 90 traces passed the 3.3 V
limit on every gate-to-source, drain and body pair of the seven soft-start
devices. The largest stress was 3.0538373 V at ss/bcs, −40 °C, ideal
reference. [Per-case peaks](gate_line.csv) · [Worst-corner waveform](line-ss-bcs--40c-5ns.dat.xz) · [Review-corner waveform](line-ss-wcs--40c-5ns.dat.xz)

## First start

All 90 ideal-reference, supply-first cases passed with zero missing or invalid
traces. Each used VIN = 3.30 V, a discharged 1 µF output, zero ESR and no
load, and ran for 3.2 ms after the start of EN. The 10 µs supply ramp gave
both extremes. [Per-case results](cases.csv)

| Measurement | Maximum | Limit | Corner and waveform |
|---|---:|---:|---|
| Peak VOUT | 1.8074971 V (0.41651% overshoot) | 1.836 V | [ss/bcs, 125 °C](su-ss-bcs-125c-supply-first-r10-noload.dat.xz) |
| Settling time | 58.63759 µs | 3000 µs | [ff/wcs, 125 °C](su-ff-wcs-125c-supply-first-r10-noload.dat.xz) |

## Other gate-stress measurements

All transient campaigns grade the same seven devices with both references
and use `gmin=1e-18`. At both hold lengths, the default solver stopped during the VIN ramp
at tt/typ and ss/typ, both at −40 °C, in the bandgap. These four decks
completed with Gear. Their KLT receipts identify the effective deck and
graded wave. [200 ms retry decks](gate_hold-retries) · [100 s retry decks](gate_long-retries)

| Mode | Passing reference traces | Maximum gate stress |
|---|---:|---:|
| [Enable and disable](gate_stress.csv) | 180/180 | 2.907361 V |
| [200 ms disabled hold](gate_hold.csv) | 90/90 | 2.907665 V |
| [Reference power-down](gate_refoff.csv) | 270/270 | 2.907389 V |
| [100 s disabled hold at −40 and 27 °C](gate_long.csv) | 60/60 | 2.907665 V |

At tt/typ, 27 °C, the settled disabled-state probe passed for both nominal
cores and all 500 mismatch draws per reference. The largest gate stress was
2.90748 V. The complete 45-corner mismatch campaign, DC regulation grid,
PSRR, load-step and loop-gain comparisons remain unverified on this circuit.
The broader row 13 startup window and gate stress on inherited devices also
remain open. [Settled probe](settled-tt-typ-27c.csv)

## Reproduction and receipts

Use the [staging and reduction commands](../../README.md#first-start-replay-for-issue-30)
with KLT `a14b44f112950352b0c3ee8b27615917e21b952c` and ngspice 47.
These runs used the local KLT backend with one worker per campaign. The
models came from IHP-Open-PDK `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`.
The compiled OSDI files used OpenVAF-Reloaded v24.0.2mob with a generic CPU
target. [Core and model hashes](provenance.json)

The [receipt archive](klt-receipts.tar.xz) contains each graded unit's
original KLT receipt, the settled probe outputs and diagnostics for failed
solver attempts. Hashes in the CSVs refer to the uncompressed output bytes.
For the paired line replay, stage `gate_stress.py stage <work> --line` and
use `line-ss-wcs--40c-5ns.spice`. For the 10 and 20 ns rises, move the end
of the VIN ramp from 2.005 µs to 2.010 or 2.020 µs. Use the core from
`1be352145b8ed7feeca6189746293f8f164a21ff` for the 10 × 10 µm measurements.

Two negative replays exercised the receipt checks. Staging the current
settled bench and supplying the archived `20261231-c2e8d56-settled` results
failed on the included core and OSDI hashes. Substituting the ss/wcs, 125 °C
200 ms waveform under all 45 hold case names failed on the output digest.
Both reducers stopped before writing a CSV.
