"""Raw outputs to records/, judged against LIMITS.md."""

from __future__ import annotations

from bisect import bisect_left
import cmath
import csv
import hashlib
import json
import math
import re
import sys
import tarfile
from pathlib import Path

import run
import startup_eval

HERE = Path(__file__).resolve().parent
PEAK_HI = startup_eval.BAND_HI
VSG_MAX, MONO_TOL = 3.3, 1e-3
TRAMP_RANGE = (150e-6, 600e-6)
IQ_MAX_UA, VOUT_ERR_MAX_V = 30.0, 1e-3
TRACE_COLS = ("t", "vin", "en", "vout", "eaout", "ivin", "ssr")
TRACE_HEADER = ("time", "v(vin)", "v(en)", "v(vout)", "v(xtop.eaout)", "ivin", "v(xtop.ssr)")
LG_OUTPUTS = run.sweep.analyses("loopgain")[1]
sys.path.append(str(run.SIM / "ldo-cmos5l-pvt-sweep"))  # ac_metrics
sweep_reduce = run._load("pvt_reduce", run.SIM / "ldo-cmos5l-pvt-sweep/reduce.py")
import ac_metrics  # noqa: E402  (pvt-sweep)


def read_object(path: Path, digest: str | None = None) -> dict:
    try:
        payload = path.read_bytes()
        if digest is not None and hashlib.sha256(payload).hexdigest() != digest:
            return {}
        data = json.loads(payload)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def member_reports(work: Path, manifest: str, staged: dict[str, str], local: bool = False):
    """Yield certified member reports in attempt completion order."""
    receipts = (work / (run.LOCAL_KLT if local else run.FLEET)).glob(f"*/{run.RECEIPT}")
    for receipt in sorted(receipts, key=lambda p: (p.stat().st_mtime_ns, p)):
        record = read_object(receipt)
        reports = record.get("reports")
        if record.get("manifest") != manifest or not isinstance(reports, dict):
            continue
        for request, digest in reports.items():
            if request not in staged or not request.endswith(".request.json") \
                    or not isinstance(digest, str):
                continue
            for report in run.member_report_paths(receipt.parent, request):
                data = read_object(report, digest)
                if data:
                    break
            else:
                continue
            if local and (data.get("backend") != "local-parallel"
                          or not isinstance(data.get("environment"), dict)):
                continue
            if not isinstance(data.get("units"), list):
                continue
            request_data = read_object(work / request, staged[request])
            members = {deck["id"]: deck.get("outputs", [])
                       for deck in request_data.get("decks", [])}
            yield report.parent, data, members, digest


def digest_problems(unit: dict, stdout: Path, outputs: list[str]) -> list[str]:
    """Consumed files that are not the ones the report describes. An absent
    file is left to the reader, which names it."""
    digests = unit.get("output_sha256")
    digests = digests if isinstance(digests, dict) else {}
    expected = [(stdout, unit.get("stdout_sha256")),
                *((stdout.parent / name, digests.get(name)) for name in outputs)]
    out = []
    for path, digest in expected:
        if not path.is_file():
            continue
        if not isinstance(digest, str):
            out.append(f"{path.name}: report has no sha256")
        elif run.sha256(path) != digest:
            out.append(f"{path.name}: sha256 differs from the report")
    return out


def found_units(work: Path, manifest: str, staged: dict[str, str], local: bool = False) -> tuple[dict, list[str]]:
    """Map each unit id to its latest completed run's stdout, missing outputs
    and, for a local run, digest problems."""
    found, jobs = {}, set()
    for directory, data, members, digest in member_reports(work, manifest, staged, local):
        env = data.get("environment")
        if local:
            runner = f"KLT {env['klt_version']}" if "klt_version" in env else "local runner"
            jobs.add(f"{directory.name} ({runner}, ngspice {env.get('engine_version')}, "
                     f"report sha256 {digest})")
        remote = env.get("remote") if isinstance(env, dict) else None
        fleet = remote.get("fleet") if isinstance(remote, dict) else None
        for job in fleet if isinstance(fleet, list) else [remote]:
            if isinstance(job, dict) and job.get("job_id"):
                jobs.add(f"{job['job_id']} (ngspice {env.get('engine_version')})")
        for unit in data["units"]:
            if not isinstance(unit, dict) or not isinstance(uid := unit.get("id"), str) \
                    or uid not in members:
                continue
            rel = unit.get("stdout")
            if not isinstance(rel, str) or Path(rel).parent != Path(uid) \
                    or unit.get("exit_code") != 0:
                continue
            stdout = directory / rel
            if stdout.resolve().parent == directory.resolve() / uid:
                found[uid] = (stdout, unit.get("missing_outputs") or [],
                              digest_problems(unit, stdout, members[uid]) if local else [])
    return found, sorted(jobs)


