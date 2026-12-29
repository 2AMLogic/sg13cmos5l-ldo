# ldo-cmos5l-pvt-sweep

The regulator core's DC, loop-gain, PSRR and amplifier-input benches. The first
three are `2AMLogic/sg13g2-ldo`'s, migrated at `300cf661`
([DR-0001](../../spec/decision-records/DR-0001-migrate-sg13cmos5l-ldo-core.md));
PDK resolution, model staging and corner names are this repo's `sim/harness`.
Every figure is **simulated**, at schematic level.

| Path | What |
|---|---|
| `run.py` | Renders the decks and submits them to the batch fleet (`klt sim` deck list) |
| `reduce.py` | Raw outputs to `records/` |
| `testbench/` | Bench templates |
| `inherited/` | The source core netlist, unchanged (0.90 V), for the before/after comparison |
| `ac_metrics.py`, `dc_metrics.py` | The source's trace parsers |
| `records/` | Append-only results |

```bash
source sim/env.sh
cd sim/ldo-cmos5l-pvt-sweep
python3 run.py probe                                  # one corner, local ngspice
python3 run.py grid --wait 600 --out /tmp/ldo-grid    # the campaign, batch fleet
python3 run.py reduce /tmp/ldo-grid <record-id>     # write records/<record-id>.*
```

## Benches

| Bench | Stimulus | Grid |
|---|---|---|
| DC | VIN 1.80..2.20 V in 5 mV steps (dropout) plus 2.97/3.30/3.63 V, at 0, 1 and 50 mA | 5 MOS x 3 res x 3 temp |
| Loop gain | series break at FB, AC 1 Hz..10 GHz | the same, x VIN 2.97/3.30/3.63 x ESR 0/0.5 ohm x load 0/1/50 mA x C 0.33/1/4.7 uF |
| PSRR | 1 V AC on VIN, 1 Hz..100 MHz | as loop gain |
| Cc value | loop gain with XCc width x 0.8, 0.9, 1.1, 1.2 | 45 points, VIN 3.30 V, ESR 0 |
| Amplifier input range | amplifier alone, input 0.30..2.40 V, output held at VIN - 1.0 V | 5 MOS x 3 temp x 3 VIN, res_typ |

Limits of the method:

- The loop gain is a single series injection. It is exact only while the
  amplifier input draws no AC current; `sg13g2-ldo` issue #135 has the
  two-injection check, which is not migrated.
- The MoM capacitor has one model value at every corner, and it is not
  validated on CMOS5L silicon. The value sweep bounds sensitivity only.
- No mismatch, no layout parasitics, ideal reference and bias current.
- The startup bench is in [`../ldo-cmos5l-softstart`](../ldo-cmos5l-softstart/README.md).
