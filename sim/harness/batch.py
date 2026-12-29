"""Run a PVT grid on the batch fleet as a ``klt sim`` deck-list request.

The harness still composes every deck; ``klt`` only transports them. The model
files and compiled (OSDI) models are copied beside the decks and named by
relative path, so they ship with the job and the report returns their hashes:
the worker never supplies its own.
"""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from . import toolchain as toolchain_mod
from .corners import PvtPoint, check_unique_artifact_ids
from .pdk import Pdk
from .runner import (
    DEFAULT_TIMEOUT_S,
    PointResult,
    absolute_path,
    compose_deck,
    grade_output,
    stage_inputs,
)
from .testbench import Testbench

#: Which fleet image klt selects. Only the worker's ngspice is used: every model
#: and OSDI file is staged with the job. The published image carries no
#: ihp-sg13cmos5l tree, so the SG13G2 one is named.
IMAGE_PDK = "ihp-sg13g2"
CAPACITY_WAIT_S = 600


class BatchError(RuntimeError):
    pass


def default_backend(requested: str, n_points: int) -> str:
    """``auto``: one point stays local; a grid follows ``KLT_SIM_BACKEND``."""
    if requested != "auto":
        return requested
    return "batch" if n_points > 1 and os.environ.get("KLT_SIM_BACKEND") == "batch" else "local"


def stage(tb: Testbench, pdk: Pdk, points: list[PvtPoint], workdir: Path) -> Path:
    """Write decks, inputs and request.json under ``workdir``."""
    check_unique_artifact_ids(points)
    stage_inputs(tb, pdk, workdir)
    # klt finds the model files and the netlist through the deck's own
    # directives; pre_osdi inputs have to be declared.
    inputs = [f"osdi/{path.name}" for path in pdk.osdi]
    decks = []
    for point in points:
        name = f"{point.corner_id}.spice"
        (workdir / name).write_text(compose_deck(tb, pdk, point))
        decks.append({"id": point.corner_id, "deck": name, "inputs": inputs,
                      "timeout_s": DEFAULT_TIMEOUT_S})
    request = workdir / "request.json"
    request.write_text(json.dumps(
        {"engine": "ngspice", "models": {"pdk": IMAGE_PDK}, "decks": decks},
        indent=2) + "\n")
    return request


def run_grid_batch(
    tb: Testbench,
    pdk: Pdk,
    points: list[PvtPoint],
    workdir: Path,
    log_dir: Path | None = None,
) -> tuple[list[PointResult], dict]:
    """Submit the grid, wait, and grade each unit like a local point."""
    workdir = absolute_path(workdir)
    log_dir = workdir if log_dir is None else absolute_path(log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)
    request = stage(tb, pdk, points, workdir)
    outdir = workdir / "out"
    command = ["klt", "sim", str(request), "--backend", "batch",
               "--wait-for-capacity", str(CAPACITY_WAIT_S),
               "-o", str(outdir), "--format", "json"]
    try:
        proc = subprocess.run(command, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise BatchError("klt not found on PATH; see sim/README.md") from exc
    (workdir / "klt-stderr.log").write_text(proc.stderr)
    (workdir / "klt-report.json").write_text(proc.stdout)
    try:
        report = json.loads(proc.stdout)
        units = {unit["id"]: unit for unit in report["units"]}
    except (ValueError, KeyError, TypeError) as exc:
        raise BatchError(
            f"klt sim exited {proc.returncode} without a deck report: "
            f"{(proc.stdout + proc.stderr)[-2000:]}"
        ) from exc

    pins = toolchain_mod.load_pins()
    results = []
    for point in points:
        unit = units.get(point.corner_id)
        if unit is None:
            continue  # reconciliation reports the missing point
        output = "\n".join(
            (outdir / unit[key]).read_text(errors="replace")
            if unit.get(key) and (outdir / unit[key]).is_file() else ""
            for key in ("stdout", "stderr")
        )
        deck = log_dir / f"{point.corner_id}.spice"
        deck.write_text((workdir / deck.name).read_text())
        log = log_dir / f"{point.corner_id}.log"
        log.write_text(output)
        result = grade_output(
            tb, point, output, unit.get("exit_code"), unit.get("duration_s") or 0.0,
            {"deck": deck.name, "log": log.name, "deck_path": deck, "log_path": log},
        )
        # The worker's engine, not this host's, produced the numbers.
        major = toolchain_mod.parse_ngspice_major(str(unit.get("engine_version")))
        if major is None:
            major = toolchain_mod.parse_ngspice_major(f"ngspice-{unit.get('engine_version')}")
        floor = pins.get("ngspice_min_major")
        if floor and result.status == "ok" and (major is None or major < floor):
            result.status = "failed"
            result.message = f"worker ngspice {unit.get('engine_version')} is below {floor}"
        results.append(result)

    environment = report.get("environment") or {}
    version = environment.get("engine_version")
    info = {
        "job_id": (environment.get("remote") or {}).get("job_id"),
        "engine_version": f"ngspice-{version} (batch worker)" if version else None,
    }
    return results, info
