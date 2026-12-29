"""The two-injection reconstruction and the test-only netlist edits (#4).

No simulator needed. The analytic loop is a source ``-A*v_gate`` with output
impedance Zt driving a gate of input impedance Zl; its loop gain is
``A*Zl/(Zl+Zt)``, which a single voltage injection misses when Zt/Zl is not 0.
"""

import sys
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
                         run.NETLIST.read_text())

    def test_edits_stay_in_the_copy(self):
        before = run.NETLIST.read_bytes()
        for spec in z.candidates("screen1").values():
            z.candidate_netlist(spec, 0.65, True)
        self.assertEqual(run.NETLIST.read_bytes(), before)

    def test_inner_break_and_cc_scale(self):
        text = z.candidate_netlist(z.candidates("screen1")["dio-l8-r8"], 0.65, True)
        self.assertIn("XMn3 OUT G1G VSS VSS", text)
        self.assertIn("w=0.0001105 ", text)
        self.assertEqual(text.count("rhigh w=1e-6 l=28.81e-6 m=1 b=39"), 8)


if __name__ == "__main__":
    unittest.main()
