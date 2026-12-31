# ldo-cmos5l-pvt-sweep

The regulator core's DC, loop-gain, PSRR and amplifier-input benches. The first
three are `2AMLogic/sg13g2-ldo`'s, migrated at `300cf661`
([DR-0001](../../spec/decision-records/DR-0001-migrate-sg13cmos5l-ldo-core.md));
PDK resolution, model staging and corner names are this repo's `sim/harness`.
Every figure is **simulated**, at schematic level.

| Path | What |
|---|---|
| `row14.py`, `row14_side.py` | The stability grid of the current core and its side effects ([ROW14.md](ROW14.md), issue #27). The benches below predate it |
| `run.py` | Renders the decks and submits them to the batch fleet (`klt sim` deck list) |
| `reduce.py` | Raw outputs to `records/` |
| `testbench/` | Bench templates |
| `inherited/` | The source core netlist, unchanged (0.90 V), for the before/after comparison |
| `ac_metrics.py`, `dc_metrics.py` | The source's AC trace parser, and the `wrdata` reader it and `reduce.py` use |
| `records/` | Append-only results |

```bash
source sim/env.sh
cd sim/ldo-cmos5l-pvt-sweep
python3 run.py probe                                  # one corner, local ngspice
python3 run.py grid --wait 600 --out /tmp/ldo-grid    # the campaign, batch fleet
python3 run.py grid corners --wait 600 --out /tmp/ldo-grid  # DC, loop gain, input range
python3 run.py reduce /tmp/ldo-grid <record-id>     # write records/<record-id>.*
```

For row 9, the [matched PSRR and loop-gain campaign](../ldo-cmos5l-softstart/README.md#regulator-only-psrr-row-9)
measures the bare core at the same verified operating points across the three supplies and compensation widths.

## Load-following zero (issue #4)

`zero_track.py` screens test-only copies of the core at `sg13g2-ldo` DR-0015's
six points. Result and verdict rule:
[DR-0003](../../spec/decision-records/DR-0003-load-following-zero-screen.md).

```bash
source sim/env.sh
cd sim/ldo-cmos5l-pvt-sweep
python3 zero_track.py stage /tmp/zero screen1        # or screen2
python3 zero_track.py submit /tmp/zero               # batch fleet
python3 zero_track.py reduce /tmp/zero <record-id>  # refuses an existing id
python3 zero_track.py rescore <old-id> <record-id>   # re-reduce a committed raw archive
python3 zero_track.py tran /tmp/zero fix8 P1         # one local transient (screen1 dir)
```

**Two-injection method.** One deck, two AC analyses on the same circuit: a
series voltage source at `FB` (`Tv = -v(fb)/v(fbamp)`), then a shunt current
injected on the amplifier side with that source held at 0 V
(`Ti = -i_m/i_x`; `i_m` through the series source toward the gate, `i_x` through
a second 0 V source into the gate). The loop gain is
`T = (Tv*Ti - 1)/(Tv + Ti + 2)`. `Tv` alone is the single-injection bench.
`sim/tests/test_zero_track.py` checks it on an analytic loop with finite
loading. The inner loop is measured the same way in `XMn3`'s gate lead, with
the outer loop closed at DC through an inductor and AC-grounded.

## Benches

| Bench | Stimulus | Grid |
|---|---|---|
| DC | VIN 1.80..2.20 V in 5 mV steps (dropout) plus 2.97/3.30/3.63 V, at 0, 1 and 50 mA | 5 MOS x 3 res x 3 temp |
| Loop gain | series break at FB, AC 1 Hz..10 GHz | the same, x VIN 2.97/3.30/3.63 x ESR 0/0.5 ohm x load 0/1/50 mA x C 0.33/1/4.7 uF |
| PSRR | 1 V AC on VIN, 1 Hz..100 MHz | as loop gain |
| Cc value | loop gain with XCc width x 0.8, 0.9, 1.1, 1.2 | 45 points, VIN 3.30 V, ESR 0 |
| Amplifier input range | amplifier alone, input 0.30..2.40 V, output held at VIN - 1.0 V | 5 MOS x 3 temp x 3 VIN, res_typ (`grid corners`: x 3 res) |

Limits of the method:

- The loop gain of the PVT benches below is a single series injection. It is
  exact only while the amplifier input draws no AC current; only
  `zero_track.py` runs the two-injection check.
- The MoM capacitor has one model value at every corner, and it is not
  validated on CMOS5L silicon. The value sweep bounds sensitivity only.
- No mismatch, no layout parasitics, ideal reference and bias current.
- The startup bench is in [`../ldo-cmos5l-softstart`](../ldo-cmos5l-softstart/README.md).
