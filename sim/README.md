# sim

Testbenches and PVT corner results (ngspice). `harness/` is the runner (see
[harness/README.md](harness/README.md)); `smoke/` is the PDK bring-up bench.
Every figure here is **simulated**.

| Path | What |
|---|---|
| `pdk.json` | PDK pin, model library per device family, compiled models |
| `toolchain.json` | Pins checked before anything runs: PDK commit, ngspice >= 43, Python |
| `env.sh` | `source` it: finds `PDK_ROOT`, refuses a wrong revision or a missing `ihp-sg13g2` |
| `smoke/` | One `sg13_hv_pmos`, one `rhigh`, one `cap_cmomi` (DC point and a 1 MHz AC run) |
| `ldo-cmos5l-pvt-sweep/` | The regulator core's DC, loop-gain, PSRR and input-range benches ([README](ldo-cmos5l-pvt-sweep/README.md)) |
| `ldo-cmos5l-joint-bandgap/` | The regulator with the real bandgap as its reference: DC, PSRR, startup, load step, Monte Carlo ([README](ldo-cmos5l-joint-bandgap/README.md)) |
| `ldo-cmos5l-softstart/` | Test-only soft starts around the original core, and PSRR and loop gain on the current design ([README](ldo-cmos5l-softstart/README.md)) |
| `ldo-cmos5l-gate-clamp/` | Pass-gate \|V_SG\| against 3.3 V: DC states, enable edges, load steps, output short ([README](ldo-cmos5l-gate-clamp/README.md)) |
| `tests/` | The refusals, shown on throwaway PDK trees; no simulator needed |

## From a clean checkout

All commands run from the repo root on Linux x86_64. Needed: `git`, `curl`,
`dpkg-deb`, Python >= 3.10, and ngspice >= 43 built with OSDI support.
ngspice 42 (Ubuntu 24.04 apt) cannot load these models. Use ngspice 47 with
SuiteSparse KLU for the row 14 regulator-loop replay. The sample build
below disables KLU and can be used for the other benches.

### 1. ngspice (skip if `ngspice --version` says 43 or newer)

The same build as `2AMLogic/sg13cmos5l-bandgap` `sim/README.md`:

```bash
mkdir -p sim/build && (cd sim/build &&
  curl -fsSLO https://downloads.sourceforge.net/project/ngspice/ng-spice-rework/old-releases/46/ngspice-46.tar.gz &&
  echo "a0d1699af1940b06649276dcd6ff5a566c8c0cad01b2f7b5e99dedbb4d64c19b  ngspice-46.tar.gz" | sha256sum -c &&
  tar -xzf ngspice-46.tar.gz && mkdir -p ngspice-obj && cd ngspice-obj &&
  ../ngspice-46/configure --prefix="$PWD/../ngspice-46-install" --with-x=no --disable-debug --enable-osdi --enable-klu=no &&
  make -j2 && make install)
export PATH="$PWD/sim/build/ngspice-46-install/bin:$PATH"
```

### 2. PDK at the pinned commit

```bash
git init -q sim/build/IHP-Open-PDK
git -C sim/build/IHP-Open-PDK fetch --depth 1 https://github.com/IHP-GmbH/IHP-Open-PDK f7bca32694fe3d58be0cc7d9df4b9f5db7161a14
git -C sim/build/IHP-Open-PDK checkout -q FETCH_HEAD
export PDK_ROOT="$PWD/sim/build/IHP-Open-PDK" PDK=ihp-sg13cmos5l
```

On a 2AM fleet host the PDK is already in `~/share/pdk` with its `.osdi` files:
skip steps 2 and 3.

### 3. Build the compiled models

The PDK ships Verilog-A sources, not `.osdi` files. The bandgap's pinned builder
fetches a checksum-verified `openvaf-r` and builds the MOS and resistor models.
It does **not** build the capacitor models, so the second command does.

```bash
git clone -q https://github.com/2AMLogic/sg13g2-bandgap sim/build/sg13g2-bandgap
git -C sim/build/sg13g2-bandgap checkout -q 66f9d846130fc6f06ecaa24b1021c3304496f6b9
export SG13G2_TOOLS_CACHE="$PWD/sim/build/cache"
sim/build/sg13g2-bandgap/sim/tools/build-osdi.sh

(cd "$PDK_ROOT/$PDK/libs.tech/verilog-a/cap_cmomi" &&
  LD_LIBRARY_PATH="$SG13G2_TOOLS_CACHE/libllvm21_21.1.8-noble_amd64/usr/lib/x86_64-linux-gnu" \
  "$SG13G2_TOOLS_CACHE/openvaf-r-v24.0.1mob-linux-x86_64/bin/openvaf-r" -D__NGSPICE__ \
  -o "$PDK_ROOT/$PDK/libs.tech/ngspice/osdi/cap_cmomi.osdi" cap_cmomi.va)
```

### 4. Check the setup and run

```bash
source sim/env.sh                                  # prints the paths, or a named error
python3 -m unittest discover -s sim/tests
cd sim
python3 -m harness.cli run smoke --no-write        # one point, local ngspice
python3 -m harness.cli selftest smoke --corners tt,ff,ss
```

To record evidence, drop `--no-write`. A single point is less than the full PVT
matrix, so it also needs `--subset-reason "<why>"`.

`selftest` runs the corners normally, then with every device family forced to
typical. It fails unless the pass-device current and the resistance move across
corners in the first run and not in the second. The capacitance does not move in
either: the PDK's capacitor corners all map to the nominal model.

## Where grids run

`--backend auto` (default) keeps a single point local and sends a grid to the
batch fleet when `KLT_SIM_BACKEND=batch`, as `klt sim` deck lists with a
600 s capacity wait. Without that variable the grid runs on local ngspice;
`--backend local` / `batch` forces either. The batch route needs `klt` at the
commit in `layout/toolchain.json` and access to the fleet.

The model files and `.osdi` files are copied into the job, so the worker uses
this machine's pinned files and reports their hashes. The job names the
`ihp-sg13g2` fleet image only for its ngspice: the published image has no
SG13CMOS5L tree.

## Linked model files

In a git checkout of IHP-Open-PDK many `ihp-sg13cmos5l` model files are links
into `ihp-sg13g2`. Loading them in place makes ngspice resolve a later bare
`.include cap_cmomi.lib` in the SG13G2 directory, which gives the SG13G2
capacitor model (here it stops with `Parameter mmax is out of bounds!`). The
harness therefore copies the model files, under their `ihp-sg13cmos5l` names,
into one flat directory beside each deck. Do the same in any hand-written deck.
