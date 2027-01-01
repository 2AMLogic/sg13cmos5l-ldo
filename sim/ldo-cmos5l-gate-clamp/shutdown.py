"""Row 11. Run the disabled schematic locally, then replay the three highest currents."""

import argparse
import csv
import gzip
import json
import math
import platform
import shutil
import sys
import tempfile
from collections import defaultdict
from dataclasses import replace
from itertools import pairwise, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
sys.path.insert(0, str(SIM))

from harness import corners, pdk, report, runner, testbench, toolchain

NETLIST = SIM.parent / "design/sg13cmos5l/netlist/ldo_core_cmos5l.spice"
GRID = corners.build_grid(
    [
        corners.Corner(f"{m}_{r}", (f"mos_{m}", f"res_{r}", "cap_typ"))
        for m, r in product(("tt", "ff", "ss", "fs", "sf"), ("typ", "bcs", "wcs"))
    ],
    [-40, 27, 125],
    [2.97, 3.30, 3.63],
)

LIMIT, BIAS = 3e-6, 2e-6
STEP, STOP, HOLD = 1e-3, 4.0, 0.5
I_TOL, V_TOL = 1e-9, 100e-6
OPTIONS = "reltol=1e-5 abstol=1e-14 vntol=1e-8"
HOT_OPTIONS = "reltol=1e-6 abstol=1e-17 vntol=1e-9"

# EN is wired to VSS. Only this unmodified copy determines the verdict.
FIXTURE = """\
Vin VIN 0 {vdd_val}
Vref VREF 0 1.200
Ib IBIAS 0 2u
Cout VOUT 0 1u
Xd VIN VOUT 0 VREF IBIAS 0 ldo_core_cmos5l
"""
# Independent supply and sink. Split VIN upstream of the source AND well
# connections. Vr feeds XMen, XMbdis and Xamp, including the bias current.
PROBES = """\
Vs SUPPLY 0 {vdd_val}
Vp SUPPLY PASS 0
Vc SUPPLY CLAMP 0
Vr SUPPLY REST 0
Is B 0 2u
Xp REST O 0 VREF B 0 PASS CLAMP probed
"""
MEASURE = {
    "i_vin_a": "-i(vin)",
    "vout_v": "v(vout)",
    "pass_a": "i(vp)",
    "clamp_a": "i(vc)",
    "rest_a": "i(vr)",
    "probe_vout_v": "v(o)",
    "probe_vin_a": "-i(vs)",
}


def probed_copy(core):
    """Expose two additional pins on a test-only copy of the top subcircuit."""
    top, end, _ = core.partition(".ends")
    if not end:
        raise ValueError("missing end of core subcircuit")
    for old, new in (
        (
            ".subckt ldo_core_cmos5l VIN VOUT VSS VREF IBIAS EN",
            ".subckt probed VIN VOUT VSS VREF IBIAS EN PASS CLAMP",
        ),
        ("XMpass VOUT EAOUT VIN VIN ", "XMpass VOUT EAOUT PASS PASS "),
        ("XMcl1 CL1 CL1 VIN VIN ", "XMcl1 CL1 CL1 CLAMP CLAMP "),
    ):
        if top.count(old) != 1:
            raise ValueError(f"cannot place VIN probes, expected one {old!r}")
        top = top.replace(old, new)
    return top + ".ends\n"


def checked(result):
    if result.status != "ok":
        raise ValueError(result.message or result.status)
    # ngspice can return success after falling back to a short transient.
    # With Cout still charging that is not a settled operating point.
    if "transient op" in result.log_path.read_text().lower():
        raise ValueError("ngspice fell back to a transient operating point")
    return result.measurements


def validate_dc(result):
    m = checked(result)
    if not all(math.isfinite(m.get(k, math.nan)) for k in MEASURE):
        raise ValueError("missing or nonfinite DC reading")
    if m["i_vin_a"] < BIAS - 1e-12:
        raise ValueError("VIN current below bias sink")
    if (
        abs(m["vout_v"] - m["probe_vout_v"]) > 1e-6
        or abs(m["i_vin_a"] - m["probe_vin_a"]) > 1e-12
    ):
        raise ValueError("probed copy disagrees with core")
    if abs(m["probe_vin_a"] - (m["pass_a"] + m["clamp_a"] + m["rest_a"])) > 1e-12:
        raise ValueError("branch currents do not sum to probe supply current")
    return dict(
        m, other_a=m["rest_a"] - BIAS, status="pass" if m["i_vin_a"] < LIMIT else "miss"
    )


