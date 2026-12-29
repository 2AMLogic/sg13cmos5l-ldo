"""Raw outputs to records/, judged against LIMITS.md.

A unit with no usable output is listed as not run, never dropped.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import run
import startup_eval

HERE = Path(__file__).resolve().parent
PEAK_HI = startup_eval.BAND_HI
VSG_MAX, MONO_TOL = 3.3, 1e-3
TRAMP_RANGE = (150e-6, 600e-6)
IQ_MAX_UA, VOUT_ERR_MAX_V = 30.0, 1e-3
TRACE_COLS = ("t", "vin", "en", "vout", "eaout", "ivin", "ssr")
sys.path.append(str(run.SIM / "ldo-cmos5l-pvt-sweep"))  # ac_metrics
sweep_reduce = run._load("pvt_reduce", run.SIM / "ldo-cmos5l-pvt-sweep/reduce.py")


def found_units(work: Path, manifest: str) -> tuple[dict, list[str]]:
    """unit id -> output directory, from every klt report under work/out.

    Only a submission whose receipt names this staged manifest is read.
    """
    found, jobs = {}, []
    reports = []
    for receipt in sorted((work / "out").glob(f"*/{run.RECEIPT}")):
        if receipt.read_text().strip() == manifest:
            reports += receipt.parent.rglob("*.json")
    for report in sorted(reports):
        try:
            data = json.loads(report.read_text())
        except ValueError:
            continue
        if not isinstance(data, dict) or "units" not in data:
            continue
        env = data.get("environment") or {}
        job = (env.get("remote") or {}).get("job_id")
        for unit in data["units"]:
            rel = unit.get("stdout")
            if rel and unit.get("exit_code") == 0 and not unit.get("missing_outputs") \
                    and (report.parent / rel).is_file():
                found[unit["id"]] = (report.parent / rel).parent
        if job:
            jobs.append(f"{job} (ngspice {env.get('engine_version')})")
    return found, sorted(set(jobs))


def read_trace(path: Path) -> dict:
    with open(path) as f:
        f.readline()
        rows = [[float(w) for w in line.split()] for line in f if line.strip()]
    return {name: list(col) for name, col in zip(TRACE_COLS, zip(*rows))}


def seconds(word: str) -> float:
    scale = {"m": 1e-3, "u": 1e-6}.get(word[-1])
    return float(word[:-1]) * scale if scale else float(word)


def en_profile(unit: dict) -> tuple[list[tuple[float, float]], float]:
    """The EN PWL points and stop time the unit's deck was rendered with."""
    pwl, tstop = run.PROFILES[unit["profile"]]
    words = pwl.split()
    return ([(seconds(t), unit["vin"] if v == "V" else float(v))
             for t, v in zip(words[::2], words[1::2])], seconds(tstop))


def expected_edges(points: list[tuple[float, float]]) -> list[tuple[str, float]]:
    """EN = VIN/2 crossings of the PWL (every transition is full swing)."""
    return [("rise" if b > a else "fall", (s + t) / 2)
            for (s, a), (t, b) in zip(points, points[1:]) if a != b]


def trace_problems(unit: dict, tr: dict) -> list[str]:
    """Why this trace is not the run the unit specifies ([] if it is)."""
    bad = startup_eval.validate_trace(tr, startup_eval.Config())
    if bad:
        return bad
    t, en = tr["t"], tr["en"]
    points, tstop = en_profile(unit)
    cap = seconds(unit["dt"]) * startup_eval.Config().dt_slack
    out = []
    want, got = expected_edges(points), startup_eval.en_edges(tr)
    if [k for k, _ in got] != [k for k, _ in want] \
            or any(abs(a - b) > 10e-9 for (_, a), (_, b) in zip(got, want)):
        out.append(f"EN edges are not those of profile {unit['profile']}")
    times = [p[0] for p in points]
    levels = [p[1] for p in points]
    if any(abs(v - (levels[-1] if x >= times[-1]
                    else startup_eval._interp(times, levels, x))) > 0.05
           for x, v in zip(t, en)):
        out.append(f"EN levels are not those of profile {unit['profile']}")
    if t[0] > cap or t[-1] < tstop - cap:
        out.append(f"trace does not cover 0 to {tstop:g} s")
    gap = max(b - a for a, b in zip(t, t[1:]))
    if gap > cap:
        out.append(f"sample gap {gap:.6g} s exceeds the {unit['dt']} step cap")
    return out


