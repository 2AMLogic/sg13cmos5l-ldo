#!/usr/bin/env python3
"""Pass-gate |Vsg| campaign (issue #31). See README.md.

    campaign.py stage  <work> <campaign ...>   # render decks and klt requests
    campaign.py probe  <work> <unit-id>        # one staged unit, local ngspice
    campaign.py submit <work> <campaign ...>   # staged requests to the batch fleet
    campaign.py reduce <work> <record-id> <campaign ...>
    campaign.py select <work> <campaign ...> --selection F   # worst units -> F (conv)
    campaign.py select-refine <conv-work> <work>:<campaign,...> ... --selection F
    campaign.py conv-record <conv-work> <record-id> <work>:<campaign,...> ...
    campaign.py select-winners <summary.md> --selection F    # state winners -> F
    campaign.py winners-record <work> <record-id>
    campaign.py select-bounds <winners.summary.md> --selection F   # edge peaks -> F
    campaign.py bounds-record <work> <record-id> --bound-work <dir>
    campaign.py phase-traces <refine-work> <record-id> <bounds.csv> --bound-work <dir>

``conv``, ``refine``, ``winners`` and ``bounds`` take their units from the selection file
named by ``stage --selection``. A selector writes a new file and never replaces
one, so runs in the same checkout cannot take each other's units. The staged
directory keeps the selection, and reduction reads only the staged copy.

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
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
REPO = SIM.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(SIM / "ldo-cmos5l-softstart"))

import phase_bounds  # noqa: E402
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
IQ_LIMIT = 30e-6
DISCHARGED_V = 1e-6
TIME_TOL = 1e-12  # Allow floating-point drift at transient endpoints.
VOUT_WINDOW = (1.764, 1.836)
#: Rounding slack when a reread peak is compared with the one selected from it.
PEAK_TOL = 1e-9
#: Largest allowed change of a worst peak when the maximum step is quartered.
CONV_TOL = 5e-3
DT, DT_FINE = 0.5e-6, 0.125e-6
CC_SCALES = (0.8, 1.2)

#: Transient windows in seconds, by stimulus. Each is graded separately.
WINDOWS = {
    "en": {"startup": (0, 600e-6), "en_fall": (600e-6, 850e-6), "disabled": (850e-6, 900e-6),
           "en_rise": (900e-6, 1200e-6), "quick_reenable": (1200e-6, 1500e-6),
           "short_apply": (1500e-6, 1550e-6), "short_held": (1550e-6, 1800e-6)},
    "step": {"regulating": (0, 100e-6), "step_up": (100e-6, 400e-6), "step_down": (400e-6, 700e-6)},
}
#: Windows over which VOUT is recorded (mean, minimum, maximum).
VOUT_AT = {"en": {"before_enable": (0, 50e-6), "enabled": (500e-6, 600e-6),
                  "before_short": (1400e-6, 1500e-6), "shorted": (1700e-6, 1800e-6)},
           "step": {"light": (50e-6, 100e-6), "heavy": (300e-6, 400e-6)}}
TSTOP = {"en": 1800e-6, "step": 700e-6}
#: The two baseline cases of issue #31, with the soft-start bench's own stimulus.
BASELINES = (("off2ms", dict(mos="ff", res="typ", temp=27, vin=3.63, load=1e-3, cout=1e-6, esr=0.0)),
             ("off5us", dict(mos="tt", res="typ", temp=27, vin=3.63, load=50e-3, cout=0.33e-6, esr=0.0)))
#: ngspice stops with "timestep too small" on an EN edge of these units at its
#: default truncation-error factor; tighter control gets them through.
TRTOL = {
    "en-en-fs-bcs-125c-330-i0-c330-e0": 3,
    "en-en-sf-wcs-27c-330-i50-c330-e0": 3,
    "en-en-fs-typ--40c-363-i50-c330-e0": 3,
    # One replay with OpenVAF-Reloaded v24.0.1mob models (the sim/README.md build)
    # stopped at 488.516 us at the default factor. Other builds of the same
    # sources get through, so convergence here depends on the build and host.
    "en-en-fs-wcs--40c-363-i50-c330-e0": 3,
}
CAMPAIGNS = ("dc", "en", "step", "cc", "base", "conv", "refine", "winners", "bounds")
#: Campaigns whose units come from an earlier reduction.
SELECTIONS = ("conv", "refine", "winners", "bounds")
#: (maximum step, phases) of the successive levels of a phase-swept bound.
BOUND_LEVELS = ((DT_FINE / 4, 4), (DT_FINE / 16, 8), (DT_FINE / 64, 16))
#: The staged copy, covered by the run manifest.
SELECTION = "selection.json"
BOUND_EVIDENCE = "bounds-evidence.json"
WRDATA = "wrdata wave.dat v(vin) v(en) v(vout) v(xtop.eaout)"
WAVE_HEADER = ("time", "v(vin)", "v(en)", "v(vout)", "v(xtop.eaout)")
TRACE_PEAK_TOL = 1e-8  # Allow 10 nV numerical variation in an independent replay.
ROUNDING_V = 5e-7  # Half a unit of the sixth decimal printed in records.
WINNER_COLUMNS = ("state", "unit", "source", "grid_peak_v", "replay_peak_v")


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
    elif campaign == "bounds":
        if select is None:
            raise SystemExit(f"{campaign}: no selection")
        out = [dict(u) for u in select]  # already one unit per step and phase
    elif campaign in SELECTIONS:
        if select is None:
            raise SystemExit(f"{campaign}: no selection")
        for u in select:
            # conv: the worst transient units at a quarter step. refine: a quarter
            # of that again. winners: the original step, to keep the waveform.
            dt = {"conv": DT_FINE, "refine": DT_FINE / 4, "winners": u["dt"]}[campaign]
            out.append(dict(u, id=f"{campaign}-{u['id']}", of=u["id"], dt=dt, wave=True))
    else:
        raise SystemExit(f"unknown campaign {campaign}")
    return out


def netlist_name(u: dict) -> str:
    if u.get("core") == "control":
        return "control.spice"
    return "core.spice" if u["cc"] == 1.0 else f"core_cc{int(round(u['cc'] * 100))}.spice"


def meas_lines(windows: dict, vout_at: dict) -> str:
    # ngspice's meas command reports rounded extrema. Reduce the actual
    # simulated samples in ngspice and print the doubles with numdgt=17.
    lines = []
    for name, (a, b) in windows.items():
        lines.extend((
            f"let in_window = (time >= {a - TIME_TOL!r}) & (time <= {b + TIME_TOL!r})",
            f"let pk_{name} = vecmax(in_window * vsg)",
            f"let is_peak = in_window & (vsg = pk_{name})",
            f"let tpk_{name} = vecmin(time + (1 - is_peak) * (1 + tend))",
            f"print pk_{name} tpk_{name}",
        ))
    for name, (a, b) in vout_at.items():
        for op in ("avg", "min", "max"):
            lines.append(f"meas tran vo{op}_{name} {op} v(vout) from={a:.7g} to={b:.7g}")
    return "\n".join(lines)


def stimulus(u: dict) -> tuple[dict[str, str], dict, dict, float]:
    """(deck fields, stress windows, VOUT windows, stop time)."""
    v = f"{u['vin']:.2f}"
    rload = f"Rload VOUT 0 {1.8 / u['load']:.6g}" if u["load"] else "* no load"
    short = "* no short"
    ic = "* start at operating point"

    def output_switch(release: float, fault: str = "") -> str:
        # Ground the output before enable, then isolate the discharge path.
        # A short release edge brackets the start of the EN ramp.
        return (f"Vsh SH 0 PWL(0 1 {release - 1e-9:.12g} 1 {release + 1e-9:.12g} 0{fault})\n"
                "Ssh VOUT 0 SH 0 swshort\n.model swshort sw vt=0.5 vh=0.1 ron=10m roff=1g")

    if u["kind"] in ("en", "base"):
        ic = ".ic v(vout)=0" + (" v(coutn)=0" if u["esr"] else "")
    state = u.get("bound_state")
    shift = u.get("edge_delay", 0.0)
    fall_us = 600 + (shift * 1e6 if state == "en_fall" else 0)
    release_us = 400 + (shift * 1e6 if state == "step_down" else 0)
    if u["kind"] == "en":
        en = (f"PWL(0 0 50u 0 51u {v} {fall_us:.12g}u {v} {fall_us + 1:.12g}u 0 "
              f"900u 0 901u {v} 1200u {v} 1201u 0 1205u 0 1206u {v})")
        load = rload
        short = output_switch(50e-6, " 1500u 0 1501u 1")
    elif u["kind"] == "step":
        en = f"dc {v}"
        load = f"Iload VOUT 0 PWL(0 1m 100u 1m 101u 50m {release_us:.12g}u 50m {release_us + 1:.12g}u 1m)"
    else:  # base: the soft-start bench's EN profile and load
        pwl, tstop = ss.PROFILES[u["profile"]]
        tstop = ssreduce.seconds(tstop)
        release = ssreduce.seconds(pwl.split()[2])
        return ({"EN": f"PWL({pwl.replace('V', v)})", "LOAD": rload,
                 "SHORT": output_switch(release), "IC": ic},
                {"whole": (0, tstop)}, {"before_enable": (0, release), "whole": (0, tstop)}, tstop)
    fields = {"EN": en, "LOAD": load, "SHORT": short, "IC": ic}
    windows = WINDOWS[u["kind"]]
    if state:
        start, end = windows[state]
        start, end = start + shift, end + shift
        # The larger interval bounds the entire event even when the switch
        # opens partway through the last settled ripple cycle.
        windows = {"event": (start, end), "envelope": (start - u["period"], end)}
        pre = {"before_enable": VOUT_AT["en"]["before_enable"]} if u["kind"] == "en" else {}
        return fields, windows, pre, end
    return fields, windows, VOUT_AT[u["kind"]], TSTOP[u["kind"]]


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
        "WRDATA": WRDATA if wave else "* no waveform",
    })
    return fill("tran.spice.tmpl", fields), ["wave.dat"] if wave else []


def staged_selections(works: list[Path], campaigns: list[str]) -> dict[str, list[dict]]:
    """The selections stored with the staged runs; all directories must agree."""
    wanted = [c for c in campaigns if c in SELECTIONS]
    if not wanted:
        return {}
    out = {}
    for d in works:
        _, staged = ss.verify(d)
        if SELECTION not in staged:
            raise SystemExit(f"{d}: the staged run holds no selection")
        stored = json.loads((d / SELECTION).read_text())
        for campaign in wanted:
            if campaign not in stored:
                raise SystemExit(f"{d}: the staged run holds no {campaign} selection")
            if out.setdefault(campaign, stored[campaign]) != stored[campaign]:
                raise SystemExit(f"staged directories hold different {campaign} selections")
    return out


def write_selection(path: Path, campaign: str, chosen: list[dict], evidence: dict | None = None) -> None:
    """Write a new selection file. An existing one is never replaced."""
    selection = {"campaign": campaign, "units": chosen}
    if evidence is not None:
        selection["evidence"] = evidence
    try:
        with open(path, "x") as f:
            f.write(json.dumps(selection, indent=1) + "\n")
    except FileExistsError:
        raise SystemExit(f"{path} exists: give every selection its own file")


def read_selections(paths: list[Path], campaigns: list[str]) -> tuple[dict[str, list[dict]], dict]:
    """Exactly one named file for each campaign that takes a selection."""
    out, evidence = {}, {}
    for path in paths:
        stored = json.loads(path.read_text())
        campaign = stored["campaign"]
        if campaign not in campaigns or campaign not in SELECTIONS:
            raise SystemExit(f"{path}: a {campaign} selection, which this stage does not take")
        if campaign in out:
            raise SystemExit(f"two {campaign} selections given")
        out[campaign] = stored["units"]
        if campaign == "bounds":
            evidence = stored.get("evidence", {})
    missing = [c for c in campaigns if c in SELECTIONS and c not in out]
    if missing:
        raise SystemExit(f"{', '.join(missing)}: name the selection with --selection")
    return out, evidence


def staged_bound_evidence(work: Path, files: dict[str, str]) -> dict:
    """Read the period evidence and tie it to the actual staged model files."""
    if BOUND_EVIDENCE not in files:
        raise SystemExit(f"{work}: no staged phase evidence; select and stage again")
    evidence = json.loads((work / BOUND_EVIDENCE).read_text())
    models = {name: digest for name, digest in files.items() if name.startswith(("models/", "osdi/"))}
    if evidence["models"] != models or evidence["netlist_sha256"] != files.get("core.spice"):
        raise SystemExit(f"{work}: phase evidence uses a different netlist or model build")
    return evidence


def copy_models(work: Path, pdk) -> dict[str, str]:
    hashes = {}
    for sub, files in (("models", pdk.model_closure()), ("osdi", pdk.osdi)):
        (work / sub).mkdir(parents=True, exist_ok=True)
        for source in files:
            name = f"{sub}/{source.name}"
            shutil.copyfile(source, work / name)
            hashes[name] = ss.sha256(work / name)
    return hashes


def scaled_netlist(text: str, scale: float) -> str:
    scaled, n = re.subn(r"(?m)^(XCc .*? w=)170e-6 ", rf"\g<1>{170e-6 * scale:.4g} ", text)
    if n != 1:
        raise SystemExit("XCc w=170e-6 not found")
    return scaled


def stage(work: Path, campaigns: list[str], done: list[Path] = (), chunk: int = ss.CHUNK,
          vins: tuple[float, ...] = VINS, netlist: Path = NETLIST,
          selection_files: list[Path] = (), model_build: dict | None = None) -> None:
    """``done``: earlier staged directories; units with a result there are left out."""
    skip = set()
    evidence = {}
    if done:
        if selection_files:
            raise SystemExit("--done reuses the earlier selection; drop --selection")
        selections = staged_selections(done, campaigns)
        previous = provenance(done)
        if previous["netlist_sha256"] != ss.sha256(netlist):
            raise SystemExit("--done uses a different netlist")
        if not any((model_build or {}).values()):
            model_build = previous.get("model_build")
        _, rows, _, _, _ = collect(done, campaigns)
        skip = {row["id"] for row in rows}
        if "bounds" in campaigns:
            evidence = staged_bound_evidence(done[0], ss.verify(done[0])[1])
    else:
        selections, evidence = read_selections(selection_files, campaigns)
    if work.exists() and any(work.iterdir()):
        raise SystemExit(f"{work} is not empty: a staged run is never overwritten")
    work.mkdir(parents=True, exist_ok=True)
    pdk = pdk_mod.find_pdk(SIM)
    if pdk.version != toolchain.load_pins(SIM)["pdk_version"]:
        raise SystemExit(f"PDK {pdk.version} is not the pin")
    models = copy_models(work, pdk)
    text = netlist.read_text()
    (work / "core.spice").write_text(text)
    if "bounds" in campaigns:
        if not evidence:
            raise SystemExit("phase selection has no period evidence; run select-bounds again")
        if (models != evidence["models"] or pdk.version != evidence["pdk_version"]
                or ss.sha256(work / "core.spice") != evidence["netlist_sha256"]):
            raise SystemExit("phase selection uses a different netlist or model build")
        bound_groups(selections["bounds"], evidence)
        (work / BOUND_EVIDENCE).write_text(json.dumps(evidence, indent=1) + "\n")
    shutil.copyfile(CONTROL, work / "control.spice")
    for scale in CC_SCALES:
        (work / f"core_cc{int(round(scale * 100))}.spice").write_text(scaled_netlist(text, scale))
    inputs = [{"path": f"osdi/{p.name}", "name": f"osdi/{p.name}"} for p in pdk.osdi]
    name, decks, staged_units = "-".join(campaigns), [], []
    for campaign in campaigns:
        for u in (u for u in units(campaign, selections.get(campaign)) if u["id"] not in skip and u["vin"] in vins):
            deck_text, outputs = render(u, pdk)
            (work / f"{u['id']}.spice").write_text(deck_text)
            timeout = 1800 if u.get("wave") or u["kind"] == "base" or "bound_state" in u else 120
            deck = {"id": u["id"], "deck": f"{u['id']}.spice", "inputs": inputs, "timeout_s": timeout}
            if outputs:
                deck["outputs"] = outputs
            decks.append(deck)
            staged_units.append(u)
    for n in range(0, len(decks), chunk):
        (work / f"{name}.{n // chunk}.request.json").write_text(json.dumps(
            {"engine": "ngspice", "models": {"pdk": "ihp-sg13g2"},
             "batch": {"job_timeout_s": 3600}, "options": {"max_workers": 8},
             "decks": decks[n:n + chunk]}, indent=1) + "\n")
    if selections:
        (work / SELECTION).write_text(json.dumps(selections, indent=1) + "\n")
    (work / "units.json").write_text(json.dumps(staged_units) + "\n")
    (work / "provenance.json").write_text(json.dumps(
        {"pdk_version": pdk.version, "file_sha256": pdk.file_hashes(),
         "netlist_sha256": ss.sha256(netlist), "control_sha256": ss.sha256(CONTROL),
         "model_build": model_build or {}},
        indent=1) + "\n")
    ss.write_manifest(work)
    print(name, len(decks), "decks")


def local_ngspice_major() -> int:
    version = subprocess.check_output(["ngspice", "--version"], text=True)
    engine_version = toolchain.parse_ngspice_major(version)
    if engine_version is None or engine_version < toolchain.load_pins(SIM)["ngspice_min_major"]:
        raise SystemExit("local ngspice is older than the simulation toolchain requires")
    return engine_version


def submit_local(work: Path, campaigns: list[str], workers: int) -> int:
    """Run the same staged requests with ngspice on a shared local worker pool."""
    manifest, staged = ss.verify(work)
    pattern = re.compile(rf"{re.escape('-'.join(campaigns))}\.\d+\.request\.json")
    requests = {p: json.loads((work / p).read_text())["decks"] for p in staged if pattern.fullmatch(p)}
    if not requests:
        raise SystemExit(f"{work}: no staged requests for {', '.join(campaigns)}")
    engine_version = local_ngspice_major()
    root = work / ss.LOCAL_KLT
    root.mkdir(parents=True, exist_ok=True)
    attempt = Path(tempfile.mkdtemp(prefix="ngspice.", dir=root))
    inputs = attempt / "inputs"
    ss.copy_staged(work, inputs, staged)
    print(f"local ngspice {engine_version}: attempt {attempt}", flush=True)

    def simulate(task):
        request, deck = task
        uid = deck["id"]
        directory = attempt / "results" / Path(request).stem / uid
        directory.mkdir(parents=True)
        for name in ("models", "osdi", "core.spice", "control.spice", "core_cc80.spice", "core_cc120.spice"):
            (directory / name).symlink_to(inputs / name)
        stdout = directory / "stdout.log"
        with stdout.open("wb") as log:
            try:
                code = subprocess.run(["ngspice", "-n", "-b", str(inputs / deck["deck"])],
                                      cwd=directory, stdout=log, stderr=subprocess.STDOUT,
                                      timeout=deck["timeout_s"]).returncode
            except subprocess.TimeoutExpired:
                code = 124
        outputs = {name: ss.sha256(directory / name)
                   for name in deck.get("outputs", []) if (directory / name).is_file()}
        missing = [name for name in deck.get("outputs", []) if name not in outputs]
        return request, dict(id=uid, exit_code=code, stdout=f"{uid}/{stdout.name}",
                             stdout_sha256=ss.sha256(stdout), output_sha256=outputs,
                             missing_outputs=missing)

    jobs = [(name, deck) for name, decks in requests.items() for deck in decks]
    # The fine traces and the lowest-ESR 0.33 µF networks can run much longer.
    jobs.sort(key=lambda job: (not job[1].get("outputs"),
                               "-c330-e0" not in job[1]["id"],
                               not job[1]["id"].startswith("base-")))
    results = {name: [] for name in requests}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for name, unit in pool.map(simulate, jobs):
            results[name].append(unit)
    environment = {"engine_version": str(engine_version)}
    digests = {}
    for name, units_done in results.items():
        report = attempt / "results" / Path(name).stem / "report.json"
        report.write_text(json.dumps(dict(backend="local-parallel", environment=environment,
                                          units=units_done)) + "\n")
        digests[name] = ss.sha256(report)
    pending = attempt / (ss.RECEIPT + ".tmp")
    pending.write_text(json.dumps(dict(manifest=manifest, reports=digests)) + "\n")
    pending.replace(attempt / ss.RECEIPT)
    return int(any(u["exit_code"] or u["missing_outputs"] for group in results.values() for u in group))


# ---------------------------------------------------------------- reduction

VALUE = re.compile(r"(?m)^(\w+)\s+=\s+([-+]?\d+(?:\.\d*)?(?:[eE][-+]?\d+)?)")


def parse(stdout: str) -> dict[str, float]:
    return {name: float(value) for name, value in VALUE.findall(stdout)}


def rows_for(u: dict, got: dict) -> list[dict]:
    """One result row per graded state of a unit; raises if a value is missing."""
    base = {"id": u["id"], "stimulus": u["kind"], "mos": u["mos"], "res": u["res"],
            "temp_c": u["temp"], "vin_v": u["vin"], "cc_scale": u["cc"]}

    def value(name):
        x = got[name]
        if not math.isfinite(x):
            raise ValueError(f"{name} is not finite")
        return x

    rows = []
    if u["kind"] == "dc":
        for state, load in (("reg0", 0.0), ("reg1", 1e-3), ("reg50", 50e-3),
                            ("dis", 0.0), ("short", None)):
            vsg = value(f"vsg_{state}")
            vout = 0.0 if state == "short" else value(f"vout_{state}")
            iq = value(f"iq_{state}") if state in ("reg0", "reg50") else ""
            ok = vsg <= LIMIT
            if state.startswith("reg"):
                ok = ok and VOUT_WINDOW[0] <= vout <= VOUT_WINDOW[1]
            if iq != "":
                ok = ok and iq < IQ_LIMIT
            rows.append(dict(base, state=f"dc_{state}", load_a="" if load is None else load,
                             cout_f="", esr_ohm="", peak_vsg_v=vsg, t_peak_s="",
                             vout_v=vout, iq_a=iq, verdict="pass" if ok else "fail"))
        return rows
    _, windows, vout_at, tstop = stimulus(u)
    tend = value("tend")
    if abs(tend - tstop) > TIME_TOL:
        raise ValueError(f"transient stopped at {tend:g} s")
    vout = {f"vo{op}_{n}": value(f"vo{op}_{n}") for n in vout_at for op in ("avg", "min", "max")}
    if "before_enable" in vout_at:
        residual = max(abs(vout[f"vo{op}_before_enable"]) for op in ("min", "max"))
        if residual > DISCHARGED_V:
            raise ValueError(f"VOUT before enable reached {residual:g} V")
    for state, (start, end) in windows.items():
        vsg = value(f"pk_{state}")
        at = value(f"tpk_{state}")
        if not start - TIME_TOL <= at <= end + TIME_TOL:
            raise ValueError(f"{state} has no peak sample in its time window")
        row = dict(base, state=state, load_a="1m<->50m" if u["kind"] == "step" else u["load"],
                   cout_f=u["cout"], esr_ohm=u["esr"], peak_vsg_v=vsg, t_peak_s=at,
                   vout_v="", verdict="pass" if vsg <= LIMIT else "fail")
        rows.append(row)
    rows[0].update(vout)
    return rows


def provenance(works: list[Path]) -> dict:
    sources = [json.loads((d / "provenance.json").read_text()) for d in works]
    if any(source != sources[0] for source in sources[1:]):
        raise SystemExit("staged directories use different netlists or PDK files")
    return sources[0]


def model_lines(source: dict) -> list[str]:
    """The compiled-model build behind a run, from its staged provenance."""
    build = source.get("model_build", {})
    return [*(f"- `{Path(k).name}` sha256: `{v}`" for k, v in sorted(source.get("file_sha256", {}).items())
              if k.endswith(".osdi")),
            f"- OpenVAF-Reloaded: {build.get('openvaf') or 'not recorded'}; "
            f"`--target-cpu`: {build.get('target_cpu') or 'not recorded'}"]


def collect(works: list[Path], campaigns: list[str]):
    """Grade the requested grid, using either local or fleet receipts for a shard."""
    selections = staged_selections(works, campaigns)
    wanted = {u["id"]: u for campaign in campaigns for u in units(campaign, selections.get(campaign))}
    found, jobs = {}, []
    for d in works:
        manifest, staged = ss.verify(d)
        for local in (False, True):
            more, names = ssreduce.found_units(d, manifest, staged, local=local)
            found.update(more)
            jobs += names
    provenance(works)
    rows, bad = [], {}
    for uid, u in wanted.items():
        try:
            if uid not in found:
                raise ValueError("no completed result")
            stdout, missing, digest_errors = found[uid]
            if missing:
                raise ValueError("missing outputs " + ", ".join(missing))
            if digest_errors:
                raise ValueError("; ".join(digest_errors))
            if u.get("wave") and not (stdout.parent / "wave.dat").is_file():
                raise ValueError("missing waveform")
            rows += rows_for(u, parse(stdout.read_text(errors="replace")))
        except (ValueError, KeyError, OSError) as exc:
            bad[uid] = str(exc)
    return list(wanted.values()), rows, bad, jobs, found


COLUMNS = ("id", "stimulus", "state", "mos", "res", "temp_c", "vin_v", "load_a", "cout_f",
           "esr_ohm", "cc_scale", "peak_vsg_v", "t_peak_s", "vout_v", "iq_a", "verdict",
           *(f"vo{op}_{n}" for names in (VOUT_AT["en"], VOUT_AT["step"], {"whole": 0})
             for n in names for op in ("avg", "min", "max")))


def reduce(works: list[Path], record: str, campaigns: list[str]) -> int:
    wanted, rows, bad, jobs, _ = collect(works, campaigns)
    source = provenance(works)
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
          f"limit {LIMIT} V, graded before rounding. DC regulating rows also check VOUT",
          f"and, at 0 and 50 mA, quiescent current < {IQ_LIMIT * 1e6:g} µA.", "",
          f"- units requested: {len(wanted)}. Without a valid result: {len(bad)}.",
          f"- graded rows: {len(graded)}. Failed: {sum(r['verdict'] == 'fail' for r in graded)}.",
          f"- gate stress over {LIMIT} V: {sum(r['peak_vsg_v'] > LIMIT for r in graded)} rows",
          f"- netlist sha256: `{source['netlist_sha256']}`",
          f"- PDK: `{source['pdk_version']}`", *model_lines(source),
          *(f"- job: {job}" for job in jobs), "",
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
        md += ["", "| DC regulating load | VOUT min (V) | VOUT max (V) | Worst IQ (µA) | IQ worst case |",
               "|---|---|---|---|---|"]
        for load in LOADS:
            group = [r for r in regs if r["load_a"] == load]
            v = [r["vout_v"] for r in group]
            iq = max((r for r in group if r["iq_a"] != ""), key=lambda r: r["iq_a"], default=None)
            current = f"{iq['iq_a'] * 1e6:.4f} | `{iq['id']}`" if iq else "— | —"
            md.append(f"| {load * 1e3:g} mA | {min(v):.6f} | {max(v):.6f} | {current} |")
    cold = [max(abs(r["vomin_before_enable"]), abs(r["vomax_before_enable"]))
            for r in graded if "vomin_before_enable" in r]
    if cold:
        md += ["", f"Largest residual |VOUT| before first enable: {max(cold) * 1e6:.4f} µV",
               f"over {len(cold)} starts (limit {DISCHARGED_V * 1e6:g} µV)."]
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
    return int(bool(bad) or any(r["verdict"] == "fail" for r in graded))


def select_conv(work: list[Path], campaigns: list[str], top: int = 2) -> list[dict]:
    """The ``top`` worst units of every transient state."""
    wanted, rows, bad, _, _ = collect(work, campaigns)
    if bad:
        raise SystemExit(f"cannot select worst units: {len(bad)} results missing or invalid")
    by_id = {u["id"]: u for u in wanted}
    picked = {}
    ranked = sorted((r for r in rows if r["stimulus"] in WINDOWS), key=lambda r: -r["peak_vsg_v"])
    states = dict.fromkeys(r["state"] for r in ranked)
    for state in states:
        group = [r for r in ranked if r["state"] == state]
        chosen = group[:top]
        if state in ("en_fall", "step_up", "step_down"):
            # Also bracket the low-capacitance networks where phase-dependent
            # peaks shifted in the earlier campaign.
            chosen += [r for r in group if r["cout_f"] == 0.33e-6][:top]
        for r in chosen:
            picked[r["id"]] = by_id[r["id"]]
    # Keep the nominal-capacitor load-release regression even when a Miller
    # corner outranks it in a new sweep (PR #36, 1.70 V phase-dependent shift).
    release = "step-step-ss-wcs--40c-363-i1-c330-e0"
    if release in by_id:
        picked[release] = by_id[release]
    # The repaired core's two baseline cases are checked as well.
    picked.update({u["id"]: u for u in wanted if u["kind"] == "base" and u["core"] == "repaired"})
    return [dict(u, prior_peaks_v={r["state"]: r["peak_vsg_v"] for r in rows if r["id"] == uid})
            for uid, u in picked.items()]


def conv_record(works: list[Path], record: str, base_work: list[tuple[list[Path], list[str]]],
                campaign: str = "conv", bound_work: Path | None = None, workers: int = 2) -> int:
    """Compare the fine-step runs with the runs they refine; keep their traces."""
    wanted, rows, bad, jobs, found = collect(works, [campaign])
    source = provenance(works + [d for other, _ in base_work for d in other])
    new_dt = DT_FINE if campaign == "conv" else DT_FINE / 4
    coarse = {}
    for other, campaigns in base_work:
        for r in collect(other, campaigns)[1]:
            coarse[r["id"], r["state"]] = r["peak_vsg_v"]
    md = [f"# Gate-clamp record {record}: timestep convergence", "",
          f"{'Worst units of each transient state' if campaign == 'conv' else 'Step-sensitive units'},",
          f"rerun with a maximum step of {new_dt * 1e6:g} µs. Converged peaks differ by",
          f"at most {CONV_TOL * 1e3:g} mV and remain within {LIMIT} V.", "",
          f"- netlist sha256: `{source['netlist_sha256']}`", f"- PDK: `{source['pdk_version']}`",
          *model_lines(source), *(f"- job: {job}" for job in jobs),
          f"- units requested: {len(wanted)}. Without a valid result: {len(bad)}.", "",
          "| State | Unit | Peak, coarse (V) | Peak, fine (V) | Change (mV) | Verdict |",
          "|---|---|---|---|---|---|"]
    worst = {}
    over_limit = 0
    pending = []
    by_id = {u["id"]: u for u in wanted}
    for r in rows:
        uid, state = r["id"], r["state"]
        key = (by_id[uid]["of"], state)
        if key not in coarse:
            bad[uid] = f"no coarse result for {key[0]}"
            continue
        a, b = coarse[key], r["peak_vsg_v"]
        selected = by_id[uid].get("prior_peaks_v", {}).get(state)
        # conv was selected from these coarse peaks. A refine selection holds the
        # larger of coarse and fine, so its conv peak cannot exceed it.
        if selected is not None and (a > selected + PEAK_TOL or
                                     (campaign == "conv" and a < selected - PEAK_TOL)):
            bad[uid] = f"{state}: earlier peak {a:.6f} V does not match the selection ({selected:.6f} V)"
            continue
        if state not in worst or b > worst[state][0]:
            worst[state] = (b, uid)
        if max(a, b) > LIMIT:
            over_limit += 1
            verdict = "over limit"
        elif abs(b - a) > CONV_TOL:
            verdict = "step-sensitive"
        else:
            verdict = "converged"
        if campaign == "refine" and (verdict == "step-sensitive" or phase_candidate(by_id[uid], state)):
            unit = by_id[uid]
            prior = max(a, b, unit.get("prior_peaks_v", {}).get(state, 0.0))
            pending.append((dict(unit, prior_peak_v=prior), state, found[uid][0].parent / "wave.dat"))
        md.append(f"| {state} | `{key[0]}` | {a:.6f} | {b:.6f} | {(b - a) * 1e3:+.3f} | "
                  f"{verdict} |")
    md += ["", f"Comparisons over {LIMIT} V: {over_limit}. Units without a valid comparison: {len(bad)}."]
    md += [f"- `{k}`: {v}" for k, v in sorted(bad.items())]
    unresolved = len(pending)
    if pending and bound_work is not None:
        # collect() has already verified each input directory and their common provenance.
        version = local_ngspice_major()
        results, unresolved = phase_bounds.run(pending, works[0], bound_work, workers, run_bound,
                                               LIMIT, CONV_TOL, RECORDS / f"{record}.bounds.csv")
        md.extend(results)
        md += ["", f"Phase and finer-step simulations used local ngspice {version}."]
        lines, missed = phase_traces([u for u, _, _ in pending], works[0], record,
                                     RECORDS / f"{record}.bounds.csv", bound_work)
        md.extend(lines)
        unresolved += missed
    if campaign == "refine":
        md += ["", f"Unresolved timestep or phase bounds: {unresolved}."]
    md += ["", "Committed traces (time, VIN, EN, VOUT, EAOUT) cover the worst fine-step",
           "unit per state and each simulated baseline replay.", ""]
    traces = RECORDS / f"{record}.{campaign}-traces"
    traces.mkdir()
    trace_ids = {uid for _, uid in worst.values()}
    trace_ids.update(r["id"] for r in rows if r["stimulus"] == "base" and r["id"] not in bad)
    for uid in sorted(trace_ids):
        wave = found[uid][0].parent / "wave.dat"
        parent_id = by_id[uid]["of"]
        with wave.open("rb") as src, gzip.GzipFile(traces / f"{parent_id}.wave.dat.gz", "xb", mtime=0) as out:
            shutil.copyfileobj(src, out)
        states = ", ".join(state for state, (_, winner) in worst.items() if winner == uid)
        md.append(f"- [`{parent_id}`]({record}.{campaign}-traces/{parent_id}.wave.dat.gz) — "
                  f"{states or 'baseline replay'}")
    with open(RECORDS / f"{record}.{campaign}.summary.md", "x") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))
    return int(bool(bad) or over_limit > 0 or unresolved > 0)


def phase_traces(selected: list[dict], work: Path, record: str, table: Path,
                 scratch: Path) -> tuple[list[str], int]:
    """Replay and save, per state, the phase run with the largest envelope."""
    with table.open(newline="") as f:
        rows = list(csv.DictReader(f))
    best = {}
    for r in rows:
        if r["state"] not in best or float(r["envelope_v"]) > float(best[r["state"]]["envelope_v"]):
            best[r["state"]] = r
    by_id = {u["id"]: u for u in selected}
    traces = RECORDS / f"{record}.phase-traces"
    traces.mkdir()
    md = ["", "### Largest phase-sweep measurement per state", "",
          "The run with the largest envelope in each state, replayed with its waveform.",
          f"Upper is that envelope plus {CONV_TOL * 1e3:g} mV. Corner, timestep and phase are below.", "",
          "| State | Unit | Step (ns) | Phase | Delay (µs) | Event (V) @ µs | Envelope (V) @ µs "
          "| Upper (V) | Trace |",
          "|---|---|---|---|---|---|---|---|---|"]
    missed = 0
    for state, r in sorted(best.items()):
        uid, period = r["id"], float(r["period_s"])
        dt, delay = float(r["dt_s"]), float(r["delay_s"])
        event, envelope = float(r["event_peak_v"]), float(r["envelope_v"])
        event_t, envelope_t = float(r["event_time_s"]), float(r["envelope_time_s"])
        name = f"{state}.{uid}.wave.dat.gz"
        try:
            u = dict(by_id[uid], wave=True, dt=dt, bound_state=state, period=period, edge_delay=delay)
            directory = scratch / f"phase-trace-{state}"
            trace_run(u, work, directory, render(u, pdk_mod.find_pdk(SIM))[0])
            sampled = wave_peaks(directory / "wave.dat", stimulus(u)[1])
            for key, voltage, time in (("event", event, event_t), ("envelope", envelope, envelope_t)):
                if (abs(sampled[key][0] - voltage) > TRACE_PEAK_TOL
                        or abs(sampled[key][1] - time) > TIME_TOL):
                    raise ValueError(f"{key} replay differs: {sampled[key]} != {(voltage, time)}")
            with (directory / "wave.dat").open("rb") as src, gzip.GzipFile(traces / name, "xb", mtime=0) as out:
                shutil.copyfileobj(src, out)
            link = f"[trace]({traces.name}/{name})"
        except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
            link = f"replay failed: {error}"
            missed += 1
        md.append(f"| {state} | `{uid}` | {dt * 1e9:.10g} | {r['phase']}/{r['phases']} | {delay * 1e6:.6f} | "
                  f"{event:.6f} @ {event_t * 1e6:.6f} | {envelope:.6f} @ {envelope_t * 1e6:.6f} | "
                  f"{envelope + CONV_TOL:.6f} | {link} |")
    return md, missed


def phase_candidate(unit, state):
    return unit.get("cout") == 0.33e-6 and state in ("en_fall", "step_down")


def phase_traces_record(work: Path, record: str, table: Path, scratch: Path) -> int:
    """``phase_traces`` for a committed bounds table, from a staged refine run."""
    selected = staged_selections([work], ["refine"])["refine"]
    source = provenance([work])
    scratch = scratch.resolve()
    scratch.mkdir(parents=True)
    lines, missed = phase_traces(units("refine", selected), work, record, table, scratch)
    md = [f"# Gate-clamp record {record}: phase-sweep waveforms", "",
          f"Waveforms for the largest measurements in [`{table.name}`]({table.name}).",
          "A replay must match voltage within 10 nV and time within 1 ps.", "",
          f"- netlist sha256: `{source['netlist_sha256']}`", f"- PDK: `{source['pdk_version']}`",
          *model_lines(source), f"- Replay: local ngspice {local_ngspice_major()}.",
          *lines, "", f"Replays that failed: {missed}."]
    with (RECORDS / f"{record}.phase-traces.summary.md").open("x") as out:
        out.write("\n".join(md) + "\n")
    print("\n".join(md))
    return int(missed > 0)


def run_bound(unit, state, period, delay, dt, work, directory):
    """Rerun the same circuit up through the complete edge window."""
    directory.mkdir(parents=True)
    for name in ("models", "osdi", netlist_name(unit)):
        (directory / name).symlink_to(work / name)
    u = dict(unit, wave=False, dt=dt, bound_state=state, period=period, edge_delay=delay)
    deck, _ = render(u, pdk_mod.find_pdk(SIM))
    (directory / "bound.spice").write_text(deck)
    with (directory / "stdout.log").open("w") as log:
        subprocess.run(["ngspice", "-n", "-b", "bound.spice"], cwd=directory, check=True,
                       stdout=log, stderr=subprocess.STDOUT, timeout=300)
    rows = rows_for(u, parse((directory / "stdout.log").read_text()))
    event, envelope = rows[0], rows[-1]
    return event["peak_vsg_v"], event["t_peak_s"], envelope["peak_vsg_v"], envelope["t_peak_s"]


def select_refine(works: list[Path], base_work: list[tuple[list[Path], list[str]]]) -> list[dict]:
    """conv units with a state that moved by more than ``CONV_TOL``."""
    wanted, rows, bad, _, _ = collect(works, ["conv"])
    if bad:
        raise SystemExit(f"cannot select refinement: {len(bad)} results missing or invalid")
    coarse = {}
    for other, campaigns in base_work:
        for r in collect(other, campaigns)[1]:
            coarse[r["id"], r["state"]] = r["peak_vsg_v"]
    by_id = {u["id"]: u for u in wanted}
    moved = set()
    prior_peaks = {uid: {} for uid in by_id}
    for r in rows:
        u, state = by_id[r["id"]], r["state"]
        first = coarse[u["of"], state]
        prior_peaks[u["id"]][state] = max(first, r["peak_vsg_v"])
        if phase_candidate(u, state) or abs(r["peak_vsg_v"] - first) > CONV_TOL:
            moved.add(u["id"])
    return [dict(u, prior_peaks_v=prior_peaks[u["id"]]) for u in wanted if u["id"] in moved]


def select_winners(summary: Path) -> list[dict]:
    """The unit behind each transient state's worst peak in a full-grid record."""
    match = re.search(r"netlist sha256: `([0-9a-f]{64})`", summary.read_text())
    if not match:
        raise SystemExit(f"{summary}: no netlist sha256")
    table = summary.with_name(summary.name.replace(".summary.md", ".csv.gz"))
    with gzip.open(table, "rt", newline="") as f:
        rows = [r for r in csv.DictReader(f)
                if r["stimulus"] != "dc" and not r["id"].startswith("base-control-")]
    worst = {}
    for r in rows:
        if r["state"] not in worst or float(r["peak_vsg_v"]) > float(worst[r["state"]]["peak_vsg_v"]):
            worst[r["state"]] = r
    by_id = {u["id"]: u for c in ("en", "step", "cc", "base") for u in units(c)}
    picked = {}
    for state, r in worst.items():
        u = picked.setdefault(r["id"], dict(by_id[r["id"]], prior_peaks_v={},
                                            netlist_sha256=match[1], source=summary.name))
        u["prior_peaks_v"][state] = float(r["peak_vsg_v"])
    return list(picked.values())