def reduce_dc(results):
    by_point = defaultdict(list)
    for result in results:
        by_point[result.point].append(result)
    rows = {}
    for point in GRID:
        matches = by_point.pop(point, [])
        try:
            if len(matches) != 1:
                raise ValueError(f"expected one DC result, got {len(matches)}")
            rows[point] = validate_dc(matches[0])
        except (OSError, ValueError) as exc:
            rows[point] = {"status": "invalid", "reason": str(exc)}
    for point in by_point:
        rows[point] = {"status": "invalid", "reason": "unexpected PVT point"}
    return rows


def write_dc(rows, out):
    fields = (
        "corner_id",
        "mos",
        "res",
        "temp_c",
        "vin_v",
        "load_a",
        "forced_discharge",
        "sink_a",
        *MEASURE,
        "other_a",
        "status",
        "reason",
    )
    with (out / "dc.csv").open("x") as stream:
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        for point, row in rows.items():
            mos, res = point.corner.name.split("_")
            writer.writerow(
                {
                    "corner_id": point.corner_id,
                    "mos": mos,
                    "res": res,
                    "temp_c": point.temp_c,
                    "vin_v": point.vdd,
                    "load_a": 0,
                    "forced_discharge": False,
                    "sink_a": BIAS,
                    **row,
                }
            )


def settling(samples, dc):
    """First sample after the last excursion, with at least HOLD left to observe."""
    if not samples or any(
        len(row) != 3 or not all(map(math.isfinite, row)) for row in samples
    ):
        raise ValueError("empty, malformed or nonfinite trace")
    if samples[0][0] != 0 or abs(samples[0][2]) > 1e-6:
        raise ValueError("expected discharged VOUT at t = 0")
    if abs(samples[-1][0] - STOP) > 1e-12 or any(
        not 0 < b[0] - a[0] <= STEP + 1e-12 for a, b in pairwise(samples)
    ):
        raise ValueError("incomplete or nonmonotone time axis")

    start_i = start_v = 0
    peak_i = peak_v = 0.0
    for j, (t, current, voltage) in enumerate(samples):
        di, dv = abs(current - dc["i_vin_a"]), abs(voltage - dc["vout_v"])
        if di > I_TOL:
            start_i = j + 1
        if dv > V_TOL:
            start_v = j + 1
        if t >= STOP - HOLD:
            peak_i, peak_v = max(peak_i, di), max(peak_v, dv)
    metrics = {"max_tail_error_a": peak_i, "max_tail_error_v": peak_v}
    start = max(start_i, start_v)
    if start == len(samples) or samples[start][0] > STOP - HOLD:
        return dict(
            metrics,
            status="unsettled",
            reason=f"no continuous final {HOLD} s in tolerance",
        )
    return dict(
        metrics,
        status="settled",
        current_settled_s=samples[start_i][0],
        settled_s=samples[start][0],
    )


def worst_points(rows):
    valid = [p for p in rows if rows[p]["status"] != "invalid"]
    return sorted(valid, key=lambda p: rows[p]["i_vin_a"], reverse=True)[:3]


