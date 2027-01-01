#!/usr/bin/env python3
"""Replay PR 38's closed-loop load perturbation on a staged row 14 netlist."""
import argparse
import math
import subprocess
import tempfile
from pathlib import Path

import row14


def check(stage: Path) -> bool:
    corner = ("tt", "typ", 27, 3.30)
    uid = row14.deck_id("outer", corner, 0)
    # Restore the direct feedback connection for transient analysis. The
    # impedance probes connect the loop at DC only.
    source = (stage / f"{uid}.spice").read_text()
    circuit, control = source.split(".control\n")
    # Keep the kick's transient integration settings independent of the
    # loop sweep's tighter DC operating-point solve.
    circuit = circuit.replace(row14.OP_TOLERANCES + "\n", "")
    circuit = circuit.replace(row14.OUTER_PORTS, "Vfb FB FBAMP 0")
    circuit = circuit.replace("Iload VLOAD 0 dc 0", "Iload VLOAD 0 dc 49.95m "
                              "pwl(0 49.95m 10u 49.95m 10.1u 50m 100u 50m)")
    circuit = circuit.replace("Cout VOUT 0 1u", "Cout VOUT 0 0.33u")
    setup = control.split("alter iload", 1)[0]
    ok = True
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for name in ("models", "osdi", "outer.spice"):
            (work / name).symlink_to(stage / name)
        for step in ("5n", "2.5n"):
            deck = work / "kick.spice"
            deck.write_text(circuit + ".control\n" + setup + f"tran {step} 100u 0 {step}\n"
                            "meas tran lo min v(vout) from=80u to=100u\n"
                            "meas tran hi max v(vout) from=80u to=100u\n"
                            "let tend = vecmax(time)\necho HOLD $&lo $&hi $&tend\n.endc\n.end\n")
            result = subprocess.run(["ngspice", "-b", deck.name], cwd=work, capture_output=True,
                                    text=True, timeout=120, check=True)
            values, = [line.split()[1:] for line in result.stdout.splitlines()
                       if line.startswith("HOLD ")]
            low, high, end = map(float, values)
            print(f"max step {step} s, 80-100 us: {low:.6f}..{high:.6f} V")
            ok &= (end >= 100e-6 * (1 - 1e-9) and math.isfinite(low) and math.isfinite(high)
                   and 1.8 * 0.98 <= low <= high <= 1.8 * 1.02 and high - low < 0.001)
    return ok


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    raise SystemExit(0 if check(parser.parse_args().stage.resolve()) else 1)
