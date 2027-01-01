"""The two-injection reconstruction and the test-only netlist edits (#4).

No simulator needed. The analytic loop is a source ``-A*v_gate`` with output
impedance Zt driving a gate of input impedance Zl; its loop gain is
``A*Zl/(Zl+Zt)``, which a single voltage injection misses when Zt/Zl is not 0.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

BENCH = Path(__file__).resolve().parents[1] / "ldo-cmos5l-pvt-sweep"
sys.path.insert(0, str(BENCH))

import run  # noqa: E402
import zero_track as z  # noqa: E402


class TwoInjection(unittest.TestCase):
    def test_recovers_loop_gain_with_finite_loading(self):
        a, zt, zl = 30 - 4j, 2e3 + 0j, 500 - 900j
        r = zt / zl
        # Voltage injection: probes per unit gate voltage.
        drv, gat = [-(a + r)], [1 + 0j]
        # 1 A injected at the gate node, v volts on both sides.
        v = 1 / (1 / zl + (a + 1) / zt)
        im, ix = [-(a + 1) * v / zt], [v / zl]
        self.assertAlmostEqual(abs(1 + im[0] - ix[0]), 0)
        single, two = z.two_injection(drv, gat, im, ix)
        self.assertAlmostEqual(abs(two[0] - a * zl / (zl + zt)), 0)
        self.assertGreater(abs(single[0] - two[0]), 1)


class Candidates(unittest.TestCase):
    def test_unmodified_control_is_the_committed_netlist(self):
        self.assertEqual(z.candidate_netlist(z.candidates("screen1")["base"], 1.0, False),
                         run.PRE_ROW14.read_text())

    def test_edits_stay_in_the_copy(self):
        before = run.PRE_ROW14.read_bytes()
        for spec in z.candidates("screen1").values():
            z.candidate_netlist(spec, 0.65, True)
        self.assertEqual(run.PRE_ROW14.read_bytes(), before)

    def test_inner_break_and_cc_scale(self):
        text = z.candidate_netlist(z.candidates("screen1")["dio-l8-r8"], 0.65, True)
        self.assertIn("XMn3 OUT G1G VSS VSS", text)
        self.assertIn("w=0.0001105 ", text)
        self.assertEqual(text.count("rhigh w=1e-6 l=28.81e-6 m=1 b=39"), 8)


def sweep(path, freqs, columns):
    path.write_text("".join(
        " ".join(f"{f!r} {1.0!r}" for _ in range(columns)) + "\n" for f in freqs))


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def test_partial_or_shifted_sweeps_are_rejected(self):
        full = [10 ** (k / 20) for k in range(201)]
        path = self.dir / "v.dat"
        for freqs in (full, [f * (1 + 0.9e-6) for f in full]):
            sweep(path, freqs, 4)
            self.assertEqual(z.read_complex(path, 2)[0], freqs)
        for freqs in (full[:3], full[:-1], [f * 2 for f in full],
                      [f * (1 + 1.1e-6) for f in full], []):
            sweep(path, freqs, 4)
            with self.assertRaises(ValueError):
                z.read_complex(path, 2)

    def test_psrr_short_of_1khz_is_unmeasured(self):
        full = [10 ** (k / 20) for k in range(161)]
        path = self.dir / "p.dat"
        sweep(path, full, 1)
        self.assertEqual(z.psrr_1khz(path), 1.0)
        sweep(path, full[:60], 1)
        self.assertIsNone(z.psrr_1khz(path))
        self.assertEqual(z.psrr_verdict(None), "unmeasured")

    def test_provenance_must_be_complete_and_equal(self):
        pinned = {"file_sha256": {"libs.tech/ngspice/models/a.lib": "1",
                                  "libs.tech/ngspice/osdi/b.osdi": "2"}}
        path = self.dir / "unit.json"

        def check(inputs, includes):
            path.write_text(json.dumps({"key": {"inputs": inputs, "includes": includes}}))
            return z.check_loaded_models(pinned, path)

        self.assertEqual(check({"osdi/b.osdi": "2"}, {"models/a.lib": "1", "x.spice": "9"}), 2)
        for inputs, includes in (({}, {}), ({"osdi/b.osdi": "2"}, {}),
                                 ({"osdi/b.osdi": "0"}, {"models/a.lib": "1"})):
            with self.assertRaises(ValueError):
                check(inputs, includes)

    def test_existing_record_is_never_modified(self):
        (self.dir / "r.zero.md").write_text("old")
        members = {s: lambda p: p.write_text("new") for s in ("csv", "md", "raw.tar.xz")}
        with self.assertRaises(SystemExit):
            z.write_record(self.dir, "r", members)
        self.assertEqual([p.name for p in self.dir.iterdir()], ["r.zero.md"])
        self.assertEqual((self.dir / "r.zero.md").read_text(), "old")


class Scoring(unittest.TestCase):
    outer = {"pm_verdict": "pass", "gm_verdict": "pass", "psrr_verdict": "pass",
             "certified": True}
    inner = {"inner_verdict": "stable", "certified": True}

    def test_ambiguous_or_crossing_free_margins_do_not_pass(self):
        self.assertEqual(z.margin_verdict(45.9, "ambiguous"), "inconclusive")
        self.assertEqual(z.margin_verdict(None, "pass"), "unmeasured")

    def test_a_point_needs_valid_evidence_from_both_loops(self):
        self.assertEqual(z.point_status(self.outer, self.inner), "pass")
        for outer, inner in (
                (self.outer, {**self.inner, "certified": False}),
                ({**self.outer, "certified": False}, self.inner),
                ({**self.outer, "gm_verdict": "inconclusive"}, self.inner),
                (self.outer, None)):
            self.assertEqual(z.point_status(outer, inner), "inconclusive")
        self.assertEqual(z.point_status(self.outer, {**self.inner, "inner_verdict": "unstable"}),
                         "ruled out")


if __name__ == "__main__":
    unittest.main()