def winners_record(works: list[Path], record: str) -> int:
    """Keep the original-step waveform of each reported state winner."""
    wanted, rows, bad, jobs, found = collect(works, ["winners"])
    source = provenance(works)
    peaks = {(r["id"], r["state"]): r for r in rows}
    md = [f"# Gate-clamp record {record}: worst-case waveforms", "",
          "The units behind the worst peak of each transient state, rerun at the original",
          f"maximum step. A peak must reproduce within {CONV_TOL * 1e3:g} mV.", "",
          f"- netlist sha256: `{source['netlist_sha256']}`", f"- PDK: `{source['pdk_version']}`",
          *model_lines(source), *(f"- job: {job}" for job in jobs), "",
          "| State | Unit | Record | Reported peak (V) | Rerun peak (V) | Peak time (us) | Trace |",
          "|---|---|---|---|---|---|---|"]
    traces = RECORDS / f"{record}.winners-traces"
    traces.mkdir(parents=True)
    failed = 0
    exact = [WINNER_COLUMNS]
    for u in wanted:
        uid, parent = u["id"], u["of"]
        if uid in bad:
            continue
        if u["netlist_sha256"] != source["netlist_sha256"]:
            bad[uid] = "selected from a different netlist"
            continue
        with (found[uid][0].parent / "wave.dat").open("rb") as src, \
                gzip.GzipFile(traces / f"{parent}.wave.dat.gz", "xb", mtime=0) as out:
            shutil.copyfileobj(src, out)
        for state, reported in u["prior_peaks_v"].items():
            r = peaks[uid, state]
            failed += (abs(r["peak_vsg_v"] - reported) > CONV_TOL
                       or max(reported, r["peak_vsg_v"]) > LIMIT)
            exact.append((state, parent, u["source"], repr(reported), repr(r["peak_vsg_v"])))
            md.append(f"| {state} | `{parent}` | `{u['source']}` | {reported:.6f} | "
                      f"{r['peak_vsg_v']:.6f} | {r['t_peak_s'] * 1e6:.3f} | "
                      f"[trace]({record}.winners-traces/{parent}.wave.dat.gz) |")
    md += ["", f"Peaks not reproduced or over {LIMIT} V: {failed}. "
               f"Units without a valid result: {len(bad)}."]
    md += [f"- `{k}`: {v}" for k, v in sorted(bad.items())]
    with open(RECORDS / f"{record}.winners.csv", "x", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(exact)
    md += ["", f"[Full-precision peaks]({record}.winners.csv); the table above is rounded."]
    with open(RECORDS / f"{record}.winners.summary.md", "x") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))
    return int(bool(bad) or failed > 0)


