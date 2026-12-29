#!/usr/bin/env python3
"""Write the trivial cells used to prove the pinned `klt drc` deck runs.

trivial_cell.gds: one 1 x 1 um Metal1 square (layer 8/0), expected clean.
trivial_cell_bad.gds: one 0.05 um wide Metal1 bar, expected to violate
Metal1 minimum width, which shows the deck really reads the layer.

Needs the `klayout` Python package (it ships in klt's own environment).
"""

from pathlib import Path

import klayout.db as kdb

HERE = Path(__file__).resolve().parent

for name, width_um in (("trivial_cell", 1.0), ("trivial_cell_bad", 0.05)):
    layout = kdb.Layout()
    layout.dbu = 0.001
    cell = layout.create_cell(name)
    cell.shapes(layout.layer(8, 0)).insert(kdb.DBox(0, 0, width_um, 1.0))
    options = kdb.SaveLayoutOptions()
    options.gds2_write_timestamps = False
    layout.write(str(HERE / f"{name}.gds"), options)
