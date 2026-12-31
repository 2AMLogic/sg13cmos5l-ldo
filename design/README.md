# design

Schematics (xschem), SG13CMOS5L, 3.3 V devices only.

| Path | What |
|---|---|
| `sg13cmos5l/ldo_core_cmos5l.sch` | Pass device, divider, enable devices. 1.2 V reference, 1.8 V out |
| `sg13cmos5l/ldo_erramp_cmos5l.sch` | Error amplifier: single-stage OTA, pass-gate follower and load-following compensation zero ([row 14](../sim/ldo-cmos5l-pvt-sweep/ROW14.md)) |
| `sg13cmos5l/netlist/` | Netlists used by the benches |
| `reuse/sg13cmos5l-bandgap/` | Byte copy of the pinned bandgap netlist and its license; never edited here (`reuse.lock.json`) |

Imported from `2AMLogic/sg13g2-ldo`
([DR-0001](../spec/decision-records/DR-0001-migrate-sg13cmos5l-ldo-core.md)).
The long schematic headers are the source's and describe the 0.90 V circuit
where they mention the divider.

Regenerate a netlist, from the repo root:

```bash
export PDK_ROOT=... PDK=ihp-sg13cmos5l
klt netlist design/sg13cmos5l/ldo_core_cmos5l.sch --rcfile design/xschemrc \
  --relative-paths -o design/sg13cmos5l/netlist/ldo_core_cmos5l.spice
```
