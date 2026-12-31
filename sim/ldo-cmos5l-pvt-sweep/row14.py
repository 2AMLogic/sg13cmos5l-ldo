#!/usr/bin/env python3
"""Row 14 (stability) over the full nominal grid of the committed core (#27).

    row14.py run <dir> [--cc 0.8] [--wait 600]   # stage, then klt sim on the batch fleet
    row14.py stage <dir> [--cc 0.8]              # decks and request.json only
    row14.py local <dir> [--cc 0.8]              # stage, then ngspice here, one deck at a time
    row14.py reduce <dir> <record-id>            # records/<record-id>.row14.*

One campaign is 135 PVT/supply corners x {0, 1, 50 mA} x {0.33, 1, 4.7 uF} x
ESR {0, 0.5 ohm} = 2,430 points of the committed netlist. Every corner has two
decks:

  outer  the regulator loop broken at FB, by Middlebrook double injection (a
         series voltage and a shunt current, two AC analyses), so the loading
         at the break is accounted for: T = (Tv*Ti - 1) / (Tv + Ti + 2).
  inner  the one local loop inside the amplifier (pass gate -> load sense ->
         follower current -> pass gate), broken at the sense gate with the
         outer loop closed at DC and open at AC.

The verdict is ac_metrics.classify_margins_trace (PM 45 deg, GM 10 dB, every
crossing, -10 dB non-rising ceiling). Anything but "pass" is a miss.
"""

from __future__ import annotations

import argparse
import csv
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
SENSE_LINE = "XMsns S OUT VDD VDD "
#: Regulating DC point: rows 2a's +-2 % window, on VOUT and on FB.
REGULATION = 0.02
LOAD_TOL_A = 1e-9
OP = ("vout", "fb", "eaout", "x", "z", "iload", "ivin")


def points() -> list[tuple[float, float, float]]:
    return [(load, cout, esr) for load in run.LOADS for cout in run.COUTS for esr in run.ESRS]


def corners() -> list[tuple[str, str, int, float]]:
    return [(mos, res, temp, vin) for mos in run.MOS for res in run.RES
            for temp in run.TEMPS for vin in run.VINS]


def corner_id(mos: str, res: str, temp: int, vin: float) -> str:
    return f"{mos}-{res}-{temp}c-{round(vin * 100)}"


def inner_netlist(text: str) -> str:
    """The netlist with a 0 V source in the sense transistor's gate lead."""
    if text.count(SENSE_LINE) != 1:
        raise SystemExit("core netlist changed: XMsns line not found exactly once")
    return text.replace(SENSE_LINE, "Vsg OUT SG 0 ac 1\nXMsns S SG VDD VDD ")


def render(bench: str, corner: tuple, netlist: str, pdk) -> tuple[str, list[str]]:
    mos, res, temp, vin = corner
    body = run.core_body(run.NETLIST).splitlines()
    at = body.index("Vbreak FB FBAMP 0 ac 1")
    if bench == "outer":
        # Vsense carries the current into the amplifier input.
        body[at] = "Vbreak FB FBAMP 0 ac 1\nVsense FBAMP FBG 0\nIinj 0 FBAMP dc 0 ac 0"
        body = [line.replace("Xamp FBAMP ", "Xamp FBG ") for line in body]
    else:
        body[at] = "Lopen FB FBAMP 1e9\nCopen FBAMP 0 1"
    control = ["set num_threads=1", "set numdgt=12",
               *[f"pre_osdi osdi/{p.name}" for p in pdk.osdi]]
    outputs = []
    for n, (load, cout, esr) in enumerate(points()):
        name = f"{bench}_{n:02d}.dat"
        outputs.append(name)
        control += [f"alter iload dc = {load!r}", f"alter cout = {cout!r}",
                    f"alter resr = {esr or 1e-6!r}", "op"]
        if bench == "outer":
            control += [
                "let iq = -i(vin) - i(vload)",
                "echo OP " + str(n) + " $&v(vout) $&v(fb) $&v(eaout) $&v(xamp.x) $&v(xamp.z)"
                " $&i(vload) $&iq",
                "alter @vbreak[acmag] = 1", "alter @iinj[acmag] = 0", AC,
                "let tv = -v(fb)/v(fbamp)",
                "alter @vbreak[acmag] = 0", "alter @iinj[acmag] = 1", AC,
                "let ti = -i(vbreak)/i(vsense)",
                # ``destroy all`` below restarts plot numbering, so tv is in ac1.
                "let lg = (ac1.tv*ti - 1)/(ac1.tv + ti + 2)"]
        else:
            control += [AC, "let lg = -v(eaout)/v(xamp.sg)"]
        control += ["let lg_db = db(lg)", "let lg_deg = ph(lg)*180/3.14159265358979",
                    f"wrdata {name} lg_db lg_deg", "destroy all"]
    # ESR = 0 is 1 uohm: ``alter`` cannot remove the resistor between points.
    deck = "\n".join([
        f"* row 14 {bench}: {corner_id(*corner)}; rendered by row14.py",
        f'.lib "models/cornerMOShv.lib" mos_{mos}',
        f'.lib "models/cornerRES.lib" res_{res}',
        '.lib "models/cornerCAP.lib" cap_typ',
        f".options temp={temp} tnom=27",
        f'.include "{netlist}"',
        f"Vin VIN 0 dc {vin:.2f}", f"Vref VREF 0 dc {VREF} ac 0", "Ibias IBIAS 0 dc 2u",
        "Vload VOUT VLOAD 0", "Iload VLOAD 0 dc 0", "Cout VOUT COUTN 1u", "Resr COUTN 0 1e-6",
        "Vgnd VSS 0 dc 0", *body, "Ven EN VIN dc 0",
        ".control", *control, ".endc", ".end", ""])
    return deck, outputs


