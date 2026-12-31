#!/usr/bin/env python3
"""Pass-gate |Vsg| campaign (issue #31). See README.md.

    campaign.py stage  <work> <campaign ...>   # render decks and klt requests
    campaign.py probe  <work> <unit-id>        # one staged unit, local ngspice
    campaign.py submit <work> <campaign ...>   # staged requests to the batch fleet
    campaign.py reduce <work> <record-id> <campaign ...>
    campaign.py select <work> <campaign ...>   # worst units -> conv_select.json
    campaign.py conv-record <conv-work> <record-id> <work>:<campaign,...> ...

Staging, submission and receipts are the soft-start bench's (../ldo-cmos5l-softstart).
"""

from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import re
import shutil
import sys
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
REPO = SIM.parent
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "ldo-cmos5l-softstart"))

import reduce as ssreduce  # noqa: E402  (soft-start bench)
import run as ss  # noqa: E402  (soft-start bench)
from harness import pdk as pdk_mod  # noqa: E402
from harness import toolchain  # noqa: E402

NETLIST = REPO / "design/sg13cmos5l/netlist/ldo_core_cmos5l.spice"
CONTROL = SIM / "ldo-cmos5l-softstart/fixtures/dr0011/ldo_core_cmos5l.spice"
RECORDS = HERE / "records"

MOS, RES, TEMPS, VINS = ss.MOS, ss.RES, ss.TEMPS, ss.VINS
LOADS = (0.0, 1e-3, 50e-3)
NETWORKS = tuple(product((0.33e-6, 1e-6, 4.7e-6), (0.0, 0.5)))
LIMIT = 3.3
VOUT_WINDOW = (1.764, 1.836)
#: Largest allowed change of a worst peak when the maximum step is quartered.
CONV_TOL = 5e-3
DT, DT_FINE = 0.5e-6, 0.125e-6
CC_SCALES = (0.8, 1.2)

#: Transient windows in seconds, by stimulus. Each is graded separately.
WINDOWS = {
    "en": {"startup": (0, 600e-6), "en_fall": (600e-6, 700e-6), "disabled": (850e-6, 900e-6),
           "en_rise": (900e-6, 1200e-6), "quick_reenable": (1200e-6, 1500e-6),
           "short_apply": (1500e-6, 1550e-6), "short_held": (1550e-6, 1800e-6)},
    "step": {"regulating": (0, 100e-6), "step_up": (100e-6, 400e-6), "step_down": (400e-6, 700e-6)},
}
#: Windows over which VOUT is recorded (mean, minimum, maximum).
VOUT_AT = {"en": {"before_enable": (0, 49e-6), "enabled": (500e-6, 600e-6),
                  "before_short": (1400e-6, 1500e-6), "shorted": (1700e-6, 1800e-6)},
           "step": {"light": (50e-6, 100e-6), "heavy": (300e-6, 400e-6)}}
TSTOP = {"en": 1800e-6, "step": 700e-6}
#: The two baseline cases of issue #31, with the soft-start bench's own stimulus.
BASELINES = (("off2ms", dict(mos="ff", res="typ", temp=27, vin=3.63, load=1e-3, cout=1e-6, esr=0.0)),
             ("off5us", dict(mos="tt", res="typ", temp=27, vin=3.63, load=50e-3, cout=0.33e-6, esr=0.0)))
#: ngspice stops with "timestep too small" on an EN edge of these units at its
#: default truncation-error factor; tighter control gets them through.
TRTOL = {"en-en-sf-wcs-27c-330-i50-c330-e0": 3}
CAMPAIGNS = ("dc", "en", "step", "cc", "base", "conv", "refine")


def pvt():
    for mos, res, temp, vin in product(MOS, RES, TEMPS, VINS):
        yield dict(mos=mos, res=res, temp=temp, vin=vin)


def unit_id(kind: str, p: dict) -> str:
    return f"{kind}-{ss.point_id(p)}"