def numeric_rows(lines, columns: tuple[str, ...], name: str, start: int = 1) -> list[list[float]]:
    rows = []
    for number, line in enumerate(lines, start):
        fields = line.split()
        if not fields:
            continue
        where = f"{name}:{number}"
        if len(fields) != len(columns):
            raise ValueError(f"{where}: expected {len(columns)} columns, got {len(fields)}")
        try:
            values = [float(field) for field in fields]
        except ValueError as exc:
            raise ValueError(f"{where}: invalid numeric sample") from exc
        for column, value in zip(columns, values):
            if not math.isfinite(value):
                raise ValueError(f"{where}: non-finite {column}")
        rows.append(values)
    if not rows:
        raise ValueError(f"{name}: no samples")
    return rows


def read_trace(path: Path) -> dict:
    with open(path) as f:
        header = tuple(f.readline().lower().split())
        if header not in (TRACE_HEADER, TRACE_HEADER[:-1]):
            raise ValueError(f"{path.name}: unexpected startup trace columns")
        columns = TRACE_COLS[:len(header)]
        rows = numeric_rows(f, columns, path.name, start=2)
    return {name: list(col) for name, col in zip(columns, zip(*rows))}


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
    if not hi or not enable <= lo[0] < hi[0] <= disable:
        return None
    return (hi[0] - lo[0]) / 0.8


def drop_after_minimum(tr: dict, edge: float) -> float:
    seg = [v for t, v in zip(tr["t"], tr["vout"]) if t >= edge]
    low = seg.index(min(seg))
    return startup_eval._excursion(seg[low:], len(seg) - low - 1)


def startup_row(unit: dict, tr: dict) -> dict:
    ss = unit["core"] in run.RAMP_CORES
    columns = TRACE_COLS if ss else TRACE_COLS[:-1]
    missing = [column for column in columns if tr.get(column) is None]
    if missing:
        raise ValueError("missing startup columns: " + ", ".join(missing))
    cfg = startup_eval.Config(max_dt_s=seconds(unit["dt"]))
    bad = startup_eval.validate_trace(tr, cfg)
    if ss and (len(tr["ssr"]) != len(tr["t"]) or not all(map(math.isfinite, tr["ssr"]))):
        bad.append("SSR samples must be finite and match the time column")
    if bad:
        raise ValueError("; ".join(bad))
    problems = trace_problems(unit, tr)
    res = startup_eval.evaluate(tr, cfg)
    quick = unit["profile"] == "off5us"
    reasons = problems + res["reasons"]
    edges = [when for _, when in res.get("en_edges", [])]
    after_min = None
    if quick and len(edges) == 3:
        after_min = drop_after_minimum(tr, edges[2])
        reasons = [r for r in reasons if not r.startswith("reen_downward")]
        if after_min > MONO_TOL:
            reasons.append(f"reen_drop after minimum {after_min * 1e3:.3f} mV > 1 mV")
    tramp = ramp_time(tr, edges[0], edges[1]) if ss and not problems else None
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

    if unit.get("late_ripple"):
        pwl, stop = en_profile(unit)
        disable = next(a[0] for a, b in zip(pwl, pwl[1:]) if a[1] > b[1])
        for name, end in (("start", disable), ("reen", stop)):
            # Observe the running regulator away from either EN edge: [end-200, end-100) us.
            window = slice(bisect_left(tr["t"], end - 200e-6),
                           bisect_left(tr["t"], end - 100e-6))
            vout = tr["vout"][window]
            row[name + "_late_vout_pp_v"] = max(vout) - min(vout) if vout else None
            row[name + "_late_ipk_a"] = -min(tr["ivin"][window]) if vout else None
            row[name + "_late_ssr_min_v"] = min(tr["ssr"][window]) if ss and vout else None
    return row


def dc_values(text: str, names: tuple[str, ...]) -> dict:
    vals = {}
    for name in names:
        m = re.search(rf"(?m)^{re.escape(name)}[ \t]*=[ \t]*(\S+)[ \t]*$", text)
        if not m:
            raise ValueError(f"missing DC measurement {name}")
        try:
            vals[name] = float(m.group(1))
        except ValueError as exc:
            raise ValueError(f"invalid DC measurement {name}") from exc
        if not math.isfinite(vals[name]):
            raise ValueError(f"non-finite DC measurement {name}")
    return vals


