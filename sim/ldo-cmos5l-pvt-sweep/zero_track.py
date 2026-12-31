#!/usr/bin/env python3
"""Screen load-following compensation zeros on test-only copies of the core (#4).

    zero_track.py stage <dir> <screen> [--local ID]   # render decks + request
    zero_track.py submit <dir> [wait_s]               # klt sim, batch fleet
    zero_track.py tran <dir> <candidate> <point>      # one local transient
    zero_track.py reduce <dir> <record-id>            # records/<record-id>.zero.*
    zero_track.py rescore <old-id> <record-id>        # re-reduce an archived record

Candidates edit only the line(s) named in ``candidate_netlist``; the committed
core netlist is read, never written. See README.md, "Load-following zero".
"""

from __future__ import annotations

import argparse
import cmath
import csv
import json
import math
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
sys.path.insert(0, str(SIM))
sys.path.insert(0, str(HERE))

import ac_metrics  # noqa: E402
import run  # noqa: E402
from harness import pdk as pdk_mod  # noqa: E402
from harness import toolchain  # noqa: E402

# DR-0015's six points: (MOS, temp, res, load A, Cout F, ESR ohm). VIN 3.30 V.
POINTS = {
    "P1": ("ss", 125, "bcs", 0.0, 1e-6, 0.0),
    "P2": ("ff", -40, "wcs", 0.0, 1e-6, 0.0),
    "P3": ("ff", -40, "wcs", 50e-3, 0.33e-6, 0.0),
    "P4": ("ff", -40, "wcs", 50e-3, 0.33e-6, 0.5),
    "P5": ("ss", 125, "wcs", 0.0, 3.45e-6, 0.0),
    "P6": ("ss", 125, "bcs", 1e-3, 1e-6, 0.0),
}
VIN = 3.30
VREF = 1.2
LOW_FREQ_TOL = 0.01          # |T - Tv| / |Tv| at low frequency
PSRR_BAR = 50.0              # PM / GM bars: ac_metrics (DR-0014)

RZ_LINE = "XRz MZ G1 VSS rhigh w=1e-6 l=28.81e-6 m=1 b=39 mm_ok=1"
#: The screen (DR-0003) ran on the core before the gate clamp of issue #31.
NETLIST = Path(__file__).resolve().parents[1] / "ldo-cmos5l-softstart/fixtures/dr0011/ldo_core_cmos5l.spice"
MN3_LINE = "XMn3 OUT G1 VSS VSS sg13_hv_nmos w=20u l=1u ng=1 m=1 mm_ok=1"

# Load-current sense: a PMOS with the pass device's gate and source.
SENSE = "XMsns VS OUT VDD VDD sg13_hv_pmos w=0.5u l=1u ng=1 m=1 mm_ok=1"
LOADS_OF_SENSE = {
    # square-root law: two diode-connected NMOS in series
    "dio": ["XMd1 VS VS VSM VSS sg13_hv_nmos w=1u l=4u ng=1 m=1 mm_ok=1",
            "XMd2 VSM VSM VSS VSS sg13_hv_nmos w=1u l=4u ng=1 m=1 mm_ok=1"],
    # linear law above one diode drop: rhigh on a diode-connected NMOS
    "res": ["XRsns VS VSM VSS rhigh w=1e-6 l=25e-6 m=1 b=11 mm_ok=1",
            "XMd2 VSM VSM VSS VSS sg13_hv_nmos w=1u l=4u ng=1 m=1 mm_ok=1"],
}


