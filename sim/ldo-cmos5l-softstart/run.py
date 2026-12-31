#!/usr/bin/env python3
"""Soft-start qualification and bare-core row 9 benches (issues #5 and #29).

    run.py stage  <work> <campaign ...>  # render decks and klt requests
    run.py probe  <work> <unit-id>       # one staged unit, local ngspice
    run.py submit <work> <campaign ...>  # staged requests to the batch fleet
    run.py reduce <work> <record-id> <campaign ...>

``submit`` takes the same campaign list as the ``stage`` call that wrote it.
See README.md for campaign names and the conditions in each comparison.
Limits: LIMITS.md.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from itertools import product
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
ROW9_CC = (1.0, 0.8, 1.2)
CAMPAIGNS = ("row9", "return6", "return7", "seven", "quick", "css", "grid", "ext", "dc", "lg",
            "seven2", "quick2", "css2", "dc2", "lg2", "p6start", "p6quick", "p6loop",
             "seven3", "quick3", "css3", "dc3", "lg3", "inner2", "inner3", "seven4", "quick4",
             *(f"{name}{n}" for n in (5, 6, 7) for name in
               ("seven", "quick", "css", "inner", "p6loop", "p6return", "grid", "ext", "dc", "lg")))
CORES = {"ss": "softstart_core.spice", "c": "control.spice", "s2": "softstart2_core.spice",
         "s3": "softstart3_core.spice", "s4": "softstart4_core.spice", "s5": "softstart5_core.spice",
         "s6": "softstart6_core.spice", "s7": "softstart7_core.spice"}
# Use a distinct nominal row 9 netlist in a mixed stage. Row 9-only and
# soft-start-only stages retain their recorded filenames.
ROW9_MIXED_CONTROL = "row9_control.spice"
#: Candidate cores keep the ramp node ``SSR`` in their traces; the control does
#: not. Their capacitor-sweep netlists are ``<stem>_css<percent>.spice``.
RAMP_CORES = tuple(core for core in CORES if core != "c")
STEMS = {core: CORES[core].removesuffix("_core.spice") for core in RAMP_CORES}
P6_CORES = ("c", "ss", "s2", "s3", "s4")
#: Loop inside the amplifier: break in XMn3's gate lead, and its AC sweep.
MN3_LINE = "XMn3 OUT G1 VSS VSS sg13_hv_nmos w=20u l=1u ng=1 m=1 mm_ok=1"
INNER_AC = "ac dec 20 1 100g"
INNER_LOADS = (1e-3, 5e-3, 20e-3, 50e-3)
INNER_OUTPUTS = ["v.dat", "i.dat", "kick.dat"]


def inner_netlist(core: str) -> str:
    return f"{STEMS[core]}_inner.spice"


def inner_break(text: str) -> str:
    """Two 0 V sources in XMn3's gate lead: the inner-loop break."""
    if text.count(MN3_LINE) != 1:
        raise SystemExit("XMn3 line not found exactly once")
    return text.replace(MN3_LINE, "\n".join(
        ["Vbr G1 G1X 0", "Vsn G1X G1G 0", MN3_LINE.replace("OUT G1 ", "OUT G1G ")]))


def inner_points() -> list[dict]:
    """45 corners at VIN 3.63 V: four loads, and the two startup capacitors.
    Holds startup points 6 and 7 (tt/typ/27 C, 50 mA)."""
    return [dict(mos=m, res=r, temp=t, vin=3.63, load=load, cout=cout, esr=esr)
            for m in MOS for r in RES for t in TEMPS for load in INNER_LOADS
            for cout, esr in ((0.33e-6, 0.0), (4.7e-6, 0.5))]
