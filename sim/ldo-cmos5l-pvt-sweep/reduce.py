"""Reduce a campaign's raw outputs (``run.py grid``) to CSVs and a summary.

Loop-gain and PSRR traces are scored by the metrics migrated with the benches
(``ac_metrics.py``). Every limit below is the DRAFT table in the repo README;
nothing is ratified. A miss is reported as a miss.
"""

from __future__ import annotations

import csv
import io
import json
import math
import sys
import tarfile
from pathlib import Path

import run
from ac_metrics import classify_margins as classify_margins  # used by the soft-start reducer
from ac_metrics import classify_margins_rows, loopgain_metrics, psrr_metrics
from dc_metrics import read_wrdata

VOUT, BAND = 1.8, 0.02
DROPOUT_MAX, LINE_MAX, LOADREG_MAX, IQ_MAX = 0.300, 5.0, 1.0, 30e-6
PSRR_1K, PSRR_100K, PM_MIN, GM_MIN = 50.0, 20.0, 45.0, 10.0
CM_REF, CM_NEED, CM_VREF = 0.9, (1.13, 1.27), 1.2
LOAD_NAME = ("0mA", "1mA", "50mA")
COUT_NAME = ("0.33uF", "1uF", "4.7uF")


def at(rows, x):
    row = min(rows, key=lambda r: abs(r[0] - x))
    if abs(row[0] - x) > 1e-3:
        raise ValueError(f"no sample at {x}")
    return row


def dc_row(unit, out: Path) -> dict:
    row = {k: unit[k] for k in ("core", "mos", "res", "temp")}
    sweeps = []
    for n in range(3):
        data = read_wrdata(out / f"dc_l{n}.dat", 6) + read_wrdata(out / f"dc_l{n}b.dat", 6)
        if len(data) < 84:
            raise ValueError(f"{out}: dc_l{n} has {len(data)} rows, expected at least 84")
        sweeps.append(sorted(data, key=lambda r: r[0]))
    for n, load in enumerate(run.LOADS):
        for vin in run.VINS:
            r = at(sweeps[n], vin)
            key = f"{LOAD_NAME[n]}_{vin:.2f}V"
            row[f"vout_{key}"] = r[1]
            row[f"iq_ua_{key}"] = (abs(r[3]) - load) * 1e6
        lo, hi = at(sweeps[n], 2.97)[1], at(sweeps[n], 3.63)[1]
        row[f"line_mv_per_v_{LOAD_NAME[n]}"] = (hi - lo) / 0.66 * 1e3
    for vin in run.VINS:
        a, b = at(sweeps[0], vin)[1], at(sweeps[2], vin)[1]
        row[f"load_reg_pct_{vin:.2f}V"] = (a - b) / a * 100
    row["i_divider_ua"] = abs(at(sweeps[0], 3.30)[5]) * 1e6
    # Dropout, the source bench's definition: lowest VIN, scanning down from
    # 3.63 V, at which VOUT is still >= 0.99 * 1.8 V, minus 1.8 V.
    edge = None
    for r in reversed(sweeps[2]):
        if r[1] < 0.99 * VOUT:
            break
        edge = r[0]
    row["dropout_v_50mA"] = None if edge is None else edge - VOUT
    return row


