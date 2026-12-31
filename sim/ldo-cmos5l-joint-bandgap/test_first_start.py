import unittest
from unittest.mock import patch

import first_start


class FirstStart(unittest.TestCase):
    def setUp(self):
        self.unit = first_start.run.first_start_units()[0]
        # The 10 us supply ramp gives an enable edge at 410 us.
        self.data = {"time": [i / 1e6 for i in range(3611)],
                     "v(vin)": [3.3 * min(1, max(0, (i - 100) / 10)) for i in range(3611)],
                     "v(en)": [3.3 * min(1, max(0, i - 410)) for i in range(3611)],
                     "v(vouti)": [0.] * 411 + [1.8] * 3200}
        self.reader = patch.object(first_start.reduce, "wave", return_value=self.data)
        self.reader.start()
        self.addCleanup(self.reader.stop)

    def grade(self):
        return first_start.grade(self.unit, "wave.dat")

    def test_band_edges_and_last_excursion(self):
        v = self.data["v(vouti)"]
        v[3410:] = [1.764] * 200 + [1.836]
        v[3409] = 1.7639
        row = self.grade()
        self.assertEqual((row["verdict"], row["settle_us"]), ("PASS", 3000.0))
        v[3410] = 1.7639
        self.assertEqual(self.grade()["verdict"], "FAIL")

    def test_peak_after_enable_and_out_of_band_tail(self):
        v = self.data["v(vouti)"]
        v[409] = 1.9
        self.assertEqual(self.grade()["verdict"], "PASS")
        v[412] = 1.8361
        self.assertEqual(self.grade()["verdict"], "FAIL")
        v[412], v[-1] = 1.8, 1.763
        row = self.grade()
        self.assertEqual((row["verdict"], row["settle_us"]), ("FAIL", None))

    def test_incomplete_or_invalid_trace(self):
        for column, index, value in (("time", -1, .003609), ("time", 500, .000499),
                                     ("v(vouti)", 412, float("nan")), ("v(vouti)", 0, 1.8),
                                     ("v(en)", 410, 3.3)):
            with self.subTest(column=column, index=index):
                original = self.data[column][index]
                self.data[column][index] = value
                with self.assertRaises(ValueError):
                    self.grade()
                self.data[column][index] = original