def winner_peaks(summary: Path) -> dict[tuple[str, str], tuple[float, float]]:
    """Unrounded (grid, replay) peaks by (state, unit) behind a winner record.

    Records written before ``.winners.csv`` existed print six decimals. For those
    the grid peak comes from the source record's table, and the replay peak is
    taken at the top of its rounding interval.
    """
    exact = summary.with_name(summary.name.removesuffix(".summary.md") + ".csv")
    if summary.name.endswith(".summary.md") and exact.exists():
        with exact.open(newline="") as f:
            return {(r["state"], r["unit"]): (float(r["grid_peak_v"]), float(r["replay_peak_v"]))
                    for r in csv.DictReader(f)}
    out = {}
    row = re.compile(r"(?m)^\| (\w+) \| `([^`]+)` \| `([^`]+)` \| ([\d.]+) \| ([\d.]+) \|")
    for state, parent, source, reported, rerun in row.findall(summary.read_text()):
        grid = float(reported)
        table = summary.with_name(source.replace(".summary.md", ".csv.gz"))
        if source.endswith(".summary.md") and table.exists():
            with gzip.open(table, "rt", newline="") as f:
                found = [float(r["peak_vsg_v"]) for r in csv.DictReader(f)
                         if r["id"] == parent and r["state"] == state]
            if len(found) != 1 or abs(found[0] - grid) > 1e-6:
                raise SystemExit(f"{table}: no {state} peak of {parent} matching {summary.name}")
            grid = found[0]
        else:
            grid += ROUNDING_V
        out[state, parent] = (grid, float(rerun) + ROUNDING_V)
    return out


