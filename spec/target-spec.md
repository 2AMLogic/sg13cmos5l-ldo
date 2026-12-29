# Target specification

This file holds the only target table for this block. The reasons behind it are
in [`DR-0002`](decision-records/DR-0002-target-spec.md), which also carries the
record status. It is a partial ratification: **only the targets of rows 3 and 5
are ratified**. That status takes effect when the pull request carrying it is
merged, which needs the EE and market reviews and operator ratification; before
that, no row is ratified.

A row is a target, not a result. **No row has compliance evidence here.** The
core is in `design/sg13cmos5l/`, and a partial 1.2 V record of it
([253 of 945 units](../sim/ldo-cmos5l-pvt-sweep/records/20261229-001006-e4c63bf.summary.md))
does not show compliance with any row. The evidence listed below is of two
kinds: figures marked [L] are that partial local record (1.2 V reference, tt
only); the rest was taken in sibling repos, where the regulator figures are for
the inherited core with a 0.90 V ideal reference.

## Conditions that apply to every row

Unless a row says otherwise:

| Condition | Value |
|---|---|
| Temperature | −40, 27, 125 °C |
| MOS corners | tt, ff, ss, fs, sf |
| Resistor corners | typical, best, worst |
| Supply (V_IN) | 2.97, 3.30, 3.63 V |
| Reference input | ideal 1.200 V (rows that use the real reference say so) |
| Bias input | 2 µA sink, ideal |
| Capacitor on chip | The MoM models have no corner spread. A row that depends on an on-chip capacitor needs a stated value sweep |

- **Load** is the external load current. 0 mA means none; the feedback divider
  is the only preload.
- **C_eff** is the effective output capacitance after tolerance and DC bias.
- **ESR** is the series resistance of the output capacitor.
- **Stability window**: load 0–50 mA, C_eff 0.33–4.7 µF, ESR 0–500 mΩ.

**Type.** `corner`: decided by a deterministic grid (or one deterministic
measurement or check). `statistical`: also needs a Monte Carlo run with device
mismatch (`mm_ok=1` on each transistor card) and is read at mean ± 3σ.

## Table

Status: **RATIFIED** means DR-0002 ratifies the target (not compliance with
it). **Open** means unratified; the missing evidence is named in the next
section. No stretch value is ratified, and no stretch value is a pass gate.

