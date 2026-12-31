# design

Schematics (xschem), SG13CMOS5L, 3.3 V devices only.

| Path | What |
|---|---|
| `sg13cmos5l/ldo_core_cmos5l.sch` | Pass device, divider, enable devices. 1.2 V reference, 1.8 V out |
| `sg13cmos5l/ldo_erramp_cmos5l.sch` | Error amplifier with the row 9 compensation capacitor and a bias-charged soft-start capacitor, clamped to stay within the 3.3 V gate rating, with a ramp charge path that does not depend on the reference |
| `sg13cmos5l/netlist/` | Netlists used by the benches |
| `reuse/sg13cmos5l-bandgap/` | Byte copy of the pinned bandgap netlist and its license; never edited here (`reuse.lock.json`) |

Imported from `2AMLogic/sg13g2-ldo`
([DR-0001](../spec/decision-records/DR-0001-migrate-sg13cmos5l-ldo-core.md)).
The long schematic headers are the source's and describe the 0.90 V circuit
where they mention the divider.

Run the following from the repo root to regenerate both netlists.

```bash
export PDK_ROOT=... PDK=ihp-sg13cmos5l
for cell in ldo_erramp_cmos5l ldo_core_cmos5l; do
  klt netlist "design/sg13cmos5l/$cell.sch" --rcfile design/xschemrc \
    --relative-paths -o "design/sg13cmos5l/netlist/$cell.spice" || exit 1
done
```
