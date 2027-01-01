# Soft-start geometries inside the pinned model range

This record supersedes [20261231-4f6aab8-first-start](../20261231-4f6aab8-first-start/README.md)
and [20261231-c2e8d56-settled](../20261231-c2e8d56-settled/README.md) for the
current circuit. Those used a 44 µm `Msscharge` channel and a single 20 µm
`Mssin` finger, outside the range stated in `sg13g2_moshv_parm.lib`
(L 0.40 to 10 µm for PMOS, W 0.30 to 10 µm). Their timing and stress figures
relied on model extrapolation.

| Device | Before | Now |
|---|---|---|
| `Msscharge` | L = 44 µm | L = 10 µm |
| `Mssin` | W = 20 µm, ng = 1 | W = 20 µm, ng = 2 |
| `Rssbot` | one `rhigh`, b = 159 (limit 100) | `Rssbot1` + `Rssbot2`, b = 79 each |

The shorter `Msscharge` charges the ramp faster. Everything here is
**simulated**, at schematic level.

## Startup, 3.30 V: 90/90 pass

Fleet job `klt-sim-f5760ac3d555`, ngspice 47. Supply-first, no load, 1 µF,
0 Ω ESR, ideal 1.200 V reference, default solver options. [Per-case log](cases.csv)

| Measured extreme | Limit | MOS / resistor / temperature |
|---|---|---|
| Peak 1.8070 V | ≤ 1.836 V | ss / bcs / 125 °C |
| Settling 61.23 µs | ≤ 3000 µs | ff / wcs / 125 °C |

## Gate stress, 3.63 V, `gmin=1e-18`

200 ms disabled hold: 90/90 traces within 3.3 V, worst 2.9082 V on `Mssreset`
and `Mssxhold` ([log](gate_hold.csv)). Fleet job `klt-sim-06796afe0f20` solved
44 of 45 decks. `su-ss-typ--40c-supply-first-r10-noload` stopped with
"timestep too small" in the bandgap's PNP during the VIN ramp. That one deck
was run locally with `method=gear` added to its `.options` card, a deviation
from the other 44.

Enable and disable: only three local probes (ss/typ/−40 °C, ff/wcs/−40 °C and
ff/wcs/125 °C, both references). The worst was 2.9073 V.

## Not run on this circuit

The fleet refused these for lack of vCPU budget, or they had not returned
when this record was written:

- enable and disable gate stress (180 traces), reference off (270), 100 s hold (60);
- settled DC with mismatch (45 000 draws);
- 405-point DC grid, PSRR, load step and the 7,290-point loop-gain grid.

The soft-start branch is idle once the output has settled, but that does not
replace these runs. No comparison figure from the superseded records is
claimed for this circuit.

When the load-step comparison is rerun, label peak counts with their timestep.
Review of `30e6406` reported that at sf/wcs, −40 °C, 3.30 V, 0.33 µF, 0 Ω ESR,
bandgap reference, the falling-edge peak crosses 150 mV differently between old
and new circuits as the timestep goes from 12.5 ns to 3.125 ns, with both
already oscillating. That replay was not repeated here.

## Reproduction

[Staged model and netlist hashes](provenance.json) ·
[Commands](../../README.md#first-start-replay-for-issue-30)
