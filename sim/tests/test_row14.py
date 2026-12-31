"""The row 14 grid (#27): complete axes, and no pass without complete evidence."""

import sys
import tempfile
import unittest
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM / "ldo-cmos5l-pvt-sweep"))
sys.path.insert(0, str(SIM))

import row14  # noqa: E402

GOOD_OP = {"vout": 1.798, "fb": 1.1987, "eaout": 2.6, "x": 1.9, "z": 2.0,
           "iload": 1e-3, "ivin": 2e-5}


def write_trace(path, gain_db, phase_deg, rows=row14.N_FREQ):
    path.write_text("".join(
        f"{f} {gain_db(f)} {f} {phase_deg(f)}\n" for f in row14.frequencies()[:rows]))


class Row14(unittest.TestCase):
    def test_grid_is_2430_unique_points(self):
        keys = {(c, p) for c in row14.corners() for p in row14.points()}
        self.assertEqual(len(keys), 2430)
        self.assertEqual(len(row14.corners()) * len(row14.points()), 2430)

    def test_operating_point_checks(self):
        self.assertTrue(row14.op_ok(GOOD_OP, 3.3, 1e-3))
        self.assertFalse(row14.op_ok(GOOD_OP, 3.3, 50e-3))        # wrong load
        self.assertFalse(row14.op_ok(dict(GOOD_OP, vout=1.7), 3.3, 1e-3))
        self.assertFalse(row14.op_ok(dict(GOOD_OP, eaout=3.3), 3.3, 1e-3))

    def test_scoring(self):
        with tempfile.TemporaryDirectory() as tmp:
            unit = Path(tmp)
            # one pole at 10 Hz, 60 dB: 90 deg of margin
            gain = lambda f: 60 - 10 * __import__("math").log10(1 + (f / 10) ** 2)
            phase = lambda f: -__import__("math").degrees(__import__("math").atan(f / 10))
            write_trace(unit / "outer_00.dat", gain, phase)
            write_trace(unit / "inner_00.dat", lambda f: -20.0, lambda f: 0.0)
            ops = {0: dict(GOOD_OP, iload=0.0)}
            corner = ("tt", "typ", 27, 3.3)
            row, _ = row14.score(corner, 0, unit, unit, ops)
            self.assertEqual(row["verdict"], "pass")
            self.assertEqual(row14.score(corner, 0, unit, unit, {})[0]["verdict"], "invalid")
            self.assertEqual(row14.score(corner, 0, unit, None, ops)[0]["verdict"], "invalid")
            write_trace(unit / "inner_00.dat", lambda f: 1.0, lambda f: 0.0)
            self.assertEqual(row14.score(corner, 0, unit, unit, ops)[0]["verdict"], "miss")
            write_trace(unit / "outer_00.dat", gain, phase, rows=row14.N_FREQ - 1)
            self.assertEqual(row14.score(corner, 0, unit, unit, ops)[0]["verdict"], "invalid")

    def test_stage_refuses_a_used_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "out").mkdir()
            with self.assertRaises(SystemExit):
                row14.stage(Path(tmp), 0.8)

    def test_crossings_are_read_up_to_the_full_ceiling(self):
        self.assertEqual(row14.F_HI, 1e10)
        self.assertIn(" 10g", row14.AC)
        self.assertAlmostEqual(row14.frequencies()[-1] / row14.F_HI, 1.0)

    def test_inner_break_edits_only_the_sense_gate(self):
        text = row14.run.NETLIST.read_text()
        broken = row14.inner_netlist(text)
        self.assertIn("Vsg OUT SG 0 ac 1\nXMsns S SG VDD VDD ", broken)
        self.assertEqual(len(broken.splitlines()), len(text.splitlines()) + 1)


if __name__ == "__main__":
    unittest.main()
