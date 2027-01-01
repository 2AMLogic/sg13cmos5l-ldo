"""The row 14 grid (#27): complete axes, and no pass without complete evidence."""

import io
import json
import math
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
import tempfile
import unittest
from contextlib import redirect_stdout
from threading import Barrier, Event
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM / "ldo-cmos5l-pvt-sweep"))
sys.path.insert(0, str(SIM))

import row14  # noqa: E402
import row14_side  # noqa: E402

GOOD_OP = {"vout": 1.798, "fb": 1.1987, "eaout": 2.6, "iload": 1e-3, "iq": 2e-5}


def write_trace(path, gain_db, phase_deg, rows=row14.N_FREQ):
    path.write_text("".join(
        f"{f} {gain_db(f)} {f} {phase_deg(f)}\n" for f in row14.frequencies()[:rows]))


class Row14(unittest.TestCase):
    def test_grid_is_2430_unique_points(self):
        keys = {(c, p) for c in row14.corners() for p in row14.points()}
        self.assertEqual(len(keys), 2430)
        self.assertEqual(len(row14.corners()) * len(row14.points()), 2430)

    def test_operating_point_checks(self):
        self.assertTrue(row14.op_ok(GOOD_OP, 3.3, 1e-3))
        self.assertFalse(row14.op_ok(GOOD_OP, 3.3, 50e-3))        # wrong load
        self.assertFalse(row14.op_ok(dict(GOOD_OP, vout=1.7), 3.3, 1e-3))
        self.assertFalse(row14.op_ok(dict(GOOD_OP, eaout=3.3), 3.3, 1e-3))

    def test_stability_summary_exposes_the_dc_load_shift_and_dropout_baseline(self):
        nominal = dict(set="nominal", mos="ss", res="bcs", temp_c=125, vin_v=3.30,
                       cout_f=0.33e-6, esr_ohm=0, verdict="pass", pm_deg=60, gm_db=20,
                       inner_max_db=-20, unity_crossings_hz_margindeg="1e3:60",
                       critical_crossings_hz_gaindb="", ceiling_gain_db=-90,
                       ceiling_non_increasing=1)
        rows = [dict(nominal, id="no-load", load_a=0, vout=1.82309, iq=2.7e-5),
                dict(nominal, id="full-load", load_a=0.05, vout=1.76580, iq=30e-6)]
        report = row14.summarize(rows)
        self.assertIn("worst 57.29 mV. 1/1 measured corners", report)
        self.assertIn("dropout baselines outside 1.8 V +-1 %: 1/1", report)
        self.assertIn("30.000 uA. 1/1 at or above 30 uA", report)

    def test_scoring(self):
        with tempfile.TemporaryDirectory() as tmp:
            unit = Path(tmp)
            # one pole at 10 Hz, 60 dB: 90 deg of margin
            gain = lambda f: 60 - 10 * __import__("math").log10(1 + (f / 10) ** 2)
            phase = lambda f: -__import__("math").degrees(__import__("math").atan(f / 10))
            write_trace(unit / "outer_00.dat", gain, phase)
            write_trace(unit / "inner_00.dat", lambda f: -20.0, lambda f: 0.0)
            ops = {0: dict(GOOD_OP, iload=0.0)}
            corner = ("tt", "typ", 27, 3.3)
            row, _ = row14.score(corner, 0, unit, unit, ops, "sense")
            self.assertEqual(row["verdict"], "pass")
            self.assertEqual(row14.score(corner, 0, unit, unit, {}, "sense")[0]["verdict"], "invalid")
            self.assertEqual(row14.score(corner, 0, unit, None, ops, "sense")[0]["verdict"], "invalid")
            write_trace(unit / "inner_00.dat", lambda f: 1.0, lambda f: 0.0)
            self.assertEqual(row14.score(corner, 0, unit, unit, ops, "sense")[0]["verdict"], "unresolved")
            write_trace(unit / "outer_00.dat", gain, phase, rows=row14.N_FREQ - 1)
            self.assertEqual(row14.score(corner, 0, unit, unit, ops, "sense")[0]["verdict"], "invalid")

    def test_local_resistive_feedback_requires_dc_phase_and_matched_operating_point(self):
        import math
        corner = ("tt", "typ", 27, 3.3)
        with tempfile.TemporaryDirectory() as tmp:
            unit = Path(tmp)
            gain = lambda f: 40 - 10 * math.log10(1 + (f / 100) ** 2)
            phase = lambda f: -math.degrees(math.atan(f / 100))
            write_trace(unit / "outer_00.dat", gain, phase)
            path = unit / "inner_00.dat"
            write_trace(path, gain, phase)
            swept = path.read_text()
            prefix = "".join(f"{f} {gain(f)} {f} {phase(f)}\n"
                             for f in (row14.F_LO * i / 10 for i in range(11)))
            path.write_text(prefix + swept)
            ops = {0: dict(GOOD_OP, iload=0)}
            def scored(local_ops):
                return row14.score(corner, 0, unit, unit, ops, "resistive-miller", local_ops)[0]
            self.assertEqual(scored(ops)["verdict"], "pass")
            self.assertEqual(scored({0: dict(ops[0], vout=1.81)})["verdict"], "invalid")
            path.write_text("0 40 0 180\n" + (prefix + swept).split("\n", 1)[1])
            self.assertEqual(scored(ops)["inner_ok"], 0)

    @unittest.skipUnless(shutil.which("ngspice"), "ngspice is needed for the AC deck")
    def test_outer_ratio_resolves_gain_below_the_double_injection_noise_floor(self):
        version = subprocess.check_output(["ngspice", "--version"], text=True)
        if "KLU" not in version:
            self.skipTest("ngspice with KLU is needed for the stopband regression")
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            deck = work / "ports.spice"
            # At very high frequency this drops below -300 dB. The resistor
            # and capacitor on each port contribute to the loaded result.
            admittance = 1e-3 + 1j * (2 * math.pi * 1e10 * 1e-12)
            expected = 1e-17 / (2 * admittance)
            deck.write_text("\n".join([
                "* Analytic loaded loop with nonzero forward and reverse transfer",
                ".options klu", "Ra FB 0 1k", "Rb FBAMP 0 1k", "Ca FB 0 1p", "Cb FBAMP 0 1p",
                "Ga FB 0 FBAMP 0 2e-17", "Gb FBAMP 0 FB 0 1e-17",
                "Ldc FB FBAMP 1e10", "Iport1 0 FB dc 0 ac 1", "Iport2 0 FBAMP dc 0 ac 0",
                ".control", "set numdgt=12", *row14.outer_return_ratio(),
                "wrdata loop.dat real(lg) imag(lg)", ".endc", ".end", "",
            ]))
            result = subprocess.run(["ngspice", "-b", deck.name], cwd=work,
                                    capture_output=True, text=True, timeout=15)
            path = work / "loop.dat"
            self.assertTrue(path.is_file(), result.stdout + result.stderr)
            _, real, _, imag = map(float, path.read_text().splitlines()[-1].split())
            self.assertAlmostEqual(complex(real, imag) / expected, 1.0, places=8)

    def test_inner_loop_preserves_the_clamp_resistor_and_drain(self):
        for netlist, method in ((row14_side.CLAMPED_BASELINE, "clamped-miller"),
                                (row14.run.NETLIST, "ac-damped-miller")):
            with self.subTest(method=method):
                source = netlist.read_text()
                self.assertEqual(row14.inner_method(source), method)
                transformed = row14.inner_netlist(source, method)
                self.assertIn("XMn3 N3D G1G VSS VSS sg13_hv_nmos", transformed)
                self.assertEqual(transformed.replace(
                    "Vbr G1 G1X 0\nVsn G1X G1G 0\nXMn3 N3D G1G ", "XMn3 N3D G1 "), source)
                deck, _ = row14.render("inner", ("tt", "typ", 27, 3.3), netlist,
                                       SimpleNamespace(osdi=[]), 0.0, method)
                hold = ("Ehold FBAMP 0 xdc.fb 0 1" if method == "clamped-miller"
                        else "Lopen FB FBAMP 1e9\nCopen FBAMP 0 1")
                self.assertIn(hold, deck)
                self.assertIn("let iq = -i(vin) - i(vload)", deck)

    def test_side_screen_requires_both_psrr_targets_at_each_point(self):
        for low, high in ((50, 21), (51, 20), (51, 18.7)):
            self.assertTrue(row14_side.psrr_violation(low, high))
        self.assertFalse(row14_side.psrr_violation(50.01, 20.01))

    def test_stage_refuses_a_used_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "out").mkdir()
            with self.assertRaises(SystemExit):
                row14.claim_stage_directory(Path(tmp))

    def test_concurrent_stagers_cannot_both_claim_an_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp) / "shared"
            barrier = Barrier(2)
            iterdir = Path.iterdir

            def see_same_empty_directory(path):
                seen = tuple(iterdir(path))
                if path == work:
                    barrier.wait(timeout=5)
                return iter(seen)

            pdk = SimpleNamespace(version="test", osdi=[], model_closure=lambda: [],
                                  file_hashes=lambda: {})

            def stage(cc):
                try:
                    row14.stage(work, cc)
                except SystemExit:
                    return None
                return cc

            with (patch.object(Path, "iterdir", see_same_empty_directory),
                  patch.object(row14.pdk_mod, "find_pdk", return_value=pdk),
                  patch.object(row14.toolchain, "load_pins", return_value={"pdk_version": "test"}),
                  patch.object(row14, "corners", return_value=[("tt", "typ", 27, 3.3)])):
                with ThreadPoolExecutor(max_workers=2) as executor:
                    completed = [cc for cc in executor.map(stage, (1.0, 0.8)) if cc is not None]
            self.assertEqual(len(completed), 1)
            self.assertEqual(json.loads((work / "provenance.json").read_text())["cc_scale"],
                             completed[0])
            expected = row14.run.scale_cc_width(row14.run.NETLIST.read_text(), completed[0])
            self.assertEqual((work / "outer.spice").read_text(), expected)
            self.assertEqual((work / "inner.spice").read_text(),
                             row14.inner_netlist(expected, row14.inner_method(expected)))

    def test_shared_record_publication_is_atomic_and_append_only(self):
        for kind in ("row14", "row14-side"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                records = Path(tmp)
                dest = records / f"trial.{kind}"
                started, finish = Event(), Event()

                def first_writer():
                    with row14.record_bundle(records, "trial", kind) as bundle:
                        (bundle / "csv").write_text("first")
                        started.set()
                        self.assertTrue(finish.wait(5))
                        (bundle / "provenance").write_text("first")

                with ThreadPoolExecutor(max_workers=1) as executor:
                    active = executor.submit(first_writer)
                    try:
                        self.assertTrue(started.wait(5))
                        self.assertFalse(dest.exists())
                        with self.assertRaisesRegex(SystemExit, "being published"):
                            with row14.record_bundle(records, "trial", kind):
                                self.fail("two simultaneous publishers")
                    finally:
                        finish.set()
                    active.result()
                self.assertEqual({p.name: p.read_text() for p in dest.iterdir()},
                                 {"csv": "first", "provenance": "first"})
                with self.assertRaisesRegex(SystemExit, "append-only"):
                    with row14.record_bundle(records, "trial", kind):
                        self.fail("reused ID")

    def test_publication_failure_allows_retry_and_preserves_legacy_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            records = Path(tmp)
            with self.assertRaises(OSError):
                with row14.record_bundle(records, "retry", "row14") as bundle:
                    (bundle / "partial").touch()
                    raise OSError("compression failed")
            self.assertFalse((records / "retry.row14").exists())
            with row14.record_bundle(records, "retry", "row14") as bundle:
                self.assertEqual(list(bundle.iterdir()), [])
                (bundle / "complete").touch()
            self.assertTrue((records / "retry.row14" / "complete").is_file())
            (records / "old.row14.csv").touch()
            with self.assertRaisesRegex(SystemExit, "append-only"):
                with row14.record_bundle(records, "old", "row14"):
                    self.fail("overwrote historical flat record")

    def test_side_measurements_match_the_deck_and_are_finite(self):
        for esr in row14.run.ESRS:
            rows = []
            for j, (_, cap_esr) in enumerate(row14_side.CAPS):
                if esr == cap_esr:
                    rows.append(f"ROW step {j} 1 2 3 4 5 6 7 8 9 0.0005")
                    rows.extend(f"ROW psrr {i} {j} 10 20" for i in range(3))
            if esr == 0:
                rows += ["ROW off 0", "ROW en 1 2 0.0041", "GATE off x.gs 0", "GATE edges x.gs 3.63"]
                rows += [f"ROW dc {i} 1.8 {load} 2e-5" for i, load in enumerate(row14.run.LOADS)]
            log = "\n".join(rows)
            self.assertEqual(len(row14_side.measurements(log, esr, ["x.gs"])), len(rows))
            # An interrupted transient still reports finite minima and maxima.
            short = [log.replace("9 0.0005", "9 0.00033501", 1)]
            if esr == 0:
                short.append(log.replace("ROW en 1 2 0.0041", "ROW en 1 2 0.00401"))
            for bad in short:
                with self.assertRaisesRegex(ValueError, "transient ended before"):
                    row14_side.measurements(bad, esr, ["x.gs"])
            for bad in (log.replace(rows[1], rows[2]), log.replace(rows[0], ""),
                        log.replace(rows[0], rows[0] + " 6"),
                        log.replace(rows[0], "ROW unknown 0"),
                        log.replace(rows[1], rows[1].replace("10 20", "inf 20")),
                        log.replace(rows[2], rows[2].replace("10 20", "10 --"))):
                with self.assertRaises(ValueError):
                    row14_side.measurements(bad, esr, ["x.gs"])
            if esr == 0:
                with self.assertRaisesRegex(ValueError, "unexpected DC load current"):
                    row14_side.measurements(log.replace("ROW dc 2 1.8 0.05", "ROW dc 2 1.8 0.02"), esr, ["x.gs"])
                for original in ("GATE off x.gs 0", "GATE edges x.gs 3.63",
                                 "ROW off 0", "ROW en 1 2 0.0041"):
                    for invalid in ("nan", "-inf", "1e999"):
                        bad = log.replace(original, original.rsplit(" ", 1)[0] + " " + invalid)
                        with self.assertRaises(ValueError):
                            row14_side.measurements(bad, esr, ["x.gs"])

    def test_added_device_gate_stress_checks_each_terminal_and_state(self):
        corner = "tt-typ-27c-363"
        inherited = "xmen.gs"
        added = "xamp.xmrbp"
        rows = [
            ["pre", corner, 3.63, "gate", "edges", inherited, "3.63"],
            ["new", corner, 3.63, "gate", "edges", inherited, "3.63"],
            ["new", corner, 3.63, "gate", "off", f"{added}.gs", "3.3"],
            ["new", corner, 3.63, "gate", "off", f"{added}.gd", "3.3424"],
            ["new", corner, 3.63, "gate", "edges", f"{added}.gd", "3.47547"],
            ["new", corner, 3.63, "gate", "edges", f"{added}.gb", "3.30001"],
        ]
        report, failures = row14_side.new_gate_stress(rows, {inherited})
        self.assertEqual(failures, 3)
        for pair, state, value, count in (
            ("gs", "off", "3.3", 0), ("gd", "off", "3.3424", 1),
            ("gd", "edges", "3.47547", 1), ("gb", "edges", "3.30001", 1),
        ):
            self.assertIn(f"| {added}.{pair} | {state} | {value} | {corner} | {count}/1 |", report)
        self.assertNotIn(inherited, "\n".join(report))

    def test_load_step_violations_check_peak_and_the_entire_recovery_window(self):
        self.assertEqual(row14_side.step_violations(
            1.8, 1.65, 1.95, 1.782, 1.818, 1.8), (False, False))
        self.assertEqual(row14_side.step_violations(
            1.8, 1.59163, 1.9, 1.75385, 1.88762), (True, True))
        self.assertEqual(row14_side.step_violations(
            1.8, 1.7, 1.95, 1.8, 1.8, 1.819), (False, True))
        self.assertEqual(row14_side.step_violations(
            1.8, 1.7, 1.951, 1.8, 1.8, 1.8), (True, False))

    @unittest.skipUnless(shutil.which("ngspice"), "ngspice not installed")
    def test_load_step_measurements_see_both_polarities_on_both_edges(self):
        """A 200 mV rise while loaded and dip after release both recover early."""
        netlist = row14_side.run.NETLIST
        deck = row14_side.render("new", netlist, ("tt", "typ", 27, 3.30),
                                 SimpleNamespace(osdi=[]), 0.5)
        lines = deck.splitlines()
        first = next(i for i, line in enumerate(lines) if line.startswith("tran 0.1u 500u"))
        last = next(i for i in range(first, len(lines)) if lines[i].startswith("echo ROW step"))
        diagnostic = "\n".join([
            "* row 8 diagnostic waveform",
            "Vd VOUT 0 pwl(0 1.8 104u 1.8 105u 2.0 106u 1.8 304u 1.8 305u 1.6 306u 1.8 500u 1.8)",
            "R1 VOUT 0 1k", ".control", *lines[first:last + 1], ".endc", ".end", ""])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "diag.spice"
            path.write_text(diagnostic)
            out = subprocess.run(["ngspice", "-b", path.name], cwd=tmp, capture_output=True,
                                 text=True, timeout=60).stdout
        row = next(line.split() for line in out.splitlines() if line.startswith("ROW step"))
        v0, lo, hi, *recovery = map(float, row[3:-1])
        self.assertAlmostEqual(lo, 1.6, places=3)
        self.assertAlmostEqual(hi, 2.0, places=3)
        self.assertEqual(row14_side.step_violations(v0, lo, hi, *recovery), (True, False))

    def test_outer_sweep_retains_a_critical_crossing_above_100_mhz(self):
        deck, _ = row14.render("outer", ("tt", "typ", 27, 3.30), row14.run.NETLIST,
                               SimpleNamespace(osdi=[]), 0.0, "ac-damped-miller")
        self.assertIn("ac dec 50 0.01 1e+10", deck.splitlines())
        self.assertNotIn("100meg", deck)
        axis = row14.frequencies(row14.OUTER_F_HI)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "outer.dat"
            path.write_text("".join(f"{f} -20 {f} 0\n" for f in axis))
            self.assertEqual(row14.read_trace(path, ceiling=row14.OUTER_F_HI)[0], axis)
            with self.assertRaises(ValueError):
                row14.read_trace(path)

    def test_record_header_reports_the_staged_regulator_ceiling(self):
        for ceiling in (row14.F_HI, row14.OUTER_F_HI):
            with tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                (work / "records").mkdir()
                (work / "provenance.json").write_text(json.dumps(
                    {"exact_esr": True, "cc_scale": 1.0, "pdk_version": "x", "netlist_sha256": "x",
                     "inner_method": "ac-damped-miller", "outer_ceiling_hz": ceiling,
                     "inner_ceiling_hz": row14.AC_DAMPED_F_HI}))
                with patch.object(row14, "HERE", work), redirect_stdout(io.StringIO()):
                    row14.reduce(work, "header", traces=False)
                note = (work / "records/header.row14/header.row14.md").read_text()
                self.assertIn(f"0.01 Hz to {ceiling:g} Hz, 50 points per decade", note)

    def test_review_points_are_extra_and_have_exact_zero_esr(self):
        pdk = SimpleNamespace(osdi=[])
        for corner, point in row14.REVIEW_POINTS.items():
            self.assertEqual(row14.corner_points(corner)[-1], point)
            for bench in ("inner", "outer"):
                no_esr, zero_outputs = row14.render(bench, corner, row14.run.NETLIST, pdk, 0.0, "miller")
                with_esr, esr_outputs = row14.render(bench, corner, row14.run.NETLIST, pdk, 0.5, "miller")
                self.assertIn("Cout VOUT 0 1u", no_esr)
                self.assertNotIn("Resr", no_esr)
                self.assertIn(f"alter iload dc = {point[0]!r}", no_esr)
                self.assertIn(f"{bench}_18.dat", zero_outputs)
                self.assertIn("Cout VOUT COUTN 1u\nResr COUTN 0 0.5", with_esr)
                self.assertEqual(len(esr_outputs), 9)
                self.assertFalse(set(zero_outputs) & set(esr_outputs))

    def test_side_deck_matches_supply_stimulus_and_checks_gate_terminal_pairs(self):
        netlist = row14.run.NETLIST
        pdk = SimpleNamespace(osdi=[])
        deck = row14_side.render("new", netlist, ("tt", "typ", 27, 3.63), pdk, 0.0)
        self.assertIn("Cout VOUT 0 1u", deck)
        self.assertIn("Ven EN VIN dc 0", deck)
        self.assertIn("abs(v(EN)-v(VIN))", deck)
        self.assertIn("echo GATE off xmen.gs", deck)
        self.assertIn("echo GATE edges xmen.gd", deck)
        self.assertIn("echo GATE edges xmen.gb", deck)
        self.assertIn("Vload VOUT VLOAD 0", deck)
        self.assertIn("echo ROW dc 2 $&v(vout) $&i(vload) $&iq", deck)
        self.assertIn("alter iload dc = 1m\nalter @iload[pwl]", deck)
        self.assertIn("meas tran e1 find v(vout) at=121u", deck)
        self.assertIn("meas tran l1 min v(vout) from=121u to=300u", deck)
        self.assertIn("meas tran e2 find v(vout) at=321u", deck)
        self.assertIn("meas tran h2 max v(vout) from=321u to=500u", deck)
        self.assertIn("$&h2 $&tend", deck)
        self.assertIn("echo ROW en $&pk $&end $&tend", deck)

    def test_inner_break_edits_only_the_sense_gate(self):
        for netlist, method, hook in (
            (row14.run.PRE_ROW14, "miller", "Vbr G1 G1X 0\nVsn G1X G1G 0\nXMn3 OUT G1G VSS VSS "),
            (row14.RESISTIVE_AMP, "resistive-miller", "Vbr G1 G1X 0\nVsn G1X G1G 0\nXMn3 OUT G1G VSS VSS "),
            (row14.AC_DAMPED_AMP, "ac-damped-miller", "Vbr G1 G1X 0\nVsn G1X G1G 0\nXMn3 OUT G1G VSS VSS "),
            (row14.run.REPLACEMENT_AMP, "sense", "Vsg OUT SG 0 ac 1\nXMsns S SG VDD VDD "),
        ):
            with self.subTest(method=method):
                text = netlist.read_text()
                self.assertEqual(row14.inner_method(text), method)
                broken = row14.inner_netlist(text, method)
                self.assertIn(hook, broken)
                self.assertEqual(len(broken.splitlines()),
                                 len(text.splitlines()) + (1 if method == "sense" else 2))

    def test_resistive_local_loop_includes_dc_and_both_compensation_caps(self):
        core = row14.RESISTIVE_AMP
        deck, _ = row14.render("inner", ("tt", "typ", 27, 3.30), core,
                               SimpleNamespace(osdi=[]), 0.0, row14.inner_method(core.read_text()))
        self.assertIn("ac lin 11 0 0.01", deck)
        self.assertIn("Ehold FBAMP 0 xdc.fb 0 1", deck)
        self.assertIn("Fload REPOUT 0 Vload 1", deck)
        self.assertNotIn("Lopen ", deck)
        scaled = row14.run.scale_cc_width(core.read_text(), 0.8)
        caps = [s for s in scaled.splitlines() if s.startswith(("XCc ", "XCf "))]
        self.assertEqual(len(caps), 2)
        self.assertTrue(all("w=0.000136 " in s for s in caps))

    def test_production_width_sweep_includes_every_compensation_capacitor(self):
        source = row14.run.NETLIST.read_text()
        def widths(text):
            return {line.split()[0]: float(line.split(" w=")[1].split()[0])
                    for line in text.splitlines() if " cap_cmomi " in line}
        nominal = widths(source)
        self.assertEqual(set(nominal), {"XCdiv", "XCc", "XChp", "XChp2", "XChp3", "XChp4"})
        for scale in (0.8, 1.2):
            scaled = widths(row14.run.scale_cc_width(source, scale))
            for name, w in nominal.items():
                self.assertAlmostEqual(scaled[name], w * scale, places=12)

    def test_ac_damped_width_sweep_preserves_capacitor_ratios(self):
        core = row14.AC_DAMPED_AMP.read_text()
        scaled = row14.run.scale_cc_width(core, 0.8).splitlines()
        caps = {line.split()[0]: float(line.split(" w=")[1].split()[0])
                for line in scaled if line.startswith(("XCc ", "XChp"))}
        self.assertEqual(caps, {"XCc": 136e-6, "XChp": 84e-6, "XChp2": 168e-6,
                                "XChp3": 84e-6, "XChp4": 168e-6})

    def test_clamped_trial_scales_the_divider_feedforward_capacitor(self):
        source = row14.CLAMPED_AC_TRIAL.read_text()
        self.assertEqual(row14.inner_method(source), "ac-damped-miller")
        scaled = row14.run.scale_cc_width(source, 1.2)
        self.assertIn("XCdiv VOUT FB cap_cmomi w=0.000204 ", scaled)
        self.assertIn("XMn3 N3D G1G VSS VSS ", row14.inner_netlist(source, "ac-damped-miller"))

    def test_operating_point_log_rejects_malformed_and_duplicate_points(self):
        log = ("OP 0 1.8 1.2 2.6 0 2e-5\n"
               "OP 1 1.8 1.2 2.6 Note: 2e-5\n"
               "OP 2 1.8 1.2 2.6 0 2e-5\n"
               "OP 2 1.9 1.2 2.5 0 3e-5\n")
        self.assertEqual(list(row14.read_ops(log)), [0])

    def test_ac_damping_extends_only_the_local_sweep_and_requires_the_new_decade(self):
        net = row14.run.NETLIST
        corner = ("ff", "wcs", 125, 2.97)
        pdk = SimpleNamespace(osdi=[])
        method = row14.inner_method(net.read_text())
        inner, _ = row14.render("inner", corner, net, pdk, 0, method)
        outer, _ = row14.render("outer", corner, net, pdk, 0, method)
        for deck in (inner, outer):
            self.assertIn(".options reltol=1e-6 vntol=1e-9 abstol=1e-14", deck)
            (hint,) = [line for line in deck.splitlines() if line.startswith(".nodeset")]
            self.assertIn("v(vout)=1.8 v(fb)=1.2", hint)
            self.assertNotIn("v(fbamp)", hint)  # No DC diagonal in the outer KLU matrix.
        self.assertIn("ac dec 50 0.01 1e+09", inner)
        self.assertIn(row14.OUTER_AC, outer)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "inner_00.dat"
            write_trace(path, lambda f: -20, lambda f: 0)
            with self.assertRaisesRegex(ValueError, "551"):
                row14.read_trace(path, ceiling=row14.AC_DAMPED_F_HI)
            axis = row14.frequencies(row14.AC_DAMPED_F_HI)
            self.assertEqual(axis[:row14.N_FREQ], row14.frequencies())
            with path.open("a") as out:
                for f in axis[row14.N_FREQ:]:
                    out.write(f"{f} -20 {f} 0\n")
            self.assertEqual(row14.read_trace(path, ceiling=row14.AC_DAMPED_F_HI)[0], axis)

    def test_trace_checks_interior_axes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "trace.dat"
            write_trace(path, lambda f: -20.0, lambda f: 0.0)
            rows = path.read_text().splitlines()
            _, gain, freq, phase = rows[4].split()
            rows[4] = f"{row14.frequencies()[3]} {gain} {freq} {phase}"
            path.write_text("\n".join(rows))
            with self.assertRaisesRegex(ValueError, "frequency axis"):
                row14.read_trace(path)


if __name__ == "__main__":
    unittest.main()
