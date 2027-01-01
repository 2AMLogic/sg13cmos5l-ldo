"""Fixture tests for run.py and reduce.py. Synthetic data; no simulator."""
import contextlib
import csv
import gzip
import io
from itertools import product
import json
import shutil
import subprocess
import tarfile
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
        if points[4][0] < x < starts[-1]:  # disabled: output discharged
            return 0.0
        done = [s for s in starts if x >= s]
        return min(1.2, (x - done[-1]) * 1.2 / 300e-6) if done else 0.0

    y = [ssr(x) for x in t]
    return {"t": t, "en": en, "vin": [u["vin"]] * len(t),
            "vout": [1.5 * v for v in y], "eaout": [u["vin"] - 1.0] * len(t),
            "ivin": [-2e-3] * len(t), "ssr": y}


def wave_text(u, tr=None):
    width = len(reduce.TRACE_COLS) - (u["core"] == "c")
    tr = tr or trace(u)
    lines = [" ".join(reduce.TRACE_HEADER[:width])]
    lines.extend(" ".join(map(str, row)) for row in zip(*(tr[k] for k in reduce.TRACE_COLS[:width])))
    return "\n".join(lines) + "\n"


def dc_text(iq, vout=1.8):
    return f"v(outc) = {vout}\nv(outs) = {vout}\niqc = {iq}\niqs = {iq}\nssr = 3.0\n"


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

    def test_lower_ramp_crossing_before_enable_is_rejected(self):
        u = unit()
        tr = trace(u, ramp_at=[1.00025e-3 - 30e-6, 9e-3])
        lo, _ = startup_eval._cross_up(tr["t"], tr["ssr"], 0.12)
        enable = startup_eval.en_edges(tr)[0][1]
        self.assertAlmostEqual(lo, 1.00025e-3, places=10)
        self.assertAlmostEqual(enable, 1.00050e-3, places=10)
        row = reduce.startup_row(u, tr)
        self.assertIsNone(row["tramp_s"])
        self.assertIsNone(row["current_bound_a"])
        self.assertIn("ramp", row["failed_clauses"].split())

    def test_ramp_uses_interpolated_enable_from_trace(self):
        u = unit()
        tr = trace(u, ramp_at=[1.000502e-3 - 30e-6, 9e-3])
        tr["en"][tr["t"].index(1.001e-3)] -= 0.032
        lo, _ = startup_eval._cross_up(tr["t"], tr["ssr"], 0.12)
        self.assertGreater(lo, reduce.expected_edges(reduce.en_profile(u)[0])[0][1])
        self.assertLess(lo, startup_eval.en_edges(tr)[0][1])
        row = reduce.startup_row(u, tr)
        self.assertIsNone(row["tramp_s"])
        self.assertEqual(set(row["failed_clauses"].split()), {"ramp", "current"})

    def test_nonfinite_ssr_samples_are_unusable(self):
        u = unit()
        tr = trace(u)
        tr["ssr"] = [float("nan") if 1.035e-3 < t < 1.266e-3 else v
                     for t, v in zip(tr["t"], tr["ssr"])]
        with self.assertRaisesRegex(ValueError, "SSR samples must be finite"):
            reduce.startup_row(u, tr)

    def test_long_off_time_is_not_the_quick_case(self):
        u = unit("quick")
        self.rejected(u, trace(u, profile="off2ms"), "EN edges")

    def test_coarse_samples_exceed_the_point_cap(self):
        u = unit(index=1)
        self.assertEqual(u["dt"], "0.5u")
        self.rejected(u, trace(u, step=1e-6), "sample gap")

    def test_committed_point_one_regrades_to_the_crossing(self):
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
                got = out.read_text().splitlines()[1].split(",")
                old = line.split(",")
                # The record predates grading through the falling edge. Only
                # the soft-start row's last first-window VOUT moves with it.
                header = (records / f"{stem}.csv").read_text().split("\n")[0].split(",")
                moved = [k for k, a, b in zip(header, got, old) if a != b]
                self.assertLessEqual(set(moved), {"start_final_vout_v"})
                for k in moved:
                    i = header.index(k)
                    self.assertAlmostEqual(float(got[i]), float(old[i]), delta=1e-4)


def report_path(attempt, request, layout=""):
    """A member report as klt writes it: 0.10.15 by default, 0.10.0 with ``.request``."""
    return attempt / "results" / (request.removesuffix(".request.json") + layout) / "report.json"


class MemberReport(unittest.TestCase):
    """Both klt layouts are found inside the attempt, and nothing outside it."""

    def test_both_layouts_inside_the_attempt(self):
        with tempfile.TemporaryDirectory() as d:
            attempt = Path(d)
            self.assertEqual(run.member_report_paths(attempt, "r.0.request.json"), [])
            for layout in ("", ".request"):
                want = report_path(attempt, "r.0.request.json", layout)
                want.parent.mkdir(parents=True)
                want.write_text("{}")
                self.assertIn(want, run.member_report_paths(attempt, "r.0.request.json"))

    def test_report_linked_from_outside_the_attempt_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            outside = Path(d) / "report.json"
            outside.write_text("{}")
            path = report_path(Path(d) / "attempt", "r.0.request.json")
            path.parent.mkdir(parents=True)
            path.symlink_to(outside)
            self.assertEqual(run.member_report_paths(Path(d) / "attempt", "r.0.request.json"), [])


