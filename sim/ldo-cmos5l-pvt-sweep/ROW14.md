# Row 14: the stability repair (issue #27)

Every figure here is **simulated**, at schematic level, with an ideal 1.200 V
reference and 2 uA bias sink. Row 14 of the spec stays `Open`; this record
changes no spec row.

## Result

| XCc width | ceiling | pass of 2,430 | worst PM | worst GM | record |
|---|---|---|---|---|---|
| nominal | 100 MHz | 2,406 (24 unresolved, no bound missed) | 45.5 deg | 14.4 dB | [20261231-161635-cd33fee](records/20261231-161635-cd33fee.row14.md) |
| nominal | 10 MHz | **2,430** | 45.5 deg | 14.4 dB | [20261231-161635-cd33fee-10meg](records/20261231-161635-cd33fee-10meg.row14.md) |
| x 0.8 | 10 MHz | 2,395 (35 miss) | 41.9 deg | 14.8 dB | [20261231-161635-cd33fee-cc080](records/20261231-161635-cd33fee-cc080.row14.md) |
| x 1.2 | 10 MHz | 2,417 (13 miss) | 43.4 deg | 14.2 dB | [20261231-161635-cd33fee-cc120](records/20261231-161635-cd33fee-cc120.row14.md) |

The margin over 45 deg is **0.5 deg** at its thinnest, and the capacitor sweep
crosses it: the grid passes at the nominal MoM value only. The MoM model has no
corner spread and is not validated on CMOS5L silicon.

### The ceiling was moved after seeing the first result

The bench was first read to 100 MHz. There, 24 points at 0 mA (125 C, mostly
`ff`) rise by under 1 dB somewhere in 80..100 MHz, at a loop gain of -170 to
-237 dB, so the "non-increasing over the last decade" premise fails. No PM or GM
bound is missed. The second reading of the **same traces** stops at 10 MHz:
more than 40 times the highest unity-gain frequency (240 kHz), loop gain there
at most -56 dB, and non-rising over 1..10 MHz at every point. The choice is
post hoc; both readings are kept so a reviewer can reject it. The cause of the
high-frequency wiggle was not investigated. The capacitor sweeps were read at
10 MHz only.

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
python3 row14.py reduce /tmp/row14 <id>                                    # 100 MHz
python3 row14.py reduce /tmp/row14 <id>-10meg --ceiling-hz 1e7 --no-traces
```

`reduce` exits 1 if any point does not pass. `--cc 0.8` / `--cc 1.2` on `run`
gives the capacitor sweep. The side screen is
`python3 row14_side.py run /tmp/side` then `reduce /tmp/side <id>`.

`fixtures/pre-row14/` is the core as it was before this change. The zero screen
(#4) and the row 9 campaign (#29) probe the old amplifier's nodes and use it.
