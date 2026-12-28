"""Generic PDK discovery.

GENERIC CORE. No PDK path is ever hardcoded into a netlist or a testbench;
everything resolves through this module so the harness runs unchanged on a
developer box, a CI runner, or a fresh agent container. Unlike a
single-PDK harness, this module does not know the PDK's name, model file
names, or variant scheme in advance — those live in ``sim/pdk.json``, a
config file the block author writes once when bootstrapping (see
"EXTENSION POINT" below).

Resolution order (first hit wins):

1. ``<PDK_NAME_UPPER>_PDK_PATH`` -- absolute path to the *variant* directory
   itself, e.g. ``GF180_PDK_PATH=~/.volare/gf180mcuD`` when
   ``sim/pdk.json``'s ``"name"`` is ``"gf180"``.
2. ``PDK_ROOT`` (+ ``PDK``, default from config) -- the conventional
   open_pdks / volare / ciel / OpenLane environment.
3. ``sim/pdk.local.json`` -- machine-local override, git-ignored.
4. ``sim/pdk.json`` -- committed defaults: name, variant, search roots, and
   the relative paths to the files that make a variant directory "valid".
5. Built-in search roots -- volare store, ciel store, common install
   prefixes.

EXTENSION POINT -- ``sim/pdk.json`` (block-authored, not part of this core):

    {
      "name": "gf180",                          // required; drives the
                                                  // <NAME>_PDK_PATH env var
      "default_variant": "gf180mcuD",            // required
      "model_lib": "libs.tech/ngspice/sm141064.ngspice",   // required,
                                                  // relative to the variant
                                                  // dir -- the file
                                                  // corners.py's ``.lib``
                                                  // sections are read from
      "design_include": "libs.tech/ngspice/design.ngspice", // optional --
                                                  // global switches/params
                                                  // included ahead of the
                                                  // model library, if the
                                                  // PDK ships one
      "search_roots": ["/extra/pdk/store"]       // optional, prepended to
                                                  // the built-in roots
    }

A block with PDK-specific derived properties -- gf180-sar-adc's
``Pdk.mim_stack`` / ``Pdk.mim_subckt()``, which map a variant to the metal
pair its MIM capacitor model sits between -- adds them by subclassing
:class:`Pdk` or wrapping :func:`find_pdk`'s result, not by editing this
module. That is exactly the kind of block-specific derived data this core
has no way to know in advance.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

HARNESS_DIR = Path(__file__).resolve().parent
SIM_DIR = HARNESS_DIR.parent
REPO_ROOT = SIM_DIR.parent

CONFIG_FILENAME = "pdk.json"
LOCAL_CONFIG_FILENAME = "pdk.local.json"

# Search roots used when nothing else pins the PDK down. Each is a directory
# expected to *contain* variant directories.
BUILTIN_SEARCH_ROOTS: tuple[str, ...] = (
    "~/.volare",
    "~/.ciel",
    "/usr/share/pdk",
    "/usr/local/share/pdk",
    "~/share/pdk",
    "/opt/pdk",
)

INSTALL_HINT = """\
PDK not found (or sim/pdk.json is not configured yet).

sim/pdk.json must name the PDK and the model file this harness resolves
paths against, e.g.:

    {
      "name": "<pdk-name>",
      "default_variant": "<variant>",
      "model_lib": "path/relative/to/the/variant/dir/models.ngspice"
    }

Once configured, point the harness at an install with one of:

    export <NAME>_PDK_PATH=/path/to/<variant>       # exact variant dir
    # or the conventional pair:
    export PDK_ROOT=/path/to/pdk-root
    export PDK=<variant>

