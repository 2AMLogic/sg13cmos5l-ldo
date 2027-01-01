"""Row 11 grading, independent of ngspice and the PDK."""

import hashlib
import importlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from itertools import product
from pathlib import Path
from unittest import mock

BENCH = Path(__file__).resolve().parents[1] / "ldo-cmos5l-gate-clamp"
with mock.patch.object(sys, "path", [str(BENCH), *sys.path]):
    shutdown = importlib.import_module("shutdown")


def result(point, current=2.1e-6):
    log = mock.Mock()
    log.read_text.return_value = ""
    return shutdown.runner.PointResult(
        point,
        "ok",
        log_path=log,
        measurements={
            "i_vin_a": current,
            "probe_vin_a": current,
            "vout_v": 0.05,
            "probe_vout_v": 0.05,
            "pass_a": current - 2.01e-6,
            "clamp_a": 0,
            "rest_a": 2.01e-6,
        },
    )


class Shutdown(unittest.TestCase):
    def test_full_grid_and_probe_placement(self):
        expected = set(
            product(
                ("mos_tt", "mos_ff", "mos_ss", "mos_fs", "mos_sf"),
                ("res_typ", "res_bcs", "res_wcs"),
                (-40, 27, 125),
                (2.97, 3.3, 3.63),
            )
        )
        self.assertEqual(len(shutdown.GRID), 135)
        self.assertEqual(
            {(*p.corner.sections[:2], p.temp_c, p.vdd) for p in shutdown.GRID}, expected
        )
        core = shutdown.NETLIST.read_text()
        probe = shutdown.probed_copy(core)
        self.assertIn("XMpass VOUT EAOUT PASS PASS ", probe)
        self.assertIn("XMcl1 CL1 CL1 CLAMP CLAMP ", probe)
        self.assertIn("Xamp FB VREF EAOUT VIN VSS IBIAS EN ", probe)
        with self.assertRaises(ValueError):
            shutdown.probed_copy(core.replace("XMcl1", "Xrenamed"))

    def test_strict_limit_selection_and_coverage(self):
        points = shutdown.GRID
        results = [result(p) for p in points]
        below = math.nextafter(3e-6, 0)
        results[-1] = result(points[-1], below)
        results[-2] = result(points[-2], 2.99e-6)
        results[-3] = result(points[-3], 2.98e-6)
        rows = shutdown.reduce_dc(results)
        self.assertAlmostEqual(rows[points[0]]["other_a"], 10e-9, places=16)
        self.assertEqual(shutdown.worst_points(rows), points[-3:][::-1])
        traces = {p.corner_id: {"status": "settled"} for p in points[-3:]}
        self.assertTrue(shutdown.assess(rows, traces)["passed"])
        results[-1] = result(points[-1], 3e-6)
        miss = shutdown.assess(shutdown.reduce_dc(results), traces)
        self.assertFalse(miss["passed"])
        self.assertEqual(miss["misses"], [points[-1].corner_id])

        incomplete = shutdown.reduce_dc(
            [results[1], *results[1:-1], result(points[-1], below)]
        )
        report = shutdown.assess(incomplete, traces)
        self.assertFalse(report["passed"])
        self.assertEqual(set(report["invalid"]), {p.corner_id for p in points[:2]})
        traces[points[-1].corner_id]["status"] = "unsettled"
        self.assertFalse(shutdown.assess(rows, traces)["passed"])
        traces.pop(points[-1].corner_id)
        self.assertFalse(shutdown.assess(rows, traces)["passed"])

    def test_invalid_operating_points(self):
        r = result(shutdown.GRID[0])
        for change in (
            {"clamp_a": math.nan},
            {"rest_a": 2e-6},
            {"probe_vout_v": 0.04},
            {"probe_vin_a": 2.2e-6},
        ):
            with (
                self.subTest(change=change),
                mock.patch.dict(r.measurements, change),
                self.assertRaises(ValueError),
            ):
                shutdown.validate_dc(r)
        r.log_path.read_text.return_value = "Note: Transient op finished successfully"
        with self.assertRaisesRegex(ValueError, "transient"):
            shutdown.validate_dc(r)

    def test_settling_requires_both_signals_through_the_end(self):
        dc = {"i_vin_a": 2.1e-6, "vout_v": 0.05}
        trace = [(n / 1000, 2.1e-6, 0.05) for n in range(4001)]
        trace[0] = (0, 2.2e-6, 0)
        trace[500] = (0.5, 2.2e-6, 0.05)
        trace[2000] = (2, 2.1e-6, 0.049)
        metrics = shutdown.settling(trace, dc)
        self.assertEqual(metrics["current_settled_s"], 0.501)
        self.assertEqual(metrics["settled_s"], 2.001)
        for bad in (
            trace[1:],
            trace[:-1],
            trace[:3] + trace[4:],
            trace + [trace[-1]],
            [*trace[:-1], (4, math.inf, 0.05)],
        ):
            with self.assertRaises(ValueError):
                shutdown.settling(bad, dc)
        trace[3600] = (3.6, 2.2e-6, 0.05)
        self.assertEqual(shutdown.settling(trace, dc)["status"], "unsettled")


