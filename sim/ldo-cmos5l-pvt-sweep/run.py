#!/usr/bin/env python3
"""Run the migrated LDO benches on the pinned PDK and reduce them.

The benches are sg13g2-ldo's; PDK resolution, model staging, corner names and
the toolchain check are this repo's ``sim/harness``. See README.md.

    run.py probe                      # typical, 27 C, 3.30 V, local ngspice
    run.py grid --out <dir> [probe]   # render + submit a campaign (batch)
    run.py grid corners --out <dir>   # DC, loop gain, input range only
    run.py reduce <dir> <record-id>   # raw outputs -> records/<record-id>*
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
REPO = SIM.parent
sys.path.insert(0, str(SIM))

from harness import pdk as pdk_mod  # noqa: E402
from harness import toolchain  # noqa: E402

NETLIST = REPO / "design/sg13cmos5l/netlist/ldo_core_cmos5l.spice"
INHERITED = HERE / "inherited/ldo_core_cmos5l.spice"
#: Frozen 1.2 V control for the zero screen (#4) and historical row 9 replay.
PRE_ROW14 = HERE / "fixtures/pre-row14/ldo_core_cmos5l.spice"
REPLACEMENT_AMP = HERE / "fixtures/row14-replacement/ldo_core_cmos5l.spice"

MOS = ("tt", "ff", "ss", "sf", "fs")
RES = ("typ", "bcs", "wcs")
TEMPS = (-40, 27, 125)
VINS = (2.97, 3.30, 3.63)
LOADS = (0.0, 1e-3, 50e-3)                  # A
COUTS = (0.33e-6, 1e-6, 4.7e-6)             # F
ESRS = (0.0, 0.5)                           # ohm
CC_NOMINAL = 170e-6                         # m, XCc w
CC_SCALES = (0.8, 0.9, 1.1, 1.2)
VREF = {"redrawn": 1.2, "inherited": 0.9}
LG_AC = "ac dec 20 1 10g"
PSRR_AC = "ac dec 20 1 100meg"
VCM = [round(0.30 + 0.05 * i, 3) for i in range(43)]   # 0.30 .. 2.40 V
CAMPAIGNS = ("grid", "corners", "probe")             # ``run.py grid`` names


def subckt_body(netlist: Path, name: str) -> list[str]:
    """Device lines of one subcircuit."""
    lines, inside = [], False
    for line in netlist.read_text().splitlines():
        low = line.lower()
        if low.startswith(f".subckt {name} "):
            inside = True
        elif inside and low.startswith(".ends"):
            return lines
        elif inside and line.startswith("X"):
            lines.append(line)
    raise SystemExit(f"{netlist}: no subckt {name}")


def core_body(netlist: Path) -> str:
    """The core's own devices with the amplifier's INP moved to FBAMP."""
    out, broke = [], False
    for line in subckt_body(netlist, "ldo_core_cmos5l"):
        words = line.split()
        if words[0] == "Xamp":
            if words[1] != "FB":
                raise SystemExit(f"{netlist}: Xamp's first pin is not FB")
            out.append("Vbreak FB FBAMP 0 ac 1")
            words[1] = "FBAMP"
            line, broke = " ".join(words), True
        out.append(line)
    if not broke:
        raise SystemExit(f"{netlist}: no Xamp line")
    return "\n".join(out)


def replica(netlist: Path) -> str:
    nodes = {"VOUT": "REPT", "FB": "REPFB", "FBM": "REPFBM", "VSS": "0"}
    out = []
    for line in subckt_body(netlist, "ldo_core_cmos5l"):
        words = line.split()
        if re.fullmatch(r"XR(top|bot\d*)", words[0]):
            words[0] += "_rep"
            words[1:4] = [nodes[w] for w in words[1:4]]
            out.append(" ".join(words))
    return "\n".join(out)


def esr_fields(esr: float) -> dict[str, str]:
    if esr:
        return {"COUT_BOTTOM": "COUTN", "ESR_LINE": f"Resr COUTN 0 {esr!r}"}
    return {"COUT_BOTTOM": "0", "ESR_LINE": "* ESR = 0"}


def analyses(bench: str) -> tuple[str, list[str]]:
    """The .control analyses of a bench and the files they write."""
    text, outputs = [], []
    if bench == "dropout":
        # DR-0002 row 5: the first crossing on a continuous downward supply scan.
        return "set numdgt=17\nalter iload dc = 0.05\ndc Vin 3.30 1.70 -0.005\nwrdata dropout.dat v(vout)", ["dropout.dat"]
    if bench == "dcsweep":
        # A fine sweep around the dropout knee, then the three supplies.
        for n, load in enumerate(LOADS):
            knee, rails = f"dc_l{n}.dat", f"dc_l{n}b.dat"
            text += [f"alter iload dc = {load!r}", "dc Vin 1.80 2.20 0.005",
                     f"wrdata {knee} v(vout) i(vin) i(vdivsense)",
                     "dc Vin 2.97 3.635 0.33",
                     f"wrdata {rails} v(vout) i(vin) i(vdivsense)"]
            outputs += [knee, rails]
    elif bench in ("loopgain", "psrr"):
        for n, load in enumerate(LOADS):
            for m, cout in enumerate(COUTS):
                name = f"{bench}_l{n}_c{m}.dat"
                text += [f"alter iload dc = {load!r}", f"alter cout = {cout!r}"]
                if bench == "loopgain":
                    text += [LG_AC, "let lg = -v(fb)/v(fbamp)", "let lg_db = db(lg)",
                             "let lg_deg = ph(lg)*180/3.14159265358979",
                             f"wrdata {name} lg_db lg_deg"]
                else:
                    text += [PSRR_AC, "let psrr_db = -db(v(vout)/v(vin))",
                             f"wrdata {name} psrr_db"]
                outputs.append(name)
    else:  # cminput
        for vcm in VCM:
            text += [f"alter vcm dc = {vcm!r}", "op",
                     "let off = v(inp) - v(cm)", "let tail = v(xamp.tail)",
                     "let idd = -i(vdd)", "let vo = v(out)", "set o = $&off",
                     "set t = $&tail", "set i = $&idd", "set v = $&vo",
                     "ac lin 1 1 1", "let g = db(v(out)/v(inp,cm))", "set g = $&g",
                     f"echo CM {vcm!r} $o $t $i $v $g", "destroy all"]
    return "\n".join(text), outputs


def render(bench: str, netlist_name: str, netlist: Path, pdk, *, mos: str, res: str,
           temp: int, vin: float, vref: float, esr: float = 0.0) -> tuple[str, list[str]]:
    control, outputs = analyses(bench)
    fields = {
        "MOS": f"mos_{mos}", "RES": f"res_{res}", "CAP": "cap_typ", "TEMP": str(temp),
        "VIN": f"{vin:.2f}", "VREF": repr(vref), "NETLIST": netlist_name,
        "TARGET": f"{vin - 1.0:.2f}", "LOAD_A": repr(LOADS[1]), "COUT_F": repr(COUTS[1]),
        "OSDI": "\n".join(f"pre_osdi osdi/{p.name}" for p in pdk.osdi),
        "ANALYSES": control, **esr_fields(esr),
    }
    if bench == "loopgain":
        fields["CORE_BODY"] = core_body(netlist)
    if bench == "dropout":
        bench = "dcsweep"
    if bench == "dcsweep":
        fields["REPLICA"] = replica(netlist)
    text = (HERE / f"testbench/tb_{bench}_cmos5l.spice.tmpl").read_text()
    for key, value in fields.items():
        text = text.replace(f"@@{key}@@", value)
    if "@@" in text:
        raise SystemExit(f"{bench}: unfilled placeholder")
    return text, outputs


def units(campaign: str) -> list[dict]:
    """Every deck of a campaign, as parameter dicts."""
    out = []

    def add(group, bench, core, mos, res, temp, vin, esr=0.0, cc=1.0):
        uid = f"{group}-{mos}-{res}-{temp}c-{int(round(vin * 100))}"
        if bench in ("loopgain", "psrr"):
            uid += f"-e{int(esr * 1000)}"
        if cc != 1.0:
            uid += f"-cc{int(round(cc * 100))}"
        out.append({"id": uid, "group": group, "bench": bench, "core": core, "mos": mos,
                    "res": res, "temp": temp, "vin": vin, "esr": esr, "cc": cc})

    if campaign == "probe":
        for core in ("inherited", "redrawn"):
            for bench in ("dcsweep", "loopgain", "psrr"):
                add(f"{core[:3]}_{bench}", bench, core, "tt", "typ", 27, 3.30)
        add("cm", "cminput", "redrawn", "tt", "typ", 27, 3.30)
        return out
    if campaign == "corners":
        # Issue #3: DC, nominal-Cc loop gain and input range at every PVT point,
        # the input range also over the resistor corners.
        out = [u for u in units("grid") if u["group"] in ("dc", "lg")]
        for mos in MOS:
            for temp in TEMPS:
                for res in RES:
                    for vin in VINS:
                        add("cm", "cminput", "redrawn", mos, res, temp, vin)
        return out
    for mos in MOS:
        for temp in TEMPS:
            for res in RES:
                add("dc", "dcsweep", "redrawn", mos, res, temp, 3.30)
                for vin in VINS:
                    for esr in ESRS:
                        add("lg", "loopgain", "redrawn", mos, res, temp, vin, esr)
                        add("psrr", "psrr", "redrawn", mos, res, temp, vin, esr)
                for cc in CC_SCALES:
                    add("cc", "loopgain", "redrawn", mos, res, temp, 3.30, cc=cc)
                # unchanged core on the same grid, for the before/after comparison
                for bench, group in (("dcsweep", "inh_dc"), ("loopgain", "inh_lg"),
                                     ("psrr", "inh_psrr")):
                    add(group, bench, "inherited", mos, res, temp, 3.30)
            for vin in VINS:
                add("cm", "cminput", "redrawn", mos, "typ", temp, vin)
    return out


def scale_cc_width(text: str, factor: float) -> str:
    """Scale the compensation network's capacitor widths, keeping their PDK models."""
    if factor == 1.0:
        return text
    caps = ["XCc", *re.findall(r"(?m)^(XCf|XCdiv|XChp[234]?) ", text)]
    for name in caps:
        text, n = re.subn(rf"(?m)^({name} .*? w=)(\S+) ",
                          lambda m: f"{m[1]}{float(m[2]) * factor:.4g} ", text)
        if n != 1:
            raise ValueError(f"expected one {name} with a compensation width")
    return text