def lg_rows(unit, out: Path) -> list[dict]:
    rows = []
    for n in range(3):
        for m in range(3):
            path = out / f"loopgain_l{n}_c{m}.dat"
            trace = read_wrdata(path, 4)
            if len(trace) != 201:
                raise ValueError(f"{path}: incomplete trace")
            basic = loopgain_metrics(trace)
            full = classify_margins_rows(trace)
            pm, gm = full["pm"]["value_deg"], full["gm"]["value_db"]
            miss = (pm is not None and pm < PM_MIN) or (gm is not None and gm < GM_MIN) \
                or pm is None
            rows.append({
                **{k: unit[k] for k in ("core", "mos", "res", "temp", "vin", "esr", "cc")},
                "load": LOAD_NAME[n], "cout": COUT_NAME[m],
                "dc_gain_db": basic["dc_gain_db"],
                "ugf_hz": basic["unity_gain_freq_hz"],
                "pm_first_deg": basic["phase_margin_deg"],
                "pm_min_deg": pm, "gm_db": gm, "miss": int(miss),
                "dr0014_pm": full["pm"]["verdict"], "dr0014_gm": full["gm"]["verdict"],
                "crossings_0db": "; ".join(
                    f"{c['freq_hz']:.4g}Hz:{c['margin_deg']:.2f}deg"
                    for c in full["zero_db_crossings"]),
            })
    return rows


def psrr_rows(unit, out: Path) -> list[dict]:
    rows = []
    for n in range(3):
        for m in range(3):
            path = out / f"psrr_l{n}_c{m}.dat"
            trace = read_wrdata(path, 2)
            if len(trace) != 161:
                raise ValueError(f"{path}: incomplete trace")
            rows.append({
                **{k: unit[k] for k in ("core", "mos", "res", "temp", "vin", "esr")},
                "load": LOAD_NAME[n], "cout": COUT_NAME[m], **psrr_metrics(trace)})
    return rows


def cm_rows(unit, out: Path) -> tuple[list[dict], dict]:
    points = []
    for line in (out / "stdout.log").read_text().splitlines() if (out / "stdout.log").is_file() \
            else []:
        words = line.split()
        if words[:1] == ["CM"]:
            vcm, off, tail, idd, vo, gain = map(float, words[1:7])
            points.append({**{k: unit[k] for k in ("mos", "res", "temp", "vin")}, "vcm_v": vcm,
                           "offset_mv": off * 1e3, "tail_v": tail, "idd_ua": idd * 1e6,
                           "out_v": vo, "gain_db": gain})
    if len(points) != len(run.VCM):
        raise ValueError(f"{out}: {len(points)} input points, expected {len(run.VCM)}")
    ref = min(points, key=lambda p: abs(p["vcm_v"] - CM_REF))
    for p in points:
        p["ok"] = int(
            p["gain_db"] >= ref["gain_db"] - 3.0
            and abs(p["offset_mv"] - ref["offset_mv"]) <= 1.0
            and abs(p["idd_ua"] / ref["idd_ua"] - 1) <= 0.05
            and abs(p["out_v"] - (unit["vin"] - 1.0)) <= 0.01)
    # the contiguous passing range around the reference point
    i = points.index(ref)
    lo = hi = i
    while lo > 0 and points[lo - 1]["ok"]:
        lo -= 1
    while hi < len(points) - 1 and points[hi + 1]["ok"]:
        hi += 1
    summary = {**{k: unit[k] for k in ("mos", "res", "temp", "vin")},
               "vcm_ok_min_v": points[lo]["vcm_v"] if ref["ok"] else None,
               "vcm_ok_max_v": points[hi]["vcm_v"] if ref["ok"] else None,
               "gain_db_at_1v2": at([[p["vcm_v"], p["gain_db"]] for p in points], 1.2)[1]}
    summary["covers_1v13_1v27"] = int(
        ref["ok"] and summary["vcm_ok_min_v"] <= CM_NEED[0]
        and summary["vcm_ok_max_v"] >= CM_NEED[1])
    summary["covers_1v2"] = int(
        ref["ok"] and summary["vcm_ok_min_v"] <= CM_VREF <= summary["vcm_ok_max_v"])
    return points, summary


def write_csv(path: Path, rows: list[dict]) -> None:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: (f"{v:.8g}" if isinstance(v, float) else v) for k, v in row.items()})
    with open(path, "x") as handle:   # records are append-only
        handle.write(buf.getvalue())


