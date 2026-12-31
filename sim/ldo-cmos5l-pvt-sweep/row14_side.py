#!/usr/bin/env python3
"""What the issue #27 amplifier does to other rows, before and after.

    row14_side.py run <dir> [--wait 600]      # stage, then klt sim on the batch fleet
    row14_side.py reduce <dir> <record-id>    # records/<record-id>.row14-side.*

Same 135 PVT/supply corners for the core before the change (``pre``,
fixtures/pre-row14) and the committed core (``new``):

  psrr  1 kHz and 100 kHz at 0/1/50 mA x 0.33/1/4.7 uF x ESR 0/0.5 ohm (row 9)
  step  1 -> 50 -> 1 mA, 1 us edges, x the same C and ESR (row 8)
  off   settled V_IN current with EN = 0 (row 11)
  en    1 us EN edge, supply first, 0 mA, 1 uF, 0 ohm: V_OUT peak (row 13),
        and for ``new`` the largest voltage across the added devices' gates

This is a side-effect screen, not acceptance evidence for those rows.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import row14  # noqa: E402
import run  # noqa: E402
from harness import pdk as pdk_mod  # noqa: E402

CORES = {"pre": run.PRE_ROW14, "new": run.NETLIST}
CAPS = [(c, e) for c in run.COUTS for e in run.ESRS]
# Gate-oxide terminal pairs of the added devices.
STRESS = {"z": "v(vin)-v(xamp.z)", "buf": "abs(v(eaout)-v(xamp.x))", "sense": "v(vin)-v(eaout)",
          "mir": "abs(v(xamp.mir)-v(xamp.x))"}


def render(core: str, corner: tuple, pdk) -> str:
    mos, res, temp, vin = corner
    body = run.core_body(CORES[core]).replace("Vbreak FB FBAMP 0 ac 1", "Vbreak FB FBAMP 0")
    control = ["set num_threads=1", *[f"pre_osdi osdi/{p.name}" for p in pdk.osdi]]
    for i, load in enumerate(run.LOADS):
        for j, (cout, esr) in enumerate(CAPS):
            control += [f"alter iload dc = {load!r}", f"alter cout = {cout!r}",
                        f"alter resr = {esr or 1e-6!r}", "ac dec 10 1k 100k",
                        "let p = -db(v(vout))", "let a = p[0]", "let b = p[length(p)-1]",
                        f"echo ROW psrr {i} {j} $&a $&b", "destroy all"]
    control += ["alter @iload[pwl] = [ 0 1m 100u 1m 101u 50m 300u 50m 301u 1m 500u 1m ]"]
    for j, (cout, esr) in enumerate(CAPS):
        control += [f"alter cout = {cout!r}", f"alter resr = {esr or 1e-6!r}",
                    "tran 0.2u 500u 0 0.2u",
                    "meas tran v0 find v(vout) at=99u", "meas tran lo min v(vout) from=100u to=300u",
                    "meas tran hi max v(vout) from=300u to=500u",
                    "meas tran e1 find v(vout) at=120u", "meas tran e2 find v(vout) at=321u",
                    f"echo ROW step {j} $&v0 $&lo $&hi $&e1 $&e2", "destroy all"]
    control += ["alter iload dc = 0", "alter @iload[pwl] = [ 0 0 1 0 ]", "alter cout = 1u", "alter resr = 1e-6",
                "alter @ven[pwl] = [ 0 0 1 0 ]", f"alter ven dc = 0", "op",
                "let i = -i(vin)", "echo ROW off $&i", "destroy all",
                f"alter @ven[pwl] = [ 0 0 20u 0 21u {vin} 4m {vin} ]",
                "tran 1u 4m 0 1u", "meas tran pk max v(vout)", "meas tran end find v(vout) at=4m"]
    words = "$&pk $&end"
    if core == "new":
        for name, expr in STRESS.items():
            control += [f"let s_{name} = {expr}", f"meas tran m_{name} max s_{name}"]
            words += f" $&m_{name}"
    control += [f"echo ROW en {words}"]
    return "\n".join([
        f"* row 14 side effects {core} {row14.corner_id(*corner)}; rendered by row14_side.py",
        f'.lib "models/cornerMOShv.lib" mos_{mos}', f'.lib "models/cornerRES.lib" res_{res}',
        '.lib "models/cornerCAP.lib" cap_typ', f".options temp={temp} tnom=27",
        f'.include "{core}.spice"',
        f"Vin VIN 0 dc {vin:.2f} ac 1", "Vref VREF 0 dc 1.2", "Ibias IBIAS 0 dc 2u",
        "Iload VOUT 0 dc 0 pwl(0 0 1 0)", "Cout VOUT COUTN 1u", "Resr COUTN 0 1e-6",
        "Vgnd VSS 0 dc 0", body, f"Ven EN 0 dc {vin:.2f} pwl(0 {vin:.2f} 1 {vin:.2f})",
        ".control", *control, ".endc", ".end", ""])


def stage(work: Path) -> Path:
    row14.require_fresh(work)
    pdk = pdk_mod.find_pdk(row14.SIM)
    for sub, files in (("models", pdk.model_closure()), ("osdi", pdk.osdi)):
        (work / sub).mkdir(parents=True, exist_ok=True)
        for source in files:
            (work / sub / source.name).write_bytes(source.read_bytes())
    inputs = [{"path": f"osdi/{p.name}", "name": f"osdi/{p.name}"} for p in pdk.osdi]
    decks = []
    for core, path in CORES.items():
        (work / f"{core}.spice").write_text(path.read_text())
        for corner in row14.corners():
            uid = f"{core}-{row14.corner_id(*corner)}"
            (work / f"{uid}.spice").write_text(render(core, corner, pdk))
            decks.append({"id": uid, "deck": f"{uid}.spice", "inputs": inputs,
                          "outputs": [], "timeout_s": 900})
    (work / "provenance.json").write_text(json.dumps(
        {"pdk_version": pdk.version, "netlist_sha256": {c: row14.sha256(p) for c, p in CORES.items()},
         "file_sha256": pdk.file_hashes()}, indent=1) + "\n")
    request = work / "request.json"
    request.write_text(json.dumps(
        {"engine": "ngspice", "models": {"pdk": "ihp-sg13g2"}, "options": {"max_workers": 16},
         "batch": {"job_timeout_s": 3600}, "decks": decks}, indent=1) + "\n")
    return request


def read_rows(log: str) -> list[list[str]]:
    return [line.split()[1:] for line in log.splitlines() if line.startswith("ROW ")]


def reduce(work: Path, record: str) -> int:
    records = HERE / "records"
    if list(records.glob(f"{record}.row14-side.*")):
        raise SystemExit("record exists; records are append-only")
    out, missing = [], 0
    for core in CORES:
        for corner in row14.corners():
            unit = row14.find_unit(work / "out", f"{core}-{row14.corner_id(*corner)}")
            rows = read_rows(row14.unit_log(unit)) if unit else []
            if len(rows) != 26:           # 18 psrr + 6 step + off + en
                missing += 1
                continue
            for words in rows:
                out.append([core, row14.corner_id(*corner), corner[3], *words])
    text = io.StringIO()
    csv.writer(text, lineterminator="\n").writerows(
        [["core", "corner", "vin_v", "kind", "values..."], *out])
    import lzma
    (records / f"{record}.row14-side.csv.xz").write_bytes(lzma.compress(text.getvalue().encode()))
    lines = [f"# Side effects of the row 14 repair, record {record}", "",
             f"Simulated. {len(row14.corners())} PVT/supply corners per core; "
             f"{missing} corner decks missing or incomplete.", "",
             "| quantity | pre | new |", "|---|---|---|"]
    table = {}
    for core in CORES:
        rows = [r for r in out if r[0] == core]
        psrr = [r for r in rows if r[3] == "psrr"]
        step = [r for r in rows if r[3] == "step"]
        en = [r for r in rows if r[3] == "en"]
        for i, load in enumerate(run.LOADS):
            sel = [r for r in psrr if r[4] == str(i)]
            for k, (label, bar) in enumerate((("1 kHz", 50), ("100 kHz", 20))):
                vals = [float(r[6 + k]) for r in sel]
                table.setdefault(f"PSRR {label}, {load * 1e3:g} mA: worst dB (points <= {bar})",
                                 []).append(f"{min(vals):.1f} ({sum(v <= bar for v in vals)}"
                                            f"/{len(vals)})")
        for j, (cout, esr) in enumerate(CAPS):
            sel = [[float(v) for v in r[5:10]] for r in step if r[4] == str(j)]
            droop = [v0 - lo for v0, lo, hi, _, _ in sel]
            over = [hi - v0 for v0, lo, hi, _, _ in sel]
            late = sum(abs(a - 1.8) > 0.018 or abs(b - 1.8) > 0.018 for _, _, _, a, b in sel)
            table.setdefault(f"step {cout * 1e6:g} uF {esr:g} ohm: worst droop / overshoot mV; "
                             "runs outside 1.8 V +-1 % 20 us after an edge", []).append(
                f"{max(droop) * 1e3:.0f} / {max(over) * 1e3:.0f}; {late}/{len(sel)}")
        off = [float(r[4]) for r in rows if r[3] == "off"]
        table.setdefault("V_IN current at EN = 0, max uA", []).append(f"{max(off) * 1e6:.2f}")
        table.setdefault("enable edge: V_OUT peak V (min to max)", []).append(
            f"{min(float(r[4]) for r in en):.3f} to {max(float(r[4]) for r in en):.3f}")
        table.setdefault("V_OUT 4 ms after enable (min to max)", []).append(
            f"{min(float(r[5]) for r in en):.4f} to {max(float(r[5]) for r in en):.4f}")
    lines += [f"| {k} | {v[0]} | {v[1]} |" for k, v in table.items()]
    en = [r for r in out if r[0] == "new" and r[3] == "en"]
    lines += ["", "Largest voltage on the added devices during the enable run (V): " + ", ".join(
        f"{name} {max(float(r[6 + k]) for r in en):.3f}" for k, name in enumerate(STRESS)) + "."]
    (records / f"{record}.row14-side.md").write_text("\n".join(lines) + "\n")
    (records / f"{record}.row14-side.provenance.json").write_text(
        (work / "provenance.json").read_text())
    print("\n".join(lines))
    return missing


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("run", "stage", "reduce"))
    ap.add_argument("dir", type=Path)
    ap.add_argument("record", nargs="?")
    ap.add_argument("--wait", type=int, default=600)
    opts = ap.parse_args()
    work = opts.dir.resolve()
    if opts.command == "reduce":
        if not opts.record:
            ap.error("reduce needs a record id")
        sys.exit(1 if reduce(work, opts.record) else 0)
    request = stage(work)
    if opts.command == "run":
        sys.exit(row14.submit(work, request, opts.wait))


if __name__ == "__main__":
    main()