def trace_run(u: dict, inputs: Path, directory: Path, deck: str) -> list[dict]:
    """One local replay using the model and netlist files in inputs."""
    directory.mkdir(parents=True)
    for name in ("models", "osdi", netlist_name(u)):
        (directory / name).symlink_to(inputs / name)
    (directory / "trace.spice").write_text(deck)
    with (directory / "stdout.log").open("w") as log:
        subprocess.run(["ngspice", "-n", "-b", "trace.spice"], cwd=directory, check=True,
                       stdout=log, stderr=subprocess.STDOUT, timeout=600)
    return rows_for(u, parse((directory / "stdout.log").read_text()))


def phase_grid(period: float) -> list[tuple[int, float, int, int, float]]:
    grid = []
    for level, (dt, phases) in enumerate(BOUND_LEVELS):
        count = phases if period else 1
        grid.extend((level, dt, index, count, period * index / count) for index in range(count))
    return grid


def bound_groups(selected: list[dict], evidence: dict) -> dict[str, list[dict]]:
    """Verify the selected grid against the frozen period evidence."""
    groups = {}
    for unit in selected:
        groups.setdefault(unit["bound_state"], []).append(unit)
    if not groups or groups.keys() != evidence["edges"].keys():
        raise SystemExit("phase selection and evidence cover different states")
    for state, group in groups.items():
        saved = evidence["edges"][state]
        edge = phase_bounds.EDGES.get(state)
        period = phase_bounds.period_from_samples(saved["samples"], edge) if edge else 0.0
        if period != saved["period_s"] or any(
            u["of"] != saved["parent"] or u["period"] != period or u["recorded_v"] != saved["recorded_v"]
            for u in group
        ):
            raise SystemExit(f"{state}: phase selection and period evidence disagree")
        group.sort(key=lambda u: (-u["dt"], u["phase"]))
        grid = [(u["dt"], u["phase"], u["phases"], u["edge_delay"]) for u in group]
        if grid != [point[1:] for point in phase_grid(period)] or len({u["id"] for u in group}) != len(grid):
            raise SystemExit(f"{state}: phase selection does not cover the expected grid")
    return groups


