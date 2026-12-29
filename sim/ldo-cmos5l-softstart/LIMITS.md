# Pass limits, written before the first run of the candidate

Committed before `softstart_core.spice` was simulated at any point. They are
not edited afterwards. Targets are the **draft** rows of the repo `README.md`
(issue #1 has not ratified them). All figures are simulated.

## The seven points

Typical resistors. Points 1 to 3: 1 mA, 1 uF, ESR 0.

1. tt, 27 C, 3.30 V
2. ff, 27 C, 3.63 V (0.5 us step cap)
3. ss, -40 C, 3.63 V (0.5 us step cap)
4. to 7. tt, 27 C, 3.63 V, 0 and 50 mA, each with 0.33 uF / 0 ohm and 4.7 uF / 0.5 ohm

Loads are resistors (1.8 V / load); 0 mA is no resistor. Step cap 1 us elsewhere.
EN profile: enable at 1 ms, disable at 7 ms, re-enable at 9 ms (1 us edges),
end at 15 ms.

## Clauses (every one at every point)

| clause | limit |
|---|---|
| start | `startup_eval.py`: in 1.764 to 1.836 V within 3 ms of EN = VIN/2 and stays; peak <= 1.836 V; no drop below the running maximum over 1 mV |
| re-enable | the same three, on the second edge. VOUT at that edge is reported |
| vsg | pass-device VIN - EAOUT <= 3.3 V, both windows |
| current | peak supply current <= 1.25 x (Cout x 1.8 V / Tramp + Iload) + 1 mA, both windows |
| ramp | Tramp = (SSR 10 to 90 % of 1.2 V) / 0.8 in the start window, 150 to 600 us |

Off-state |VOUT| <= 50 mV is the evaluator's own check. It is reported in its
own column and is not part of the soft start's verdict (the source found the
hot no-load off state already exceeds it). None of the seven points is hot.

## Quick off-and-on (same seven points, reported beside the seven)

EN low for 5 us only (disable at 7 ms, re-enable at 7.005 ms, end 12.2 ms).
An output loaded at 50 mA falls before any loop can act, so the 1 mV clause is
applied from the lowest VOUT after the second edge, not from the edge. Peak,
3 ms, vsg and current limits are as above.

## Settled, against the unmodified core (45 corners, VIN 2.97/3.30/3.63, 0 and 50 mA)

| quantity | limit |
|---|---|
| quiescent current, load excluded, 2 uA bias sink included | < 30 uA |
| \|VOUT with soft start - VOUT without\| | <= 1 mV |

## Control

The unmodified 1.2 V core runs the same startup bench at the same points.
