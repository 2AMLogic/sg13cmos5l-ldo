#!/usr/bin/env python3
"""Apply an ideal trim to the simulated parts of a record and count the yield.

    trim_study.py <records/<id>.mc.csv>

Parts are the `jointrt` draws that exist at -40, 27 and 125 C (same seed and
draw = same part). The trim is chosen at 27 C, moves VREF in equal steps over a
finite range, and moves VOUT by 1.5 times as much. It is held over temperature.
"""

from __future__ import annotations

import csv
import statistics as st
import sys

RATIO, VOUT, WINDOW = 1.5, 1.8, 0.036
STEPS_MV = (1, 4, 8, 12, 16, 20, 24)
RANGES_MV = (100, 125, 150, 175, 200)


def parts(path: str) -> list[dict]:
    seen: dict = {}
    for row in csv.DictReader(open(path)):
        if row["config"] == "jointrt":
            seen.setdefault((row["seed"], row["draw"]), {})[int(row["temp"])] = (
                float(row["vref_v"]), float(row["vout_joint_0ma_v"]))
    return [p for p in seen.values() if len(p) == 3]


def evaluate(pop, step, span, target, at_output):
    """Fraction of parts inside the window at all three temperatures."""
    good, clipped, worst = 0, 0, 0.0
    for p in pop:
        vref, vout = p[27]
        want = (target - vout) / RATIO if at_output else (1.2 + (target - VOUT) / RATIO) - vref
        code = round(want / step)
        limit = int(span / step + 1e-9)
        clipped += abs(code) > limit
        move = max(-limit, min(limit, code)) * step * RATIO
        err = max(abs(v + move - VOUT) for _, v in p.values())
        good += err <= WINDOW
        worst = max(worst, err)
    return good / len(pop), clipped / len(pop), worst


def main() -> None:
    pop = parts(sys.argv[1])
    drift = [v - p[27][1] for p in pop for t, (_, v) in p.items() if t != 27]
    # Centre the temperature drift in the window.
    target = VOUT - (min(drift) + max(drift)) / 2
    res = [p[27][1] - RATIO * p[27][0] for p in pop]
    print(f"parts: {len(pop)}; 27 C trim target VOUT = {target:.4f} V")
    print(f"drift from 27 C: {min(drift) * 1e3:.1f} to {max(drift) * 1e3:.1f} mV")
    print(f"regulator term VOUT - 1.5 VREF: mean {st.fmean(res) * 1e3:.2f} mV, "
          f"sigma {st.pstdev(res) * 1e3:.2f} mV")
    for at_output, label in ((False, "trim to a VREF target (reference alone)"),
                             (True, "trim to a VOUT target (reference and regulator together)")):
        print(f"\n{label}: yield vs step (VREF mV), range +/-175 mV")
        print("| step mV | yield % | worst part, mV from 1.8 V |\n|---|---|---|")
        for step in STEPS_MV:
            y, _, w = evaluate(pop, step * 1e-3, 0.175, target, at_output)
            print(f"| {step} | {y * 100:.1f} | {w * 1e3:.1f} |")
    print("\nyield and parts out of range vs range, VOUT trim, step 4 mV")
    print("| range +/- mV | yield % | clipped % |\n|---|---|---|")
    for span in RANGES_MV:
        y, c, _ = evaluate(pop, 4e-3, span * 1e-3, target, True)
        print(f"| {span} | {y * 100:.1f} | {c * 100:.1f} |")


if __name__ == "__main__":
    main()