def candidates(screen: str) -> dict[str, dict]:
    """name -> {drive, l (triode length, um), rmax (XRz units in series)}."""
    c = lambda drive, l=None, rmax=1: {"drive": drive, "l": l, "rmax": rmax}
    if screen == "screen1":
        out = {"base": c(None), "fix8": c(None, rmax=8), "eaout-l5-r8": c("eaout", 5, 8)}
        for drive in ("dio", "res"):
            for length in (2, 8, 20):
                out[f"{drive}-l{length}-r8"] = c(drive, length, 8)
            out[f"{drive}-l8-r1"] = c(drive, 8, 1)
        return out
    if screen == "screen2":
        # Intermediate maxima, and tracking devices across the unchanged XRz.
        out = {"fix2": c(None, rmax=2), "fix4": c(None, rmax=4)}
        for drive in ("dio", "res"):
            for length in (20, 30):
                out[f"{drive}-l{length}-r1"] = c(drive, length, 1)
        return out
    raise SystemExit(f"unknown screen {screen}")


def candidate_netlist(spec: dict, cc: float, inner: bool) -> str:
    text = NETLIST.read_text()
    if text.count(RZ_LINE) != 1 or text.count(MN3_LINE) != 1:
        raise SystemExit("core netlist changed: XRz / XMn3 line not found")
    rz, node = [], "MZ"
    for i in range(spec["rmax"]):
        nxt = "G1" if i == spec["rmax"] - 1 else f"RZ{i}"
        rz.append(RZ_LINE.replace("XRz MZ G1", f"XRz{i or ''} {node} {nxt}"))
        node = nxt
    drive = spec["drive"]
    if drive:
        gate = "OUT" if drive == "eaout" else "VS"
        rz.append(f"XMz MZ {gate} G1 VSS sg13_hv_nmos w=0.5u l={spec['l']}u ng=1 m=1 mm_ok=1")
        if drive != "eaout":
            rz += [SENSE, *LOADS_OF_SENSE[drive]]
    text = text.replace(RZ_LINE, "\n".join(rz))
    if cc != 1.0:
        text, n = re.subn(r"(?m)^(XCc .*? w=)170e-6 ", rf"\g<1>{run.CC_NOMINAL * cc:.4g} ", text)
        if n != 1:
            raise SystemExit("XCc w=170e-6 not found")
    if inner:
        # Two 0 V sources in XMn3's gate lead: the inner-loop break.
        text = text.replace(MN3_LINE, "\n".join(
            ["Vbr G1 G1X 0", "Vsn G1X G1G 0", MN3_LINE.replace("OUT G1 ", "OUT G1G ")]))
    return text


def complex_wrdata(name: str, vectors: dict[str, str]) -> list[str]:
    out, cols = [], []
    for key, expr in vectors.items():
        out += [f"let {key}_re = real({expr})", f"let {key}_im = imag({expr})"]
        cols += [f"{key}_re", f"{key}_im"]
    return out + [f"wrdata {name} {' '.join(cols)}"]


