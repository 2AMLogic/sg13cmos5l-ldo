"""Run the DR-0002 50 mA dropout scan on the two cores staged by psrr_compare."""
import argparse
import csv
import math
import subprocess
import sys
import tempfile
from itertools import pairwise, product
from pathlib import Path

from psrr_compare import CORES, run


def first_crossing(samples):
    """Return baseline, threshold, first bracket, interpolated and upper dropout (V)."""
    if len(samples) != 321 or any(
        abs(vin - (3300 - 5 * i) / 1000) > 1e-9 or not all(map(math.isfinite, (vin, out)))
        for i, (vin, out) in enumerate(samples)
    ):
        raise ValueError("incomplete or malformed 3.30–1.70 V scan")
    baseline = samples[0][1]
    if not 1.782 <= baseline <= 1.818:
        raise ValueError(f"out-of-regulation baseline {baseline}")
    threshold = 0.99 * baseline
    for (hi, out_hi), (lo, out_lo) in pairwise(samples):
        if out_lo < threshold <= out_hi:
            crossing = lo + (threshold - out_lo) / (out_hi - out_lo) * (hi - lo)
            return baseline, threshold, hi, lo, crossing - threshold, hi - threshold
    raise ValueError("no crossing bracket")


def scan(work, output):
    pdk = run.pdk_mod.find_pdk(run.SIM)
    if output.exists():
        raise FileExistsError(output)
    attempt = Path(tempfile.mkdtemp(prefix="dropout-", dir=work))
    print(f"Dropout traces: {attempt}")
    rows = []
    for core, mos, res, temp in product(CORES, run.MOS, run.RES, run.TEMPS):
        uid = f"{core}-{mos}-{res}-{temp}c"
        path = attempt / uid
        path.mkdir(parents=True)
        netlist = f"{core}.spice"
        for name in (netlist, "models", "osdi"):
            (path / name).symlink_to(work / name)
        deck, _ = run.render("dropout", netlist, work / netlist, pdk,
                             mos=mos, res=res, temp=temp, vin=3.30, vref=1.2)
        (path / "scan.spice").write_text(deck)
        with (path / "stdout.log").open("w") as log:
            subprocess.run(["ngspice", "-n", "-b", "scan.spice"], cwd=path, stdout=log,
                           stderr=subprocess.STDOUT, timeout=120, check=True)
        samples = [tuple(map(float, row.split())) for row in (path / "dropout.dat").read_text().splitlines()]
        try:
            rows.append((core, mos, res, temp, *first_crossing(samples)))
        except ValueError as error:
            raise ValueError(f"{uid}: {error}") from error
    with output.open("x") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(("core", "mos", "res", "temp_c", "baseline_v", "threshold_v", "vin_hi_v",
                         "vin_lo_v", "interpolated_dropout_v", "upper_dropout_v"))
        writer.writerows(rows)
    for core in CORES:
        worst = max((row for row in rows if row[0] == core), key=lambda r: r[-1])
        print(f"{core}: worst bound {1e3 * worst[-1]:.3f} mV at {worst[1:4]}")
    return int(any(row[0] == "new" and row[-1] >= 0.300 for row in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    sys.exit(scan(args.work.resolve(), args.csv))
