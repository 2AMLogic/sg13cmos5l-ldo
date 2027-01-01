"""The committed core keeps the pass-gate clamp and row 1's device rules (#31)."""
import contextlib
import csv
import importlib.util
import io
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from pathlib import Path
from unittest import mock

NETLIST = Path(__file__).resolve().parents[2] / "design/sg13cmos5l/netlist/ldo_core_cmos5l.spice"
MOSFET = re.compile(r"^X\S+ (\S+) (\S+) (\S+) (\S+) (sg13_\w+) w=\S+ l=([\d.]+)u ")


def devices():
    lines = NETLIST.read_text().splitlines()
    return {line.split()[0]: line.split()[1:] for line in lines if line.startswith("X")}


class GateClamp(unittest.TestCase):
    def test_every_mosfet_is_hv_and_long_enough(self):
        found = 0
        for line in NETLIST.read_text().splitlines():
            if " sg13_" not in line:
                continue
            match = MOSFET.match(line)
            self.assertIsNotNone(match, line)
            model, length = match[5], float(match[6])
            self.assertIn(model, ("sg13_hv_nmos", "sg13_hv_pmos"), line)
            self.assertGreaterEqual(length, 0.6 if model.endswith("nmos") else 0.5, line)
            found += 1
        self.assertGreater(found, 10)

    def test_clamp_runs_from_vin_to_the_pass_gate(self):
        dev = devices()
        self.assertEqual(dev["XMpass"][:4], ["VOUT", "EAOUT", "VIN", "VIN"])
        # Diode connected (drain = gate), body at source, in series VIN -> EAOUT.
        node = "VIN"
        for name in ("XMcl1", "XMcl2", "XMcl3"):
            drain, gate, source, body = dev[name][:4]
            self.assertEqual((gate, source, body), (drain, node, node), name)
            node = drain
        self.assertEqual(node, "EAOUT")

    def test_output_stage_pull_down_is_limited(self):
        dev = devices()
        drain = dev["XMn3"][0]
        self.assertEqual(dev["XRclamp"][:2], ["OUT", drain])
        self.assertNotEqual(drain, "OUT")

    def test_damping_bias_uses_a_resistive_feed_and_drawable_nmos(self):
        dev = devices()
        self.assertEqual(dev["XRbias"][:4], ["VDD", "RBG", "VSS", "rhigh"])
        nmos = dev["XMrbd"]
        self.assertEqual(nmos[:5], ["RBG", "RBG", "N1", "VSS", "sg13_hv_nmos"])
        dims = dict(field.split("=", 1) for field in nmos[5:])
        # The pinned SG13CMOS5L nmosHV PCell accepts up to 10 µm per finger.
        self.assertLessEqual(float(dims["w"].removesuffix("u")) / int(dims["ng"]), 10)


