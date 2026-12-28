"""The setup refuses a wrong PDK revision and a missing ihp-sg13g2 sibling.

Run from the repo root:  python3 -m unittest discover -s sim/tests -v

Each case builds a throwaway PDK tree of *regular* files (no links into
ihp-sg13g2), then asks both entry points, sim/env.sh and the harness. No
simulator or real PDK is needed.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SIM))

from harness import toolchain  # noqa: E402
from harness.pdk import PdkNotFound, find_pdk  # noqa: E402
from harness.runner import stage_inputs  # noqa: E402
from harness.testbench import Testbench  # noqa: E402

CONFIG = json.loads((SIM / "pdk.json").read_text())
PIN = CONFIG["revision"]
VARIANT = CONFIG["pdk"]


def fake_root(root: Path, revision: str, sibling: bool) -> Path:
    for rel in [*CONFIG["model_libs"].values(), *CONFIG["osdi"]]:
        path = root / VARIANT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("* stand-in\n")
    (root / ".pdk-revision").write_text(revision + "\n")
    if sibling:
        (root / "ihp-sg13g2/libs.tech/ngspice/models").mkdir(parents=True)
    return root


class SetupRefusals(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        saved = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(saved)))
        for key in ("PDK", "PDK_ROOT", "SG13CMOS5L_PDK_PATH"):
            os.environ.pop(key, None)

    def env_sh(self, root: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", "-c", f'source "{SIM / "env.sh"}"'],
            env={**os.environ, "PDK_ROOT": str(root)},
            capture_output=True, text=True, check=False,
        )

    def harness_pdk(self, root: Path):
        os.environ["SG13CMOS5L_PDK_PATH"] = str(root / VARIANT)
        return find_pdk(SIM)

    def drifts(self, root: Path):
        pdk = self.harness_pdk(root)
        return toolchain.check(pdk.version, "ngspice-47", "3.12", toolchain.load_pins(SIM))

    def test_pins_agree(self):
        self.assertEqual(toolchain.load_pins(SIM)["pdk_version"], PIN)

    def test_pinned_install_is_accepted(self):
        root = fake_root(self.tmp, PIN, sibling=True)
        self.assertEqual(self.env_sh(root).returncode, 0, self.env_sh(root).stderr)
        self.assertEqual(self.drifts(root), [])

    def test_wrong_revision_is_refused(self):
        root = fake_root(self.tmp, "0" * 40, sibling=True)
        proc = self.env_sh(root)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("PDK_REVISION_MISMATCH", proc.stderr)
        self.assertEqual([d.tool for d in self.drifts(root)], ["pdk"])

    def test_missing_sibling_is_refused_with_regular_model_files(self):
        root = fake_root(self.tmp, PIN, sibling=False)
        proc = self.env_sh(root)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("SIBLING_MISSING", proc.stderr)
        with self.assertRaisesRegex(PdkNotFound, "SIBLING_MISSING"):
            self.harness_pdk(root)

    def test_linked_model_files_are_staged_flat(self):
        """A file linked into ihp-sg13g2 must not drag in the sibling's
        same-named files (ngspice would, from the linked path)."""
        root = fake_root(self.tmp, PIN, sibling=True)
        ours = root / VARIANT / "libs.tech/ngspice/models"
        theirs = root / "ihp-sg13g2/libs.tech/ngspice/models"
        (theirs / "cornerRES.lib").write_text(".include cap_cmomi.lib\n")
        (theirs / "cap_cmomi.lib").write_text("* SG13G2 copy\n")
        (ours / "cap_cmomi.lib").write_text("* CMOS5L copy\n")
        (ours / "cornerRES.lib").unlink()
        (ours / "cornerRES.lib").symlink_to(theirs / "cornerRES.lib")
        fragment = self.tmp / "frag.spice"
        fragment.write_text("* empty\n")
        work = self.tmp / "work"
        stage_inputs(Testbench(directory=self.tmp, name="t", netlist=fragment),
                     self.harness_pdk(root), work)
        self.assertFalse((work / "models/cornerRES.lib").is_symlink())
        self.assertEqual((work / "models/cap_cmomi.lib").read_text(), "* CMOS5L copy\n")

    def test_old_ngspice_is_refused(self):
        drifts = toolchain.check(PIN, "ngspice-42", "3.12", toolchain.load_pins(SIM))
        self.assertEqual([d.tool for d in drifts], ["ngspice"])


if __name__ == "__main__":
    unittest.main()
