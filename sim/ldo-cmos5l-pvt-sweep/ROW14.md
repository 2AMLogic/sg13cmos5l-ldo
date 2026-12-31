# Row 14 stability evidence (issue #27)

All results are schematic-level simulations with an ideal 1.200 V reference
and 2 µA bias sink. The production design uses the inherited two-stage Miller
amplifier. **Issue #27 remains open.** The production core misses row 14 and the
replacement amplifier introduced gate stress and regressions in other rows.

## Exact-zero-ESR replay

| Amplifier | Pass | Margin miss | Unresolved | Invalid | Bounded at 100 MHz |
|---|---:|---:|---:|---:|---:|
| [Inherited Miller](records/20261231-doctor38-miller.row14.md) | 1,070 | 1,340 | 20 | 0 | 2,430 |
| [Replacement amplifier](records/20261231-doctor38-replacement.row14.md) | 2,404 | 0 | 26 | 0 | 2,404 |

The inherited core establishes the last-decade gain bound at all 2,430 grid
points. In-band margins still miss the spec, including at zero load and
0.33 µF / 0 Ω. The worst measured PM is −39.59° and GM is −10.57 dB.
The replacement has no in-band margin miss at the nominal grid loads, but
26 points lack the upper bound, including the previously passing FF/Typ,
125 °C, 3.30 V, 0 mA, 4.7 µF case at exact 0 Ω.

The intermediate-load regression cases use 4.7 µF and exact zero ESR.
Both replayed operating points were within the regulating window.

| Case | Replacement PM | Inherited PM |
|---|---:|---:|
| FF/Bcs, 125 °C, 3.63 V, 22 mA | 38.75° | 62.39° |
| TT/Typ, 27 °C, 3.30 V, 15 mA | 43.18° | 72.78° |

The live row 9 bench verified the operating points for all 810 nominal
full-load cases. The minimum small-signal rejection was 57.81 dB at 1 kHz
and 27.69 dB at 100 kHz. Quiescent current ranged from 23.46 to 27.36 µA.
The loop screen classified 83 of those equilibria as unstable and 37 as
undetermined, which leaves operating PSRR unqualified. The
[full-load CSV](records/20261231-doctor38-row9-full-load.csv.xz) records both
the readings and their loop classifications. At the FF/Bcs, 125 °C, 3.63 V, 0.33 µF zero-ESR load-step
regression point, the inherited amplifier dropped 29.8 mV and the replacement
dropped 347.3 mV.

The shutdown and edge probes include gate-to-source, gate-to-drain and
gate-to-body voltages for every HV transistor in both variants. At TT/Typ,
27 °C and 3.63 V, the replacement's Mdis gate–source and Mbuf gate–drain
measure 3.630 V with EN = 0. The replacement's Mp4 gate–drain reaches 3.476 V
during the edge run at SF/Bcs, 125 °C and 3.63 V. The inherited disable and
start-up gate stress remains open under row 1.

The [3.63 V side-effect screen](records/20261231-doctor38-363.row14-side.md)
covers both amplifier variants across all 45 MOS, resistor and temperature
corners at that supply. The inherited circuit still exceeded the gate-voltage
limit and was outside the load-step recovery band at one of the two sampled
times in 20 of 45 cases for 0.33 µF / 0 Ω. The replacement missed that recovery
screen at all 45 cases.

## Method and replay

The nominal grid crosses five MOS corners, three resistor corners, −40/27/125 °C,
2.97/3.30/3.63 V, 0/1/50 mA, 0.33/1/4.7 µF and 0/0.5 Ω ESR. Each ESR has its
own deck. At 0 Ω the capacitor connects directly to ground. The two
intermediate-load points appear separately from the 2,430 nominal grid points.

