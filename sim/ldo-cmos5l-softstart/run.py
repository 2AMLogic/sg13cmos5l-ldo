#!/usr/bin/env python3
"""Soft-start bench around the unmodified 1.2 V core (issue #5).

    run.py stage  <work> <campaign ...>  # render decks and klt requests
    run.py probe  <work> <unit-id>       # one staged unit, local ngspice
    run.py submit <work> <campaign ...>  # staged requests to the batch fleet
    run.py reduce <work> <record-id> <campaign ...>

``submit`` takes the same campaign list as the ``stage`` call that wrote it.
Campaigns: seven, quick, css (ramp-capacitor value sweep), grid, ext, dc, lg.
Limits: LIMITS.md.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
REPO = SIM.parent
sys.path.insert(0, str(SIM))

import gen_softstart  # noqa: E402
from harness import pdk as pdk_mod  # noqa: E402
from harness import toolchain  # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


#: The PVT sweep's loop-gain bench, reused as it is.
sweep = _load("pvt_run", SIM / "ldo-cmos5l-pvt-sweep/run.py")

MOS, RES, TEMPS, VINS = sweep.MOS, sweep.RES, sweep.TEMPS, sweep.VINS
CAMPAIGNS = ("seven", "quick", "css", "grid", "ext", "dc", "lg")
CORES = {"ss": "softstart_core.spice", "c": "control.spice"}
PROFILES = {
    "off2ms": ("0 0 1m 0 1.001m V 7m V 7.001m 0 9m 0 9.001m V", "15m"),
    "off5us": ("0 0 1m 0 1.001m V 7m V 7.0002m 0 7.005m 0 7.0052m V", "12.2m"),
}
CHUNK = 120


def seven_points() -> list[dict]:
    base = dict(res="typ", load=1e-3, cout=1e-6, esr=0.0, dt="1u")
    pts = [dict(base, mos="tt", temp=27, vin=3.30),
           dict(base, mos="ff", temp=27, vin=3.63, dt="0.5u"),
           dict(base, mos="ss", temp=-40, vin=3.63, dt="0.5u")]
    for load in (0.0, 50e-3):
        for cout, esr in ((0.33e-6, 0.0), (4.7e-6, 0.5)):
            pts.append(dict(base, mos="tt", temp=27, vin=3.63, load=load, cout=cout, esr=esr))
    return pts


def grid_points() -> list[dict]:
    return [dict(mos=m, res=r, temp=t, vin=v, load=1e-3, cout=1e-6, esr=0.0, dt="1u")
            for m in MOS for r in RES for t in TEMPS for v in VINS]


def ext_points() -> list[dict]:
    worst = (("ff", "typ", 27), ("ss", "typ", -40), ("ff", "wcs", 125))
    return [dict(mos=m, res=r, temp=t, vin=3.63, load=load, cout=cout, esr=esr, dt="1u")
            for m, r, t in worst for load in (0.0, 50e-3)
            for cout in (0.33e-6, 4.7e-6) for esr in (0.0, 0.5)]


def point_id(p: dict) -> str:
    return (f"{p['mos']}-{p['res']}-{p['temp']}c-{int(round(p['vin'] * 100))}"
            f"-i{int(round(p['load'] * 1e3))}-c{int(round(p['cout'] * 1e9))}"
            f"-e{int(round(p['esr'] * 1e3))}")


def units(campaign: str) -> list[dict]:
    out = []

    def su(points, core, profile="off2ms", css=1.0):
        for p in points:
            tag = "" if css == 1.0 else f"-css{int(round(css * 100))}"
            out.append(dict(p, id=f"{campaign}-{core}{tag}-{point_id(p)}", kind="startup",
                            core=core, profile=profile, css=css))

    if campaign == "seven":
        su(seven_points(), "ss")
        su(seven_points(), "c")
    elif campaign == "quick":
        su(seven_points(), "ss", "off5us")
        su(seven_points(), "c", "off5us")
    elif campaign == "css":
        for css in (0.8, 1.2):
            su(seven_points(), "ss", css=css)
    elif campaign == "grid":
        su(grid_points(), "ss")
    elif campaign == "ext":
        su(ext_points(), "ss")
    elif campaign == "dc":
        for m in MOS:
            for r in RES:
                for t in TEMPS:
                    for v in VINS:
                        for load in (0.0, 50e-3):
                            out.append({"id": f"dc-{m}-{r}-{t}c-{int(round(v * 100))}-"
                                              f"i{int(round(load * 1e3))}",
                                        "kind": "dc", "mos": m, "res": r, "temp": t,
                                        "vin": v, "load": load})
    elif campaign == "lg":
        for core in CORES:
            for m in MOS:
                for r in RES:
                    for t in TEMPS:
                        for esr in (0.0, 0.5):
                            out.append({"id": f"lg-{core}-{m}-{r}-{t}c-330-e{int(esr * 1000)}",
                                        "kind": "lg", "core": core, "mos": m, "res": r,
                                        "temp": t, "vin": 3.30, "esr": esr})
    else:
        raise SystemExit(f"unknown campaign {campaign}")
    return out


def netlist_name(unit: dict) -> str:
    if unit["core"] == "c" or unit.get("css", 1.0) == 1.0:
        return CORES[unit["core"]]
    return f"softstart_css{int(round(unit['css'] * 100))}.spice"


def fill(template: str, fields: dict) -> str:
    text = (HERE / "testbench" / template).read_text()
    for key, value in fields.items():
        text = text.replace(f"@@{key}@@", value)
    if "@@" in text:
        raise SystemExit(f"{template}: unfilled placeholder")
    return text


def render(unit: dict, work: Path, pdk) -> tuple[str, list[str]]:
    if unit["kind"] == "lg":
        text, outputs = sweep.render(
            "loopgain", netlist_name(unit), work / netlist_name(unit), pdk,
            mos=unit["mos"], res=unit["res"], temp=unit["temp"], vin=unit["vin"],
            vref=1.2, esr=unit["esr"])
        return text, outputs
    fields = {
        "ID": unit["id"], "MOS": f"mos_{unit['mos']}", "RES": f"res_{unit['res']}",
        "TEMP": str(unit["temp"]), "VIN": f"{unit['vin']:.2f}",
        "OSDI": "\n".join(f"pre_osdi osdi/{p.name}" for p in pdk.osdi),
    }
    if unit["kind"] == "dc":
        fields["LOAD"] = repr(unit["load"])
        return fill("dc.spice.tmpl", fields), []
    pwl, tstop = PROFILES[unit["profile"]]
    load = unit["load"]
    fields.update({
        "NETLIST": netlist_name(unit), "LOADNOTE": f"{load * 1e3:g} mA",
        "ENPWL": pwl.replace("V", f"{unit['vin']:.2f}"), "TSTOP": tstop, "DT": unit["dt"],
        "RLOAD": f"Rload VOUT 0 {1.8 / load:.6g}" if load else "* no load",
        "COUT": repr(unit["cout"]),
        "SSR": "v(xtop.ssr)" if unit["core"] == "ss" else "",
        **sweep.esr_fields(unit["esr"]),
    })
    return fill("startup.spice.tmpl", fields), ["wave.dat"]


def stage(work: Path, campaigns: list[str]) -> None:
    pdk = pdk_mod.find_pdk(SIM)
    if pdk.version != toolchain.load_pins(SIM)["pdk_version"]:
        raise SystemExit(f"PDK {pdk.version} is not the pin")
    for sub, files in (("models", pdk.model_closure()), ("osdi", pdk.osdi)):
        (work / sub).mkdir(parents=True, exist_ok=True)
        for source in files:
            shutil.copyfile(source, work / sub / source.name)
    committed = (HERE / "softstart_core.spice").read_text()
    if committed != gen_softstart.generate():
        raise SystemExit("softstart_core.spice is stale: run gen_softstart.py")
    (work / "softstart_core.spice").write_text(committed)
    shutil.copyfile(gen_softstart.NETLIST, work / "control.spice")
    # The DC deck holds both cores, so the wrapper needs another name there.
    (work / "softstart_renamed.spice").write_text(committed.replace(
        ".subckt ldo_core_cmos5l ", ".subckt ldo_core_cmos5l_ss "))
    for css in (0.8, 1.2):
        # Value sweep of the MoM capacitor: it has no corner models.
        (work / f"softstart_css{int(round(css * 100))}.spice").write_text(
            gen_softstart.generate(gen_softstart.CSS_SIDE * css ** 0.5))
    inputs = [{"path": f"osdi/{p.name}", "name": f"osdi/{p.name}"} for p in pdk.osdi]
    # One request list per stage call, so small campaigns share a fleet launch.
    name, decks = "-".join(campaigns), []
    for campaign in campaigns:
        for unit in units(campaign):
            text, outputs = render(unit, work, pdk)
            (work / f"{unit['id']}.spice").write_text(text)
            deck = {"id": unit["id"], "deck": f"{unit['id']}.spice", "inputs": inputs,
                    "timeout_s": 1800}
            if outputs:
                deck["outputs"] = outputs
            decks.append(deck)
    for n in range(0, len(decks), CHUNK):
        (work / f"{name}.{n // CHUNK}.request.json").write_text(json.dumps(
            {"engine": "ngspice", "models": {"pdk": "ihp-sg13g2"},
             "batch": {"job_timeout_s": 3600}, "options": {"max_workers": 8},
             "decks": decks[n:n + CHUNK]}, indent=1) + "\n")
    print(name, len(decks), "decks")
    (work / "provenance.json").write_text(json.dumps(
        {"pdk_version": pdk.version, "file_sha256": pdk.file_hashes()}, indent=1) + "\n")


def probe(work: Path, uid: str) -> None:
    out = work / "out" / "local" / uid
    out.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(["ngspice", "-b", f"{uid}.spice"], cwd=work,
                          capture_output=True, text=True, timeout=1800)
    (out / "stdout.log").write_text(proc.stdout + proc.stderr)
    for produced in work.glob("*.dat"):
        produced.replace(out / produced.name)
    print(uid, "exit", proc.returncode, out)


def submit(work: Path, campaigns: list[str], wait: int) -> int:
    name = "-".join(campaigns)
    requests = sorted(str(p) for p in work.glob(f"{name}.[0-9]*.request.json"))
    with open(work / f"klt-{name}.json", "w") as report, \
            open(work / f"klt-{name}.log", "w") as err:
        return subprocess.run(
            ["klt", "sim", "--batch-set", *requests, "--backend", "batch",
             "--max-in-flight", "4", "--capacity-retries", "3", "--retry-interrupted", "2",
             "--wait-for-capacity", str(wait), "-o", str(work / "out" / name),
             "--format", "json"], stdout=report, stderr=err).returncode


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("stage", "probe", "submit", "reduce"))
    ap.add_argument("work", type=Path)
    ap.add_argument("args", nargs="*")
    ap.add_argument("--wait", type=int, default=600, help="seconds to wait for fleet capacity")
    opts = ap.parse_args()
    work = opts.work.resolve()
    if opts.command == "stage":
        work.mkdir(parents=True, exist_ok=True)
        stage(work, opts.args)
    elif opts.command == "probe":
        probe(work, opts.args[0])
    elif opts.command == "submit":
        sys.exit(submit(work, opts.args, opts.wait))
    else:
        import reduce as reducer
        reducer.reduce(work, opts.args[0], opts.args[1:])


if __name__ == "__main__":
    main()