PROFILES = {
    "off2ms": ("0 0 1m 0 1.001m V 7m V 7.001m 0 9m 0 9.001m V", "15m"),
    "off5us": ("0 0 1m 0 1.001m V 7m V 7.0002m 0 7.005m 0 7.0052m V", "12.2m"),
}
CHUNK = 120
MANIFEST, RECEIPT = "manifest.json", "receipt.json"
FLEET = Path("out/fleet")
LOCAL_KLT = Path("out/klt-local")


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

    def su(points, core, profile="off2ms", css=1.0, late_ripple=False):
        for p in points:
            tag = "" if css == 1.0 else f"-css{int(round(css * 100))}"
            out.append(dict(p, id=f"{campaign}-{core}{tag}-{point_id(p)}", kind="startup",
                            core=core, profile=profile, css=css, late_ripple=late_ripple))

    if campaign not in CAMPAIGNS:
        raise SystemExit(f"unknown campaign {campaign}")
    name = campaign.rstrip("234567")
    core = "ss" if name == campaign else "s" + campaign[-1]
    if name in ("seven", "quick"):
        profile = "off5us" if name == "quick" else "off2ms"
        for measured in (core, "c"):
            su(seven_points(), measured, profile, late_ripple=core not in ("ss", "s2"))
    elif name == "css":
        for css in (0.8, 1.2):
            su(seven_points(), core, css=css)
    elif name == "inner":
        out += [dict(p, id=f"{campaign}-{core}-{point_id(p)}", kind="inner", core=core)
                for p in inner_points()]
    elif name in ("p6loop", "p6return"):
        point = seven_points()[5]
        for measured in (P6_CORES if campaign == "p6loop" else ("c", core)):
            out.append(dict(point, id=f"{campaign}-{measured}-{point_id(point)}",
                            core=measured, kind="rload_lg", divider_injection=name == "p6return"))
    elif campaign in ("p6start", "p6quick"):
        for core in P6_CORES:
            su([seven_points()[5]], core, "off5us" if campaign == "p6quick" else "off2ms",
               late_ripple=True)
    elif name in ("grid", "ext"):
        points = grid_points() if name == "grid" else ext_points()
        if campaign == "grid7":
            # Tighter local truncation error control resolves the IBIAS Newton
            # failure on the falling EN edge at ff/typ/-40 C, VIN 2.97 V.
            points = [dict(p, trtol=3) for p in points]
        su(points, core)
    elif campaign == "dc":
        for m in MOS:
            for r in RES:
                for t in TEMPS:
                    for v in VINS:
                        for load in (0.0, 50e-3):
                            out.append({"id": f"dc-{m}-{r}-{t}c-{int(round(v * 100))}-"
                                              f"i{int(round(load * 1e3))}",
                                        "kind": "dc", "mos": m, "res": r, "temp": t,
                                        "vin": v, "load": load, "core": "ss"})
    elif campaign == "row9":
        for cc, m, r, t, v, load, cout, esr in product(
                ROW9_CC, MOS, RES, TEMPS, VINS, sweep.LOADS, sweep.COUTS, sweep.ESRS):
            p = dict(mos=m, res=r, temp=t, vin=v, load=load, cout=cout, esr=esr)
            out.append(dict(p, id=f"row9-cc{cc:g}-{point_id(p)}", core="c", cc=cc,
                            kind="matched_return"))
    elif name == "return":
        conditions = product(MOS, RES, TEMPS, sweep.LOADS, sweep.COUTS, sweep.ESRS)
        for mos, res, temp, load, cout, esr in conditions:
            p = dict(mos=mos, res=res, temp=temp, vin=3.30, load=load, cout=cout, esr=esr)
            for measured in ("c", core):
                out.append(dict(p, id=f"{campaign}-{measured}-{point_id(p)}",
                                core=measured, kind="matched_return"))
    elif name == "dc":
        for m in MOS:
            for r in RES:
                for t in TEMPS:
                    for v in VINS:
                        for load in (0.0, 50e-3):
                            out.append({"id": f"dc-{core}-{m}-{r}-{t}c-{int(round(v * 100))}-"
                                               f"i{int(round(load * 1e3))}",
                                        "kind": "dc", "mos": m, "res": r, "temp": t,
                                        "vin": v, "load": load, "core": core})
    elif name == "lg" and core != "ss":
        for m in MOS:
            for r in RES:
                for t in TEMPS:
                    for esr in (0.0, 0.5):
                        out.append({"id": f"lg-{core}-{m}-{r}-{t}c-330-e{int(esr * 1000)}",
                                    "kind": "lg", "core": core, "mos": m, "res": r,
                                    "temp": t, "vin": 3.30, "esr": esr})
    elif campaign == "lg":
        for core in ("ss", "c"):  # candidate 2 has its own campaign, lg2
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