def select_bounds(summary: Path, pre: Path) -> tuple[list[dict], dict]:
    """Select edge sweeps and freeze their measured setup in the selection."""
    text = summary.read_text()
    match = re.search(r"netlist sha256: `([0-9a-f]{64})`", text)
    if not match or match[1] != ss.sha256(NETLIST):
        raise SystemExit(f"{summary}: no matching netlist sha256")
    by_id = {u["id"]: u for c in ("en", "step", "cc") for u in units(c)}
    pdk = pdk_mod.find_pdk(SIM)
    pre.mkdir(parents=True)
    inputs = pre / "inputs"
    models = copy_models(inputs, pdk)
    netlist = NETLIST.read_text()
    (inputs / "core.spice").write_text(netlist)
    if ss.sha256(inputs / "core.spice") != match[1]:
        raise SystemExit("netlist changed while selecting phases")
    for scale in CC_SCALES:
        (inputs / f"core_cc{int(round(scale * 100))}.spice").write_text(scaled_netlist(netlist, scale))
    evidence = {"netlist_sha256": match[1], "pdk_version": pdk.version, "models": models,
                "source": summary.name, "ngspice_major": local_ngspice_major(), "edges": {}}
    out = []
    for (state, parent), (grid_v, replay_v) in winner_peaks(summary).items():
        recorded = max(grid_v, replay_v)
        if state not in ("en_fall", "step_up", "step_down") or (
                abs(grid_v - replay_v) <= CONV_TOL and recorded + CONV_TOL <= LIMIT):
            continue
        unit = by_id[parent]
        edge = phase_bounds.EDGES.get(state)
        period, samples = 0.0, []
        if edge:
            replay = dict(unit, dt=BOUND_LEVELS[0][0], wave=True)
            trace_run(replay, inputs, pre / state, render(replay, pdk)[0])
            with (pre / state / "wave.dat").open() as wave:
                samples = list(phase_bounds.pre_edge_samples(wave, edge))
            period = phase_bounds.period_from_samples(samples, edge)
        evidence["edges"][state] = {"parent": parent, "recorded_v": recorded,
                                     "grid_v": grid_v, "replay_v": replay_v,
                                     "period_s": period, "samples": samples}
        for level, dt, index, count, delay in phase_grid(period):
            out.append(dict(unit, id=f"bounds-{state}-{level}-{index}-{parent}", of=parent,
                            dt=dt, bound_state=state, period=period, phase=index, phases=count,
                            edge_delay=delay, recorded_v=recorded))
    if not out:
        raise SystemExit(f"{summary}: no unreproduced edge peak")
    return out, evidence