def replay(tb, models, rows, work, out):
    tran = replace(
        tb,
        options=(OPTIONS, "method=gear"),
        analyses=(
            "set numdgt=17",
            "set wr_singlescale",
            f"tran {STEP} {STOP} 0 {STEP}",
            "let drawn = -i(vin)",
            "wrdata wave.dat drawn v(vout)",
        ),
        measure={"end_s": "time[length(time)-1]"},
    )
    traces = {}
    with gzip.open(out / "waves.csv.gz", "xt") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("corner_id", "time_s", "i_vin_a", "vout_v"))
        for point in worst_points(rows):
            path = work / point.corner_id
            result = runner.run_point(
                tran,
                models,
                point,
                path,
                num_threads=1,
                extra_subckts=lambda _: (FIXTURE + ".ic v(vout)=0").splitlines(),
            )
            try:
                checked(result)
                lines = (path / "wave.dat").read_text().splitlines()
                samples = [tuple(map(float, line.split())) for line in lines]
                traces[point.corner_id] = settling(samples, rows[point])
                writer.writerows((point.corner_id, *sample) for sample in samples)
            except (OSError, ValueError) as exc:
                traces[point.corner_id] = {"status": "invalid", "reason": str(exc)}
    return traces


def assess(rows, traces):
    invalid = {
        p.corner_id: r["reason"] for p, r in rows.items() if r["status"] == "invalid"
    }
    misses = [p.corner_id for p, r in rows.items() if r["status"] == "miss"]
    worst = worst_points(rows)
    expected = {p.corner_id for p in worst}
    passed = (
        rows.keys() == set(GRID)
        and not invalid
        and not misses
        and traces.keys() == expected
        and all(t["status"] == "settled" for t in traces.values())
    )
    return {
        "passed": passed,
        "dc_requested": len(GRID),
        "invalid": invalid,
        "misses": misses,
        "worst_corner": worst[0].corner_id if worst else None,
        "worst_a": rows[worst[0]]["i_vin_a"] if worst else None,
        "transients": traces,
    }


def capture_models(installed, revision, root):
    """Copy the model and OSDI files once, so an install that changes during the
    run cannot reach a later deck or the recorded hashes."""
    captured = replace(installed, path=root / installed.variant)
    try:
        for source in (*installed.model_closure(), *installed.osdi):
            target = captured.path / source.relative_to(installed.path)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
        (root / ".pdk-revision").write_text(revision + "\n")
        stable = (
            captured.file_hashes() == installed.file_hashes()
            and installed.version == revision
        )
    except OSError as exc:
        raise SystemExit(f"cannot capture the PDK models: {exc}") from exc
    if not stable:
        raise SystemExit("the PDK changed while its models were being captured")
    return captured


def run(out):
    installed = pdk.find_pdk(SIM)
    revision = installed.version
    version = runner.ngspice_version()
    drifts = toolchain.check(revision, version, platform.python_version())
    if drifts:
        raise SystemExit(toolchain.format_drifts(drifts))
    tb = testbench.Testbench(
        HERE,
        "shutdown",
        NETLIST,
        netlist_bytes=NETLIST.read_bytes(),
        analyses=("set numdgt=17", "op"),
        measure=MEASURE,
    )
    dc = (probed_copy(tb.captured_netlist().decode()) + FIXTURE + PROBES).splitlines()
    git = report.git_provenance(SIM.parent)
    scratch = HERE / "_build"
    scratch.mkdir(exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=scratch, prefix="shutdown-"))
    models = capture_models(installed, revision, work / "pdk")
    out.mkdir(parents=True, exist_ok=False)
    print(f"Decks and logs in {work}")
    results = []
    for temps, options in [((-40, 27), OPTIONS), ((125,), HOT_OPTIONS)]:
        points = [p for p in GRID if p.temp_c in temps]
        results.extend(
            runner.run_grid(
                replace(tb, options=(options,)),
                models,
                points,
                work,
                jobs=4,
                num_threads=1,
                extra_subckts=lambda _: dc,
            )
        )
    rows = reduce_dc(results)
    write_dc(rows, out)
    traces = replay(tb, models, rows, work, out)
    summary = dict(
        assess(rows, traces),
        git=git,
        netlist_sha256=tb.netlist_sha256,
        ngspice=version,
        python=platform.python_version(),
        pdk=models.version,
        model_sha256=models.file_hashes(),
    )
    (out / "result.json").write_text(
        json.dumps(summary, indent=2, allow_nan=False) + "\n"
    )
    print(f"{out} — {'PASS' if summary['passed'] else 'FAIL'}")
    return int(not summary["passed"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new record directory")
    sys.exit(run(parser.parse_args().out))
