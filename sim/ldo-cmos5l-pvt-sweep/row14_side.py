#!/usr/bin/env python3
"""What the issue #27 amplifier does to other rows, before and after.

    row14_side.py run <dir> [--wait 600]      # stage, then klt sim on the batch fleet
    row14_side.py local <dir>               # stage, then replay with local ngspice
    row14_side.py reduce <dir> <record-id>    # records/<record-id>.row14-side/

By default, both cores run at the same 135 PVT/supply corners. ``pre`` is the
frozen inherited core, and ``new`` is the live core. ``--clamped-baseline``
uses the gate-clamped main circuit from 51cf252 as ``pre``. Use ``--replacement-amp``
to compare the inherited core against the replacement reviewed in PR #38.

  psrr  1 kHz and 100 kHz at 0/1/50 mA x 0.33/1/4.7 uF x ESR 0/0.5 ohm (row 9)
  dc    output voltage and input current less load at 0/1/50 mA (rows 5, 7, 10)
  step  1 -> 50 -> 1 mA, 1 us edges, x the same C and ESR (row 8)
  off   settled V_IN current with EN = 0 (row 11)
  en    1 us EN edges with supply first, 0 mA, 1 uF and 0 ohm (row 13)
  gate  each HV MOS gate-to-source, gate-to-drain and gate-to-body voltage
        in settled shutdown and over enable/disable (row 1)

This is a side-effect screen with a subset of the row 1 conditions.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import lzma
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import row14  # noqa: E402
import run  # noqa: E402
from harness import pdk as pdk_mod  # noqa: E402
from harness import toolchain  # noqa: E402

CLAMPED_BASELINE = HERE / "fixtures/pre-row14-clamped/ldo_core_cmos5l.spice"
CORES = {"pre": run.PRE_ROW14, "new": run.NETLIST}
CAPS = [(c, e) for c in run.COUTS for e in run.ESRS]
MEASUREMENT_VERSION = 4
GATE_LIMIT_V = 3.3
# Transient stop times. ngspice can end a run early, exit 0 and still return
# finite measurements over the samples it has, so each row records its last time.
STEP_STOP_S, EN_STOP_S = 500e-6, 4.1e-3
AMP_PORTS = {"INP": "FBAMP", "INN": "VREF", "OUT": "EAOUT", "VDD": "VIN",
             "VSS": "VSS", "IBIAS": "IBIAS", "EN": "EN"}


def gate_probes(netlist: Path) -> list[tuple[str, str]]:
    probes = []
    for subckt in ("ldo_core_cmos5l", "ldo_erramp_cmos5l"):
        amp = subckt == "ldo_erramp_cmos5l"
        for card in run.subckt_body(netlist, subckt):
            words = card.split()
            if words[5] not in ("sg13_hv_nmos", "sg13_hv_pmos"):
                continue
            name, drain, gate, source, body = words[:5]
            if amp:
                name = f"xamp.{name}"
                drain, gate, source, body = (
                    AMP_PORTS.get(node, f"xamp.{node}") for node in (drain, gate, source, body)
                )
            for terminal, node in (("gs", source), ("gd", drain), ("gb", body)):
                probes.append((f"{name}.{terminal}".lower(), f"abs(v({gate})-v({node}))"))
    return probes


def render(core: str, netlist: Path, corner: tuple, pdk, esr: float) -> str:
    mos, res, temp, vin = corner
    body = run.core_body(netlist).replace("Vbreak FB FBAMP 0 ac 1", "Vbreak FB FBAMP 0")
    control = ["set num_threads=1", "set numdgt=12", *[f"pre_osdi osdi/{p.name}" for p in pdk.osdi]]
    if esr == 0.0:
        for i, load in enumerate(run.LOADS):
            control += [f"alter iload dc = {load!r}", "op", "let iq = -i(vin)-i(vload)",
                        f"echo ROW dc {i} $&v(vout) $&i(vload) $&iq", "destroy all"]
    for i, load in enumerate(run.LOADS):
        for j, (cout, point_esr) in enumerate(CAPS):
            if point_esr != esr:
                continue
            control += [f"alter iload dc = {load!r}", f"alter cout = {cout!r}", "ac dec 10 1k 100k",
                        "let p = -db(v(vout))", "let a = p[0]", "let b = p[length(p)-1]",
                        f"echo ROW psrr {i} {j} $&a $&b", "destroy all"]
    control += ["alter iload dc = 1m",
                "alter @iload[pwl] = [ 0 1m 100u 1m 101u 50m 300u 50m 301u 1m 500u 1m ]"]
    for j, (cout, point_esr) in enumerate(CAPS):
        if point_esr != esr:
            continue
        control += [f"alter cout = {cout!r}",
                    "tran 0.1u 500u 0 0.1u",
                    "let tend = vecmax(time)",
                    # Both polarities over both edges: a load step can ring
                    # past the settled voltage in either direction.
                    "meas tran v0 find v(vout) at=99u", "meas tran lo min v(vout) from=100u to=500u",
                    "meas tran hi max v(vout) from=100u to=500u",
                    "meas tran e1 find v(vout) at=121u", "meas tran e2 find v(vout) at=321u",
                    "meas tran l1 min v(vout) from=121u to=300u",
                    "meas tran h1 max v(vout) from=121u to=300u",
                    "meas tran l2 min v(vout) from=321u to=500u",
                    "meas tran h2 max v(vout) from=321u to=500u",
                    f"echo ROW step {j} $&v0 $&lo $&hi $&e1 $&e2 $&l1 $&h1 $&l2 $&h2 $&tend",
                    "destroy all"]
    if esr == 0.0:
        probes = gate_probes(netlist)
        control += ["alter iload dc = 0", "alter @iload[pwl] = [ 0 0 1 0 ]", "alter cout = 1u",
                    f"alter @ven[pwl] = [ 0 {-vin} 1 {-vin} ]", f"alter ven dc = {-vin}", "op",
                    "let i = -i(vin)", "echo ROW off $&i"]
        for name, expr in probes:
            control += [f"let s = {expr}", f"echo GATE off {name} $&s"]
        control += ["destroy all",
                    f"alter @ven[pwl] = [ 0 {-vin} 20u {-vin} 21u 0 4m 0 4.001m {-vin} 4.1m {-vin} ]",
                    "tran 0.2u 4.1m 0 0.2u", "let tend = vecmax(time)", "meas tran pk max v(vout) from=0 to=4m",
                    "meas tran end find v(vout) at=4m", "echo ROW en $&pk $&end $&tend"]
        for name, expr in probes:
            control += [f"let s = vecmax({expr})", f"echo GATE edges {name} $&s"]
    bottom = run.esr_fields(esr)
    return "\n".join([
        f"* row 14 side effects {core} {row14.corner_id(*corner)}; rendered by row14_side.py",
        f'.lib "models/cornerMOShv.lib" mos_{mos}', f'.lib "models/cornerRES.lib" res_{res}',
        '.lib "models/cornerCAP.lib" cap_typ', f".options temp={temp} tnom=27",
        f'.include "{core}.spice"',
        f"Vin VIN 0 dc {vin:.2f} ac 1", "Vref VREF 0 dc 1.2", "Ibias IBIAS 0 dc 2u",
        "Vload VOUT VLOAD 0", "Iload VLOAD 0 dc 0 pwl(0 0 1 0)",
        f"Cout VOUT {bottom['COUT_BOTTOM']} 1u", bottom["ESR_LINE"],
        "Vgnd VSS 0 dc 0", body, "Ven EN VIN dc 0 pwl(0 0 1 0)",
        ".control", *control, ".endc", ".end", ""])


def stage(work: Path, replacement: bool = False, vin: float | None = None, *,
          core: Path | None = None, baseline: Path = run.PRE_ROW14) -> Path:
    pdk = pdk_mod.find_pdk(row14.SIM)
    pins = toolchain.load_pins(row14.SIM)
    if pdk.version != pins["pdk_version"]:
        raise SystemExit(f"PDK {pdk.version} is not the pin {pins['pdk_version']}")
    row14.claim_stage_directory(work)
    for sub, files in (("models", pdk.model_closure()), ("osdi", pdk.osdi)):
        (work / sub).mkdir(parents=True, exist_ok=True)
        for source in files:
            (work / sub / source.name).write_bytes(source.read_bytes())
    inputs = [{"path": f"osdi/{p.name}", "name": f"osdi/{p.name}"} for p in pdk.osdi]
    decks = []
    supplies = [vin] if vin is not None else list(run.VINS)
    corners = [corner for corner in row14.corners() if corner[3] in supplies]
    if core is None:
        core = run.REPLACEMENT_AMP if replacement else run.NETLIST
    hashes = {}
    for design, path in (("pre", baseline), ("new", core)):
        source = path.read_bytes()
        staged = work / f"{design}.spice"
        staged.write_bytes(source)
        hashes[design] = hashlib.sha256(source).hexdigest()
        for corner in corners:
            for esr in run.ESRS:
                uid = row14.deck_id(design, corner, esr)
                (work / f"{uid}.spice").write_text(render(design, staged, corner, pdk, esr))
                decks.append({"id": uid, "deck": f"{uid}.spice", "inputs": inputs,
                              "outputs": [], "timeout_s": 900})
    (work / "provenance.json").write_text(json.dumps(
        {"pdk_version": pdk.version, "netlist_sha256": hashes,
         "exact_esr": True, "measurement_version": MEASUREMENT_VERSION,
         "vin_v": supplies, "file_sha256": pdk.file_hashes()}, indent=1) + "\n")
    request = work / "request.json"
    request.write_text(json.dumps(
        {"engine": "ngspice", "models": {"pdk": "ihp-sg13g2"}, "options": {"max_workers": 16},
         "batch": {"job_timeout_s": 3600}, "decks": decks}, indent=1) + "\n")
    return request


def measurements(log: str, esr: float, probes: list[str]) -> list[list[str]]:
    """Validate the identities and field counts emitted by one corner/ESR deck."""
    expected = {}
    for j, (_, cap_esr) in enumerate(CAPS):
        if cap_esr == esr:
            expected[("step", str(j))] = 10
            for i in range(len(run.LOADS)):
                expected[("psrr", str(i), str(j))] = 2
    if esr == 0:
        expected.update({("off",): 1, ("en",): 3})
        expected.update({("gate", state, name): 1 for name in probes for state in ("off", "edges")})
        expected.update({("dc", str(i)): 3 for i, _ in enumerate(run.LOADS)})

    rows = []
    for line in log.splitlines():
        words = line.split()
        if words[:1] == ["GATE"]:
            fields = ["gate", *words[1:]]
        elif words[:1] == ["ROW"]:
            fields = words[1:]
            if fields[:1] == ["gate"]:
                raise ValueError(f"unexpected ROW gate: {line}")
        else:
            continue
        nkey = {"psrr": 3, "step": 2, "gate": 3, "dc": 2}.get(fields[0] if fields else "", 1)
        key = tuple(fields[:nkey])
        count = expected.pop(key, None)
        if count is None:
            raise ValueError(f"unexpected or duplicate measurement: {line}")
        values = fields[nkey:]
        if len(values) != count or not all(math.isfinite(float(v)) for v in values):
            raise ValueError(f"incomplete or non-finite measurement: {line}")
        if key[0] == "dc" and abs(float(values[1]) - run.LOADS[int(key[1])]) > row14.LOAD_TOL_A:
            raise ValueError(f"unexpected DC load current: {line}")
        stop = {"step": STEP_STOP_S, "en": EN_STOP_S}.get(key[0])
        if stop is not None and float(values[-1]) < stop * (1 - 1e-9):
            raise ValueError(f"transient ended before {stop:g} s: {line}")
        rows.append(fields)
    if expected:
        raise ValueError(f"missing measurement: {next(iter(expected))}")
    return rows


def psrr_violation(db_1k: float, db_100k: float) -> bool:
    """Row 9 requires both strict lower bounds at the same operating point."""
    return db_1k <= 50 or db_100k <= 20


def step_violations(v0: float, lo: float, hi: float, *recovery: float) -> tuple[bool, bool]:
    """Return the peak and recovery failures for a completed row 8 trace."""
    peak = round(max(v0 - lo, hi - v0), 12) > 0.150
    late = any(not 1.782 <= voltage <= 1.818 for voltage in recovery)
    return peak, late


def new_gate_stress(rows: list[list[str]], baseline_probes: set[str]) -> tuple[list[str], int]:
    """Report each added device's terminal pairs against DR-0002."""
    groups = {}
    for core, corner, _, kind, *fields in rows:
        if core == "new" and kind == "gate":
            state, probe, value = fields
            if probe not in baseline_probes:
                groups.setdefault((probe, state), []).append((float(value), corner))
    if not groups:
        return [], 0

    lines = ["", "Gate stress on devices added relative to the staged baseline:",
             "", "| terminal pair | state | worst V | corner | points above 3.3 V |",
             "|---|---|---:|---|---:|"]
    failures = 0
    for (probe, state), samples in sorted(groups.items()):
        worst, corner = max(samples)
        excess = sum(value > GATE_LIMIT_V for value, _ in samples)
        lines.append(f"| {probe} | {state} | {worst:.6g} | {corner} | {excess}/{len(samples)} |")
        failures += excess
    return lines, failures