def netlist_name(unit: dict, *, row9_control: str = CORES["c"]) -> str:
    if "cc" in unit:
        return row9_control if unit["cc"] == 1.0 else f"control_cc{unit['cc']:g}.spice"
    if unit["core"] == "c" or unit.get("css", 1.0) == 1.0:
        return CORES[unit["core"]]
    return f"{STEMS[unit['core']]}_css{int(round(unit['css'] * 100))}.spice"


def renamed(unit: dict) -> str:
    """The DC deck holds the control and one wrapper; the wrapper gets a second name."""
    return f"{STEMS[unit['core']]}_renamed.spice"


def fill(template: str, fields: dict) -> str:
    text = (HERE / "testbench" / template).read_text()
    for key, value in fields.items():
        text = text.replace(f"@@{key}@@", value)
    if "@@" in text:
        raise SystemExit(f"{template}: unfilled placeholder")
    return text


def amp_nodes(netlist: Path) -> list[str]:
    """Internal amplifier nodes to seed; the #27 amplifier renamed them."""
    # The soft-start wrappers name their subcircuits differently but keep the
    # old amplifier, so identify the new one by its compensation capacitor.
    cards = netlist.read_text().splitlines()
    new = any(line.startswith("XCc X Y ") for line in cards)
    names = (("tail", "nsnk", "nsrc", "mir", "x", "s", "z", "cl", "ym", "y") if new else
             ("g1", "n1", "tail", "mz", "enb"))
    if any(line.startswith("XRlocal OUT G1 ") for line in cards):
        names += ("bref", "mf")
    return [f"xamp.{name}" for name in names]


def divider_probe(core: str, netlist: Path) -> dict[str, str]:
    body = sweep.subckt_body(netlist, "ldo_core_cmos5l")
    original, = [line for line in body if line.startswith("XRtop VOUT FB ")]
    body[body.index(original)] = original.replace("XRtop VOUT ", "XRtop DIVIN ")
    # The compensated core bypasses Rtop at AC. Both branches must see DIVIN.
    body = [line.replace("XCdiv VOUT FB ", "XCdiv DIVIN FB ") for line in body]
    if core in ("s6", "s7"):
        # Both additional output-sensing paths belong behind the break.
        kick_input = "XMt KDRV ENI VOUT " if core == "s6" else "XMcaplim KCL VREF VOUT "
        for prefix in ("XCff VOUT FB ", kick_input):
            branch, = [line for line in body if line.startswith(prefix)]
            body[body.index(branch)] = branch.replace(" VOUT ", " DIVIN ")
    body.extend(["Vbreak VOUT PROBE 0 ac 1", "Vsense PROBE DIVIN 0",
                 "Iinj 0 PROBE dc 0 ac 0"])

    # Sample both terminal ratios at the divider top. Their combined
    # return ratio includes the impedances on both sides of the break.
    ratio = f"""let tv = -v(vout)/v(divin)
alter @vbreak[acmag] = 0
alter @iinj[acmag] = 1
{sweep.LG_AC}
let ti = -i(vbreak)/i(vsense)
let lg = (ac1.tv * ti - 1)/(ac1.tv + ti + 2)"""
    return {"CORE_BODY": "\n".join(body), "RETURN_RATIO": ratio}