def ramp_time(tr: dict, enable: float, disable: float) -> float | None:
    """SSR 10 to 90 % of 1.2 V, divided by 0.8. Both crossings must happen,
    in order, within the first enable window."""
    t, y = tr["t"], tr["ssr"]
    i0 = next((i for i, x in enumerate(t) if x >= enable), len(t))
    lo = startup_eval._cross_up(t, y, 0.12, i0)
    hi = lo and startup_eval._cross_up(t, y, 1.08, lo[1])
    if not hi or not lo[0] < hi[0] <= disable:
        return None
    return (hi[0] - lo[0]) / 0.8


def drop_after_minimum(tr: dict, edge: float) -> float:
    seg = [v for t, v in zip(tr["t"], tr["vout"]) if t >= edge]
    low = seg.index(min(seg))
    return startup_eval._excursion(seg[low:], len(seg) - low - 1)


def startup_row(unit: dict, tr: dict) -> dict:
    problems = trace_problems(unit, tr)
    res = startup_eval.evaluate(
        tr, startup_eval.Config(max_dt_s=seconds(unit["dt"])))
    quick = unit["profile"] == "off5us"
    reasons = problems + res["reasons"]
    edges = [when for _, when in res.get("en_edges", [])]
    after_min = None
    if quick and len(edges) == 3:
        after_min = drop_after_minimum(tr, edges[2])
        reasons = [r for r in reasons if not r.startswith("reen_downward")]
        if after_min > MONO_TOL:
            reasons.append(f"reen_drop after minimum {after_min * 1e3:.3f} mV > 1 mV")
    ss = unit["core"] == "ss"
    points = en_profile(unit)[0]
    (_, enable), (_, disable) = expected_edges(points)[:2]
    tramp = ramp_time(tr, enable, disable) if ss and not problems else None
    bound = None
    if tramp:
        bound = 1.25 * (unit["cout"] * 1.8 / tramp + unit["load"]) + 1e-3
    off = [r for r in reasons if r.startswith("off-state")]
    vsg = [res.get("start_max_vsg_pass_v"), res.get("reen_max_vsg_pass_v")]
    ipk = [res.get("start_peak_supply_current_a"), res.get("reen_peak_supply_current_a")]
    clause = {
        "trace": not problems,
        "start": res["verdict"] != "insufficient" and not any(r.startswith("start_") for r in reasons),
        "reen": "reen_final_vout_v" in res and not any(r.startswith("reen_") for r in reasons),
        "vsg": None not in vsg and max(vsg) <= VSG_MAX,
    }
    if ss:
        clause["current"] = bound is not None and None not in ipk and max(ipk) <= bound
        clause["ramp"] = tramp is not None and TRAMP_RANGE[0] <= tramp <= TRAMP_RANGE[1]
    row = {
        **{k: unit[k] for k in ("core", "css", "mos", "res", "temp", "vin")},
        "load_ma": unit["load"] * 1e3, "cout_uf": unit["cout"] * 1e6, "esr_ohm": unit["esr"],
        "verdict": "pass" if all(clause.values()) and res["verdict"] != "insufficient" else "fail",
        "failed_clauses": " ".join(k for k, ok in clause.items() if not ok),
        "off_state_over_50mv": int(bool(off)),
    }
    for pre in ("start", "reen"):
        for key in ("vout_at_enable_v", "peak_vout_v", "final_vout_v", "settle_time_s",
                    "max_down_excursion_v", "max_vsg_pass_v", "peak_supply_current_a"):
            row[f"{pre}_{key}"] = res.get(f"{pre}_{key}")
    row.update({"reen_drop_after_min_v": after_min, "tramp_s": tramp, "current_bound_a": bound,
                "max_vsg_whole_run_v": max(v - e for v, e in zip(tr["vin"], tr["eaout"])),
                "off_vout_max_v": res.get("off_vout_max_v"), "reasons": "; ".join(reasons)})
    return row


