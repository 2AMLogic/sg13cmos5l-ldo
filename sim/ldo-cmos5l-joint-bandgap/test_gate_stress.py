import unittest

import gate_stress


class GateStress(unittest.TestCase):
    def test_worst_pair_over_the_trace(self):
        data = {"time": [0.0, 1.0], "v(vin)": [0.0, 3.63], "v(ibi)": [0.0, 3.63],
                "v(vrefi)": [0.0, 1.2]}
        data.update({f"v(xi.xamp.{n})": [0.0, 1.0] for n in gate_stress.INTERNAL})
        data["v(xi.xamp.ssx)"] = [0.0, 0.0]
        data["v(xi.xamp.ssen)"] = [0.0, 3.63]
        worst = gate_stress.stresses(data, "i")
        self.assertAlmostEqual(worst["Msscharge"], 3.63)
        self.assertAlmostEqual(worst["Mssreset"], 3.63)
        self.assertAlmostEqual(worst["Mssin"], 0.0)
