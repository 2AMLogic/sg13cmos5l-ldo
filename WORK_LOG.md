# Work Log

Chronological record of completed work in this repository, maintained by the Guide role.

Entries are grouped by date, newest first. Each entry references the merged PR or closed issue.

<!-- Maintained automatically by the Guide triage agent. Manual edits are fine but may be overwritten. -->

## Archives

## Entries

### 2026-12-31

- **PR #46**: Share two-injection reconstruction across simulation reducers
- **PR #45**: Parse each PVT loop-gain and PSRR trace once
- **PR #44**: fix: finalize simulation bundles after writing their records
- **PR #43**: Remove the stale Testbench.include_path accessor
- **PR #42**: refactor: pass the core key to the soft-start DC filename helper
- **PR #36**: Row 1: clamp the pass-gate V_SG within 3.3 V
- **PR #33**: fix: raise no-load supply rejection across regulator corners
- **PR #7**: spec: target specification and partial ratification of the reference interface (#1)
- **Issue #40** (closed): Share two-injection return-ratio reconstruction between simulation reducers
- **Issue #35** (closed): Parse each PVT loop-gain and PSRR trace once
- **Issue #41** (closed): Finalize a simulation bundle only after writing its record
- **Issue #39** (closed): Remove the stale Testbench.include_path accessor
- **Issue #23** (closed): Pass the core name directly to the soft-start DC filename helper
- **Issue #31** (closed): Row 1: keep the pass-gate V_SG within 3.3 V (3.628 V measured)
- **Issue #29** (closed): Row 9: raise PSRR at 1 kHz above 50 dB (45.7 dB measured)
- **Issue #1** (closed): Take the draft target specification through EE and market review

### 2026-12-30

- **PR #24**: Select a test-only soft start that survives quick re-enable
- **PR #20**: feat(sim): bring point-6 quick re-enable within its current bound
- **PR #22**: Remove the uncalled dc_metrics() function from the migrated DC parser
- **PR #19**: Measure the amplifier's inner loop and add soft-start candidate 4 (DR-0008)
- **PR #18**: Soft start candidate 3: a load-following zero stops the point 6 ringing (not yet accepted)
- **Issue #5** (closed): Design a soft start that also survives a quick off-and-on
- **Issue #14** (closed): Remove the uncalled dc_metrics() function from the migrated DC parser

### 2026-12-29

- **PR #17**: Measure point 6 startup stability and candidate 2 quiescent current
- **PR #15**: Soft start candidate 2: slow-start bias and enable kick (#5)
- **PR #13**: Finish the 1.2 V core's corner grid: dropout, loop gain, amplifier input range
- **PR #12**: Soft start candidate (test-only): point 1 misses the current limit; six points not yet run
- **PR #10**: Screen a load-following compensation zero: none passes all six points (#4)
- **PR #11**: Simulate the regulator with the real bandgap (accuracy, PSRR, startup, Monte Carlo)
- **PR #9**: Bring in the SG13CMOS5L LDO core and re-reference it to 1.2 V (partial PVT results)
- **Issue #3** (closed): Finish the 1.2 V core's corner grid: dropout, loop gain and amplifier input range
- **Issue #4** (closed): Test a compensation zero that follows the load, to fix stability at 0 mA and at heavy load
- **Issue #6** (closed): Simulate the regulator with the real bandgap: accuracy, supply rejection, start order and bias

### 2026-12-28

- **PR #8**: Run the sim harness on the pinned SG13CMOS5L PDK with a smoke bench
- **Issue #2** (closed): Get the simulation harness running with one smoke simulation on the real SG13CMOS5L PDK
