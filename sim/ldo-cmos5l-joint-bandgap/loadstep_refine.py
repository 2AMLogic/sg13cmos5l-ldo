"""Matched load-release sensitivity on the two cores in PR #34."""

import argparse
import subprocess
from pathlib import Path

import receipts
import reduce
import run

# Union of falling-edge peak or recovery misses on either core at 100 ns.
CORNERS = {("tt", "typ", -40), ("fs", "typ", -40), ("ff", "wcs", 27),
           *((mos, "wcs", -40) for mos in run.MOS)}
STEPS_NS = (100, 50, 25, 12.5, 6.25, 3.125)
CONTROL_SHA256 = "bf981c8912c7013a6346e969a24e43371d8d0265bb8b6441cca691e9794bb5d3"


def control_core() -> str:
    archive = run.HERE / "records/20270101-settled-clamp/clamp-only-raw.tar.zst"
    data = subprocess.check_output(["tar", "--zstd", "-xOf", archive, "ldo.spice"])
    if receipts.digest(data) != CONTROL_SHA256:
        raise ValueError("wrong clamp-only control")
    return data.decode()


def units() -> list[dict]:
    cases = []
    for u in run.units():
        if u["bench"] != "loadstep" or u["cout"] != "0.33u" or u["esr"] != 0:
            continue
        corner = (u["mos"][4:], u["pnp"], u["temp"])
        if corner not in CORNERS:
            continue
        # 206.25 ns is about 1/8 of the high-load period at sf/wcs. Sample
        # more densely in the two corners with reported refined peak misses.
        phases = range(1, 8) if corner in {("sf", "wcs", -40), ("ff", "wcs", -40)} else (2, 5, 7)
        settings = [(step, run.RELEASE_US) for step in STEPS_NS]
        settings.extend((6.25, run.RELEASE_US + i * 0.20625) for i in phases)
        for step, release in settings:
            uid = u["id"] if step == 100 else f"{u['id']}-t{step}n-r{release}u"
            cases.append({**u, "id": uid, "step_ns": step, "release_us": release})
    return cases


def stage(work: Path) -> None:
    cases = units()
    for name, core in (("control", control_core()), ("integrated", None)):
        directory = work / name
        directory.mkdir(parents=True)
        run.stage_units(directory, cases, ldo=core)


def misses(control, integrated, limit):
    """Name the circuits missing a limit at this exact setting."""
    # Subtracting two wrdata samples can put an exact boundary a few
    # floating-point ulps above the limit. Keep finer precision than wrdata.
    control_miss = control is None or round(control, 9) > limit
    integrated_miss = integrated is None or round(integrated, 9) > limit
    if control_miss and integrated_miss:
        return "both"
    if control_miss:
        return "control"
    return "integrated" if integrated_miss else "neither"


def compare(unit, control, integrated):
    for ref, label in (("ideal", "ideal"), ("joint", "bandgap")):
        row = {"case": unit["id"], **reduce.base(unit), "step_ns": unit["step_ns"],
               "release_us": unit["release_us"], "reference": label}
        for name, result in (("control", control), ("integrated", integrated)):
            row[f"{name}_high_pp_mv"] = result[f"up_{ref}_tail_pp_mv"]
            row[f"{name}_peak_mv"] = abs(result[f"down_{ref}_peak_dev_mv"])
            row[f"{name}_recover_us"] = result[f"down_{ref}_recover_us"]
        row["peak_miss"] = misses(row["control_peak_mv"], row["integrated_peak_mv"],
                                  reduce.TR_PEAK_MAX * 1e3)
        row["recovery_miss"] = misses(row["control_recover_us"], row["integrated_recover_us"],
                                      reduce.TR_TIME_MAX * 1e6)
        yield row


def campaign(work: Path, record: Path) -> None:
    control = receipts.CampaignInputs(work / "control", ldo=control_core())
    integrated = receipts.CampaignInputs(work / "integrated")
    if control.osdi != integrated.osdi:
        raise ValueError("control and integrated OSDI binaries differ")
    rows = []
    for unit in units():
        uid = unit["id"]
        expected = {f"{uid}.spice": run.render(unit, integrated.pdk)}
        pair = []
        for inputs in (control, integrated):
            result = inputs.verify(uid, "wave.dat", expected, version="47")
            pair.append(next(reduce.loadstep_rows(unit, result.data)))
        rows.extend(compare(unit, *pair))
    record.mkdir(parents=True, exist_ok=True)
    reduce.write_csv(record / "matched.csv", rows, digits=10)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("stage", "reduce"))
    parser.add_argument("work", type=Path)
    parser.add_argument("record", type=Path, nargs="?")
    args = parser.parse_args()
    if args.command == "stage":
        stage(args.work)
    elif args.record is None:
        parser.error("reduce needs a record directory")
    else:
        campaign(args.work, args.record)
