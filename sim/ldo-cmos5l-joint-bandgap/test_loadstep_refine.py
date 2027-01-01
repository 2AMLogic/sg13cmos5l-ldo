import csv
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import loadstep_refine as refine
import reduce
import run


class LoadStepRefinement(unittest.TestCase):
    def test_sweep_covers_every_falling_miss_on_either_original_grid(self):
        corners = set()
        for name in ("20270101-settled-clamp/clamp-only-loadstep.csv",
                     "20270101-clamp-soft-start/loadstep.csv"):
            with (run.HERE / "records" / name).open() as f:
                for row in csv.DictReader(f):
                    for tag in ("ideal", "joint"):
                        peak = float(row[f"down_{tag}_peak_dev_mv"])
                        recovery = row[f"down_{tag}_recover_us"]
                        if abs(peak) > 150 or not recovery or float(recovery) > 20:
                            self.assertEqual((row["cout"], float(row["esr_ohm"])), ("0.33u", 0))
                            corners.add((row["mos"], row["res"], int(row["temp"])))
        cases = refine.units()
        self.assertEqual(len({u["id"] for u in cases}), len(cases))
        self.assertEqual({(u["mos"][4:], u["res"][4:], u["temp"], u["step_ns"]) for u in cases
                          if u["release_us"] == 250},
                         {(*corner, step) for corner in corners
                          for step in (100, 50, 25, 12.5, 6.25, 3.125)})
        self.assertEqual({(u["mos"][4:], u["res"][4:], u["temp"]) for u in cases
                          if u["step_ns"] == 6.25 and u["release_us"] == 251.03125}, corners)

    def test_timing_applies_to_both_loads_and_both_tran_steps(self):
        pdk = SimpleNamespace(osdi=[])
        original = next(u for u in run.units() if u["bench"] == "loadstep")
        self.assertIn("tran 0.1u 450u 0 0.1u", run.render(original, pdk))
        shifted = next(u for u in refine.units() if u["release_us"] == 251.03125)
        text = run.render(shifted, pdk)
        self.assertEqual(text.count("51u 50m 251.03125u 50m 252.03125u 1m)"), 2)
        self.assertIn("tran 6.25n 451.03125u 0 6.25n", text)


class LoadStepMeasurement(unittest.TestCase):
    def setUp(self):
        self.unit = next(u for u in run.units() if u["bench"] == "loadstep")
        # This release rounds up if converted from float microseconds by division.
        self.unit["release_us"] = 250.20625
        self.times = sorted({*range(0, 450206250, 100000), 250206250, 270306250, 450206250})
        self.data = {"time": [ps / 1e12 for ps in self.times],
                     "v(vrefj)": [1.2] * len(self.times), "ipin": [0.] * len(self.times),
                     "v(voutj)": [1.8] * len(self.times), "v(vouti)": [1.8] * len(self.times)}

    def measure(self):
        with patch.object(reduce, "wave", return_value=self.data):
            return next(reduce.loadstep_rows(self.unit, b""))

    def test_shifted_edge_uses_last_pre_release_sample_and_actual_time_origin(self):
        v = self.data["v(voutj)"]
        v[self.times.index(250200000)] = 1.70
        v[self.times.index(250206250)] = 1.86
        v[self.times.index(270306250)] = 1.84
        row = self.measure()
        self.assertAlmostEqual(row["down_joint_peak_dev_mv"], 160)
        self.assertAlmostEqual(row["down_joint_recover_us"], 20.1)

    def test_invalid_traces_cannot_support_a_pass(self):
        for key, i, value in (("time", -1, 450e-6), ("time", 12, 1.15e-6),
                              ("v(vouti)", 2500, float("nan"))):
            with self.subTest(key=key, value=value):
                original = self.data[key][i]
                self.data[key][i] = value
                with self.assertRaises(ValueError):
                    self.measure()
                self.data[key][i] = original

    def test_summary_labels_the_setting_and_never_pools_different_releases(self):
        row = self.measure()
        lines = []
        reduce.summarize({"loadstep": [row]}, lines.append)
        self.assertIn("100 ns maximum step and a 250.20625 us release", "\n".join(lines))
        with self.assertRaisesRegex(ValueError, "timing"):
            reduce.summarize({"loadstep": [row, dict(row, release_us=250)]}, lines.append)

    def test_absolute_peaks_and_unsettled_recovery_are_paired_by_reference(self):
        control = self.measure()
        control.update(down_ideal_peak_dev_mv=(1.65 - 1.8) * 1e3, down_joint_recover_us=None)
        integrated = dict(control, down_ideal_peak_dev_mv=-151, down_joint_recover_us=21)
        ideal, joint = refine.compare(refine.units()[0], control, integrated)
        self.assertEqual((ideal["peak_miss"], ideal["recovery_miss"]), ("integrated", "neither"))
        self.assertEqual((joint["peak_miss"], joint["recovery_miss"]), ("neither", "both"))
