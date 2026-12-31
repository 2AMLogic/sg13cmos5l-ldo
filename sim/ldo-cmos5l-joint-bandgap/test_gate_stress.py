import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import gate_settled
import gate_stress

PDK = SimpleNamespace(osdi=[])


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

    def test_nonfinite_sample_is_rejected(self):
        data = {"time": [0.0], "v(vin)": [3.63], "v(ibi)": [float("nan")], "v(vrefi)": [1.2]}
        data.update({f"v(xi.xamp.{n})": [0.0] for n in gate_stress.INTERNAL})
        with self.assertRaisesRegex(ValueError, "nonfinite"):
            gate_stress.stresses(data, "i")

    def test_transients_lower_gmin(self):
        for mode in gate_stress.MODES:
            text = gate_stress.deck(gate_stress.units(mode)[0], PDK, mode)
            self.assertIn(".options gmin=1e-18\n.control", text)

    def test_late_only_trace_is_rejected(self):
        text = "Vin VIN 0 PWL(0 0 100u 0 110u 3.63)\nVen EN 0 PWL(0 0 600u 0 601u 3.63)\n"
        end = gate_stress.TSTOP_US / 1e6
        late = {"time": [end], "v(vin)": [3.63], "v(en)": [3.63]}
        with self.assertRaisesRegex(ValueError, "short"):
            gate_stress.check_coverage(late, text, "stress")
        n = gate_stress.TSTOP_US
        time = [k * 1e-6 for k in range(n + 1)]
        full = {"time": time,
                "v(vin)": [3.63 * min(1, max(0, (k - 100) / 10)) for k in range(n + 1)],
                "v(en)": [3.63 if k >= 601 else 0.0 for k in range(n + 1)]}
        gate_stress.check_coverage(full, text, "stress")
        with self.assertRaisesRegex(ValueError, "expected"):
            gate_stress.check_coverage({**full, "v(en)": [0.0] * (n + 1)}, text, "stress")
        with self.assertRaisesRegex(ValueError, "gap"):
            gate_stress.check_coverage({k: v[:1] + v[50:] for k, v in full.items()},
                                       text, "stress")

    def test_reference_off_decks(self):
        units = gate_stress.units("refoff")
        self.assertEqual(len(units), 135)
        text = gate_stress.deck(units[0], PDK, "refoff")
        self.assertIn("Xbg BGRAIL BGOUT 0", text)
        self.assertEqual(set(gate_stress.stimuli(text)), set(gate_stress.SOURCES))

    def test_hold_grids(self):
        self.assertEqual(len(gate_stress.units()), 90)
        self.assertEqual(len(gate_stress.units("hold")), 45)
        long = gate_stress.units("long")
        self.assertEqual(len(long), 30)
        self.assertEqual({u["temp"] for u in long}, {-40, 27})
        self.assertIn("tran 10m 100000000u 0 10m",
                      gate_stress.deck(long[0], PDK, "long"))


class GateSettled(unittest.TestCase):
    def read(self, *lines):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "draws.txt"
            path.write_text("".join(f"{line}\n" for line in lines))
            return gate_settled.read_draws(path, len(lines))

    def test_failed_or_nonfinite_solves_are_not_draws(self):
        good = "1 " + " ".join(["3.63"] * len(gate_settled.NODES))
        self.assertEqual(len(self.read(good, good)), 2)
        with self.assertRaisesRegex(ValueError, "1 failed"):
            self.read(good, "1")
        with self.assertRaisesRegex(ValueError, "nonfinite"):
            self.read(good, good[:-4] + "nan")

    def test_constant_mismatch_draws_are_rejected(self):
        unit = gate_settled.units()[0]
        values = dict.fromkeys(gate_settled.NODES, 0.0)
        # A naive mean of 500 identical charge stresses can round away from
        # the measured value and produce a spurious nonzero variance.
        values.update(vin=3.63, ibi=1.20217, ibj=1.20217)
        samples = " ".join(str(values[node]) for node in gate_settled.NODES)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            nominal = work / "results" / f"{unit['id']}-nom" / "nominal.txt"
            mismatch = work / "results" / f"{unit['id']}-mm" / "draws.txt"
            nominal.parent.mkdir(parents=True)
            mismatch.parent.mkdir(parents=True)
            nominal.write_text(f"0 {samples}\n")
            mismatch.write_text(f"1 {samples}\n" * 500)
            with patch.object(gate_settled, "units", return_value=[unit]):
                with self.assertRaisesRegex(ValueError, "zero spread"):
                    gate_settled.campaign(work, work / "record")

    def test_solver_options_survive_reset(self):
        text = gate_settled.deck(gate_settled.units()[0], PDK, mm=True)
        self.assertLess(text.index(gate_settled.SOLVER), text.index(".control"))
        self.assertNotIn("\noption reltol", text)

    def test_every_corner_draws_with_mismatch_sections(self):
        units = gate_settled.units()
        self.assertEqual(len({u["seed"] for u in units}), 45)
        text = gate_settled.deck(units[0], PDK, mm=True)
        self.assertIn('cornerMOShv.lib" mos_tt_mismatch', text)
        self.assertIn('cornerRES.lib" res_typ_mismatch', text)
        self.assertIn('bandgap_mm1.spice"', text)
        self.assertNotIn("tran ", text)
        self.assertNotIn("_mismatch", gate_settled.deck(units[0], PDK, mm=False))

    def test_values_map_onto_the_device_terminals(self):
        values = dict.fromkeys(gate_settled.NODES, 0.0)
        values.update({"vin": 3.63, "ibi": 3.62, "xi.xamp.ssx": 0.36})
        worst = gate_settled.stresses([values[n] for n in gate_settled.NODES], "i")
        self.assertAlmostEqual(worst["Msscharge"], 3.26)