def render(spec: dict, point: str, cc: float, bench: str, netlist: str, pdk) -> tuple[str, list[str]]:
    mos, temp, res, load, cout, esr = POINTS[point]
    inner = bench == "inner"
    body = run.core_body(NETLIST).splitlines()
    at = body.index("Vbreak FB FBAMP 0 ac 1")
    if inner:
        # Outer loop: closed at DC (inductor), amplifier input AC-grounded.
        body[at] = "Lopen FB FBAMP 1e9\nCopen FBAMP 0 1"
        probes = {"drv": "v(xamp.g1)", "gat": "v(xamp.g1g)"}
        currents = {"im": "i(v.xamp.vbr)", "ix": "i(v.xamp.vsn)"}
        sources, inject = ("v.xamp.vbr", "Iinj"), "Iinj 0 xamp.g1x dc 0 ac 0"
    else:
        # Vsense measures the current into the amplifier input.
        body[at] = "Vbreak FB FBAMP 0 ac 0\nVsense FBAMP FBG 0"
        body = [line.replace("Xamp FBAMP ", "Xamp FBG ") for line in body]
        probes = {"drv": "v(fb)", "gat": "v(fbamp)"}
        currents = {"im": "i(vbreak)", "ix": "i(vsense)"}
        sources, inject = ("vbreak", "Iinj"), "Iinj 0 FBAMP dc 0 ac 0"
    vsrc, isrc = sources
    ac = run.LG_AC
    control = ["set num_threads=1", "set numdgt=15",
               *[f"pre_osdi osdi/{p.name}" for p in pdk.osdi], "op",
               "echo OP vout $&v(vout)", "let v = v(eaout)", "echo OP eaout $&v",
               "let v = v(xamp.g1)", "echo OP g1 $&v", "let v = -i(vin)", "echo OP ivin $&v"]
    if spec["drive"]:
        if spec["drive"] != "eaout":
            control += ["let v = v(xamp.vs)", "echo OP vs $&v"]
        control += ["let v = @n.xamp.xmz.nsg13_hv_nmos[gds]", "echo OP gds_z $&v"]
    control += [f"alter @{vsrc}[acmag] = 1", ac, *complex_wrdata("v.dat", probes),
                f"alter @{vsrc}[acmag] = 0", f"alter @{isrc.lower()}[acmag] = 1", ac,
                *complex_wrdata("i.dat", currents)]
    outputs = ["v.dat", "i.dat"]
    if not inner:
        control += [f"alter @{isrc.lower()}[acmag] = 0", "alter @vin[acmag] = 1", run.PSRR_AC,
                    "let psrr_db = -db(v(vout)/v(vin))", "wrdata p.dat psrr_db"]
        outputs.append("p.dat")
    bottom = run.esr_fields(esr)
    deck = "\n".join([
        f"* zero-tracking screen: {point} cc={cc} {bench}; rendered by zero_track.py",
        f'.lib "models/cornerMOShv.lib" mos_{mos}',
        f'.lib "models/cornerRES.lib" res_{res}',
        '.lib "models/cornerCAP.lib" cap_typ',
        f".options temp={temp} tnom=27",
        f'.include "{netlist}"',
        f"Vin VIN 0 dc {VIN} ac 0", f"Vref VREF 0 dc {VREF} ac 0", "Ibias IBIAS 0 dc 2u",
        f"Iload VOUT 0 dc {load!r}", f"Cout VOUT {bottom['COUT_BOTTOM']} {cout!r}",
        bottom["ESR_LINE"], "Vgnd VSS 0 dc 0", *body, "Ven EN VIN dc 0", inject,
        ".control", *control, ".endc", ".end", ""])
    return deck, outputs


def unit_list(screen: str) -> list[dict]:
    return [{"id": f"{name}--{point}--cc{int(cc * 100)}--{bench}", "cand": name,
             "point": point, "cc": cc, "bench": bench, "spec": spec}
            for name, spec in candidates(screen).items()
            for point in POINTS for cc in (1.0, 0.65) for bench in ("outer", "inner")]


def stage(work: Path, screen: str) -> None:
    pdk = pdk_mod.find_pdk(SIM)
    pins = toolchain.load_pins(SIM)
    if pdk.version != pins["pdk_version"]:
        raise SystemExit(f"PDK {pdk.version} is not the pin {pins['pdk_version']}")
    for sub, files in (("models", pdk.model_closure()), ("osdi", pdk.osdi)):
        (work / sub).mkdir(parents=True, exist_ok=True)
        for source in files:
            (work / sub / source.name).write_bytes(source.read_bytes())
    inputs = [{"path": f"osdi/{p.name}", "name": f"osdi/{p.name}"} for p in pdk.osdi]
    decks = []
    for unit in unit_list(screen):
        netlist = f"{unit['cand']}--cc{int(unit['cc'] * 100)}--{unit['bench']}.spice"
        (work / netlist).write_text(
            candidate_netlist(unit["spec"], unit["cc"], unit["bench"] == "inner"))
        deck, outputs = render(unit["spec"], unit["point"], unit["cc"], unit["bench"],
                               netlist, pdk)
        (work / f"{unit['id']}.spice").write_text(deck)
        decks.append({"id": unit["id"], "deck": f"{unit['id']}.spice", "inputs": inputs,
                      "outputs": outputs, "timeout_s": 600})
    (work / "units.json").write_text(json.dumps(unit_list(screen), indent=1) + "\n")
    (work / "provenance.json").write_text(json.dumps(
        {"pdk_version": pdk.version, "file_sha256": pdk.file_hashes()}, indent=1) + "\n")
    (work / "request.json").write_text(json.dumps(
        {"engine": "ngspice", "models": {"pdk": "ihp-sg13g2"},
         "batch": {"job_timeout_s": 2400}, "decks": decks}, indent=1) + "\n")


