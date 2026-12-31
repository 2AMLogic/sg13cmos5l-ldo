# Row 14: the stability repair (issue #27)

Every figure here is **simulated**, at schematic level, with an ideal 1.200 V
reference and 2 uA bias sink. Row 14 of the spec stays `Open`; this record
changes no spec row.

## Result

**The row 14 grid does not pass.** No PM or GM bound is missed at the sampled
points, but the sweep-ceiling premise of DR-0002 is not established at 24 of
them, and review of PR #38 found the further misses listed below.

| XCc width | read to | pass of 2,430 | worst PM | worst GM | record |
|---|---|---|---|---|---|
| nominal | 100 MHz | 2,406 (24 unresolved) | 45.5 deg | 14.4 dB | [20261231-161635-cd33fee](records/20261231-161635-cd33fee.row14.md) |
| nominal | 10 GHz | 1,285 (1,145 unresolved) | 45.5 deg | 14.4 dB | [20261231-165421-b2db3d6-10g](records/20261231-165421-b2db3d6-10g.row14.md) |
| nominal | 10 MHz, **withdrawn** | 2,430 | 45.5 deg | 14.4 dB | [20261231-161635-cd33fee-10meg](records/20261231-161635-cd33fee-10meg.row14.md) |
| x 0.8 | 10 MHz, **withdrawn** | 2,395 (35 miss) | 41.9 deg | 14.8 dB | [20261231-161635-cd33fee-cc080](records/20261231-161635-cd33fee-cc080.row14.md) |
| x 1.2 | 10 MHz, **withdrawn** | 2,417 (13 miss) | 43.4 deg | 14.2 dB | [20261231-161635-cd33fee-cc120](records/20261231-161635-cd33fee-cc120.row14.md) |

The 10 MHz readings were chosen after seeing the 100 MHz result and discard
measured critical-phase crossings (for example at 98 MHz), so they certify
nothing. The records are kept. The `--ceiling-hz` option that produced them is
removed; it exists at commit `71b9e93`.

Extending the sweep to 10 GHz (run with `row14.py` at commit `b2db3d6`, traces
not archived) does not settle the bound: loop gain at the new ceiling is at most
-192 dB, but it is not non-increasing over 1..10 GHz at 1,145 points. The cause
of the high-frequency behaviour has not been investigated. The committed bench
reads to 100 MHz. The capacitor sweeps have no 100 MHz or 10 GHz reading.

### Open findings from review of `71b9e93`

Reported by the reviewer; not reproduced here unless stated, and not fixed.

- PM falls below 45 deg **between** the sampled loads: 38.7 deg at 22 mA and
  43.2 deg at 15 mA (4.7 uF, 0 ohm).
- At EN = 0 and V_IN = 3.63 V, `Mdis` |VGS| and `Mbuf` |VGD| are 3.63 V, above
  the 3.3 V rating. `Mp4` |VGD| reaches 3.48 V during enable. The side screen
  does not measure `Mbuf` gate to drain.
- Load-step droop (347 mV against 150 mV) and full-load quiescent current are
  regressions against the previous core.
- PSRR at 50 mA misses row 9. The `row9` campaign now stages the live core; one
  point rerun here (`tt/typ`, 27 C, 3.30 V, 1 uF, 0 ohm, 50 mA) passes and the
  full campaign has not been rerun.

The thinnest sampled margin is **0.5 deg** over 45 deg. The MoM model has no
corner spread and is not validated on CMOS5L silicon.

## The circuit

The pass device, divider and enable devices of the core are unchanged. Inside
`ldo_erramp_cmos5l` the two-stage Miller amplifier is replaced:

- a single-stage mirror OTA with its transconductance divided by 6;
- a PMOS source follower that drives the pass gate, so the gate pole stays high;
- one series R-C from the OTA output to VIN. Its resistor is mainly a PMOS
  (`Mz`) whose gate follows a copy of the load current, so the zero moves up
  with the output pole. At no load it is very large;
