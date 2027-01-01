"""Reduce a joint campaign's raw outputs to CSVs and a summary.

Limits are the DRAFT table in the repo README; nothing is ratified. A miss is
reported as a miss. A unit with no usable output is listed, never dropped.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import statistics as st
import tarfile
from itertools import pairwise
from pathlib import Path

import run

HERE = Path(__file__).resolve().parent
VOUT, BAND = 1.8, 0.02
IQ_MAX = 30e-6
PSRR_MIN = {"1k": 50.0, "100k": 20.0}
TR_PEAK_MAX, TR_BAND, TR_TIME_MAX = 0.150, 0.01, 20e-6
SU_TIME_MAX, SU_OVERSHOOT_MAX = 3e-3, 0.02
MONO_TOL = 1e-3
RATIO = 1.5                                   # VOUT / VREF of the divider
EXAMPLE_WAVES = "tt-typ-27c"


def outputs(work: Path) -> dict[str, Path]:
    """unit id -> directory holding stdout/wave.dat, from every klt report."""
    found = {}
    for report in sorted((work / "out").glob("*/*/*.json")):
        try:
            data = json.loads(report.read_text())
        except ValueError:
            continue
        for unit in data.get("units", []) if isinstance(data, dict) else []:
            rel = unit.get("stdout")
            if rel and unit.get("exit_code") == 0 and (report.parent / rel).is_file():
                found[unit["id"]] = (report.parent / rel, unit, data)
    return found


def tagged(text: str, tag: str) -> list[list[str]]:
    return [line.split()[1:] for line in text.splitlines() if line.startswith(tag + " ")]


def wave(source: Path | bytes) -> dict[str, list[float]]:
    """Read ngspice wrdata from a file or a snapshot verified against its receipt."""
    stream = io.StringIO(source.decode()) if isinstance(source, bytes) else open(source)
    with stream as f:
        names = f.readline().split()
        cols = [[] for _ in names]
        for line in f:
            for col, word in zip(cols, line.split(), strict=True):
                col.append(float(word))
    return dict(zip(names, cols))


def base(unit: dict) -> dict:
    return {"mos": unit["mos"][4:], "res": unit["res"][4:], "temp": unit["temp"]}


LOADS = {"0": 0.0, "1m": 1e-3, "50m": 50e-3}


def dc_rows(unit, text):
    rows = tagged(text, "R")
    if len(rows) != 3:
        raise ValueError(f"{len(rows)} result lines, expected 3")
    for words in rows:
        load = LOADS[words[0]]
        a1, a2, a3, a4, a5, a6, a7, a8, a9, b1, b2 = map(float, words[1:])
        yield {**base(unit), "vin": unit["vin"], "load_ma": load * 1e3,
               "vref_v": a3, "vout_joint_v": a1, "vout_ideal_v": a2,
               "i_bandgap_ua": a4 * 1e6, "i_regulator_ua": (a5 - load - a6) * 1e6,
               "i_bias_ua": a6 * 1e6, "i_regulator_ideal_ua": (a8 - load - a9) * 1e6,
               "i_refpin_a": a7, "study_ptat_mirror_ua": b1 * 1e6,
               "study_resistor_bias_ua": b2 * 1e6}


def psrr_rows(unit, text):
    rows = tagged(text, "R")
    if len(rows) != 27:
        raise ValueError(f"{len(rows)} result lines, expected 27")
    for load, cout, freq, pj, pi, pr in rows:
        yield {**base(unit), "vin": unit["vin"], "esr_ohm": unit["esr"],
               "load_ma": LOADS[load] * 1e3, "cout": cout, "freq": freq,
               "psrr_joint_db": float(pj), "psrr_ideal_db": float(pi),
               "vref_rejection_db": float(pr)}


def cpin_rows(unit, text):
    for load, cout, freq, cap in tagged(text, "C"):
        yield {**base(unit), "vin": unit["vin"], "esr_ohm": unit["esr"],
               "load_ma": LOADS[load] * 1e3, "cout": cout, "freq": freq,
               "c_refpin_ff": float(cap) * 1e15}


def startup_metrics(t, v, t_en):
    idx = [i for i in range(len(t)) if t[i] >= t_en]
    peak = max(v[i] for i in idx)
    final = v[-1]
    top, drop, reached = 0.0, 0.0, False
    for i in idx:
        top = max(top, v[i])
        drop = max(drop, top - v[i])
        if v[i] >= VOUT * (1 - BAND):
            reached = True
            break
    low, high = VOUT * (1 - BAND), VOUT * (1 + BAND)
    outside = [i for i in idx if not low <= v[i] <= high]
    if outside and outside[-1] == len(t) - 1:
        t_in = None
    else:
        t_in = (t[outside[-1] + 1] - t_en) if outside else 0.0
    return {"final_v": final, "peak_v": peak,
            "overshoot_pct": (peak - VOUT) / VOUT * 100,
            "rise_drawdown_mv": drop * 1e3, "reached_98pct": reached,
            "t_in_band_us": None if t_in is None else t_in * 1e6}


def startup_rows(unit, waves):
    d = wave(waves)
    t = d["time"]
    t_en = (100 if unit["order"] == "together" else 100 + unit["ramp"] + run.EN_DELAY_US) * 1e-6
    if t[-1] < t_en + 3.0e-3:
        raise ValueError(f"waveform ends at {t[-1]} s")
    ref = d["v(vrefj)"]
    off = [i for i in range(len(t)) if abs(ref[i] - ref[-1]) > 0.01 * ref[-1]]
    row = {**base(unit), "order": unit["order"], "ramp_us": unit["ramp"],
           "load": unit["load"], "vref_final_v": ref[-1], "vref_peak_v": max(ref),
           "vref_settle_from_supply_start_us":
               (t[off[-1] + 1] - 100e-6) * 1e6 if off and off[-1] + 1 < len(t) else None,
           "ivin_regulator_peak_ma": max(-x for x in d["ivin"]) * 1e3}
    for tag, col in (("joint", "v(voutj)"), ("ideal", "v(vouti)")):
        for key, value in startup_metrics(t, d[col], t_en).items():
            row[f"{tag}_{key}"] = value
    yield row


def edge_metrics(t, v, t0, t1):
    """Deviation and recovery for one load edge at t0, watched until t1."""
    pre = [v[i] for i in range(len(t)) if t0 - 5e-6 <= t[i] < t0]
    idx = [i for i in range(len(t)) if t0 <= t[i] <= t1]
    tail = [v[i] for i in idx if t[i] >= t1 - 20e-6]
    before, final = pre[-1], sum(tail) / len(tail)
    dev = max((v[i] - before for i in idx), key=abs)
    outside = [i for i in idx if abs(v[i] - final) > TR_BAND * VOUT]
    ringing = max(tail) - min(tail)
    if outside and t[outside[-1]] >= t1 - 20e-6:
        recover = None
    else:
        recover = (t[outside[-1]] - t0) * 1e6 if outside else 0.0
    return {"peak_dev_mv": dev * 1e3, "recover_us": recover, "tail_pp_mv": ringing * 1e3}


def loadstep_rows(unit, waves):
    d = wave(waves)
    t = d["time"]
    step_ns, release_us, stop_us = run.loadstep_timing(unit)
    # Parse the same decimal breakpoints as wrdata. A rounded-up float
    # would put the release sample itself in the pre-edge baseline.
    release, stop = float(f"{release_us}e-6"), float(f"{stop_us}e-6")
    if not t or t[0] != 0 or t[-1] != stop:
        raise ValueError(f"expected a complete load-step trace from 0 to {stop} s")
    if not all(math.isfinite(x) for col in d.values() for x in col):
        raise ValueError("nonfinite load-step waveform")
    # wrdata with numdgt=7 rounds timestamps above 100 µs to 10 ps.
    if any(not 0 < b - a <= step_ns * 1e-9 + 1.01e-11 for a, b in pairwise(t)):
        raise ValueError("non-increasing time or missing load-step samples")
    row = {**base(unit), "cout": unit["cout"], "esr_ohm": unit["esr"]}
    if "step_ns" in unit or "release_us" in unit:
        row.update(step_ns=step_ns, release_us=release_us)
    for edge, t0, t1 in (("up", 50e-6, release), ("down", release, stop)):
        for tag, col in (("joint", "v(voutj)"), ("ideal", "v(vouti)")):
            for key, value in edge_metrics(t, d[col], t0, t1).items():
                row[f"{edge}_{tag}_{key}"] = value
        ref = d["v(vrefj)"]
        before = [ref[i] for i in range(len(t)) if t[i] < t0][-1]
        idx = [i for i in range(len(t)) if t0 <= t[i] <= t1]
        off = [i for i in idx if abs(ref[i] - ref[idx[-1]]) > 1e-3]
        row[f"{edge}_vref_peak_mv"] = max((ref[i] - before for i in idx), key=abs) * 1e3
        row[f"{edge}_vref_recover_1mv_us"] = (
            None if off and t[off[-1]] >= t1 - 20e-6
            else (t[off[-1]] - t0) * 1e6 if off else 0.0)
        row[f"{edge}_refpin_peak_na"] = max(abs(d["ipin"][i]) for i in idx) * 1e9
    yield row


def mc_rows(unit, text):
    rows = tagged(text, "D")
    if len(rows) != unit["draws"]:
        raise ValueError(f"{len(rows)} draws, expected {unit['draws']}")
    for n, words in enumerate(rows):
        a, b, c, d, e = map(float, words)
        yield {"config": unit["config"], "temp": unit["temp"], "seed": unit["seed"], "draw": n,
               "vref_v": a, "vout_joint_0ma_v": b, "vout_ideal_0ma_v": c,
               "vout_joint_50ma_v": d, "vout_ideal_50ma_v": e}


def write_csv(path: Path, rows: list[dict], digits: int = 7) -> None:
    buf = io.StringIO()
    out = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    out.writeheader()
    for row in rows:
        out.writerow({k: (f"{v:.{digits}g}" if isinstance(v, float) else v) for k, v in row.items()})
    path.write_text(buf.getvalue())


def rng(rows, key):
    vals = [r[key] for r in rows]
    return min(vals), max(vals)


def cond(row, keys=("mos", "res", "temp", "vin")):
    return " ".join(f"{k}={row[k]}" for k in keys if k in row)


def summarize(data: dict[str, list[dict]], add) -> None:
    dc = data.get("dc")
    if dc:
        add("\n## DC: output and quiescent current\n")
        add(f"{len(dc)} rows: {len(dc) // 3} supply points x loads 0, 1, 50 mA. "
            "`joint` = bandgap-fed, `ideal` = 1.2 V source; both in one deck.\n")
        add("| quantity | min | max | draft limit | rows outside |\n|---|---|---|---|---|")
        for key, label, lim, bad in (
            ("vref_v", "VREF (V)", "-", None),
            ("vout_joint_v", "VOUT joint (V)", "1.764..1.836", lambda v: abs(v - 1.8) > 0.036),
            ("vout_ideal_v", "VOUT ideal (V)", "1.764..1.836", lambda v: abs(v - 1.8) > 0.036),
            ("i_bandgap_ua", "bandgap current (uA)", "-", None),
            ("i_regulator_ua", "regulator current (uA), joint", "< 30", lambda v: v >= 30),
            ("i_bias_ua", "bias source current (uA)", "-", None),
            ("i_regulator_ideal_ua", "regulator current (uA), ideal", "< 30", lambda v: v >= 30),
        ):
            lo, hi = rng(dc, key)
            n = sum(bad(r[key]) for r in dc) if bad else "-"
            add(f"| {label} | {lo:.5g} | {hi:.5g} | {lim} | {n} |")
        d = [(r["vout_joint_v"] - r["vout_ideal_v"]) * 1e3 for r in dc]
        add(f"\nVOUT joint minus ideal: {min(d):.2f} to {max(d):.2f} mV. Largest DC current "
            f"into the reference pin: {max(abs(r['i_refpin_a']) for r in dc):.2g} A.")
        nom = [r for r in dc if r["mos"] == "tt" and r["res"] == "typ" and r["temp"] == 27
               and r["vin"] == 3.30]
        add("\nAt tt, res_typ, 27 C, VIN 3.30 V:\n\n| load (mA) | VREF | VOUT joint | VOUT ideal | "
            "bandgap uA | regulator uA | bias uA |\n|---|---|---|---|---|---|---|")
        for r in nom:
            add(f"| {r['load_ma']:g} | {r['vref_v']:.5f} | {r['vout_joint_v']:.5f} | "
                f"{r['vout_ideal_v']:.5f} | {r['i_bandgap_ua']:.2f} | "
                f"{r['i_regulator_ua']:.2f} | {r['i_bias_ua']:.2f} |")

    psrr = data.get("psrr")
    if psrr:
        add("\n## PSRR: joint against ideal reference\n")
        add("Same deck, same points: 45 corners x VIN 2.97/3.30/3.63 V x ESR 0/0.5 ohm, "
            "C = 0.33/1/4.7 uF. `DC` is read at 1 Hz. Worst (lowest) value per load "
            "and frequency; counts are points below the draft limit.\n")
        add("| load (mA) | f | joint worst dB (at) | ideal worst dB | joint - ideal, "
            "min/max dB | joint below limit | ideal below limit |\n|---|---|---|---|---|---|---|")
        for load in (0.0, 1.0, 50.0):
            for freq, name in (("1", "DC"), ("1k", "1 kHz"), ("100k", "100 kHz")):
                rows = [r for r in psrr if r["load_ma"] == load and r["freq"] == freq]
                if not rows:
                    continue
                worst = min(rows, key=lambda r: r["psrr_joint_db"])
                diff = [r["psrr_joint_db"] - r["psrr_ideal_db"] for r in rows]
                lim = PSRR_MIN.get(freq)
                nj = f"{sum(r['psrr_joint_db'] <= lim for r in rows)}/{len(rows)}" if lim else "-"
                ni = f"{sum(r['psrr_ideal_db'] <= lim for r in rows)}/{len(rows)}" if lim else "-"
                add(f"| {load:g} | {name} | {worst['psrr_joint_db']:.1f} "
                    f"({cond(worst)} C={worst['cout']} ESR={worst['esr_ohm']}) | "
                    f"{min(r['psrr_ideal_db'] for r in rows):.1f} | {min(diff):.1f} / "
                    f"{max(diff):.1f} | {nj} | {ni} |")
        add("\nAt tt, res_typ, 27 C, 3.30 V, 1 mA, 1 uF, ESR 0:\n\n"
            "| f | joint dB | ideal dB | reference alone (VIN to VREF) dB |\n|---|---|---|---|")
        for r in psrr:
            if (r["mos"], r["res"], r["temp"], r["vin"], r["esr_ohm"], r["load_ma"],
                    r["cout"]) == ("tt", "typ", 27, 3.30, 0.0, 1.0, "1u"):
                add(f"| {r['freq']} Hz | {r['psrr_joint_db']:.1f} | {r['psrr_ideal_db']:.1f} | "
                    f"{r['vref_rejection_db']:.1f} |")
    cpin = data.get("cpin")
    if cpin:
        add("\n## Reference pin: small-signal load\n")
        for freq in ("1k", "100k"):
            lo, hi = rng([r for r in cpin if r["freq"] == freq], "c_refpin_ff")
            add(f"- equivalent capacitance at {freq}Hz: {lo:.3g} to {hi:.3g} fF over all points")

    su = data.get("startup")
    if su:
        add("\n## Startup\n")
        add("VIN 3.30 V; supply ramp from 100 us; `supply-first` raises EN 300 us after the "
            "ramp ends, `together` ties EN to the supply. C = 1 uF, ESR 0; load none or a "
            "36 ohm resistor. Times are from the enable edge (`together`: supply start). "
            "Draft row: monotonic, inside +/-2 % within 3 ms, overshoot <= 2 %.\n")
        add("`not monotonic`: VOUT falls by more than 1 mV before first reaching 98 % "
            "of 1.8 V (ringing after that shows as overshoot).\n")
        add("| order | load | ref | not monotonic | overshoot > 2 % | not in band by 3 ms | "
            "overshoot % min / max | worst t_in_band us, units that settle | VOUT at end, "
            "max V |\n|---|---|---|---|---|---|---|---|---|")
        for order in run.ORDERS:
            for load in run.STARTUP_LOADS:
                rows = [r for r in su if r["order"] == order and r["load"] == load]
                if not rows:
                    continue
                n = len(rows)
                for tag in ("joint", "ideal"):
                    times = [r[f"{tag}_t_in_band_us"] for r in rows]
                    late = sum(t is None or t > SU_TIME_MAX * 1e6 for t in times)
                    done = [t for t in times if t is not None]
                    lo, hi = rng(rows, f"{tag}_overshoot_pct")
                    mono = sum(r[f"{tag}_rise_drawdown_mv"] > MONO_TOL * 1e3 for r in rows)
                    over = sum(r[f"{tag}_overshoot_pct"] > SU_OVERSHOOT_MAX * 100 for r in rows)
                    worst = f"{max(done):.0f}" if done else "none settle"
                    add(f"| {order} | {load} | {tag} | {mono}/{n} | {over}/{n} | {late}/{n} | "
                        f"{lo:.2f} / {hi:.2f} | {worst} | "
                        f"{max(r[f'{tag}_final_v'] for r in rows):.3f} |")
        settle = [r["vref_settle_from_supply_start_us"] for r in su
                  if r["vref_settle_from_supply_start_us"] is not None]
        add(f"\nVREF inside 1 % of final: {min(settle):.0f} to {max(settle):.0f} us after "
            f"supply start ({len(su) - len(settle)} units never). VREF peak "
            f"{max(r['vref_peak_v'] for r in su):.4f} V. Peak regulator supply current "
            f"{max(r['ivin_regulator_peak_ma'] for r in su):.1f} mA.")

    ls = data.get("loadstep")
    if ls:
        timings = {run.loadstep_timing(row) for row in ls}
        if len(timings) != 1:
            raise ValueError("summarize each load-step timing separately")
        step, release, _ = timings.pop()
        add("\n## Load step 1 <-> 50 mA, 1 us edges\n")
        add(f"VIN 3.30 V. These counts use a {step} ns maximum step and a "
            f"{release} us release. If VOUT is oscillating, check timestep and "
            "release phase before drawing conclusions about peak or recovery. "
            "Recovery is the last time outside +/-18 mV of the settled value; "
            "`never` means still outside in the last 20 us of the 200 us hold. Draft row: "
            "peak <= 150 mV, back within +/-1 % in <= 20 us.\n")
        add("| edge | C | ESR | ref | worst peak mV | peak > 150 mV | recovery > 20 us or never | "
            "never |\n|---|---|---|---|---|---|---|---|")
        for edge in ("up", "down"):
            for cout in run.COUTS:
                for esr in run.ESRS:
                    rows = [r for r in ls if r["cout"] == cout and r["esr_ohm"] == esr]
                    if not rows:
                        continue
                    for tag in ("joint", "ideal"):
                        p = [abs(r[f"{edge}_{tag}_peak_dev_mv"]) for r in rows]
                        rec = [r[f"{edge}_{tag}_recover_us"] for r in rows]
                        add(f"| {edge} | {cout} | {esr} | {tag} | {max(p):.0f} | "
                            f"{sum(x > 150 for x in p)}/{len(rows)} | "
                            f"{sum(x is None or x > 20 for x in rec)}/{len(rows)} | "
                            f"{sum(x is None for x in rec)} |")
        add("\n### Disturbance on the reference pin\n")
        add("| C | ESR | VREF peak mV (up / down) | recovery to 1 mV, worst us (never) | "
            "peak pin current nA |\n|---|---|---|---|---|")
        for cout in run.COUTS:
            for esr in run.ESRS:
                rows = [r for r in ls if r["cout"] == cout and r["esr_ohm"] == esr]
                if not rows:
                    continue
                rec = [r[f"{e}_vref_recover_1mv_us"] for r in rows for e in ("up", "down")]
                done = [x for x in rec if x is not None]
                add(f"| {cout} | {esr} | "
                    f"{max(abs(r['up_vref_peak_mv']) for r in rows):.2f} / "
                    f"{max(abs(r['down_vref_peak_mv']) for r in rows):.2f} | "
                    f"{max(done) if done else 0:.1f} ({len(rec) - len(done)}) | "
                    f"{max(max(r['up_refpin_peak_na'], r['down_refpin_peak_na']) for r in rows):.3g} |")

    mc = data.get("mc")
    if mc:
        add("\n## Monte Carlo\n")
        add(f"VIN 3.30 V, no load unless stated; base seed {run.SEED}, seed per deck in the CSV. "
            "`mmoff`/`mmon`: mismatch sections, typ global, mm_ok 0/1. `global`: global "
            "statistical sections, mm_ok 0. `joint`: global plus mismatch. `jointrt`: as "
            "`joint` but resistors carry mismatch only (`res_typ_mismatch`).\n")
        add("**Read `jointrt` as the joint spread.** The PDK's `res_stat` draws its "
            "resistor process spread separately for every resistor (with mm_ok 0 it "
            "moves the ideal-reference output far more than mismatch does), so the "
            "divider does not track in `global` and `joint`; those two are upper "
            "bounds. `jointrt` in turn omits resistor process spread, which the 45 "
            "corners cover.\n")
        add("**Mismatch terms missing:** the bandgap's `pnpMPA` bipolars (no model); MOS "
            "and PNP statistics away from typ; layout gradients; the 2 uA bias sink.\n")
        add("| config | temp | draws | VREF mean V / sigma mV | VOUT joint mean V / sigma mV | "
            "VOUT ideal mean / sigma mV | VOUT - 1.5 VREF mean / sigma mV | joint outside +/-2 % | "
            "ideal outside |\n|---|---|---|---|---|---|---|---|---|")
        for config, temp in run.MC_DECKS:
            rows = [r for r in mc if r["config"] == config and r["temp"] == temp]
            if not rows:
                continue

            def ms(vals, scale=1.0, digits=5):
                return f"{st.fmean(vals) * scale:.{digits}g} / {st.pstdev(vals) * 1e3 if scale == 1 else st.pstdev(vals) * scale:.3f}"

            vref = [r["vref_v"] for r in rows]
            vj = [r["vout_joint_0ma_v"] for r in rows]
            vi = [r["vout_ideal_0ma_v"] for r in rows]
            res = [r["vout_joint_0ma_v"] - RATIO * r["vref_v"] for r in rows]
            add(f"| {config} | {temp} | {len(rows)} | {ms(vref)} | {ms(vj)} | {ms(vi)} | "
                f"{ms(res, 1e3, 3)} | {sum(abs(v - 1.8) > 0.036 for v in vj)}/{len(rows)} | "
                f"{sum(abs(v - 1.8) > 0.036 for v in vi)}/{len(rows)} |")
        for key in ("mmoff", "mmon"):
            rows = [r for r in mc if r["config"] == key]
            if rows:
                lo, hi = rng(rows, "vout_joint_0ma_v")
                add(f"\n- `{key}` VOUT joint spread (max - min): {(hi - lo) * 1e3:.6g} mV")
        part = {(r["seed"], r["draw"], r["temp"]): r for r in mc if r["config"] == "jointrt"}
        for temp in (-40, 125):
            pairs = [(r, part[(s, n, 27)]) for (s, n, t), r in part.items()
                     if t == temp and (s, n, 27) in part]
            for key, label in (("vref_v", "VREF"), ("vout_joint_0ma_v", "VOUT joint")):
                if pairs:
                    d = [(a[key] - b[key]) * 1e3 for a, b in pairs]
                    add(f"- same part, {label} at {temp} C minus at 27 C: mean "
                        f"{st.fmean(d):.2f} mV, sigma {st.pstdev(d):.2f} mV, range {min(d):.2f} "
                        f"to {max(d):.2f} mV ({len(d)} parts)")
        rows = [r for r in mc if r["config"] == "jointrt"]
        d = [r["vout_joint_50ma_v"] - r["vout_joint_0ma_v"] for r in rows]
        add(f"- 50 mA against no load, jointrt draws: {min(d) * 1e3:.3f} to {max(d) * 1e3:.3f} mV")
        bad = [r for r in mc if not 0.9 < r["vref_v"] < 1.5]
        add(f"- draws with VREF outside 0.9..1.5 V (degenerate solution): {len(bad)}")


def reduce(work: Path, record: str) -> None:
    found = outputs(work)
    units = json.loads((work / "units.json").read_text())
    data: dict[str, list[dict]] = {}
    missing, jobs, engines, waves = [], set(), set(), {}
    raw = HERE / "records" / f"{record}.raw.tar.gz"
    with tarfile.open(raw, "w:gz") as tar:
        for name in ("units.json", "provenance.json", "netlist-diffs.patch",
                     "models/joint_mos_mc.lib"):
            tar.add(work / name, name)
        for unit in units:
            entry = found.get(unit["id"])
            if entry is None:
                missing.append(f"{unit['id']} no successful output")
                continue
            stdout, info, report = entry
            text = stdout.read_text(errors="replace")
            bench = unit["bench"]
            try:
                if "simulation(s) aborted" in text or "timestep too small" in text.lower():
                    raise ValueError("analysis aborted (see log)")
                if bench in ("startup", "loadstep"):
                    path = next(p for p in (stdout.parent / "wave.dat",
                                            *stdout.parent.glob("**/wave.dat")) if p.is_file())
                    rows = list((startup_rows if bench == "startup" else loadstep_rows)(unit, path))
                    waves[unit["id"]] = hashlib.sha256(path.read_bytes()).hexdigest()
                    if EXAMPLE_WAVES in unit["id"]:
                        tar.add(path, f"waves/{unit['id']}.dat")
                else:
                    rows = list({"dc": dc_rows, "psrr": psrr_rows, "mc": mc_rows}[bench](unit, text))
                    if bench == "psrr":
                        data.setdefault("cpin", []).extend(cpin_rows(unit, text))
            except (ValueError, KeyError, IndexError, StopIteration) as exc:
                missing.append(f"{unit['id']} {type(exc).__name__}: {exc}")
                continue
            data.setdefault(bench, []).extend(rows)
            tar.add(stdout, f"logs/{unit['id']}.log")
            jobs.add(str((report.get("environment") or {}).get("remote", {}).get("job_id")))
            engines.add(str(info.get("engine_version")))
        tar.add(work / f"{units[0]['id']}.spice", f"decks/{units[0]['id']}.spice")
    for name, rows in data.items():
        write_csv(HERE / "records" / f"{record}.{name}.csv", rows)
    if waves:
        (HERE / "records" / f"{record}.waves.sha256").write_text(
            "".join(f"{h}  {u}\n" for u, h in sorted(waves.items())))
    if missing:
        (HERE / "records" / f"{record}.not-run.txt").write_text("\n".join(missing) + "\n")

    prov = json.loads((work / "provenance.json").read_text())
    lines: list[str] = []
    add = lines.append
    add(f"# {record} -- regulator with the real bandgap\n")
    add("**Simulated**, schematic level, no layout parasitics. Every limit is the DRAFT "
        "table in the repo README; nothing is ratified.\n")
    add(f"- PDK `{prov['pdk_version']}`; bandgap `2AMLogic/sg13cmos5l-bandgap` "
        f"`{prov['bandgap_commit']}`; ngspice {', '.join(sorted(engines))} on the batch fleet.")
    add("- Corners: MOS tt/ff/ss/sf/fs x res typ/bcs/wcs x -40/27/125 C (45). PNP section "
        "follows the resistor name (typ/bcs/wcs).")
    add("- Conditions unless stated: supply shared by both blocks, 2 uA ideal bias sink, "
        "EN = VIN.")
    add(f"- Units used: {len(units) - len(missing)} of {len(units)}"
        + (f"; the rest are in `{record}.not-run.txt`." if missing else "."))
    add(f"- Fleet jobs: {', '.join(sorted(jobs))}")
    add(f"- Raw: `{record}.raw.tar.gz` (logs, netlist diffs, model hashes, and waveforms for "
        f"{EXAMPLE_WAVES}; every waveform's sha256 is in `{record}.waves.sha256`).")
    summarize(data, add)
    (HERE / "records" / f"{record}.summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"missing {len(missing)}", missing[:10])
