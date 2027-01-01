# First start and gate stress with a defined disabled bias for Msscharge

This record supersedes [20261231-82a721b-first-start](../20261231-82a721b-first-start/README.md).
Its conclusion that Msscharge stays within 3.3 V was wrong. With EN low, its
drain (SSX) was set by leakage, and ngspice's default `gmin` (1e-12 S), which
the settled bench's `.control` `option` lost on every `reset`, raised that node.
With `gmin=1e-18` the same circuit reaches 3.45 to 3.63 V gate-to-drain. That
record also counted failed mismatch solves as draws.

The circuit now holds SSX with `Mssxhold`, a 0.5 / 10 µm diode-connected HV NMOS
from SSEN (about 0.77 × VIN while disabled, 0 V while enabled).

Everything here is **simulated**, at schematic level.

## Msscharge at 3.63 V, settled disabled state

Each of the 45 corners was solved as a DC operating point with EN low, once with
mismatch off and 500 times with MOS and resistor mismatch, on the ideal
reference and on the real bandgap. Every solve succeeded; the reducer rejects a
failed or nonfinite one. Solver options are netlist cards:
`reltol=1e-5 abstol=1e-15 gmin=1e-18 itl1=500`.

| Msscharge gate to drain, worst | Value |
|---|---:|
| Mismatch off | 2.0535 V |
| 45 000 mismatch traces | 2.1936 V |
| 125 °C | 2.1936 V |
| 27 °C | 2.0671 V |
| −40 °C | 2.0059 V |

The worst case is settled-ff-wcs-125c on the bandgap reference. The margin to 3.3 V is
1.11 V, and all five soft-start devices are within the limit in every
draw. [Per-corner statistics](gate_settled.csv)

## The result does not depend on gmin

DC point, mismatch off, ideal reference, `reltol=1e-5 abstol=1e-15`, local
ngspice 47. The values are the same for `gmin` = 1e-12, 1e-18 and 1e-20 S, and
`option` after the solve reports the requested settings.

| MOS / resistor / temperature | SSX | Msscharge gate to drain |
|---|---:|---:|
| ss / typ / 125 °C | 1.6536 V | 1.9730 V |
| ss / typ / 27 °C | 1.7614 V | 1.8657 V |
| fs / typ / −40 °C | 1.8261 V | 1.8017 V |

## Startup: 90/90 pass, zero missing or invalid traces

| Measured extreme | Limit | MOS / resistor / temperature | VIN ramp |
|---|---|---|---:|
| Peak 1.8010825 V | ≤ 1.836 V | fs / wcs / 27 °C | 10 µs |
| Settling 249.1908 µs | ≤ 3000 µs | ff / typ / 125 °C | 200 µs |

Supply-first, no load, 1 µF, 0 Ω ESR, ideal 1.200 V reference, 3.30 V, default
solver options. [Per-case log](cases.csv)

## Transients at 3.63 V, `gmin=1e-18`

Other tolerances are the ngspice defaults.

| Device, worst | Enable and disable (180/180) | 200 ms hold (90/90) | 100 s hold (60/60) |
|---|---:|---:|---:|
| Msscharge | 2.2203 V | 2.0651 V | 2.0463 V |
| Msscas | 1.4678 V | 1.5143 V | 1.5143 V |
| Mssclamp | 1.4687 V | 1.5144 V | 1.5144 V |
| Mssreset | 2.8962 V | 2.8962 V | 2.8962 V |
| Mssin | 1.4517 V | 0.6448 V | 0.6448 V |

Logs: [enable/disable](gate_stress.csv), [200 ms](gate_hold.csv),
[100 s](gate_long.csv). All 90 enable/disable decks converged on the fleet.

`Mssxhold` has gate tied to drain. Its gate reaches at most SSEN (under 2.9 V)
against the body, and while enabled SSX (about 2 V) against the source.

At the end of the 200 ms hold, VIN current of the regulator on the real
bandgap, counting the 2 µA bias sink and excluding the reference, is at most
2.692 µA (ff / bcs / 125 °C). Spec row 11 allows < 3 µA.

## Not covered

- Only the soft-start devices. The inherited disable device, EN inverter and
  pull-down still see VIN, so spec row 1 stays open.
- Disabled with the reference unpowered was not simulated.
- Mismatch is what the PDK models give. No separate leakage spread, no layout.
- The 405-point DC grid, PSRR, loop gain and load step were not rerun.
  `Mssxhold` is off while enabled.
- Monotonicity and the wider supply, load, capacitance and ESR window (row 13).

## Reproduction

Design and bench revision `ffecf33`. ngspice 47, batch fleet jobs: startup
`klt-sim-924698712826`, enable/disable `klt-sim-62e756c0befd`, 200 ms hold
`klt-sim-52b87bbb17a8`, 100 s hold `klt-sim-5ac001ede0b2`, mismatch
`klt-sim-466bf691ac6a`. IHP-Open-PDK `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`.
[Staged model and netlist hashes](provenance.json) ·
[Commands](../../README.md#first-start-replay-for-issue-30)
