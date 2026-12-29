# ldo-cmos5l-softstart

A test-only soft start around the unmodified 1.2 V core (issue #5,
[DR-0004](../../spec/decision-records/DR-0004-soft-start.md)). `design/` is not
changed. Every figure is **simulated**, at schematic level.

| Path | What |
|---|---|
| `gen_softstart.py`, `softstart_core.spice` | The wrapper: committed core plus one amplifier input and six devices |
| `LIMITS.md` | Pass limits, committed before the candidate was simulated |
| `run.py`, `testbench/`, `reduce.py` | Decks, fleet submission, records |
| `startup_eval.py` | The source's startup evaluator, unchanged |
| `records/` | Append-only results |

```bash
source sim/env.sh
cd sim/ldo-cmos5l-softstart
python3 run.py stage  /tmp/ss seven quick css        # render; new directory
python3 run.py submit /tmp/ss seven quick css        # same list; batch fleet
python3 run.py reduce /tmp/ss <record-id> seven quick css
python3 -m unittest                                   # evaluator and wrapper
```

Then, only if all seven points pass, `grid` (135 points) and `ext` (24).
A work directory is staged once: `stage` writes `manifest.json` over every
deck, netlist and model, and `submit`, `probe` and `reduce` refuse changed
files. Each `submit` snapshots its staged inputs and writes its KLT logs,
member reports and receipt to a fresh directory under `out/fleet/`. The
receipt binds those reports to the staging manifest. `reduce` keeps the
verified results from partial attempts and lists each unusable output with
its reason. Runs that predate these per-attempt receipts need a new submit
to be reduced. `reduce` refuses a record id already used in `records/`.
`probe` runs in its own directory and files output only after ngspice succeeds.

`dc` (settled current and output error) and `lg` (loop gain, reusing
`ldo-cmos5l-pvt-sweep`'s bench) stand alone.

## Result so far

**Not passed, and incomplete**: see
[records/20261229-091333-884724a.status.md](records/20261229-091333-884724a.status.md).

## How it works

The amplifier gets a second reference-side PMOS in parallel with the first,
gated by a ramp node `SSR`. The lower of `VREF` and `SSR` sets the reference.

- Disabled: a switch holds `SSR` on `FB`, so the next ramp starts from the
  present output.
- Enabled: the switch opens and a mirror of `IBIAS` charges `SSR` to `VIN`.
- Done: the added PMOS is off. There is no clamp and no hand-over event.