class Candidate2(unittest.TestCase):
    """The ``2`` campaigns run candidate 2 (``s2``) at candidate 1's points."""

    def test_same_points_as_candidate_1(self):
        for two, one in (("seven2", "seven"), ("quick2", "quick"), ("css2", "css")):
            a = [u for u in run.units(two) if u["core"] == "s2"]
            b = [u for u in run.units(one) if u["core"] == "ss"]
            self.assertEqual(len(a), len(b))
            for x, y in zip(a, b):
                self.assertEqual({k: v for k, v in x.items() if k not in ("id", "core")},
                                 {k: v for k, v in y.items() if k not in ("id", "core")})
                self.assertIn("-s2-", x["id"])
        self.assertEqual((len(run.units("seven2")), len(run.units("quick2")),
                          len(run.units("css2")), len(run.units("dc2")), len(run.units("lg2"))),
                         (14, 14, 14, 270, 90))
        self.assertTrue(all(u["core"] == "s2" for c in ("css2", "dc2", "lg2")
                            for u in run.units(c)))

    def test_every_startup_point_has_a_matched_control(self):
        for campaign in ("seven2", "quick2"):
            by_core = {core: [{k: v for k, v in u.items() if k not in ("id", "core")}
                              for u in run.units(campaign) if u["core"] == core]
                       for core in ("s2", "c")}
            self.assertEqual(by_core["s2"], by_core["c"])

    def test_loop_gain_campaigns_stay_disjoint(self):
        one, two = ([u["id"] for u in run.units(c)] for c in ("lg", "lg2"))
        self.assertEqual((len(one), len(two)), (180, 90))
        self.assertEqual(len(set(one + two)), 270)
        self.assertEqual({u["core"] for u in run.units("lg")}, {"ss", "c"})

    def test_candidate_2_decks_and_names(self):
        u = unit("seven2")
        deck, outputs = run.render(u, Path("."), mock.Mock(osdi=[]))
        self.assertIn('.include "softstart2_core.spice"', deck)
        self.assertIn("v(xtop.ssr)", deck)
        self.assertEqual(outputs, ["wave.dat"])
        v = next(x for x in run.units("css2") if x["css"] == 1.2)
        self.assertEqual(run.netlist_name(v), "softstart2_css120.spice")
        self.assertEqual(run.netlist_name(unit("css", 0)), "softstart_css80.spice")
        self.assertEqual(run.netlist_name(unit("seven")), "softstart_core.spice")
        d = unit("dc2")
        text, _ = run.render(d, Path("."), mock.Mock(osdi=[]))
        self.assertIn(".nodeset v(outc)=1.8 v(outs)=1.8", text)
        self.assertIn(f"v(xs.ssr)={d['vin']:.2f}", text)
        self.assertIn('.include "softstart2_renamed.spice"', text)
        self.assertEqual(run.renamed("ss"), "softstart_renamed.spice")

    def test_candidate_2_trace_keeps_its_ramp_column(self):
        u = unit("seven2")
        row = reduce.startup_row(u, trace(u))
        self.assertEqual(row["verdict"], "pass")
        with self.assertRaises(ValueError):
            reduce.startup_row(u, {k: v for k, v in trace(u).items() if k != "ssr"})

    def test_candidate_2_loop_gain_pairs_with_the_recorded_control(self):
        """Without a re-run control, the #13 record's control rows are paired and named."""
        rows = reduce.control_loopgain()
        self.assertEqual(len(rows), 810)
        self.assertEqual(rows[0]["core"], "c")
        self.assertIsInstance(rows[0]["miss"], int)
        mine = dict(rows[0], core="s2")
        summary = "\n".join(reduce.lg_summary([mine], "lg2"))
        self.assertIn("not re-run", summary)
        self.assertIn("- 1 paired conditions", summary)
        self.assertIn("new misses 0, removed 0", summary)

    def test_parsed_candidate_deck_pairs_all_its_rows(self):
        text = "".join(f"{10 ** (i / 20):g} {60 - i * 0.5:g} {10 ** (i / 20):g} {-i * 0.65:g}\n"
                       for i in range(201))
        with tempfile.TemporaryDirectory() as d:
            for name in reduce.LG_OUTPUTS:
                (Path(d) / name).write_text(text)
            rows = reduce.lg_rows(unit("lg2"), Path(d))
        self.assertIn("- 9 paired conditions", "\n".join(reduce.lg_summary(rows, "lg2")))


class Candidate5(unittest.TestCase):
    def test_profiles_and_wide_sweeps_use_candidate_five(self):
        for name in ("seven", "quick", "grid", "ext"):
            with self.subTest(name=name):
                expected = run.units(name)
                actual = run.units(name + "5")
                self.assertEqual(len(actual), len(expected))
                for old, new in zip(expected, actual):
                    self.assertEqual(run.point_id(new), run.point_id(old))
                    self.assertEqual((new["profile"], new["dt"]), (old["profile"], old["dt"]))
                    self.assertEqual(new["core"], "c" if old["core"] == "c" else "s5")
                    self.assertEqual(run.netlist_name(new), run.CORES[new["core"]])

    def test_dc_rejects_a_truncated_load_sweep(self):
        heavy = unit("dc5", 1)
        self.assertEqual(heavy["load"], 0.05)
        with self.assertRaisesRegex(ValueError, "DC sweep ended at"):
            reduce.dc_row(heavy, dc_text(24e-6) + "load_a = 0.049\n")

    def test_divider_probe_keeps_amplifier_feedback_connected(self):
        for u in run.units("p6return5"):
            with tempfile.TemporaryDirectory() as root:
                work = Path(root)
                netlist = run.gen_softstart.NETLIST if u["core"] == "c" else run.HERE / run.netlist_name(u)
                shutil.copyfile(netlist, work / run.netlist_name(u))
                deck, outputs = run.render(u, work, mock.Mock(osdi=[]))
                self.assertIn("Xamp FB VREF", deck)
                self.assertIn("XRtop DIVIN FB", deck)
                self.assertIn("Vbreak VOUT PROBE 0 ac 1", deck)
                self.assertIn("Vsense PROBE DIVIN 0", deck)
                self.assertEqual(deck.count(run.sweep.LG_AC), 2)
                self.assertEqual(outputs, ["loopgain.dat", "pulse.dat"])