def submit(work: Path, wait: str = "600") -> int:
    with open(work / "klt-report.json", "w") as report, open(work / "klt-stderr.log", "w") as err:
        return subprocess.run(
            ["klt", "sim", str(work / "request.json"), "--backend", "batch",
             "--wait-for-capacity", wait, "-o", str(work / "out"), "--format", "json"],
            stdout=report, stderr=err).returncode


# --------------------------------------------------------------------------- #
# Reduction
# --------------------------------------------------------------------------- #

def check_axis(freqs: list[float], analysis: str) -> None:
    """Raise unless ``freqs`` is the whole sweep of ``ac dec N fstart fstop``."""
    _, _, per_dec, start, stop = ["ac", *analysis.split()]
    lo, hi = (float(x.replace("meg", "e6").replace("g", "e9")) for x in (start, stop))
    want = [lo * 10 ** (k / int(per_dec))
            for k in range(round(math.log10(hi / lo) * int(per_dec)) + 1)]
    if len(freqs) != len(want) or not all(
            math.isclose(f, w, rel_tol=1e-6) for f, w in zip(freqs, want)):
        raise ValueError(f"sweep axis is not '{analysis}' ({len(freqs)} of {len(want)} points)")


def read_complex(path: Path, n: int) -> tuple[list[float], list[list[complex]]]:
    """wrdata of 2n real vectors: (scale, value) pairs -> f and n complex lists.

    Every column must carry the complete loop-gain axis and finite values."""
    rows = [[float(x) for x in line.split()] for line in path.read_text().splitlines()]
    if any(len(r) != 4 * n or not all(map(math.isfinite, r)) for r in rows):
        raise ValueError(f"{path.name}: short or non-finite row")
    freqs = [r[0] for r in rows]
    check_axis(freqs, run.LG_AC.removeprefix("ac "))
    if any(r[k] != r[0] for r in rows for k in range(0, 4 * n, 2)):
        raise ValueError(f"{path.name}: columns are on different axes")
    return freqs, [[complex(r[4 * k + 1], r[4 * k + 3]) for r in rows] for k in range(n)]


def psrr_1khz(path: Path) -> float | None:
    """PSRR at 1 kHz; None unless the whole PSRR sweep is there."""
    try:
        rows = ac_metrics.read_wrdata(path, 2)
        check_axis([r[0] for r in rows], run.PSRR_AC.removeprefix("ac "))
    except (OSError, ValueError, IndexError):
        return None
    value = min(rows, key=lambda r: abs(math.log10(r[0]) - 3))[1]
    return value if math.isfinite(value) else None


def two_injection(drv, gat, im, ix) -> tuple[list[complex], list[complex]]:
    """(single-injection Tv, Middlebrook T). Current direction: ``im`` through
    the voltage source from the driving side to the gate side, ``ix`` from
    there into the gate; Ti = -im/ix."""
    tv = [-d / g for d, g in zip(drv, gat)]
    ti = [-a / b for a, b in zip(im, ix)]
    return tv, [(v * i - 1) / (v + i + 2) for v, i in zip(tv, ti)]


