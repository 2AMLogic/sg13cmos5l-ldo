# First start and gate stress with a ramp charge path independent of the reference

This record supersedes [20261231-ffecf33-first-start](../20261231-ffecf33-first-start/README.md).
Its circuit let SSX follow the reference pin. With the reference supply switched
off apart from VIN, Msscharge reached 3.38 V gate to drain at the EN edge
(ff / wcs / 125 °C). Its transient reducer also accepted a truncated trace.

Msscas is now gated from SSEN instead of INN, and a 0.5 / 8 µm PMOS diode,
Mssd, sits between it and SSR.

Everything here is **simulated**, at schematic level.

## Startup: 90/90 pass, zero missing or invalid traces

| Measured extreme | Limit | MOS / resistor / temperature | VIN ramp |
|---|---|---|---:|
| Peak 1.8010 V | ≤ 1.836 V | fs / wcs / 27 °C | 10 µs |
| Settling 263.82 µs | ≤ 3000 µs | ff / wcs / 125 °C | 10 µs |

Supply-first, no load, 1 µF, 0 Ω ESR, ideal 1.200 V reference, 3.30 V, default
solver options. [Per-case log](cases.csv)

## Transients at 3.63 V, `gmin=1e-18`

| Device, worst | Enable and disable (180/180) | Reference off (270/270) | 200 ms hold (90/90) | 100 s hold (60/60) |
|---|---:|---:|---:|---:|
| Msscharge | 2.3321 V | 2.7586 V | 1.6587 V | 1.6648 V |
| Msscas | 2.7512 V | 2.7549 V | 2.8081 V | 2.8119 V |
| Mssd | 1.9317 V | 1.6674 V | 0.7950 V | 0.7950 V |
| Mssxhold | 2.9033 V | 2.9033 V | 2.9041 V | 2.9041 V |
| Mssclamp | 1.4682 V | 1.5722 V | 1.4298 V | 1.4298 V |
| Mssreset | 2.9033 V | 2.9033 V | 2.9041 V | 2.9041 V |
| Mssin | 1.4524 V | 1.3831 V | 0.6530 V | 0.6530 V |

Logs: [enable/disable](gate_stress.csv), [reference off](gate_refoff.csv),
[200 ms](gate_hold.csv), [100 s](gate_long.csv). The reducer requires each trace
to cover the whole run with no gap, to sample every source breakpoint and to
follow its VIN, EN and reference-supply waveforms.

The reference-off replay drops the bandgap supply and the ideal reference to
0 V while VIN stays up. Worst Msscharge per sequence, over 45 corners:

| Reference supplies fall (EN falls at 3610 µs) | Ideal | Bandgap |
|---|---:|---:|
| 3100 to 3101 µs | 2.7567 V | 2.7586 V |
| 3607 to 3608 µs | 2.5635 V | 2.5025 V |
| 3610.5 to 3610.6 µs | 2.3321 V | 2.3321 V |

## Disabled VIN current

At the end of the 200 ms hold, VIN current of the regulator on the real
bandgap, counting the 2 µA bias sink and excluding the reference, is at most
2.593 µA (ff / bcs / 125 °C). Spec row 11 allows < 3 µA.

With the bandgap supply at 0 V the same case draws 2.594 µA. The superseded
circuit drew 3.118 µA and the core without soft start 2.261 µA. This is one
corner, run locally with ngspice 47.

## Settled DC state with mismatch: not available for this circuit

The 45-corner, 500-draw sweep (`klt-sim-fe764203c671`) had not finished when
this record was written. The superseded record's 45 000-draw result does not
apply to the revised circuit. One local DC point with mismatch off
(ff / wcs / 125 °C) gives Msscharge 1.4336 V, Msscas 2.6973 V and
Mssxhold 2.9022 V.


## Not covered

- Only the soft-start devices. The inherited disable device, EN inverter and
  pull-down still see VIN, so spec row 1 stays open.
- The settled DC state was solved with the reference powered.
- Mismatch is what the PDK models give. No separate leakage spread, no layout.
- The 405-point DC grid, PSRR, loop gain and load step were not rerun.
- Monotonicity and the wider supply, load, capacitance and ESR window (row 13).

## Reproduction

Design and bench revision `4f6aab8`. ngspice 47, batch fleet jobs: startup
`klt-sim-47482ed9a658`, enable/disable `klt-sim-9cf70f1291c8`, reference off
`klt-sim-01c27f96246f`, 200 ms hold `klt-sim-00d9a20c4911`, 100 s hold
`klt-sim-46ac42633989`. IHP-Open-PDK
`f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`.
[Staged model and netlist hashes](provenance.json) ·
[Commands](../../README.md#first-start-replay-for-issue-30)