class Candidate6(unittest.TestCase):
    def test_campaigns_measure_same_conditions_as_candidate_five(self):
        for campaign in (c[:-1] + "6" for c in run.CAMPAIGNS if c.endswith("5")):
            with self.subTest(campaign=campaign):
                new = run.units(campaign)
                old = run.units(campaign[:-1] + "5")
                self.assertEqual(len(new), len(old))
                for before, after in zip(old, new):
                    self.assertEqual(after, dict(
                        before, core=before["core"].replace("s5", "s6"),
                        id=before["id"].replace(campaign[:-1] + "5-", campaign + "-")
                                       .replace("-s5-", "-s6-")))

    def test_return_ratio_pairs_both_circuits_at_the_current_sink_points(self):
        units = run.units("return6")
        self.assertEqual(len(units), 1620)
        self.assertEqual(len({u["id"] for u in units}), 1620)
        candidate = {run.point_id(u) for u in units if u["core"] == "s6"}
        self.assertEqual(len(candidate), 810)
        self.assertEqual(candidate, {run.point_id(u) for u in units if u["core"] == "c"})

    def test_return_ratio_requires_regulation_for_both_injections(self):
        values = "dc_load = 0\nv_load = 0\ni_load = 0\ndc_vout = 1.8\nv_out = 1.8\ni_out = -0.1\n"
        with tempfile.TemporaryDirectory() as root:
            stdout = Path(root) / "stdout"
            stdout.write_text(values)
            with self.assertRaisesRegex(ValueError, "i_out outside"):
                reduce.matched_return_row(unit("return6"), stdout)

    def test_loop_breaks_include_output_coupled_kick(self):
        with tempfile.TemporaryDirectory() as root:
            work = Path(root)
            netlist = run.gen_softstart.generate6()
            (work / run.CORES["s6"]).write_text(netlist)
            (work / run.inner_netlist("s6")).write_text(run.inner_break(netlist))
            outer, _ = run.render(unit("p6return6", 1), work, mock.Mock(osdi=[]))
            for line in ("XMpass VOUT EAOUT ", "XRtop DIVIN FB ", "XCff DIVIN FB ",
                         "XMt KDRV ENI DIVIN ", "Rload VOUT 0 36"):
                self.assertIn(line, outer)
            inner, _ = run.render(unit("inner6"), work, mock.Mock(osdi=[]))
            for line in ("Xamp FBAMP VREF SSRAMP ", "Lopen FB FBAMP", "Lramp SSR SSRAMP"):
                self.assertIn(line, inner)