def dc_row(unit: dict, text: str) -> dict:
    vals = dc_values(text, ("v(outc)", "v(outs)", "iqc", "iqs", "ssr"))
    if unit["core"] in ("s5", "s6", "s7"):
        actual = dc_values(text, ("load_a",))["load_a"]
        if not math.isclose(actual, unit["load"], abs_tol=1e-12):
            raise ValueError(f"DC sweep ended at {actual:g} A, expected {unit['load']:g} A")
    measurements = {
        "vout_without_v": vals["v(outc)"], "vout_with_v": vals["v(outs)"],
        "error_uv": (vals["v(outs)"] - vals["v(outc)"]) * 1e6,
        "iq_without_ua": vals["iqc"] * 1e6, "iq_with_ua": vals["iqs"] * 1e6,
        "iq_added_ua": (vals["iqs"] - vals["iqc"]) * 1e6,
        "ssr_v": vals["ssr"],
    }
    if not all(map(math.isfinite, measurements.values())):
        raise ValueError("DC measurement out of numeric range")
    if unit["core"] == "s7":
        endpoint = dc_values(text, ("fraction", "wrapped_load_a"))
        if not math.isclose(endpoint["fraction"], 1.0, rel_tol=0, abs_tol=1e-12):
            raise ValueError("DC continuation did not reach the ideal current sink")
        if not math.isclose(endpoint["wrapped_load_a"], unit["load"], abs_tol=1e-12):
            raise ValueError(f"wrapped load is {endpoint['wrapped_load_a']:g} A, expected {unit['load']:g} A")
        measurements.update(control_load_a=actual, wrapped_load_a=endpoint["wrapped_load_a"],
                            fraction=endpoint["fraction"])
    return {**{k: unit[k] for k in ("core", "mos", "res", "temp", "vin")},
            "load_ma": unit["load"] * 1e3, **measurements}


def lg_rows(unit: dict, out: Path) -> list[dict]:
    # Check every output before the reused sweep grader reads any of them.
    for name in LG_OUTPUTS:
        with open(out / name) as f:
            rows = numeric_rows(f, ("frequency", "gain", "frequency", "phase"), name)
        last = 0.0
        for freq, _, scale, _ in rows:
            if freq <= last or freq != scale:
                raise ValueError(f"{name}: frequency columns must agree and strictly increase")
            last = freq
    return sweep_reduce.lg_rows({**unit, "cc": 1.0}, out)


#: Largest gap allowed between the first pulse sample and the ``op`` result [V].
#: The pulse is zero until 5 us, so both describe the same operating point.
PULSE_OP_TOL = 1e-3


def checked_margins(path: Path) -> dict:
    with path.open() as f:
        rows = numeric_rows(f, ("frequency", "gain", "frequency", "phase"), path.name)
    # The staged sweep is dec 20, 1 Hz to 10 GHz. A partial sweep can omit a crossing.
    if len(rows) != 201 or any(f != scale or not math.isclose(f, 10**(i / 20), rel_tol=1e-7)
                               for i, (f, _, scale, _) in enumerate(rows)):
        raise ValueError("loopgain.dat: expected the complete 1 Hz to 10 GHz frequency grid")
    return sweep_reduce.classify_margins(path)


def matched_return_row(unit: dict, stdout: Path) -> dict:
    text = stdout.read_text(errors="replace")
    loads, outputs = ("dc_load", "v_load", "i_load"), ("dc_vout", "v_out", "i_out")
    bias = dc_values(text, ("dc_load", "dc_vout", "v_load", "v_out", "i_load", "i_out"))
    if "cc" in unit:
        bias.update(dc_values(text, ("psrr_load", "psrr_vout")))
        loads += ("psrr_load",)
        outputs += ("psrr_vout",)
    for key in loads:
        if not math.isclose(bias[key], unit["load"], abs_tol=1e-12):
            raise ValueError(f"{key} is {bias[key]:g} A, expected {unit['load']:g} A")
    for key in outputs:
        if not startup_eval.BAND_LO <= bias[key] <= startup_eval.BAND_HI:
            raise ValueError(f"{key} outside the regulation band ({bias[key]:g} V)")
        if abs(bias[key] - bias["dc_vout"]) > PULSE_OP_TOL:
            raise ValueError(f"{key} differs from the DC continuation by over 1 mV")

    margins = checked_margins(stdout.parent / "loopgain.dat")
    pm, gm = margins["pm"], margins["gm"]
    if "cc" in unit:
        psrr = dc_values(text, ("f1_hz", "f2_hz", "psrr_1khz_db", "psrr_100khz_db", "iq_a"))
        if not (math.isclose(psrr["f1_hz"], 1e3, rel_tol=1e-12)
                and math.isclose(psrr["f2_hz"], 1e5, rel_tol=1e-12)):
            raise ValueError("expected PSRR at 1 kHz and 100 kHz")
        verdicts = (pm["verdict"], gm["verdict"])
        stability = "fail" if "fail" in verdicts else (
            "unresolved" if "ambiguous" in verdicts else "pass")
        bias.update(psrr, cc=unit["cc"], psrr_1khz_pass=psrr["psrr_1khz_db"] > sweep_reduce.PSRR_1K,
                    psrr_100khz_pass=psrr["psrr_100khz_db"] > sweep_reduce.PSRR_100K, stability=stability,
                    critical_crossings=len(margins["critical_crossings"]),
                    net_above_unity=margins["nyquist"]["in_band_net_crossings"],
                    last_decade_non_increasing=margins["ceiling"]["last_decade_non_increasing"])
    return {**{k: unit[k] for k in ("core", "mos", "res", "temp", "vin", "esr")},
            "load": f"{unit['load'] * 1e3:g}mA", "cout": f"{unit['cout'] * 1e6:g}uF",
            **bias, "pm_min_deg": pm["value_deg"], "gm_db": gm["value_db"],
            "dr0014_pm": pm["verdict"], "dr0014_gm": gm["verdict"],
            "pm_reasons": " ".join(pm["reasons"]), "gm_reasons": " ".join(gm["reasons"]),
            "crossings_0db": len(margins["zero_db_crossings"]),
            "nyquist": margins["nyquist"]["class"], "ceiling_db": margins["ceiling"]["gain_db"],
            "miss": int(pm["value_deg"] is None or pm["value_deg"] < sweep_reduce.PM_MIN
                        or (gm["value_db"] is not None and gm["value_db"] < sweep_reduce.GM_MIN))}