def render(unit: dict, work: Path, pdk, *, row9_control: str = CORES["c"]) -> tuple[str, list[str]]:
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
        load = repr(unit["load"])
        fields["CONTROL_LOAD"] = f"Ilc OUTC 0 dc {load}"
        fields["WRAPPED_LOAD"] = f"Ils OUTS 0 dc {load}"
        fields["SOLVE"] = (f"op\nlet iqc = -i(vinc) - {load}\nlet iqs = -i(vins) - {load}"
                           "\nlet ssr = v(xs.ssr)")
        if unit["core"] in ("s5", "s6"):
            # Continue both ideal loads from zero. Direct 50 mA OP can
            # converge off the regulating branch, even on the bare core.
            fields["CONTROL_LOAD"] = "Vload loadset 0 0\nGlc OUTC 0 loadset 0 1"
            fields["WRAPPED_LOAD"] = "Gls OUTS 0 loadset 0 1"
            fields["SOLVE"] = f"""dc Vload 0 {load} 0.001
let last = length(v(loadset)) - 1
setplot new
let load_a = dc1.v(loadset)[dc1.last]
let v(outc) = dc1.v(outc)[dc1.last]
let v(outs) = dc1.v(outs)[dc1.last]
let iqc = -dc1.i(vinc)[dc1.last] - load_a
let iqs = -dc1.i(vins)[dc1.last] - load_a
let ssr = dc1.v(xs.ssr)[dc1.last]
print load_a"""
        elif unit["core"] == "s7":
            # At fraction zero each load is a resistor sized for the requested
            # current at 1.8 V. At one it is the ideal independent current sink.
            # This path avoids the spurious DC branch on the climb from 0 mA.
            def load_branch(node, suffix):
                return (f"Vtest{suffix} {node} L{suffix} 0\n"
                        f"Bload{suffix} L{suffix} 0 I={load}*(v(blend)+(1-v(blend))*v({node})/1.8)")

            fields["CONTROL_LOAD"] = "Vblend blend 0 1\n" + load_branch("OUTC", "c")
            fields["WRAPPED_LOAD"] = load_branch("OUTS", "s")
            fields["SOLVE"] = """dc Vblend 0 1 0.1
let last = length(v(blend)) - 1
setplot new
let fraction = dc1.v(blend)[dc1.last]
let load_a = dc1.i(vtestc)[dc1.last]
let wrapped_load_a = dc1.i(vtests)[dc1.last]
let v(outc) = dc1.v(outc)[dc1.last]
let v(outs) = dc1.v(outs)[dc1.last]
let iqc = -dc1.i(vinc)[dc1.last] - load_a
let iqs = -dc1.i(vins)[dc1.last] - wrapped_load_a
let ssr = dc1.v(xs.ssr)[dc1.last]
print load_a wrapped_load_a fraction"""
        fields["SSNL"] = renamed(unit)
        # Initial guesses only. The ideal current sinks give Newton a
        # nonregulating solution at the cold heavy-load corner without them.
        fields["OP_SETUP"] = ""
        if unit["core"] in ("s2", "s3", "s5", "s6", "s7"):
            bias = unit["vin"] - 1.0
            # Resolve the small difference between two currents of order 50 mA.
            fields["OP_SETUP"] = (
                ".options reltol=1e-7 vntol=1e-10 abstol=1e-15\n"
                f".nodeset v(outc)=1.8 v(outs)=1.8 v(ibc)={bias:.2f} "
                f"v(ibs)={bias:.2f} v(xs.ssr)={unit['vin']:.2f}")
        return fill("dc.spice.tmpl", fields), []
    load = unit["load"]
    fields.update({
        "NETLIST": netlist_name(unit, row9_control=row9_control),
        "RLOAD": f"Rload VOUT 0 {1.8 / load:.6g}" if load else "* no load",
        "COUT": repr(unit["cout"]),
        **sweep.esr_fields(unit["esr"]),
    })
    if unit["kind"] == "matched_return":
        nodes = ["vout", "fb", "fbm", "eaout", "ibias",
                 *amp_nodes(work / fields["NETLIST"])]
        if unit["core"] in ("s6", "s7"):
            nodes += ["ssr", "ssrbias", "kdrv", "renb", "eni", "xamp.zs", "xamp.zsm"]
        if unit["core"] == "s7":
            nodes.append("kcl")
        fields.update(divider_probe(unit["core"], work / fields["NETLIST"]))
        psrr = (HERE / "testbench/row9_psrr.control").read_text() if "cc" in unit else ""
        fields.update(LOAD=repr(load), AC=sweep.LG_AC, PSRR=psrr,
                      SEEDS="\n".join(f".param seed{i}=0\n.nodeset v({n})={{seed{i}}}"
                                      for i, n in enumerate(nodes)),
                      SET_SEEDS="\n".join(f"let seed = v({n})[last]\nalterparam seed{i} = $&seed"
                                          for i, n in enumerate(nodes)))
        return fill("matched_return.spice.tmpl", fields), ["loopgain.dat"]
    if unit["kind"] == "rload_lg":
        fields["AC"] = sweep.LG_AC
        if unit.get("divider_injection"):
            fields.update(divider_probe(unit["core"], work / fields["NETLIST"]))
        else:
            fields["CORE_BODY"] = sweep.core_body(work / fields["NETLIST"])
            fields["RETURN_RATIO"] = "let lg = -v(fb)/v(fbamp)"
        return fill("rload_loopgain.spice.tmpl", fields), ["loopgain.dat", "pulse.dat"]
    if unit["kind"] == "inner":
        body = sweep.core_body(work / inner_netlist(unit["core"])).splitlines()
        body[body.index("Vbreak FB FBAMP 0 ac 1")] = "Lopen FB FBAMP 1e9\nCopen FBAMP 0 1"
        if unit["core"] in ("s6", "s7"):
            # The switched kick cap also couples VOUT to the ramp input when
            # enabled. Open both external feedback paths for the inner-loop AC.
            amp, = [line for line in body if line.startswith("Xamp FBAMP VREF SSR ")]
            body[body.index(amp)] = amp.replace(" VREF SSR ", " VREF SSRAMP ")
            body.extend(["Lramp SSR SSRAMP 1e9", "Cramp SSRAMP 0 1"])
        fields.update({"NETLIST": inner_netlist(unit["core"]),
                       "CORE_BODY": "\n".join(body), "AC": INNER_AC})
        return fill("inner_loopgain.spice.tmpl", fields), list(INNER_OUTPUTS)
    pwl, tstop = PROFILES[unit["profile"]]
    fields.update({
        "LOADNOTE": f"{load * 1e3:g} mA",
        "TRTOL": f" trtol={unit['trtol']}" if "trtol" in unit else "",
        "ENPWL": pwl.replace("V", f"{unit['vin']:.2f}"), "TSTOP": tstop, "DT": unit["dt"],
        "SSR": "v(xtop.ssr)" if unit["core"] in RAMP_CORES else "",
    })
    return fill("startup.spice.tmpl", fields), ["wave.dat"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_manifest(work: Path) -> None:
    files = {p.relative_to(work).as_posix(): sha256(p)
             for p in sorted(work.rglob("*")) if p.is_file()}
    with open(work / MANIFEST, "x") as f:
        json.dump({"files": files}, f, indent=1)


def verify(work: Path) -> tuple[str, dict[str, str]]:
    """(manifest hash, file hashes), only if every staged file is unchanged."""
    path = work / MANIFEST
    if not path.is_file():
        raise SystemExit(f"{work}: no {MANIFEST}; run stage into a new directory")
    payload = path.read_bytes()
    files = json.loads(payload)["files"]
    changed = [n for n, digest in files.items()
               if not (work / n).is_file() or sha256(work / n) != digest]
    if changed:
        raise SystemExit(f"{work}: staged files changed since stage: {', '.join(changed)}")
    return hashlib.sha256(payload).hexdigest(), files


def copy_staged(work: Path, dest: Path, files: dict[str, str]) -> None:
    """Copy the verified input set for one invocation."""
    for name, digest in files.items():
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(work / name, target)
        if sha256(target) != digest:
            raise SystemExit(f"{name}: staged file changed while copying")


def stage(work: Path, campaigns: list[str], *, row9_netlist: Path | None = None) -> None:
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
    # Keep the historical manifests reproducible. Stage the two newer cores
    # independently so each run identifies its own wrapper and bare control.
    generators = {}
    if any(campaign != "row9" and not campaign.endswith(("6", "7")) for campaign in campaigns):
        generators.update(ss=gen_softstart.generate, s2=gen_softstart.generate2,
                          s3=gen_softstart.generate3, s4=gen_softstart.generate4,
                          s5=gen_softstart.generate5)
    if any(campaign.endswith("6") for campaign in campaigns):
        generators["s6"] = gen_softstart.generate6
    if any(campaign.endswith("7") for campaign in campaigns):
        generators["s7"] = gen_softstart.generate7
    for core, make in generators.items():
        committed = (HERE / CORES[core]).read_text()
        if committed != make():
            raise SystemExit(f"{CORES[core]} is stale: run gen_softstart.py")
        (work / CORES[core]).write_text(committed)
        # The DC deck holds both cores, so the wrapper needs another name there.
        (work / renamed({"core": core})).write_text(committed.replace(
            ".subckt ldo_core_cmos5l ", ".subckt ldo_core_cmos5l_ss "))
        (work / inner_netlist(core)).write_text(inner_break(committed))
    if generators:
        shutil.copyfile(gen_softstart.NETLIST, work / CORES["c"])
    row9_control = ROW9_MIXED_CONTROL if generators else CORES["c"]
    if "row9" in campaigns:
        # The live design. A historical record is replayed only on request.
        control = (row9_netlist or sweep.NETLIST).read_text()
        for cc in ROW9_CC:
            name = netlist_name({"cc": cc}, row9_control=row9_control)
            (work / name).write_text(sweep.scale_cc_width(control, cc))
    for css in (0.8, 1.2):
        # Value sweep of the MoM capacitor: it has no corner models.
        for core, make in generators.items():
            if core == "s4":
                continue  # No candidate-4 capacitor campaign.
            nominal = {"s5": gen_softstart.CSS_SIDE5, "s6": gen_softstart.CSS_SIDE5,
                       "s7": gen_softstart.CSS_SIDE7}.get(core, gen_softstart.CSS_SIDE)
            side = nominal * css ** 0.5
            (work / f"{STEMS[core]}_css{int(round(css * 100))}.spice").write_text(make(side))
    inputs = [{"path": f"osdi/{p.name}", "name": f"osdi/{p.name}"} for p in pdk.osdi]
    # One request list per stage call, so small campaigns share a fleet launch.
    name, decks = "-".join(campaigns), []
    for campaign in campaigns:
        for unit in units(campaign):
            text, outputs = render(unit, work, pdk, row9_control=row9_control)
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
    write_manifest(work)


def probe(work: Path, uid: str) -> int:
    """Run one staged unit in its own directory; file it only if it succeeded."""
    files = verify(work)[1]
    deck = f"{uid}.spice"
    if deck not in files:
        raise SystemExit(f"{uid}: no staged deck")
    out = work / "out" / "local" / uid
    if out.exists():
        raise SystemExit(f"{out} exists: an earlier probe is never overwritten")
    (work / "probe").mkdir(exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix=f"{uid}.", dir=work / "probe"))
    copy_staged(work, run_dir, files)
    proc = subprocess.run(["ngspice", "-b", deck], cwd=run_dir,
                          capture_output=True, text=True, timeout=1800)
    (run_dir / "stdout.log").write_text(proc.stdout + proc.stderr)
    expected = re.findall(r"(?m)^wrdata (\S+)", (run_dir / deck).read_text())
    missing = [n for n in expected if not (run_dir / n).is_file()]
    if proc.returncode or missing:
        print(uid, "FAILED: exit", proc.returncode, "missing", missing, "see", run_dir,
              file=sys.stderr)
        return proc.returncode or 1
    out.mkdir(parents=True)
    for name in ["stdout.log", *expected]:
        shutil.copyfile(run_dir / name, out / name)
    print(uid, "exit 0", out)
    return 0


