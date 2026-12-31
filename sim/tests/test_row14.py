"""The row 14 grid (#27): complete axes, and no pass without complete evidence."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor
import tempfile
import unittest
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM / "ldo-cmos5l-pvt-sweep"))
sys.path.insert(0, str(SIM))

import row14  # noqa: E402
import row14_side  # noqa: E402

GOOD_OP = {"vout": 1.798, "fb": 1.1987, "eaout": 2.6, "iload": 1e-3, "iq": 2e-5}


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
            row, _ = row14.score(corner, 0, unit, unit, ops, "sense")
            self.assertEqual(row["verdict"], "pass")
            self.assertEqual(row14.score(corner, 0, unit, unit, {}, "sense")[0]["verdict"], "invalid")
            self.assertEqual(row14.score(corner, 0, unit, None, ops, "sense")[0]["verdict"], "invalid")
            write_trace(unit / "inner_00.dat", lambda f: 1.0, lambda f: 0.0)
            self.assertEqual(row14.score(corner, 0, unit, unit, ops, "sense")[0]["verdict"], "unresolved")
            write_trace(unit / "outer_00.dat", gain, phase, rows=row14.N_FREQ - 1)
            self.assertEqual(row14.score(corner, 0, unit, unit, ops, "sense")[0]["verdict"], "invalid")

    def test_stage_refuses_a_used_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "out").mkdir()
            with self.assertRaises(SystemExit):
                row14.claim_stage_directory(Path(tmp))

    def test_concurrent_stagers_cannot_both_claim_an_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "shared"
            barrier = Barrier(2)
            iterdir = Path.iterdir

            def see_same_empty_directory(path):
                seen = tuple(iterdir(path))
                if path == work:
                    barrier.wait(timeout=5)
                return iter(seen)

            pdk = SimpleNamespace(version="test", osdi=[], model_closure=lambda: [],
                                  file_hashes=lambda: {})

            def stage(cc):
                try:
                    row14.stage(work, cc)
                except SystemExit:
                    return None
                return cc

            with (patch.object(Path, "iterdir", see_same_empty_directory),
                  patch.object(row14.pdk_mod, "find_pdk", return_value=pdk),
                  patch.object(row14.toolchain, "load_pins", return_value={"pdk_version": "test"}),
                  patch.object(row14, "corners", return_value=[("tt", "typ", 27, 3.3)])):
                with ThreadPoolExecutor(max_workers=2) as executor:
                    completed = [cc for cc in executor.map(stage, (1.0, 0.8)) if cc is not None]
            self.assertEqual(len(completed), 1)
            self.assertEqual(json.loads((work / "provenance.json").read_text())["cc_scale"],
                             completed[0])
            expected = row14.run.scale_cc_width(row14.run.NETLIST.read_text(), completed[0])
            self.assertEqual((work / "outer.spice").read_text(), expected)
            self.assertEqual((work / "inner.spice").read_text(),
                             row14.inner_netlist(expected, "miller"))

    def test_review_points_are_extra_and_have_exact_zero_esr(self):
        pdk = SimpleNamespace(osdi=[])
        for corner, point in row14.REVIEW_POINTS.items():
            self.assertEqual(row14.corner_points(corner)[-1], point)
            for bench in ("inner", "outer"):
                no_esr, zero_outputs = row14.render(bench, corner, row14.run.NETLIST, pdk, 0.0, "miller")
                with_esr, esr_outputs = row14.render(bench, corner, row14.run.NETLIST, pdk, 0.5, "miller")
                self.assertIn("Cout VOUT 0 1u", no_esr)
                self.assertNotIn("Resr", no_esr)
                self.assertIn(f"alter iload dc = {point[0]!r}", no_esr)
                self.assertIn(f"{bench}_18.dat", zero_outputs)
                self.assertIn("Cout VOUT COUTN 1u\nResr COUTN 0 0.5", with_esr)
                self.assertEqual(len(esr_outputs), 9)
                self.assertFalse(set(zero_outputs) & set(esr_outputs))

    def test_side_deck_matches_supply_stimulus_and_checks_gate_terminal_pairs(self):
        netlist = row14.run.NETLIST
        pdk = SimpleNamespace(osdi=[])
        deck = row14_side.render("new", netlist, ("tt", "typ", 27, 3.63), pdk, 0.0)
        self.assertIn("Cout VOUT 0 1u", deck)
        self.assertIn("Ven EN VIN dc 0", deck)
        self.assertIn("abs(v(EN)-v(VIN))", deck)
        self.assertIn("echo GATE off xmen.gs", deck)
        self.assertIn("echo GATE edges xmen.gd", deck)
        self.assertIn("echo GATE edges xmen.gb", deck)

    def test_inner_break_edits_only_the_sense_gate(self):
        for netlist, method, hook in (
            (row14.run.NETLIST, "miller", "Vbr G1 G1X 0\nVsn G1X G1G 0\nXMn3 OUT G1G VSS VSS "),
            (row14.run.REPLACEMENT_AMP, "sense", "Vsg OUT SG 0 ac 1\nXMsns S SG VDD VDD "),
        ):
            with self.subTest(method=method):
                text = netlist.read_text()
                self.assertEqual(row14.inner_method(text), method)
                broken = row14.inner_netlist(text, method)
                self.assertIn(hook, broken)
                self.assertEqual(len(broken.splitlines()),
                                 len(text.splitlines()) + (2 if method == "miller" else 1))

    def test_operating_point_log_rejects_malformed_and_duplicate_points(self):
        log = ("OP 0 1.8 1.2 2.6 0 2e-5\n"
               "OP 1 1.8 1.2 2.6 Note: 2e-5\n"
               "OP 2 1.8 1.2 2.6 0 2e-5\n"
               "OP 2 1.9 1.2 2.5 0 3e-5\n")
        self.assertEqual(list(row14.read_ops(log)), [0])

    def test_trace_checks_interior_axes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.dat"
            write_trace(path, lambda f: -20.0, lambda f: 0.0)
            rows = path.read_text().splitlines()
            _, gain, freq, phase = rows[4].split()
            rows[4] = f"{row14.frequencies()[3]} {gain} {freq} {phase}"
            path.write_text("\n".join(rows))
            with self.assertRaisesRegex(ValueError, "frequency axis"):
                row14.read_trace(path)


if __name__ == "__main__":
    unittest.main()
