"""Timestep and ripple-phase checks for the final pass-gate stress record."""
import csv
import math
import statistics
import subprocess
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise


#: Nominal time of each stimulus edge that is swept over a ripple cycle. A load
#: step from a DC operating point (step_up) keeps its fixed edge time.
EDGES = {"en_fall": 600e-6, "step_down": 400e-6}
PRE_EDGE_WINDOW = 30e-6


def ripple_period(wave, edge):
    """Find the settled VOUT ripple period before an EN fall or load release."""
    with wave.open() as source:
        return period_from_samples(pre_edge_samples(source, edge), edge)


def pre_edge_samples(wave, edge):
    """Keep the samples used to measure the period, without the rest of the trace."""
    next(wave, None)
    for line in wave:
        time = float(line.split()[0])
        if not math.isfinite(time):
            raise ValueError("non-finite pre-edge time")
        if time >= edge:
            break
        if time >= edge - PRE_EDGE_WINDOW:
            yield line


def period_from_samples(samples, edge):
    """Measure the period from the saved pre-edge sample window."""
    points = []
    gates = []
    for line in samples:
        time, vin, _, vout, gate = map(float, line.split())
        if not all(map(math.isfinite, (time, vin, vout, gate))):
            raise ValueError("non-finite pre-edge waveform")
        if not edge - PRE_EDGE_WINDOW <= time < edge or (points and time <= points[-1][0]):
            raise ValueError("invalid time in pre-edge waveform")
        points.append((time, vout))
        gates.append((time, abs(vin - gate)))
    if not points or points[0][0] > edge - 29e-6 or points[-1][0] < edge - 1e-6:
        raise ValueError("missing pre-edge waveform")
    if max(v for _, v in points) - min(v for _, v in points) < 1e-4:
        # A quiet output capacitor alone does not establish a stationary gate.
        points = gates
    levels = [v for _, v in points]
    low, high = min(levels), max(levels)
    if high - low < 1e-4:
        return 0.0
    mid = (low + high) / 2
    crossings = []
    for i, ((t, v), (t1, v1)) in enumerate(pairwise(points)):
        if v < mid <= v1:
            crossings.append((i + 1, t + (t1 - t) * (mid - v) / (v1 - v)))
    if len(crossings) < 6:
        raise ValueError("fewer than five complete pre-edge ripple cycles")
    recent = crossings[-6:]
    periods = [b[1] - a[1] for a, b in pairwise(recent)]
    period = statistics.median(periods)
    if (period <= 0 or edge - recent[-1][1] > 1.1 * period
            or any(abs(t / period - 1) > 0.10 for t in periods)):
        raise ValueError("pre-edge ripple period is unresolved")
    # Check that the periodic input is settled in amplitude as well as timing.
    cycles = [levels[a[0]:b[0]] for a, b in pairwise(recent)]
    for extrema in (list(map(min, cycles)), list(map(max, cycles))):
        if max(extrema) - min(extrema) > 0.05 * (high - low):
            raise ValueError("pre-edge ripple amplitude is unresolved")
    return period


def compare_grids(coarse, fine, tolerance, limit, prior_peak=0.0):
    """Check step refinement on common phases and phase refinement at the fine step."""
    if not coarse or len(fine) != (1 if len(coarse) == 1 else 2 * len(coarse)):
        raise ValueError("incomplete phase grid")
    if not all(math.isfinite(x) for x in [prior_peak, *coarse, *fine]):
        raise ValueError("invalid peak")
    same = max(fine[::2])
    step_error = abs(max(coarse) - same)
    phase_error = max(fine) - same
    upper = max(prior_peak, max(coarse), max(fine)) + tolerance
    return step_error, phase_error, upper, step_error + phase_error <= tolerance and upper <= limit


def run(pending, inputs, scratch, workers, simulate, limit, tolerance, csv_path):
    """Double the phase density while quartering the max step, up to two further cuts."""
    scratch = scratch.resolve()
    scratch.mkdir(parents=True)
    details = [
        "", "### Final edge bounds", "",
        "Each phase sweep delays the edge across one measured pre-edge VOUT ripple period.",
        "The envelope covers the last ripple cycle and the complete post-edge window.",
        "A stationary input or a fixed stimulus uses a single phase. At successive refinements,",
        "the common-phase timestep change plus the phase-grid change must be ≤ 5 mV.",
        "The reported upper estimate adds 5 mV to the largest peak observed for that",
        "unit and state over the original timestep checks and all phase grids.", "",
        f"[Per-phase event peaks, envelope peaks and times]({csv_path.name})", "",
        "| Unit | State | Period (µs) | Finest step (ns) | Phases | Step Δ (mV) | Phase Δ (mV) | Upper (V) | Result |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    unresolved = 0
    with ThreadPoolExecutor(max_workers=workers) as pool, csv_path.open("x") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(("id", "state", "period_s", "dt_s", "phase", "phases", "delay_s",
                         "event_peak_v", "event_time_s", "envelope_v", "envelope_time_s"))
        for unit, state, wave in pending:
            uid = unit["id"]
            try:
                edge = EDGES.get(state)
                period = ripple_period(wave, edge) if edge else 0.0
                phases = 4 if period else 1
                dt = unit["dt"]
                previous = []
                prior_peak = unit.get("prior_peak_v", 0.0)
                for level in range(3):
                    jobs = [pool.submit(simulate, unit, state, period, period * index / phases, dt,
                                        inputs, scratch / uid / state / f"{level}-{index}")
                            for index in range(phases)]
                    grid = [job.result() for job in jobs]
                    peaks = []
                    for index, (event, event_time, envelope, time) in enumerate(grid):
                        if not 0 <= event <= envelope or not math.isfinite(envelope):
                            raise ValueError("invalid event envelope")
                        writer.writerow((uid, state, period, dt, index, phases, period * index / phases,
                                         event, event_time, envelope, time))
                        peaks.append(envelope)
                    if max(peaks) > limit:
                        raise ValueError(f"observed envelope {max(peaks):.6f} V exceeds rating")
                    if previous:
                        step, phase, upper, passed = compare_grids(previous, peaks, tolerance, limit, prior_peak)
                        details.append(f"| `{uid}` | {state} | {period * 1e6:.4f} | {dt * 1e9:g} | "
                                       f"{phases} | {step * 1e3:.3f} | {phase * 1e3:.3f} | "
                                       f"{upper:.6f} | {'converged' if passed else 'unresolved'} |")
                        if passed:
                            break
                    prior_peak = max(prior_peak, max(peaks))
                    previous = peaks
                    dt /= 4
                    if period:
                        phases *= 2
                else:
                    unresolved += 1
            except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
                details.append(f"| `{uid}` | {state} | | | | | | | incomplete: {error} |")
                unresolved += 1
    return details, unresolved