def margins(freqs, trace) -> dict:
    """PM/GM from every crossing in the sweep (ac_metrics' crossing finder)."""
    res = ac_metrics.classify_margins_trace(
        freqs, [20 * math.log10(max(abs(t), 1e-30)) for t in trace],
        [math.degrees(cmath.phase(t)) for t in trace])
    zc = res["zero_db_crossings"]
    return {"fug_hz": zc[0]["freq_hz"] if zc else None, "n0db": len(zc),
            "pm": res["pm"]["value_deg"], "gm": res["gm"]["value_db"],
            "dr14_pm": res["pm"]["verdict"], "dr14_gm": res["gm"]["verdict"]}


def margin_verdict(value, classified: str) -> str:
    """The DR-0014 verdict, never a pass without an actual crossing."""
    if value is None:
        return "unmeasured"
    return "inconclusive" if classified == "ambiguous" else classified


def psrr_verdict(value) -> str:
    if value is None:
        return "unmeasured"
    return "pass" if value > PSRR_BAR else "fail"


def point_status(outer: dict | None, inner: dict | None) -> str:
    """One point, both loops: 'pass', 'ruled out' or 'inconclusive'.

    A pass needs PM, GM and PSRR to pass, a stable inner loop, and both loops'
    two-injection results certified."""
    if not outer:
        return "inconclusive"
    verdicts = [outer[k] for k in ("pm_verdict", "gm_verdict", "psrr_verdict")]
    if "fail" in verdicts or (inner and inner["inner_verdict"] == "unstable"):
        return "ruled out"
    good = (verdicts == ["pass"] * 3 and outer["certified"] and inner is not None
            and inner["inner_verdict"] == "stable" and inner["certified"])
    return "pass" if good else "inconclusive"


def reduce_unit(unit: dict, out: Path, log: str) -> dict:
    f, (drv, gat) = read_complex(out / "v.dat", 2)
    _, (im, ix) = read_complex(out / "i.dat", 2)
    tv, t = two_injection(drv, gat, im, ix)
    single, two = margins(f, tv), margins(f, t)
    op = {k: float(v) for k, v in re.findall(r"^OP (\w+) (\S+)", log, re.M)}
    row = {k: unit[k] for k in ("cand", "point", "cc", "bench")}
    # Low-frequency identity of the two methods: up to a decade below f_ug
    # (inner loop: it has no DC gain, so every sample below 1 kHz).
    top = two["fug_hz"] / 10 if two["fug_hz"] and unit["bench"] == "outer" else 1e3
    row["lf_disagreement"] = max(abs(b - a) / abs(a) for x, a, b in zip(f, tv, t)
                                 if x <= top and abs(a) > 0)
    row["max_gain_db"] = max(20 * math.log10(max(abs(v), 1e-30)) for v in t)
    row.update({f"{k}_1inj": v for k, v in single.items()})
    row.update(two)
    load = POINTS[unit["point"]][3]
    row["iq_ua"] = (op["ivin"] - load) * 1e6
    for key in ("vout", "eaout", "g1", "vs"):
        row[key] = op.get(key)
    row["r_triode_ohm"] = 1 / op["gds_z"] if op.get("gds_z") else None
    if unit["bench"] == "outer":
        row["psrr_1khz"] = psrr_1khz(out / "p.dat")
        row["pm_verdict"] = margin_verdict(row["pm"], row["dr14_pm"])
        row["gm_verdict"] = margin_verdict(row["gm"], row["dr14_gm"])
        row["psrr_verdict"] = psrr_verdict(row["psrr_1khz"])
    else:
        # Inner loop stable: no critical-line crossing at or above unity, and
        # every unity crossing (if any) keeps a positive signed margin.
        if row["pm"] is None and row["gm"] is None and row["max_gain_db"] >= 0:
            row["inner_verdict"] = "unmeasured"
        else:
            stable = (row["gm"] is None or row["gm"] > 0) and (row["pm"] is None or row["pm"] > 0)
            row["inner_verdict"] = "stable" if stable else "unstable"
    row["certified"] = row["lf_disagreement"] <= LOW_FREQ_TOL
    return row