class Row9(unittest.TestCase):
    def test_complete_unique_regulator_grid_at_each_width(self):
        units = run.units("row9")
        axes = ("cc", "mos", "res", "temp", "vin", "load", "cout", "esr")
        expected = set(product((0.8, 1.0, 1.2), ("tt", "ff", "ss", "sf", "fs"),
                               ("bcs", "typ", "wcs"), (-40, 27, 125), (2.97, 3.30, 3.63),
                               (0.0, 1e-3, 50e-3), (0.33e-6, 1e-6, 4.7e-6), (0.0, 0.5)))
        self.assertEqual({tuple(u[k] for k in axes) for u in units}, expected)
        self.assertEqual(len({u["id"] for u in units}), len(units))
        self.assertEqual(len(units), len(expected))

    def test_stage_uses_qualified_softstart_and_current_row9_design(self):
        # A small representative stage exercises the real staging and deck
        # rendering paths without requiring an installed PDK or simulator.
        row9_units = run.units("row9")
        cases = {
            "row9": [next(u for u in row9_units if u["cc"] == cc) for cc in run.ROW9_CC],
            "return7": run.units("return7")[:2],
            "dc7": [unit("dc7")],
        }
        pdk = mock.Mock(version="test-pin", osdi=[])
        pdk.model_closure.return_value = []
        pdk.file_hashes.return_value = {}
        legacy = ["return7", "dc7"]
        with (mock.patch.object(run.pdk_mod, "find_pdk", return_value=pdk),
              mock.patch.object(run.toolchain, "load_pins", return_value={"pdk_version": pdk.version}),
              mock.patch.object(run, "units", side_effect=cases.__getitem__)):
            for campaigns in (legacy, ["row9"], [*legacy, "row9"]):
                with self.subTest(campaigns=campaigns), tempfile.TemporaryDirectory() as tmp:
                    work = Path(tmp) / "work"
                    with QUIET(io.StringIO()):
                        run.stage(work, campaigns)
                    _, staged = run.verify(work)
                    if "return7" in campaigns:
                        # Hashes from the DR-0011 return7 qualification record.
                        self.assertEqual(staged["control.spice"],
                                         "d9301d125a82206ca598f0661fd0188ca2c62e1fa9ca950d22c3a6ea12d2b7bd")
                        self.assertEqual(staged["softstart7_core.spice"],
                                         "5b86f752093f5db16355bdd389502f108e965b7e1f030cf828deb881ba437ad2")
                        for u in cases["return7"]:
                            deck = (work / f"{u['id']}.spice").read_text()
                            self.assertIn(f'.include "{run.CORES[u["core"]]}"', deck)
                        deck = (work / f"{cases['dc7'][0]['id']}.spice").read_text()
                        self.assertIn('.include "control.spice"', deck)
                        self.assertIn('.include "softstart7_renamed.spice"', deck)
                    if "row9" not in campaigns:
                        continue
                    nominal = run.ROW9_MIXED_CONTROL if "return7" in campaigns else "control.spice"
                    found = {}
                    netlists = []
                    for u in cases["row9"]:
                        name = nominal if u["cc"] == 1.0 else f"control_cc{u['cc']:g}.spice"
                        netlists.append(name)
                        self.assertEqual((work / name).read_text(),
                                         run.sweep.scale_cc_width(run.sweep.NETLIST.read_text(), u["cc"]))
                        deck = (work / f"{u['id']}.spice").read_text()
                        self.assertIn(f'.include "{name}"', deck)
                        stdout = work / "out" / u["id"] / "stdout.log"
                        stdout.parent.mkdir(parents=True)
                        stdout.touch()
                        stdout.with_name("loopgain.dat").touch()
                        found[u["id"]] = (stdout, [], [])
                    (work / "out/report.json").write_text("{}")
                    archive = Path(tmp) / "record.row9.raw.tar.xz"
                    reduce.archive_row9(archive, work, found, staged)
                    with tarfile.open(archive) as raw:
                        for name in netlists:
                            self.assertEqual(raw.extractfile(name).read(), (work / name).read_bytes())

    def test_live_and_historical_row9_seed_their_own_amplifier_nodes(self):
        pdk = mock.Mock(version="test-pin", osdi=[])
        pdk.model_closure.return_value = []
        pdk.file_hashes.return_value = {}
        u = unit("row9")
        with (mock.patch.object(run.pdk_mod, "find_pdk", return_value=pdk),
              mock.patch.object(run.toolchain, "load_pins", return_value={"pdk_version": pdk.version}),
              mock.patch.object(run, "units", return_value=[u])):
            for netlist, expected, node in (
                (None, run.sweep.NETLIST, "xamp.g1"),
                (run.sweep.PRE_ROW14, run.sweep.PRE_ROW14, "xamp.g1"),
                (run.sweep.REPLACEMENT_AMP, run.sweep.REPLACEMENT_AMP, "xamp.nsnk"),
            ):
                with self.subTest(netlist=netlist), tempfile.TemporaryDirectory() as tmp:
                    work = Path(tmp) / "work"
                    with QUIET(io.StringIO()):
                        run.stage(work, ["row9"], row9_netlist=netlist)
                    name = run.netlist_name(u)
                    self.assertEqual((work / name).read_text(),
                                     run.sweep.scale_cc_width(expected.read_text(), u["cc"]))
                    self.assertIn(f"v({node})", (work / f"{u['id']}.spice").read_text())

    def test_strict_psrr_thresholds_and_verified_ac_point(self):
        u = unit("row9")
        with tempfile.TemporaryDirectory() as tmp:
            stdout = Path(tmp) / "stdout.log"
            # One resolved unity crossing, bounded at the ceiling.
            (stdout.parent / "loopgain.dat").write_text("".join(
                f"{10**(n/20)} {100-n} {10**(n/20)} -90\n" for n in range(201)))
            readings = dict(dc_load=0, v_load=0, i_load=0, psrr_load=0, dc_vout=1.8,
                            v_out=1.8, i_out=1.8, psrr_vout=1.8, f1_hz=1000, f2_hz=100000,
                            psrr_1khz_db=50, psrr_100khz_db=20, iq_a=26e-6)

            def grade(**changes):
                stdout.write_text("".join(f"{k} = {v}\n" for k, v in (readings | changes).items()))
                return reduce.matched_return_row(u, stdout)

            equal = grade()
            self.assertFalse(equal["psrr_1khz_pass"])
            self.assertFalse(equal["psrr_100khz_pass"])
            above = grade(psrr_1khz_db=50.000000001, psrr_100khz_db=20.000000001)
            self.assertTrue(above["psrr_1khz_pass"])
            self.assertTrue(above["psrr_100khz_pass"])
            for bad in ({"psrr_vout": 1.81}, {"psrr_load": 0.001}, {"f2_hz": 10000}):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    grade(**bad)


