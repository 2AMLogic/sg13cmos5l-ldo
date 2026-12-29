# ldo-cmos5l-softstart

Two test-only soft starts around the unmodified 1.2 V core (issue #5,
[DR-0004](../../spec/decision-records/DR-0004-soft-start.md) and
[DR-0005](../../spec/decision-records/DR-0005-soft-start-slow-bias-kick.md)).
`design/` is not changed. Every figure is **simulated**, at schematic level.

| Path | What |
|---|---|
| `gen_softstart.py`, `softstart_core.spice` | Candidate 1: committed core plus one amplifier input and six devices |
| `softstart2_core.spice` | Candidate 2: candidate 1 with a slow-start bias and an enable kick (nine devices) |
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
python3 -m unittest                                   # evaluator and wrappers
```

Then, only if all seven points pass, `grid` (135 points) and `ext` (24).
Candidate 2 (core `s2`) has its own campaigns at the same points:
`seven2`, `quick2` (both with their controls), `css2`, and for its settled state and loop gain `dc2`
and `lg2`, whose control rows are read from the `ldo-cmos5l-pvt-sweep`
record of PR #13 instead of being re-run.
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

- **Candidate 1: not passed**: see
  [records/20261229-091333-884724a.status.md](records/20261229-091333-884724a.status.md).
  It misses the start-up peak current at point 1 (15.0 mA against 10.3 mA).
- **Candidate 2: 6 of the 7 points pass on the batch fleet**
  ([record](records/20261229-143400-cda9a4d.summary.md), 28 decks; the quick
  case 6 of 7; the ramp-capacitor sweep 9 of 14): see
  [records/20261229-141500-cda9a4d.status.md](records/20261229-141500-cda9a4d.status.md).
  Point 6 (50 mA, 0.33 uF, ESR 0) fails; the PR #13 loop-gain record shows
  negative margin for the unmodified core there (current-sink load, not the
  resistor used here). The matched controls pass 0 of 7 in each profile
  ([record](records/20261229-163300-b4d4942.summary.md)). Loop gain adds no new
  miss in 810 paired conditions
  ([record](records/20261229-163310-b4d4942.summary.md)).
  The kick is
  sized for one ramp capacitor value: at x 0.8 the ss / -40 C re-enable peaks
  at 13.6 mA, at x 1.2 the tt and ff re-enable drop 1.1 to 1.3 mV. The settled
  current and output of candidate 2 are still unmeasured (the fleet had no
  capacity, see
  [records/20261229-193700-b4d4942.status.md](records/20261229-193700-b4d4942.status.md)).

## How it works

The amplifier gets a second reference-side PMOS in parallel with the first,
gated by a ramp node `SSR`. The lower of `VREF` and `SSR` sets the reference.

- Disabled: a switch holds `SSR` on `FB`, so the next ramp starts from the
  present output.
- Enabled: the switch opens and a mirror of `IBIAS` charges `SSR` to `VIN`.
- Done: the added PMOS is off. There is no clamp and no hand-over event.

Candidate 2 adds two things to that. The charging mirror's gate sits on
`SSRBIAS`, an RC on `IBIAS` (4.5 Mohm, 1 pF), so the charging current starts
after about 10 us and grows over the next 15 us: the amplifier, which must
bring its output down by 0.87 V at every enable, finishes that descent before
the reference moves. And a 17 fF capacitor from `EN` to `SSR` lifts the
reference by about 15 mV over the enable edge, which turns the pass device on
within 2 us of a re-enable onto a charged output.
