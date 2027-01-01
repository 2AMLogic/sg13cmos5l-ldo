"""Exercise recorded batch runs through the CLI with a stand-in for klt."""

import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

SIM = Path(__file__).resolve().parents[1]
with patch.object(sys, "path", [str(SIM), *sys.path]):
    from harness import batch, cli
    from harness.pdk import Pdk


class BatchRecords(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.experiment = root / "sim" / "smoke"
        shutil.copytree(SIM / "smoke/testbench", self.experiment / "testbench")
        (root / "model.lib").write_text("* fixture\n")
        self.pdk = Pdk("test", root, "test", "fixture", "model.lib")

    def run_batch(self, submit):
        args = ["run", str(self.experiment), "--backend=batch", "--subset-reason=smoke"]
        stderr = io.StringIO()
        with (
            patch.object(cli, "SIM_DIR", self.experiment.parent),
            patch.object(cli, "find_pdk", return_value=self.pdk),
            patch.object(cli, "ngspice_version", return_value="ngspice-47"),
            patch.object(batch, "subprocess") as klt,
            redirect_stdout(io.StringIO()),
            redirect_stderr(stderr),
        ):
            klt.run.side_effect = submit
            code = cli.main(args)
        self.assertEqual(code, 1, stderr.getvalue())
        (bundle,) = (self.experiment / "corners").iterdir()
        return bundle, stderr.getvalue()

    def test_malformed_report_keeps_marker_and_reason(self):
        def submit(command, **kwargs):
            return subprocess.CompletedProcess(command, 9, "invalid json", "")

        bundle, stderr = self.run_batch(submit)
        reason = "klt sim exited 9 without a deck report"
        self.assertIn(reason, stderr)
        self.assertEqual(list((self.experiment / "records").glob("*.md")), [])
        marker = bundle / "INCOMPLETE"
        self.assertTrue(marker.is_file())
        self.assertIn(f"batch run failed: {reason}", marker.read_text())

    def test_spec_failure_writes_record_and_clears_marker(self):
        def submit(command, **kwargs):
            request = json.loads(Path(command[2]).read_text())
            (deck,) = request["decks"]
            out = Path(command[command.index("-o") + 1])
            out.mkdir()
            (out / "stdout").write_text(
                "m_i_pass_a = 0\nm_r_rhigh_ohm = 2\nm_c_cmomi_f = 5.5e-12\n"
            )
            unit = {
                "id": deck["id"],
                "exit_code": 0,
                "engine_version": "47",
                "stdout": "stdout",
            }
            return subprocess.CompletedProcess(
                command, 0, json.dumps({"units": [unit]}), ""
            )

        bundle, stderr = self.run_batch(submit)
        self.assertIn("FAIL: i_pass_a min", stderr)
        record = self.experiment / "records" / f"{bundle.name}.md"
        snapshot = self.experiment / "netlist-snapshots" / f"{bundle.name}.spice"
        self.assertIn("**Status**: fail", record.read_text())
        self.assertTrue(snapshot.is_file())
        self.assertFalse((bundle / "INCOMPLETE").exists())