def wave_peaks(path: Path, windows: dict) -> dict[str, tuple[float, float]]:
    """Find the peaks directly in the waveform samples that will be saved."""
    peaks = {}
    last = -math.inf
    with path.open() as wave:
        if tuple(wave.readline().lower().split()) != WAVE_HEADER:
            raise ValueError("unexpected waveform columns")
        for index, line in enumerate(wave):
            time, vin, en, vout, gate = map(float, line.split())
            if not all(map(math.isfinite, (time, vin, en, vout, gate))) or time <= last:
                raise ValueError("invalid waveform sample")
            if index == 0 and time > min(start for start, _ in windows.values()) + TIME_TOL:
                raise ValueError("waveform starts after the grading window")
            last = time
            peak = abs(vin - gate)
            for state, (start, end) in windows.items():
                if start - TIME_TOL <= time <= end + TIME_TOL and peak > peaks.get(state, (-1, 0))[0]:
                    peaks[state] = (peak, time)
    if peaks.keys() != windows.keys() or last < max(end for _, end in windows.values()) - TIME_TOL:
        raise ValueError("waveform does not cover the grading windows")
    return peaks


def save_bound_trace(unit: dict, peaks: dict, inputs: Path, directory: Path, target: Path) -> float:
    """Save a replay of the measured maximum after checking the log and waveform."""
    deck = (inputs / f"{unit['id']}.spice").read_text()
    if deck.count("\n* no waveform\n") != 1:
        raise ValueError("staged deck has no waveform insertion point")
    replay = trace_run(unit, inputs, directory, deck.replace("\n* no waveform\n", f"\n{WRDATA}\n"))
    traced = {row["state"]: row for row in replay}
    wave = directory / "wave.dat"
    sampled = wave_peaks(wave, stimulus(unit)[1])
    largest = 0.0
    for state, sample in sampled.items():
        row = traced[state]
        expected = peaks[unit["id"], state]
        for voltage, time in (sample, (row["peak_vsg_v"], row["t_peak_s"])):
            if not 0 <= voltage <= LIMIT:
                raise ValueError(f"{state} replay peak {voltage:.9f} V exceeds rating")
            if (abs(voltage - expected["peak_vsg_v"]) > TRACE_PEAK_TOL
                    or abs(time - expected["t_peak_s"]) > TIME_TOL):
                raise ValueError(f"{state} replay peak or time differs from the graded run")
            if voltage + CONV_TOL > LIMIT:
                raise ValueError(f"{state} replay peak plus allowance exceeds rating")
            largest = max(largest, voltage)
    with wave.open("rb") as src, gzip.GzipFile(target, "xb", mtime=0) as out:
        shutil.copyfileobj(src, out)
    return largest


