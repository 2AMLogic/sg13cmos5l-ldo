"""Verify KLT deck-list results before grading a joint-bench campaign."""

import hashlib
import json
import platform
from dataclasses import dataclass
from pathlib import Path

import run


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@dataclass(frozen=True)
class VerifiedResult:
    data: bytes
    deck_name: str
    deck_text: str
    deck_sha256: str
    output_sha256: str


class CampaignInputs:
    """Independently reconstruct the includes shared by this campaign's decks."""

    def __init__(self, work: Path, *, ldo: str | None = None):
        self.work = work
        self.pdk = run.pdk_mod.find_pdk(run.SIM)
        provenance = json.loads((work / "provenance.json").read_text())
        if provenance["pdk_version"] != self.pdk.version:
            raise ValueError("staged PDK version differs from installed PDK")

        # Model text comes from the pinned PDK. OSDI binaries may have been
        # compiled on another host: bind the receipt to the binaries staged
        # for this run. KLT includes all library sections in its closure.
        self.models = {f"models/{p.name}": digest(p.read_bytes()) for p in run.model_files(self.pdk)}
        self.osdi = {f"osdi/{p.name}": digest((work / "osdi" / p.name).read_bytes())
                     for p in self.pdk.osdi}
        files = {**self.models, **self.osdi}
        recorded = {p.removeprefix("libs.tech/ngspice/"): h
                    for p, h in provenance["file_sha256"].items()}
        if recorded != files or any(digest((work / p).read_bytes()) != h for p, h in self.models.items()):
            raise ValueError("staged model files differ from PDK or provenance")
        self.netlists = {p: digest(s.encode()) for p, s in run.core_netlists(ldo).items()}
        if provenance["netlist_sha256"] != self.netlists or any(
                digest((work / p).read_bytes()) != h for p, h in self.netlists.items()):
            raise ValueError("staged netlists differ from current circuit or provenance")

    def verify(self, uid: str, output: str, expected_decks: dict[str, str], *,
               bandgap: str = "bandgap_wrapped.spice", version: str | None = None) -> VerifiedResult:
        """Bind one output to its successful simulation and an allowed render of this case."""
        directory = self.work / "results" / uid
        receipt = json.loads((directory / "unit.json").read_text())
        key, result = receipt["key"], receipt["result"]
        name = key["deck"]
        if name not in expected_decks:
            raise ValueError(f"{uid}: unexpected simulation deck {name!r}")
        deck = self.work / name
        expected = expected_decks[name].encode()
        deck_hash = digest(expected)
        if deck.read_bytes() != expected or key["deck_sha256"] != deck_hash:
            raise ValueError(f"{uid}: effective deck differs from this case")
        includes = {**self.models, **self.osdi, "ldo.spice": self.netlists["ldo.spice"],
                    bandgap: self.netlists[bandgap]}
        actual = key["includes"]
        if actual != includes:
            changed = sorted(n for n in actual.keys() | includes.keys() if actual.get(n) != includes.get(n))
            raise ValueError(f"{uid}: simulation includes differ: {', '.join(changed)}")
        engine_version = key["engine_version"]
        drift = run.toolchain.check(self.pdk.version, f"ngspice-{engine_version}", platform.python_version())
        if drift:
            raise ValueError(run.toolchain.format_drifts(drift))
        if (key["engine"] != "ngspice" or result["engine_version"] != engine_version
                or (version is not None and engine_version != version)
                or key["inputs"] != self.osdi
                or result["id"] != uid or result["status"] != "pass"
                or result["deck"] != name or result["deck_sha256"] != deck_hash
                or key["outputs"] != [output]):
            raise ValueError(f"{uid}: simulation receipt does not match the case, circuit or models")
        # Recent KLT versions also put the worker's hashes in the result.
        for field, hashes in (("include_sha256", includes), ("input_sha256", self.osdi),
                              ("output_sha256", receipt["output_sha256"])):
            if field in result and result[field] != hashes:
                raise ValueError(f"{uid}: worker {field} differs from the simulation receipt")
        path = directory / output
        data = path.read_bytes()
        output_hash = digest(data)
        if receipt["output_sha256"].get(output) != output_hash:
            raise ValueError(f"{uid}: {output} differs from its simulation receipt")
        return VerifiedResult(data, name, expected_decks[name], deck_hash, output_hash)