def units(campaign: str, select: list[dict] | None = None) -> list[dict]:
    out = []

    def add(kind, p, **extra):
        u = dict(p, kind=kind, dt=DT, cc=1.0, **extra)
        u["id"] = extra.get("id") or f"{campaign}-{unit_id(kind, p)}"
        if u["id"] in TRTOL:
            u["trtol"] = TRTOL[u["id"]]
        out.append(u)

    if campaign == "dc":
        for p in pvt():
            u = dict(p, kind="dc", cc=1.0, id=f"dc-{p['mos']}-{p['res']}-{p['temp']}c-"
                                              f"{int(round(p['vin'] * 100))}")
            out.append(u)
    elif campaign == "en":
        for p, load, (cout, esr) in product(pvt(), LOADS, NETWORKS):
            add("en", dict(p, load=load, cout=cout, esr=esr))
    elif campaign == "step":
        for p, (cout, esr) in product(pvt(), NETWORKS):
            add("step", dict(p, load=1e-3, cout=cout, esr=esr))
    elif campaign == "cc":
        # On-chip Miller capacitor value sweep (the MoM model has no corners).
        nets = ((0.33e-6, 0.0), (4.7e-6, 0.5))
        for scale in CC_SCALES:
            tag = f"cc{int(round(scale * 100))}"
            for p, (cout, esr) in product((p for p in pvt() if p["vin"] == 3.63), nets):
                for load in (0.0, 50e-3):
                    q = dict(p, load=load, cout=cout, esr=esr)
                    add("en", q, id=f"cc-{tag}-{unit_id('en', q)}")
                    out[-1]["cc"] = scale
                q = dict(p, load=1e-3, cout=cout, esr=esr)
                add("step", q, id=f"cc-{tag}-{unit_id('step', q)}")
                out[-1]["cc"] = scale
    elif campaign == "base":
        for core in ("control", "repaired"):
            for profile, p in BASELINES:
                u = dict(p, kind="base", cc=1.0, core=core, profile=profile,
                         dt=0.5e-6 if profile == "off2ms" else 1e-6)
                u["id"] = f"base-{core}-{profile}-{ss.point_id(p)}"
                out.append(u)
    elif campaign == "refine":
        # conv units that had not converged, at a quarter of that step again.
        for u in json.loads((HERE / "refine_select.json").read_text()):
            out.append(dict(u, id=f"refine-{u['id']}", of=u["id"], dt=DT_FINE / 4, wave=True))
    elif campaign == "conv":
        # The worst transient units of an earlier reduction, at a quarter step.
        if select is None:
            select = json.loads((HERE / "conv_select.json").read_text())
        for u in select:
            out.append(dict(u, id=f"conv-{u['id']}", of=u["id"], dt=DT_FINE, wave=True))
    else:
        raise SystemExit(f"unknown campaign {campaign}")
    return out


def netlist_name(u: dict) -> str:
    if u.get("core") == "control":
        return "control.spice"
    return "core.spice" if u["cc"] == 1.0 else f"core_cc{int(round(u['cc'] * 100))}.spice"


def meas_lines(windows: dict, vout_at: dict) -> str:
    lines = [f"meas tran pk_{name} max vsg from={a:.7g} to={b:.7g}" for name, (a, b) in windows.items()]
    for name, (a, b) in vout_at.items():
        for op in ("avg", "min", "max"):
            lines.append(f"meas tran vo{op}_{name} {op} v(vout) from={a:.7g} to={b:.7g}")
    return "\n".join(lines)


