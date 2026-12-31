"""The committed core keeps the pass-gate clamp and row 1's device rules (#31)."""
import re
import unittest
from pathlib import Path

NETLIST = Path(__file__).resolve().parents[2] / "design/sg13cmos5l/netlist/ldo_core_cmos5l.spice"
MOSFET = re.compile(r"^X\S+ (\S+) (\S+) (\S+) (\S+) (sg13_\w+) w=\S+ l=([\d.]+)u ")


def devices():
    lines = NETLIST.read_text().splitlines()
    return {line.split()[0]: line.split()[1:] for line in lines if line.startswith("X")}


class GateClamp(unittest.TestCase):
    def test_every_mosfet_is_hv_and_long_enough(self):
        found = 0
        for line in NETLIST.read_text().splitlines():
            if " sg13_" not in line:
                continue
            match = MOSFET.match(line)
            self.assertIsNotNone(match, line)
            model, length = match[5], float(match[6])
            self.assertIn(model, ("sg13_hv_nmos", "sg13_hv_pmos"), line)
            self.assertGreaterEqual(length, 0.6 if model.endswith("nmos") else 0.5, line)
            found += 1
        self.assertGreater(found, 10)

    def test_clamp_runs_from_vin_to_the_pass_gate(self):
        dev = devices()
        self.assertEqual(dev["XMpass"][:4], ["VOUT", "EAOUT", "VIN", "VIN"])
        # Diode connected (drain = gate), body at source, in series VIN -> EAOUT.
        node = "VIN"
        for name in ("XMcl1", "XMcl2", "XMcl3"):
            drain, gate, source, body = dev[name][:4]
            self.assertEqual((gate, source, body), (drain, node, node), name)
            node = drain
        self.assertEqual(node, "EAOUT")

    def test_output_stage_pull_down_is_limited(self):
        dev = devices()
        drain = dev["XMn3"][0]
        self.assertEqual(dev["XRclamp"][:2], ["OUT", drain])
        self.assertNotEqual(drain, "OUT")


if __name__ == "__main__":
    unittest.main()