def rload_loop_row(unit: dict, stdout: Path) -> dict:
    """Grade the single resistor-loaded trace using the PVT sweep's margins."""
    vout = dc_values(stdout.read_text(errors="replace"), ("v(vout)",))["v(vout)"]
    if not startup_eval.BAND_LO <= vout <= startup_eval.BAND_HI:
        raise ValueError(f"out-of-band AC operating point ({vout:g} V)")
    margins = checked_margins(stdout.parent / "loopgain.dat")
    pulse = stdout.parent / "pulse.dat"
    with pulse.open() as f:
        samples = numeric_rows(f, ("time", "vout"), pulse.name)
    t, v = zip(*samples)
    if not (0 <= t[0] <= 1e-8 and math.isclose(t[-1], 120e-6, abs_tol=1e-12)) or any(
            not 0 < b - a <= 1.001e-8 for a, b in zip(t, t[1:])):
        raise ValueError("pulse.dat: incomplete transient or sample gap over 10 ns")
    # Only the start is checked: later excursions are part of the measurement.
    if abs(v[0] - vout) > PULSE_OP_TOL:
        raise ValueError(f"pulse.dat: initial VOUT {v[0]:g} V differs from the operating "
                         f"point {vout:g} V by over {PULSE_OP_TOL * 1e3:g} mV")

    def peak_to_peak(start: float, stop: float) -> float:
        window = v[bisect_left(t, start):bisect_left(t, stop)]
        return max(window) - min(window)

    # The all-crossing grader's list, which counts a crossing sampled at exactly
    # 0 dB. PM keeps the first-crossing convention: 180 deg plus unwrapped phase.
    crossings = margins["zero_db_crossings"]
    first = crossings[0] if crossings else None
    return {**{k: unit[k] for k in ("core", "mos", "res", "temp", "vin")},
            "rload_ohm": 1.8 / unit["load"], "cout_uf": unit["cout"] * 1e6,
            "esr_ohm": unit["esr"], "vout_op_v": vout,
            "crossings_0db": len(crossings), "first_ugf_hz": first and first["freq_hz"],
            "pm_first_deg": first and 180.0 + first["phase_deg"], "pm_min_deg": margins["pm"]["value_deg"],
            "gm_db": margins["gm"]["value_db"], "ceiling_db": margins["ceiling"]["gain_db"],
            "ceiling_bounded": margins["ceiling"]["bounded"],
            "pm_verdict": margins["pm"]["verdict"],
            "gm_verdict": margins["gm"]["verdict"], "nyquist": margins["nyquist"]["class"],
            "before_pulse_pp_v": peak_to_peak(0.5e-6, 4.5e-6),
            "after_pulse_pp_v": peak_to_peak(90e-6, 110e-6)}