def stimulus(u: dict) -> tuple[dict[str, str], dict, dict, float]:
    """(deck fields, stress windows, VOUT windows, stop time)."""
    v = f"{u['vin']:.2f}"
    rload = f"Rload VOUT 0 {1.8 / u['load']:.6g}" if u["load"] else "* no load"
    short = "* no short"
    if u["kind"] == "en":
        en = (f"PWL(0 0 50u 0 51u {v} 600u {v} 601u 0 900u 0 901u {v} 1200u {v} 1201u 0 "
              f"1205u 0 1206u {v})")
        load = rload
        short = ("Vsh SH 0 PWL(0 0 1500u 0 1501u 1)\nSsh VOUT 0 SH 0 swshort\n"
                 ".model swshort sw vt=0.5 vh=0.1 ron=10m roff=1g")
    elif u["kind"] == "step":
        en = f"dc {v}"
        load = "Iload VOUT 0 PWL(0 1m 100u 1m 101u 50m 400u 50m 401u 1m)"
    else:  # base: the soft-start bench's EN profile and load
        pwl, tstop = ss.PROFILES[u["profile"]]
        tstop = ssreduce.seconds(tstop)
        return ({"EN": f"PWL({pwl.replace('V', v)})", "LOAD": rload, "SHORT": short},
                {"whole": (0, tstop)}, {"whole": (0, tstop)}, tstop)
    return ({"EN": en, "LOAD": load, "SHORT": short}, WINDOWS[u["kind"]], VOUT_AT[u["kind"]],
            TSTOP[u["kind"]])


def fill(template: str, fields: dict) -> str:
    text = (HERE / "testbench" / template).read_text()
    for key, value in fields.items():
        text = text.replace(f"@@{key}@@", value)
    if "@@" in text:
        raise SystemExit(f"{template}: unfilled placeholder")
    return text


def render(u: dict, pdk) -> tuple[str, list[str]]:
    fields = {"ID": u["id"], "MOS": f"mos_{u['mos']}", "RES": f"res_{u['res']}",
              "TEMP": str(u["temp"]), "VIN": f"{u['vin']:.2f}", "NETLIST": netlist_name(u),
              "OSDI": "\n".join(f"pre_osdi osdi/{p.name}" for p in pdk.osdi)}
    if u["kind"] == "dc":
        return fill("dc.spice.tmpl", fields), []
    stim, windows, vout_at, tstop = stimulus(u)
    fields.update(stim)
    wave = u.get("wave")
    fields.update(ss.sweep.esr_fields(u["esr"]))
    fields.update({
        "TITLE": f"{u['kind']} stimulus", "COUT": repr(u["cout"]),
        "DT": repr(u["dt"]), "TSTOP": repr(tstop),
        "TRTOL": f" trtol={u['trtol']}" if "trtol" in u else "",
        "MEAS": meas_lines(windows, vout_at),
        "WRDATA": "wrdata wave.dat v(vin) v(en) v(vout) v(xtop.eaout)" if wave else "* no waveform",
    })
    return fill("tran.spice.tmpl", fields), ["wave.dat"] if wave else []


def stage(work: Path, campaigns: list[str], done: list[Path] = (), chunk: int = ss.CHUNK,
          vins: tuple[float, ...] = VINS) -> None:
    """``done``: earlier staged directories; units with a result there are left out."""
    skip = set()
    for other in done:
        manifest, staged = ss.verify(other)
        skip |= set(ssreduce.found_units(other, manifest, staged)[0])
    if work.exists() and any(work.iterdir()):
        raise SystemExit(f"{work} is not empty: a staged run is never overwritten")
    work.mkdir(parents=True, exist_ok=True)
    pdk = pdk_mod.find_pdk(SIM)
    if pdk.version != toolchain.load_pins(SIM)["pdk_version"]:
        raise SystemExit(f"PDK {pdk.version} is not the pin")
    for sub, files in (("models", pdk.model_closure()), ("osdi", pdk.osdi)):
        (work / sub).mkdir(parents=True, exist_ok=True)
        for source in files:
            shutil.copyfile(source, work / sub / source.name)
    text = NETLIST.read_text()
    (work / "core.spice").write_text(text)
    shutil.copyfile(CONTROL, work / "control.spice")
    for scale in CC_SCALES:
        scaled, n = re.subn(r"(?m)^(XCc .*? w=)170e-6 ", rf"\g<1>{170e-6 * scale:.4g} ", text)
        if n != 1:
            raise SystemExit("XCc w=170e-6 not found")
        (work / f"core_cc{int(round(scale * 100))}.spice").write_text(scaled)
    inputs = [{"path": f"osdi/{p.name}", "name": f"osdi/{p.name}"} for p in pdk.osdi]
    name, decks, staged_units = "-".join(campaigns), [], []
    for campaign in campaigns:
        for u in (u for u in units(campaign) if u["id"] not in skip and u["vin"] in vins):
            deck_text, outputs = render(u, pdk)
            (work / f"{u['id']}.spice").write_text(deck_text)
            deck = {"id": u["id"], "deck": f"{u['id']}.spice", "inputs": inputs, "timeout_s": 1800}
            if outputs:
                deck["outputs"] = outputs
            decks.append(deck)
            staged_units.append(u)
    for n in range(0, len(decks), chunk):
        (work / f"{name}.{n // chunk}.request.json").write_text(json.dumps(
            {"engine": "ngspice", "models": {"pdk": "ihp-sg13g2"},
             "batch": {"job_timeout_s": 3600}, "options": {"max_workers": 8},
             "decks": decks[n:n + chunk]}, indent=1) + "\n")
    (work / "units.json").write_text(json.dumps(staged_units) + "\n")
    (work / "provenance.json").write_text(json.dumps(
        {"pdk_version": pdk.version, "file_sha256": pdk.file_hashes(),
         "netlist_sha256": ss.sha256(NETLIST), "control_sha256": ss.sha256(CONTROL)},
        indent=1) + "\n")
    ss.write_manifest(work)
    print(name, len(decks), "decks")


