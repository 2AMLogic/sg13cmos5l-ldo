"""A plausible waveform or set of draws is insufficient without matching inputs."""

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import gate_settled
import gate_stress
import receipts
import run


def hold_wave(ssx_fraction):
    """A complete 200 ms hold. Corners share the same VIN and EN sources."""
    times_us = sorted({*range(0, gate_stress.HOLD_US + 1, 100), 110})
    rows = []
    for us in times_us:
        vin = 3.63 * min(1, max(0, (us - 100) / 10))
        sample = {"time": us * 1e-6, "v(vin)": vin, "v(en)": 0}
        for core, (bias, ref) in gate_stress.CORES.items():
            sample.update({bias: vin, ref: 1.2})
            nodes = {"ssx": vin * ssx_fraction, "ssen": vin * 0.8, "ssc": vin * 0.4,
                     "ssr": 0, "tail": vin * 0.5, "n1": 0}
            sample.update({f"v(x{core}.xamp.{n})": v for n, v in nodes.items()})
        if not rows:
            rows.append(" ".join(sample))
        rows.append(" ".join(f"{v:.9g}" for v in sample.values()))
    return ("\n".join(rows) + "\n").encode()


class SimulationReceipts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.record = self.work / "record"
        self.model = self.work / "models" / "corner.lib"
        self.model.parent.mkdir()
        self.model.write_text("* temporary library\n")
        binary = self.work / "osdi" / "test.osdi"
        binary.parent.mkdir()
        binary.write_bytes(b"test model")
        self.pdk = SimpleNamespace(version=run.toolchain.load_pins()["pdk_version"], osdi=[binary])
        self.enter_patch(run, "model_files", return_value=[self.model])
        self.enter_patch(run.pdk_mod, "find_pdk", return_value=self.pdk)
        self.files = {p.relative_to(self.work).as_posix(): receipts.digest(p.read_bytes())
                      for p in (self.model, binary)}
        self.netlists = {}
        for name, text in run.core_netlists().items():
            (self.work / name).write_text(text)
            self.netlists[name] = receipts.digest(text.encode())
        self.write_json(self.work / "provenance.json", {
            "pdk_version": self.pdk.version, "file_sha256": {
                "libs.tech/ngspice/" + k: v for k, v in self.files.items()},
            "netlist_sha256": self.netlists,
        })

    def enter_patch(self, obj, name, **kwargs):
        p = patch.object(obj, name, **kwargs)
        self.addCleanup(p.stop)
        return p.start()

    def write_json(self, path, data):
        path.write_text(json.dumps(data))

    def make_result(self, uid, deck, output="wave.dat", data=b"wave", *, gear=False):
        name = f"{uid}.gear.spice" if gear else f"{uid}.spice"
        (self.work / name).write_text(deck)
        directory = self.work / "results" / uid
        directory.mkdir(parents=True)
        (directory / output).write_bytes(data)
        deck_hash = receipts.digest(deck.encode())
        common = {"deck": name, "deck_sha256": deck_hash, "engine_version": "47"}
        receipt = {
            "key": {**common, "engine": "ngspice", "inputs": {"osdi/test.osdi": self.files["osdi/test.osdi"]},
                    "includes": {**self.files, "ldo.spice": self.netlists["ldo.spice"],
                                 "bandgap_wrapped.spice": self.netlists["bandgap_wrapped.spice"]},
                    "outputs": [output]},
            "result": {**common, "id": uid, "status": "pass"},
            "output_sha256": {output: receipts.digest(data)},
        }
        self.write_json(directory / "unit.json", receipt)
        return directory, receipt

    def test_matched_control_cannot_be_substituted_for_current_core(self):
        control = "* different control circuit\n"
        with self.assertRaisesRegex(ValueError, "netlists differ"):
            receipts.CampaignInputs(self.work, ldo=control)
        for name, content in run.core_netlists(control).items():
            (self.work / name).write_text(content)
        provenance = self.work / "provenance.json"
        data = json.loads(provenance.read_text())
        data["netlist_sha256"] = {name: receipts.digest((self.work / name).read_bytes())
                                  for name in self.netlists}
        self.write_json(provenance, data)
        receipts.CampaignInputs(self.work, ldo=control)
        with self.assertRaisesRegex(ValueError, "netlists differ"):
            receipts.CampaignInputs(self.work)

    def test_settled_rejects_results_from_superseded_core(self):
        check = self.work / "cold-check"
        check.mkdir()
        for name in (*self.netlists, "models", "osdi", "provenance.json"):
            (check / name).symlink_to(self.work / name)
        unit = gate_settled.units()[0]
        uid = unit["id"] + "-nom"
        text = gate_settled.deck(unit, self.pdk, False)
        sample = [3.63, *([1.2] * (len(gate_settled.NODES) - 1))]
        data = ("0 " + " ".join(map(str, sample)) + "\n").encode()
        directory, receipt = self.make_result(uid, text, "nominal.txt", data=data)
        receipt["key"]["includes"]["ldo.spice"] = "18d5fbea" + "0" * 56
        self.write_json(directory / "unit.json", receipt)
        with self.assertRaisesRegex(ValueError, "includes differ: ldo.spice"):
            gate_settled.campaign(self.work, self.record)
        self.assertFalse(self.record.exists())

    def test_transient_rejects_another_corners_wave_or_complete_directory(self):
        u, other = gate_stress.units("hold")[:2]
        uid = u["id"]
        a, _ = self.make_result(uid, gate_stress.deck(u, self.pdk, "hold"), data=hold_wave(0.50))
        b, receipt = self.make_result(other["id"], gate_stress.deck(other, self.pdk, "hold"),
                                      data=hold_wave(0.51))
        shutil.copyfile(b / "wave.dat", a / "wave.dat")
        with self.assertRaisesRegex(ValueError, "wave.dat differs"):
            gate_stress.campaign(self.work, self.record, "hold")
        shutil.copyfile(b / "unit.json", a / "unit.json")
        with self.assertRaisesRegex(ValueError, "unexpected simulation deck"):
            gate_stress.campaign(self.work, self.record, "hold")
        receipt["key"]["deck"] = f"{uid}.spice"
        self.write_json(a / "unit.json", receipt)
        with self.assertRaisesRegex(ValueError, "effective deck"):
            gate_stress.campaign(self.work, self.record, "hold")
        self.assertFalse(self.record.exists())

    def test_missing_model_and_wrong_id_are_rejected(self):
        uid, deck = "test", "test deck\n"
        directory, receipt = self.make_result(uid, deck)
        inputs = receipts.CampaignInputs(self.work)
        expected = {"test.spice": deck}
        verified = inputs.verify(uid, "wave.dat", expected)
        (directory / "wave.dat").write_bytes(b"replaced after verification")
        self.assertEqual(verified.data, b"wave")
        (directory / "wave.dat").write_bytes(b"wave")
        receipt["result"]["id"] = "other"
        self.write_json(directory / "unit.json", receipt)
        with self.assertRaisesRegex(ValueError, "simulation receipt"):
            inputs.verify(uid, "wave.dat", expected)
        receipt["result"]["id"] = uid
        del receipt["key"]["includes"]["models/corner.lib"]
        self.write_json(directory / "unit.json", receipt)
        with self.assertRaisesRegex(ValueError, "includes differ: models/corner.lib"):
            inputs.verify(uid, "wave.dat", expected)

    def test_worker_and_receipt_must_agree_on_the_output(self):
        directory, receipt = self.make_result("test", "test deck")
        receipt["result"]["output_sha256"] = {"wave.dat": receipts.digest(b"original")}
        self.write_json(directory / "unit.json", receipt)
        with self.assertRaisesRegex(ValueError, "worker output_sha256"):
            receipts.CampaignInputs(self.work).verify("test", "wave.dat", {"test.spice": "test deck"})

    def test_only_the_staged_gear_retry_is_accepted_and_retained(self):
        unit = gate_stress.units("hold")[0]
        uid = unit["id"]
        deck = gate_stress.deck(unit, self.pdk, "hold")
        item = {"id": uid, "deck": f"{uid}.spice"}
        (self.work / item["deck"]).write_text(deck)
        self.write_json(self.work / "startup0.request.json", {"decks": [item]})
        gate_stress.stage_retry(self.work, uid, "hold")
        retry = json.loads((self.work / f"{uid}.gear.request.json").read_text())["decks"][0]
        self.assertEqual(retry["id"], uid)
        gear = (self.work / retry["deck"]).read_text()
        self.assertEqual(gear.replace(" method=gear", ""), deck)
        self.make_result(uid, gear, data=hold_wave(0.50), gear=True)
        self.enter_patch(gate_stress, "units", return_value=[unit])
        self.assertTrue(gate_stress.campaign(self.work, self.record, "hold"))
        self.assertEqual((self.record / "gate_hold-retries" / retry["deck"]).read_text(), gear)
        (self.work / retry["deck"]).write_text(gear.replace("3.63", "3.30"))
        with self.assertRaisesRegex(ValueError, "effective deck"):
            gate_stress.campaign(self.work, self.record, "hold")