def reduce(work: Path, record: str, *, check_reviewed_rows: bool = False,
           check_new_device_stress: bool = False) -> int:
    prov = json.loads((work / "provenance.json").read_text())
    if prov.get("exact_esr") is not True:
        raise SystemExit("this run predates exact ESR staging; replay it with its original revision")
    version = prov.get("measurement_version", 1)
    if version != MEASUREMENT_VERSION:
        raise SystemExit(f"measurement version {version} does not record transient end times; "
                         "rerun it, or reduce it with its original revision")
    units = row14.index_units(work / "out")
    supplies = prov["vin_v"]
    if not supplies or len(set(supplies)) != len(supplies) or not set(supplies) <= set(run.VINS):
        raise ValueError(f"invalid supply axis: {supplies}")
    corners = [corner for corner in row14.corners() if corner[3] in supplies]
    out, missing = [], 0
    probes = {core: [name for name, _ in gate_probes(work / f"{core}.spice")] for core in CORES}
    for core in CORES:
        for corner in corners:
            for esr in run.ESRS:
                uid = row14.deck_id(core, corner, esr)
                unit = units.get(uid)
                try:
                    rows = measurements(row14.unit_log(unit) if unit else "", esr, probes[core])
                except ValueError as exc:
                    print(f"{uid}: {exc}", file=sys.stderr)
                    missing += 1
                    continue
                for words in rows:
                    out.append([core, row14.corner_id(*corner), corner[3], *words])
    if missing:
        print(f"{missing} corner/ESR decks missing or incomplete")
        return missing
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows(
        [["core", "corner", "vin_v", "kind", "values..."], *out])
    lines = [f"# Row 14 side-effect screen, record {record}", "",
             f"Simulated. {len(corners)} PVT/supply corners per core "
             f"at V_IN = {', '.join(map(str, supplies))} V. Both ESR cases at each corner.", "",
             "| quantity | pre | new |", "|---|---|---|"]
    table = {}
    new_misses = {}
    for core in CORES:
        rows = [r for r in out if r[0] == core]
        psrr = [r for r in rows if r[3] == "psrr"]
        if core == "new":
            new_misses[9] = sum(psrr_violation(float(r[6]), float(r[7])) for r in psrr)
        step = [r for r in rows if r[3] == "step"]
        en = [r for r in rows if r[3] == "en"]
        for i, load in enumerate(run.LOADS):
            sel = [r for r in psrr if r[4] == str(i)]
            for k, (label, bar) in enumerate((("1 kHz", 50), ("100 kHz", 20))):
                vals = [float(r[6 + k]) for r in sel]
                table.setdefault(f"PSRR {label}, {load * 1e3:g} mA: worst dB (points <= {bar})",
                                 []).append(f"{min(vals):.1f} ({sum(v <= bar for v in vals)}"
                                            f"/{len(vals)})")
        for j, (cout, esr) in enumerate(CAPS):
            sel = [[float(v) for v in r[5:-1]] for r in step if r[4] == str(j)]
            droop = [v0 - lo for v0, lo, *_ in sel]
            over = [hi - v0 for v0, _, hi, *_ in sel]
            violations = [step_violations(*row) for row in sel]
            peak = sum(peak for peak, _ in violations)
            late = sum(late for _, late in violations)
            if core == "new":
                new_misses[8] = new_misses.get(8, 0) + sum(any(row) for row in violations)
            table.setdefault(f"step {cout * 1e6:g} uF {esr:g} ohm: worst droop / overshoot mV; "
                             "runs exceeding 150 mV; runs outside 1.8 V +-1 % from 20 us after each edge "
                             "until the next edge or end", []).append(
                f"{max(droop) * 1e3:.0f} / {max(over) * 1e3:.0f}; {peak}/{len(sel)}; {late}/{len(sel)}")
        dc = {(r[1], run.LOADS[int(r[4])]): (float(r[5]), float(r[7])) for r in rows if r[3] == "dc"}
        endpoints = [(dc[(c, 0.0)][0], dc[(c, 0.05)][0]) for c in {r[1] for r in rows}]
        delta = [round(abs(v0 - v50) * 1e3, 6) for v0, v50 in endpoints]
        misses = sum(d >= 18 or not (1.764 <= v0 <= 1.836 and 1.764 <= v50 <= 1.836)
                     for d, (v0, v50) in zip(delta, endpoints))
        if core == "new":
            new_misses[7] = misses
        table.setdefault("0 to 50 mA voltage shift, worst mV (row 7 misses)", []).append(
            f"{max(delta):.2f} ({misses}/{len(endpoints)})")
        baseline = [vout for (corner, load), (vout, _) in dc.items()
                    if corner.endswith("-330") and load == 0.05]
        if baseline:
            table.setdefault("3.30 V dropout baselines outside 1.8 V +-1 %", []).append(
                f"{sum(not 1.782 <= v <= 1.818 for v in baseline)}/{len(baseline)}")
        for load in (0.0, 0.05):
            currents = [iq * 1e6 for (_, point_load), (_, iq) in dc.items() if point_load == load]
            over_current = sum(i >= 30 for i in currents)
            if core == "new":
                new_misses[10] = new_misses.get(10, 0) + over_current
            table.setdefault(f"enabled input current less load at {load * 1e3:g} mA, max uA "
                             "(points >= 30 uA)", []).append(
                f"{max(currents):.3f} ({over_current}/{len(currents)})")
        off = [float(r[4]) for r in rows if r[3] == "off"]
        off_misses = sum(value >= 3e-6 for value in off)
        if core == "new":
            new_misses[11] = off_misses
        table.setdefault("V_IN current at EN = 0, max uA (points >= 3 uA)", []).append(
            f"{max(off) * 1e6:.2f} ({off_misses}/{len(off)})")
        table.setdefault("enable edge: V_OUT peak V (min to max)", []).append(
            f"{min(float(r[4]) for r in en):.3f} to {max(float(r[4]) for r in en):.3f}")
        table.setdefault("V_OUT 4 ms after enable (min to max)", []).append(
            f"{min(float(r[5]) for r in en):.4f} to {max(float(r[5]) for r in en):.4f}")
    lines += [f"| {k} | {v[0]} | {v[1]} |" for k, v in table.items()]
    lines.append("")
    for core in CORES:
        for state in ("off", "edges"):
            gate = [r for r in out if r[0] == core and r[3:5] == ["gate", state]]
            if gate:
                worst = max(gate, key=lambda r: float(r[6]))
                excess = sum(float(r[6]) > GATE_LIMIT_V for r in gate)
                lines.append(f"- {core}, {state}: {excess}/{len(gate)} terminal pairs above 3.3 V. "
                             f"Worst {worst[5]} = {float(worst[6]):.3f} V at {worst[1]}.")
    lines.extend(["", "Side-effect checks on the staged new circuit (failures over the measured cases):"])
    lines.extend(f"- Row {row}: {new_misses[row]} failures." for row in sorted(new_misses))
    stress_table, stress_failures = new_gate_stress(out, set(probes["pre"]))
    lines.extend(stress_table)
    with row14.record_bundle(HERE / "records", record, "row14-side") as bundle:
        base = bundle / f"{record}.row14-side"
        Path(f"{base}.csv.xz").write_bytes(lzma.compress(text.getvalue().encode()))
        Path(f"{base}.md").write_text("\n".join(lines) + "\n")
        Path(f"{base}.provenance.json").write_text(json.dumps(prov, indent=1) + "\n")
    print("\n".join(lines))
    reviewed_failures = sum(new_misses.values()) if check_reviewed_rows else 0
    return reviewed_failures + (stress_failures if check_new_device_stress else 0)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("run", "stage", "local", "reduce"))
    ap.add_argument("dir", type=Path)
    ap.add_argument("record", nargs="?")
    ap.add_argument("--wait", type=int, default=600)
    ap.add_argument("--vin", type=float, choices=run.VINS,
                    help="stage a single supply voltage for a diagnostic replay")
    ap.add_argument("--clamped-baseline", dest="baseline", action="store_const",
                    const=CLAMPED_BASELINE, default=run.PRE_ROW14,
                    help="compare with the gate-clamped main circuit from 51cf252")
    design = ap.add_mutually_exclusive_group()
    design.add_argument("--replacement-amp", dest="core", action="store_const", const=run.REPLACEMENT_AMP,
                        help="compare against the experimental amplifier reviewed at adc9118")
    design.add_argument("--ac-damped-amp", dest="core", action="store_const", const=row14.AC_DAMPED_AMP,
                        help="compare against the test-only AC-damped two-stage amplifier")
    design.add_argument("--resistive-amp", dest="core", action="store_const", const=row14.RESISTIVE_AMP,
                        help="compare against the historical resistive-feedback amplifier")
    design.add_argument("--clamped-ac-trial", dest="core", action="store_const", const=row14.CLAMPED_AC_TRIAL,
                        help="compare against the clamped AC-damped amplifier experiment")
    design.add_argument("--clamped-ac-tuned", dest="core", action="store_const", const=row14.CLAMPED_AC_TUNED,
                        help="compare against the trial with reduced AC feedback")
    ap.set_defaults(core=run.NETLIST)
    ap.add_argument("--check-reviewed-rows", action="store_true",
                    help="on reduction, fail if the new circuit misses a row 7–11 limit")
    ap.add_argument("--check-new-device-stress", action="store_true",
                    help="on reduction, fail if a gate terminal pair on an added device exceeds 3.3 V")
    opts = ap.parse_args()
    work = opts.dir.resolve()
    if opts.command == "reduce":
        if not opts.record:
            ap.error("reduce needs a record id")
        failures = reduce(work, opts.record, check_reviewed_rows=opts.check_reviewed_rows,
                          check_new_device_stress=opts.check_new_device_stress)
        sys.exit(1 if failures else 0)
    if opts.check_reviewed_rows or opts.check_new_device_stress:
        ap.error("check flags are for reduce")
    request = stage(work, vin=opts.vin, core=opts.core, baseline=opts.baseline)
    if opts.command == "run":
        sys.exit(row14.submit(work, request, opts.wait))
    if opts.command == "local":
        row14.run_local(work, request)


if __name__ == "__main__":
    main()
