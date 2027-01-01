# design

Schematics (xschem), SG13CMOS5L, 3.3 V devices only.

| Path | What |
|---|---|
| `sg13cmos5l/ldo_core_cmos5l.sch` | Pass device, divider, enable devices and pass-gate clamp. 1.2 V reference, 1.8 V out |
| `sg13cmos5l/ldo_erramp_cmos5l.sch` | Error amplifier with row 9 compensation, a bias-charged soft-start capacitor and `Rclamp` in the output pull-down |
| `sg13cmos5l/netlist/` | Netlists used by the benches |
| `reuse/sg13cmos5l-bandgap/` | Byte copy of the pinned bandgap netlist and its license; never edited here (`reuse.lock.json`) |

Imported from `2AMLogic/sg13g2-ldo`
([DR-0001](../spec/decision-records/DR-0001-migrate-sg13cmos5l-ldo-core.md)).
The long schematic headers are the source's and describe the 0.90 V circuit
where they mention the divider.

## Pass-gate clamp

The pass device's |V_SG| is kept within 3.3 V up to V_IN = 3.63 V by two parts
(issue #31):

- `Mcl1`–`Mcl3` (HV PMOS, 12 µm / 0.5 µm, diode connected, each body at its own
  source) in series from V_IN to the pass gate. The narrower devices reduce
  subthreshold current at hot fast corners during regulation.
- `Rclamp` (`rhigh`, 1 µm × 7 µm, about 10.5 kΩ) between the drain of `Mn3` and the amplifier
  output. It limits the current the clamp has to supply when the loop saturates
  while retaining enough pass-gate drive at 50 mA near dropout.

A clamp referred to V_IN was chosen over a fixed floor on the gate node, which
would have taken gate drive away in dropout. Evidence and limits:
[`sim/ldo-cmos5l-gate-clamp/`](../sim/ldo-cmos5l-gate-clamp/README.md).

Run the following from the repo root to regenerate both netlists.

```bash
export PDK_ROOT=... PDK=ihp-sg13cmos5l
for cell in ldo_erramp_cmos5l ldo_core_cmos5l; do
  klt netlist "design/sg13cmos5l/$cell.sch" --rcfile design/xschemrc \
    --relative-paths -o "design/sg13cmos5l/netlist/$cell.spice" || exit 1
done
```