def inner_row(unit: dict, stdout: Path) -> dict:
    """The loop inside the amplifier: two-injection loop gain T, its margins at
    every crossing, and the Nyquist encirclements of -1.

    This loop has no DC gain (it closes through XCc), so T is near zero at both
    ends of the sweep and the DR-0014 low-end premise does not apply. The
    stability reading is the winding of 1 + T: zero encirclements of -1 is
    stable, given that the broken circuit is."""
    vout = dc_values(stdout.read_text(errors="replace"), ("v(vout)",))["v(vout)"]
    if not startup_eval.BAND_LO <= vout <= startup_eval.BAND_HI:
        raise ValueError(f"out-of-band AC operating point ({vout:g} V)")
    complex_pairs = {}
    for name, columns in (("v.dat", ("drv", "gat")), ("i.dat", ("im", "ix"))):
        with (stdout.parent / name).open() as f:
            rows = numeric_rows(f, tuple("abcdefgh"), name)
        # dec 20, 1 Hz to 100 GHz. A partial sweep can omit a crossing.
        if len(rows) != 221 or any(
                not math.isclose(r[0], 10 ** (i / 20), rel_tol=1e-7) or r[2::2] != [r[0]] * 3
                for i, r in enumerate(rows)):
            raise ValueError(f"{name}: expected the complete 1 Hz to 100 GHz frequency grid")
        freqs = [r[0] for r in rows]
        for k, column in enumerate(columns):
            complex_pairs[column] = [complex(r[4 * k + 1], r[4 * k + 3]) for r in rows]
    drv, gat, im, ix = (complex_pairs[k] for k in ("drv", "gat", "im", "ix"))
    tv = [-d / g for d, g in zip(drv, gat)]
    ti = [-a / b for a, b in zip(im, ix)]
    t = [(v * i - 1) / (v + i + 2) for v, i in zip(tv, ti)]
    res = inner_margins(freqs, t)
    low = max(abs(b - a) / abs(a) for f, a, b in zip(freqs, tv, t) if f <= 1e3 and abs(a) > 0)

    with (stdout.parent / "kick.dat").open() as f:
        samples = numeric_rows(f, ("time", "eaout", "vout"), "kick.dat")
    time = [r[0] for r in samples]
    if not math.isclose(time[-1], 120e-6, abs_tol=1e-12) or any(
            not 0 < b - a <= 1.001e-8 for a, b in zip(time, time[1:])):
        raise ValueError("kick.dat: incomplete transient or sample gap over 10 ns")

    def peak_to_peak(column: int, start: float, stop: float) -> float:
        window = [r[column] for r in samples[bisect_left(time, start):bisect_left(time, stop)]]
        return max(window) - min(window)

    return {**{k: unit[k] for k in ("core", "mos", "res", "temp", "vin")},
            "load_ma": unit["load"] * 1e3, "cout_uf": unit["cout"] * 1e6,
            "esr_ohm": unit["esr"], "vout_op_v": vout, **res,
            "single_vs_two_below_1khz": low,
            "kick_eaout_pp_v": peak_to_peak(1, 5e-6, 15e-6),
            "late_eaout_pp_v": peak_to_peak(1, 90e-6, 110e-6),
            "late_vout_pp_v": peak_to_peak(2, 90e-6, 110e-6)}


def inner_margins(freqs: list[float], t: list[complex]) -> dict:
    """PM / GM over every crossing, and clockwise-or-not encirclements of -1.

    ``verdict`` is "unresolved" when the sweep cannot give the winding: |T|
    not below 0.5 at an end, or 1 + T turning over 90 deg between samples."""
    crossings = ac_metrics.classify_margins_trace(
        freqs, [20 * math.log10(max(abs(x), 1e-30)) for x in t],
        [math.degrees(cmath.phase(x)) for x in t])
    steps = [cmath.phase((1 + b) / (1 + a)) for a, b in zip(t, t[1:])]
    # Positive frequencies; the conjugate half doubles the winding.
    winding = (sum(steps) - cmath.phase(1 + t[-1]) + cmath.phase(1 + t[0])) / math.pi
    resolved = abs(t[0]) < 0.5 and abs(t[-1]) < 0.5 and max(map(abs, steps)) < math.pi / 2
    pm = min((c["distance_deg"] for c in crossings["zero_db_crossings"]), default=None)
    gm = min((-c["gain_db"] for c in crossings["critical_crossings"]), default=None)
    return {"max_gain_db": max(20 * math.log10(max(abs(x), 1e-30)) for x in t),
            "crossings_0db": len(crossings["zero_db_crossings"]),
            "unity_hz": " ".join(f"{c['freq_hz']:.7g}" for c in crossings["zero_db_crossings"]),
            "critical_phase_hz": " ".join(f"{c['freq_hz']:.7g}" for c in crossings["critical_crossings"]),
            "pm_deg": pm, "gm_db": gm,
            "min_distance_to_critical": min(abs(1 + x) for x in t),
            "encirclements": round(winding),
            "verdict": "unresolved" if not resolved
            else "stable" if round(winding) == 0 else "unstable"}


