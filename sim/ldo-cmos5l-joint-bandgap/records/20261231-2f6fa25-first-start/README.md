# First start with the 1.200 V ideal reference

**90/90 pass both limits, with zero missing or invalid traces.** Every output
started at 0 V and was observed through 3.2 ms after the start of EN.
The highest peak was 1.8014926 V (0.08292 % overshoot). Every output entered
and stayed in 1.764–1.836 V within 247.77 µs. [Per-case log](cases.csv)

| Measured extreme | Limit | MOS / resistor / temperature | VIN ramp | ngspice waveform |
|---|---|---|---:|---|
| Peak 1.8014926 V | ≤ 1.836 V | fs / wcs / 125 °C | 10 µs | [Fast ramp](su-fs-wcs-125c-supply-first-r10-noload.dat.xz) |
| Peak 1.8014926 V | ≤ 1.836 V | fs / wcs / 125 °C | 200 µs | [Slow ramp](su-fs-wcs-125c-supply-first-r200-noload.dat.xz) |
| Settling 247.76946 µs | ≤ 3000 µs | ff / wcs / 125 °C | 200 µs | [Longest settling](su-ff-wcs-125c-supply-first-r200-noload.dat.xz) |

## Circuit and stimulus

The bare amplifier applies the full reference when EN rises. The pass device
charges the output above target, and at no load the output is still high at
the end of the run. At tt/typ/27 °C with the 10 µs VIN ramp the bare circuit
ended at 2.047040 V. The repaired circuit peaks at 1.8013271 V and ends at
1.8002264 V. [Bare-core record](../20261229-045414-751b8a4.startup.csv)

In the repaired amplifier, Mssreset holds the ramp capacitor at VSS while
disabled. When enabled, Msscharge mirrors a fraction of the bias current
into the 40 × 40 µm MoM capacitor. Mssin shares the reference transistor's
source and drain. Its gate follows the ramp, so the amplifier starts with a
low target. As the ramp passes VREF, the reference transistor takes over.
[Amplifier schematic](../../../../design/sg13cmos5l/ldo_erramp_cmos5l.sch)

The sweep crosses tt/ff/ss/sf/fs, typ/bcs/wcs, −40/27/125 °C and the two
VIN ramps. VIN starts rising at 100 µs and reaches 3.30 V in 10 or 200 µs.
EN rises to 3.30 V in 1 µs starting 300 µs later. The output sees 1 µF,
zero ESR and no external load. The bias sink draws zero at or below 0 V,
rises linearly to 2 µA at IBIAS = 0.2 V, then holds at 2 µA.
[Historical startup deck](../../testbench/startup.spice.tmpl)

The reducer grades the ideal-reference column `v(vouti)` from the start of
the EN ramp, at 410 or 600 µs. It takes the maximum through the final sample
and reports the first in-band sample following the last out-of-band sample.
The historical 2 µs maximum timestep applies to all 90 cases. A second
90-case sweep at a 1 µs cap also passed, with a 1.8014921 V maximum and
246.68 µs latest settling. Monotonicity and the broader operating window
remain open under row 13. [Target specification](../../../../spec/target-spec.md)

## Reproduction

Design revision `2f6fa25e62b63c56f21b7fb9693b552f9107cae1`, run and reducer
revision `3898da8d2aa0710da6488e36f59c8c418e7c67ba`. Xschem 3.4.7
regenerated both committed netlists byte for byte. The staged regulator
SHA-256 was `e509a88f48db29ba8e252ffb4e9bcd6098cff087a33a27347d15843d7a5f6e9a`.

Local ngspice 47 ran the decks through KLT `0.10.15.dev615+ga14b44f11295`.
The IHP-Open-PDK pin was `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`.
The compiled models came from that checkout's CMOS5L
`libs.tech/verilog-a/openvaf-compile-va.sh --compile-model-generic`, using
OpenVAF-Reloaded v24.0.2mob. Each CSV row gives the SHA-256 of its original
uncompressed waveform. [Staged model and netlist hashes](provenance.json) ·
[Commands to stage, simulate and reduce](../../README.md#first-start-replay-for-issue-30)