def bounds_record(works: list[Path], record: str, bound_work: Path) -> int:
    """Grade every staged phase, then replay the phase with the largest envelope."""
    wanted, rows, bad, jobs, _ = collect(works, ["bounds"])
    source = provenance(works)
    manifests = {work: ss.verify(work)[1] for work in works}
    evidence = staged_bound_evidence(works[0], manifests[works[0]])
    for work in works[1:]:
        if staged_bound_evidence(work, manifests[work]) != evidence:
            raise SystemExit("staged directories hold different phase evidence")
    groups = bound_groups(wanted, evidence)
    peaks = {(r["id"], r["state"]): r for r in rows}
    bound_work = bound_work.resolve()
    bound_work.mkdir(parents=True)
    csv_path = RECORDS / f"{record}.edge-bounds.csv"
    traces = RECORDS / f"{record}.bounds-traces"
    evidence_path = RECORDS / f"{record}.edge-bounds-evidence.json.gz"
    replay_version = local_ngspice_major()
    traces.mkdir()
    with gzip.GzipFile(evidence_path, "xb", mtime=0) as out:
        out.write((works[0] / BOUND_EVIDENCE).read_bytes())
    md = [f"# Gate-clamp record {record}: phase-swept edge bounds", "",
          "The envelope covers the last ripple cycle and the complete post-edge window.",
          "The final common-phase timestep change plus the phase-grid change must be ≤ 5 mV.",
          "The upper estimate includes the largest peak across every timestep and phase",
          "and the original sample, with a 5 mV allowance.", "",
          f"- netlist sha256: `{source['netlist_sha256']}`", f"- PDK: `{source['pdk_version']}`",
          *model_lines(source), *(f"- job: {job}" for job in jobs),
          f"- Period selection: `{evidence['source']}`, ngspice {evidence['ngspice_major']}.",
          f"- Waveform replay: local ngspice {replay_version}.",
          f"- Units requested: {len(wanted)}. Without a valid result: {len(bad)}.",
          *(f"- `{k}`: {v}" for k, v in sorted(bad.items())), "",
          f"[Per-phase measurements]({csv_path.name}) · [Period evidence]({evidence_path.name})", "",
          "| State | Unit | Period (µs) | Step (ns) | Phases | Step Δ (mV) | Phase Δ (mV) |",
          "|---|---|---|---|---|---|---|"]
    summary = ["", "| State | Original sample (V) | Largest envelope (V) | Upper (V) | Result | Trace |",
               "|---|---|---|---|---|---|"]
    unresolved = 0
    with csv_path.open("x") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(("id", "parent", "state", "period_s", "dt_s", "phase", "phases", "delay_s",
                         "event_peak_v", "event_time_s", "envelope_v", "envelope_time_s", "verdict"))
        for state, group in groups.items():
            parent, period, prior = (group[0][k] for k in ("of", "period", "recorded_v"))
            completed = [u for u in group if u["id"] not in bad]
            trace = top = upper = ""
            result = "incomplete phase grid"
            invalid = False
            for u in completed:
                event, envelope = (peaks[u["id"], name] for name in ("event", "envelope"))
                valid = 0 <= event["peak_vsg_v"] <= envelope["peak_vsg_v"] <= LIMIT
                invalid |= not valid
                writer.writerow((u["id"], parent, state, period, u["dt"], u["phase"], u["phases"],
                                 u["edge_delay"], event["peak_vsg_v"], event["t_peak_s"],
                                 envelope["peak_vsg_v"], envelope["t_peak_s"], "pass" if valid else "fail"))
            if completed:
                winner = max(completed, key=lambda u: (peaks[u["id"], "envelope"]["peak_vsg_v"], -u["dt"]))
                maximum = peaks[winner["id"], "envelope"]
                top = f"{maximum['peak_vsg_v']:.6f}"
                upper = f"{max(prior, maximum['peak_vsg_v']) + CONV_TOL:.6f}"
            if invalid:
                result = "invalid envelope or observed peak over rating"
            elif len(completed) == len(group):
                grids = [[peaks[u["id"], "envelope"]["peak_vsg_v"] for u in group if u["dt"] == dt]
                         for dt, _ in BOUND_LEVELS]
                largest = max(prior, maximum["peak_vsg_v"])
                for ((_, coarse), ((dt, _), fine)) in pairwise(zip(BOUND_LEVELS, grids)):
                    step, phase, estimate, passed = phase_bounds.compare_grids(
                        coarse, fine, CONV_TOL, LIMIT, largest)
                    md.append(f"| {state} | `{parent}` | {period * 1e6:.4f} | {dt * 1e9:.8g} | "
                              f"{len(fine)} | {step * 1e3:.3f} | {phase * 1e3:.3f} |")
                if estimate > LIMIT:
                    result = "upper estimate exceeds rating"
                elif not passed:
                    result = "unresolved at the finest level"
                elif prior > maximum["peak_vsg_v"] + CONV_TOL:
                    result = "original sample exceeds the swept envelope plus allowance"
                else:
                    try:
                        uid = winner["id"]
                        inputs = next(work for work, files in manifests.items() if f"{uid}.spice" in files)
                        name = f"{state}.{parent}.wave.dat.gz"
                        replay = save_bound_trace(winner, peaks, inputs.resolve(),
                                                  bound_work / f"trace-{state}", traces / name)
                        upper = f"{max(largest, replay) + CONV_TOL:.6f}"
                        trace = (f"[{maximum['t_peak_s'] * 1e6:.3f} µs, {winner['dt'] * 1e9:.8g} ns, "
                                 f"phase {winner['phase']}/{winner['phases']}]({traces.name}/{name})")
                        result = "pass"
                    except (OSError, KeyError, ValueError, StopIteration, subprocess.SubprocessError) as error:
                        result = f"waveform replay failed: {error}"
            unresolved += result != "pass"
            summary.append(f"| {state} | {prior:.6f} | {top} | {upper} | {result} | {trace} |")
    md += [*summary, "", f"Unresolved bounds: {unresolved}."]
    with (RECORDS / f"{record}.bounds.summary.md").open("x") as out:
        out.write("\n".join(md) + "\n")
    print("\n".join(md))
    return int(bool(bad) or unresolved > 0)