class CampaignGrading(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "ldo-cmos5l-gate-clamp/campaign.py"
        spec = importlib.util.spec_from_file_location("gate_clamp_campaign", path)
        cls.campaign = importlib.util.module_from_spec(spec)
        with mock.patch.object(sys, "path", sys.path.copy()), mock.patch.dict(sys.modules):
            # The PVT and soft-start benches both have a run.py and reduce.py.
            sys.modules.pop("run", None)
            sys.modules.pop("reduce", None)
            spec.loader.exec_module(cls.campaign)

    @staticmethod
    def dc_log(peak=3.3, iq=29e-6):
        return "\n".join([
            *(f"vsg_{state} = {peak!r}" for state in ("reg0", "reg1", "reg50", "dis", "short")),
            *(f"vout_{state} = 1.8" for state in ("reg0", "reg1", "reg50", "dis")),
            f"iq_reg0 = {iq!r}", f"iq_reg50 = {iq!r}",
        ])

    def test_dc_stress_limit_is_inclusive_and_current_limit_is_strict(self):
        c = self.campaign
        u = c.units("dc")[0]
        for peak, iq, verdict in ((3.3, 29e-6, "pass"), (3.3000004, 29e-6, "fail"),
                                  (3.3, 30e-6, "fail")):
            with self.subTest(peak=peak, iq=iq):
                self.assertEqual(c.rows_for(u, c.parse(self.dc_log(peak, iq)))[0]["verdict"], verdict)

    @unittest.skipUnless(shutil.which("ngspice"), "ngspice is needed for the measurement regression")
    def test_ngspice_grades_a_peak_between_en_fall_and_settled_disable(self):
        c = self.campaign
        unit = c.units("en")[0]
        fields, windows, vout_at, tstop = c.stimulus(unit)
        self.assertIn(".ic v(vout)=0", fields["IC"])
        self.assertIn("PWL(0 1", fields["SHORT"])
        with tempfile.TemporaryDirectory() as tmp:
            deck = Path(tmp) / "precision.spice"
            for peak, verdict in ((3.3, "pass"), (3.3000004, "fail")):
                with self.subTest(peak=peak):
                    deck.write_text(f"""* Peak in the old 700–850 us gap
Vout vout 0 dc 0
.control
set numdgt=17
tran 0.5u {tstop!r}
let vsg = {peak!r} * ((time >= 775e-6) & (time <= 776e-6))
let tend = time[length(time) - 1]
print tend
{c.meas_lines(windows, vout_at)}
.endc
.end
""")
                    proc = subprocess.run(["ngspice", "-b", str(deck)], capture_output=True,
                                          text=True, check=True, timeout=15)
                    got = c.parse(proc.stdout)
                    rows = {r["state"]: r for r in c.rows_for(unit, got)}
                    self.assertEqual(rows["en_fall"]["verdict"], verdict)
                    self.assertEqual(rows["en_fall"]["peak_vsg_v"], peak)
                    self.assertTrue(775e-6 <= rows["en_fall"]["t_peak_s"] <= 776e-6)
                    got["vomax_before_enable"] = 0.09155
                    with self.assertRaisesRegex(ValueError, "VOUT before enable"):
                        c.rows_for(unit, got)

    def test_refine_record_fails_for_unresolved_subrating_peaks(self):
        c = self.campaign
        unit = dict(id="refined", of="fine", cout=0.33e-6)
        fine = dict(id="refined", state="step_down", stimulus="step", peak_vsg_v=0.819150)
        coarse = dict(fine, id="fine", peak_vsg_v=2.518902)
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            (work / "wave.dat").write_text("time vin en vout gate\n")
            fine_result = ([unit], [fine], {}, [], {"refined": (work / "stdout.log", [], [])})
            coarse_result = ([], [coarse], {}, [], {})
            with mock.patch.object(c, "RECORDS", work), mock.patch.object(
                c, "collect", side_effect=[fine_result, coarse_result]
            ), mock.patch.object(c, "provenance", return_value={"netlist_sha256": "n", "pdk_version": "p"}):
                with contextlib.redirect_stdout(io.StringIO()):
                    code = c.conv_record([work], "test", [([work], ["conv"])], "refine")
            self.assertNotEqual(code, 0)
            self.assertIn("Unresolved timestep or phase bounds: 1", (work / "test.refine.summary.md").read_text())

    def test_a_later_selection_cannot_replace_a_staged_one(self):
        c = self.campaign
        first = [dict(u, prior_peaks_v={"step_up": 2.0}) for u in c.units("step")[:2]]
        second = [dict(c.units("step")[2], prior_peaks_v={"step_up": 1.0})]
        with tempfile.TemporaryDirectory() as tmp:
            here = Path(tmp)
            chosen = here / "refine_select.json"
            with mock.patch.object(c, "HERE", here):
                work = here / "work"
                work.mkdir()
                (work / c.SELECTION).write_text(json.dumps({"refine": first}))
                (work / "provenance.json").write_text(json.dumps({"netlist_sha256": "n"}))
                c.ss.write_manifest(work)
                # An interleaved run overwrites the checkout-wide file.
                for later in (second, []):
                    chosen.write_text(json.dumps(later))
                    wanted, rows, bad, _, _ = c.collect([work], ["refine"])
                    self.assertEqual([u["of"] for u in wanted], [u["id"] for u in first])
                    self.assertEqual((rows, len(bad)), ([], 2))
                    self.assertEqual(wanted[0]["prior_peaks_v"], {"step_up": 2.0})
                other = here / "other"
                other.mkdir()
                (other / c.SELECTION).write_text(json.dumps({"refine": second}))
                c.ss.write_manifest(other)
                with self.assertRaisesRegex(SystemExit, "different refine selections"):
                    c.collect([work, other], ["refine"])
                (work / c.SELECTION).write_text(json.dumps({"refine": second}))
                with self.assertRaisesRegex(SystemExit, "changed since stage"):
                    c.collect([work], ["refine"])

    def test_interleaved_selections_before_staging_keep_their_own_units(self):
        c = self.campaign
        full = [dict(u, prior_peaks_v={}) for u in c.units("step")[:3]]
        baseline = [dict(u, prior_peaks_v={}) for u in c.units("base")[:1]]
        pdk = SimpleNamespace(version="pin", osdi=[], model_closure=lambda: [], file_hashes=lambda: {})
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(
            c.pdk_mod, "find_pdk", return_value=pdk
        ), mock.patch.object(c.toolchain, "load_pins", return_value={"pdk_version": "pin"}):
            root = Path(tmp)
            c.write_selection(root / "full.json", "winners", full)
            # A second run selects before the first one stages.
            with self.assertRaisesRegex(SystemExit, "its own file"):
                c.write_selection(root / "full.json", "winners", baseline)
            c.write_selection(root / "baseline.json", "winners", baseline)
            for name, chosen in (("full", full), ("baseline", baseline)):
                with contextlib.redirect_stdout(io.StringIO()):
                    c.stage(root / name, ["winners"], selection_files=[root / f"{name}.json"])
                wanted, _, _, _, _ = c.collect([root / name], ["winners"])
                self.assertEqual([u["of"] for u in wanted], [u["id"] for u in chosen])
            with self.assertRaisesRegex(SystemExit, "--selection"):
                c.stage(root / "unnamed", ["winners"])
            with self.assertRaisesRegex(SystemExit, "does not take"):
                c.stage(root / "wrong", ["conv"], selection_files=[root / "full.json"])

    def test_records_name_the_model_build(self):
        lines = self.campaign.model_lines({"file_sha256": {"osdi/a.osdi": "abc", "x.lib": "def"}})
        self.assertEqual(lines, ["- `a.osdi` sha256: `abc`",
                                 "- OpenVAF-Reloaded: not recorded; `--target-cpu`: not recorded"])

    def test_phase_bounds_grade_the_entire_grid_and_replay_the_winning_phase(self):
        c = self.campaign
        parent = c.units("step")[0]
        chosen = [dict(parent, id=f"bounds-{level}", of=parent["id"], dt=dt,
                       bound_state="step_up", period=0.0, edge_delay=delay, recorded_v=2.0,
                       phase=index, phases=count)
                  for level, dt, index, count, delay in c.phase_grid(0.0)]
        cases = (
            ("covered", (2.0, 2.001, 2.003), None, None, "pass"),
            ("coarse_max", (2.004, 2.000, 2.001), None, None, "pass"),
            ("over_rating", (2.7, 2.7, 3.31), None, None, "observed peak over rating"),
            ("over_allowance", (3.296, 3.295, 3.294), None, None, "upper estimate exceeds rating"),
            ("replay_over_rating", (2.0, 2.0, 2.0), None, 3.31, "replay peak 3.310000000 V exceeds rating"),
            ("replay_mismatch", (2.0, 2.0, 2.0), None, 2.001, "replay peak or time differs"),
            ("replay_over_allowance", (3.295, 3.295, 3.295), None, 3.295000002,
             "replay peak plus allowance exceeds rating"),
            ("unresolved", (2.0, 2.0, 2.01), None, None, "unresolved at the finest level"),
            ("uncovered", (1.9, 1.9, 1.9), None, None, "original sample exceeds"),
            ("missing", (2.0, 2.0, 2.0), 2, None, "incomplete phase grid"),
        )
        for name, values, missing, wave_override, verdict in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                work, records = root / "staged", root / "records"
                work.mkdir()
                records.mkdir()
                digest = c.ss.sha256(c.NETLIST)
                source = {"netlist_sha256": digest, "pdk_version": "p"}
                evidence = dict(source, models={}, source="winners", ngspice_major=47,
                                edges={"step_up": {"parent": parent["id"], "recorded_v": 2.0,
                                                   "period_s": 0.0, "samples": []}})
                shutil.copyfile(c.NETLIST, work / "core.spice")
                (work / c.BOUND_EVIDENCE).write_text(json.dumps(evidence))
                for u in chosen:
                    (work / f"{u['id']}.spice").write_text("* deck\n* no waveform\n.end\n")
                c.ss.write_manifest(work)
                earlier = records / f"{name}.bounds.csv"
                earlier.write_text("refinement record\n")
                bad = {chosen[missing]["id"]: "no completed result"} if missing is not None else {}
                rows = [dict(id=u["id"], state=state, peak_vsg_v=pk, t_peak_s=2e-4)
                        for u, pk in zip(chosen, values) if u["id"] not in bad
                        for state in ("event", "envelope")]

                def trace_run(u, inputs, directory, deck):
                    self.assertIn(c.WRDATA, deck)
                    directory.mkdir()
                    peak = values[int(u["id"][-1])] if wave_override is None else wave_override
                    (directory / "wave.dat").write_text(
                        " ".join(c.WAVE_HEADER) + f"\n0 0 0 0 0\n0.0002 {peak} 0 0 0\n0.0004 0 0 0 0\n")
                    return [r for r in rows if r["id"] == u["id"]]

                with mock.patch.object(c, "RECORDS", records), mock.patch.object(
                    c, "collect", return_value=(chosen, rows, bad, [], {})
                ), mock.patch.object(c, "provenance", return_value=source), mock.patch.object(
                    c, "trace_run", side_effect=trace_run
                ) as replay, mock.patch.object(c, "local_ngspice_major", return_value=47), \
                        contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(c.bounds_record([work], name, root / "scratch"), int(verdict != "pass"))
                summary = (records / f"{name}.bounds.summary.md").read_text()
                self.assertIn(verdict, summary)
                self.assertEqual(earlier.read_text(), "refinement record\n")
                with (records / f"{name}.edge-bounds.csv").open() as out:
                    measurements = list(csv.DictReader(out))
                self.assertEqual(len(measurements), 3 - len(bad))
                if verdict == "pass":
                    self.assertEqual(replay.call_args.args[0]["id"], chosen[values.index(max(values))]["id"])
                    self.assertIn(f"{max(values) + c.CONV_TOL:.6f}", summary)
                    self.assertEqual(len(list(records.glob("*.bounds-traces/*.gz"))), 1)
                else:
                    self.assertEqual(list(records.glob("*.bounds-traces/*.gz")), [])
                if name == "over_rating":
                    self.assertEqual(measurements[-1]["verdict"], "fail")

    def test_phase_period_survives_removal_of_selector_inputs_and_binds_model_files(self):
        c = self.campaign
        parent = c.units("en")[0]
        source_record = (
            f"- netlist sha256: `{c.ss.sha256(c.NETLIST)}`\n"
            f"| en_fall | `{parent['id']}` | `grid` | 2.0 | 1.0 | 600 | [trace](example.gz) |\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            model = root / "example.osdi"
            model.write_text("first model")
            pdk = SimpleNamespace(version="p", osdi=[model], model_closure=lambda: [],
                                  file_hashes=lambda: {"osdi/example.osdi": c.ss.sha256(model)})
            summary = root / "winners.md"
            summary.write_text(source_record)

            def trace_run(u, inputs, directory, deck):
                directory.mkdir()
                # Thirty microseconds of settled, two-microsecond ripple.
                samples = [f"{i * 1e-7:.12g} 3.3 0 {1.8 + 0.02 * math.sin(i * math.pi / 10):.12g} 2\n"
                           for i in range(5695, 6001)]
                (directory / "wave.dat").write_text(" ".join(c.WAVE_HEADER) + "\n" + "".join(samples))

            with mock.patch.object(c.pdk_mod, "find_pdk", return_value=pdk), mock.patch.object(
                c.toolchain, "load_pins", return_value={"pdk_version": "p"}
            ), mock.patch.object(c, "trace_run", side_effect=trace_run), mock.patch.object(
                c, "local_ngspice_major", return_value=47
            ), contextlib.redirect_stdout(io.StringIO()):
                chosen, evidence = c.select_bounds(summary, root / "selector")
                self.assertEqual(len(chosen), 28)
                self.assertAlmostEqual(evidence["edges"]["en_fall"]["period_s"], 2e-6)
                selection = root / "selection.json"
                c.write_selection(selection, "bounds", chosen, evidence)
                work = root / "staged"
                build = {"openvaf": "release", "target_cpu": "test"}
                c.stage(work, ["bounds"], selection_files=[selection], model_build=build)
                (root / "selector").rename(root / "moved")
                selection.rename(root / "moved.json")
                _, files = c.ss.verify(work)
                staged = c.staged_bound_evidence(work, files)
                self.assertEqual(c.bound_groups(chosen, staged)["en_fall"], chosen)
                self.assertEqual(staged, evidence)
                retry = root / "retry"
                c.stage(retry, ["bounds"], done=[work])
                self.assertEqual(c.staged_bound_evidence(retry, c.ss.verify(retry)[1]), staged)
                self.assertEqual(c.provenance([work, retry])["model_build"], build)
                model.write_text("other model")
                with self.assertRaisesRegex(SystemExit, "different netlist or model build"):
                    c.stage(root / "other", ["bounds"], selection_files=[root / "moved.json"])
                # A stage using another model cannot borrow the measured period.
                (work / "osdi/example.osdi").write_text("other model")
                with self.assertRaisesRegex(SystemExit, "changed since stage"):
                    c.ss.verify(work)

    def test_winner_peaks_reach_the_edge_sweep_unrounded(self):
        c = self.campaign
        parent = c.units("step")[0]
        unit = dict(parent, id=f"winners-{parent['id']}", of=parent["id"], source="grid.summary.md",
                    netlist_sha256=c.ss.sha256(c.NETLIST))
        source = {"netlist_sha256": unit["netlist_sha256"], "pdk_version": "p"}
        # A replay over the rating, and a grid peak that only fails unrounded.
        for grid, replay in ((2.7, 3.31), (3.2950004, 2.7)):
            with self.subTest(grid=grid, replay=replay), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / "wave.dat").write_text("wave\n")
                wanted = [dict(unit, prior_peaks_v={"step_up": grid})]
                rows = [dict(id=unit["id"], state="step_up", peak_vsg_v=replay, t_peak_s=1e-4)]
                found = {unit["id"]: (root / "stdout.log", [], [])}
                pdk = SimpleNamespace(version="p", osdi=[], model_closure=lambda: [])
                with mock.patch.object(c, "RECORDS", root / "records"), mock.patch.object(
                    c, "collect", return_value=(wanted, rows, {}, [], found)
                ), mock.patch.object(c, "provenance", return_value=source), mock.patch.object(
                    c.pdk_mod, "find_pdk", return_value=pdk
                ), mock.patch.object(c, "local_ngspice_major", return_value=47), \
                        contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(c.winners_record([root], "r"), 1)
                    summary = root / "records/r.winners.summary.md"
                    summary.write_text(summary.read_text()
                                       + f"- netlist sha256: `{unit['netlist_sha256']}`\n")
                    chosen, evidence = c.select_bounds(summary, root / "selector")
                saved = evidence["edges"]["step_up"]
                self.assertEqual((saved["grid_v"], saved["replay_v"]), (grid, replay))
                self.assertEqual({u["recorded_v"] for u in chosen}, {max(grid, replay)})
                self.assertFalse(c.phase_bounds.compare_grids(
                    [2.0], [2.0], c.CONV_TOL, c.LIMIT, saved["recorded_v"])[-1])

    def test_rounded_winner_records_keep_the_grid_table_precision(self):
        c = self.campaign
        summary = c.RECORDS / "20261231-1855-doctor36.winners.summary.md"
        peaks = c.winner_peaks(summary)
        picked = c.select_winners(c.RECORDS / "20261231-1711.dc-en-step-cc-base.summary.md")
        exact = {(s, u["id"]): v for u in picked for s, v in u["prior_peaks_v"].items()}
        for key, (grid, _) in peaks.items():
            self.assertEqual(grid, exact[key])

    def test_phase_maximum_of_each_state_is_saved_as_a_waveform(self):
        c = self.campaign
        parent = c.units("step")[0]
        unit = dict(parent, id="refine-x", of=parent["id"])
        fields = ("id", "state", "period_s", "dt_s", "phase", "phases", "delay_s",
                  "event_peak_v", "event_time_s", "envelope_v", "envelope_time_s")
        for traced, missed in ((2.71, 0), (2.6, 1)):
            with self.subTest(traced=traced), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                table = root / "t.bounds.csv"
                with table.open("w", newline="") as f:
                    out = csv.writer(f)
                    out.writerow(fields)
                    out.writerow(("refine-x", "step_up", 0, 3.125e-8, 0, 1, 0, 2.6, 2e-4, 2.6, 2e-4))
                    out.writerow(("refine-x", "step_up", 0, 1.953125e-9, 0, 1, 0, 2.71, 2e-4, 2.71, 2e-4))

                def trace_run(u, inputs, directory, deck):
                    self.assertEqual(u["dt"], 1.953125e-9)
                    directory.mkdir(parents=True)
                    (directory / "wave.dat").write_text(
                        " ".join(c.WAVE_HEADER) + f"\n0 0 0 0 0\n0.0002 {traced} 0 0 0\n0.0004 0 0 0 0\n")

                with mock.patch.object(c, "RECORDS", root), mock.patch.object(
                    c, "trace_run", side_effect=trace_run
                ), mock.patch.object(c.pdk_mod, "find_pdk"), mock.patch.object(
                    c, "render", return_value=("deck", [])
                ):
                    lines, failed = c.phase_traces([unit], root, "r", table, root / "scratch")
                self.assertEqual(failed, missed)
                self.assertEqual(len(list(root.glob("r.phase-traces/*.gz"))), 1 - missed)
                self.assertIn("2.715000", "\n".join(lines))

    def test_state_winners_come_from_the_record_and_keep_the_original_step(self):
        c = self.campaign
        summary = next(c.RECORDS.glob("20261231-1711.dc-*.summary.md"))
        picked = c.select_winners(summary)
        states = {s: (u["id"], v) for u in picked for s, v in u["prior_peaks_v"].items()}
        self.assertEqual(states["short_apply"][0], "en-en-ss-bcs--40c-363-i0-c4700-e500")
        self.assertAlmostEqual(states["short_apply"][1], 3.112798, places=6)
        self.assertEqual(set(states), {*c.WINDOWS["en"], *c.WINDOWS["step"], "whole"})
        for u, staged in zip(picked, c.units("winners", picked)):
            self.assertEqual((staged["dt"], staged["cc"], staged["wave"]), (u["dt"], u["cc"], True))

    def test_one_supply_shard_is_incomplete_and_bad_digest_rejects_its_unit(self):
        c = self.campaign
        points = [u for u in c.units("dc") if u["vin"] == c.VINS[0]]
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            request = "dc.0.request.json"
            (work / request).write_text(json.dumps({"decks": [{"id": u["id"]} for u in points]}))
            (work / "provenance.json").write_text(json.dumps({"netlist_sha256": "netlist"}))
            c.ss.write_manifest(work)
            manifest, _ = c.ss.verify(work)
            attempt = work / c.ss.LOCAL_KLT / "dc.attempt"
            unit_reports = []
            for u in points:
                uid = u["id"]
                report_dir = attempt / "results/dc.0.request"
                output = report_dir / uid / "stdout.log"
                output.parent.mkdir(parents=True)
                output.write_text(self.dc_log())
                unit_reports.append(dict(id=uid, exit_code=0, stdout=f"{uid}/stdout.log",
                                         stdout_sha256=c.ss.sha256(output)))
            report = report_dir / "report.json"
            report.write_text(json.dumps(dict(backend="local-parallel", environment={}, units=unit_reports)))
            (attempt / c.ss.RECEIPT).write_text(json.dumps(dict(manifest=manifest,
                                                               reports={request: c.ss.sha256(report)})))
            wanted, rows, bad, _, _ = c.collect([work], ["dc"])
            self.assertEqual((len(wanted), len(rows), len(bad)), (135, 225, 90))
            output.write_text(self.dc_log(3.3000004))
            _, rows, bad, _, _ = c.collect([work], ["dc"])
            self.assertEqual((len(rows), len(bad)), (220, 91))
            self.assertIn("sha256 differs", bad[points[-1]["id"]])


if __name__ == "__main__":
    unittest.main()