The regulator loop uses Middlebrook double injection at FB, from 0.01 Hz to
100 MHz at 50 samples per decade. The reducer checks every crossing and applies
the PM ≥ 45° and GM ≥ 10 dB limits and the non-increasing last-decade bound.
The inherited amplifier's local Miller loop uses double injection at the
second-stage NMOS gate. The replacement's local loop is broken at the sense
gate and must stay below unity. The operating-point checks cover output and
feedback voltage, pass-gate voltage and load current. The CSV records the
margins, crossings, operating points, ceiling checks and verdicts. The trace
archive contains both loops' gain and phase at the fixed frequency axis.

From the repository root, after installing the pinned PDK and OSDI models
with [the simulation setup](../README.md):

```bash
source sim/env.sh
cd sim/ldo-cmos5l-pvt-sweep
python3 row14.py local /tmp/row14-inherited
python3 row14.py reduce /tmp/row14-inherited <record-id>
python3 row14.py local /tmp/row14-replacement --replacement-amp
python3 row14.py reduce /tmp/row14-replacement <record-id>
```

`run` submits the same decks to the batch fleet. Each stage needs a fresh
directory. Reduction exits 1 if any point misses a margin, is unresolved, or
has invalid evidence. `--cc 0.8` and `--cc 1.2` scale the MoM compensation
width explicitly. The local runs in the exact-zero-ESR table use nominal
width and ngspice 47.

```bash
python3 row14_side.py run /tmp/row14-side-363 --replacement-amp --vin 3.63
python3 row14_side.py reduce /tmp/row14-side-363 <record-id>
```

`fixtures/pre-row14/` is the frozen inherited core used by the zero screen
and optional historical row 9 replay. `fixtures/row14-replacement/` is the
replacement netlist reviewed at `adc9118`. Standard row 9 always stages the
live design unless historical replay is requested.

## Earlier replacement-amplifier results

The table records the earlier replacement-amplifier campaign. Its 0 Ω cells
used a 1 µΩ series resistor. At 100 MHz, 24 sampled points lack the sweep-ceiling
bound. The exact-zero-ESR replay above supersedes these verdicts.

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

### Replacement circuit

The pass device, divider and enable devices of the core are unchanged. Inside
`ldo_erramp_cmos5l` the experiment replaced the two-stage Miller amplifier with:

- a single-stage mirror OTA with its transconductance divided by 6;
- a PMOS source follower that drives the pass gate, so the gate pole stays high;
- one series R-C from the OTA output to VIN. Its resistor is mainly a PMOS
  (`Mz`) whose gate follows a copy of the load current, so the zero moves up
  with the output pole. At no load it is very large;
- extra follower current at load (`Mad`), from the same copy.

At 0 mA the output pole is a few hertz. The series-resistance screen in
DR-0003 found that increasing the resistor could destabilise the amplifier's
local loop before meeting the regulator-loop margins.

The replacement topology uses 3.3 V MOSFETs, `rhigh` and MoM capacitors. It has
three 170 × 29 µm compensation plates. The inherited amplifier has one
170 × 24 µm plate.

### Earlier side effects

Screen over the same 135 PVT/supply corners, before and after:
[20261231-161635-cd33fee side effects](records/20261231-161635-cd33fee.row14-side.md).

- **Row 8 (load step) gets much worse.** The old amplifier stayed within a 150 mV
  peak; the new one reaches about 350 mV droop at 0.33 uF and misses the 20 us
  recovery in every run. The OTA slews its capacitor with under 1 uA.
- **Row 9 (PSRR) regresses at 50 mA**: some points fall below 50 dB at 1 kHz and
  20 dB at 100 kHz. The old core passed all of them in this screen.
- **Row 10 (quiescent current) is missed at 50 mA**: 34 to 49 uA against
  < 30 uA. At 0 mA it is 18 to 22 uA.
- **Row 13 (startup)** overshoot is lower than before and still exceeds 2 %.
- **Row 1**: gate voltages in the off state were not screened. During the enable
  run one pair (`Mp4`, drain to gate) reaches 3.48 V, above the 3.3 V rating.
  Row 1 was already open for the inherited devices.

No mismatch Monte Carlo was run. The load-current copy (0.5 um sense device
against 2800 um) and the 9:2 mirror are untested against it, and so is the
margin above 45 deg. No layout or parasitics.
