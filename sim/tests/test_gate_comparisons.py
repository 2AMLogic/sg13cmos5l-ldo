"""Regressions for incomplete PSRR, dropout and gate-stress evidence on PR #36."""
import contextlib
import importlib
import io
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

BENCH = Path(__file__).resolve().parents[1] / "ldo-cmos5l-gate-clamp"


class GateComparisons(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.object(sys, "path", [str(BENCH), *sys.path]), mock.patch.dict(sys.modules):
            sys.modules.pop("run", None)
            cls.psrr = importlib.import_module("psrr_compare")
            cls.dropout = importlib.import_module("dropout")
            cls.bounds = importlib.import_module("phase_bounds")

    def test_psrr_requires_both_decks_and_both_frequencies_before_summary(self):
        p = self.psrr
        corners = [("ss-wcs-125c-363-e0", {})]
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(p, "corners", return_value=corners):
            work = Path(tmp)
            units = []
            for core in p.CORES:
                uid = f"{core}-{corners[0][0]}"
                directory = work / "out" / uid
                directory.mkdir(parents=True)
                units.append({"id": uid, "exit_code": 0})
                for n in range(3):
                    for m in range(3):
                        (directory / f"psrr_l{n}_c{m}.dat").write_text("1000 57.804\n100000 27.675\n")
            report = work / "report.json"
            for incomplete in (units[:1], [*units, units[0]], [units[0], dict(units[1], timed_out=True)]):
                with self.subTest(incomplete=incomplete), contextlib.redirect_stdout(io.StringIO()) as out:
                    report.write_text(json.dumps({"units": incomplete}))
                    with self.assertRaises(ValueError):
                        p.compare(work)
                    self.assertEqual(out.getvalue(), "")
            report.write_text(json.dumps({"units": units}))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                p.compare(work)
            self.assertIn("27.68", out.getvalue())
            path = directory / "psrr_l2_c1.dat"
            for bad in ("1000 57.804\n", "1000 57.804\n99900 27.675\n", "1000 1\n100000 nan\n",
                        "1000 1\n100000 2\n100000 3\n"):
                with self.subTest(trace=bad), contextlib.redirect_stdout(io.StringIO()) as out:
                    path.write_text(bad)
                    with self.assertRaises(ValueError):
                        p.compare(work)
                    self.assertEqual(out.getvalue(), "")

    def test_dropout_requires_the_full_descending_scan_and_uses_the_upper_bracket(self):
        volts = [(3300 - 5 * i) / 1000 for i in range(321)]
        scan = [(v, min(1.8, v - 0.3)) for v in volts]
        baseline, threshold, hi, lo, interpolated, upper = self.dropout.first_crossing(scan)
        self.assertEqual((baseline, hi, lo), (1.8, 2.085, 2.080))
        self.assertAlmostEqual(interpolated, 0.300)
        self.assertAlmostEqual(upper, hi - threshold)
        self.assertGreater(upper, 0.300)
        for invalid in (scan[:-1], scan[::-1], [(3.30, 1.70), *scan[1:]],
                        [(3.30, math.nan), *scan[1:]], [(v, 1.8) for v in volts]):
            with self.assertRaises(ValueError):
                self.dropout.first_crossing(invalid)

    def test_safety_margin_timestep_and_phase_density_each_gate_the_bound(self):
        grade = self.bounds.compare_grids
        self.assertTrue(grade([2.7, 2.6], [2.702, 2.703, 2.5, 2.55], 0.005, 3.3)[-1])
        # The two finest sampled peaks in the review were both below 3.3 V.
        self.assertFalse(grade([2.518902], [0.819150], 0.005, 3.3)[-1])
        self.assertFalse(grade([2.50, 2.50], [2.5, 2.65, 2.5, 2.55], 0.005, 3.3)[-1])
        self.assertFalse(grade([3.298], [3.298], 0.005, 3.3)[-1])
        self.assertFalse(grade([2.7], [2.7], 0.005, 3.3, prior_peak=3.298)[-1])
        with self.assertRaises(ValueError):
            grade([2.0, 2.0], [2.0, 2.0], 0.005, 3.3)

    def test_pre_edge_period_requires_settled_ripple(self):
        with tempfile.TemporaryDirectory() as tmp:
            wave = Path(tmp) / "wave.dat"
            def write_ripple(amplitude):
                with wave.open("w") as out:
                    out.write("time vin en vout eaout\n")
                    for n in range(3201):
                        t = n * 1e-8
                        vout = 1.8 + amplitude(t) * math.sin(2 * math.pi * t / 2e-6)
                        out.write(f"{t} 3.63 3.63 {vout} 1.1\n")
            write_ripple(lambda t: 0.05)
            self.assertAlmostEqual(self.bounds.ripple_period(wave, 32e-6), 2e-6, places=12)
            write_ripple(lambda t: 0.05 + 2500 * t)
            with self.assertRaisesRegex(ValueError, "amplitude"):
                self.bounds.ripple_period(wave, 32e-6)
            write_ripple(lambda t: 0)
            self.assertEqual(self.bounds.ripple_period(wave, 32e-6), 0.0)

    def test_unresolved_final_refinement_is_incomplete(self):
        def simulate(unit, state, period, delay, dt, *_):
            peak = 1.0 if dt == 0.25 else 2.0
            return peak, 100e-6, peak, 100e-6

        case = {"id": "release", "dt": 1.0}
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            lines, unresolved = self.bounds.run([(case, "step_up", None)], work, work / "runs", 1,
                                                simulate, 3.3, 0.005, work / "bounds.csv")
            self.assertEqual(unresolved, 1)
            self.assertIn("unresolved", lines[-1])


if __name__ == "__main__":
    unittest.main()