# ---------------------------------------------------------------- reduction

VALUE = re.compile(r"(?m)^(\w+)\s+=\s+([-+]?[\d.]+(?:e[-+]?\d+)?)(?:\s+at=\s*([-+\d.e]+))?")


def parse(stdout: str) -> dict[str, tuple[float, float | None]]:
    out = {}
    for name, value, at in VALUE.findall(stdout):
        out[name] = (float(value), float(at) if at else None)
    return out


def rows_for(u: dict, got: dict) -> list[dict]:
    """One result row per graded state of a unit; raises if a value is missing."""
    base = {"id": u["id"], "stimulus": u["kind"], "mos": u["mos"], "res": u["res"],
            "temp_c": u["temp"], "vin_v": u["vin"], "cc_scale": u["cc"]}

    def value(name):
        x, at = got[name]
        if not math.isfinite(x):
            raise ValueError(f"{name} is not finite")
        return x, at

    rows = []
    if u["kind"] == "dc":
        for state, load in (("reg0", 0.0), ("reg1", 1e-3), ("reg50", 50e-3),
                            ("dis", 0.0), ("short", None)):
            vsg = value(f"vsg_{state}")[0]
            vout = 0.0 if state == "short" else value(f"vout_{state}")[0]
            ok = vsg <= LIMIT
            if state.startswith("reg"):
                ok = ok and VOUT_WINDOW[0] <= vout <= VOUT_WINDOW[1]
            rows.append(dict(base, state=f"dc_{state}", load_a="" if load is None else load,
                             cout_f="", esr_ohm="", peak_vsg_v=vsg, t_peak_s="",
                             vout_v=vout, verdict="pass" if ok else "fail"))
        return rows
    _, windows, vout_at, tstop = stimulus(u)
    if value("tend")[0] < tstop * (1 - 1e-6):
        raise ValueError(f"transient stopped at {got['tend'][0]:g} s")
    vout = {f"vo{op}_{n}": value(f"vo{op}_{n}")[0] for n in vout_at for op in ("avg", "min", "max")}
    for state in windows:
        vsg, at = value(f"pk_{state}")
        row = dict(base, state=state, load_a="1m<->50m" if u["kind"] == "step" else u["load"],
                   cout_f=u["cout"], esr_ohm=u["esr"], peak_vsg_v=vsg, t_peak_s=at,
                   vout_v="", verdict="pass" if vsg <= LIMIT else "fail")
        rows.append(row)
    rows[0].update(vout)
    return rows


