#!/usr/bin/env python3
"""Compare the regulator-only PSRR on both sides of the gate-clamp change.

    psrr_compare.py stage <work>
    (cd <work> && klt sim request.json --backend local -o out --format json > report.json)
    psrr_compare.py compare <work>

45 MOS/resistor/temperature corners x 3 VIN x 2 ESR x 3 loads x 3 capacitors.
"""
import argparse
import json
import math
import shutil
import sys
from itertools import product
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM / "ldo-cmos5l-pvt-sweep"))
import run  # noqa: E402
from harness import pdk as pdk_mod  # noqa: E402

CORES = {"old": Path(__file__).with_name("pre_clamp_core.spice"), "new": run.NETLIST}
FREQUENCIES = (1000, 100000)


def corners():
    for mos, res, temp, vin, esr in product(run.MOS, run.RES, run.TEMPS, run.VINS, run.ESRS):
        suffix = f"{mos}-{res}-{temp}c-{round(vin * 100)}-e{round(esr * 1000)}"
        yield suffix, dict(mos=mos, res=res, temp=temp, vin=vin, esr=esr)


def stage(work):
    work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        raise ValueError(f"{work} is not empty")
    pdk = pdk_mod.find_pdk(SIM)
    for sub, files in (("models", pdk.model_closure()), ("osdi", pdk.osdi)):
        (work / sub).mkdir()
        for path in files:
            shutil.copyfile(path, work / sub / path.name)
    inputs = [{"path": f"osdi/{p.name}", "name": f"osdi/{p.name}"} for p in pdk.osdi]
    decks = []
    for core, netlist in CORES.items():
        name = f"{core}.spice"
        shutil.copyfile(netlist, work / name)
        for suffix, point in corners():
            uid = f"{core}-{suffix}"
            text, outputs = run.render("psrr", name, netlist, pdk, vref=1.2, **point)
            deck = f"{uid}.spice"
            (work / deck).write_text(text)
            decks.append(dict(id=uid, deck=deck, inputs=inputs, outputs=outputs, timeout_s=600))
    (work / "request.json").write_text(json.dumps({
        "engine": "ngspice", "models": {"pdk": "ihp-sg13g2"}, "batch": {"job_timeout_s": 2400},
        "options": {"max_workers": 8}, "decks": decks,
    }))


def readings(path):
    """The AC decade grid samples both specified frequencies directly."""
    values = {}
    for line in path.read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        try:
            hz, db = map(float, fields)
        except ValueError as exc:
            raise ValueError(f"{path}: malformed AC sample") from exc
        if not math.isfinite(hz) or not math.isfinite(db):
            raise ValueError(f"{path}: non-finite AC sample")
        for target in FREQUENCIES:
            if math.isclose(hz, target, rel_tol=1e-8):
                if target in values:
                    raise ValueError(f"{path}: duplicate sample at {target} Hz")
                values[target] = db
    for target in FREQUENCIES:
        if target not in values:
            raise ValueError(f"{path}: missing sample at {target} Hz")
    return tuple(values[target] for target in FREQUENCIES)


def check_units(units, expected):
    seen = set()
    for unit in units:
        uid = unit["id"]
        if uid not in expected or uid in seen:
            raise ValueError(f"unexpected or duplicate deck {uid}")
        if (unit.get("exit_code") != 0 or unit.get("timed_out") or unit.get("missing_outputs")
                or unit.get("status", "pass") != "pass"):
            raise ValueError(f"{uid}: deck failed or has missing outputs")
        seen.add(uid)
    if seen != expected:
        raise ValueError("missing decks: " + ", ".join(sorted(expected - seen)))


def compare(work):
    expected = {f"{core}-{suffix}" for suffix, _ in corners() for core in CORES}
    check_units(json.loads((work / "report.json").read_text())["units"], expected)
    samples = {}
    for suffix, _ in corners():
        for n, m in product(range(len(run.LOADS)), range(len(run.COUTS))):
            filename = f"psrr_l{n}_c{m}.dat"
            samples[suffix, n, m] = [readings(work / "out" / f"{core}-{suffix}" / filename)
                                     for core in ("old", "new")]
    print("| Load | Frequency | Old min (dB) | New min (dB) | Old misses | New misses | Delta (dB) | Pairs |")
    print("|---|---|---|---|---|---|---|---|")
    for n, load in enumerate(run.LOADS):
        group = [pair for (_, index, _), pair in samples.items() if index == n]
        for i, (hz, limit) in enumerate(zip(FREQUENCIES, (50, 20))):
            old, new = zip(*((a[i], b[i]) for a, b in group))
            delta = [b - a for a, b in zip(old, new)]
            print(f"| {load * 1e3:g} mA | {hz // 1000} kHz | {min(old):.2f} | {min(new):.2f} | "
                  f"{sum(x <= limit for x in old)} | {sum(x <= limit for x in new)} | "
                  f"{min(delta):+.2f} .. {max(delta):+.2f} | {len(group)} |")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("stage", "compare"))
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    try:
        (stage if args.command == "stage" else compare)(args.work.resolve())
    except (KeyError, ValueError, OSError) as error:
        sys.exit(f"PSRR {args.command} incomplete: {error}")
