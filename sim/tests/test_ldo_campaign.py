"""``run.py grid`` refuses an unknown campaign before staging or submission.

Staging and ``klt`` are mocked; no PDK, simulator or fleet is needed.
"""

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

SIM = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("ldo_run", SIM / "ldo-cmos5l-pvt-sweep/run.py")
run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run)


class GridCampaignSelection(unittest.TestCase):
    def grid(self, *names):
        """``run.py grid <names>``; returns (exit code, stage mock, klt mock)."""
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(sys, "argv", ["run.py", "grid", *names, "--out", tmp]), \
                mock.patch.object(run, "stage", return_value=Path(tmp) / "r.json") as stage, \
                mock.patch.object(run.subprocess, "run") as klt, \
                contextlib.redirect_stderr(io.StringIO()):
            klt.return_value.returncode = 0
            with self.assertRaises(SystemExit) as done:
                run.main()
        return done.exception.code, stage, klt

    def test_unknown_or_extra_names_are_usage_errors(self):
        for names in (("corner",), ("corners", "typo"), ("",)):
            with self.subTest(names=names):
                code, stage, klt = self.grid(*names)
                self.assertEqual(code, 2)
                stage.assert_not_called()
                klt.assert_not_called()

    def test_supported_campaigns_are_submitted(self):
        for names, campaign in (((), "grid"), (("grid",), "grid"),
                                (("corners",), "corners"), (("probe",), "probe")):
            with self.subTest(names=names):
                code, stage, klt = self.grid(*names)
                self.assertEqual(code, 0)
                self.assertEqual(stage.call_args.args[0], campaign)
                klt.assert_called_once()


if __name__ == "__main__":
    unittest.main()