| # | Parameter | Target | Stretch | Test condition | Type | Source | Status |
|---|---|---|---|---|---|---|---|
| 1 | Input | 3.3 V ±10 % (2.97–3.63 V); 3.3 V (HV) MOSFETs only; every HV device terminal pair stressing gate oxide ≤ 3.3 V | — | Regulating, disabled, enable and disable edges, startup, load steps, output short; all corners, V_IN = 3.63 V binding. Netlist check: every MOSFET is a 3.3 V (HV) device, HV NMOS L ≥ 0.6 µm, HV PMOS L ≥ 0.5 µm | corner | [G2], [GF]; rating from [PDK] §2.1.4–2.1.5 | Open |
| 2a | Output, regulator only | 1.8 V ±2 % (1.764–1.836 V), fixed | — | Ideal 1.200 V reference; load 0–50 mA; all V_IN, temperature and corners; reference error excluded | statistical | [G2] | Open |
| 2b | Output, regulator plus reference | no number set | — | As 2a, with the pinned sg13cmos5l-bandgap output in place of the ideal source | statistical | [BG] | Open |
| 3 | Reference input | 1.2 V nominal, from sg13cmos5l-bandgap | — | typ, 27 °C, V_IN = 3.30 V | corner | [BG]: 1.19696 V simulated | RATIFIED |
| 4 | Load | 0–50 mA, no external preload | 100 mA | DC and dynamic, over the stability window | corner | [G2], [GF] | Open |
| 5 | Dropout at 50 mA | < 300 mV, worst corner | < 200 mV | V_IN − V_OUT where V_OUT has fallen 1 % from its value at V_IN = 3.30 V, 50 mA; V_IN swept downward; corner acceptance as in DR-0002, "Dropout" | corner | [G2] ratified the target; definition from [G2-12] | RATIFIED |
| 6 | Line regulation | < 5 mV/V | — | V_IN 2.97–3.63 V, at 1 mA and at 50 mA | corner | [GF] | Open |
| 7 | Load regulation | < 1 % (18 mV), inside the row 2a window | — | 0–50 mA, at each V_IN | corner | [G2], [GF] | Open |
| 8 | Load transient | ≤ 150 mV peak; back within ±1 % in ≤ 20 µs | ≤ 100 mV peak | 1 ↔ 50 mA, 1 µs edges; C_eff 0.33–4.7 µF; ESR 0–500 mΩ | corner | [GF] | Open |
| 9 | PSRR | > 50 dB at 1 kHz; > 20 dB at 100 kHz | > 60 dB at 1 kHz | Regulator only; loads 0, 1 and 50 mA; C_eff 0.33–4.7 µF; ESR 0–500 mΩ | corner | [G2], [GF] | Open |
| 10 | Quiescent current | < 30 µA | < 10 µA | V_IN current minus load current, at 0 and 50 mA load; counts the 2 µA bias sink; excludes the reference | corner | [G2], [GF] | Open |
| 11 | Shutdown current | < 3 µA | — | EN = 0, settled; V_IN current, counts the 2 µA bias sink, excludes the reference; 125 °C and 3.63 V included | corner | [GF] | Open |
| 12 | Current limit | 65–80 mA; survives a continuous short to ground | — | Output forced from 1.8 V to 0 V; all V_IN, temperature and corners | statistical | [G2] | Open |
| 13 | Startup | monotonic; inside ±2 % within 3 ms of enable; overshoot ≤ 2 % | — | EN edge of 1 µs; load 0–50 mA; C_eff 0.33–4.7 µF; ESR 0–500 mΩ; V_OUT starts at 0 V | corner | [G2]; overshoot clause from [GF] | Open |
| 14 | Stability | phase margin ≥ 45°, gain margin ≥ 10 dB | — | Load 0–50 mA; C_eff 0.33–4.7 µF; ESR 0–500 mΩ; worst over every crossing | corner | [G2] | Open |
| 15 | Area | < 0.1 mm², pass device included, pads excluded | — | Bounding area of the assembled LDO cell | corner | [GF] | Open |
| 16 | Signoff | DRC and LVS clean; all rows re-checked on the extracted netlist | — | `klt drc`, `klt lvs`, extracted netlist on the grids above | corner | sibling practice ([G2], [GF]) | Open |

## Evidence held and evidence missing