- extra follower current at load (`Mad`), from the same copy.

Why the old loop could not be retuned: at 0 mA the output pole is a few hertz,
far below any zero a fixed on-chip resistor gives, and DR-0003 found that a
larger series resistor destabilises the loop inside the old amplifier.

This is a change of amplifier topology, not a resize. It stays inside the core
and uses 3.3 V MOSFETs, `rhigh` and MoM capacitors only. XCc is now three
170 x 29 um plates (was one 170 x 24 um), which row 15 (area) has to absorb.

## What it costs in other rows

Screen over the same 135 PVT/supply corners, before and after:
[20261231-161635-cd33fee side effects](records/20261231-161635-cd33fee.row14-side.md).

- **Row 8 (load step) gets much worse.** The old amplifier stayed within a 150 mV
  peak; the new one reaches about 350 mV droop at 0.33 uF and misses the 20 us
  recovery in every run. The OTA slews its capacitor with under 1 uA.
- **Row 9 (PSRR) regresses at 50 mA**: some points fall below 50 dB at 1 kHz and
  20 dB at 100 kHz. The old core passed all of them in this screen.
- **Row 10 (quiescent current) is missed at 50 mA**: 34 to 49 uA against
  < 30 uA. At 0 mA it is 18 to 22 uA.
- **Row 13 (startup)** overshoot is lower than before but still over 2 %.
  The soft-start work of issue #30 edits the old amplifier and needs rebasing.
- **Row 1**: gate voltages in the off state were not screened. During the enable
  run one pair (`Mp4`, drain to gate) reaches 3.48 V, above the 3.3 V rating.
  Row 1 was already open for the inherited devices.

No mismatch Monte Carlo was run. The load-current copy (0.5 um sense device
against 2800 um) and the 9:2 mirror are untested against it, and so is the
margin above 45 deg. No layout or parasitics.

## Method

`row14.py` renders, for each of 135 MOS x resistor x temperature x V_IN corners,
18 load / C_eff / ESR points (ESR 0 is 1 uohm so it can be altered in place).

- **Regulator loop**: broken at FB with Middlebrook double injection, which
  accounts for loading at the break. Read by
  `ac_metrics.classify_margins_trace`: every unity-gain and critical-phase
  crossing, worst PM and GM, 0.01 Hz upward, 50 points per decade.
- **Local loop** (pass gate, load sense, follower current): broken at the sense
  gate with the regulator loop open at AC. Its gain must stay below 0 dB.
- **Operating point**: V_OUT and V_FB within 2 %, pass gate inside the rails,
  load current equal to the requested value (0 mA means the divider only).

Each record has one CSV row per point (operating point, crossings, margins,
ceiling, verdicts). The nominal record also has every regulator-loop trace in
`*.traces.tar.xz` (dB and degrees, one line each, on the fixed frequency axis of
`row14.frequencies()`).

## Replay

From a clean checkout, after [`sim/README.md`](../README.md) steps 1 to 4
(ngspice >= 43 with OSDI, PDK `f7bca326`, compiled models):

```bash
source sim/env.sh
cd sim/ldo-cmos5l-pvt-sweep
python3 row14.py run /tmp/row14 --wait 900      # batch fleet; needs klt (layout/toolchain.json)
# or, without the fleet (270 decks, serial):  python3 row14.py local /tmp/row14
python3 row14.py reduce /tmp/row14 <id>
```

Each `run`, `stage` or `local` needs an empty or new directory.
`reduce` exits 1 if any point does not pass. `--cc 0.8` / `--cc 1.2` on `run`
gives the capacitor sweep. The side screen is
`python3 row14_side.py run /tmp/side` then `reduce /tmp/side <id>`.

`fixtures/pre-row14/` is the core as it was before this change. The zero screen
(#4) probes the old amplifier's nodes and uses it. The row 9 campaign (#29)
stages the live core and replays the old one with `--row9-pre-row14`.