def collect(work: Path | list[Path], campaigns: list[str]):
    """Units, rows and failures over one campaign's staged directories. A later
    directory holds the units an earlier one has no result for (``--done``)."""
    wanted, found, jobs, nets = {}, {}, [], set()
    for d in work if isinstance(work, list) else [work]:
        manifest, staged = ss.verify(d)
        more, ids = ssreduce.found_units(d, manifest, staged)
        found.update(more)
        if (d / ss.LOCAL_KLT).is_dir():  # a unit or two rerun with submit --local
            local, names = ssreduce.found_units(d, manifest, staged, local=True)
            found.update(local)
            ids += names
        jobs += ids
        nets.add(json.loads((d / "provenance.json").read_text())["netlist_sha256"])
        for u in json.loads((d / "units.json").read_text()):
            if u["id"].split("-")[0] in campaigns:
                wanted[u["id"]] = u
    if len(nets) != 1:
        raise SystemExit("staged directories come from different netlists")
    wanted = list(wanted.values())
    rows, bad = [], {}
    for u in wanted:
        try:
            if u["id"] not in found:
                raise ValueError("no completed result")
            stdout, missing, _ = found[u["id"]]
            if missing:
                raise ValueError("missing outputs " + ", ".join(missing))
            rows += rows_for(u, parse(stdout.read_text(errors="replace")))
        except (ValueError, KeyError, OSError) as exc:
            bad[u["id"]] = str(exc)
    return wanted, rows, bad, jobs, found


COLUMNS = ("id", "stimulus", "state", "mos", "res", "temp_c", "vin_v", "load_a", "cout_f",
           "esr_ohm", "cc_scale", "peak_vsg_v", "t_peak_s", "vout_v", "verdict",
           *(f"vo{op}_{n}" for names in (VOUT_AT["en"], VOUT_AT["step"], {"whole": 0})
             for n in names for op in ("avg", "min", "max")))


def reduce(works: list[Path], record: str, campaigns: list[str]) -> None:
    wanted, rows, bad, jobs, _ = collect(works, campaigns)
    work = works[0]
    RECORDS.mkdir(exist_ok=True)
    name = f"{record}.{'-'.join(campaigns)}"
    with gzip.GzipFile(RECORDS / f"{name}.csv.gz", "xb", mtime=0) as raw:
        import io
        text = io.TextIOWrapper(raw, newline="")
        writer = csv.DictWriter(text, COLUMNS, lineterminator="\n", restval="")
        writer.writeheader()
        writer.writerows(rows)
        text.flush()
    control = {r["id"] for r in rows if r["id"].startswith("base-control-")}
    graded = [r for r in rows if r["id"] not in control]
    md = [f"# Gate-clamp record {record}: {', '.join(campaigns)}", "",
          "Simulated, schematic level. Peak abs(V(source) - V(gate)) of the pass device XMpass,",
          f"limit {LIMIT} V, graded before rounding.", "",
          f"- units staged: {len(wanted)}; without a valid result: {len(bad)}",
          f"- graded rows: {len(graded)}; fail: {sum(r['verdict'] == 'fail' for r in graded)}",
          f"- netlist sha256: `{json.loads((work / 'provenance.json').read_text())['netlist_sha256']}`",
          f"- PDK: `{json.loads((work / 'provenance.json').read_text())['pdk_version']}`",
          f"- jobs: {'; '.join(jobs)}", "",
          "| State | Rows | Fail | Worst peak (V) | Peak time (us) | Worst case |",
          "|---|---|---|---|---|---|"]

    def line(state, group):
        w = max(group, key=lambda r: r["peak_vsg_v"])
        at = "DC" if w["t_peak_s"] in ("", None) else f"{w['t_peak_s'] * 1e6:.3f}"
        return (f"| {state} | {len(group)} | {sum(r['verdict'] == 'fail' for r in group)} | "
                f"{w['peak_vsg_v']:.6f} | {at} | `{w['id']}` |")

    for state in dict.fromkeys(r["state"] for r in graded):
        md.append(line(state, [r for r in graded if r["state"] == state]))
    if control:
        md += ["", "Control (core before the repair, same stimulus, not graded as this design):", ""]
        md += [f"- `{r['id']}`: {r['peak_vsg_v']:.6f} V" for r in rows if r["id"] in control]
    regs = [r for r in graded if r["state"].startswith("dc_reg")]
    if regs:
        md += ["", "| DC regulating load | VOUT min (V) | VOUT max (V) |", "|---|---|---|"]
        for load in LOADS:
            v = [r["vout_v"] for r in regs if r["load_a"] == load]
            md.append(f"| {load * 1e3:g} mA | {min(v):.6f} | {max(v):.6f} |")
    transient = [r for r in graded if r.get("voavg_enabled", "") != "" or r.get("voavg_heavy", "") != ""]
    if transient:
        md += ["", "Transient VOUT window means (V), over all output networks. A loop that",
               "oscillates (row 14, open) shows here as a mean away from 1.8 V.", "",
               "| Stimulus, window, load | min | median | max |", "|---|---|---|---|"]
        for stim, key, load in [("en", "voavg_enabled", x) for x in LOADS] + [("step", "voavg_heavy", "1m<->50m")]:
            v = sorted(r[key] for r in transient if r["stimulus"] == stim and r["load_a"] == load)
            if v:
                label = "50 mA" if stim == "step" else f"{load * 1e3:g} mA"
                md.append(f"| {stim}, {key[6:]}, {label} | {v[0]:.4f} | {v[len(v) // 2]:.4f} | {v[-1]:.4f} |")
    if bad:
        md += ["", "Units without a valid result:", ""]
        md += [f"- `{k}`: {v}" for k, v in sorted(bad.items())]
    with open(RECORDS / f"{name}.summary.md", "x") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md[:60]))


