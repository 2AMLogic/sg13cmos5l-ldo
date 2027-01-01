# Settled shutdown current of the 1.8 V regulator with a 1.200 V reference

**135 of 135 DC points passed** the open [row 11 target](../../../../spec/target-spec.md).
The maximum was **2.258738 µA at ff / bcs, 125 °C, VIN = 3.63 V**.
The minimum was 2.000015 µA at ss / bcs, −40 °C, VIN = 2.97 V.
There were no missing, duplicate or invalid points, no misses and no unsettled
replays. This is schematic simulation of the present core. The integrated rail
still needs measurement, and the core needs a recheck after soft start (#30)
and the limiter (#32) are integrated.

## What draws current

[dc.csv](dc.csv) covers tt, ff, ss, fs and sf × typ, bcs and wcs × −40, 27
and 125 °C × 2.97, 3.30 and 3.63 V. EN is grounded. There is no external
load or discharge path. The feedback divider stays connected and the 1 µF,
0 Ω ESR output capacitor is open at DC. VOUT is free to rise from leakage.
Its maximum, 91.581 mV at ff / wcs, 125 °C and 3.63 V, occurs at a different
resistor corner from the highest current.

The [bench](../../shutdown.py) grades `i_vin_a = -i(Vin)` on the unchanged
[schematic netlist](../../../../design/sg13cmos5l/netlist/ldo_core_cmos5l.spice).
That reading already includes the ideal 2 µA sink at IBIAS. The ideal 1.200 V
reference has its own source. ngspice prints with `numdgt=17`. The comparison
uses the unrounded value, with **3 µA or more a miss**. An incomplete grid or
failed settling check also prevents a pass. The bench rejects ngspice's
transient operating-point fallback because the capacitor can still be charging.

A second DC copy on a separate supply and sink exposes three VIN paths through
zero-volt series sources. Positive current flows into the copy. The table uses
all 45 rows with `temp_c = 125` in [dc.csv](dc.csv).

| Contribution | Measurement | Range at 125 °C | At maximum total |
|---|---|---:|---:|
| Bias sink | `sink_a`, prescribed | 2 µA | 2 µA |
| Pass device | `pass_a`, Vp feeds source and well of XMpass | 42.241–257.861 nA | 257.861 nA |
| Clamp stack | `clamp_a`, Vc feeds source and well of XMcl1 at the head of XMcl1–XMcl3 | −0.0023 to 0.3602 fA | 0.3366 fA |
| Remaining current | `other_a` = Vr current (`rest_a`, XMen, XMbdis and Xamp) minus the sink | 0.187–0.877 nA | 0.877 nA |

The three probe currents must sum to `-i(Vs)` within 1 pA. The copy must match
the original within 1 pA and 1 µV. The largest observed differences were
12.13 fA and 1.02 pV. The clamp readings are smaller than the variation
between copies in total current. Six hot readings have magnitude below the
hot DC absolute current tolerance (0.01 fA), including both negative readings.
Their signs do not establish reverse leakage.

## Settling with EN held low

The [waveforms](waves.csv.gz) cover the three largest unrounded DC currents.
All are at ff, 125 °C and 3.63 V. VIN, VREF and the sink are already applied.
The initial bias solve holds the 1 µF capacitor at 0 V with `.ic v(vout)=0`
and no `uic`. Time zero is release of that constraint. The capacitor charges
freely with the same 0 Ω ESR, no external load and no discharge path.
The Miller capacitor is nominal. These checks apply to this network only.

Each Gear transient runs to 4 s with a 1 ms maximum step. Current settles at
the first sample from which VIN current stays within 1 nA of DC. For both
signals to settle, VOUT must also stay within 100 µV of DC. Both must stay
in band through the end for at least 0.5 s. The last two columns show the
maximum absolute deviations from DC over all samples from 3.5 to 4 s.

| Resistor | DC VIN current (µA) | DC VOUT (mV) | Current settled (s) | Both settled (s) | ΔI (pA) | ΔV (µV) |
|---|---:|---:|---:|---:|---:|---:|
| bcs | 2.258738 | 63.665 | 0.40028 | 1.56328 | 0.00739 | 0.0333 |
| typ | 2.257644 | 77.139 | 0.53828 | 1.95028 | 0.04033 | 0.5062 |
| wcs | 2.256483 | 91.581 | 0.69528 | 2.37528 | 0.31501 | 3.9564 |

## Reproduce locally

[result.json](result.json) records the clean source commit `a4e0821`,
netlist SHA-256, tool versions, model hashes, verdict and unrounded replay
metrics. This run used Python 3.12.3, ngspice 47 and IHP-Open-PDK
`f7bca32694fe3d58be0cc7d9df4b9f5db7161a14` on Linux x86_64.
Follow the [PDK setup](../../../README.md#from-a-clean-checkout) and
[gate-clamp model build](../../README.md#from-a-clean-checkout) with
OpenVAF-Reloaded v24.0.1mob and `-D__NGSPICE__ --target_cpu sapphirerapids`.
Run from the repository root using a fresh output directory.

```bash
source sim/env.sh
python3 sim/ldo-cmos5l-gate-clamp/shutdown.py sim/build/row11-replay
```