...or commit-free machine-local config in sim/pdk.local.json (same shape as
sim/pdk.json; local wins on every key).
"""


class PdkConfigError(RuntimeError):
    """``sim/pdk.json`` is missing a key this module cannot proceed without."""


class PdkNotFound(RuntimeError):
    """Raised when no usable PDK install can be located."""


@dataclass(frozen=True)
class Pdk:
    """A located PDK install."""

    name: str            # e.g. "gf180" -- from sim/pdk.json's "name"
    path: Path            # the resolved variant directory
    variant: str          # e.g. "gf180mcuD"
    source: str           # how it was found (for provenance)
    model_lib_rel: str    # relative path to the model .lib file, from config
    design_include_rel: str | None = None
    #: Section-name prefix ("mos", "res", "cap") -> library, relative to path.
    model_libs_rel: dict[str, str] = field(default_factory=dict)
    #: Compiled Verilog-A models, relative to path, loaded before any analysis.
    osdi_rel: tuple[str, ...] = ()

    def lib_for(self, section: str) -> Path:
        """The model library that defines ``section``. Without ``model_libs``
        every section is read from ``model_lib``."""
        if not self.model_libs_rel:
            return self.model_lib
        family = section.split("_", 1)[0]
        if family not in self.model_libs_rel:
            raise PdkConfigError(
                f"corner section {section!r}: sim/pdk.json 'model_libs' has no "
                f"{family!r} entry"
            )
        return self.path / self.model_libs_rel[family]

    @property
    def osdi(self) -> list[Path]:
        return [self.path / rel for rel in self.osdi_rel]

    def model_closure(self) -> list[Path]:
        """Every model file the libraries can pull in (all sections), found by
        following ``.include`` and ``.lib <file> <section>`` lines."""
        rels = self.model_libs_rel.values() or [self.model_lib_rel]
        todo = [self.path / rel for rel in rels]
        seen: dict[Path, None] = {}
        while todo:
            current = todo.pop()
            if current in seen:
                continue
            seen[current] = None
            for line in current.read_text(errors="replace").splitlines():
                words = line.split()
                if not words:
                    continue
                directive = words[0].lower()
                if (directive in (".include", ".inc") and len(words) >= 2) or (
                    directive == ".lib" and len(words) >= 3
                ):
                    todo.append(current.parent / words[1].strip("\"'"))
        return sorted(seen)

    def file_hashes(self) -> dict[str, str]:
        """SHA-256 of every model and OSDI file, keyed by variant-relative path."""
        return {
            path.relative_to(self.path).as_posix():
                hashlib.sha256(path.read_bytes()).hexdigest()
            for path in [*self.model_closure(), *self.osdi]
        }

    @property
    def model_lib(self) -> Path:
        """Model ``.lib`` file. ``corners.py`` sections are read from here."""
        return self.path / self.model_lib_rel

    @property
    def design_include(self) -> Path | None:
        """Global switches/params include, if the PDK config names one."""
        return (self.path / self.design_include_rel) if self.design_include_rel else None

    @property
    def version(self) -> str:
        """Installed revision. First hit wins, as in sim/env.sh: a SOURCES
        file, ``<root>/.pdk-revision``, the root's own git HEAD, then the fleet
        PDK store marker ``<variant>/.pdk-store.json``. Else ``"unknown"``."""
        root = self.path.parent
        for marker in (self.path / "SOURCES", root / ".pdk-revision"):
            if marker.is_file():
                text = marker.read_text().strip()
                if text:
                    return text.splitlines()[0].strip()
        if (root / ".git").exists():
            proc = subprocess.run(
                ["git", "-C", str(root), "rev-parse", "HEAD"],
                capture_output=True, text=True, check=False,
            )
            if proc.returncode == 0:
                return proc.stdout.strip()
        store = self.path / ".pdk-store.json"
        if store.is_file():
            try:
                data = json.loads(store.read_text())
                if str(data["name"]).strip() == self.variant:
                    return str(data["version"]).strip()
            except (ValueError, KeyError, TypeError):
                pass
        return "unknown"

    def provenance(self) -> dict:
        return {
            "name": self.name,
            "path": str(self.path),
            "variant": self.variant,
            "version": self.version,
            "discovered_via": self.source,
            "file_sha256": self.file_hashes(),
        }


def _expand(path: str) -> Path:
    """Expand ``~``/``$VAR``, then anchor to an absolute, lexically normalized path.

    The result is relative to the cwd at discovery time, never the cwd of a
    later simulator subprocess (which runs in its own workdir). Uses
    ``os.path.abspath`` semantics: ``..``/``.`` are collapsed textually and
    symlinks are NOT resolved, so a symlinked install keeps its spelling.
    """
    return Path(os.path.abspath(os.path.expandvars(os.path.expanduser(path))))


def _load_config(sim_dir: Path) -> dict:
    """Merge ``sim/pdk.json`` with ``sim/pdk.local.json`` (local wins)."""
    config: dict = {}
    for name in (CONFIG_FILENAME, LOCAL_CONFIG_FILENAME):
        candidate = sim_dir / name
        if candidate.is_file():
            try:
                config.update(json.loads(candidate.read_text()))
            except json.JSONDecodeError as exc:  # pragma: no cover - config typo
                raise PdkConfigError(f"{candidate} is not valid JSON: {exc}") from exc
    return config


def _require_config(config: dict, key: str, path_hint: Path) -> str:
    value = config.get(key)
    if not value:
        raise PdkConfigError(
            f"{path_hint / CONFIG_FILENAME}: missing required key {key!r}.\n\n" + INSTALL_HINT
        )
    return value


def _is_valid_variant_dir(path: Path, model_lib_rel: str) -> bool:
    return (path / model_lib_rel).is_file()


def _locate_pdk(sim_dir: Path | None = None) -> Pdk:
    """Locate a PDK install, or raise :class:`PdkNotFound` / :class:`PdkConfigError`."""
    sim_dir = sim_dir or SIM_DIR
    config = _load_config(sim_dir)

    name = _require_config(config, "name", sim_dir)
    model_lib_rel = _require_config(config, "model_lib", sim_dir)
    design_include_rel = config.get("design_include")
    variant = os.environ.get("PDK") or config.get("variant") or config.get("default_variant")
    if not variant:
        raise PdkConfigError(
            f"{sim_dir / CONFIG_FILENAME}: missing 'default_variant' (or set $PDK)."
        )

    common = {
        "model_lib_rel": model_lib_rel,
        "design_include_rel": design_include_rel,
        "model_libs_rel": dict(config.get("model_libs") or {}),
        "osdi_rel": tuple(config.get("osdi") or ()),
    }

    env_var = f"{name.upper()}_PDK_PATH"
    direct = os.environ.get(env_var)
    if direct:
        path = _expand(direct)
        if not _is_valid_variant_dir(path, model_lib_rel):
            raise PdkNotFound(
                f"${env_var}={direct} does not look like a {name} variant directory "
                f"(expected {path / model_lib_rel}).\n\n" + INSTALL_HINT
            )
        return Pdk(
            name=name, path=path, variant=path.name, source=env_var,
            **common,
        )

    tried: list[str] = []

    pdk_root = os.environ.get("PDK_ROOT")
    if pdk_root:
        path = _expand(pdk_root) / variant
        tried.append(str(path))
        if _is_valid_variant_dir(path, model_lib_rel):
            return Pdk(
                name=name, path=path, variant=variant, source="PDK_ROOT",
                **common,
            )

    roots = list(config.get("search_roots") or ()) + list(BUILTIN_SEARCH_ROOTS)
    for root in roots:
        path = _expand(root) / variant
        tried.append(str(path))
        if _is_valid_variant_dir(path, model_lib_rel):
            return Pdk(
                name=name, path=path, variant=variant, source=f"search_root:{root}",
                **common,
            )

    raise PdkNotFound(
        "Looked for %s variant %r in:\n  %s\n\n%s"
        % (name, variant, "\n  ".join(tried), INSTALL_HINT)
    )


def _check_complete(pdk: Pdk, sibling: str | None) -> None:
    """Refuse an install that cannot supply what the block's decks load."""
    if sibling:
        # Many model files are links into the sibling PDK. An install that
        # holds copies instead would pass a per-file test, so ask for the
        # directory itself.
        needed = pdk.path.parent / sibling / "libs.tech" / "ngspice" / "models"
        if not needed.is_dir():
            raise PdkNotFound(
                f"SIBLING_MISSING: {sibling} is not installed next to {pdk.path} "
                f"(expected {needed}). Install both from the same IHP-Open-PDK checkout; "
                "see sim/README.md."
            )
    libs = [pdk.path / rel for rel in pdk.model_libs_rel.values()]
    missing = [str(path) for path in libs if not path.is_file()]
    if missing:
        raise PdkNotFound("model libraries missing: " + ", ".join(missing))
    missing = [str(path) for path in pdk.osdi if not path.is_file()]
    if missing:
        raise PdkNotFound(
            "compiled (OSDI) models missing: " + ", ".join(missing)
            + "\nBuild them as described in sim/README.md 'Build the compiled models'."
        )


def find_pdk(sim_dir: Path | None = None) -> Pdk:
    """Locate a complete PDK install, or raise :class:`PdkNotFound` /
    :class:`PdkConfigError`."""
    sim_dir = sim_dir or SIM_DIR
    pdk = _locate_pdk(sim_dir)
    _check_complete(pdk, _load_config(sim_dir).get("sibling"))
    return pdk
