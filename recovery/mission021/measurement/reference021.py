#!/usr/bin/env python3
"""Mission021 child B: independent signed-D reference (0 sims).

Independence contract
---------------------
This module does NOT import the frozen Mission020 extractor and does
NOT reuse its sign-pattern constant. The expected step sign for each
retained cycle is *derived* here from the bench definition recorded
in mission020/measurement/POLARITY.md sections 1-3:

  * Vin = 2.05 V in even cycles, 1.25 V in odd cycles; Vcm = 1.65 V.
  * Flipped-capacitor transfer: ideal step = +(Cs/Cf)*(Vin - Vcm)
    with Cs = 2 pF, Cf = 4 pF, i.e. +0.20 V (even) / -0.20 V (odd).
  * Retained diffs are the steps into cycles n = 4..11, so the
    derived signs alternate starting positive at n=4 (Vin high).

Measurement definition recomputed from scratch:
  T = 1220.7031 ns; vs[n] = v(out) linearly interpolated at
  n*T + 1140 ns for n = 0..11 (12 samples);
  diff[i] = vs[i+4] - vs[i+3], i = 0..7 (8 retained diffs);
  dx[i]   = (diff[i] - ideal_step(cycle 4+i)) * 1e6  [uV, 8 residuals];
  pair[j] = (dx[2j] + dx[2j+1]) / 2, j = 0..3 (4 pairs);
  D       = mean(pair)  [uV, signed].

Fail-closed: non-finite / non-increasing / gapped (>0.51 ns, see
GAP_JUSTIFICATION) / under-covering timebases and any polarity
mismatch raise ReferenceError; no D is returned and signs are never
flipped to match an observed trace (the Mission019 parity-flip
exception is rejected, POLARITY.md section 5). `qualified` is always
False: a reference recomputation, synthetic or live, qualifies
nothing by itself.

Frozen-file verification: verify_frozen() sha256-checks the frozen
Mission020 extractor/reader against the hashes frozen for
Mission021. It only reads those files.
"""
import hashlib
import math
from pathlib import Path

# --- Bench constants (POLARITY.md sections 1-3) ---------------------
T_NS = 1220.7031
SAMPLE_OFFSET_NS = 1140.0
N_SAMPLES = 12
RETAINED_CYCLES = tuple(range(4, 12))     # steps into cycles 4..11
VIN_EVEN_V = 2.05
VIN_ODD_V = 1.25
VCM_V = 1.65
CS_PF = 2.0
CF_PF = 4.0

# Deck .tran caps the output step at 0.5 ns. The 0.51 ns limit adds a
# 0.01 ns (2%) allowance. Justification against ASCII precision: raw
# times reach ~1.46484e-5 s; printed with d mantissa decimals the
# quantum is 10^-d * 1e-5 s = 10^(4-d) ns, so a gap (difference of
# two rounded endpoints) can distort by at most one quantum:
# d=15 -> 1e-11 ns (negligible), d=8 -> 1e-4 ns, d=6 -> 0.01 ns
# (exactly the allowance). The tolerance therefore assumes the raw
# is printed with >= 6 mantissa decimals (the Mission020 synthetic
# generator uses %.15e); a coarser print (e.g. %.5e, quantum 0.1 ns)
# is NOT covered and may be rejected -- that is intentional, since
# such a timebase cannot support 1140 ns-phase interpolation claims
# at uV level without further justification. 0.51 ns still rejects a
# systematic 0.52 ns step and any dropped point (gap ~1.0 ns); it is
# not permission to interpolate across missing data.
MAX_GAP_NS = 0.51
GAP_JUSTIFICATION = (
    "deck .tran max step 0.5 ns + 0.01 ns (2%) allowance; ASCII "
    "time quantum at ~1.46e-5 s is 10^(4-d) ns for d mantissa "
    "decimals (d=15: 1e-11 ns, d=8: 1e-4 ns, d=6: 0.01 ns), so the "
    "allowance covers endpoint rounding for >=6-decimal prints and "
    "still rejects 0.52 ns systematic steps / dropped points "
    "(~1.0 ns gaps)"
)

# --- Frozen Mission020 files (hashes frozen for Mission021) ---------
FROZEN_SHA256 = {
    "mission020/measurement/extractor020.py":
        "4b7e2f8d372ed1e2bc1074451931f8e307a7f1402ae05a8d37966c4232f0d828",
    "mission020/measurement/ngspice_reader.py":
        "9c4ab5f592576cd6180434970bb047cc4cc94a7e2b7b20355552443669862d31",
}


class ReferenceError(ValueError):
    """Named fail-closed rejection; `code` is machine-readable."""

    def __init__(self, code, message):
        super().__init__(f"{code}: {message}")
        self.code = code


def recovery_root(start=None):
    """Locate the recovery/ root by ancestor search.

    Mission020 code used Path(__file__).parents[2], which silently
    repoints when the measurement directory is relocated without its
    siblings (e.g. mission020_stage/recovery/ contains mission020/
    but no mission019/ or autonomy016/, so the 019-extractor import
    and four-deck deck paths break there). Here we instead walk up
    from this file looking for a directory that actually contains
    the frozen extractor and the autonomy016 decks; a lone relocated
    copy fails closed with a named error instead of reading the
    wrong tree. Whole-tree relocation keeps working.
    """
    here = Path(start).resolve() if start else Path(__file__).resolve()
    for cand in [here, *here.parents]:
        if ((cand / "mission020" / "measurement"
             / "extractor020.py").is_file()
                and (cand / "autonomy016" / "circuit"
                     / "decks").is_dir()):
            return cand
    raise ReferenceError(
        "recovery_root_not_found",
        f"no ancestor of {here} contains mission020/measurement/"
        "extractor020.py and autonomy016/circuit/decks/; relocated "
        "lone-copy layout is not supported (fail closed)")