def summary(rows: list[dict], report: dict, missing: list[str]) -> str:
    """Per-point verdict tables. A unit without a usable result never counts as a pass."""
    def num(v, fmt=".1f"):
        return "unmeasured" if v is None else format(v, fmt)

    remote = report.get("environment", {}).get("remote") or {}
    outer = {(r["cand"], r["cc"], r["point"]): r for r in rows if r["bench"] == "outer"}
    inner = {(r["cand"], r["cc"], r["point"]): r for r in rows if r["bench"] == "inner"}
    names = list(dict.fromkeys(r["cand"] for r in rows))
    out = [f"Job `{remote.get('job_id')}`, state {remote.get('state')}, worker ngspice "
           f"{report.get('environment', {}).get('engine_version')}. {len(rows)} units reduced, "
           f"{len(missing)} without a usable result.", "",
           "## Points of six, both loops", "",
           "PM and GM are DR-0014 verdicts; an ambiguous or crossing-free reading is not a "
           "pass. **pass** needs PM >= 45 deg, GM >= 10 dB, PSRR 1 kHz > 50 dB, a stable "
           "inner loop and both two-injection results certified (low-frequency disagreement "
           f"<= {LOW_FREQ_TOL:.0%}). **ruled out**: a failed bar or an unstable inner loop. "
           "Anything else is **inconclusive**.", "",
           "| candidate | Cc | PM | GM | PSRR | inner stable | inner stable and certified "
           "| **pass** | inconclusive | ruled out |", "|---|---|---|---|---|---|---|---|---|---|"]
    for name in names:
        for cc in (1.0, 0.65):
            pairs = [(outer.get((name, cc, p)), inner.get((name, cc, p))) for p in POINTS]
            n = lambda key: sum(o[key] == "pass" for o, _ in pairs if o)
            stable = [i for _, i in pairs if i and i["inner_verdict"] == "stable"]
            status = [point_status(o, i) for o, i in pairs]
            out.append(f"| {name} | {cc:g}x | {n('pm_verdict')} | {n('gm_verdict')} | "
                       f"{n('psrr_verdict')} | {len(stable)}/6 | "
                       f"{sum(i['certified'] for i in stable)}/6 | **{status.count('pass')}** | "
                       f"{status.count('inconclusive')} | {status.count('ruled out')} |")
    for point, (mos, temp, res, load, cout, esr) in POINTS.items():
        out += ["", f"## {point}: {mos} / {temp} C / res_{res}, load {load * 1e3:g} mA, "
                f"C {cout * 1e6:g} uF, ESR {esr * 1e3:g} mohm, VIN {VIN} V", "",
                "| candidate | Cc | PM two / single (deg) | GM two / single (dB) | PSRR 1k (dB) "
                "| PM | GM | PSRR | outer LF two-vs-single | R triode (ohm) | Iq (uA) | inner PM (deg) "
                "| inner LF two-vs-single | point |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for name in names:
            for cc in (1.0, 0.65):
                r = outer.get((name, cc, point))
                if not r:
                    out.append(f"| {name} | {cc:g}x | no result | | | | | | | | | | | inconclusive |")
                    continue
                i = inner.get((name, cc, point))
                lf = lambda x: (f"{x['lf_disagreement'] * 100:.3f} %"
                                + ("" if x["certified"] else " (uncertified)"))
                out.append(
                    f"| {name} | {cc:g}x | {num(r['pm'])} / {num(r['pm_1inj'])} | "
                    f"{num(r['gm'])} / {num(r['gm_1inj'])} | {num(r['psrr_1khz'], '.2f')} | "
                    f"{r['pm_verdict']} | {r['gm_verdict']} | {r['psrr_verdict']} | {lf(r)} | "
                    f"{num(r['r_triode_ohm'], '.3g')} | {num(r['iq_ua'], '.2f')} | "
                    + (f"{num(i['pm'])} ({i['inner_verdict']}) | {lf(i)} | " if i
                       else "no result | | ")
                    + f"{point_status(r, i)} |")
    return "\n".join(out) + "\n"


def check_loaded_models(provenance: dict, unit_json: Path) -> int:
    """Raise unless the worker recorded loading exactly the pinned model and
    OSDI files. Returns the number of files compared."""
    def short(path: str) -> str:
        return f"{Path(path).parent.name}/{Path(path).name}"

    pinned = {short(k): v for k, v in provenance["file_sha256"].items()}
    key = json.loads(unit_json.read_text())["key"]
    loaded = {k: v for k, v in {**key["inputs"], **key["includes"]}.items()
              if k.startswith(("models/", "osdi/"))}
    bad = sorted(k for k in pinned.keys() | loaded.keys() if pinned.get(k) != loaded.get(k))
    if not pinned or bad:
        raise ValueError("model/OSDI provenance not verified: "
                         + (", ".join(bad) or "nothing pinned"))
    return len(pinned)


def collect(work: Path) -> tuple[list[dict], dict, list[str], int]:
    """Reduce every unit with complete, verified evidence. The rest are listed
    with the reason and have no row, so they never count as a pass."""
    units = json.loads((work / "units.json").read_text())
    report = json.loads((work / "klt-report.json").read_text())
    provenance = json.loads((work / "provenance.json").read_text())
    by_id = {u["id"]: u for u in report["units"]}
    rows, missing, compared = [], [], 0
    for unit in units:
        u = by_id.get(unit["id"])
        if not u or u.get("exit_code") != 0 or u.get("missing_outputs"):
            missing.append(f"{unit['id']}: no result")
            continue
        try:
            log = (work / "out" / u["stdout"]).read_text(errors="replace")
            out = (work / "out" / u["stdout"]).parent
            if not (out / "v.dat").is_file():
                out = work / "out" / unit["id"]
            count = check_loaded_models(provenance, out / "unit.json")
            rows.append(reduce_unit(unit, out, log))
            compared += count
        except (OSError, ValueError, KeyError) as exc:
            missing.append(f"{unit['id']}: {exc}")
    return rows, report, missing, compared


def write_record(records: Path, record: str, members: dict) -> None:
    """Write ``<record>.zero.<suffix>`` for every member, or nothing: all names
    are reserved by exclusive creation first; records are append-only."""
    taken = []
    try:
        for suffix in members:
            path = records / f"{record}.zero.{suffix}"
            path.open("x").close()
            taken.append(path)
    except FileExistsError as exc:
        for path in taken:
            path.unlink()
        raise SystemExit(f"record {record} already exists ({exc.filename}); choose a new id")
    for path, write in zip(taken, members.values()):
        write(path)


def reduce(work: Path, record: str, source: str | None = None) -> None:
    """``source``: the record whose raw archive ``work`` was unpacked from; it
    stays the raw evidence and is not copied."""
    rows, report, missing, compared = collect(work)
    keys = list(dict.fromkeys(k for r in rows for k in r))

    def write_csv(path: Path) -> None:
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, keys, lineterminator="\n")
            w.writeheader()
            for r in rows:
                w.writerow({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in r.items()})

    def write_md(path: Path) -> None:
        rescored = "" if not source else (
            f"Re-scored from the raw archive `{source}.zero.raw.tar.xz`; no new simulation. "
            f"Supersedes the verdicts and totals of `{source}.zero.md` / `.csv`, which scored "
            "interpolated PM / GM over ambiguous readings, counted points whose inner loop was "
            "uncertified, and did not require complete sweeps or model hashes.\n\n")
        path.write_text(
            f"# {record} -- load-following zero screen (generated by zero_track.py)\n\n"
            "**Simulated**, schematic level. Draft limits from the repo README; "
            "nothing is ratified.\n\n" + rescored +
            f"{len(rows)} units have exactly the pinned model and OSDI files recorded as "
            f"loaded ({compared} hashes compared; `provenance.json` in the raw archive).\n\n"
            + summary(rows, report, missing)
            + ("\n## Units without a usable result\n\n"
               + "".join(f"- {m}\n" for m in missing) if missing else ""))

    def write_raw(path: Path) -> None:
        with tarfile.open(path, "w:xz") as tar:
            for name in ("units.json", "request.json", "klt-report.json", "provenance.json", "out"):
                # Model and OSDI copies are the pinned PDK's; their hashes are kept.
                tar.add(work / name, name, filter=lambda t: None if re.search(
                    r"/(models|osdi)(/|$)", t.name) else t)
            for deck in sorted(work.glob("*.spice")):
                tar.add(deck, deck.name)

    members = {"csv": write_csv, "md": write_md}
    if not source:
        members["raw.tar.xz"] = write_raw
    write_record(HERE / "records", record, members)
    print(f"{len(rows)} reduced, {len(missing)} without a usable result", *missing[:10], sep="\n")


