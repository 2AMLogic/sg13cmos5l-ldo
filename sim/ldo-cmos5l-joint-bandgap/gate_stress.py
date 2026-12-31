"""Gate-terminal stress of the soft-start devices at VIN = 3.63 V, through enable and disable.

    gate_stress.py stage  <work>           # 90 decks and the klt request
    gate_stress.py reduce <work> <record>  # <work>/results -> record/gate_stress.csv

With --hold, both commands use 45 decks that power up with EN low and stay disabled
for 200 ms, so the leakage-defined nodes can drift (record/gate_hold.csv).
With --refoff, they use 135 decks in which the reference supplies switch off apart
from VIN, before or during the EN edge (record/gate_refoff.csv).
With --long, they use the 30 cold and room-temperature corners held for 100 s with a
10 ms maximum timestep, until those nodes have settled (record/gate_long.csv).
"""

import argparse
import bisect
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
REFOFF_US = 3800
#: reference-off sequence -> (start, end) of the reference supplies' fall in us
REF_FALLS = {"early": (3100, 3101), "before": (3607, 3608), "during": (T_OFF_US + 0.5,
                                                                     T_OFF_US + 0.6)}
#: recorded node -> the source that drives it in the deck
SOURCES = {"v(vin)": "Vin", "v(en)": "Ven", "v(bgrail)": "Vbgs", "v(vrefi)": "Vrefi"}
#: mode -> (CSV name, end of trace in us)
MODES = {"stress": ("gate_stress.csv", TSTOP_US), "hold": ("gate_hold.csv", HOLD_US),
         "long": ("gate_long.csv", LONG_US), "refoff": ("gate_refoff.csv", REFOFF_US)}
#: mode -> (printed step, maximum step) of the transient
STEPS = {"stress": "2u", "hold": "100u", "long": "10m", "refoff": "2u"}
STEP_S = {"2u": 2e-6, "100u": 1e-4, "10m": 1e-2}
# Instance suffix -> (bias pin node, reference node) as named in the startup deck.
CORES = {"i": ("v(ibi)", "v(vrefi)"), "j": ("v(ibj)", "v(vrefj)")}
# name -> (gate, drain, source, body), as wired in ldo_erramp_cmos5l.
DEVICES = {
    "Msscharge": ("ibias", "ssx", "vdd", "vdd"),
    "Msscas": ("ssen", "ssc", "ssx", "ssx"),
    "Mssd": ("ssr", "ssr", "ssc", "ssc"),
    "Mssxhold": ("ssen", "ssen", "ssx", "vss"),
    "Mssclamp": ("inn", "vss", "ssr", "ssr"),
    "Mssreset": ("ssen", "ssr", "vss", "vss"),
    "Mssin": ("ssr", "n1", "tail", "tail"),
}
INTERNAL = ("ssr", "ssx", "ssc", "ssen", "tail", "n1")


def units(mode: str = "stress") -> list[dict]:
    # A held-off regulator does not depend on much besides the corner: one ramp is enough.
    if mode == "refoff":
        return [{**u, "id": f"{u['id']}-ref-{name}", "vin": VIN, "fall": name}
                for u in units() if u["ramp"] == 10 for name in REF_FALLS]
    return [{**u, "vin": VIN} for u in run.first_start_units()
            if mode == "stress" or (u["ramp"] == 10 and (mode == "hold" or u["temp"] < 125))]