def dc_row(unit: dict, text: str) -> dict:
    vals = {}
    for name in ("v(outc)", "v(outs)", "iqc", "iqs", "ssr"):
        m = re.search(rf"(?m)^{re.escape(name)} = (\S+)", text)
        if not m:
            raise ValueError(f"{unit['id']}: no {name}")
        vals[name] = float(m.group(1))
    return {**{k: unit[k] for k in ("mos", "res", "temp", "vin")}, "load_ma": unit["load"] * 1e3,
            "vout_without_v": vals["v(outc)"], "vout_with_v": vals["v(outs)"],
            "error_uv": (vals["v(outs)"] - vals["v(outc)"]) * 1e6,
            "iq_without_ua": vals["iqc"] * 1e6, "iq_with_ua": vals["iqs"] * 1e6,
            "ssr_v": vals["ssr"]}


def reserve_record(out: Path, record: str) -> Path:
    """Claim a record id before any member is written; return its summary.

    Records are append-only: an id with any file already there is refused.
    """
    if not re.fullmatch(r"[A-Za-z0-9_-]+", record):
        raise SystemExit(f"record id {record!r}: use letters, digits, - and _")
    taken = sorted(p.name for p in out.glob(f"{record}.*"))
    if taken:
        raise SystemExit(f"record {record} already exists: {', '.join(taken)}")
    summary = out / f"{record}.summary.md"
    summary.touch(exist_ok=False)  # atomic against a concurrent reduce
    return summary


def write_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "x", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        for row in rows:
            w.writerow({k: (f"{v:.7g}" if isinstance(v, float) else v) for k, v in row.items()})


def span(rows: list[dict], key: str, scale: float = 1.0, fmt: str = ".4g") -> str:
    vals = [r[key] * scale for r in rows if r.get(key) is not None]
    if not vals:
        return "-"
    lo, hi = format(min(vals), fmt), format(max(vals), fmt)
    return lo if lo == hi else f"{lo} to {hi}"


