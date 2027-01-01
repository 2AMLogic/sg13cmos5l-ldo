# First start and gate stress with the clamped soft start

This record supersedes [20261231-2f6fa25-first-start](../20261231-2f6fa25-first-start/README.md).
That circuit passed the startup limits but put 3.63 V across the gate oxide of
Mssreset and Msscharge, which DR-0002 limits to 3.3 V. Its record is kept as
measured. [Gate rating](../../../../spec/decision-records/DR-0002-target-spec.md#gate-rating-33-v-against-a-363-v-supply)

Everything here is **simulated**, at schematic level.

## Startup: 90/90 pass, zero missing or invalid traces

| Measured extreme | Limit | MOS / resistor / temperature | VIN ramp | ngspice waveform |
|---|---|---|---:|---|
| Peak 1.8013657 V (0.0759 % overshoot) | ≤ 1.836 V | ss / wcs / 125 °C | 10 µs | [Fast ramp](su-ss-wcs-125c-supply-first-r10-noload.dat.xz) |
| Settling 253.4752 µs | ≤ 3000 µs | ff / typ / 125 °C | 200 µs | [Longest settling](su-ff-typ-125c-supply-first-r200-noload.dat.xz) |

Same stimulus and grading as the superseded record: supply-first, no load,
1 µF, 0 Ω ESR, ideal 1.200 V reference, 2 µA compliant bias sink, 3.30 V,
2 µs maximum timestep. [Per-case log](cases.csv)

## Gate stress at 3.63 V: 180/180 traces within 3.3 V

The same 90 decks with VIN and EN at 3.63 V and EN falling at 3610 µs, run to
4200 µs. Each deck holds one regulator on the ideal reference and one on the
pinned real bandgap, hence 180 traces. Each figure is the largest
|V(gate) − V(drain, source or body)| over the whole trace.

| Device | Ideal reference | Real bandgap |
|---|---:|---:|
| Msscharge | 2.5833 V | 2.5942 V |
| Msscas | 1.2470 V | 1.4618 V |
| Mssclamp | 1.2470 V | 1.4619 V |
| Mssreset | 2.9034 V | 2.9034 V |
| Mssin | 1.4526 V | 1.4499 V |

[Per-trace log](gate_stress.csv) · Limiting waveforms:
[Mssreset](stress-su-ff-wcs--40c-supply-first-r10-noload.dat.xz),
[Msscharge](stress-su-ff-wcs-125c-supply-first-r10-noload.dat.xz)

## Disabled hold at 3.63 V: 90/90 traces within 3.3 V

Msscharge's drain node is set by leakage while disabled, so 45 corners power up
with EN low and stay there for 200 ms (10 µs VIN ramp).

| Device | Ideal reference | Real bandgap |
|---|---:|---:|
| Msscharge | 3.2630 V | 3.2630 V |
| Msscas | 1.2003 V | 1.4994 V |
| Mssclamp | 1.2003 V | 1.4994 V |
| Mssreset | 2.9046 V | 2.9046 V |
| Mssin | 0.5409 V | 0.6402 V |

[Per-trace log](gate_hold.csv) · [Limiting Msscharge waveform](hold-su-ss-typ-125c-supply-first-r10-noload.dat.xz)

At the end of the hold, VIN current of the regulator on the real bandgap,
counting the 2 µA bias sink and excluding the reference, was at most
2.593 µA (ff / bcs / 125 °C). Spec row 11 allows < 3 µA.

The 125 °C traces had settled: Msscharge's drain ends at 0.364 V or higher,
which leaves 37 mV of margin to the 3.3 V limit. The 27 °C and −40 °C traces
were still falling at 200 ms, by at most 25 mV per 100 ms from 1.19 V or
higher. Holds longer than 200 ms were not simulated.

## Circuit

- Mssclamp holds the ramp node SSR about one |Vsg| above the reference.
- Rsstop and Rssbot give Mssreset a gate of about 0.8 × ENB.
- Msscas, gated by the reference, keeps Msscharge's drain off ground while SSR
  is held there. Cssx lifts that node with VIN at power-up.

## Not covered

- Only the five devices in the table. The inherited disable device, EN inverter
  and pull-down still see VIN with the regulator disabled or enabled, so spec
  row 1 stays open.
- The reset gate of 0.8 × ENB was not checked with EN below VIN.
- Device mismatch spread on the gate voltages, including the 37 mV margin.
- Disable with the reference unpowered. Both references here stay on.
- Disable is one edge from regulation, with no re-enable. Short circuit and
  load steps were not run.
- Monotonicity and the wider supply, load, capacitance and ESR window (row 13).
- The 1 µs timestep cross-check of the superseded record was not repeated.

## Reproduction

Design and bench revision `74b11cc`. Both netlists were regenerated with
`klt netlist` (xschem 3.4.7). ngspice 47 on the batch fleet; startup job
`klt-sim-81af3a644df2`, stress job `klt-sim-54ca111e88f2`, hold job
`klt-sim-9f303a18db46`. IHP-Open-PDK `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`.
[Staged model and netlist hashes](provenance.json) ·
[Commands](../../README.md#first-start-replay-for-issue-30)
