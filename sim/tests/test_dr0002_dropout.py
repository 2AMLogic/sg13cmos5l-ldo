"""Reproduce DR-0002's dropout evidence from the archived 50 mA traces."""

import itertools
import tarfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORDS = ROOT / "sim/ldo-cmos5l-pvt-sweep/records"
DECISION = ROOT / "spec/decision-records/DR-0002-target-spec.md"


class DropoutEvidence(unittest.TestCase):
    def test_partial_ratification(self):
        lines = (ROOT / "spec/target-spec.md").read_text().splitlines()
        rows = [line.strip("|").split("|") for line in lines if line.startswith("| ")]
        ratified = [row[0].strip() for row in rows if row[-1].strip() == "RATIFIED"]
        self.assertEqual(ratified, ["3"])
        dropout, = [row for row in rows if row[0].strip() == "5" and len(row) == 8]
        self.assertEqual(dropout[2].strip(), "< 300 mV, worst corner")
        self.assertEqual(dropout[3].strip(), "< 200 mV")
        self.assertEqual(dropout[-1].strip(), "Open")

    def test_corner_count_does_not_imply_a_complete_voltage_scan(self):
        traces = {}
        with tarfile.open(RECORDS / "20261229-114230-c941be7.raw.tar.gz", "r|gz") as archive:
            for member in archive:
                path = Path(member.name)
                if path.name in ("dc_l2.dat", "dc_l2b.dat"):
                    samples = [line.split() for line in archive.extractfile(member)]
                    traces[path] = [(float(s[0]), float(s[1])) for s in samples]

        upper_mv = []
        corners = itertools.product(
            ("tt", "ff", "ss", "fs", "sf"), ("typ", "bcs", "wcs"), (-40, 27, 125)
        )
        sampled_vin = [mv / 1000 for mv in range(1800, 2201, 5)]
        for mos, res, temp in corners:
            folder = Path(f"out/dc-{mos}-{res}-{temp}c-330")
            with self.subTest(corner=folder):
                knee = traces[folder / "dc_l2.dat"]
                rails = dict(traces[folder / "dc_l2b.dat"])
                self.assertEqual(sorted(rails), [2.97, 3.30, 3.63])
                self.assertEqual([vin for vin, _ in knee], sampled_vin)
                self.assertLessEqual(abs(rails[3.30] - 1.8), 0.018)
                threshold = 0.99 * rails[3.30]
                high, = [hi for lo, hi in zip(knee, knee[1:]) if lo[1] < threshold <= hi[1]]
                upper_mv.append(1000 * (high[0] - threshold))

        self.assertEqual(len(upper_mv), 45)
        reported = f"{min(upper_mv):.1f}–{max(upper_mv):.1f} mV"
        self.assertIn(reported, DECISION.read_text())


if __name__ == "__main__":
    unittest.main()
