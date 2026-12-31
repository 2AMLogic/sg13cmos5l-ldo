"""Gate-terminal stress of the soft-start devices at VIN = 3.63 V, through enable and disable.

    gate_stress.py stage  <work>           # 90 decks and the klt request
    gate_stress.py reduce <work> <record>  # <work>/results -> record/gate_stress.csv
"""

import argparse
import json
import re
from pathlib import Path

import reduce
import run

VIN = 3.63
LIMIT = 3.3
T_OFF_US = 3610          # after the latest grading window of the first start
TSTOP_US = 4200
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


def units() -> list[dict]:
    return [{**u, "vin": VIN} for u in run.first_start_units()]


def deck(unit, pdk) -> str:
    text = run.render(unit, pdk)
    nodes = " ".join(f"{bias} {ref} " + " ".join(f"v(x{c}.xamp.{n})" for n in INTERNAL)
                     for c, (bias, ref) in CORES.items())
    swaps = (
        (r"^(Ven EN 0 PWL\(.*)\)$", rf"\1 {T_OFF_US}u {VIN:.2f} {T_OFF_US + 1}u 0)"),
        (r"^tran 2u \S+ 0 2u$", f"tran 2u {TSTOP_US}u 0 2u"),
        (r"^(wrdata wave\.dat .*)$", rf"\1 {nodes}"),
    )
    for pattern, repl in swaps:
        text, n = re.subn(pattern, repl, text, flags=re.M)
        if n != 1:
            raise SystemExit(f"{unit['id']}: deck line not found: {pattern}")
    return text


def stage(work: Path) -> None:
    run.stage(work, first_start=True)
    pdk = run.pdk_mod.find_pdk(run.SIM)
    for unit in units():
        (work / f"{unit['id']}.spice").write_text(deck(unit, pdk))


def stresses(data: dict, core: str) -> dict[str, float]:
    """device -> largest |V(gate) - V(drain|source|body)| over the whole trace."""
    bias, ref = CORES[core]
    zero = [0.0] * len(data["time"])
    node = {"vdd": data["v(vin)"], "vss": zero, "ibias": data[bias], "inn": data[ref],
            **{n: data[f"v(x{core}.xamp.{n})"] for n in INTERNAL}}
    return {name: max(abs(a - b) for x in others for a, b in zip(node[gate], node[x], strict=True))
            for name, (gate, *others) in DEVICES.items()}


def campaign(work: Path, record: Path) -> bool:
    rows = []
    for unit in units():
        data = reduce.wave(work / "results" / unit["id"] / "wave.dat")
        if data["time"][-1] < TSTOP_US / 1e6 - 1e-9 or abs(max(data["v(vin)"]) - VIN) > 1e-4:
            raise ValueError(f"{unit['id']}: trace is short or not at {VIN} V")
        for core, label in (("i", "ideal"), ("j", "bandgap")):
            worst = stresses(data, core)
            rows.append({"case": unit["id"], "reference": label, **worst,
                         "verdict": "PASS" if max(worst.values()) <= LIMIT else "FAIL"})
    record.mkdir(parents=True, exist_ok=True)
    reduce.write_csv(record / "gate_stress.csv", rows, digits=5)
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
    args = parser.parse_args()
    if args.command == "stage":
        args.work.mkdir(parents=True, exist_ok=True)
        stage(args.work.resolve())
    elif args.record is None:
        parser.error("reduce needs a record directory")
    else:
        raise SystemExit(0 if campaign(args.work, args.record) else 1)