def member_report_paths(attempt: Path, request: str) -> list[Path]:
    """Where a request's member report can be, resolved inside the attempt so
    that a copied work directory still reduces. klt 0.10.0 names the directory
    ``<stem>.request``, klt 0.10.15 ``<stem>``; the receipt's digest says which
    file was certified."""
    stem = Path(request).stem
    paths = [attempt / "results" / name / "report.json"
             for name in (stem, stem.removesuffix(".request"))]
    return [p for p in paths
            if p.is_file() and p.resolve().is_relative_to(attempt.resolve())]


def run_fleet(attempt: Path, inputs: Path, requests: list[str], wait: int) -> int:
    help_text = subprocess.run(["klt", "sim", "--help"], check=True,
                               capture_output=True, text=True).stdout
    interruption_retry = ["--retry-interrupted", "2"] if "--retry-interrupted" in help_text else []
    with open(attempt / "klt.json", "w") as report, open(attempt / "klt.log", "w") as err:
        return subprocess.run(
            ["klt", "sim", "--batch-set", *(str(inputs / p) for p in requests),
             "--backend", "batch", "--max-in-flight", "4", "--capacity-retries", "3",
             *interruption_retry,
             "--wait-for-capacity", str(wait), "-o", str(attempt / "results"),
             "--format", "json"], stdout=report, stderr=err).returncode


