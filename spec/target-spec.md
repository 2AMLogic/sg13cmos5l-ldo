# Target specification

This file holds the only target table for this block. The reasons behind it are
in [`DR-0002`](decision-records/DR-0002-target-spec.md), which also carries the
record status. **DR-0002 ratifies only row 3, the nominal 1.2 V reference
interface.** Its status takes effect on merge after EE and market review of
that head and operator ratification. Every other row is open.

The evidence table distinguishes local schematic simulations from results on
the inherited 0.90 V core. [L] is the early partial 1.2 V run, [C] covers the
45-corner grid, [J] compares the ideal reference with the pinned bandgap,
and [P] measures PSRR and stability after the divider and Cc resize.
Each record states the quantities and conditions it measured.

[L], [C], [J] and [P] predate the amplifier soft start. The
[integrated-circuit record][S] measures the soft start with the pass-gate
clamp from #31. It includes a matched comparison with the clamp-only core.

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
| 5 | Dropout at 50 mA | < 300 mV, worst corner | < 200 mV | V_IN − V_OUT where V_OUT has fallen 1 % from its value at V_IN = 3.30 V, 50 mA; V_IN swept downward; corner acceptance as in DR-0002, "Dropout" | corner | [G2] ratified the target; definition from [G2-12] | Open |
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

