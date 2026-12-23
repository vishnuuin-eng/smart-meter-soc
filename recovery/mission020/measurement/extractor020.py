#!/usr/bin/env python3
"""Mission020 signed-D extractor (0 sims, synthetic-tested only).

Implements the pre-registered definition in POLARITY.md, derived from
the frozen autonomy016 deck switching sequence:

  T = 1220.7031 ns; vs[n] = v(out) at n*T + 1140 ns, n=0..11
  ideal step dVout = +(Cs/Cf)(Vin-Vcm) = +/-0.2 V (flipped-capacitor,
  non-inverting; NOT -Cs/Cf). n=4 Vin high => first retained step +.
  diff[i] = vs[i+4]-vs[i+3], i=0..7; expected signs (+,-,+,-,+,-,+,-)
  dx[i]   = (diff[i] - sign_expected[i]*0.2)*1e6  [uV]  (8 residuals)
  pair[j] = (dx[2j]+dx[2j+1])/2, j=0..3;  D = mean(pair) [uV, signed]

Mission019 hard-coded the inverted pattern (-,+,-,+,...) and rejects a
correct +40 uV/step trace; this extractor accepts it with D ~= +40 uV
and rejects the inverted trace. See POLARITY.md section 6.

Fail-closed: status INVALID with named errors and D_uv=None on
non-finite/reversed/duplicate timebase, gap >0.51 ns (deck 0.5 ns max
step + 2%), missing cycles, rail clipping, step magnitude != 0.2+-
0.05 V, or polarity/phase mismatch. Signs are never flipped to match
an observed D (POLARITY.md section 5). `qualified` is always False:
extraction alone, and certainly synthetic extraction, grants no
qualification or live authority.
"""
import bisect
import math

from ngspice_reader import MAX_GAP_NS, RawError, parse_raw_text, read_raw

T_NS = 1220.7031
SAMPLE_OFFSET_NS = 1140.0
N_SAMPLES = 12
STEP_V = 0.2
STEP_TOL_V = 0.05
DISCARD_DIFFS = 3
RAILS_V = (0.0, 3.6)        # ff supply, all four frozen decks
CLIP_MARGIN_V = 0.002
EXPECTED_SIGNS = (+1, -1, +1, -1, +1, -1, +1, -1)


def sample_times_ns():
    return [n * T_NS + SAMPLE_OFFSET_NS for n in range(N_SAMPLES)]


def _interp(t_ns, v, x_ns):
    i = bisect.bisect_left(t_ns, x_ns)
    if i == 0:
        return v[0]
    if i >= len(t_ns):
        return v[-1]
    t0, t1 = t_ns[i - 1], t_ns[i]
    return v[i - 1] + (v[i] - v[i - 1]) * (x_ns - t0) / (t1 - t0)


def _invalid(errors, source_label, samples=None):
    return {"status": "INVALID", "source_label": source_label,
            "D_uv": None, "pair_avg_uv": None, "dx_uv": None,
            "diffs_V": None, "signs": None,
            "expected_signs": list(EXPECTED_SIGNS),
            "sample_times_ns": sample_times_ns(),
            "samples_V": samples, "errors": errors,
            "qualified": False, "live_authority": False, "sims_spent": 0}


