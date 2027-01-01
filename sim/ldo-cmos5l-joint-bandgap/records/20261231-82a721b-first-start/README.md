# First start and gate stress on the resized core, with settled-state mismatch

This record supersedes [20261231-74b11cc-first-start](../20261231-74b11cc-first-start/README.md).
That one was taken before the core was resized on main (feedback resistors and
compensation capacitor), and left the Msscharge margin open: cold drains still
falling after 200 ms, and no mismatch.

Everything here is **simulated**, at schematic level.

## Startup: 90/90 pass, zero missing or invalid traces

| Measured extreme | Limit | MOS / resistor / temperature | VIN ramp | ngspice waveform |
|---|---|---|---:|---|
| Peak 1.8010827 V (0.060 % overshoot) | ≤ 1.836 V | fs / wcs / 27 °C | 10 µs | [Fast ramp](su-fs-wcs-27c-supply-first-r10-noload.dat.xz) |
| Settling 253.0612 µs | ≤ 3000 µs | ff / typ / 125 °C | 200 µs | [Longest settling](su-ff-typ-125c-supply-first-r200-noload.dat.xz) |

Supply-first, no load, 1 µF, 0 Ω ESR, ideal 1.200 V reference, 2 µA compliant
bias sink, 3.30 V, 2 µs maximum timestep. [Per-case log](cases.csv)

## Msscharge at 3.63 V: 3.2674 V worst, 33 mV inside the 3.3 V limit

Msscharge's drain-side node (SSX) is set by leakage while disabled. A DC
operating point with EN low is the limit of a hold of any length. Each of the 45
corners was solved once with mismatch off and 500 times with MOS and resistor
mismatch (the PDK's `_mismatch` sections, `mm_ok=1`), each draw holding one
regulator on the ideal reference and one on the real bandgap.

| Msscharge, worst | Value | Corner |
|---|---:|---|
| Mismatch off | 3.2630 V | 125 °C |
| 45 000 mismatch traces (22 500 draws × 2) | 3.2674 V | ss / typ / 125 °C |
| Largest at 27 °C, mismatch included | 2.5347 V | |
| Largest at −40 °C, mismatch included | 2.4219 V | |

All 45 000 traces keep all five devices within 3.3 V.
[Per-corner statistics](gate_settled.csv)

The cold and room-temperature drains were then confirmed in time: 30 corners
held disabled for 100 s (10 ms maximum timestep), 60/60 traces within 3.3 V.
SSX moves at most 0.16 mV between 50 s and 100 s and ends within 0.84 mV of the
DC point. [Per-trace log](gate_long.csv)

**The margin is in temperature as much as in volts.** The same DC point at
ss / typ, mismatch off, gives 3.263 V at 125 °C, 3.316 V at 130 °C and 3.356 V
at 135 °C. The limit holds over the specified −40 to 125 °C and is exceeded
a few kelvin above it.

## Enable and disable at 3.63 V: 180/180 traces within 3.3 V

VIN and EN at 3.63 V, EN falling at 3610 µs, run to 4200 µs.

| Device | Ideal reference and real bandgap, worst |
|---|---:|
| Msscharge | 2.5942 V |
| Msscas | 1.4606 V |
| Mssclamp | 1.4606 V |
| Mssreset | 2.9033 V |
| Mssin | 1.4488 V |

[Per-trace log](gate_stress.csv) · Limiting waveforms:
[Mssreset](stress-su-ff-wcs--40c-supply-first-r10-noload.dat.xz),
[Msscharge](stress-su-ff-wcs-125c-supply-first-r10-noload.dat.xz)

One of the 90 decks, fs / wcs / −40 °C with a 200 µs ramp, did not converge on
the fleet: `Timestep too small` at 3.61062 ms, during the disable edge, node
`xj.xamp.enb`. It was rerun locally with the maximum timestep cut from 2 µs to
0.5 µs, which completed. The two traces of that corner come from the
[rerun](stress-retry-su-fs-wcs--40c-supply-first-r200-noload.dat.xz).

## 200 ms disabled hold: 90/90 traces within 3.3 V

The same grid as the superseded record. [Per-trace log](gate_hold.csv) ·
[Msscharge at 125 °C](hold-su-ss-wcs-125c-supply-first-r10-noload.dat.xz).
At the end of the hold, VIN current of the regulator on the real bandgap,
counting the 2 µA bias sink and excluding the reference, was at most 2.593 µA
(ff / bcs / 125 °C). Spec row 11 allows < 3 µA.

## Not covered

- Only the five soft-start devices. The inherited disable device, EN inverter and
  pull-down still see VIN, so spec row 1 stays open.
- Mismatch is what the PDK models give. No separate junction or off-state leakage
  spread, no global process draws beyond the five MOS corners, no layout.
- Above 125 °C or 3.63 V, except the three temperature points stated.
- The reset gate of 0.8 × ENB was not checked with EN below VIN.
- Disable with the reference unpowered, re-enable, short circuit, load steps.
- Monotonicity and the wider supply, load, capacitance and ESR window (row 13).

## Reproduction

Design and bench revision `82a721b`. ngspice 47, batch fleet jobs: startup
`klt-sim-8c64aaf45242`, enable/disable `klt-sim-8774285e4ff3`, 200 ms hold
`klt-sim-5115441090b3`, 100 s hold `klt-sim-f28827e01d54`, mismatch
`klt-sim-f9cc030b7f30`. IHP-Open-PDK `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`.
[Staged model and netlist hashes](provenance.json) ·
[Commands](../../README.md#first-start-replay-for-issue-30)
