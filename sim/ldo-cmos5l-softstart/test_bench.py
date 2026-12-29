"""Fixture tests for run.py and reduce.py. Synthetic data; no simulator."""
import contextlib
import gzip
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import reduce
import run
import startup_eval

QUIET = contextlib.redirect_stdout


def unit(campaign="seven", index=0):
    return run.units(campaign)[index]


def trace(u, step=None, profile=None, ramp_at=None):
    """A well-behaved run of ``u``. ``ramp_at`` lists the SSR ramp starts."""
    points, tstop = reduce.en_profile(dict(u, profile=profile or u["profile"]))
    times, levels = [p[0] for p in points], [p[1] for p in points]
    step = step or reduce.seconds(u["dt"])
    grid = {round(i * step, 10) for i in range(int(round(tstop / step)) + 1)}
    t = sorted(grid | {round(x, 10) for x in times} | {tstop})
    en = [levels[-1] if x >= times[-1] else startup_eval._interp(times, levels, x)
          for x in t]
    starts = ramp_at or [times[1], times[-2]]

    def ssr(x):
        if points[3][0] < x < starts[-1]:  # disabled: output discharged
            return 0.0
        done = [s for s in starts if x >= s]
        return min(1.2, (x - done[-1]) * 1.2 / 300e-6) if done else 0.0

    y = [ssr(x) for x in t]
    return {"t": t, "en": en, "vin": [u["vin"]] * len(t),
            "vout": [1.5 * v for v in y], "eaout": [u["vin"] - 1.0] * len(t),
            "ivin": [-2e-3] * len(t), "ssr": y}


class Grading(unittest.TestCase):
    def rejected(self, u, tr, why):
        row = reduce.startup_row(u, tr)
        self.assertEqual(row["verdict"], "fail")
        self.assertIn(why, row["reasons"])
        return row

    def test_good_trace_passes(self):
        row = reduce.startup_row(unit(), trace(unit()))
        self.assertEqual(row["verdict"], "pass", row["reasons"])

    def test_ramp_only_after_second_enable(self):
        row = reduce.startup_row(unit(), trace(unit(), ramp_at=[9.0005e-3]))
        self.assertEqual(row["verdict"], "fail")
        self.assertIsNone(row["tramp_s"])
        self.assertIsNone(row["current_bound_a"])
        self.assertIn("ramp", row["failed_clauses"])

    def test_long_off_time_is_not_the_quick_case(self):
        u = unit("quick")
        self.rejected(u, trace(u, profile="off2ms"), "EN edges")

    def test_coarse_samples_exceed_the_point_cap(self):
        u = unit(index=1)
        self.assertEqual(u["dt"], "0.5u")
        self.rejected(u, trace(u, step=1e-6), "sample gap")

    def test_committed_point_one_is_unchanged(self):
        records = run.HERE / "records"
        stem = "20261229-091333-884724a.probe"
        want = (records / f"{stem}.csv").read_text().splitlines()[1:]
        for core, line in zip(("ss", "c"), want):
            u = next(x for x in run.units("seven") if x["core"] == core)
            wave = records / f"{stem}.{u['id']}.wave.dat.gz"
            with tempfile.TemporaryDirectory() as d:
                path, out = Path(d) / "wave.dat", Path(d) / "row.csv"
                path.write_bytes(gzip.decompress(wave.read_bytes()))
                reduce.write_csv(out, [reduce.startup_row(u, reduce.read_trace(path))])
                self.assertEqual(out.read_text().splitlines()[1], line)


class Staged(unittest.TestCase):
    """A hand-made staged directory with one finished fleet DC unit."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work, self.here = Path(tmp.name) / "work", Path(tmp.name) / "here"
        self.work.mkdir()
        (self.here / "records").mkdir(parents=True)
        self.uid = unit("dc")["id"]
        for name in ("control.spice", "softstart_core.spice", f"{self.uid}.spice"):
            (self.work / name).write_text("* staged\n")
        (self.work / "provenance.json").write_text(json.dumps({"pdk_version": "x"}))
        run.write_manifest(self.work)
        self.finish(21e-6)
        patch = mock.patch.object(reduce, "HERE", self.here)
        patch.start()
        self.addCleanup(patch.stop)

    def finish(self, iq, vout=1.8):
        out = self.work / "out" / "dc"
        (out / "u").mkdir(parents=True, exist_ok=True)
        (out / "u" / "stdout.log").write_text(
            f"v(outc) = {vout}\nv(outs) = {vout}\niqc = {iq}\niqs = {iq}\nssr = 3.0\n")
        (out / "report.json").write_text(json.dumps(
            {"units": [{"id": self.uid, "exit_code": 0, "stdout": "u/stdout.log"}]}))
        (out / run.RECEIPT).write_text(run.verify(self.work)[0])

    def reduce(self, record="r1"):
        with QUIET(io.StringIO()):
            reduce.reduce(self.work, record, ["dc"])
        return (self.here / "records" / f"{record}.summary.md").read_text()

    def test_changed_staged_netlist_is_refused(self):
        (self.work / "softstart_core.spice").write_text("* other\n")
        with self.assertRaisesRegex(SystemExit, "changed since stage"):
            self.reduce()

    def test_result_of_another_staging_is_not_counted(self):
        (self.work / "out" / "dc" / run.RECEIPT).write_text("another")
        self.assertIn(self.uid, self.reduce().split("units not run")[1])

    def test_used_directory_is_not_restaged(self):
        with self.assertRaisesRegex(SystemExit, "not empty"):
            run.stage(self.work, ["dc"])

    def test_record_is_never_overwritten(self):
        self.reduce()
        records = self.here / "records"
        before = {p.name: p.read_bytes() for p in records.iterdir()}
        self.finish(47e-6)
        with self.assertRaisesRegex(SystemExit, "already exists"):
            self.reduce()
        self.assertEqual(before, {p.name: p.read_bytes() for p in records.iterdir()})

    def test_any_member_reserves_the_id(self):
        (self.here / "records" / "r1.status.md").write_text("kept")
        with self.assertRaisesRegex(SystemExit, "already exists"):
            self.reduce()
        self.assertEqual(len(list((self.here / "records").iterdir())), 1)

    def test_all_controls_invalid_still_reports(self):
        self.finish(21e-6, vout=2.5)
        self.assertIn("No valid unit", self.reduce())

    def test_loop_gain_without_controls_still_reports(self):
        row = {"core": "ss", "miss": 1}
        row.update(dict.fromkeys(("mos", "res", "temp", "esr", "load", "cout"), 0))
        self.assertIn("unavailable", "\n".join(reduce.lg_summary([row])))

    def probe(self, returncode, produce):
        def fake(cmd, cwd, **_):
            if produce:
                (Path(cwd) / "wave.dat").write_text("new")
            return subprocess.CompletedProcess(cmd, returncode, "", "")
        with mock.patch.object(run.subprocess, "run", fake), QUIET(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            return run.probe(self.work, "p")

    def test_probe_failure_files_nothing(self):
        (self.work / "manifest.json").unlink()
        (self.work / "p.spice").write_text("wrdata wave.dat v(x)\n")
        run.write_manifest(self.work)
        (self.work / "wave.dat").write_text("leftover")
        out = self.work / "out" / "local" / "p"
        self.assertEqual(self.probe(1, False), 1)
        self.assertNotEqual(self.probe(0, False), 0)
        self.assertFalse(out.exists())
        self.assertEqual(self.probe(0, True), 0)
        self.assertEqual((out / "wave.dat").read_text(), "new")


if __name__ == "__main__":
    unittest.main()