def rescore(old: str, record: str) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(HERE / "records" / f"{old}.zero.raw.tar.xz") as tar:
            tar.extractall(tmp, filter="data")
        reduce(Path(tmp), record, source=old)


def tran(work: Path, name: str, point: str) -> None:
    """One closed-loop transient on local ngspice: a 0 -> 1 uA -> 0 load kick at
    a zero-load point, to confirm an inner-loop instability in the time domain."""
    deck = (work / f"{name}--{point}--cc100--outer.spice").read_text()
    head, rest = deck.split(".control\n")
    osdi = [line for line in rest.splitlines() if line.startswith("pre_osdi")]
    out = f"tran_{name}_{point}.dat"
    control = [".control", "set num_threads=1", *osdi, "tran 0.2u 3m 0 0.2u",
               f"wrdata {out} v(vout) v(eaout)", ".endc", ".end", ""]
    old, new = "Iload VOUT 0 dc 0.0\n", "Iload VOUT 0 dc 0 pulse(0 1u 10u 1u 1u 20u)\n"
    if old not in head:
        raise SystemExit(f"{point} is not a zero-load point")
    (work / f"tran_{name}_{point}.spice").write_text(head.replace(old, new) + "\n".join(control))
    subprocess.run(["ngspice", "-b", f"tran_{name}_{point}.spice"], cwd=work, check=True,
                   capture_output=True, timeout=600)
    rows = [[float(x) for x in line.split()] for line in (work / out).read_text().splitlines()]
    for lo, hi in ((10e-6, 200e-6), (1e-3, 1.5e-3), (2.5e-3, 3e-3)):
        window = [r for r in rows if lo <= r[0] <= hi]
        pp = [max(r[i] for r in window) - min(r[i] for r in window) for i in (1, 3)]
        print(f"{name} {point} {lo * 1e3:g}-{hi * 1e3:g} ms: VOUT {pp[0]:.3g} Vpp, "
              f"EAOUT {pp[1]:.3g} Vpp")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("stage", "submit", "reduce", "tran", "rescore"))
    ap.add_argument("dir", help="work directory (rescore: the old record id)")
    ap.add_argument("arg", nargs="?")
    ap.add_argument("point", nargs="?")
    opts = ap.parse_args()
    if opts.command == "rescore":
        rescore(opts.dir, opts.arg)
        return
    work = Path(opts.dir).resolve()
    if opts.command == "stage":
        work.mkdir(parents=True, exist_ok=True)
        stage(work, opts.arg)
    elif opts.command == "submit":
        sys.exit(submit(work, opts.arg or "600"))
    elif opts.command == "tran":
        tran(work, opts.arg, opts.point)
    else:
        reduce(work, opts.arg)


if __name__ == "__main__":
    main()
