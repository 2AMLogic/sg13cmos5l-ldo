"""Gate-terminal stress of the soft-start devices at VIN = 3.63 V, through enable and disable.

    gate_stress.py stage  <work>           # 90 decks and the klt request
    gate_stress.py reduce <work> <record>  # <work>/results -> record/gate_stress.csv

With --hold, both commands use 45 decks that power up with EN low and stay disabled
for 200 ms, so the leakage-defined nodes can drift (record/gate_hold.csv).
With --refoff, they use 135 decks in which the reference supplies switch off apart
from VIN, before or during the EN edge (record/gate_refoff.csv).
With --long, they use the 30 cold and room-temperature corners held for 100 s with a
10 ms maximum timestep, until those nodes have settled (record/gate_long.csv).
With --line, 45 corners start in regulation and step VIN and EN from 2.97 to
3.63 V in 5 ns at 2 us (record/gate_line.csv).
"""

import argparse
import bisect
import json
import math
import re
from pathlib import Path

import receipts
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
         "long": ("gate_long.csv", LONG_US), "refoff": ("gate_refoff.csv", REFOFF_US),
         "line": ("gate_line.csv", 2.3)}
#: mode -> (printed step, maximum step) of the transient
STEPS = {"stress": "2u", "hold": "100u", "long": "10m", "refoff": "2u", "line": "0.25n"}
STEP_S = {"2u": 2e-6, "100u": 1e-4, "10m": 1e-2, "0.25n": 0.25e-9}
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
    if mode == "line":
        return [{**u, "id": f"line-{u['mos'][4:]}-{u['pnp']}-{u['temp']}c-5ns"}
                for u in units("hold")]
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
    if mode == "line":
        enable = (r"^Ven EN 0 PWL\(.*\)$", "Ven EN VIN 0")
    elif mode in ("hold", "long"):
        enable = (r"^Ven EN 0 PWL\(.*\)$", "Ven EN 0 0")
    else:
        enable = (r"^(Ven EN 0 PWL\(.*)\)$", rf"\1 {T_OFF_US}u {VIN:.2f} {T_OFF_US + 1}u 0)")
    swaps = (
        enable,
        (r"^tran 2u \S+ 0 2u$", tran),
        (r"^(wrdata wave\.dat .*)$", rf"\1 {nodes}"),
    )
    options = ".options gmin=1e-18"
    if mode == "line":
        options += " method=trap reltol=1e-5"
        swaps += (
            (r"^\* Order .*", "* Regulated at 2.97 V with EN tied to VIN; 5 ns line rise."),
            (r"^Vin VIN 0 PWL\(.*\)$", "Vin VIN 0 PWL(0 2.97 2u 2.97 2.005u 3.63 2.3u 3.63)"),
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
    # gate stress.
    text, n = re.subn(r"(?m)^\.control$", options + "\n.control", text)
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


def gear_retry_deck(text: str) -> str:
    """The only allowed change to the nominal transient deck for a solver retry."""
    if "method=trap" in text:
        return text.replace("method=trap", "method=gear")
    return text.replace(".options gmin=1e-18", ".options gmin=1e-18 method=gear")


def stage_retry(work: Path, uid: str, mode: str) -> None:
    """Stage a one-unit KLT request next to the original, keeping both decks."""
    request = json.loads((work / "startup0.request.json").read_text())
    unit = next((u for u in units(mode) if u["id"] == uid), None)
    item = next((d for d in request["decks"] if d["id"] == uid), None)
    if unit is None or item is None:
        raise ValueError(f"{uid}: no such case in this campaign")
    original = deck(unit, run.pdk_mod.find_pdk(run.SIM), mode)
    if (work / item["deck"]).read_text() != original:
        raise ValueError(f"{uid}: staged deck differs from the requested mode")
    name = f"{uid}.gear.spice"
    (work / name).write_text(gear_retry_deck(original))
    request["decks"] = [{**item, "deck": name}]
    (work / f"{uid}.gear.request.json").write_text(json.dumps(request, indent=1) + "\n")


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
    if re.search(r"(?m)^Ven EN VIN 0$", deck_text):
        found["v(en)"] = found["v(vin)"]
    return found


def check_coverage(data: dict, deck_text: str, mode: str) -> None:
    """Reject a trace that does not cover the whole run and every supply and EN edge."""
    time, step = data["time"], STEP_S[STEPS[mode]]
    if not all(math.isfinite(t) for t in time):
        raise ValueError("nonfinite time")
    # wrdata rounds times on long holds. On a ns edge require the full
    # interval to within the time resolution of the transient.
    tol = min(2e-9, step / 2)
    if not time or time[0] != 0 or time[-1] < MODES[mode][1] / 1e6 - tol:
        raise ValueError("trace is short")
    if any(not 0 <= b - a <= 1.01 * step for a, b in zip(time, time[1:])):
        raise ValueError("trace has a gap")
    if mode == "line":
        # A line transient starts from the enabled DC operating point.
        for suffix, (_, ref) in CORES.items():
            target = data[ref][0] * reduce.RATIO
            if not (target > 0 and abs(data[f"v(vout{suffix})"][0] - target) <= reduce.BAND * target):
                raise ValueError(f"core {suffix} is outside regulation before the line step")
    sources = stimuli(deck_text)
    required = {"v(vin)", "v(en)"} | ({"v(bgrail)", "v(vrefi)"} if mode == "refoff" else set())
    if required - set(sources):
        raise ValueError(f"deck lacks sources for {sorted(required - set(sources))}")
    for node, points in sources.items():
        for t, _ in points:
            k = bisect.bisect_left(time, t - tol)
            if k == len(time) or time[k] > t + tol:
                raise ValueError(f"{node}: no sample at the {t * 1e6:g} us breakpoint")
        times = [t for t, _ in points]
        for t, value in zip(time, data[node], strict=True):
            k = bisect.bisect_right(times, t)
            (t0, v0), (t1, v1) = points[k - 1], points[min(k, len(points) - 1)]
            want = v0 if t1 == t0 else v0 + (v1 - v0) * (t - t0) / (t1 - t0)
            if not abs(value - want) <= 0.02:
                raise ValueError(f"{node}: {value} V at {t * 1e6:g} us, expected {want:g} V")


def campaign(work: Path, record: Path, mode: str = "stress") -> bool:
    inputs = receipts.CampaignInputs(work)
    rows = []
    retry_decks = {}
    name_csv = MODES[mode][0]
    for unit in units(mode):
        uid = unit["id"]
        nominal = deck(unit, inputs.pdk, mode)
        gear = f"{uid}.gear.spice"
        result = inputs.verify(uid, "wave.dat", {f"{uid}.spice": nominal, gear: gear_retry_deck(nominal)})
        if result.deck_name == gear:
            retry_decks[gear] = result.deck_text
        data = reduce.wave(result.data)
        try:
            check_coverage(data, result.deck_text, mode)
        except ValueError as error:
            raise ValueError(f"{unit['id']}: {error}") from None
        for core, label in (("i", "ideal"), ("j", "bandgap")):
            worst = stresses(data, core)
            rows.append({"case": uid, "reference": label, **worst, "deck": result.deck_name,
                         "deck_sha256": result.deck_sha256, "wave_sha256": result.output_sha256,
                         "verdict": "PASS" if max(worst.values()) <= LIMIT else "FAIL"})
    record.mkdir(parents=True, exist_ok=True)
    if retry_decks:
        # Some modes share case IDs. Keep each effective retry with its own sweep.
        target = record / f"{Path(name_csv).stem}-retries"
        target.mkdir(exist_ok=True)
        for name, text in retry_decks.items():
            (target / name).write_text(text)
    reduce.write_csv(record / name_csv, rows, digits=8)
    for name in DEVICES:
        worst = max(rows, key=lambda r: r[name])
        print(f"{name}: {worst[name]:.4f} V at {worst['case']} ({worst['reference']} reference)")
    passed = sum(r["verdict"] == "PASS" for r in rows)
    print(f"{passed}/{len(rows)} traces within {LIMIT} V")
    return passed == len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("stage", "reduce", "retry-gear"))
    parser.add_argument("work", type=Path)
    parser.add_argument("target", nargs="?", help="record directory for reduce, case ID for retry-gear")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--hold", dest="mode", action="store_const", const="hold",
                       default="stress", help="200 ms disabled hold")
    group.add_argument("--long", dest="mode", action="store_const", const="long",
                       help="100 s disabled hold, cold and room temperature")
    group.add_argument("--line", dest="mode", action="store_const", const="line",
                       help="5 ns input-voltage rise while enabled")
    group.add_argument("--refoff", dest="mode", action="store_const", const="refoff",
                       help="reference supplies switched off before or during the EN edge")
    args = parser.parse_args()
    if args.command == "stage":
        args.work.mkdir(parents=True, exist_ok=True)
        stage(args.work.resolve(), args.mode)
    elif args.target is None:
        parser.error("reduce needs a record directory and retry-gear needs a case ID")
    elif args.command == "retry-gear":
        stage_retry(args.work, args.target, args.mode)
    else:
        raise SystemExit(0 if campaign(args.work, Path(args.target), args.mode) else 1)
