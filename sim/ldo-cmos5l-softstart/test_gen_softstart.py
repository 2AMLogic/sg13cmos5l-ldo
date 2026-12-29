import unittest

import gen_softstart


class Wrapper(unittest.TestCase):
    def test_committed_netlist_is_current(self):
        committed = (gen_softstart.HERE / "softstart_core.spice").read_text()
        self.assertEqual(committed, gen_softstart.generate())

    def test_core_devices_are_unchanged(self):
        """Every card of the committed core survives; only Xamp is rewired."""
        design = gen_softstart.NETLIST.read_text()
        wrapped = gen_softstart.generate()
        for line in design.splitlines():
            if line.startswith("X") and not line.startswith("Xamp"):
                self.assertIn(line + "\n", wrapped)
        self.assertEqual(wrapped.count("XMinss N1 INSS TAIL TAIL "), 1)

    def test_changed_core_is_refused(self):
        with self.assertRaises(SystemExit):
            gen_softstart.once("no such card", "Xamp", "")


if __name__ == "__main__":
    unittest.main()
