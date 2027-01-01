"""Settled disabled state at VIN = 3.63 V with transistor and resistor mismatch.

    gate_settled.py stage  <work>           # 45 decks and the klt request
    gate_settled.py reduce <work> <record>  # <work>/results -> record/gate_settled.csv

Each draw is a DC operating point with EN low, which is the limit of a disabled hold
of any length, including at cold where a transient is still drifting after 200 ms.
The first row of each deck has mismatch off. Devices and limit are gate_stress.py's.
"""

import argparse
import json
import math
import re
from pathlib import Path

import gate_stress
import receipts
import reduce
import run

DRAWS = 500
SEED = 20261231
#: A netlist card, because `reset` restores the defaults of a `.control` `option`.
#: abstol below 1e-15 made some mismatch solves fail.
SOLVER = ".options reltol=1e-5 abstol=1e-15 gmin=1e-18 itl1=500"
NODES = ("vin", "ibi", "vrefi", "xi.xamp.ssr", "xi.xamp.ssx", "xi.xamp.ssc", "xi.xamp.ssen", "xi.xamp.tail",
         "xi.xamp.n1", "ibj", "vrefj", "xj.xamp.ssr", "xj.xamp.ssx", "xj.xamp.ssc", "xj.xamp.ssen",
         "xj.xamp.tail", "xj.xamp.n1")
SOURCES = """Vin VIN 0 dc 3.63
Ven EN 0 0
Xbg VIN VREFJ 0 sg13cmos5l_bandgap_top
Xj VIN VOUTJ 0 VREFJ IBJ EN ldo_core_cmos5l
Bibj IBJ 0 I = 2u*max(0, min(1, v(ibj)/0.2))
Cj VOUTJ 0 1u
Vrefi VREFI 0 dc 1.2
Xi VIN VOUTI 0 VREFI IBI EN ldo_core_cmos5l
Bibi IBI 0 I = 2u*max(0, min(1, v(ibi)/0.2))
Ci VOUTI 0 1u

"""


def units() -> list[dict]:
    corners = gate_stress.units("hold")
    return [{**u, "id": f"settled-{u['mos'][4:]}-{u['pnp']}-{u['temp']}c", "seed": SEED + k}
            for k, u in enumerate(corners)]


def deck(unit, pdk, mm: bool) -> str:
    """One deck with mismatch off (the reference row) or on (the draws)."""
    text = run.render({**unit, "bench": "startup", "mm": 1}, pdk)
    if mm:
        unit = {**unit, "mos": f"{unit['mos']}_mismatch", "res": f"{unit['res']}_mismatch"}
    lets = "".join(f"  let p{i} = v({n})\n  set p{i} = $&p{i}\n" for i, n in enumerate(NODES))
    # A failed solve must not leave the previous draw's values behind.
    unsets = "".join(f"  unset p{i}\n" for i in range(len(NODES)))
    values = " ".join(f"$p{i}" for i in range(len(NODES)))
    control = (SOLVER + "\n.control\nset num_threads=1\nset numdgt=7\n"
               + "".join(f"pre_osdi osdi/{p.name}\n" for p in pdk.osdi)
               + f"setseed {unit['seed']}\nlet n = 0\nwhile n < {DRAWS if mm else 1}\n"
               + "  reset\n" + unsets
               # A transient operating-point fallback can end long before the disabled
               # circuit settles. Keep Newton, gmin and source stepping for DC.
               + "  optran 1 1 1 0 0 0\n  op\n" + lets
               + f"  if $?p{len(NODES) - 1} = 0\n    quit 1\n  end\n"
               + f"  echo {int(mm)} {values} >> {'draws' if mm else 'nominal'}.txt\n"
               + "  destroy all\n  let const.n = const.n + 1\nend\n"
               + "option\n.endc\n.end\n")
    head, n = re.subn(r"(?ms)^\* Order.*\Z", lambda _: SOURCES + control, text)
    swaps = ((r'^(\.lib "models/cornerMOShv\.lib") \S+$', rf"\1 {unit['mos']}"),
             (r'^(\.lib "models/cornerRES\.lib") \S+$', rf"\1 {unit['res']}"))
    for pattern, repl in swaps:
        head, m = re.subn(pattern, repl, head, flags=re.M)
        n += m
    if n != 3:
        raise SystemExit(f"{unit['id']}: deck lines not found")
    if mm:
        head, m = re.subn(r'bandgap_wrapped\.spice"', 'bandgap_mm1.spice"', head)
        if m != 1:
            raise SystemExit(f"{unit['id']}: bandgap include not found")
    return head