def startup_tables(name: str, rows: list[dict]) -> list[str]:
    out = [f"## {name}", ""]
    groups = {}
    for r in rows:
        label = {"ss": "with soft start", "c": "control (no soft start)"}[r["core"]]
        if r["css"] != 1.0:
            label += f", Css x {r['css']}"
        groups.setdefault(label, []).append(r)
    for label, rs in groups.items():
        fails = [r for r in rs if r["verdict"] != "pass"]
        counts = {}
        for r in fails:
            for c in r["failed_clauses"].split():
                counts[c] = counts.get(c, 0) + 1
        out += [f"**{label}**: {len(rs) - len(fails)} of {len(rs)} pass"
                + (f"; failed clauses (points): {counts}" if counts else "")
                + f". Off-state over 50 mV at {sum(r['off_state_over_50mv'] for r in rs)}.", ""]
    if len(rows) <= 56:
        out += ["| run | point | pass | peak V start / re | VOUT at 2nd edge V | drop mV start / re "
                "| Vsg V start / re | Ipk mA start / re (bound) | Tramp us |",
                "|---|---|---|---|---|---|---|---|---|"]
        for label, rs in groups.items():
            for r in rs:
                f = lambda k, s=1.0, p=".3f": "-" if r[k] is None else format(r[k] * s, p)
                re_drop = "reen_drop_after_min_v" if r["reen_drop_after_min_v"] is not None \
                    else "reen_max_down_excursion_v"
                out.append(
                    f"| {label} | {r['mos']}/{r['temp']}C/{r['vin']}V/{r['load_ma']:g}mA/"
                    f"{r['cout_uf']:g}uF/{r['esr_ohm']:g} | "
                    f"{'yes' if r['verdict'] == 'pass' else 'NO: ' + r['failed_clauses']} | "
                    f"{f('start_peak_vout_v', 1, '.4f')} / {f('reen_peak_vout_v', 1, '.4f')} | "
                    f"{f('reen_vout_at_enable_v')} | "
                    f"{f('start_max_down_excursion_v', 1e3, '.2f')} / {f(re_drop, 1e3, '.2f')} | "
                    f"{f('start_max_vsg_pass_v', 1, '.2f')} / {f('reen_max_vsg_pass_v', 1, '.2f')} | "
                    f"{f('start_peak_supply_current_a', 1e3, '.1f')} / "
                    f"{f('reen_peak_supply_current_a', 1e3, '.1f')} ({f('current_bound_a', 1e3, '.1f')}) | "
                    f"{f('tramp_s', 1e6, '.0f')} |")
        out.append("")
    ss = [r for r in rows if r["core"] == "ss"]
    out += ["With soft start, extremes:", "",
            f"- peak VOUT {span(ss, 'start_peak_vout_v', 1, '.4f')} V (start), "
            f"{span(ss, 'reen_peak_vout_v', 1, '.4f')} V (re-enable)",
            f"- pass-device Vsg, whole run {span(ss, 'max_vsg_whole_run_v', 1, '.2f')} V",
            f"- peak supply current {span(ss, 'start_peak_supply_current_a', 1e3)} mA (start), "
            f"{span(ss, 'reen_peak_supply_current_a', 1e3)} mA (re-enable)",
            f"- settle {span(ss, 'start_settle_time_s', 1e6)} us; Tramp {span(ss, 'tramp_s', 1e6)} us",
            f"- off-state VOUT up to {span(ss, 'off_vout_max_v', 1e3)} mV", ""]
    return out


def dc_summary(rows: list[dict]) -> list[str]:
    # An unmodified core far from 1.8 V is a non-physical solver solution,
    # not a result for either circuit. It is listed, never counted.
    bad = [r for r in rows if abs(r["vout_without_v"] - 1.8) > 0.1]
    good = [r for r in rows if r not in bad]
    md = ["## dc (settled, with against without)", "",
          f"{len(rows)} of {len(run.units('dc'))} units ran; {len(bad)} invalid "
          "(the unmodified core is not near 1.8 V): " + (", ".join(
              f"{r['mos']}/{r['res']}/{r['temp']}C/{r['vin']}V/{r['load_ma']:g}mA "
              f"(without {r['vout_without_v']:.3f} V, with {r['vout_with_v']:.3f} V)"
              for r in bad) or "none") + ".", ""]
    if not good:
        return md + ["No valid unit: quiescent current, output error and ramp "
                     "node are unavailable.", ""]
    worst = max(good, key=lambda r: abs(r["error_uv"]))
    return md + [
        f"Over the {len(good)} valid units:", "",
        f"- quiescent current: without {span(good, 'iq_without_ua')} uA, with "
        f"{span(good, 'iq_with_ua')} uA (limit < {IQ_MAX_UA:g}); "
        f"{sum(r['iq_with_ua'] >= IQ_MAX_UA for r in good)} units over",
        f"- VOUT with minus without: {span(good, 'error_uv')} uV (limit +/-1000); "
        f"worst {abs(worst['error_uv']):.1f} uV; "
        f"{sum(abs(r['error_uv']) > 1000 for r in good)} units over",
        f"- settled ramp node {span(good, 'ssr_v')} V", ""]


