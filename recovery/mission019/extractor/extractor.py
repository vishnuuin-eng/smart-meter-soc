#!/usr/bin/env python3
"""Mission019 worker A: offline raw-waveform D extractor (0 sims).

Replicates the frozen bench extraction exactly (mission016/chopper/
scripts/run016.py chop_extract, reused by autonomy016 via run015):

  T = 1220.7031 ns (phi1/phi2 period; Vin toggles every T, chop every 2T)
  vs[n] = v(out) linearly interpolated at n*T + 1140 ns, n = 0..11
  dx[i] = (vs[i+4]-vs[i+3] - 0.2*sign(vs[i+4]-vs[i+3])) * 1e6  [uV], i=0..7
          (first 3 diffs discarded as settling)
  pair_avg[j] = (dx[2j] + dx[2j+1]) / 2,  j = 0..3
  D = mean(pair_avg)  [uV]

Units: time in seconds, voltage in volts, D/pair_avg/dx in uV. Anything
else (mV trace, ns timebase) is detected by the step-magnitude/coverage
checks and REJECTED, not silently rescaled.

Validity is fail-closed: status OK only if the timebase is finite,
strictly increasing, covers all 12 sample instants with no interpolation
gap > MAX_GAP_NS around a sample, no rail clipping in the settled
window, step magnitudes are ~0.2 V, and the retained diff signs match
the expected polarity pattern. Otherwise status is INVALID with named
errors and D_uv is None -- a clipped/missing/swapped trace never yields
a plausible-looking D. See README.md for derivation and ambiguities
(notably: expected sign pattern is derived, not raw-verified; the
RAW_BASELINE_REQUEST.md reproductions are the check).
"""
import bisect
import math

T_NS = 1220.7031
SAMPLE_OFFSET_NS = 1140.0
N_SAMPLES = 12
STEP_V = 0.2
DISCARD_DIFFS = 3
MAX_GAP_NS = 50.0          # frozen tran max step is 0.5 ns; 50 is generous
STEP_TOL_V = 0.05          # |diff| must be 0.2 +/- 0.05 V
RAILS_V = (0.0, 3.6)       # ff supply; clipping check margin below
CLIP_MARGIN_V = 0.002
# Retained diffs vs[4]-vs[3] .. vs[11]-vs[10]. Derived: Vin high (2.05 V)
# on even cycles, SC gain -Cs/Cf = -0.5, step into even cycle = -0.2 V.
# NOT yet verified against a raw waveform (none frozen); baseline check
# in RAW_BASELINE_REQUEST.md must confirm before any real use.
EXPECTED_SIGNS = (-1, +1, -1, +1, -1, +1, -1, +1)


def sample_times_ns():
    return [n * T_NS + SAMPLE_OFFSET_NS for n in range(N_SAMPLES)]


def sample_windows_ns(half_width_ns=25.0):
    """(centre, start, end) per sample; D uses the centre point sample
    (frozen-faithful), windows only gate trace density/coverage."""
    return [(c, c - half_width_ns, c + half_width_ns)
            for c in sample_times_ns()]


def _interp(t_ns, v, x_ns):
    i = bisect.bisect_left(t_ns, x_ns)
    if i == 0:
        return v[0]
    if i >= len(t_ns):
        return v[-1]
    t0, t1 = t_ns[i - 1], t_ns[i]
    return v[i - 1] + (v[i] - v[i - 1]) * (x_ns - t0) / (t1 - t0)


def extract_d(times_s, volts, source_label="SYNTHETIC"):
    """Extract D (uV) from a (time_s, v_out_V) trace. Returns dict with
    status OK/INVALID; D_uv/pair_avg_uv/dx_uv only when OK."""
    errors = []
    out = {"status": "INVALID", "source_label": source_label,
           "D_uv": None, "pair_avg_uv": None, "dx_uv": None,
           "sample_times_ns": sample_times_ns(), "samples_V": None,
           "errors": errors, "sims_spent": 0}
    try:
        t = [float(x) * 1e9 for x in times_s]      # to ns
        v = [float(x) for x in volts]
    except (TypeError, ValueError):
        errors.append("trace is not numeric (time_s, volts) sequences")
        return out
    if len(t) != len(v) or len(t) < N_SAMPLES:
        errors.append(f"trace length mismatch/too short: {len(t)} times, "
                      f"{len(v)} volts")
        return out
    if not all(math.isfinite(x) for x in t + v):
        errors.append("non-finite time/voltage in trace")
        return out
    if any(t[i + 1] <= t[i] for i in range(len(t) - 1)):
        errors.append("invalid timebase: times not strictly increasing "
                      "(duplicate/reversed samples)")
        return out
    centres = sample_times_ns()
    if t[0] > centres[0] or t[-1] < centres[-1]:
        errors.append(f"missing cycles: trace covers {t[0]:.1f}.."
                      f"{t[-1]:.1f} ns, need {centres[0]:.1f}.."
                      f"{centres[-1]:.1f} ns (12 samples)")
        return out
    for c in centres:
        i = bisect.bisect_left(t, c)
        lo = t[i - 1] if i > 0 else t[0]
        hi = t[i] if i < len(t) else t[-1]
        if hi - lo > MAX_GAP_NS:
            errors.append(f"invalid timebase: {hi-lo:.1f} ns gap around "
                          f"sample at {c:.1f} ns (interpolation across "
                          "missing data refused)")
            return out
    settled = [x for tt, x in zip(t, v) if 3 * T_NS <= tt <= 12 * T_NS]
    lo_r, hi_r = RAILS_V
    if any(x <= lo_r + CLIP_MARGIN_V or x >= hi_r - CLIP_MARGIN_V
           for x in settled):
        errors.append(f"clipped: v(out) reaches rail ({lo_r}/{hi_r} V) "
                      "in settled window; D not extractable")
        return out
    vs = [_interp(t, v, c) for c in centres]
    out["samples_V"] = vs
    diffs = [vs[i + 1] - vs[i] for i in range(N_SAMPLES - 1)][DISCARD_DIFFS:]
    signs = [1 if d > 0 else -1 if d < 0 else 0 for d in diffs]
    if signs != list(EXPECTED_SIGNS):
        errors.append(f"polarity mismatch: retained diff signs {signs} != "
                      f"expected {list(EXPECTED_SIGNS)} (swapped polarity "
                      "or wrong phase; sign-flipped D refused)")
        return out
    if any(abs(abs(d) - STEP_V) > STEP_TOL_V for d in diffs):
        errors.append(f"step magnitude {[round(d,4) for d in diffs]} V "
                      f"!= ~{STEP_V} V (wrong unit/scale or unsettled)")
        return out
    dx = [(d - STEP_V * math.copysign(1, d)) * 1e6 for d in diffs]
    pair = [(dx[i] + dx[i + 1]) / 2.0 for i in range(0, 8, 2)]
    out.update(status="OK", D_uv=sum(pair) / len(pair),
               pair_avg_uv=pair, dx_uv=dx)
    return out
