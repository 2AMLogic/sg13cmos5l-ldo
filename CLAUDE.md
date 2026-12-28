# sg13cmos5l-ldo — agent instructions

Open-source canary block: a low-dropout voltage regulator on the IHP SG13CMOS5L PDK,
designed and verified by AI agents — an **analog** block.

- **PDK**: IHP SG13CMOS5L (open PDK).
  Schematics in xschem, simulation in ngspice.
  Layout, DRC, and LVS go through klayout-tools (`klt`).
- **Friction protocol (the canary's job)**: every time klayout-tools is
  awkward, missing a capability, or wrong for what you need, file an issue at
  `2AMLogic/klayout-tools` describing the tool gap generically — that tracker is
  scoped to the tool, so keep design-specific detail (spec values, this repo's
  content) out of it and describe the gap, not the design.
- **Verification is the product**: no claim without a testbench. Recorded
  results are append-only evidence; a result is not superseded by deletion, it
  is superseded by a later record that says why.
- Spec changes go through `spec/` with a decision record. Agents do not relax
  the ratified spec to make a result pass.
- **Ratification is a merged PR, and the status line merges with it.**
  Open the record's PR with `Status: proposed`. When ready, set
  `Status: RATIFIED` or mark only the ratified rows for a partial ratification.
  Push the status change in the ratifying PR before requesting any review.
  A change to a spec row or bound needs an EE review and a market review; a
  process record (no spec row or bound) needs only the EE review, and a record
  whose classification is unclear gets both. The reviewers must be distinct,
  and neither may have authored the PR or the design. They follow
  centrally pinned instructions and record their reviews against that head.
  Once the operator ratifies and `2am/ratification` turns green, merge that
  head. If you push again, repeat the reviews that apply on the new head
  before the operator ratifies it. Keep reviewer files out of this repo.
- **Scope discipline: start from the existing core, and do not redesign it.**
  `2AMLogic/sg13g2-ldo` already holds an SG13CMOS5L core, benches and layout.
  Take them by a pinned commit in `reuse.lock.json`, or migrate files with a
  decision record. File defects in the inherited circuit there too.
- **The error amplifier stays inside the core.** Do not swap in a standalone
  op-amp. The core's amplifier uses 3.3 V devices and the whole core draws
  21.7–24.7 µA at no load. The standalone SG13G2 op-amp is a 1.2 V design
  ratified at up to 119.7 µA (`sg13g2-ldo` DR-0016). Reopen this only if a
  3.3 V op-amp that fits the current budget exists.
- **The reference is 1.2 V, not 0.9 V.** The inherited divider and compensation
  were tuned for an ideal 0.90 V source. Any stability number from before the
  change does not carry over.
- **One operating point proves nothing about stability.** The inherited loop
  passes at 1 mA and 1 µF, and fails elsewhere in its own specified window.
  State load, capacitor and ESR on every stability and PSRR figure.
- **No SiGe HBT, no MIM capacitor, no isolated NMOS.** The metal-metal (MoM)
  capacitor models return one nominal value at every corner. A capacitor corner
  sweep therefore shows nothing. Sweep the value explicitly.

## Harness bootstrap

Copy the environment half from `2AMLogic/sg13cmos5l-bandgap`: `sim/pdk.json`
(the pinned PDK commit), `sim/env.sh`, `sim/smoke/` and the way its runner
stages model files. Copy the bench half from `2AMLogic/sg13g2-ldo`:
`sim/ldo-cmos5l-pvt-sweep/` (loop gain, PSRR, DC, startup). Do not start a third
harness. See issue #2.

Harness notes (see `sim/README.md`):

- `sim/harness` loads one model library per device family (`model_libs` in
  `sim/pdk.json`) and the compiled (OSDI) models, and copies both beside each
  deck. Do not `.lib` model files straight from an IHP-Open-PDK git checkout:
  its links into `ihp-sg13g2` make ngspice load the SG13G2 `cap_cmomi` model.
- Transistor mismatch is off by default at the pinned PDK commit. Set `mm_ok=1`
  on each transistor card, or a Monte Carlo run shows zero spread.

<!-- BEGIN LOOM ORCHESTRATION -->
This repository uses [Loom](https://github.com/2AMLogic/loom) for AI-powered development orchestration — see the Loom repository for the full guide (roles, labels, worktrees, configuration). When installed, Loom also writes a locally-substituted copy of that guide to `.loom/CLAUDE.md`.

Work is coordinated through `loom:` labels on issues and pull requests, and the same roles run either under `loom-daemon` or by hand in an attended session — daemon mode is optional. Create the labels once with `.loom/scripts/sync-labels.sh` (an install ships `.github/labels.yml` but does not create the labels on the forge). A pull request ready for review carries `loom:review-requested`; Judge reviews it and applies `loom:pr` (approved) or `loom:changes-requested`; Doctor fixes a `loom:changes-requested` pull request and returns it to `loom:review-requested`. Only a `loom:pr` pull request gets merged, and always via this repo's merge script (`.loom/scripts/merge-pr.sh`) — never a raw forge merge command such as `gh pr merge`. Full state machine: `.loom/docs/label-state-machine.md`.
<!-- END LOOM ORCHESTRATION -->

<!-- BEGIN REPO-SKILLS -->
This repository has [Repo Skills](https://github.com/2AMLogic/repo) v0.31.17 installed —
general repository hygiene and environment commands invoked as `/repo:<command>`. Run
`/repo:help` for the command list, or see `.claude/skills/repo/SKILL.md` for the full
guide. Hygiene commands apply safe, reversible fixes by default and report each
change; run with `--ask` to review first, and `--prune` to allow irreversible
removals. Managed by `install.sh` — edit outside the markers only.
<!-- END REPO-SKILLS -->