class Candidate7(unittest.TestCase):
    def test_matches_candidate_six_conditions(self):
        for old_name in (c for c in run.CAMPAIGNS if c.endswith("6")):
            new_name = old_name[:-1] + "7"
            pairs = zip(run.units(old_name), run.units(new_name), strict=True)
            for old, new in pairs:
                if new_name == "grid7":
                    old = dict(old, trtol=3)
                self.assertEqual(new, dict(old, core=old["core"].replace("s6", "s7"),
                                           id=old["id"].replace(old_name + "-", new_name + "-")
                                                       .replace("-s6-", "-s7-")))

    def test_dc_continuation_reaches_ideal_current_on_both_circuits(self):
        heavy = unit("dc7", 1)
        values = dc_text(24e-6) + "load_a = 0.05\n"
        result = reduce.dc_row(heavy, values + "fraction = 1\nwrapped_load_a = 0.05\n")
        self.assertEqual((result["control_load_a"], result["wrapped_load_a"], result["fraction"]),
                         (0.05, 0.05, 1.0))
        with self.assertRaisesRegex(ValueError, "ideal current sink"):
            reduce.dc_row(heavy, values + "fraction = 0.9\nwrapped_load_a = 0.05\n")
        with self.assertRaisesRegex(ValueError, "wrapped load"):
            reduce.dc_row(heavy, values + "fraction = 1\nwrapped_load_a = 0.049\n")

    def test_production_divider_bypass_is_inside_the_row9_break(self):
        body = run.divider_probe("c", run.sweep.NETLIST)["CORE_BODY"]
        self.assertIn("XRtop DIVIN FB ", body)
        self.assertIn("XCdiv DIVIN FB ", body)
        self.assertIn("XMpass VOUT EAOUT ", body)

    def test_return_break_routes_kick_sensor_but_keeps_output_bleeder_attached(self):
        with tempfile.TemporaryDirectory() as root:
            work = Path(root)
            netlist = run.gen_softstart.generate7()
            (work / run.CORES["s7"]).write_text(netlist)
            for campaign in ("p6return7", "return7"):
                deck, _ = run.render(unit(campaign, 1), work, mock.Mock(osdi=[]))
                for line in ("XMcaplim KCL VREF DIVIN ", "XMt KDRV ENI KCL ",
                             "XCff DIVIN FB ", "XRtop DIVIN FB ", "XMoff VOUT RENB ",
                             "XMpass VOUT EAOUT "):
                    self.assertIn(line, deck)
            (work / run.inner_netlist("s7")).write_text(run.inner_break(netlist))
            deck, _ = run.render(unit("inner7"), work, mock.Mock(osdi=[]))
            self.assertIn("Xamp FBAMP VREF SSRAMP ", deck)
            self.assertIn("Lramp SSR SSRAMP", deck)


class PointSix(unittest.TestCase):
    def test_matched_decks_use_the_startup_output_network(self):
        pdk = mock.Mock(osdi=[])
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            shutil.copyfile(run.gen_softstart.NETLIST, work / "control.spice")
            for core in run.RAMP_CORES:
                shutil.copyfile(run.HERE / run.CORES[core], work / run.CORES[core])
            for campaign in ("p6start", "p6quick", "p6loop"):
                units = run.units(campaign)
                self.assertEqual([u["core"] for u in units], ["c", "ss", "s2", "s3", "s4"])
                for u in units:
                    deck, outputs = run.render(u, work, pdk)
                    self.assertIn(f'.include "{run.CORES[u["core"]]}"', deck)
                    self.assertIn("Rload VOUT 0 36\nCout VOUT 0 3.3e-07\n* ESR = 0", deck)
                    if campaign == "p6loop":
                        self.assertIn("Xamp FBAMP ", deck)
                        self.assertIn("Vbreak FB FBAMP 0 ac 1", deck)
                        self.assertIn("Ven EN VIN dc 0", deck)
                        self.assertEqual(outputs, ["loopgain.dat", "pulse.dat"])
                    else:
                        profile = "off5us" if campaign == "p6quick" else "off2ms"
                        self.assertEqual(u["profile"], profile)
                        self.assertEqual(u["dt"], "1u")
                        self.assertEqual(outputs, ["wave.dat"])

    def test_late_ripple_uses_each_enabled_window(self):
        for campaign in ("p6start", "p6quick"):
            u = unit(campaign, 2)
            tr = trace(u)
            _, stop = reduce.en_profile(u)
            for t, ripple in ((0.00685, 0.07), (stop - 0.00015, 0.08),
                              (stop - 0.00005, 0.12)):
                tr["vout"][tr["t"].index(round(t, 10))] += ripple
            row = reduce.startup_row(u, tr)
            self.assertAlmostEqual(row["start_late_vout_pp_v"], 0.07)
            self.assertAlmostEqual(row["reen_late_vout_pp_v"], 0.08)


