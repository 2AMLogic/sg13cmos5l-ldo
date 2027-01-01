# design

Schematics (xschem), SG13CMOS5L, 3.3 V devices only.

| Path | What |
|---|---|
| `sg13cmos5l/ldo_core_cmos5l.sch` | Pass device, divider with AC bypass, enable devices, pass-gate clamp. 1.2 V reference, 1.8 V out |
| `sg13cmos5l/ldo_erramp_cmos5l.sch` | Two-stage error amplifier with AC damping of its first-stage mirror and `Rclamp` in the output pull-down |
| `sg13cmos5l/netlist/` | Netlists used by the benches |
| `reuse/sg13cmos5l-bandgap/` | Byte copy of the pinned bandgap netlist and its license; never edited here (`reuse.lock.json`) |

Imported from `2AMLogic/sg13g2-ldo`
([DR-0001](../spec/decision-records/DR-0001-migrate-sg13cmos5l-ldo-core.md)).
The long schematic headers are the source's and describe the 0.90 V circuit
where they mention the divider.

## Loop compensation

The split NMOS mirror provides AC damping. `Mac` shares the reference-side
mirror leg. `Chp` and `Chp2` couple pass-gate motion into that leg, and the
matched divider on the other leg couples VIN for supply rejection. The
long-channel HV NMOS devices `Mhp1` and `Mhp2` restore both gates to the diode
node at DC. `Rbias` feeds the diode-connected `Mrbd` from VIN. `Mrbd` uses a
0.6 µm gate and references the bias to the mirror diode node. This keeps
`Mhp1` and `Mhp2` in weak inversion for high incremental resistance. The
resistive feed removes the bias PMOS whose gate-to-drain voltage exceeded
3.3 V during shutdown and enable.

The Miller network still connects the second-stage output to its input.
`Cdiv` adds phase lead across the upper feedback resistor. The poly resistor
`Rin` is in series with the high-impedance amplifier input. It works with the
input capacitance to attenuate the regulator's GHz feedthrough. The load
step, PSRR and stability measurements use the generated core netlist.
[Row 14 simulation report](../sim/ldo-cmos5l-pvt-sweep/ROW14.md)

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

Regenerate a netlist, from the repo root:

```bash
export PDK_ROOT=... PDK=ihp-sg13cmos5l
klt netlist design/sg13cmos5l/ldo_core_cmos5l.sch --rcfile design/xschemrc \
  --relative-paths -o design/sg13cmos5l/netlist/ldo_core_cmos5l.spice
```
