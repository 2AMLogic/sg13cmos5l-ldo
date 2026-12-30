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

    def test_candidate_2_netlist_is_current(self):
        committed = (gen_softstart.HERE / "softstart2_core.spice").read_text()
        self.assertEqual(committed, gen_softstart.generate2())

    def test_candidate_2_changes_only_the_soft_start_cell(self):
        """Candidate 2 is candidate 1 with its cell replaced; core and amplifier are the same."""
        one, two = gen_softstart.generate().splitlines(), gen_softstart.generate2().splitlines()
        def split(lines):
            head = next(i for i, line in enumerate(lines) if "test-only soft start" in line)
            tail = next(i for i, line in enumerate(lines) if "end soft start" in line)
            return lines[:head], lines[head + 1:tail], lines[tail + 1:]
        one_head, one_cell, one_tail = split(one)
        two_head, two_cell, two_tail = split(two)
        self.assertEqual(one_head, two_head)
        self.assertEqual(one_tail, two_tail)
        self.assertEqual(sum(line.startswith("X") for line in two_cell), 9)
        for line in one_cell:
            if line.startswith("XMssi "):
                self.assertNotIn(line, two_cell)  # the charging mirror's gate moves to SSRBIAS
            else:
                self.assertIn(line, two_cell)

    def test_candidate_2_capacitor_sweep_moves_only_the_ramp_capacitor(self):
        a = gen_softstart.generate2().splitlines()
        b = gen_softstart.generate2(gen_softstart.CSS_SIDE * 1.2 ** 0.5).splitlines()
        self.assertEqual(len(a), len(b))
        self.assertEqual(sum(x != y for x, y in zip(a, b)), 1)
        self.assertIn("XCss SSR VSS", next(y for x, y in zip(a, b) if x != y))

    def test_candidate_3_netlist_is_current(self):
        committed = (gen_softstart.HERE / "softstart3_core.spice").read_text()
        self.assertEqual(committed, gen_softstart.generate3())

    def test_candidate_3_only_adds_the_load_following_zero(self):
        """Candidate 2 plus one block inside the amplifier; nothing else moves."""
        two, three = gen_softstart.generate2(), gen_softstart.generate3()
        self.assertEqual(three.replace(gen_softstart.ZERO, ""), two)
        amp = three[three.index(".subckt ldo_erramp_ss_cmos5l "):]
        self.assertIn(gen_softstart.ZERO, amp)
        self.assertEqual(sum(line.startswith("X") for line in gen_softstart.ZERO.splitlines()), 4)

    def test_candidate_4_changes_only_the_enable_kick(self):
        committed = (gen_softstart.HERE / "softstart4_core.spice").read_text()
        self.assertEqual(committed, gen_softstart.generate4())
        three, four = gen_softstart.generate3().splitlines(), committed.splitlines()
        self.assertEqual(len(three), len(four))
        changed = [b for a, b in zip(three, four) if a != b]
        self.assertEqual(len(changed), 1)
        self.assertTrue(changed[0].startswith("XCk EN SSR "))

    def test_candidate_5_removes_only_pmos_reset_at_the_smaller_ramp_area(self):
        committed = (gen_softstart.HERE / "softstart5_core.spice").read_text()
        self.assertEqual(committed, gen_softstart.generate5())
        for scale in (0.8, 1.0, 1.2):
            side = 58e-6 * scale ** 0.5
            expected = [line for line in gen_softstart.generate4(side).splitlines()
                        if not line.startswith("XMssswp ")]
            self.assertEqual(gen_softstart.generate5(side).splitlines(), expected)
        self.assertIn("XCss SSR VSS cap_cmomi w=5.8e-05 l=5.8e-05", committed)

    def test_output_kick_candidates_sweep_only_the_ramp_capacitor(self):
        for number, generate, nominal in ((6, gen_softstart.generate6, 58e-6),
                                          (7, gen_softstart.generate7, 40e-6)):
            committed = (gen_softstart.HERE / f"softstart{number}_core.spice").read_text()
            self.assertEqual(generate(), committed)
            lines = committed.splitlines()
            for factor in (0.8, 1.2):
                side = nominal * factor ** 0.5
                changed = [b for a, b in zip(lines, generate(side).splitlines(), strict=True) if a != b]
                self.assertEqual(len(changed), 1)
                self.assertTrue(changed[0].startswith(f"XCss SSR VSS cap_cmomi w={side:.6g} l={side:.6g} "))

    def test_changed_core_is_refused(self):
        with self.assertRaises(SystemExit):
            gen_softstart.once("no such card", "Xamp", "")


if __name__ == "__main__":
    unittest.main()