def stage(work: Path, cc: float) -> Path:
    pdk = pdk_mod.find_pdk(SIM)
    pins = toolchain.load_pins(SIM)
    if pdk.version != pins["pdk_version"]:
        raise SystemExit(f"PDK {pdk.version} is not the pin {pins['pdk_version']}")
    for sub, files in (("models", pdk.model_closure()), ("osdi", pdk.osdi)):
        (work / sub).mkdir(parents=True, exist_ok=True)
        for source in files:
            (work / sub / source.name).write_bytes(source.read_bytes())
    text = run.scale_cc_width(run.NETLIST.read_text(), cc)
    (work / "outer.spice").write_text(text)
    (work / "inner.spice").write_text(inner_netlist(text))
    inputs = [{"path": f"osdi/{p.name}", "name": f"osdi/{p.name}"} for p in pdk.osdi]
    decks = []
    for corner in corners():
        for bench in ("outer", "inner"):
            uid = f"{bench}-{corner_id(*corner)}"
            deck, outputs = render(bench, corner, f"{bench}.spice", pdk)
            (work / f"{uid}.spice").write_text(deck)
            decks.append({"id": uid, "deck": f"{uid}.spice", "inputs": inputs,
                          "outputs": outputs, "timeout_s": 600})
    (work / "provenance.json").write_text(json.dumps(
        {"pdk_version": pdk.version, "cc_scale": cc, "netlist_sha256": sha256(run.NETLIST),
         "file_sha256": pdk.file_hashes()}, indent=1) + "\n")
    request = work / "request.json"
    request.write_text(json.dumps(
        {"engine": "ngspice", "models": {"pdk": "ihp-sg13g2"},
         "options": {"max_workers": 16}, "batch": {"job_timeout_s": 3600},
         "decks": decks}, indent=1) + "\n")
    return request


