# layout

Physical verification (DRC/LVS) and its tooling. Where the artifacts land is decided by the flow this repo adopts.

`toolchain.json` pins `klt`. `trivial_cell/` is the pair of one-shape cells that
showed the pinned `klt drc --deck sg13cmos5l` runs here (`generate.py` writes
them; the `.drc.json` reports are the recorded results).
