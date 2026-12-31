"""Grade the ideal-reference first-start campaign and retain the traces at both limits."""

import argparse
import json
import lzma
import math
from itertools import pairwise
from pathlib import Path

import receipts
import reduce
import run


def grade(unit, source):
    data = reduce.wave(source)
    t, v = data["time"], data["v(vouti)"]
    ramp = unit["ramp"]
    en_us = 100 + ramp + run.EN_DELAY_US
    if not all(math.isfinite(x) for col in data.values() for x in col):
        raise ValueError("nonfinite waveform")
    if not t or t[0] != 0 or abs(v[0]) > 1e-6:
        raise ValueError("missing discharged initial state")
    if t[-1] < (en_us + run.RUN_AFTER_EN_US) / 1e6:
        raise ValueError("trace ends before EN + 3.2 ms")
    # The historical deck caps the step at 2 us. wrdata rounds time to 0.1 ns.
    if any(not 0 < b - a <= 2e-6 + 1e-10 for a, b in pairwise(t)):
        raise ValueError("non-increasing time or missing samples")
    for node, start, rise in (("v(vin)", 100, ramp), ("v(en)", en_us, 1)):
        for time, value in zip(t, data[node], strict=True):
            expected = unit["vin"] * min(1, max(0, (time * 1e6 - start) / rise))
            if abs(value - expected) > 1e-4:
                raise ValueError(f"{node} differs from the requested ramp at {time} s")

    m = reduce.startup_metrics(t, v, en_us / 1e6)
    settle = m["t_in_band_us"]
    passed = (m["peak_v"] <= reduce.VOUT * (1 + reduce.SU_OVERSHOOT_MAX)
              and settle is not None and settle <= reduce.SU_TIME_MAX * 1e6)
    return {**reduce.base(unit), "ramp_us": ramp, "en_start_us": en_us,
            "trace_end_us": t[-1] * 1e6, "post_en_us": t[-1] * 1e6 - en_us,
            "peak_v": m["peak_v"], "overshoot_pct": m["overshoot_pct"],
            "settle_us": settle, "final_v": m["final_v"], "verdict": "PASS" if passed else "FAIL"}


def campaign(work, record):
    units = run.first_start_units()
    expected_ids = {u["id"] for u in units}
    results = work / "results"
    report = json.loads((results / "report.json").read_text())
    reported_ids = [r["id"] for r in report["units"]]
    if len(expected_ids) != 90 or sorted(expected_ids) != sorted(reported_ids):
        raise ValueError("expected exactly one result for each of the 90 first-start cases")
    if report["status"] != "pass" or report["engine"] != "ngspice":
        raise ValueError("ngspice campaign incomplete")

    inputs = receipts.CampaignInputs(work)
    version = report["environment"]["engine_version"]
    rows = []
    for unit in units:
        uid = unit["id"]
        result = inputs.verify(uid, "wave.dat", {f"{uid}.spice": run.render(unit, inputs.pdk)},
                               version=version)
        try:
            row = grade(unit, result.data)
        except (KeyError, ValueError) as exc:
            raise ValueError(f"{uid}: {exc}") from exc
        rows.append({"case": uid, **row, "wave_sha256": result.output_sha256})

    worst_peak = max(rows, key=lambda r: r["peak_v"])
    settled = [r for r in rows if r["settle_us"] is not None]
    limiting = {r["case"] for r in rows if r["peak_v"] == worst_peak["peak_v"]}
    print(f'Highest peak {worst_peak["peak_v"]} V at {worst_peak["case"]}')
    if settled:
        slowest = max(settled, key=lambda r: r["settle_us"])
        limiting.update(r["case"] for r in settled if r["settle_us"] == slowest["settle_us"])
        print(f'Longest settling time {slowest["settle_us"]:.4f} us at {slowest["case"]}')
    traces = {}
    for row in rows:
        uid = row["case"]
        if uid in limiting:
            data = (results / uid / "wave.dat").read_bytes()
            if receipts.digest(data) != row["wave_sha256"]:
                raise ValueError(f"{uid}: limiting trace changed after grading")
            traces[uid] = lzma.compress(data)

    record.mkdir(parents=True, exist_ok=False)
    reduce.write_csv(record / "cases.csv", rows, digits=10)
    for uid, compressed in traces.items():
        (record / f"{uid}.dat.xz").write_bytes(compressed)
    passed = sum(r["verdict"] == "PASS" for r in rows)
    print(f"{passed}/{len(rows)} pass, 0 missing or invalid")
    print(f'Core {inputs.netlists["ldo.spice"]}, PDK {inputs.pdk.version}, ngspice {version}')
    return passed == len(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("record", type=Path, help="new directory for CSV and waveforms")
    args = parser.parse_args()
    raise SystemExit(0 if campaign(args.work, args.record) else 1)