def stage(campaign: str, work: Path) -> Path:
    pdk = pdk_mod.find_pdk(SIM)
    pins = toolchain.load_pins(SIM)
    if pdk.version != pins["pdk_version"]:
        raise SystemExit(f"PDK {pdk.version} is not the pin {pins['pdk_version']}")
    for sub, files in (("models", pdk.model_closure()), ("osdi", pdk.osdi)):
        (work / sub).mkdir(parents=True, exist_ok=True)
        for source in files:
            (work / sub / source.name).write_bytes(source.read_bytes())
    netlists = {"redrawn": NETLIST, "inherited": INHERITED}
    staged = {}
    for core, path in netlists.items():
        for cc in (1.0, *CC_SCALES):
            name = f"{core}_cc{int(round(cc * 100))}.spice"
            text = scale_cc_width(path.read_text(), cc)
            (work / name).write_text(text)
            staged[core, cc] = work / name
    inputs = [{"path": f"osdi/{p.name}", "name": f"osdi/{p.name}"} for p in pdk.osdi]
    decks = []
    for unit in units(campaign):
        netlist = staged[unit["core"], unit["cc"]]
        text, outputs = render(
            unit["bench"], netlist.name, netlist, pdk, mos=unit["mos"], res=unit["res"],
            temp=unit["temp"], vin=unit["vin"], vref=VREF[unit["core"]], esr=unit["esr"])
        (work / f"{unit['id']}.spice").write_text(text)
        decks.append({"id": unit["id"], "deck": f"{unit['id']}.spice", "inputs": inputs,
                      "outputs": outputs, "timeout_s": 600})
    (work / "units.json").write_text(json.dumps(units(campaign), indent=1) + "\n")
    (work / "provenance.json").write_text(json.dumps(
        {"pdk_version": pdk.version, "file_sha256": pdk.file_hashes()}, indent=1) + "\n")
    request = work / "request.json"
    request.write_text(json.dumps(
        {"engine": "ngspice", "models": {"pdk": "ihp-sg13g2"},
         "batch": {"job_timeout_s": 2400}, "decks": decks}, indent=1) + "\n")
    return request