class PdkChangesDuringRun(unittest.TestCase):
    """The full runner on a fake install and simulator. PDK_ROOT is a link that
    moves to a second install with the same revision marker or another one."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        pins = json.loads((shutdown.SIM / "pdk.json").read_text())
        self.variant, self.revision = pins["pdk"], pins["revision"]
        self.files = [*pins["model_libs"].values(), *pins["osdi"]]
        for name in ("old", "new"):
            models = self.tmp / name / pins["sibling"] / "libs.tech/ngspice/models"
            models.mkdir(parents=True)
            for rel in self.files:
                path = self.tmp / name / self.variant / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(f"* {name} {rel}\n")
            self.mark(name, self.revision)
        self.link = self.tmp / "root"
        self.link.symlink_to("old")
        self.seen = []
        self.lock = threading.Lock()
        self.out = self.tmp / "record"
        env = {"SG13CMOS5L_PDK_PATH": str(self.link / self.variant)}
        fake = mock.Mock(run=self.ngspice, TimeoutExpired=subprocess.TimeoutExpired)
        for patch in (
            mock.patch.dict(os.environ, env),
            mock.patch.object(shutdown, "HERE", self.tmp),
            mock.patch.object(shutdown.runner, "subprocess", fake),
            mock.patch.object(
                shutdown.runner, "ngspice_version", return_value="ngspice-47"
            ),
            mock.patch("builtins.print"),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def mark(self, name, revision):
        (self.tmp / name / ".pdk-revision").write_text(revision + "\n")

    def reset(self, revision):
        self.link.unlink()
        self.link.symlink_to("old")
        self.mark("new", revision)
        self.seen.clear()

    def swap(self):
        self.link.unlink()
        self.link.symlink_to("new")

    def hashes(self, name):
        root = self.tmp / name / self.variant
        return {
            rel: hashlib.sha256((root / rel).read_bytes()).hexdigest()
            for rel in self.files
        }

    def ngspice(self, argv, cwd, **_):
        """Hash the files staged beside this deck, then swap the install."""
        deck = Path(argv[-1]).read_text()
        self.seen.append(
            {
                rel: hashlib.sha256(
                    (cwd / Path(rel).parent.name / Path(rel).name).read_bytes()
                ).hexdigest()
                for rel in self.files
            }
        )
        self.assertIn(f"{self.variant}@{self.revision}", deck)
        with self.lock:
            if os.readlink(self.link) == "old":
                self.swap()
        if "wrdata" in deck:
            lines = ["0 2.1e-6 0"]
            lines += [f"{n / 1000} 2.1e-6 0.05" for n in range(1, 4001)]
            (cwd / "wave.dat").write_text("\n".join(lines))
        values = {**result(None).measurements, "end_s": 4}
        names = re.findall(r"^  print m_(\w+)$", deck, re.MULTILINE)
        log = "".join(f"m_{name} = {values[name]:.17e}\n" for name in names)
        return mock.Mock(stdout=log, stderr="", returncode=0)

    def test_every_batch_and_the_record_use_the_captured_files(self):
        for revision in (self.revision, "0" * 40):
            with self.subTest(revision=revision):
                self.reset(revision)
                out = self.out / revision
                self.assertEqual(shutdown.run(out), 0)
                self.assertEqual(os.readlink(self.link), "new")
                self.assertEqual(len(self.seen), 135 + 3)
                old = self.hashes("old")
                self.assertTrue(all(staged == old for staged in self.seen))
                report = json.loads((out / "result.json").read_text())
                self.assertEqual(report["model_sha256"], old)
                self.assertEqual(report["pdk"], self.revision)

    def test_change_during_capture_is_refused(self):
        copy, last = shutdown.shutil.copyfile, len(self.files)
        other = "0" * 40
        # Swap the install after this many files have been copied.
        for count, revision in (
            (1, self.revision),
            (1, other),
            (last, self.revision),
            (last, other),
        ):
            with self.subTest(count=count, revision=revision):
                self.reset(revision)
                copied = []

                def copyfile(source, target, copied=copied, count=count):
                    copy(source, target)
                    copied.append(source)
                    if len(copied) == count:
                        self.swap()

                with (
                    mock.patch.object(shutdown.shutil, "copyfile", copyfile),
                    self.assertRaisesRegex(SystemExit, "PDK changed"),
                ):
                    shutdown.run(self.out)
                self.assertEqual(self.seen, [])
                self.assertFalse(self.out.exists())

    def test_consistent_install_with_another_revision_is_refused(self):
        """The install moves after the revision check but before the first copy."""
        self.reset("0" * 40)
        capture = shutdown.capture_models

        def late(*args):
            self.swap()
            return capture(*args)

        with (
            mock.patch.object(shutdown, "capture_models", late),
            self.assertRaisesRegex(SystemExit, "PDK changed"),
        ):
            shutdown.run(self.out)
        self.assertEqual(self.seen, [])
