#!/usr/bin/env python3
"""Screen load-following compensation zeros on test-only copies of the core (#4).

    zero_track.py stage <dir> <screen> [--local ID]   # render decks + request
    zero_track.py submit <dir> [wait_s]               # klt sim, batch fleet
    zero_track.py reduce <dir> <record-id>            # records/<record-id>.zero.*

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
PM_BAR, GM_BAR, PSRR_BAR = 45.0, 10.0, 50.0

RZ_LINE = "XRz MZ G1 VSS rhigh w=1e-6 l=28.81e-6 m=1 b=39 mm_ok=1"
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
    raise SystemExit(f"unknown screen {screen}")


def candidate_netlist(spec: dict, cc: float, inner: bool) -> str:
    text = run.NETLIST.read_text()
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
    body = run.core_body(run.NETLIST).splitlines()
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

def read_complex(path: Path, n: int) -> tuple[list[float], list[list[complex]]]:
    """wrdata of 2n real vectors: (scale, value) pairs -> f and n complex lists."""
    rows = [[float(x) for x in line.split()] for line in path.read_text().splitlines()]
    return [r[0] for r in rows], [[complex(r[4 * k + 1], r[4 * k + 3]) for r in rows]
                                  for k in range(n)]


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


def verdict(value, bar, strict=False) -> str:
    if value is None:
        return "unmeasured"
    return "pass" if (value > bar if strict else value >= bar) else "fail"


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
        rows = ac_metrics.read_wrdata(out / "p.dat", 2)
        row["psrr_1khz"] = min(rows, key=lambda r: abs(math.log10(r[0]) - 3))[1]
        row["pm_verdict"] = verdict(row["pm"], PM_BAR)
        row["gm_verdict"] = verdict(row["gm"], GM_BAR)
        row["psrr_verdict"] = verdict(row["psrr_1khz"], PSRR_BAR, strict=True)
    else:
        # Inner loop stable: no critical-line crossing at or above unity, and
        # every unity crossing (if any) keeps a positive signed margin.
        stable = (row["gm"] is None or row["gm"] > 0) and (row["pm"] is None or row["pm"] > 0)
        row["inner_verdict"] = "stable" if stable else "unstable"
    row["certified"] = row["lf_disagreement"] <= LOW_FREQ_TOL
    return row


def reduce(work: Path, record: str) -> None:
    units = json.loads((work / "units.json").read_text())
    report = json.loads((work / "klt-report.json").read_text())
    by_id = {u["id"]: u for u in report["units"]}
    rows, missing, hashes = [], [], {}
    for unit in units:
        u = by_id.get(unit["id"])
        if not u or u.get("exit_code") != 0 or u.get("missing_outputs"):
            missing.append(unit["id"])
            continue
        log = (work / "out" / u["stdout"]).read_text(errors="replace")
        out = (work / "out" / u["stdout"]).parent
        if not (out / "v.dat").is_file():
            out = work / "out" / unit["id"]
        rows.append(reduce_unit(unit, out, log))
    records = HERE / "records"
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(records / f"{record}.zero.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, keys, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in r.items()})
    with tarfile.open(records / f"{record}.zero.raw.tar.xz", "w:xz") as tar:
        for name in ("units.json", "request.json", "klt-report.json", "provenance.json", "out"):
            tar.add(work / name, name)
        for path in sorted(work.glob("*.spice")):
            tar.add(path, path.name)
    print(f"{len(rows)} reduced, {len(missing)} missing", *missing[:10], sep="\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("stage", "submit", "reduce"))
    ap.add_argument("dir", type=Path)
    ap.add_argument("arg", nargs="?")
    opts = ap.parse_args()
    work = opts.dir.resolve()
    if opts.command == "stage":
        work.mkdir(parents=True, exist_ok=True)
        stage(work, opts.arg)
    elif opts.command == "submit":
        sys.exit(submit(work, opts.arg or "600"))
    else:
        reduce(work, opts.arg)


if __name__ == "__main__":
    main()