def probe(work: Path) -> None:
    stage("probe", work)
    for unit in units("probe"):
        d = work / "out" / unit["id"]
        d.mkdir(parents=True, exist_ok=True)
        # Run from the staging root; the wrdata files are then moved per unit.
        proc = subprocess.run(["ngspice", "-b", f"{unit['id']}.spice"], cwd=work,
                              capture_output=True, text=True, timeout=600)
        (d / "stdout.log").write_text(proc.stdout + proc.stderr)
        for name in analyses(unit["bench"])[1]:
            if (work / name).is_file():
                (work / name).rename(d / name)
        print(unit["id"], "exit", proc.returncode)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("probe", "grid", "reduce"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--wait", type=int, default=600, help="seconds to wait for fleet capacity")
    ap.add_argument("--out", type=Path, default=HERE / "_build")
    opts = ap.parse_args()
    if opts.command == "probe":
        probe(opts.out.resolve())
    elif opts.command == "grid":
        # Refuse a typo here: units() would take it for the full grid.
        names = opts.args or ["grid"]
        if len(names) != 1 or names[0] not in CAMPAIGNS:
            ap.error(f"grid takes at most one campaign of {', '.join(CAMPAIGNS)}; "
                     f"got {' '.join(names)!r}")
        work = opts.out.resolve()
        request = stage(names[0], work)
        with open(work / "klt-report.json", "w") as report, open(work / "klt-stderr.log", "w") as err:
            code = subprocess.run(
                ["klt", "sim", str(request), "--backend", "batch",
                 "--wait-for-capacity", str(opts.wait), "-o", str(work / "out"), "--format", "json"],
                stdout=report, stderr=err).returncode
        sys.exit(code)
    else:
        import reduce as reducer
        reducer.reduce(Path(opts.args[0]).resolve(), opts.args[1])


if __name__ == "__main__":
    main()