def inner_summary(rows: list[dict], campaign: str) -> list[str]:
    def where(r):
        return (f"{r['mos']}/{r['res']}/{r['temp']}C/{r['load_ma']:g}mA/"
                f"{r['cout_uf']:g}uF/{r['esr_ohm']:g}ohm")

    def num(v):
        return "-" if v is None else f"{v:.1f}"

    md = [f"## {campaign} (loop inside the amplifier, VIN 3.63 V, resistor load)", "",
          f"{len(rows)} of {len(run.units(campaign))} units graded.", "",
          "| load (mA) | units | stable | unstable | unresolved | min PM (deg) | min GM (dB) "
          "| min abs(1+T) | max late EAOUT ripple (mVpp) |",
          "|---:|---:|---:|---:|---:|---|---|---:|---:|"]
    for load in sorted({r["load_ma"] for r in rows}):
        rs = [r for r in rows if r["load_ma"] == load]
        worst = {k: min((r for r in rs if r[k] is not None), key=lambda r: r[k], default=None)
                 for k in ("pm_deg", "gm_db")}
        cell = lambda k: "-" if worst[k] is None else f"{num(worst[k][k])} at {where(worst[k])}"
        count = lambda v: sum(r["verdict"] == v for r in rs)
        md.append(f"| {load:g} | {len(rs)} | {count('stable')} | {count('unstable')} | "
                  f"{count('unresolved')} | {cell('pm_deg')} | {cell('gm_db')} | "
                  f"{min(r['min_distance_to_critical'] for r in rs):.3f} | "
                  f"{max(r['late_eaout_pp_v'] for r in rs) * 1e3:.3f} |")
    md += ["", "Startup points 6 and 7:", "",
           "| point | verdict | 0 dB crossings | PM (deg) | GM (dB) | late EAOUT ripple (mVpp) |",
           "|---|---|---:|---:|---:|---:|"]
    for r in rows:
        if (r["mos"], r["res"], r["temp"], r["load_ma"]) == ("tt", "typ", 27, 50):
            md.append(f"| {where(r)} | {r['verdict']} | {r['crossings_0db']} | {num(r['pm_deg'])} | "
                      f"{num(r['gm_db'])} | {r['late_eaout_pp_v'] * 1e3:.3f} |")
    return md + [""]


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