class InnerLoop(unittest.TestCase):
    """The loop inside the amplifier: break, points and the winding verdict."""

    def test_break_is_in_the_output_stage_gate_only(self):
        text = run.gen_softstart.generate3()
        broken = run.inner_break(text)
        self.assertIn("Vbr G1 G1X 0\nVsn G1X G1G 0\nXMn3 OUT G1G ", broken)
        self.assertEqual(len(broken.splitlines()), len(text.splitlines()) + 2)
        with self.assertRaises(SystemExit):
            run.inner_break(broken)

    def test_matched_points_hold_startup_points_6_and_7(self):
        two, three = run.units("inner2"), run.units("inner3")
        self.assertEqual(len(three), 360)
        for a, b in zip(two, three):
            self.assertEqual({k: v for k, v in a.items() if k not in ("id", "core")},
                             {k: v for k, v in b.items() if k not in ("id", "core")})
        have = {run.point_id(u) for u in three}
        self.assertTrue({run.point_id(p) for p in run.seven_points()[5:]} <= have)

    def test_winding_separates_stable_from_unstable(self):
        freqs = [10 ** (i / 20) for i in range(221)]

        def loop(gain):  # band-pass with three high poles; no DC gain
            s = [1j * f / 1e6 for f in freqs]
            return [gain * (x / 1e-3) / (1 + x / 1e-3) / (1 + x) ** 3 for x in s]

        low, high = reduce.inner_margins(freqs, loop(4)), reduce.inner_margins(freqs, loop(20))
        self.assertEqual((low["verdict"], low["encirclements"]), ("stable", 0))
        self.assertEqual((high["verdict"], abs(high["encirclements"])), ("unstable", 2))
        self.assertEqual(reduce.inner_margins(freqs, [2 + 0j] * 221)["verdict"], "unresolved")

    def test_inner_complex_columns_follow_the_deck_sweep(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(run, "INNER_AC", "ac dec 1 1 10"):
            path = Path(tmp) / "i.dat"

            def write(last, scale):
                path.write_text(f"1 1 1 2 1 3 1 4\n{last} -1 {last} -2 {last} -3 {scale} -4\n")

            near = 10 * (1 + 0.9e-7)
            write(near, near)
            self.assertEqual(reduce.read_inner_complex(path),
                             ([1, near], [[1+2j, -1-2j], [3+4j, -3-4j]]))
            far = 10 * (1 + 1.1e-7)
            for last, scale in ((far, far), (near, 10)):
                write(last, scale)
                with self.assertRaisesRegex(ValueError, "i.dat: expected the complete"):
                    reduce.read_inner_complex(path)


class Staged(unittest.TestCase):
    """A hand-made staged directory with one finished fleet DC unit."""

    layout = ""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work, self.here = Path(tmp.name) / "work", Path(tmp.name) / "here"
        self.work.mkdir()
        (self.here / "records").mkdir(parents=True)
        self.uid, self.dc_peer = (unit("dc", i)["id"] for i in range(2))
        self.start, self.control = unit(), unit(index=7)
        self.lg, self.lg_peer = unit("lg"), unit("lg", 1)
        for name in ("control.spice", "softstart_core.spice"):
            (self.work / name).write_text("* staged\n")
        self.request("dc", 0, [self.uid])
        self.request("dc", 1, [self.dc_peer])
        self.request("seven", 0, [self.start["id"], self.control["id"]])
        self.request("lg", 0, [self.lg["id"], self.lg_peer["id"]])
        (self.work / "provenance.json").write_text(json.dumps({"pdk_version": "x"}))
        run.write_manifest(self.work)
        self.finish(21e-6)
        patch = mock.patch.object(reduce, "HERE", self.here)
        patch.start()
        self.addCleanup(patch.stop)

    def request(self, campaign, chunk, uids):
        decks = []
        for uid in uids:
            name = f"{uid}.spice"
            (self.work / name).write_text("* staged\n")
            decks.append({"id": uid, "deck": name})
        (self.work / f"{campaign}.{chunk}.request.json").write_text(json.dumps({"decks": decks}))

    def submit(self, campaign, members=None, code=0, interruption_retry=True):
        def launch(cmd, **_):
            if cmd[-1] == "--help":
                opts = "--retry-interrupted" if interruption_retry else ""
                return subprocess.CompletedProcess(cmd, 0, opts)
            self.assertEqual("--retry-interrupted" in cmd, interruption_retry)
            requests = cmd[cmd.index("--batch-set") + 1:cmd.index("--backend")]
            self.launched_requests = [Path(p) for p in requests]
            self.attempt = Path(cmd[cmd.index("-o") + 1]).parent
            for chunk, units in (members or {}).items():
                report = report_path(self.attempt, f"{campaign}.{chunk}.request.json",
                                     self.layout)
                report.parent.mkdir(parents=True, exist_ok=True)
                results = []
                for uid, artifacts in units.items():
                    dest = report.parent / uid
                    dest.mkdir(parents=True)
                    stdout = "stdout.bin" if "stdout.bin" in artifacts else "stdout.log"
                    (dest / stdout).touch()
                    for name, text in artifacts.items():
                        (dest / name).write_text(text)
                    results.append({"id": uid, "exit_code": 0, "stdout": f"{uid}/{stdout}"})
                report.write_text(json.dumps({"units": results}))
            return subprocess.CompletedProcess(cmd, code)

        with mock.patch.object(run.subprocess, "run", launch), QUIET(io.StringIO()):
            self.assertEqual(run.submit(self.work, [campaign], 0), code)
        return self.attempt / run.RECEIPT

    def finish(self, iq, vout=1.8):
        return self.submit("dc", {0: {self.uid: {"stdout.log": dc_text(iq, vout)}}})

    def reduce(self, record="r1", campaign="dc"):
        with QUIET(io.StringIO()):
            reduce.reduce(self.work, record, [campaign])
        return (self.here / "records" / f"{record}.summary.md").read_text()

    def csv_rows(self, campaign, record="r1"):
        with open(self.here / "records" / f"{record}.{campaign}.csv") as f:
            return list(csv.DictReader(f))

    def test_local_receipts_do_not_mix_with_fleet_receipts(self):
        def launch(cmd, stdout, stderr):
            dest = Path(cmd[cmd.index("-o") + 1])
            self.assertEqual(cmd[cmd.index("--backend") + 1], "local-parallel")
            self.assertEqual(cmd[cmd.index("--max-workers") + 1], "2")
            request = json.loads(Path(cmd[2]).read_text())
            uid = request["decks"][0]["id"]
            (dest / uid).mkdir()
            (dest / uid / "stdout.bin").write_text(dc_text(25e-6))
            json.dump({"backend": "local-parallel", "environment": {"engine_version": "47"},
                       "units": [{"id": uid, "stdout": uid + "/stdout.bin", "exit_code": 0,
                                  "stdout_sha256": run.sha256(dest / uid / "stdout.bin")}]}, stdout)
            return subprocess.CompletedProcess(cmd, 0)

        with mock.patch.object(run.subprocess, "run", launch), QUIET(io.StringIO()):
            self.assertEqual(run.submit(self.work, ["dc"], 0, local=True), 0)
            reduce.reduce(self.work, "local", ["dc"], local=True)
        summary = (self.here / "records/local.summary.md").read_text()
        self.assertIn("local KLT reports", summary)
        self.assertEqual([r["iq_with_ua"] for r in self.csv_rows("dc", "local")], ["25", "25"])
        self.reduce()
        self.assertEqual([r["iq_with_ua"] for r in self.csv_rows("dc")], ["21"])

    def test_local_output_must_match_the_report_digest(self):
        def launch(cmd, stdout, stderr):
            dest = Path(cmd[cmd.index("-o") + 1])
            uid = json.loads(Path(cmd[2]).read_text())["decks"][0]["id"]
            (dest / uid).mkdir()
            path = dest / uid / "stdout.bin"
            path.write_text(dc_text(25e-6))
            unit = {"id": uid, "stdout": uid + "/stdout.bin", "exit_code": 0}
            if digest:
                unit["stdout_sha256"] = run.sha256(path)
            json.dump({"backend": "local-parallel", "environment": {"engine_version": "47"},
                       "units": [unit]}, stdout)
            return subprocess.CompletedProcess(cmd, 0)

        for record, digest, reason in (("nodigest", False, "report has no sha256"),
                                       ("swapped", True, "sha256 differs from the report")):
            with self.subTest(record=record):
                with mock.patch.object(run.subprocess, "run", launch), QUIET(io.StringIO()):
                    self.assertEqual(run.submit(self.work, ["dc"], 0, local=True), 0)
                if digest:
                    newest = max((self.work / run.LOCAL_KLT).glob(f"*/{run.RECEIPT}"),
                                 key=lambda p: p.stat().st_mtime_ns)
                    for path in newest.parent.glob("results/*/*/stdout.bin"):
                        path.write_text(dc_text(21e-6))  # another run's output
                with QUIET(io.StringIO()):
                    reduce.reduce(self.work, record, ["dc"], local=True)
                summary = (self.here / f"records/{record}.summary.md").read_text()
                self.assertIn(f"stdout.bin: {reason}", summary)
                self.assertFalse((self.here / f"records/{record}.dc.csv").exists())

    def test_swapped_data_file_is_a_digest_problem(self):
        out = self.work / "swap"
        out.mkdir()
        (out / "stdout.bin").write_text("log")
        (out / "loopgain.dat").write_text("candidate")
        unit = {"stdout_sha256": run.sha256(out / "stdout.bin"),
                "output_sha256": {"loopgain.dat": run.sha256(out / "loopgain.dat")}}
        check = lambda: reduce.digest_problems(unit, out / "stdout.bin", ["loopgain.dat"])
        self.assertEqual(check(), [])
        (out / "loopgain.dat").write_text("control")
        self.assertEqual(check(), ["loopgain.dat: sha256 differs from the report"])

    def test_changed_staged_netlist_is_refused(self):
        (self.work / "softstart_core.spice").write_text("* other\n")
        with self.assertRaisesRegex(SystemExit, "changed since stage"):
            self.reduce()

    def test_copied_work_directory_keeps_its_certified_results(self):
        for index, layout in enumerate(("", ".request")):
            with self.subTest(layout=layout):
                self.layout = layout
                self.finish(21e-6)
                copy = self.work.with_name(f"copy{index}")
                shutil.copytree(self.work, copy)
                original = self.work.rename(self.work.with_name(f"gone{index}"))
                try:
                    with QUIET(io.StringIO()):
                        reduce.reduce(copy, f"copy-{index}", ["dc"])
                finally:
                    original.rename(self.work)
                self.assertEqual(len(self.csv_rows("dc", f"copy-{index}")), 1)

    def test_result_of_another_staging_is_not_counted(self):
        receipt = self.attempt / run.RECEIPT
        record = json.loads(receipt.read_text())
        receipt.write_text(json.dumps({**record, "manifest": "another"}))
        self.assertIn(self.uid, self.reduce().split("units not run")[1])

    def test_failed_retry_cannot_certify_earlier_output(self):
        earlier = self.attempt / run.RECEIPT
        record = json.loads(earlier.read_text())
        earlier.write_text(json.dumps({**record, "manifest": "another"}))
        old_receipt = earlier.read_bytes()
        (self.work / "dc.99.request.json").write_text('{"decks": []}')
        retry = self.submit("dc", code=2, interruption_retry=False)
        self.assertNotEqual(retry.parent, earlier.parent)
        self.assertEqual(earlier.read_bytes(), old_receipt)
        self.assertEqual(json.loads(retry.read_text())["reports"], {})
        self.assertEqual([p.name for p in self.launched_requests],
                         ["dc.0.request.json", "dc.1.request.json"])
        self.assertTrue(all(p.parent == retry.parent / "inputs" for p in self.launched_requests))
        self.assertIn(self.uid, self.reduce().split("units not run")[1])
        self.assertFalse((self.here / "records" / "r1.dc.csv").exists())

    def test_partial_batch_keeps_only_its_member_successes(self):
        receipt = self.submit("dc", {
            1: {self.dc_peer: {"stdout.bin": dc_text(22e-6)},
                self.uid: {"stdout.log": dc_text(47e-6)}},
            99: {self.uid: {"stdout.log": dc_text(48e-6)}},
        }, code=4)
        self.assertEqual(list(json.loads(receipt.read_text())["reports"]), ["dc.1.request.json"])
        self.submit("dc", code=2)
        self.reduce()
        self.assertEqual([r["iq_with_ua"] for r in self.csv_rows("dc")], ["21", "22"])

    def test_replaced_member_report_is_not_counted(self):
        report = report_path(self.attempt, "dc.0.request.json")
        report.write_text(report.read_text() + "\n")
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

    def test_nonfinite_dc_leaves_intact_unit_in_report(self):
        self.submit("dc", {
            0: {self.uid: {"stdout.log": dc_text(float("inf"))}},
            1: {self.dc_peer: {"stdout.log": dc_text(22e-6)}},
        })
        summary = self.reduce()
        self.assertIn(f"{self.uid}: non-finite DC measurement iqc", summary)
        self.assertIn("Over the 1 valid units", summary)
        self.assertEqual([r["iq_with_ua"] for r in self.csv_rows("dc")], ["22"])

    def test_unusable_startup_trace_leaves_intact_control_in_report(self):
        original = wave_text(self.start).splitlines()
        invalid = (
            ([" ".join(original[0].split()[:-1] + ["v(vref)"]), *original[1:]],
             "unexpected startup trace columns"),
            ([*original[:-1], " ".join(original[-1].split()[:-1])], "expected 7 columns, got 6"),
            ([*original[:1100], " ".join(original[1100].split()[:-1] + ["NaN"]),
              *original[1101:]], "non-finite ssr"),
        )
        for index, (wave, reason) in enumerate(invalid):
            with self.subTest(reason=reason):
                self.submit("seven", {0: {
                    self.start["id"]: {"wave.dat": "\n".join(wave) + "\n"},
                    self.control["id"]: {"wave.dat": wave_text(self.control)},
                }})
                record = f"startup-{index}"
                summary = self.reduce(record, "seven")
                self.assertIn("units with unusable output: 1", summary)
                self.assertIn(reason, summary)
                self.assertEqual([r["core"] for r in self.csv_rows("seven", record)], ["c"])
                waves = (self.here / "records" / f"{record}.waves.sha256").read_text()
                self.assertTrue(waves.rstrip().endswith(self.control["id"]))
                self.assertNotIn(self.start["id"], waves)

    def test_invalid_loop_gain_rows_leave_intact_unit_in_report(self):
        freqs = (10 ** (i / 20) for i in range(201))
        trace_text = "".join(f"{f:g} {60 - i * 0.5:g} {f:g} {-i * 0.65:g}\n"
                             for i, f in enumerate(freqs))
        good = dict.fromkeys(reduce.LG_OUTPUTS, trace_text)
        invalid = (("1 2 3\n", "expected 4 columns, got 3"),
                   ("1 2 1 Inf\n", "non-finite phase"))
        for index, (line, reason) in enumerate(invalid):
            with self.subTest(reason=reason):
                broken = {**good, reduce.LG_OUTPUTS[-1]: trace_text + line}
                self.submit("lg", {0: {self.lg["id"]: broken, self.lg_peer["id"]: good}})
                record = f"lg-{index}"
                self.assertIn(reason, self.reduce(record, "lg"))
                rows = self.csv_rows("lg", record)
                self.assertEqual(len(rows), 9)
                self.assertEqual({r["esr"] for r in rows}, {"0.5"})

    def test_resistor_loaded_loop_requires_a_valid_op_and_complete_traces(self):
        u = unit("p6loop", 2)
        self.request("p6loop", 0, [u["id"]])
        (self.work / run.MANIFEST).unlink()
        run.write_manifest(self.work)
        freqs = [10 ** (i / 20) for i in range(201)]
        ac = "".join(f"{f} {60 - 0.5*i} {f} {-i}\n" for i, f in enumerate(freqs))
        pulse = "".join(f"{i*1e-8} 1.8\n" for i in range(12001))
        dead = "".join(f"{i*1e-8} 0\n" for i in range(12001))
        files = {"stdout.log": "v(vout) = 1.8001\n", "loopgain.dat": ac, "pulse.dat": pulse}
        cases = [({}, None), ({"stdout.log": "v(vout) = -0.4\n"}, "operating point"),
                 ({"loopgain.dat": ac.split("\n", 1)[1]}, "frequency grid"),
                 ({"pulse.dat": pulse.split("\n", 4)[-1]}, "incomplete transient"),
                 ({"pulse.dat": dead}, "differs from the operating point")]
        for i, (override, why) in enumerate(cases):
            self.submit("p6loop", {0: {u["id"]: {**files, **override}}})
            record = f"rload-{i}"
            summary = self.reduce(record, "p6loop")
            if why:
                self.assertIn(why, summary)
                self.assertFalse((self.here / "records" / f"{record}.p6loop.csv").exists())
            else:
                row, = self.csv_rows("p6loop", record)
                self.assertEqual((row["core"], row["rload_ohm"], row["after_pulse_pp_v"]),
                                 ("s2", "36", "0"))
                # The trace crosses through a sample at exactly 0 dB.
                self.assertEqual(row["crossings_0db"], "1")
                self.assertAlmostEqual(float(row["first_ugf_hz"]), 1e6, delta=1)
                self.assertAlmostEqual(float(row["pm_first_deg"]), 60.0)
                self.assertAlmostEqual(float(row["pm_min_deg"]), 60.0)

    def test_loop_gain_without_controls_still_reports(self):
        row = {"core": "ss", "miss": 1}
        row.update(dict.fromkeys(("mos", "res", "temp", "esr", "load", "cout"), 0))
        self.assertIn("unavailable", "\n".join(reduce.lg_summary([row])))

    def test_loop_gain_names_ambiguous_margin_pairs(self):
        row = dict.fromkeys(("mos", "res", "temp", "esr", "load", "cout"), 0)
        row.update(miss=0, pm_min_deg=46.0, gm_db=11.0,
                   dr0014_pm="ambiguous", dr0014_gm="ambiguous")
        summary = reduce.lg_summary([dict(row, core="ss"), dict(row, core="c")])
        self.assertIn("- phase and gain margins both ambiguous on both circuits in 1 of 1 pairs",
                      summary)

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