def sha256(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
    if not (math.isclose(rows[0][0], F_LO) and math.isclose(rows[-1][0], F_HI)):
        raise ValueError(f"{path}: wrong sweep limits")
    return (frequencies(), [round(r[1], 4) for r in rows], [round(r[3], 3) for r in rows])


def frequencies() -> list[float]:
    return [F_LO * 10 ** (k / PER_DECADE) for k in range(N_FREQ)]


def op_ok(op: dict, vin: float, load: float) -> bool:
    return (abs(op["vout"] / 1.8 - 1) <= REGULATION and abs(op["fb"] / VREF - 1) <= REGULATION
            and 0.0 < op["eaout"] < vin and abs(op["iload"] - load) <= LOAD_TOL_A)


def read_ops(log: str) -> dict[int, dict]:
    out = {}
    for line in log.splitlines():
        words = line.split()
        if words[:1] == ["OP"] and len(words) == 2 + len(OP):
            out[int(words[1])] = dict(zip(OP, map(float, words[2:])))
    return out


def find_unit(out: Path, uid: str) -> Path | None:
    hits = [p for p in out.rglob(uid) if p.is_dir()]
    return hits[0] if len(hits) == 1 else None


def unit_log(unit: Path) -> str:
    """Standard output: ``stdout.bin`` from the fleet, ``stdout.log`` locally."""
    return "".join(p.read_text(errors="replace") for p in sorted(unit.glob("stdout*")))


def score(corner: tuple, n: int, outer: Path | None, inner: Path | None, ops: dict,
          ceiling: float = F_HI) -> tuple[dict, tuple | None]:
    mos, res, temp, vin = corner
    load, cout, esr = points()[n]
    row = {"id": f"{corner_id(*corner)}-{n:02d}", "mos": mos, "res": res, "temp_c": temp,
           "vin_v": vin, "load_a": load, "cout_f": cout, "esr_ohm": esr}
    try:
        op = ops[n]
        trace = read_trace(outer / f"outer_{n:02d}.dat")
        local = read_trace(inner / f"inner_{n:02d}.dat")
    except (KeyError, OSError, TypeError, ValueError) as exc:
        row.update(verdict="invalid", reasons=f"{type(exc).__name__}: {exc}"[:200])
        return row, None
    kept = sum(freq <= ceiling * (1 + 1e-9) for freq in trace[0])
    m = ac_metrics.classify_margins_trace(*(axis[:kept] for axis in trace))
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
    row["pm_verdict"], row["gm_verdict"] = m["pm"]["verdict"], m["gm"]["verdict"]
    row["reasons"] = ";".join(sorted(set(m["pm"]["reasons"] + m["gm"]["reasons"])))
    ok = (row["op_ok"] and row["pm_verdict"] == row["gm_verdict"] == "pass"
          and row["inner_max_db"] < 0.0)
    row["verdict"] = "pass" if ok else "miss"
    return row, trace


FIELDS = ["id", "mos", "res", "temp_c", "vin_v", "load_a", "cout_f", "esr_ohm", *OP, "op_ok",
          "dc_gain_db", "unity_crossings_hz_margindeg", "critical_crossings_hz_gaindb", "pm_deg",
          "gm_db", "ceiling_gain_db", "ceiling_non_increasing", "gm_above_ceiling_bound_db",
          "inner_max_db", "pm_verdict", "gm_verdict", "reasons", "verdict"]


def summarize(rows: list[dict], ceiling: float = F_HI) -> str:
    valid = [r for r in rows if r["verdict"] != "invalid"]
    count = {v: sum(r["verdict"] == v for r in rows) for v in ("pass", "miss", "invalid")}
    out = [f"Points: {len(rows)} ({len({r['id'] for r in rows})} unique); "
           f"pass {count['pass']}, miss {count['miss']}, invalid or missing {count['invalid']}.", ""]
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
            f"Ceiling ({ceiling:g} Hz) loop gain at most {worst(valid, 'ceiling_gain_db', max):.1f} dB; "
            f"non-rising over the last decade at "
            f"{sum(r['ceiling_non_increasing'] for r in valid)} of {len(valid)} points.",
            f"Points with no critical-phase crossing: "
            f"{sum(not r['critical_crossings_hz_gaindb'] for r in valid)}."]
    for load in run.LOADS:
        vals = [float(r["ivin"]) for r in valid if r["load_a"] == load]
        out.append(f"V_IN current less load at {load * 1e3:g} mA: "
                   f"{min(vals) * 1e6:.1f} to {max(vals) * 1e6:.1f} uA.")
    return "\n".join(out) + "\n"


def reduce(work: Path, record: str, traces: bool = True, ceiling: float = F_HI) -> int:
    records = HERE / "records"
    base = records / f"{record}.row14"
    if list(records.glob(f"{record}.row14.*")):
        raise SystemExit(f"records/{record}.row14.* exists; records are append-only")
    prov = json.loads((work / "provenance.json").read_text())
    rows, lines = [], []
    for corner in corners():
        outer = find_unit(work / "out", f"outer-{corner_id(*corner)}")
        inner = find_unit(work / "out", f"inner-{corner_id(*corner)}")
        ops = read_ops(unit_log(outer)) if outer else {}
        for n in range(len(points())):
            row, trace = score(corner, n, outer, inner, ops, ceiling)
            rows.append(row)
            if trace:
                lines.append(f"{row['id']} db " + " ".join(map(repr, trace[1])))
                lines.append(f"{row['id']} deg " + " ".join(map(repr, trace[2])))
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
            f"{F_LO:g} Hz to {ceiling:g} Hz, {PER_DECADE} points per decade.\n\n")
    Path(f"{base}.md").write_text(note + summarize(rows, ceiling))
    Path(f"{base}.provenance.json").write_text(json.dumps(prov, indent=1) + "\n")
    print(summarize(rows, ceiling))
    return sum(r["verdict"] != "pass" for r in rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("run", "stage", "local", "reduce"))
    ap.add_argument("dir", type=Path)
    ap.add_argument("record", nargs="?")
    ap.add_argument("--cc", type=float, default=1.0, choices=(1.0, *run.CC_SCALES))
    ap.add_argument("--wait", type=int, default=600)
    ap.add_argument("--ceiling-hz", type=float, default=F_HI,
                    help="read each trace only up to this frequency (see ROW14.md)")
    ap.add_argument("--no-traces", action="store_true", help="do not archive the traces")
    opts = ap.parse_args()
    work = opts.dir.resolve()
    if opts.command == "reduce":
        if not opts.record:
            ap.error("reduce needs a record id")
        sys.exit(1 if reduce(work, opts.record, not opts.no_traces, opts.ceiling_hz) else 0)
    request = stage(work, opts.cc)
    if opts.command == "run":
        sys.exit(submit(work, request, opts.wait))
    if opts.command == "local":
        run_local(work, request)


if __name__ == "__main__":
    main()