def write_csv(path: Path, rows: list[dict], *, full_precision: bool = False) -> None:
    with open(path, "x", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        if full_precision:
            w.writerows(rows)
            return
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
        core = r["core"]
        number = "1" if core == "ss" else core[1:]
        label = "control (no soft start)" if core == "c" else f"with soft start (candidate {number})"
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
    out += ["With soft start, extremes:", ""]
    for label, rs in groups.items():
        ss = [r for r in rs if r["core"] in run.RAMP_CORES]
        if ss:
            out += [f"- {label}: peak VOUT {span(ss, 'start_peak_vout_v', 1, '.4f')} V (start), "
                    f"{span(ss, 'reen_peak_vout_v', 1, '.4f')} V (re-enable); "
                    f"pass-device Vsg, whole run {span(ss, 'max_vsg_whole_run_v', 1, '.2f')} V; "
                    f"peak supply current {span(ss, 'start_peak_supply_current_a', 1e3)} mA (start), "
                    f"{span(ss, 'reen_peak_supply_current_a', 1e3)} mA (re-enable); "
                    f"settle {span(ss, 'start_settle_time_s', 1e6)} us; "
                    f"Tramp {span(ss, 'tramp_s', 1e6)} us; "
                    f"off-state VOUT up to {span(ss, 'off_vout_max_v', 1e3)} mV"]
    out.append("")
    return out


def dc_summary(rows: list[dict], campaign: str = "dc") -> list[str]:
    # An unmodified core far from 1.8 V is a non-physical solver solution,
    # not a result for either circuit. It is listed, never counted.
    bad = [r for r in rows if abs(r["vout_without_v"] - 1.8) > 0.1]
    good = [r for r in rows if r not in bad]
    md = [f"## {campaign} (settled, with against without)", "",
          f"{len(rows)} of {len(run.units(campaign))} units ran; {len(bad)} invalid "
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
        f"- added quiescent current: {span(good, 'iq_added_ua')} uA",
        f"- VOUT with minus without: {span(good, 'error_uv')} uV (limit +/-1000); "
        f"worst {abs(worst['error_uv']):.1f} uV; "
        f"{sum(abs(r['error_uv']) > 1000 for r in good)} units over",
        f"- settled ramp node {span(good, 'ssr_v')} V", ""]


#: The control core's loop gain at these conditions, recorded by PR #13
#: (sim/ldo-cmos5l-pvt-sweep, the unmodified core at VIN 3.30 V, cc 1).
CONTROL_LG = run.SIM / "ldo-cmos5l-pvt-sweep/records/20261229-114230-c941be7.loopgain.csv"


def control_loopgain() -> list[dict]:
    """Control rows of the #13 record at this bench's conditions (VIN 3.30 V, cc 1)."""
    with open(CONTROL_LG, newline="") as f:
        def typed(k, v):
            if k in ("esr", "cc", "dc_gain_db", "ugf_hz", "pm_first_deg", "pm_min_deg", "gm_db"):
                try:
                    return float(v)
                except ValueError:
                    return None
            if k == "vin":
                return float(v)
            # The join keys must have the types ``lg_rows`` gives a parsed deck.
            return int(v) if k in ("temp", "miss") else v
        return [{"core": "c", **{k: typed(k, v) for k, v in r.items() if k != "core"}}
                for r in csv.DictReader(f) if float(r["vin"]) == 3.30 and float(r["cc"]) == 1.0]


def lg_summary(rows: list[dict], campaign: str = "lg", *, archived_control: bool = True) -> list[str]:
    md = [f"## {campaign} (loop gain, VIN 3.30 V, 45 corners x ESR 0/0.5 x 3 loads x 3 Cout)", ""]
    key = lambda r: tuple(r[k] for k in ("mos", "res", "temp", "esr", "load", "cout"))
    if archived_control and not any(r["core"] == "c" for r in rows):
        rows = rows + control_loopgain()
        md += [f"- control rows from {CONTROL_LG.name} (PR #13), not re-run", ""]
    base = {key(r): r for r in rows if r["core"] == "c"}
    ss = [r for r in rows if r["core"] != "c"]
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

    ambiguous = sum(all(r[k] == "ambiguous" for r in pair for k in ("dr0014_pm", "dr0014_gm"))
                    for pair in pairs)
    return md + [
        f"- misses (PM < 45 deg or GM < 10 dB): without "
        f"{sum(a['miss'] for a, _ in pairs)}, with {sum(b['miss'] for _, b in pairs)}; "
        f"new misses {sum(b['miss'] and not a['miss'] for a, b in pairs)}, "
        f"removed {sum(a['miss'] and not b['miss'] for a, b in pairs)}",
        f"- phase and gain margins both ambiguous on both circuits in {ambiguous} of {len(pairs)} pairs",
        f"- phase margin change {change('pm_min_deg', 'deg')}",
        f"- gain margin change {change('gm_db', 'dB')}", ""]


def row9_summary(rows: list[dict]) -> list[str]:
    md = ["## Supply rejection and stability", "",
          "One row per operating point and compensation width. The ideal reference is AC-quiet.",
          "Both PSRR thresholds are strict. Each minimum below uses the unrounded readings.", "",
          "| Cc width | Frequency | Points | Misses | Minimum (dB) | MOS / resistor | °C | VIN (V) | Load | Cout | ESR (Ω) | Loop verdict / Nyquist class |",
          "|---:|---:|---:|---:|---:|---|---:|---:|---|---|---:|---|"]
    for cc in run.ROW9_CC:
        group = [r for r in rows if r["cc"] == cc]
        for f in ("1khz", "100khz"):
            key = f"psrr_{f}_db"
            worst = min(group, key=lambda r: r[key])
            misses = sum(not r[f"psrr_{f}_pass"] for r in group)
            md.append(f"| {cc:g}× | {f[:-3]} kHz | {len(group)} | {misses} | {worst[key]:.6f} "
                      f"| {worst['mos']} / {worst['res']} | {worst['temp']} | {worst['vin']:.2f} "
                      f"| {worst['load']} | {worst['cout']} | {worst['esr']:g} "
                      f"| {worst['stability']} / {worst['nyquist']} |")
    md += ["", "The loop verdict uses every crossing and the DR-0002 ceiling rules. "
           "The CSV flags each PSRR reading with its loop verdict and Nyquist class. "
           "Small-signal rejection at an unstable equilibrium cannot establish rejection in operation.", "",
           "| Cc width | Margin pass | Fail | Unresolved | Nyquist unstable | Nyquist undetermined |",
           "|---:|---:|---:|---:|---:|---:|"]
    for cc in run.ROW9_CC:
        group = [r for r in rows if r["cc"] == cc]
        counts = [sum(r["stability"] == s for r in group) for s in ("pass", "fail", "unresolved")]
        counts += [sum(r["nyquist"] == s for r in group) for s in ("unstable", "undetermined")]
        md.append(f"| {cc:g}× | " + " | ".join(map(str, counts)) + " |")
    return md + [""]


def archive_row9(path: Path, work: Path, found: dict, staged: dict[str, str]) -> None:
    """Keep the per-point ngspice logs and traces alongside the staged inputs' hashes."""
    control = run.ROW9_MIXED_CONTROL if run.ROW9_MIXED_CONTROL in staged else run.CORES["c"]
    with tarfile.open(path, "x:xz", preset=3) as archive:
        for name in (run.MANIFEST, "provenance.json",
                     *(run.netlist_name({"cc": cc}, row9_control=control) for cc in run.ROW9_CC)):
            archive.add(work / name, name)
        reports = set()
        for unit in run.units("row9"):
            uid = unit["id"]
            stdout = found[uid][0]
            archive.add(stdout, f"{uid}/stdout.log")
            for name in ("stderr.bin", "stderr.log"):
                stderr = stdout.with_name(name)
                if stderr.is_file():
                    archive.add(stderr, f"{uid}/stderr.log")
                    break
            archive.add(stdout.with_name("loopgain.dat"), f"{uid}/loopgain.dat")
            reports.add(stdout.parent.parent / "report.json")
        for report in sorted(reports):
            archive.add(report, report.relative_to(work))


def reduce(work: Path, record: str, campaigns: list[str], local: bool = False) -> None:
    manifest, staged = run.verify(work)
    found, jobs = found_units(work, manifest, staged, local)
    out = HERE / "records"
    tables = {}
    md = [f"# Soft-start record {record}", "",
          "Simulated, schematic level. Limits: [LIMITS.md](../LIMITS.md) (draft spec rows).",
          "Every point's Vsg is in the CSVs.", ""]
    missing, unusable, shas = [], [], []
    if campaigns == ["row9"]:
        md = [f"# Regulator-only PSRR record {record}", "",
              "Schematic simulation with the enabled core, ideal 1.200 V reference and 2 µA bias sink.", ""]
    for campaign in campaigns:
        rows = []
        units = run.units(campaign)
        for unit in units:
            uid = unit["id"]
            if uid not in found:
                missing.append(uid)
                continue
            stdout, missing_outputs, mismatched = found[uid]
            try:
                if mismatched:
                    raise ValueError("; ".join(mismatched))
                if missing_outputs:
                    raise ValueError("missing outputs: " + ", ".join(missing_outputs))
                if not stdout.is_file():
                    raise ValueError(f"missing {stdout.name}")
                if unit["kind"] == "startup":
                    wave = stdout.parent / "wave.dat"
                    row = startup_row(unit, read_trace(wave))
                    shas.append(f"{run.sha256(wave)}  {uid}")
                    rows.append(row)
                elif unit["kind"] == "dc":
                    rows.append(dc_row(unit, stdout.read_text(errors="replace")))
                elif unit["kind"] == "inner":
                    rows.append(inner_row(unit, stdout))
                elif unit["kind"] == "matched_return":
                    rows.append(matched_return_row(unit, stdout))
                elif unit["kind"] == "rload_lg":
                    rows.append(rload_loop_row(unit, stdout))
                else:
                    rows.extend(lg_rows(unit, stdout.parent))
            except OSError as exc:
                if exc.filename:
                    unusable.append(f"{uid}: {Path(exc.filename).name}: {exc.strerror}")
                else:
                    unusable.append(f"{uid}: {exc}")
            except ValueError as exc:
                unusable.append(f"{uid}: {exc}")
        if campaign == "row9" and len(rows) != len(units):
            raise ValueError(f"row9: graded {len(rows)} of {len(units)} operating points; "
                             f"first missing or unusable: {(missing + unusable)[:10]}")
        if not rows:
            continue
        tables[campaign] = rows
        if campaign == "row9":
            md += row9_summary(rows)
        elif units[0]["kind"] == "startup":
            md += startup_tables(campaign, rows)
        elif units[0]["kind"] == "dc":
            md += dc_summary(rows, campaign)
        elif units[0]["kind"] == "inner":
            md += inner_summary(rows, campaign)
        elif units[0]["kind"] == "rload_lg":
            md += [f"## {campaign} (enabled, startup resistor load)", "",
                   "| Core | Rload (ohm) | VOUT (V) | PM at first crossing (deg) | PM / GM verdict | Late ripple (mVpp) |",
                   "|---|---:|---:|---:|---|---:|"]
            for r in rows:
                pm = r["pm_first_deg"]
                pm_text = "-" if pm is None else f"{pm:.2f}"
                md.append(f"| {r['core']} | {r['rload_ohm']:g} | {r['vout_op_v']:.6f} | "
                          f"{pm_text} | {r['pm_verdict']} / {r['gm_verdict']} | {1e3*r['after_pulse_pp_v']:.2f} |")
            md.append("")
        else:
            md += lg_summary(rows, campaign, archived_control=units[0]["kind"] != "matched_return")
    job_info = ("- local KLT reports: " if local else "- fleet jobs: ") + "; ".join(jobs)
    if campaigns == ["row9"] and local:
        job_info = (f"- {len(jobs)} local KLT member reports with simulator versions and file "
                    f"hashes in [the raw archive]({record}.row9.raw.tar.xz)")
    md += ["## Provenance", "", f"- PDK {json.loads((work / 'provenance.json').read_text())['pdk_version']}",
           job_info,
           f"- staged manifest (sha256): {manifest}",
           "- netlists (sha256): " + "; ".join(
               f"{n} {staged[n]}" for n in (*run.CORES.values(), run.ROW9_MIXED_CONTROL) if n in staged),
           f"- units not run: {len(missing)}" + (" (" + ", ".join(missing) + ")" if missing else ""),
           f"- units with unusable output: {len(unusable)}",
           *(f"  - {reason}" for reason in unusable), ""]
    summary = reserve_record(out, record)
    for campaign, rows in tables.items():
        write_csv(out / f"{record}.{campaign}.csv", rows, full_precision=campaign == "row9")
    if "row9" in tables:
        archive_row9(out / f"{record}.row9.raw.tar.xz", work, found, staged)
    if campaigns != ["row9"]:
        with open(out / f"{record}.waves.sha256", "x") as f:
            f.write("\n".join(shas) + "\n")
    summary.write_text("\n".join(md))  # empty until reserved above
    print("\n".join(md))
