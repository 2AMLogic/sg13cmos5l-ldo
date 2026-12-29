# ldo-cmos5l-joint-bandgap

The regulator core with the real
[`sg13cmos5l-bandgap`](https://github.com/2AMLogic/sg13cmos5l-bandgap) as its
reference (issue #6). Every figure is **simulated**, at schematic level.

| Path | What |
|---|---|
| `run.py` | Renders decks, checks the bandgap hash, submits to the batch fleet |
| `reduce.py` | Raw outputs to `records/` |
| `testbench/` | Bench templates (`head.spice.tmpl` is shared) |
| `records/` | Append-only results |

```bash
source sim/env.sh
cd sim/ldo-cmos5l-joint-bandgap
python3 run.py stage  /tmp/joint                 # render every deck
python3 run.py probe  /tmp/joint dc-tt-typ-27c-330   # one unit, local ngspice
python3 run.py submit /tmp/joint                 # all benches, batch fleet
python3 run.py reduce /tmp/joint <record-id>     # write records/<record-id>.*
```

## The joint netlist

`design/reuse/sg13cmos5l-bandgap/bandgap_top.spice` is a byte copy of the
bandgap's netlist at the commit in [`reuse.lock.json`](../../reuse.lock.json).
`run.py` refuses to stage if its sha256 differs. The export leaves the top
`.subckt` commented out, so `run.py` writes a wrapped copy that changes those
two lines and drops `.end`. No device card changes. The resistors' substrate
node is the global `sub!`, tied to 0 V.

Outside the Monte Carlo both netlists are used as committed. For the Monte
Carlo a generated bandgap copy adds `mm_ok=1` to each MOS and resistor card,
and the control copy of the regulator sets `mm_ok=0`. The full diff is
`netlist-diffs.patch` in each record's raw archive.

## Benches

| Bench | What | Grid |
|---|---|---|
| `dc` | VOUT and supply currents, one ammeter per block, bandgap-fed (J) and ideal 1.2 V (I) in one deck. Also two bias-source study circuits | 45 corners x VIN 2.97/3.30/3.63, loads 0/1/50 mA |
| `psrr` | J and I, and VIN to VREF; capacitance into the reference pin | 45 x VIN x ESR 0/0.5, loads 0/1/50 mA, C 0.33/1/4.7 uF, at 1 Hz / 1 kHz / 100 kHz |
| `startup` | Supply first then enable, and both together | 45 x 2 orders x 10/200 us ramp x no load/36 ohm, VIN 3.30 |
| `loadstep` | 1 to 50 mA and back, 1 us edges, with the reference pin | 45 x C 0.33/1/4.7 uF x ESR 0/0.5, VIN 3.30 |
| `mc` | Draws by `reset` with `setseed`, 100 per deck | see the record |

Corners: MOS tt/ff/ss/sf/fs x res typ/bcs/wcs x -40/27/125 C, the same 45 as
`ldo-cmos5l-pvt-sweep`. `cornerPNP.lib` takes the section with the resistor's
name.

## Method notes and limits

- **Bias sink.** DC, PSRR, load step and Monte Carlo use an ideal 2 uA sink.
  Startup uses a sink that fades to zero below 0.2 V on its node, so it draws
  nothing from an unpowered pin.
- **Monte Carlo MOS section.** The PDK has no MOS section with both global and
  per-device terms. `run.py` generates `mos_tt_stat_mm` from `mos_tt_stat` by
  swapping in the mismatch device library.
- **Missing mismatch terms.** `pnpMPA` has no per-instance mismatch model, so
  the bandgap's bipolar matching is not in any draw. Statistical sections exist
  at typ only. No layout gradients or parasitics. The 2 uA sink does not vary.
  The MoM capacitor has one value (no effect at DC).
- No phase margin is measured here. The joint loop differs from the
  ideal-reference loop only by the reference's output impedance on a gate.