def select_conv(work: list[Path], campaigns: list[str], top: int = 2) -> list[dict]:
    """The ``top`` worst units of every transient state."""
    wanted, rows, _, _, _ = collect(work, campaigns)
    by_id = {u["id"]: u for u in wanted}
    picked = {}
    for state in dict.fromkeys(r["state"] for r in rows if r["stimulus"] in WINDOWS):
        group = sorted((r for r in rows if r["state"] == state and r["stimulus"] in WINDOWS),
                       key=lambda r: -r["peak_vsg_v"])
        for r in group[:top]:
            picked[r["id"]] = by_id[r["id"]]
    # The repaired core's two baseline cases are checked as well.
    picked.update({u["id"]: u for u in wanted if u["kind"] == "base" and u["core"] == "repaired"})
    return list(picked.values())


def conv_record(work: Path, record: str, base_work: list[tuple[list[Path], list[str]]],
                campaign: str = "conv") -> None:
    """Compare the fine-step runs with the runs they refine; keep their traces."""
    wanted, rows, bad, jobs, found = collect(work, [campaign])
    old_dt, new_dt = (DT, DT_FINE) if campaign == "conv" else (DT_FINE, DT_FINE / 4)
    coarse = {}
    for other, campaigns in base_work:
        for r in collect(other, campaigns)[1]:
            coarse[r["id"], r["state"]] = r["peak_vsg_v"]
    md = [f"# Gate-clamp record {record}: timestep convergence", "",
          f"{'The worst units of every transient state' if campaign == 'conv' else 'The units that had not converged'}, "
          f"rerun with the maximum step cut from "
          f"{old_dt * 1e6:g} to {new_dt * 1e6:g} us. Converged: change <= {CONV_TOL * 1e3:g} mV",
          "and both peaks within the limit.", "", f"- jobs: {'; '.join(jobs)}",
          f"- units: {len(wanted)}; without a valid result: {len(bad)}", "",
          "| State | Unit | Peak, coarse (V) | Peak, fine (V) | Change (mV) | Verdict |",
          "|---|---|---|---|---|---|"]
    of = {u["id"]: u["of"] for u in wanted}
    worst = {}
    for r in rows:
        a, b = coarse[of[r["id"]], r["state"]], r["peak_vsg_v"]
        if r["state"] not in worst or b > worst[r["state"]][0]:
            worst[r["state"]] = (b, r["id"])
        ok = abs(b - a) <= CONV_TOL and max(a, b) <= LIMIT
        md.append(f"| {r['state']} | `{of[r['id']]}` | {a:.6f} | {b:.6f} | {(b - a) * 1e3:+.3f} | "
                  f"{'pass' if ok else 'fail'} |")
    md += [f"- `{k}`: {v}" for k, v in bad.items()]
    md += ["", "Committed traces (time, VIN, EN, VOUT, EAOUT) of the worst fine-step unit per state:", ""]
    traces = RECORDS / f"{record}.{campaign}-traces"
    traces.mkdir()
    for uid in sorted({uid for _, uid in worst.values()}):
        wave = found[uid][0].parent / "wave.dat"
        with gzip.GzipFile(traces / f"{of[uid]}.wave.dat.gz", "xb", mtime=0) as out:
            out.write(wave.read_bytes())
        md.append(f"- [`{of[uid]}`]({record}.{campaign}-traces/{of[uid]}.wave.dat.gz): "
                  + ", ".join(s for s, (_, u) in worst.items() if u == uid))
    with open(RECORDS / f"{record}.{campaign}.summary.md", "x") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


