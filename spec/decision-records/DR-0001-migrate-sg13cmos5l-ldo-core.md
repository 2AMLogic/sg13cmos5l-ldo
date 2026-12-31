# DR-0001: Migrate the SG13CMOS5L LDO core and re-reference it to 1.2 V

**Status:** proposed
**Class:** process record (no spec row or bound is set or changed)
**Issue:** #3

## Context

`2AMLogic/sg13g2-ldo` holds a transistor-level SG13CMOS5L regulator core
designed for an ideal 0.90 V reference. The bandgap on this process gives
about 1.2 V. `CLAUDE.md` asks that the core be taken either by a pinned
commit or by migrating files with a decision record. The divider has to
change, so a pin alone cannot work.

## Decision

1. **Migrate** the files listed in [`reuse.lock.json`](../../reuse.lock.json)
   from `2AMLogic/sg13g2-ldo` at
   `300cf6612be73f5ca95165cdaf3dfd8053eab4c3`.
2. **Later changes to the core are made in this repo.** The `sg13g2-ldo`
   copy stays the 0.90 V core; it is not kept in step. Defects found in the
   inherited circuit or benches are also filed in `sg13g2-ldo`.
3. **Divider:** three identical `rhigh` units (`w=1u l=16.595u b=7`), one on
   top and two in series below, so `FB = VOUT * 2/3`. The unit was sized so
   the three in series keep the inherited total resistance (about 627 kOhm at
   the source records' model value), which keeps the divider current and
   lowers the FB source resistance rather than raising it.
4. **Error amplifier unchanged** (`CLAUDE.md`, source DR-0016).
5. **Current limiter left out.** `ldo_ilimit_cmos5l` exists at the pin but
   the core does not instantiate it. It is not copied and not carried
   unconnected.

## Changes made to the migrated files

| File | Change |
|---|---|
| `ldo_core_cmos5l.sch` | `Rtop` length; `Rbot` replaced by `Rbot1` + `Rbot2` through node `FBM`; a header note. The inherited header text below the note is unchanged and describes the 0.90 V circuit |
| `netlist/*.spice` | Regenerated with `klt netlist --relative-paths`. The pinned PDK's symbols add `mm_ok=1` to each device; it has no effect outside the mismatch corners |
| `tb_{dcsweep,loopgain,psrr}_cmos5l.spice.tmpl` | Model paths made relative to the staged copies; supply, reference and netlist parameterised; the flattened core in the loop-gain bench and the divider replica are now generated from the netlist instead of copied by hand |
| `ac_metrics.py`, `dc_metrics.py`, `ldo_core_cmos5l.sym`, `ldo_erramp_cmos5l.{sch,sym}`, `xschemrc` | byte-identical (`dc_metrics.py`: at migration only, see the note below) |

Note (issue #14): `dc_metrics.py` was trimmed after the migration and is no
longer byte-identical to the source. The uncalled `dc_metrics()` function, the
constants and import only it used, and the old docstring were removed, and the
`read_wrdata()` docstring was rewritten. The code of `read_wrdata()` is
unchanged.

Not migrated: the source's `design/netlist.py` (this repo netlists with
`klt netlist`), its `run_sweep.sh` and batch backend (replaced by
`sim/ldo-cmos5l-pvt-sweep/run.py` on `sim/harness`), the startup bench (#5),
and the layout, which does not match the redrawn divider.

`inherited/ldo_core_cmos5l.spice` under the sweep directory is the source
netlist byte for byte, kept so the before/after comparison can be re-run.