def lg_summary(rows: list[dict]) -> list[str]:
    md = ["## lg (loop gain, VIN 3.30 V, 45 corners x ESR 0/0.5 x 3 loads x 3 Cout)", ""]
    key = lambda r: tuple(r[k] for k in ("mos", "res", "temp", "esr", "load", "cout"))
    base = {key(r): r for r in rows if r["core"] == "c"}
    ss = [r for r in rows if r["core"] == "ss"]
    pairs = [(base[key(r)], r) for r in ss if key(r) in base]
    md += [f"- conditions run: with soft start {len(ss)} ({sum(r['miss'] for r in ss)} "
           f"miss), without {len(base)} ({sum(r['miss'] for r in base.values())} miss)",
           f"- {len(pairs)} paired conditions"]
    if not pairs:
        return md + ["- misses compared, phase and gain margin change: unavailable "
                     "(no paired condition)", ""]

    def change(k: str, unit: str) -> str:
        d = [b[k] - a[k] for a, b in pairs if a[k] is not None and b[k] is not None]
        return f"{min(d):+.3f} to {max(d):+.3f} {unit}" if d else "unavailable"

    return md + [
        f"- misses (PM < 45 deg or GM < 10 dB): without "
        f"{sum(a['miss'] for a, _ in pairs)}, with {sum(b['miss'] for _, b in pairs)}; "
        f"new misses {sum(b['miss'] and not a['miss'] for a, b in pairs)}, "
        f"removed {sum(a['miss'] and not b['miss'] for a, b in pairs)}",
        f"- phase margin change {change('pm_min_deg', 'deg')}",
        f"- gain margin change {change('gm_db', 'dB')}", ""]


def reduce(work: Path, record: str, campaigns: list[str]) -> None:
    manifest, staged = run.verify(work)
    found, jobs = found_units(work, manifest)
    out = HERE / "records"
    tables = {}
    md = [f"# Soft-start record {record}", "",
          "Simulated, schematic level. Limits: [LIMITS.md](../LIMITS.md) (draft spec rows).",
          "Every point's Vsg is in the CSVs.", ""]
    missing, shas = [], []
    for campaign in campaigns:
        rows = []
        for unit in run.units(campaign):
            d = found.get(unit["id"])
            if d is None:
                missing.append(unit["id"])
                continue
            if unit["kind"] == "startup":
                wave = d / "wave.dat"
                shas.append(f"{hashlib.sha256(wave.read_bytes()).hexdigest()}  {unit['id']}")
                rows.append(startup_row(unit, read_trace(wave)))
            elif unit["kind"] == "dc":
                text = "".join(p.read_text(errors="replace") for p in d.glob("stdout*"))
                rows.append(dc_row(unit, text))
            else:
                rows += [{**r, "core": unit["core"]} for r in
                         sweep_reduce.lg_rows({**unit, "cc": 1.0}, d)]
        if not rows:
            continue
        tables[campaign] = rows
        if campaign in ("seven", "quick", "css", "grid", "ext"):
            md += startup_tables(campaign, rows)
        elif campaign == "dc":
            md += dc_summary(rows)
        else:
            md += lg_summary(rows)
    md += ["## Provenance", "", f"- PDK {json.loads((work / 'provenance.json').read_text())['pdk_version']}",
           "- fleet jobs: " + "; ".join(jobs),
           f"- staged manifest (sha256): {manifest}",
           "- netlists (sha256): " + "; ".join(
               f"{n} {staged[n]}" for n in ("control.spice", "softstart_core.spice")),
           f"- units not run: {len(missing)}" + (" (" + ", ".join(missing) + ")" if missing else ""), ""]
    summary = reserve_record(out, record)
    for campaign, rows in tables.items():
        write_csv(out / f"{record}.{campaign}.csv", rows)
    with open(out / f"{record}.waves.sha256", "x") as f:
        f.write("\n".join(shas) + "\n")
    summary.write_text("\n".join(md))  # empty until reserved above
    print("\n".join(md))
