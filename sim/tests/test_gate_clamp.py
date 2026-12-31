"""The committed core keeps the pass-gate clamp and row 1's device rules (#31)."""
import contextlib
import importlib.util
import io
import json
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

    def test_phase_bound_fails_on_a_missing_run_and_an_uncovered_sample(self):
        c = self.campaign
        parent = c.units("step")[0]
        chosen = [dict(parent, id=f"bounds-{level}", of=parent["id"], dt=dt, bound_state="step_up",
                       period=0.0, edge_delay=0.0, recorded_v=2.0, netlist_sha256="n",
                       pre_trace="pre.dat") for level, (dt, _) in enumerate(c.BOUND_LEVELS)]
        cases = (("covered", chosen, {}, 2.0, 0), ("uncovered", chosen, {}, 1.9, 1),
                 ("missing", chosen, {"bounds-1": "no completed result"}, 2.0, 1))
        for name, wanted, bad, peak, expected in cases:
            rows = [dict(id=u["id"], state=state, peak_vsg_v=peak, t_peak_s=1e-4)
                    for u in wanted if u["id"] not in bad for state in ("event", "envelope")]
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)

                def trace_run(u, inputs, directory):
                    directory.mkdir()
                    (directory / "wave.dat").write_text("header\n")
                    return rows[-1:] or [dict(peak_vsg_v=peak, t_peak_s=1e-4)]

                with mock.patch.object(c, "RECORDS", work), mock.patch.object(
                    c, "collect", return_value=(wanted, rows, bad, [], {})
                ), mock.patch.object(c, "provenance", return_value={"netlist_sha256": "n", "pdk_version": "p"}
                ), mock.patch.object(c, "trace_run", trace_run), mock.patch.object(
                    c, "local_ngspice_major", return_value=47
                ), mock.patch.object(c.phase_bounds, "ripple_period", return_value=0.0
                ), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(c.bounds_record([work], name, work / "scratch"), expected)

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