def extract_d(times_s, volts, source_label="SYNTHETIC"):
    """Signed D (uV) from (time_s, v_out_V). Dict, OK or INVALID."""
    errors = []
    try:
        t = [float(x) * 1e9 for x in times_s]      # s -> ns
        v = [float(x) for x in volts]
    except (TypeError, ValueError):
        return _invalid(["trace is not numeric (time_s, volts) sequences"],
                        source_label)
    if len(t) != len(v) or len(t) < N_SAMPLES:
        return _invalid([f"trace length mismatch/too short: {len(t)} "
                         f"times, {len(v)} volts"], source_label)
    if not all(math.isfinite(x) for x in t + v):
        return _invalid(["nonfinite time/voltage in trace"], source_label)
    for i in range(len(t) - 1):
        dt = t[i + 1] - t[i]
        if dt <= 0:
            return _invalid([f"time_reversal: times not strictly "
                             f"increasing at {t[i]:.3f} ns "
                             "(duplicate/reversed)"], source_label)
        if dt > MAX_GAP_NS:
            return _invalid([f"time_gap: {dt:.4f} ns gap at "
                             f"{t[i]:.3f} ns exceeds {MAX_GAP_NS} ns "
                             "(deck 0.5 ns max step + 2%; interpolation "
                             "across missing data refused)"], source_label)
    centres = sample_times_ns()
    if t[0] > MAX_GAP_NS or t[-1] < centres[-1]:
        return _invalid([f"missing_cycles: trace covers {t[0]:.3f}.."
                         f"{t[-1]:.3f} ns, need ~0..{centres[-1]:.3f} ns "
                         "(12 samples, cycles 0..11)"], source_label)
    settled = [x for tt, x in zip(t, v) if 3 * T_NS <= tt <= 12 * T_NS]
    lo_r, hi_r = RAILS_V
    if any(x <= lo_r + CLIP_MARGIN_V or x >= hi_r - CLIP_MARGIN_V
           for x in settled):
        return _invalid([f"clipped: v(out) reaches rail ({lo_r}/{hi_r} V) "
                         "in settled window 3T..12T; D not extractable"],
                        source_label)
    vs = [_interp(t, v, c) for c in centres]
    diffs = [vs[i + 1] - vs[i] for i in range(N_SAMPLES - 1)][DISCARD_DIFFS:]
    signs = [1 if d > 0 else -1 if d < 0 else 0 for d in diffs]
    if signs != list(EXPECTED_SIGNS):
        out = _invalid([f"polarity mismatch: retained diff signs {signs} "
                        f"!= pre-registered {list(EXPECTED_SIGNS)} "
                        "(swapped polarity or wrong phase; BLOCK "
                        "qualification, never flip signs to match D)"],
                       source_label, samples=vs)
        out["diffs_V"], out["signs"] = diffs, signs
        return out
    if any(abs(abs(d) - STEP_V) > STEP_TOL_V for d in diffs):
        out = _invalid([f"step magnitude {[round(d, 4) for d in diffs]} V "
                        f"!= ~{STEP_V} V (wrong unit/scale or unsettled)"],
                       source_label, samples=vs)
        out["diffs_V"], out["signs"] = diffs, signs
        return out
    dx = [(d - s * STEP_V) * 1e6 for d, s in zip(diffs, EXPECTED_SIGNS)]
    pair = [(dx[i] + dx[i + 1]) / 2.0 for i in range(0, 8, 2)]
    return {"status": "OK", "source_label": source_label,
            "D_uv": sum(pair) / len(pair), "pair_avg_uv": pair,
            "dx_uv": dx, "diffs_V": diffs, "signs": signs,
            "expected_signs": list(EXPECTED_SIGNS),
            "sample_times_ns": centres, "samples_V": vs, "errors": [],
            "qualified": False, "live_authority": False, "sims_spent": 0}


def extract_from_raw_trace(trace, source_label="SYNTHETIC"):
    """Extractor over a parsed RawTrace; v(out)/time selected by identity."""
    return extract_d(trace.time_s, trace.v_out, source_label=source_label)


def measure_raw_text(text, source_label="SYNTHETIC"):
    """Full pipeline: strict raw parse + extraction. Reader rejections
    become INVALID dicts with the reader's named error code."""
    try:
        trace = parse_raw_text(text)
    except RawError as e:
        return _invalid([str(e)], source_label)
    return extract_from_raw_trace(trace, source_label=source_label)


def measure_raw_file(path, source_label="SYNTHETIC"):
    try:
        trace = read_raw(path)
    except RawError as e:
        return _invalid([str(e)], source_label)
    except OSError as e:
        return _invalid([f"raw_unreadable: {e}"], source_label)
    return extract_from_raw_trace(trace, source_label=source_label)