def where(row) -> str:
    keys = ("mos", "res", "temp", "vin", "load", "cout", "esr", "cc")
    return " ".join(f"{k}={row[k]}" for k in keys if k in row)


def extreme(rows, key, worst) -> str:
    vals = [r for r in rows if r[key] is not None]
    lo, hi = min(vals, key=lambda r: r[key]), max(vals, key=lambda r: r[key])
    w = lo if worst == "min" else hi
    return f"{lo[key]:.4g} .. {hi[key]:.4g} (worst at {where(w)})"


def reduce(work: Path, record: str) -> None:
    """``work`` holds ``units.json``. Every ``report*.json`` / ``klt-report.json``
    in it and in the directories named by ``also.txt`` is a source of results;
    a unit is used from the first report where its deck exited 0. Units with no
    such result are listed as not run, and every table states its own count."""
    units = json.loads((work / "units.json").read_text())
    dirs = [work] + [Path(p) for p in ((work / "also.txt").read_text().split()
                                       if (work / "also.txt").is_file() else [])]
    found, jobs, sources = {}, [], []
    for d in dirs:
        for path in sorted([*d.glob("report*.json"), d / "klt-report.json"]):
            if not path.is_file() or not path.stat().st_size:
                continue
            report = json.loads(path.read_text())
            if "units" not in report:
                continue
            outdir = d / ("out" if path.name == "klt-report.json" else "out-" + path.stem[7:])
            remote = report.get("environment", {}).get("remote") or {}
            used = 0
            for u in report["units"]:
                if u.get("exit_code") == 0 and not u.get("missing_outputs") and u["id"] not in found:
                    found[u["id"]] = (u, outdir, d)
                    used += 1
            jobs.append(f"`{remote.get('job_id')}` ({used} units used, job state "
                        f"{remote.get('state')}, worker ngspice "
                        f"{report.get('environment', {}).get('engine_version')})")
            sources.append(path)
    dc, lg, psrr, cm, cmsum, missing = [], [], [], [], [], []
    for unit in units:
        uid = unit["id"]
        if uid not in found:
            missing.append(uid)
            continue
        done, outdir, _ = found[uid]
        out = outdir / uid
        if unit["bench"] == "dcsweep":
            dc.append(dc_row(unit, out))
        elif unit["bench"] == "loopgain":
            lg += lg_rows(unit, out)
        elif unit["bench"] == "psrr":
            psrr += psrr_rows(unit, out)
        else:
            if not (out / "stdout.log").is_file():
                (out / "stdout.log").write_text((outdir / done["stdout"]).read_text())
            points, summary = cm_rows(unit, out)
            cm += points
            cmsum.append(summary)

    records = run.HERE / "records"
    records.mkdir(exist_ok=True)
    for name, rows in (("dc", dc), ("loopgain", lg), ("psrr", psrr), ("cm-points", cm),
                       ("cm-range", cmsum)):
        if rows:
            write_csv(records / f"{record}.{name}.csv", rows)

    new = lambda rows: [r for r in rows if r["core"] == "redrawn"]
    ndc, nlg, npsrr = new(dc), new(lg), new(psrr)
    main = [r for r in nlg if r["cc"] == 1.0]
    total = {}
    for u in units:
        have = total.setdefault(u["group"], [0, 0])
        have[0] += u["id"] in found
        have[1] += 1
    lines = [f"# {record} -- summary tables (generated by reduce.py)", "",
             "**Simulated**, schematic level. Draft limits from the repo README; "
             "nothing is ratified.", "", "Jobs: " + "; ".join(jobs) + ".", "",
             "Coverage (units with a result / units planned): " +
             ", ".join(f"{k} {a}/{b}" for k, (a, b) in total.items()) +
             f". **{len(missing)} of {len(units)} planned units have no result** "
             + (f"(listed in `{record}.not-run.txt`)." if missing else "(none missing)."), "",
             "## DC, redrawn core (5 MOS x 3 res x 3 temp planned)", "",
             "| quantity | limit (draft) | min .. max | misses |", "|---|---|---|---|"]

    def line(label, keys, limit, bad_if, worst="max", rows=ndc):
        flat = [{**{k: r[k] for k in ("mos", "res", "temp")}, "v": r[key], "cout": key}
                for r in rows for key in keys]
        misses = sum(1 for f in flat if f["v"] is None or bad_if(f["v"]))
        vals = [f for f in flat if f["v"] is not None]
        if not vals:
            lines.append(f"| {label} | {limit} | not run | - |")
            return
        lo, hi = min(vals, key=lambda f: f["v"]), max(vals, key=lambda f: f["v"])
        w = lo if worst == "min" else hi
        lines.append(f"| {label} | {limit} | {lo['v']:.6g} .. {hi['v']:.6g} "
                     f"(worst: {w['mos']} {w['res']} {w['temp']}C {w['cout']}) "
                     f"| {misses}/{len(flat)} |")

    cond = [f"{load}_{vin:.2f}V" for load in LOAD_NAME for vin in run.VINS]
    line("VOUT (V), 0/1/50 mA, 3 supplies", [f"vout_{c}" for c in cond], "1.764 .. 1.836",
         lambda v: abs(v - VOUT) > BAND * VOUT)
    line("Iq (uA), no load, 3 supplies", [f"iq_ua_0mA_{v:.2f}V" for v in run.VINS], "< 30",
         lambda v: v >= IQ_MAX * 1e6)
    line("Iq (uA), 50 mA, 3 supplies", [f"iq_ua_50mA_{v:.2f}V" for v in run.VINS], "< 30",
         lambda v: v >= IQ_MAX * 1e6)
    for load in LOAD_NAME:
        line(f"line reg (mV/V), {load}", [f"line_mv_per_v_{load}"], "< 5",
             lambda v: abs(v) >= LINE_MAX)
    line("load reg 0-50 mA (%)", [f"load_reg_pct_{v:.2f}V" for v in run.VINS], "< 1",
         lambda v: abs(v) >= LOADREG_MAX)
    line("dropout at 50 mA (V): VIN at VOUT = 1.782 V, minus 1.8 V", ["dropout_v_50mA"], "< 0.3",
         lambda v: v >= DROPOUT_MAX)
    line("divider current (uA), 3.30 V", ["i_divider_ua"], "(inside Iq)", lambda v: False)

    lines += ["", "## Loop gain, redrawn core, nominal Cc (every figure states load / C / ESR)", "",
              "PM = smallest margin over **all** 0 dB crossings to 10 GHz; GM = smallest over "
              "all critical-phase crossings. Miss = PM < 45 deg or GM < 10 dB.", "",
              "### The source's point: 1 mA, 1 uF, ESR 0", "",
              "| VIN | points | PM min .. max (deg) | GM min .. max (dB) | misses |",
              "|---|---|---|---|---|"]

    def span(rows, key):
        v = [r[key] for r in rows if r[key] is not None]
        return f"{min(v):.2f} .. {max(v):.2f}" if v else "none"

    for vin in run.VINS:
        s = [r for r in main if r["vin"] == vin and r["load"] == "1mA" and r["cout"] == "1uF"
             and r["esr"] == 0.0]
        lines.append(f"| {vin:.2f} | {len(s)}/45 | {span(s, 'pm_min_deg')} | {span(s, 'gm_db')} "
                     f"| {sum(r['miss'] for r in s)} |")
    lines += ["", "### Stability window (135 PVT x supply points planned per row; the count run is the misses denominator)", "",
              "| load | C | ESR (ohm) | PM min .. max | GM min .. max | DC gain min (dB) | misses |",
              "|---|---|---|---|---|---|---|"]
    for load in LOAD_NAME:
        for cout in COUT_NAME:
            for esr in run.ESRS:
                s = [r for r in main if (r["load"], r["cout"], r["esr"]) == (load, cout, esr)]
                if not s:
                    lines.append(f"| {load} | {cout} | {esr} | not run | - | - | - |")
                    continue
                lines.append(
                    f"| {load} | {cout} | {esr} | {span(s, 'pm_min_deg')} | {span(s, 'gm_db')} "
                    f"| {min(r['dc_gain_db'] for r in s):.2f} | {sum(r['miss'] for r in s)}/{len(s)} |")
    counts = {}
    for r in main:
        k = f"PM {r['dr0014_pm']}, GM {r['dr0014_gm']}"
        counts[k] = counts.get(k, 0) + 1
    lines += ["", "Source DR-0014 classification of the same traces (it also demands that the "
              "trace end 10 dB under unity): " +
              "; ".join(f"{k}: {v}" for k, v in sorted(counts.items())) + "."]

    if any(r["cc"] != 1.0 for r in nlg):
        lines += ["", "## Compensation capacitor value sweep (XCc width; its model has no corners)", "",
                  "ESR 0, VIN 3.30 V, 45 points planned per cell. Entry: worst PM deg / worst GM dB / misses/points run.",
                  "", "| load | C | 0.8 | 0.9 | 1.0 | 1.1 | 1.2 |", "|---|---|---|---|---|---|---|"]
        for load in LOAD_NAME:
            for cout in COUT_NAME:
                cells = []
                for cc in (0.8, 0.9, 1.0, 1.1, 1.2):
                    s = [r for r in nlg if (r["load"], r["cout"], r["esr"], r["vin"], r["cc"])
                         == (load, cout, 0.0, 3.30, cc)]
                    pm = [r["pm_min_deg"] for r in s if r["pm_min_deg"] is not None]
                    gm = [r["gm_db"] for r in s if r["gm_db"] is not None]
                    cells.append(f"{min(pm):.1f} / {min(gm):.1f} / {sum(r['miss'] for r in s)}/{len(s)}"
                                 if pm and gm else "n/a")
                lines.append(f"| {load} | {cout} | " + " | ".join(cells) + " |")

    if npsrr:
        lines += ["", "## PSRR, redrawn core", "",
                  "| load | C | ESR | 1 kHz min (dB, > 50) | misses | 100 kHz min (dB, > 20) | misses |",
                  "|---|---|---|---|---|---|---|"]
        for load in LOAD_NAME:
            for cout in COUT_NAME:
                for esr in run.ESRS:
                    s = [r for r in npsrr if (r["load"], r["cout"], r["esr"]) == (load, cout, esr)]
                    if not s:
                        lines.append(f"| {load} | {cout} | {esr} | not run | - | - | - |")
                        continue
                    lines.append(
                        f"| {load} | {cout} | {esr} | {min(r['psrr_db_1khz'] for r in s):.2f} | "
                        f"{sum(r['psrr_db_1khz'] <= PSRR_1K for r in s)}/{len(s)} | "
                        f"{min(r['psrr_db_100khz'] for r in s):.2f} | "
                        f"{sum(r['psrr_db_100khz'] <= PSRR_100K for r in s)}/{len(s)} |")

    n_cm = sum(u["bench"] == "cminput" for u in units)
    res_run = sorted({r["res"] for r in cmsum})
    lines += ["", f"## Amplifier input range ({n_cm} points planned: MOS x res x temp x supply; "
              f"resistor corners with a result: {', '.join(res_run) or 'none'})", ""]
    if cmsum:
        lines += ["Sweep 0.30 .. 2.40 V in 0.05 V steps. A step passes if, against 0.90 V: gain "
                  "within 3 dB, systematic offset within 1 mV, supply current within 5 %, "
                  "output (at supply - 1.0 V) within 10 mV. The range is the contiguous "
                  "passing run around 0.90 V.", "",
                  f"- points whose passing range covers 1.2 V: "
                  f"{sum(r['covers_1v2'] for r in cmsum)}/{len(cmsum)} run",
                  f"- points whose passing range covers 1.13 .. 1.27 V: "
                  f"{sum(r['covers_1v13_1v27'] for r in cmsum)}/{len(cmsum)} run",
                  f"- highest passing input (V): {extreme(cmsum, 'vcm_ok_max_v', 'min')}",
                  f"- lowest passing input (V): {extreme(cmsum, 'vcm_ok_min_v', 'max')}",
                  f"- amplifier gain at 1.2 V (dB): {extreme(cmsum, 'gain_db_at_1v2', 'min')}"]
    else:
        lines.append("Not run.")

    if any(r["core"] == "inherited" for r in dc + lg + psrr):
        lines += ["", "## Before / after: inherited core (0.9 V) vs redrawn (1.2 V)", "",
                  "Only the units with a result on both sides are paired. VIN 3.30 V, ESR 0, "
                  "1 uF.", "",
                  "| quantity | pairs | redrawn - inherited, per point (min .. max) |", "|---|---|---|"]

        def pair(label, rows, key):
            ident = lambda r: (r["mos"], r["res"], r["temp"])
            base = {ident(r): r[key] for r in rows if r["core"] == "inherited"}
            d = [r[key] - base[ident(r)] for r in rows
                 if r["core"] == "redrawn" and ident(r) in base
                 and r[key] is not None and base[ident(r)] is not None]
            lines.append(f"| {label} | {len(d)} | " +
                         (f"{min(d):+.3f} .. {max(d):+.3f} |" if d else "not run |"))

        pair("Iq no load (uA)", dc, "iq_ua_0mA_3.30V")
        pair("divider current (uA)", dc, "i_divider_ua")
        pair("dropout 50 mA (V)", dc, "dropout_v_50mA")
        for load in LOAD_NAME:
            a = [r for r in lg if r["cc"] == 1.0 and
                 (r["load"], r["cout"], r["esr"], r["vin"]) == (load, "1uF", 0.0, 3.30)]
            for key, label in (("dc_gain_db", "DC gain (dB)"), ("pm_min_deg", "PM (deg)"),
                               ("gm_db", "GM (dB)")):
                pair(f"{label}, {load}", a, key)
            b = [r for r in psrr if
                 (r["load"], r["cout"], r["esr"], r["vin"]) == (load, "1uF", 0.0, 3.30)]
            pair(f"PSRR 1 kHz (dB), {load}", b, "psrr_db_1khz")
            pair(f"PSRR 100 kHz (dB), {load}", b, "psrr_db_100khz")

    with open(records / f"{record}.summary.md", "x") as handle:
        handle.write("\n".join(lines) + "\n")
    raw = records / f"{record}.raw.tar.gz"
    with tarfile.open(raw, "x:gz", compresslevel=6) as tar:
        for name in ("units.json", "provenance.json"):
            tar.add(work / name, arcname=name)
        for path in sources:
            tar.add(path, arcname=f"{path.parent.name}/{path.name}")
        for unit in units:
            if unit["id"] in found:
                _, outdir, d = found[unit["id"]]
                tar.add(d / f"{unit['id']}.spice", arcname=f"decks/{unit['id']}.spice")
                for path in sorted((outdir / unit["id"]).rglob("*")):
                    if path.suffix == ".dat" or path.name == "stdout.log":
                        tar.add(path, arcname=f"out/{unit['id']}/{path.name}")
        for path in sorted(work.glob("*cc*.spice")):
            if path.name.startswith(("redrawn_", "inherited_")):
                tar.add(path, arcname=f"decks/{path.name}")
    if missing:
        with open(records / f"{record}.not-run.txt", "x") as handle:
            handle.write("\n".join(missing) + "\n")
    print("\n".join(lines))
    print(f"raw: {raw.stat().st_size / 1e6:.1f} MB")