def stage(work: Path) -> None:
    run.stage(work, first_start=True)
    pdk = run.pdk_mod.find_pdk(run.SIM)
    path = work / "startup0.request.json"
    request = json.loads(path.read_text())
    inputs = request["decks"][0]["inputs"]
    request["decks"] = []
    for unit in units():
        for mm in (False, True):
            uid = f"{unit['id']}-{'mm' if mm else 'nom'}"
            (work / f"{uid}.spice").write_text(deck(unit, pdk, mm))
            request["decks"].append({"id": uid, "deck": f"{uid}.spice", "inputs": inputs,
                                     "timeout_s": 900,
                                     "outputs": ["draws.txt" if mm else "nominal.txt"]})
    path.write_text(json.dumps(request, indent=1) + "\n")


def stresses(values: list[float], core: str) -> dict[str, float]:
    node = dict(zip(NODES, values, strict=True))
    data = {"time": [0.0], "v(vin)": [node.pop("vin")]}
    data.update({f"v({n})": [v] for n, v in node.items()})
    return gate_stress.stresses(data, core)


def read_draws(path: Path, count: int, *, data: bytes | None = None) -> list[list[float]]:
    """One row per successful solve. A failed solve writes only the flag, and is rejected."""
    text = path.read_text() if data is None else data.decode()
    rows = [line.split()[1:] for line in text.splitlines()]
    failed = sum(len(r) != len(NODES) for r in rows)
    if len(rows) != count or failed:
        raise ValueError(f"{path}: expected {count} solves, got {len(rows)} with {failed} failed")
    draws = [[float(x) for x in r] for r in rows]
    if not all(math.isfinite(x) for d in draws for x in d):
        raise ValueError(f"{path}: nonfinite value")
    if any(abs(d[0] - gate_stress.VIN) > 1e-4 for d in draws):
        raise ValueError(f"{path}: not at {gate_stress.VIN} V")
    return draws


def summarize(draws, core, mismatch, path):
    per_draw = [stresses(d, core) for d in draws]
    worst = {dev: max(s[dev] for s in per_draw) for dev in gate_stress.DEVICES}
    charge = [s["Msscharge"] for s in per_draw]
    if mismatch and min(charge) == max(charge):
        raise ValueError(f"{path}: zero spread for core {core}, mismatch is not active")
    mean = sum(charge) / len(draws)
    sigma = (sum((v - mean) ** 2 for v in charge) / max(1, len(draws) - 1)) ** 0.5
    ssx = NODES.index(f"x{core}.xamp.ssx")
    passed = sum(max(s.values()) <= gate_stress.LIMIT for s in per_draw)
    return {"ssx_min": min(d[ssx] for d in draws), "Msscharge_mean": mean,
            "Msscharge_sigma": sigma, **worst,
            "verdict": "PASS" if passed == len(draws) else "FAIL"}, passed


def campaign(work: Path, record: Path) -> bool:
    inputs = receipts.CampaignInputs(work)
    rows, passed, total = [], 0, 0
    for unit in units():
        for suffix, name, count in (("nom", "nominal", 1), ("mm", "draws", DRAWS)):
            uid = f"{unit['id']}-{suffix}"
            mm = suffix == "mm"
            result = inputs.verify(uid, f"{name}.txt", {f"{uid}.spice": deck(unit, inputs.pdk, mm)},
                                   bandgap="bandgap_mm1.spice" if mm else "bandgap_wrapped.spice")
            path = work / "results" / uid / f"{name}.txt"
            draws = read_draws(path, count, data=result.data)
            for core, label in (("i", "ideal"), ("j", "bandgap")):
                summary, n_pass = summarize(draws, core, mm, path)
                if mm:
                    total += count
                    passed += n_pass
                rows.append({"case": unit["id"], "reference": label, "mismatch": mm,
                             "draws": count, **summary, "deck_sha256": result.deck_sha256,
                             "output_sha256": result.output_sha256})
    record.mkdir(parents=True, exist_ok=True)
    reduce.write_csv(record / "gate_settled.csv", rows, digits=6)
    for dev in gate_stress.DEVICES:
        worst = max(rows, key=lambda r: r[dev])
        print(f"{dev}: {worst[dev]:.4f} V at {worst['case']} ({worst['reference']} reference)")
    print(f"{passed}/{total} mismatch draws within {gate_stress.LIMIT} V")
    return passed == total and all(r["verdict"] == "PASS" for r in rows)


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