| # | Evidence held (schematic simulations unless stated) | Missing before the row can be ratified or met |
|---|---|---|
| 1 | Inherited core: pass-gate V_SG up to 3.628 V in startup, and the disable device sees V_IN (3.63 V) with EN = 0 [G2-SU]. [L] uses the core netlist, in which by inspection every MOSFET is HV, the shortest PMOS gate is 0.5 µm and the shortest NMOS gate 1 µm; gate stress was not measured. On the integrated circuit, the seven soft-start devices remain within 3.3 V in the settled disabled mismatch campaign and the measured transient sweeps [M]. The enabled line rise is limiting at 3.05384 V [S] | An automated netlist check of device class and both gate lengths, and a bench that records the worst gate stress of every HV device in every listed state at 3.63 V and shows ≤ 3.3 V. The published rating is stated at 27 °C only, so reliability evidence is also needed for −40 and 125 °C; a higher limit needs foundry data adopted by a new record |
| 2a | [C] 1.80003–1.80053 V over 405 DC points (45 corners, three supplies and loads of 0, 1 and 50 mA). At 3.30 V, 27 °C and no load, 0 of 2,000 ideal-reference `jointrt` draws miss ±2 % [J]. On the integrated circuit [S], all 405 ideal-reference DC points fall within 1.79981–1.80033 V. | Statistical coverage of the load and supply range, with the model limits in [J] accounted for |
| 2b | [J] 1.7821–1.7979 V over the same 405 DC points. With untrimmed reference spread, 1,210 of 2,000 draws miss the row 2a window at 3.30 V, 27 °C, no load. See DR-0002 for the simulated output distribution | A delivered tolerance set by decision record and a joint Monte Carlo covering the missing bipolar mismatch contribution. Claiming ±2 % would also require a characterized trim |
| 3 | 1.19696 V nominal; 1.18874–1.20039 V over corners [BG] | None for the interface value. Accuracy is rows 2a and 2b |
| 4 | [C] DC regulation at 0, 1 and 50 mA across all 45 corners. The stability grid fails at both load endpoints (row 14) | Dynamic regulation across the load and capacitor window. The 100 mA stretch also needs evidence |
| 5 | [L] 162.9–187.9 mV upper brackets at five tt corners. [C] 142.9–257.9 mV upper brackets at the sampled knees of all 45 corners, including ss / 125 °C. Its fixed-nominal reducer reports 125–240 mV. The 0.90 V sibling gives 257.83 mV worst upper bound [G2-DO] | A continuous 3.30→1.70 V scan in 5 mV steps at 1.200 V reference and 50 mA, resolving the first 1 % crossing in each of the 45 corners. Every upper bound must be < 300 mV. [C] covers only 1.80–2.20 V finely. See [DR-0002](decision-records/DR-0002-target-spec.md#dropout) |
| 6 | [C] Worst endpoint slope over 2.97–3.63 V is 0.146 mV/V at 1 mA and 0.133 mV/V at 50 mA (45 corners per load). The 0.90 V sibling measured 0.178 mV/V at 50 mA [G2-R5] | Corner measurements cover the present core. Recheck with the limiter and soft start integrated |
| 7 | [C] Worst 0.01783 % from 0 to 50 mA over the 135 corner/supply points, inside the row 2a window. The 0.90 V sibling measured 0.024 % [G2-R5] | Recheck the load range and the output window on the integrated core |
| 8 | [J] At 3.30 V, 0.33 µF and 0 Ω ESR, the original core peaked at 155 mV up and 179 mV down with the ideal reference and 165 and 173 mV with the bandgap. On the up-step 30/45 ideal and 31/45 bandgap corners failed to recover in 200 µs. With soft start and clamp [S], the 270 cases at 100 ns maximum step and 250 µs release showed no peak misses. At that setting, 27 ideal and 28 bandgap cases missed the 20 µs recovery limit on rising edges, and 3 and 5 respectively on falling edges. **Finer steps show peak violations** [T]. At −40 °C, 0.33 µF and zero ESR the falling peak reached 157.17 mV at sf/wcs with the bandgap (50 ns) and 152.01 mV at ff/wcs with the ideal reference (3.125 ns). Both circuits can exceed 150 mV when the release phase changes. | A design that meets peak and recovery on both edges across the supply and capacitor window |
| 9 | [J] recorded 34/810 no-load 1 kHz misses on the original core. On the resized core [P], all 2,430 nominal-Cc regulator-only points clear both limits. Worst 1 kHz is 53.6823 dB at ss/wcs, 125 °C, 3.63 V, 0 mA, 4.7 µF, 0 Ω. Worst 100 kHz is 27.6912 dB at ss/bcs, 125 °C, 2.97 V, 50 mA, 1 µF, 0 Ω. Both 0.8× and 1.2× Cc-width grids also clear the PSRR limits. [P] flags the loop verdict at each point. On the integrated circuit [S], the regulator-only grid clears both limits at all three Cc widths. At nominal Cc the minima are 53.698 dB and 27.677 dB respectively. | Recheck rejection at the unstable and unresolved points after the row 14 repair |
| 10 | [C] 22.06–24.48 µA at no load and 22.18–24.66 µA at 50 mA, 135 corner/supply points per load, ideal reference, bias sink counted. See DR-0002 for matched regulator-plus-reference current from [J]. With the soft start and clamp, the regulator including the 2 µA bias sink draws at most 28.9 µA across the no-load and 50 mA DC points [S]. | Re-measure with the limiter and any internal bias generator |
| 11 | The 0.90 V sibling drew 2.00–2.26 µA before enable in 135 transient runs [G2-SU]. DR-0002 budgets the separate bandgap if left powered during shutdown | Settled off-state current of this core and of the integrated rail, including pass-device leakage at 125 °C |
| 12 | none; no limiter exists | A limiter, its corner grid and its Monte Carlo. For survival, the thermal and safe-operating-area evidence or integration conditions in DR-0002, "Short survival" |
| 13 | The bare core missed overshoot and settling in all 90 supply-first no-load cases [J]. With the amplifier soft start, all 90 pass at 3.30 V, no load, 1 µF, 0 Ω ESR and ideal reference. On the integrated circuit, maximum overshoot is 0.4163 % and latest settling is 58.58 µs [S]. | Verify monotonicity and the full startup waveform across the supply, load, capacitance and ESR window |
| 14 | [C] 1,334 of 2,430 nominal-compensation points fail at least one margin. At 0.33 µF and 0 Ω ESR, all 135 points miss phase margin at 0 mA and both margins at 50 mA. The other 1,096 grid points are unresolved under the sweep-ceiling rule. [L] also misses at 0 mA, 0.33 µF, 0 Ω ESR and 3.30 V at all four swept compensation values (0.8, 0.9, 1.1 and 1.2×, 45 corners each). On the resized core [P], the matched return-ratio test at nominal Cc has 1,047 passes, 1,340 failures and 43 unresolved points. On the integrated circuit [S], 1,030 nominal-Cc points pass, 1,336 fail and 64 are unresolved. | A circuit that passes over the specified window and traces that bound every crossing. DR-0002 identifies the sampled cells with no observed misses and the outstanding market escalation |
| 15 | Inherited flow output 212.98 × 281.18 µm (0.060 mm²) for a layout without limiter or soft start [G2-LY] | A measured padless layout of the complete macro, including protection and soft start, before comparing area |
| 16 | none | Layout, DRC, LVS and extraction of this block |

[S]: ../sim/ldo-cmos5l-joint-bandgap/records/20270101-clamp-soft-start/README.md
[M]: ../sim/ldo-cmos5l-joint-bandgap/records/20270101-settled-clamp/README.md
[T]: ../sim/ldo-cmos5l-joint-bandgap/records/20270101-loadstep-refinement/README.md

## Sources

Sibling and PDK sources are pinned to a commit. The local simulation records
are append-only.

- **[L]** [partial 1.2 V record `20261229-001006-e4c63bf`](../sim/ldo-cmos5l-pvt-sweep/records/20261229-001006-e4c63bf.summary.md), 253 of 945 units; its raw archive and CSVs are beside it
- **[C]** [1.2 V corner grid `20261229-114230-c941be7`](../sim/ldo-cmos5l-pvt-sweep/records/20261229-114230-c941be7.summary.md) and [measurement conditions](../sim/ldo-cmos5l-pvt-sweep/records/20261229-114230-c941be7.notes.md)
- **[J]** [joint bandgap and ideal-reference measurements `20261229-045414-751b8a4`](../sim/ldo-cmos5l-joint-bandgap/records/20261229-045414-751b8a4.summary.md) and [trim study](../sim/ldo-cmos5l-joint-bandgap/records/20261229-045414-751b8a4.trim.md)
- **[P]** [regulator-only PSRR and matched loop-gain grid](../sim/ldo-cmos5l-softstart/records/20261231-125951-41c344c.summary.md) and [design changes, joint-bench cross-check and replay](../sim/ldo-cmos5l-softstart/records/20261231-125951-41c344c.notes.md)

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
- **[GF-20]** [gf180-ldo DR-0020, proposed dropout measurement definition](https://github.com/2AMLogic/gf180-ldo/blob/df7a8814f04a1b10cb05f003f5f7548e8c7c3a18/spec/decision-records/DR-0020-dropout-measurement-definition.md)
- **[BG]** [sg13cmos5l-bandgap target spec at `8eb0227`](https://github.com/2AMLogic/sg13cmos5l-bandgap/blob/8eb0227795c5c33d5b3d1b174757968b6b037618/spec/target-spec.md)
- **[PDK]** `SG13CMOS5L_os_process_spec.pdf`, revision 0.2, in `ihp-sg13cmos5l/libs.doc/doc/` of IHP-Open-PDK at `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
