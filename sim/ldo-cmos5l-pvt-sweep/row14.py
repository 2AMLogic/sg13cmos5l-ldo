#!/usr/bin/env python3
"""Row 14 (stability) over the full nominal grid of the committed core (#27).

    row14.py run <dir> [--cc 0.8] [--wait 600]   # stage, then klt sim on the batch fleet
    row14.py stage <dir> [--cc 0.8]              # decks and request.json only
    row14.py local <dir> [--cc 0.8]              # stage, then ngspice here, one deck at a time
    row14.py reduce <dir> <record-id>            # records/<record-id>.row14.*

One campaign is 135 PVT/supply corners x {0, 1, 50 mA} x {0.33, 1, 4.7 uF} x
ESR {0, 0.5 ohm} = 2,430 points of the committed netlist. Each ESR has its own
deck so the zero-ESR capacitor connects directly to ground. Two benches run
for each corner and ESR:

  outer  the regulator loop broken at FB, by Middlebrook double injection (a
         series voltage and a shunt current, two AC analyses), so the loading
         at the break is accounted for: T = (Tv*Ti - 1) / (Tv + Ti + 2).
  inner  the local Miller loop broken at the second-stage NMOS gate, or the
         follower's load-sense loop for the experimental amplifier. The
         regulator loop remains closed at DC and open at AC.

The verdict is ac_metrics.classify_margins_trace (PM 45 deg, GM 10 dB, every
crossing, -10 dB non-rising ceiling). A campaign passes only with complete,
passing evidence at every point.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import subprocess
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(HERE))

import ac_metrics  # noqa: E402
import run  # noqa: E402
from harness import pdk as pdk_mod  # noqa: E402
from harness import toolchain  # noqa: E402

VREF = 1.2
PER_DECADE, F_LO, F_HI = 50, 0.01, 1e8
AC = f"ac dec {PER_DECADE} {F_LO} 100meg"
N_FREQ = PER_DECADE * round(math.log10(F_HI / F_LO)) + 1
SENSE_GATE = "XMsns S OUT VDD VDD "
MILLER_GATE = "XMn3 OUT G1 VSS VSS "
#: Regulating DC point: rows 2a's +-2 % window, on VOUT and on FB.
REGULATION = 0.02
LOAD_TOL_A = 1e-9
REVIEW_POINTS = {
    ("ff", "bcs", 125, 3.63): (0.022, 4.7e-6, 0.0),
    ("tt", "typ", 27, 3.30): (0.015, 4.7e-6, 0.0),
}
OP = ("vout", "fb", "eaout", "iload", "iq")


def points() -> list[tuple[float, float, float]]:
    return [(load, cout, esr) for load in run.LOADS for cout in run.COUTS for esr in run.ESRS]


def corners() -> list[tuple[str, str, int, float]]:
    return [(mos, res, temp, vin) for mos in run.MOS for res in run.RES
            for temp in run.TEMPS for vin in run.VINS]


def corner_id(mos: str, res: str, temp: int, vin: float) -> str:
    return f"{mos}-{res}-{temp}c-{round(vin * 100)}"


def inner_method(text: str) -> str:
    sense, miller = text.count(SENSE_GATE), text.count(MILLER_GATE)
    if sense + miller != 1:
        raise SystemExit("expected one known local loop in the amplifier")
    return "sense" if sense else "miller"


def inner_netlist(text: str, method: str) -> str:
    if method == "sense":
        return text.replace(SENSE_GATE, "Vsg OUT SG 0 ac 1\nXMsns S SG VDD VDD ")
    return text.replace(MILLER_GATE, "Vbr G1 G1X 0\nVsn G1X G1G 0\nXMn3 OUT G1G VSS VSS ")


def double_injection(vsrc: str, isrc: str, before: str, after: str,
                     current_in: str, current_out: str) -> list[str]:
    return [
        f"alter @{vsrc}[acmag] = 1", f"alter @{isrc}[acmag] = 0", AC,
        f"let tv = -v({before})/v({after})",
        f"alter @{vsrc}[acmag] = 0", f"alter @{isrc}[acmag] = 1", AC,
        f"let ti = -i({current_in})/i({current_out})",
        # destroy all at the end of each point resets the AC plot numbering.
        "let lg = (ac1.tv*ti - 1)/(ac1.tv + ti + 2)",
    ]


def corner_points(corner: tuple) -> list[tuple[float, float, float]]:
    grid = points()
    if corner in REVIEW_POINTS:
        return [*grid, REVIEW_POINTS[corner]]
    return grid


def deck_id(bench: str, corner: tuple, esr: float) -> str:
    return f"{bench}-{corner_id(*corner)}-esr{esr:g}"


def render(bench: str, corner: tuple, netlist: Path, pdk, esr: float,
           method: str) -> tuple[str, list[str]]:
    mos, res, temp, vin = corner
    body = run.core_body(netlist).splitlines()
    at = body.index("Vbreak FB FBAMP 0 ac 1")
    if bench == "outer":
        # Vsense carries the current into the amplifier input.
        body[at] = "Vbreak FB FBAMP 0 ac 1\nVsense FBAMP FBG 0\nIinj 0 FBAMP dc 0 ac 0"
        body = [line.replace("Xamp FBAMP ", "Xamp FBG ") for line in body]
    else:
        body[at] = "Lopen FB FBAMP 1e9\nCopen FBAMP 0 1"
        if method == "miller":
            body.append("Iinj 0 xamp.g1x dc 0 ac 0")
    control = ["set num_threads=1", "set numdgt=12",
               *[f"pre_osdi osdi/{p.name}" for p in pdk.osdi]]
    outputs = []
    for n, (load, cout, point_esr) in enumerate(corner_points(corner)):
        if point_esr != esr:
            continue
        name = f"{bench}_{n:02d}.dat"
        outputs.append(name)
        control += [f"alter iload dc = {load!r}", f"alter cout = {cout!r}",
                    "op"]
        if bench == "outer":
            control += ["let iq = -i(vin) - i(vload)",
                        f"echo OP {n} $&v(vout) $&v(fb) $&v(eaout) $&i(vload) $&iq"]
            control += double_injection("vbreak", "iinj", "fb", "fbamp", "vbreak", "vsense")
        elif method == "miller":
            control += double_injection("v.xamp.vbr", "iinj", "xamp.g1", "xamp.g1g",
                                        "v.xamp.vbr", "v.xamp.vsn")
        else:
            control += [AC, "let lg = -v(eaout)/v(xamp.sg)"]
        control += ["let lg_db = db(lg)", "let lg_deg = ph(lg)*180/3.14159265358979",
                    f"wrdata {name} lg_db lg_deg", "destroy all"]
    bottom = run.esr_fields(esr)
    deck = "\n".join([
        f"* row 14 {bench}: {corner_id(*corner)}; rendered by row14.py",
        f'.lib "models/cornerMOShv.lib" mos_{mos}',
        f'.lib "models/cornerRES.lib" res_{res}',
        '.lib "models/cornerCAP.lib" cap_typ',
        f".options temp={temp} tnom=27",
        f'.include "{netlist.name}"',
        f"Vin VIN 0 dc {vin:.2f}", f"Vref VREF 0 dc {VREF} ac 0", "Ibias IBIAS 0 dc 2u",
        "Vload VOUT VLOAD 0", "Iload VLOAD 0 dc 0",
        f"Cout VOUT {bottom['COUT_BOTTOM']} 1u", bottom["ESR_LINE"],
        "Vgnd VSS 0 dc 0", *body, "Ven EN VIN dc 0",
        ".control", *control, ".endc", ".end", ""])
    return deck, outputs


def claim_stage_directory(work: Path) -> None:
    """Keep the exclusive claim for the lifetime of the staged inputs."""
    work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        raise SystemExit(f"{work} is not empty: stage into a fresh directory")
    try:
        (work / ".stage").mkdir()
    except FileExistsError:
        raise SystemExit(f"{work} is already claimed: stage into a fresh directory") from None


def stage(work: Path, cc: float, core: Path = run.NETLIST) -> Path:
    pdk = pdk_mod.find_pdk(SIM)
    pins = toolchain.load_pins(SIM)
    if pdk.version != pins["pdk_version"]:
        raise SystemExit(f"PDK {pdk.version} is not the pin {pins['pdk_version']}")
    claim_stage_directory(work)
    for sub, files in (("models", pdk.model_closure()), ("osdi", pdk.osdi)):
        (work / sub).mkdir(parents=True, exist_ok=True)
        for source in files:
            (work / sub / source.name).write_bytes(source.read_bytes())
    source = core.read_bytes()
    text = run.scale_cc_width(source.decode(), cc)
    method = inner_method(text)
    (work / "outer.spice").write_text(text)
    (work / "inner.spice").write_text(inner_netlist(text, method))
    inputs = [{"path": f"osdi/{p.name}", "name": f"osdi/{p.name}"} for p in pdk.osdi]
    decks = []
    for corner in corners():
        for bench in ("outer", "inner"):
            for esr in run.ESRS:
                uid = deck_id(bench, corner, esr)
                deck, outputs = render(bench, corner, work / f"{bench}.spice", pdk, esr, method)
                (work / f"{uid}.spice").write_text(deck)
                decks.append({"id": uid, "deck": f"{uid}.spice", "inputs": inputs,
                              "outputs": outputs, "timeout_s": 600})
    (work / "provenance.json").write_text(json.dumps(
        {"pdk_version": pdk.version, "cc_scale": cc, "netlist_sha256": hashlib.sha256(source).hexdigest(),
         "exact_esr": True, "inner_method": method, "file_sha256": pdk.file_hashes()}, indent=1) + "\n")
    request = work / "request.json"
    request.write_text(json.dumps(
        {"engine": "ngspice", "models": {"pdk": "ihp-sg13g2"},
         "options": {"max_workers": 16}, "batch": {"job_timeout_s": 3600},
         "decks": decks}, indent=1) + "\n")
    return request


def submit(work: Path, request: Path, wait: int) -> int:
    with open(work / "klt-report.json", "w") as report, open(work / "klt-stderr.log", "w") as err:
        return subprocess.run(
            ["klt", "sim", str(request), "--backend", "batch", "--wait-for-capacity", str(wait),
             "-o", str(work / "out"), "--format", "json"], stdout=report, stderr=err).returncode


def run_local(work: Path, request: Path) -> None:
    """The same decks without the fleet: serial, one output directory each."""
    for unit in json.loads(request.read_text())["decks"]:
        out = work / "out" / unit["id"]
        out.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run(["ngspice", "-b", unit["deck"]], cwd=work,
                              capture_output=True, text=True, timeout=unit["timeout_s"])
        (out / "stdout.log").write_text(proc.stdout + proc.stderr)
        for name in unit["outputs"]:
            if (work / name).is_file():
                (work / name).rename(out / name)
        print(unit["id"], "exit", proc.returncode, flush=True)


# --------------------------------------------------------------------------- #
# Reduction
# --------------------------------------------------------------------------- #

def read_trace(path: Path) -> tuple[list[float], list[float], list[float]]:
    """A complete sweep, rounded as it is committed (the verdict reads what is
    archived). Raises on a short, partial or non-finite file."""
    rows = [[float(x) for x in line.split()] for line in path.read_text().splitlines()]
    if len(rows) != N_FREQ or any(len(r) != 4 or not all(map(math.isfinite, r)) for r in rows):
        raise ValueError(f"{path}: {len(rows)} of {N_FREQ} complete rows")
    axis = frequencies()
    if any(not (math.isclose(row[0], freq) and math.isclose(row[2], freq))
           for row, freq in zip(rows, axis)):
        raise ValueError(f"{path}: wrong sweep frequency axis")
    return axis, [r[1] for r in rows], [r[3] for r in rows]


def frequencies() -> list[float]:
    return [F_LO * 10 ** (k / PER_DECADE) for k in range(N_FREQ)]


def op_ok(op: dict, vin: float, load: float) -> bool:
    return (abs(op["vout"] / 1.8 - 1) <= REGULATION and abs(op["fb"] / VREF - 1) <= REGULATION
            and 0.0 < op["eaout"] < vin and abs(op["iload"] - load) <= LOAD_TOL_A
            and math.isfinite(op["iq"]))


def read_ops(log: str) -> dict[int, dict]:
    out = {}
    repeated = set()
    for line in log.splitlines():
        words = line.split()
        if words[:1] != ["OP"] or len(words) != 2 + len(OP):
            continue
        try:
            n = int(words[1])
            values = list(map(float, words[2:]))
        except ValueError:
            continue
        if n in out:
            repeated.add(n)
        out[n] = dict(zip(OP, values))
    return {n: op for n, op in out.items() if n not in repeated}


def index_units(out: Path) -> dict[str, Path | None]:
    units = {}
    for unit in out.rglob("*"):
        if unit.is_dir():
            units[unit.name] = None if unit.name in units else unit
    return units


def unit_log(unit: Path) -> str:
    """Standard output: ``stdout.bin`` from the fleet, ``stdout.log`` locally."""
    return "".join(p.read_text(errors="replace") for p in sorted(unit.glob("stdout*")))


def score(corner: tuple, n: int, outer: Path | None, inner: Path | None, ops: dict,
          method: str) -> tuple[dict, tuple | None]:
    mos, res, temp, vin = corner
    load, cout, esr = corner_points(corner)[n]
    row = {"id": f"{corner_id(*corner)}-{n:02d}", "mos": mos, "res": res, "temp_c": temp,
           "vin_v": vin, "load_a": load, "cout_f": cout, "esr_ohm": esr,
           "set": "nominal" if n < len(points()) else "review"}
    try:
        op = ops[n]
        trace = read_trace(outer / f"outer_{n:02d}.dat")
        local = read_trace(inner / f"inner_{n:02d}.dat")
    except (KeyError, OSError, TypeError, ValueError) as exc:
        row.update(verdict="invalid", reasons=f"{type(exc).__name__}: {exc}"[:200])
        return row, None
    m = ac_metrics.classify_margins_trace(*trace)
    row.update({k: f"{v:.6g}" for k, v in op.items()})
    row["op_ok"] = int(op_ok(op, vin, load))
    row["dc_gain_db"] = trace[1][0]
    row["unity_crossings_hz_margindeg"] = ";".join(
        f"{c['freq_hz']:.5g}:{c['margin_deg']:.2f}" for c in m["zero_db_crossings"])
    row["critical_crossings_hz_gaindb"] = ";".join(
        f"{c['freq_hz']:.5g}:{c['gain_db']:.2f}" for c in m["critical_crossings"])
    row["pm_deg"] = m["pm"]["value_deg"]
    row["gm_db"] = m["gm"]["value_db"]
    row["ceiling_gain_db"] = m["ceiling"]["gain_db"]
    row["ceiling_non_increasing"] = int(m["ceiling"]["last_decade_non_increasing"])
    row["gm_above_ceiling_bound_db"] = m["gm"]["above_ceiling_lower_bound_db"]
    row["inner_max_db"] = max(local[1])
    if method == "miller":
        inner_metrics = ac_metrics.classify_margins_trace(*local)
        inner_ok = (local[1][0] < 0 and inner_metrics["ceiling"]["bounded"]
                    and all(c["gain_bracket_db"][1] < 0
                            for c in inner_metrics["critical_crossings"])
                    and all(c["margin_bracket_deg"][0] > 0
                            for c in inner_metrics["zero_db_crossings"]))
    else:
        inner_ok = row["inner_max_db"] < 0
    row["inner_ok"] = int(inner_ok)
    row["pm_verdict"], row["gm_verdict"] = m["pm"]["verdict"], m["gm"]["verdict"]
    row["reasons"] = ";".join(sorted(set(m["pm"]["reasons"] + m["gm"]["reasons"])))
    ok = row["op_ok"] and row["pm_verdict"] == row["gm_verdict"] == "pass" and inner_ok
    if ok:
        row["verdict"] = "pass"
    elif not row["op_ok"]:
        row["verdict"] = "invalid"
    elif "fail" in (row["pm_verdict"], row["gm_verdict"]):
        row["verdict"] = "miss"
    else:
        row["verdict"] = "unresolved"
    return row, (trace, local)


FIELDS = ["id", "set", "mos", "res", "temp_c", "vin_v", "load_a", "cout_f", "esr_ohm", *OP, "op_ok",
          "dc_gain_db", "unity_crossings_hz_margindeg", "critical_crossings_hz_gaindb", "pm_deg",
          "gm_db", "ceiling_gain_db", "ceiling_non_increasing", "gm_above_ceiling_bound_db",
          "inner_max_db", "inner_ok", "pm_verdict", "gm_verdict", "reasons", "verdict"]


def summarize(rows: list[dict]) -> str:
    reviews = [r for r in rows if r["set"] == "review"]
    rows = [r for r in rows if r["set"] == "nominal"]
    valid = [r for r in rows if r["verdict"] != "invalid"]
    count = {v: sum(r["verdict"] == v for r in rows) for v in ("pass", "miss", "unresolved", "invalid")}
    out = [f"Points: {len(rows)} ({len({r['id'] for r in rows})} unique); "
           f"pass {count['pass']}, miss {count['miss']}, unresolved {count['unresolved']}, "
           f"invalid or missing {count['invalid']}.", ""]
    if not valid:
        return "\n".join(out) + "\n"

    def worst(group, key, pick=min):
        vals = [r[key] for r in group if r[key] is not None]
        return pick(vals) if vals else None

    def show(v):
        return "none" if v is None else f"{v:.1f}"

    out += ["| load | C_eff | ESR | points | pass | worst PM (deg) | worst GM (dB) | "
            "unity frequency (Hz) | inner loop max (dB) |", "|---|---|---|---|---|---|---|---|---|"]
    for load, cout, esr in points():
        group = [r for r in valid if (r["load_a"], r["cout_f"], r["esr_ohm"]) == (load, cout, esr)]
        if not group:
            continue
        unity = [float(c.split(":")[0]) for r in group
                 for c in r["unity_crossings_hz_margindeg"].split(";") if c]
        out.append(f"| {load * 1e3:g} mA | {cout * 1e6:g} uF | {esr:g} ohm | {len(group)} | "
                   f"{sum(r['verdict'] == 'pass' for r in group)} | {show(worst(group, 'pm_deg'))} | "
                   f"{show(worst(group, 'gm_db'))} | {min(unity):.3g} to {max(unity):.3g} | "
                   f"{show(worst(group, 'inner_max_db', max))} |")
    vout = [float(r["vout"]) for r in valid]
    out += ["", f"V_OUT {min(vout):.4f} to {max(vout):.4f} V.",
            f"Ceiling ({F_HI:g} Hz) loop gain at most {worst(valid, 'ceiling_gain_db', max):.1f} dB; "
            f"non-rising over the last decade at "
            f"{sum(r['ceiling_non_increasing'] for r in valid)} of {len(valid)} points.",
            f"Points with no critical-phase crossing: "
            f"{sum(not r['critical_crossings_hz_gaindb'] for r in valid)}."]
    for load in run.LOADS:
        vals = [float(r["iq"]) for r in valid if r["load_a"] == load]
        if vals:
            out.append(f"V_IN current less load at {load * 1e3:g} mA: "
                       f"{min(vals) * 1e6:.1f} to {max(vals) * 1e6:.1f} uA.")
    out += ["", "Intermediate-load review regressions:"]
    for r in reviews:
        out.append(f"- {r['id']}, {r['load_a'] * 1e3:g} mA, {r['cout_f'] * 1e6:g} uF, "
                   f"{r['esr_ohm']:g} ohm: {r['verdict']}, "
                   f"PM {show(r.get('pm_deg'))} deg, GM {show(r.get('gm_db'))} dB.")
    return "\n".join(out) + "\n"


def reduce(work: Path, record: str, traces: bool = True) -> int:
    records = HERE / "records"
    base = records / f"{record}.row14"
    if list(records.glob(f"{record}.row14.*")):
        raise SystemExit(f"records/{record}.row14.* exists; records are append-only")
    prov = json.loads((work / "provenance.json").read_text())
    if prov.get("exact_esr") is not True:
        raise SystemExit("this run predates exact ESR staging; replay it with its original revision")
    units = index_units(work / "out")
    rows, lines = [], []
    for corner in corners():
        traces_by_esr = {}
        for esr in run.ESRS:
            outer = units.get(deck_id("outer", corner, esr))
            inner = units.get(deck_id("inner", corner, esr))
            traces_by_esr[esr] = outer, inner, read_ops(unit_log(outer)) if outer else {}
        for n, (_, _, esr) in enumerate(corner_points(corner)):
            row, pair = score(corner, n, *traces_by_esr[esr], prov["inner_method"])
            rows.append(row)
            if traces and pair:
                for bench, (_, db, deg) in zip(("outer", "inner"), pair):
                    lines.append(f"{row['id']} {bench}-db " + " ".join(map(repr, db)))
                    lines.append(f"{row['id']} {bench}-deg " + " ".join(map(repr, deg)))
    text = io.StringIO()
    writer = csv.DictWriter(text, FIELDS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    Path(f"{base}.csv").write_text(text.getvalue())
    if traces:
        data = ("\n".join(lines) + "\n").encode()
        with tarfile.open(f"{base}.traces.tar.xz", "w:xz") as tar:
            info = tarfile.TarInfo("traces.txt")
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    note = (f"# Row 14 grid, record {record}\n\nSimulated, schematic level. XCc width x "
            f"{prov['cc_scale']}. PDK {prov['pdk_version']}, netlist sha256 "
            f"`{prov['netlist_sha256']}`. PM >= 45 deg and GM >= 10 dB over every crossing, "
            f"{F_LO:g} Hz to {F_HI:g} Hz, {PER_DECADE} points per decade. "
            f"Direct connection for zero ESR; local loop: {prov['inner_method']}.\n\n")
    Path(f"{base}.md").write_text(note + summarize(rows))
    Path(f"{base}.provenance.json").write_text(json.dumps(prov, indent=1) + "\n")
    print(summarize(rows))
    return sum(r["verdict"] != "pass" for r in rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("run", "stage", "local", "reduce"))
    ap.add_argument("dir", type=Path)
    ap.add_argument("record", nargs="?")
    ap.add_argument("--cc", type=float, default=1.0, choices=(1.0, *run.CC_SCALES))
    ap.add_argument("--wait", type=int, default=600)
    ap.add_argument("--replacement-amp", action="store_true",
                    help="stage the experimental amplifier reviewed at adc9118")
    ap.add_argument("--no-traces", action="store_true", help="do not archive the traces")
    opts = ap.parse_args()
    work = opts.dir.resolve()
    if opts.command == "reduce":
        if not opts.record:
            ap.error("reduce needs a record id")
        sys.exit(1 if reduce(work, opts.record, not opts.no_traces) else 0)
    request = stage(work, opts.cc, run.REPLACEMENT_AMP if opts.replacement_amp else run.NETLIST)
    if opts.command == "run":
        sys.exit(submit(work, request, opts.wait))
    if opts.command == "local":
        run_local(work, request)


if __name__ == "__main__":
    main()