def replace_rows(work: Path, record: str, table: Path, uid: str) -> int:
    """Publish one probed unit's rows in place of its rows in a committed table."""
    _, staged = ss.verify(work)
    deck = f"{uid}.spice"
    out = work / "out/local" / uid / "stdout.log"
    campaign = uid.split("-")[0]
    unit = next(u for u in units(campaign) if u["id"] == uid)
    if deck not in staged:
        raise SystemExit(f"{deck} is not in the staged run")
    new = rows_for(unit, parse(out.read_text(errors="replace")))
    with gzip.open(table, "rt", newline="") as f:
        rows = list(csv.DictReader(f))
    old = {r["state"]: r for r in rows if r["id"] == uid}
    if set(old) != {r["state"] for r in new}:
        raise SystemExit(f"{table}: {uid} does not have the same states")
    summary = table.with_name(table.name.replace(".csv.gz", ".summary.md"))
    source = provenance([work])
    if f"`{source['netlist_sha256']}`" not in summary.read_text():
        raise SystemExit(f"{summary}: a different netlist")
    with open(RECORDS / f"{record}.replaced.csv", "x", newline="") as f:
        writer = csv.DictWriter(f, COLUMNS, lineterminator="\n", restval="")
        writer.writeheader()
        writer.writerows(new)
    merged = [r for r in rows if r["id"] != uid] + new
    md = [f"# Gate-clamp record {record}: replacement rows", "",
          f"`{uid}` rerun with its current deck (solver settings are in `TRTOL`,",
          f"`campaign.py`). These rows supersede its rows in `{table.name}`.", "",
          f"- netlist sha256: `{source['netlist_sha256']}`", f"- PDK: `{source['pdk_version']}`",
          f"- deck sha256: `{ss.sha256(work / deck)}`",
          f"- log sha256: `{ss.sha256(out)}`, local ngspice {local_ngspice_major()}",
          *(f"- `{p.name}` sha256: `{ss.sha256(p)}`" for p in sorted((work / 'osdi').glob('*.osdi'))),
          f"- rows: [`{record}.replaced.csv`]({record}.replaced.csv)", "",
          "| State | Old peak (V) | New peak (V) | State worst, old table (V) | State worst, corrected (V) |",
          "|---|---|---|---|---|"]
    def worst(group, state):
        return max(float(r["peak_vsg_v"]) for r in group
                   if r["state"] == state and not r["id"].startswith("base-control-"))
    for r in new:
        state = r["state"]
        md.append(f"| {state} | {float(old[state]['peak_vsg_v']):.6f} | {r['peak_vsg_v']:.6f} | "
                  f"{worst(rows, state):.6f} | {worst(merged, state):.6f} |")
    failed = sum(r["verdict"] == "fail" for r in new)
    md += ["", f"Replacement rows failed: {failed} of {len(new)}."]
    with open(RECORDS / f"{record}.replaced.summary.md", "x") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))
    return int(failed > 0)


def parse_works(args: list[str]) -> list[tuple[list[Path], list[str]]]:
    return [([Path(p).resolve() for p in a.split(":")[0].split(",")], a.split(":")[1].split(","))
            for a in args]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("stage", "probe", "submit", "reduce", "select", "conv-record",
                                       "select-refine", "refine-record", "select-winners",
                                       "winners-record", "replace-rows",
                                       "select-bounds", "bounds-record", "phase-traces"))
    ap.add_argument("work", type=Path)
    ap.add_argument("args", nargs="*")
    ap.add_argument("--bound-work", type=Path, help="fresh directory for refinement or phase waveform replays")
    ap.add_argument("--local", action="store_true", help="submit: run on this host")
    ap.add_argument("--selection", type=Path, action="append", default=[],
                    help="select*: new file to write; stage: file to take conv/refine/winners/bounds units from")
    ap.add_argument("--openvaf", default="", help="stage: OpenVAF-Reloaded version that built the .osdi files")
    ap.add_argument("--target-cpu", default="", help="stage: its --target-cpu")
    ap.add_argument("--done", default="", help="stage: skip units with a valid result in these directories")
    ap.add_argument("--vin", default="", help="stage: only these supplies, comma separated")
    ap.add_argument("--netlist", type=Path, default=NETLIST, help="stage: override the core for comparison")
    ap.add_argument("--workers", type=int, default=2, help="submit --local: maximum local workers")
    ap.add_argument("--chunk", type=int, default=ss.CHUNK, help="stage: units per fleet job")
    ap.add_argument("--wait", type=int, default=600, help="seconds to wait for fleet capacity")
    opts = ap.parse_args()
    if opts.command in ("select", "select-refine", "select-winners", "select-bounds") and len(opts.selection) != 1:
        ap.error(f"{opts.command} needs one --selection file to write")
    works = [Path(p).resolve() for p in str(opts.work).split(",")]
    work = works[0]
    if opts.command == "stage":
        stage(work, opts.args, [Path(p).resolve() for p in opts.done.split(",") if p], opts.chunk,
              tuple(float(v) for v in opts.vin.split(",") if v) or VINS, opts.netlist,
              opts.selection, {"openvaf": opts.openvaf, "target_cpu": opts.target_cpu})
    elif opts.command == "probe":
        sys.exit(ss.probe(work, opts.args[0]))
    elif opts.command == "submit":
        if opts.local:
            if opts.workers < 1:
                ap.error("--workers must be positive")
            sys.exit(submit_local(work, opts.args, opts.workers))
        sys.exit(ss.submit(work, opts.args, opts.wait))
    elif opts.command == "reduce":
        sys.exit(reduce(works, opts.args[0], opts.args[1:]))
    elif opts.command == "select":
        # select <work> <campaign ...>: conv units from a reduction.
        chosen = select_conv(works, opts.args)
        write_selection(opts.selection[0], "conv", chosen)
        print(len(chosen), "units selected")
    elif opts.command == "select-winners":
        # select-winners <summary.md>: units from a committed record.
        chosen = select_winners(work)
        write_selection(opts.selection[0], "winners", chosen)
        print(len(chosen), "units selected")
    elif opts.command == "select-bounds":
        chosen, evidence = select_bounds(work, opts.selection[0].resolve().with_suffix(".pre"))
        write_selection(opts.selection[0], "bounds", chosen, evidence)
        print(len(chosen), "units selected")
    elif opts.command == "bounds-record":
        if opts.bound_work is None:
            ap.error("bounds-record needs --bound-work")
        sys.exit(bounds_record(works, opts.args[0], opts.bound_work))
    elif opts.command == "phase-traces":
        # phase-traces <refine-work> <record-id> <bounds.csv> --bound-work <dir>
        if opts.bound_work is None:
            ap.error("phase-traces needs --bound-work")
        sys.exit(phase_traces_record(work, opts.args[0], Path(opts.args[1]).resolve(), opts.bound_work))
    elif opts.command == "replace-rows":
        # replace-rows <work> <record-id> <table.csv.gz> <unit-id>, after probe
        sys.exit(replace_rows(work, opts.args[0], Path(opts.args[1]).resolve(), opts.args[2]))
    elif opts.command == "winners-record":
        sys.exit(winners_record(works, opts.args[0]))
    elif opts.command == "select-refine":
        # select-refine <conv-work> <work>:<campaign,...> ...
        chosen = select_refine(works, parse_works(opts.args))
        write_selection(opts.selection[0], "refine", chosen)
        print(len(chosen), "units selected")
    else:
        # conv-record <conv-work> <record-id> <work>:<campaign,...> ...
        # refine-record <refine-work> <record-id> <conv-work>:conv
        sys.exit(conv_record(works, opts.args[0], parse_works(opts.args[1:]),
                             "conv" if opts.command == "conv-record" else "refine",
                             opts.bound_work, opts.workers))


if __name__ == "__main__":
    main()