def select_refine(work: Path, base_work: list[tuple[list[Path], list[str]]]) -> list[dict]:
    """conv units with a state that moved by more than ``CONV_TOL``."""
    wanted, rows, _, _, _ = collect(work, ["conv"])
    coarse = {}
    for other, campaigns in base_work:
        for r in collect(other, campaigns)[1]:
            coarse[r["id"], r["state"]] = r["peak_vsg_v"]
    by_id = {u["id"]: u for u in wanted}
    moved = {r["id"] for r in rows
             if abs(r["peak_vsg_v"] - coarse[by_id[r["id"]]["of"], r["state"]]) > CONV_TOL}
    return [u for u in wanted if u["id"] in moved]


def parse_works(args: list[str]) -> list[tuple[list[Path], list[str]]]:
    return [([Path(p).resolve() for p in a.split(":")[0].split(",")], a.split(":")[1].split(","))
            for a in args]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("stage", "probe", "submit", "reduce", "select", "conv-record",
                                       "select-refine", "refine-record"))
    ap.add_argument("work", type=Path)
    ap.add_argument("args", nargs="*")
    ap.add_argument("--local", action="store_true", help="submit: run a few units here, not on the fleet")
    ap.add_argument("--done", default="", help="stage: skip units with a result in these directories")
    ap.add_argument("--vin", default="", help="stage: only these supplies, comma separated")
    ap.add_argument("--chunk", type=int, default=ss.CHUNK, help="stage: units per fleet job")
    ap.add_argument("--wait", type=int, default=600, help="seconds to wait for fleet capacity")
    opts = ap.parse_args()
    works = [Path(p).resolve() for p in str(opts.work).split(",")]
    work = works[0]
    if opts.command == "stage":
        stage(work, opts.args, [Path(p).resolve() for p in opts.done.split(",") if p], opts.chunk,
              tuple(float(v) for v in opts.vin.split(",") if v) or VINS)
    elif opts.command == "probe":
        sys.exit(ss.probe(work, opts.args[0]))
    elif opts.command == "submit":
        sys.exit(ss.submit(work, opts.args, opts.wait, opts.local))
    elif opts.command == "reduce":
        reduce(works, opts.args[0], opts.args[1:])
    elif opts.command == "select":
        # select <work> <campaign ...>: write conv_select.json from a reduction.
        chosen = select_conv(works, opts.args)
        (HERE / "conv_select.json").write_text(json.dumps(chosen, indent=1) + "\n")
        print(len(chosen), "units selected")
    elif opts.command == "select-refine":
        # select-refine <conv-work> <work>:<campaign,...> ...: write refine_select.json.
        chosen = select_refine(work, parse_works(opts.args))
        (HERE / "refine_select.json").write_text(json.dumps(chosen, indent=1) + "\n")
        print(len(chosen), "units selected")
    else:
        # conv-record <conv-work> <record-id> <work>:<campaign,...> ...
        # refine-record <refine-work> <record-id> <conv-work>:conv
        conv_record(work, opts.args[0], parse_works(opts.args[1:]),
                    "conv" if opts.command == "conv-record" else "refine")


if __name__ == "__main__":
    main()
