"""Gate-terminal stress of the soft-start devices at VIN = 3.63 V, through enable and disable.

    gate_stress.py stage  <work>           # 90 decks and the klt request
    gate_stress.py reduce <work> <record>  # <work>/results -> record/gate_stress.csv

With --hold, both commands use 45 decks that power up with EN low and stay disabled
for 200 ms, so the leakage-defined nodes can drift (record/gate_hold.csv).
With --long, they use the 30 cold and room-temperature corners held for 100 s with a
10 ms maximum timestep, until those nodes have settled (record/gate_long.csv).
"""

import argparse
import json
import math
import re
from pathlib import Path

import reduce
import run

VIN = 3.63
LIMIT = 3.3
T_OFF_US = 3610          # after the latest grading window of the first start
TSTOP_US = 4200
HOLD_US = 200_000
LONG_US = 100_000_000
#: mode -> (CSV name, end of trace in us)
MODES = {"stress": ("gate_stress.csv", TSTOP_US), "hold": ("gate_hold.csv", HOLD_US),
         "long": ("gate_long.csv", LONG_US)}
# Instance suffix -> (bias pin node, reference node) as named in the startup deck.
CORES = {"i": ("v(ibi)", "v(vrefi)"), "j": ("v(ibj)", "v(vrefj)")}
# name -> (gate, drain, source, body), as wired in ldo_erramp_cmos5l.
DEVICES = {
    "Msscharge": ("ibias", "ssx", "vdd", "vdd"),
    "Msscas": ("inn", "ssr", "ssx", "ssx"),
    "Mssclamp": ("inn", "vss", "ssr", "ssr"),
    "Mssreset": ("ssen", "ssr", "vss", "vss"),
    "Mssin": ("ssr", "n1", "tail", "tail"),
}
INTERNAL = ("ssr", "ssx", "ssen", "tail", "n1")


def units(mode: str = "stress") -> list[dict]:
    # A held-off regulator does not depend on much besides the corner: one ramp is enough.
    return [{**u, "vin": VIN} for u in run.first_start_units()
            if mode == "stress" or (u["ramp"] == 10 and (mode == "hold" or u["temp"] < 125))]


def deck(unit, pdk, mode: str = "stress") -> str:
    text = run.render(unit, pdk)
    nodes = " ".join(f"{bias} {ref} " + " ".join(f"v(x{c}.xamp.{n})" for n in INTERNAL)
                     for c, (bias, ref) in CORES.items())
    if mode != "stress":
        enable = (r"^Ven EN 0 PWL\(.*\)$", "Ven EN 0 0")
        step = "100u" if mode == "hold" else "10m"
        tran = f"tran {step} {MODES[mode][1]}u 0 {step}"
    else:
        enable = (r"^(Ven EN 0 PWL\(.*)\)$", rf"\1 {T_OFF_US}u {VIN:.2f} {T_OFF_US + 1}u 0)")
        tran = f"tran 2u {TSTOP_US}u 0 2u"
    swaps = (
        enable,
        (r"^tran 2u \S+ 0 2u$", tran),
        (r"^(wrdata wave\.dat .*)$", rf"\1 {nodes}"),
    )
    for pattern, repl in swaps:
        text, n = re.subn(pattern, repl, text, flags=re.M)
        if n != 1:
            raise SystemExit(f"{unit['id']}: deck line not found: {pattern}")
    # The default gmin (1e-12 S) adds current to leakage-biased nodes and hides
    # gate stress. Tolerances stay at their defaults.
    text, n = re.subn(r"(?m)^\.control$", ".options gmin=1e-18\n.control", text)
    if n != 1:
        raise SystemExit(f"{unit['id']}: deck has no .control block")
    return text


def stage(work: Path, mode: str = "stress") -> None:
    run.stage(work, first_start=True)
    pdk = run.pdk_mod.find_pdk(run.SIM)
    for unit in units(mode):
        (work / f"{unit['id']}.spice").write_text(deck(unit, pdk, mode))
    if mode != "stress":
        path = work / "startup0.request.json"
        request = json.loads(path.read_text())
        keep = {u["id"] for u in units(mode)}
        request["decks"] = [d for d in request["decks"] if d["id"] in keep]
        path.write_text(json.dumps(request, indent=1) + "\n")


def stresses(data: dict, core: str) -> dict[str, float]:
    """device -> largest |V(gate) - V(drain|source|body)| over the whole trace."""
    bias, ref = CORES[core]
    if not all(math.isfinite(x) for column in data.values() for x in column):
        raise ValueError("nonfinite sample")
    zero = [0.0] * len(data["time"])
    node = {"vdd": data["v(vin)"], "vss": zero, "ibias": data[bias], "inn": data[ref],
            **{n: data[f"v(x{core}.xamp.{n})"] for n in INTERNAL}}
    return {name: max(abs(a - b) for x in others for a, b in zip(node[gate], node[x], strict=True))
            for name, (gate, *others) in DEVICES.items()}


def campaign(work: Path, record: Path, mode: str = "stress") -> bool:
    rows = []
    name_csv, end_us = MODES[mode]
    for unit in units(mode):
        data = reduce.wave(work / "results" / unit["id"] / "wave.dat")
        if data["time"][-1] < end_us / 1e6 - 1e-9 or abs(max(data["v(vin)"]) - VIN) > 1e-4:
            raise ValueError(f"{unit['id']}: trace is short or not at {VIN} V")
        for core, label in (("i", "ideal"), ("j", "bandgap")):
            worst = stresses(data, core)
            rows.append({"case": unit["id"], "reference": label, **worst,
                         "verdict": "PASS" if max(worst.values()) <= LIMIT else "FAIL"})
    record.mkdir(parents=True, exist_ok=True)
    reduce.write_csv(record / name_csv, rows, digits=5)
    for name in DEVICES:
        worst = max(rows, key=lambda r: r[name])
        print(f"{name}: {worst[name]:.4f} V at {worst['case']} ({worst['reference']} reference)")
    passed = sum(r["verdict"] == "PASS" for r in rows)
    print(f"{passed}/{len(rows)} traces within {LIMIT} V")
    return passed == len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("stage", "reduce"))
    parser.add_argument("work", type=Path)
    parser.add_argument("record", type=Path, nargs="?")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--hold", dest="mode", action="store_const", const="hold",
                       default="stress", help="200 ms disabled hold")
    group.add_argument("--long", dest="mode", action="store_const", const="long",
                       help="100 s disabled hold, cold and room temperature")
    args = parser.parse_args()
    if args.command == "stage":
        args.work.mkdir(parents=True, exist_ok=True)
        stage(args.work.resolve(), args.mode)
    elif args.record is None:
        parser.error("reduce needs a record directory")
    else:
        raise SystemExit(0 if campaign(args.work, args.record, args.mode) else 1)