| # | Evidence held (simulated; [L] is this repo, the rest sibling) | Missing before the row can be ratified or met |
|---|---|---|
| 1 | Inherited core: pass-gate V_SG up to 3.628 V in startup, and the disable device sees V_IN (3.63 V) with EN = 0 [G2-SU]. [L] uses the core netlist, in which by inspection every MOSFET is HV, the shortest PMOS gate is 0.5 µm and the shortest NMOS gate 1 µm; gate stress was not measured | An automated netlist check of device class and both gate lengths, and a bench that records the worst gate stress of every HV device in every listed state at 3.63 V and shows ≤ 3.3 V. The published rating is stated at 27 °C only, so reliability evidence is also needed for −40 and 125 °C; a higher limit needs foundry data adopted by a new record |
| 2a | [L] 1.80005–1.80027 V at 0, 1 and 50 mA, three supplies, 5 of 45 corners, no mismatch. 1.80023–1.80066 V at no load over 45 corners, 0.90 V reference [G2-7] | The other 40 corners and Monte Carlo on this core |
| 2b | Reference alone: ±5.59 % (3σ), untrimmed; its mismatch run omits the bipolar term [BG] | A trimmed bandgap line with its Monte Carlo, then a number set by a new record, then a joint run |
| 3 | 1.19696 V nominal; 1.18874–1.20039 V over corners [BG] | None for the interface value. Accuracy is rows 2a and 2b |
| 4 | [L] DC regulation at 0, 1 and 50 mA, 5 of 45 corners; stability misses at 0 and 50 mA (row 14). DC regulation at 0–50 mA [G2-7] | Dynamic evidence that passes at 0 mA and across the window. The inherited core fails phase margin at 0 mA [G2-15], and misses the PSRR target there at one sampled point (rows 9 and 14). Stretch (100 mA): no evidence |
| 5 | [L] 162.9–187.9 mV (upper bracket) at 5 of 45 corners, recomputed as in DR-0002, "Dropout"; the record's own definition gives 145–170 mV. 255 mV interpolated, 258 mV upper bound, 45/45 corners, 0.90 V reference [G2-DO] | The other 40 corners on this core with the full downward scan. No worst-corner claim yet. See DR-0002, "Dropout". Stretch: not shown |
| 6 | [L] worst 0.134 mV/V at 0 mA, 0.124 at 1 mA, 0.120 at 50 mA; 5 of 45 corners. Worst 0.244 mV/V at 0 mA, 0.176 at 25 mA and 0.178 at 50 mA; 45 corners, 0.90 V reference [G2-R5] | The other 40 corners at 1 and 50 mA on this core |
| 7 | [L] worst 0.0070 %, 0–50 mA at three supplies; 5 of 45 corners. Worst 0.024 %, 0–50 mA at V_IN = 2.97, 3.30 and 3.63 V; 45 corners, 0.90 V reference [G2-R5] | The other 40 corners on this core |
| 8 | none | A transient bench |
| 9 | [L] at 14 points per load, C_eff and ESR (5 corners; 0, 1, 50 mA; 0.33, 1, 4.7 µF; 0 and 500 mΩ): worst 52.9 dB at 1 kHz and 32.0 dB at 100 kHz, no misses. 53.6–57.4 dB at 1 kHz, 33.2–37.0 dB at 100 kHz at 1 mA, 1 µF, 0 Ω, 3.30 V [G2-7]; 43.55 dB at 1 kHz at 0 mA, 3.45 µF, 0 Ω [G2-15] | The rest of the 135 PVT × supply points per load, C_eff and ESR on this core. The inherited core misses at 0 mA; the sampled points here do not |
| 10 | [L] 22.11–23.61 µA at no load and 22.18–23.70 µA at 50 mA, including the bias sink; 5 of 45 corners, no current limiter. Worst 24.50 µA at no load and 24.67 µA at 50 mA, including the bias sink; 45 corners, 0.90 V reference, no current limiter [G2-R7] | The other 40 corners on this core, then a re-measurement including any limiter and soft start |
| 11 | 2.00–2.26 µA before the enable edge in transient runs over 135 points, including the bias sink [G2-SU] | A settled off-state DC bench, including the pass-device leakage at 125 °C |
| 12 | none; no limiter exists | A limiter, its corner grid and its Monte Carlo. For survival, the thermal and safe-operating-area evidence or integration conditions in DR-0002, "Short survival" |
| 13 | Inherited core fails 135 of 135 points on overshoot and monotonicity; every point settles within 3 ms [G2-SU] | A soft start and its bench over the load, capacitor and ESR window |
| 14 | [L] **misses inside the window**, at nominal compensation: at 0.33 µF, 0 Ω, all 14 sampled points fail phase margin at 0 mA (gain margin clears), and all 14 fail both margins at 50 mA; other cells also miss. Compensation-capacitor sweep (0.8–1.2×, 180/180 units, 0 Ω, 3.30 V, 45 corners per value): no value removes the misses. Sibling: no pass at any point. At 1 mA, 1 µF, 0 Ω, 3.30 V, phase and gain margin are each 0 passes and 45 ambiguous [G2-CH]: loop gain is still above unity at the 10 GHz sweep ceiling. The 53.9–76.9° and ≥ 13.9 dB in [G2-7] are superseded first-crossing readings at that point. Misses elsewhere in the window [G2-15] | A compensation or circuit change that removes the misses; the unsampled points of the window (nominal compensation has 14 of 135 PVT × supply points per load, C_eff and ESR); and a bench that rules out further crossings above the sweep (DR-0002, "Stability") |
| 15 | Inherited flow output 212.98 × 281.18 µm (0.060 mm²), no limiter or soft start [G2-LY]; that page also gives an older 163.10 µm width | A layout of this block |
| 16 | none | Layout, DRC, LVS and extraction of this block |

