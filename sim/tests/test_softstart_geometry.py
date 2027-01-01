"""Soft-start devices must stay inside the geometry the pinned models are valid for.

Limits: the "Valid range for model" header of sg13g2_moshv_parm.lib (um) and the
rhigh bend maximum in sg13cmos5l_tech.json, at the PDK commit in sim/pdk.json.
Only the soft-start devices are covered. Some inherited devices are wider than
10 um per finger.
"""

import re
import unittest
from pathlib import Path

NETLISTS = Path(__file__).resolve().parents[2] / "design/sg13cmos5l/netlist"
LMIN = {"sg13_hv_nmos": 0.45, "sg13_hv_pmos": 0.40}
MOS = ("XMsscharge", "XMssreset", "XMssin", "XMsscas", "XMssclamp", "XMssxhold", "XMssd")
RESISTORS = ("XRsstop", "XRssbot1", "XRssbot2")


def cards(path):
    return {line.split()[0]: line for line in path.read_text().splitlines()
            if line.startswith("X")}


def param(card, name):
    return float(re.search(rf"\b{name}=([\d.e+-]+)", card)[1])


class SoftStartGeometry(unittest.TestCase):
    def test_devices_are_inside_model_limits(self):
        for name in ("ldo_core_cmos5l.spice", "ldo_erramp_cmos5l.spice"):
            found = cards(NETLISTS / name)
            for device in MOS:
                card = found[device]
                model = next(w for w in card.split() if w in LMIN)
                with self.subTest(netlist=name, device=device):
                    self.assertTrue(LMIN[model] <= param(card, "l") <= 10)
                    self.assertTrue(0.30 <= param(card, "w") / param(card, "ng") <= 10)
            for device in RESISTORS:
                with self.subTest(netlist=name, device=device):
                    self.assertLessEqual(param(found[device], "b"), 100)


if __name__ == "__main__":
    unittest.main()