def verify_frozen(root=None):
    """sha256-verify frozen Mission020 extractor/reader (read-only).

    Returns {relpath: {expected, actual, match}}; raises
    ReferenceError on a missing file or any hash mismatch."""
    root = Path(root) if root is not None else recovery_root()
    out = {}
    for rel, expected in FROZEN_SHA256.items():
        path = root / rel
        if not path.is_file():
            raise ReferenceError("frozen_missing",
                                 f"frozen file missing: {path}")
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        out[rel] = {"expected": expected, "actual": actual,
                    "match": actual == expected}
        if actual != expected:
            raise ReferenceError(
                "frozen_hash_mismatch",
                f"{rel}: sha256 {actual} != frozen {expected}; "
                "frozen 016-020 tree must remain untouched")
    return out


def vin_v(cycle):
    """Vin during `cycle`: 2.05 V even, 1.25 V odd (POLARITY s.1)."""
    return VIN_EVEN_V if cycle % 2 == 0 else VIN_ODD_V


def ideal_step_v(cycle):
    """Ideal settled step into `cycle`: +(Cs/Cf)*(Vin-Vcm) [V]."""
    return (CS_PF / CF_PF) * (vin_v(cycle) - VCM_V)


def derived_sign(cycle):
    """Expected retained-step sign derived from Vin phase + gain."""
    step = ideal_step_v(cycle)
    return 1 if step > 0 else -1 if step < 0 else 0


def sample_times_ns():
    return [n * T_NS + SAMPLE_OFFSET_NS for n in range(N_SAMPLES)]


def _interp(t_ns, v, x_ns):
    # Independent linear-scan interpolation (no extractor code).
    if x_ns <= t_ns[0]:
        return v[0]
    for i in range(1, len(t_ns)):
        if t_ns[i] >= x_ns:
            span = t_ns[i] - t_ns[i - 1]
            frac = (x_ns - t_ns[i - 1]) / span
            return v[i - 1] + frac * (v[i] - v[i - 1])
    return v[-1]


def reference_measure(times_s, volts, source_label="SYNTHETIC"):
    """Recompute 12 samples / 8 residuals / 4 pairs / signed D.

    Raises ReferenceError (no D) on any invalidity. Returns a dict
    with qualified=False always."""
    try:
        t_ns = [float(x) * 1e9 for x in times_s]
        v = [float(x) for x in volts]
    except (TypeError, ValueError):
        raise ReferenceError("non_numeric",
                             "times_s/volts are not numeric sequences")
    if len(t_ns) != len(v) or len(t_ns) < N_SAMPLES:
        raise ReferenceError(
            "length_mismatch",
            f"{len(t_ns)} times vs {len(v)} volts (need >=12, equal)")
    if not all(math.isfinite(x) for x in t_ns + v):
        raise ReferenceError("nonfinite", "non-finite time/voltage")
    for i in range(len(t_ns) - 1):
        dt = t_ns[i + 1] - t_ns[i]
        if dt <= 0:
            raise ReferenceError(
                "time_reversal",
                f"time not strictly increasing at {t_ns[i]:.3f} ns")
        if dt > MAX_GAP_NS:
            raise ReferenceError(
                "time_gap",
                f"{dt:.4f} ns gap at {t_ns[i]:.3f} ns exceeds "
                f"{MAX_GAP_NS} ns ({GAP_JUSTIFICATION})")
    centres = sample_times_ns()
    if t_ns[0] > MAX_GAP_NS or t_ns[-1] < centres[-1]:
        raise ReferenceError(
            "missing_cycles",
            f"trace covers {t_ns[0]:.3f}..{t_ns[-1]:.3f} ns, need "
            f"~0..{centres[-1]:.3f} ns (samples n=0..11)")

    samples = [_interp(t_ns, v, c) for c in centres]       # 12
    diffs = [samples[i + 4] - samples[i + 3] for i in range(8)]
    derived = [derived_sign(c) for c in RETAINED_CYCLES]
    observed = [1 if d > 0 else -1 if d < 0 else 0 for d in diffs]
    if observed != derived:
        raise ReferenceError(
            "polarity_mismatch",
            f"retained diff signs {observed} != derived-from-Vin-"
            f"phase {derived} (cycles 4..11); BLOCK qualification, "
            "never flip signs / no 019 parity exception")
    dx = [(diffs[i] - ideal_step_v(RETAINED_CYCLES[i])) * 1e6
          for i in range(8)]                                # 8, uV
    pair = [(dx[2 * j] + dx[2 * j + 1]) / 2.0
            for j in range(4)]                              # 4, uV
    return {
        "status": "OK",
        "source_label": source_label,
        "sample_times_ns": centres,
        "samples_V": samples,
        "diffs_V": diffs,
        "derived_signs": derived,
        "observed_signs": observed,
        "dx_uv": dx,
        "pair_avg_uv": pair,
        "D_uv": sum(pair) / len(pair),
        "qualified": False,
        "live_authority": False,
        "sims_spent": 0,
    }


def reference_from_columns(columns, source_label="SYNTHETIC"):
    """Reference over a {name: series} mapping, selected BY IDENTITY.

    Requires exactly the identity keys 'time' and 'v(out)' to be
    present (extra deck variables are ignored by name, never by
    position, so i(vdd)-before-v(out) deck order is safe)."""
    for req in ("time", "v(out)"):
        if req not in columns:
            raise ReferenceError(
                "missing_variable",
                f"required variable {req!r} absent from "
                f"{sorted(columns)}")
    return reference_measure(columns["time"], columns["v(out)"],
                             source_label=source_label)