## Sources

Sibling and PDK sources are pinned to a commit. [L] is an append-only record in
this repo.

- **[L]** [partial 1.2 V record `20261229-001006-e4c63bf`](../sim/ldo-cmos5l-pvt-sweep/records/20261229-001006-e4c63bf.summary.md), 253 of 945 units; its raw archive and CSVs are beside it

- **[G2]** [sg13g2-ldo README at `300cf66`](https://github.com/2AMLogic/sg13g2-ldo/blob/300cf6612be73f5ca95165cdaf3dfd8053eab4c3/README.md)
- **[G2-7]** [sg13g2-ldo DR-0007](https://github.com/2AMLogic/sg13g2-ldo/blob/300cf6612be73f5ca95165cdaf3dfd8053eab4c3/spec/decision-records/DR-0007-target-spec-row-ratification.md)
- **[G2-12]** [sg13g2-ldo DR-0012](https://github.com/2AMLogic/sg13g2-ldo/blob/300cf6612be73f5ca95165cdaf3dfd8053eab4c3/spec/decision-records/DR-0012-row4-dropout-measurement.md) (status Proposed there)
- **[G2-15]** [sg13g2-ldo DR-0015](https://github.com/2AMLogic/sg13g2-ldo/blob/300cf6612be73f5ca95165cdaf3dfd8053eab4c3/spec/decision-records/DR-0015-sg13cmos5l-dynamic-window-stability-diagnosis.md) (status Proposed there)
- **[G2-DO]** [dropout record `20261010-111618-19e8e39`](https://github.com/2AMLogic/sg13g2-ldo/blob/300cf6612be73f5ca95165cdaf3dfd8053eab4c3/sim/ldo-cmos5l-pvt-sweep/records/20261010-111618-19e8e39.dropout.md)
- **[G2-CH]** [sg13g2-ldo characterization report, row 10 there](https://github.com/2AMLogic/sg13g2-ldo/blob/300cf6612be73f5ca95165cdaf3dfd8053eab4c3/sim/characterization/characterization-report.md#L327-L354)
- **[G2-R5]** [line and load regulation envelope `20261123-213711-06bd6576`](https://github.com/2AMLogic/sg13g2-ldo/blob/300cf6612be73f5ca95165cdaf3dfd8053eab4c3/sim/ldo-cmos5l-pvt-sweep/row5-envelope/20261123-213711-06bd6576/row5-envelope.md)
- **[G2-R7]** [quiescent current campaign, record `20261121-001957-ed6b0587`](https://github.com/2AMLogic/sg13g2-ldo/blob/300cf6612be73f5ca95165cdaf3dfd8053eab4c3/sim/ldo-cmos5l-pvt-sweep/README.md#L1483-L1504)
- **[G2-SU]** [startup record `20261012-063918-bb1d73c`](https://github.com/2AMLogic/sg13g2-ldo/blob/300cf6612be73f5ca95165cdaf3dfd8053eab4c3/sim/ldo-cmos5l-pvt-sweep/records/20261012-063918-bb1d73c-startup-grid.md)
- **[G2-LY]** [sg13g2-ldo layout README](https://github.com/2AMLogic/sg13g2-ldo/blob/300cf6612be73f5ca95165cdaf3dfd8053eab4c3/layout/README.md)
- **[GF]** [gf180-ldo README at `df7a881`](https://github.com/2AMLogic/gf180-ldo/blob/df7a8814f04a1b10cb05f003f5f7548e8c7c3a18/README.md)
- **[BG]** [sg13cmos5l-bandgap target spec at `8eb0227`](https://github.com/2AMLogic/sg13cmos5l-bandgap/blob/8eb0227795c5c33d5b3d1b174757968b6b037618/spec/target-spec.md)
- **[PDK]** `SG13CMOS5L_os_process_spec.pdf`, revision 0.2, in `ihp-sg13cmos5l/libs.doc/doc/` of IHP-Open-PDK at `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