def run_local(attempt: Path, inputs: Path, requests: list[str]) -> int:
    """Use the staged deck lists and KLT's per-unit report on this host."""
    status = 0
    for request in requests:
        dest = attempt / "results" / Path(request).stem
        dest.mkdir(parents=True)
        with (dest / "report.json").open("x") as report, (dest / "klt.log").open("x") as log:
            result = subprocess.run(
                ["klt", "sim", str(inputs / request), "--backend", "local-parallel",
                 "--max-workers", "2", "-o", str(dest), "--format", "json"],
                stdout=report, stderr=log)
            status = status or result.returncode
    return status


def submit(work: Path, campaigns: list[str], wait: int, local: bool = False) -> int:
    manifest, staged = verify(work)
    name = "-".join(campaigns)
    pattern = re.compile(rf"{re.escape(name)}\.\d+\.request\.json")
    requests = sorted(p for p in staged if pattern.fullmatch(p))
    if not requests:
        raise SystemExit(f"{work}: no staged requests for {name}. Use the stage campaign list.")

    root = work / (LOCAL_KLT if local else FLEET)
    root.mkdir(parents=True, exist_ok=True)
    attempt = Path(tempfile.mkdtemp(prefix=f"{name}.", dir=root))
    inputs = attempt / "inputs"
    copy_staged(work, inputs, staged)
    print(f"{name}: attempt {attempt}", flush=True)
    code = run_local(attempt, inputs, requests) if local else run_fleet(attempt, inputs, requests, wait)

    # A partial set can have good member reports even when klt exits nonzero.
    # Publish the receipt atomically after that attempt has finished writing.
    reports = {}
    for request in requests:
        # The attempt is new, so only this launch can have written a report.
        for path in member_report_paths(attempt, request):
            reports[request] = sha256(path)
    pending = attempt / (RECEIPT + ".tmp")
    pending.write_text(json.dumps({"manifest": manifest, "reports": reports}, indent=2) + "\n")
    pending.replace(attempt / RECEIPT)
    return code


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("stage", "probe", "submit", "reduce"))
    ap.add_argument("work", type=Path)
    ap.add_argument("args", nargs="*")
    ap.add_argument("--wait", type=int, default=600, help="seconds to wait for fleet capacity")
    ap.add_argument("--local", action="store_true",
                    help="use only local KLT campaign receipts (submit or reduce)")
    ap.add_argument("--row9-pre-row14", action="store_true",
                    help="stage row9 on the frozen core from before #27 (historical replay)")
    opts = ap.parse_args()
    if opts.row9_pre_row14 and opts.command != "stage":
        ap.error("--row9-pre-row14 is for stage")
    if opts.local and opts.command not in ("submit", "reduce"):
        ap.error("--local is for submit and reduce")
    work = opts.work.resolve()
    if opts.command == "stage":
        stage(work, opts.args,
              row9_netlist=sweep.PRE_ROW14 if opts.row9_pre_row14 else None)
    elif opts.command == "probe":
        sys.exit(probe(work, opts.args[0]))
    elif opts.command == "submit":
        sys.exit(submit(work, opts.args, opts.wait, opts.local))
    else:
        import reduce as reducer
        reducer.reduce(work, opts.args[0], opts.args[1:], local=opts.local)


if __name__ == "__main__":
    main()