def deck(unit, pdk, mode: str = "stress") -> str:
    text = run.render(unit, pdk)
    nodes = " ".join(f"{bias} {ref} " + " ".join(f"v(x{c}.xamp.{n})" for n in INTERNAL)
                     for c, (bias, ref) in CORES.items())
    step = STEPS[mode]
    tran = f"tran {step} {MODES[mode][1]}u 0 {step}"
    if mode in ("hold", "long"):
        enable = (r"^Ven EN 0 PWL\(.*\)$", "Ven EN 0 0")
    else:
        enable = (r"^(Ven EN 0 PWL\(.*)\)$", rf"\1 {T_OFF_US}u {VIN:.2f} {T_OFF_US + 1}u 0)")
    swaps = (
        enable,
        (r"^tran 2u \S+ 0 2u$", tran),
        (r"^(wrdata wave\.dat .*)$", rf"\1 {nodes}"),
    )
    if mode == "refoff":
        start, end = REF_FALLS[unit["fall"]]
        rail = (f"Vbgs BGRAIL 0 PWL(0 0 100u 0 {100 + unit['ramp']}u {VIN:.2f} "
                f"{start}u {VIN:.2f} {end}u 0)\nXbg BGRAIL BGOUT 0 sg13cmos5l_bandgap_top")
        swaps += (
            (r"^Xbg VIN BGOUT 0 sg13cmos5l_bandgap_top$", rail),
            (r"^Vrefi VREFI 0 dc 1\.2$", f"Vrefi VREFI 0 PWL(0 1.2 {start}u 1.2 {end}u 0)"),
            (r"^(wrdata wave\.dat .*)$", r"\1 v(bgrail)"),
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
        template = request["decks"][0]
        request["decks"] = [{**template, "id": u["id"], "deck": f"{u['id']}.spice"}
                            for u in units(mode)]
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


def stimuli(deck_text: str) -> dict[str, list[tuple[float, float]]]:
    """recorded node -> (time in s, volts) breakpoints of its source in the deck."""
    scale = {"u": 1e-6, "": 1.0}
    found = {}
    for node, source in SOURCES.items():
        m = re.search(rf"(?m)^{source} \S+ 0 (?:dc )?(?:PWL\((.*)\)|(\S+))$", deck_text)
        if not m:
            continue
        if m[2] is not None:
            found[node] = [(0.0, float(m[2]))]
            continue
        words = m[1].split()
        found[node] = [(float(t.rstrip("u")) * scale["u" if t.endswith("u") else ""], float(v))
                       for t, v in zip(words[::2], words[1::2], strict=True)]
    return found


def check_coverage(data: dict, deck_text: str, mode: str) -> None:
    """Reject a trace that does not cover the whole run and every supply and EN edge."""
    time, step = data["time"], STEP_S[STEPS[mode]]
    if not all(math.isfinite(t) for t in time):
        raise ValueError("nonfinite time")
    if abs(time[0]) > 1e-12 or time[-1] < MODES[mode][1] / 1e6 - 1e-9:
        raise ValueError("trace is short")
    if any(not 0 <= b - a <= 1.01 * step for a, b in zip(time, time[1:])):
        raise ValueError("trace has a gap")
    sources = stimuli(deck_text)
    required = {"v(vin)", "v(en)"} | ({"v(bgrail)", "v(vrefi)"} if mode == "refoff" else set())
    if required - set(sources):
        raise ValueError(f"deck lacks sources for {sorted(required - set(sources))}")
    for node, points in sources.items():
        for t, _ in points:
            k = bisect.bisect_left(time, t - 2e-9)
            if k == len(time) or time[k] > t + 2e-9:
                raise ValueError(f"{node}: no sample at the {t * 1e6:g} us breakpoint")
        times = [t for t, _ in points]
        for t, value in zip(time, data[node], strict=True):
            k = bisect.bisect_right(times, t)
            (t0, v0), (t1, v1) = points[k - 1], points[min(k, len(points) - 1)]
            want = v0 if t1 == t0 else v0 + (v1 - v0) * (t - t0) / (t1 - t0)
            if not abs(value - want) <= 0.02:
                raise ValueError(f"{node}: {value} V at {t * 1e6:g} us, expected {want:g} V")


def campaign(work: Path, record: Path, mode: str = "stress") -> bool:
    rows = []
    name_csv = MODES[mode][0]
    for unit in units(mode):
        data = reduce.wave(work / "results" / unit["id"] / "wave.dat")
        try:
            check_coverage(data, (work / f"{unit['id']}.spice").read_text(), mode)
        except ValueError as error:
            raise ValueError(f"{unit['id']}: {error}") from None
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
    group.add_argument("--refoff", dest="mode", action="store_const", const="refoff",
                       help="reference supplies switched off before or during the EN edge")
    args = parser.parse_args()
    if args.command == "stage":
        args.work.mkdir(parents=True, exist_ok=True)
        stage(args.work.resolve(), args.mode)
    elif args.record is None:
        parser.error("reduce needs a record directory")
    else:
        raise SystemExit(0 if campaign(args.work, args.record, args.mode) else 1)
