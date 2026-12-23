#!/usr/bin/env python3
"""Mission021 child B: reproduction-vs-circuit decision (0 sims).

Two different questions are kept separate and never conflated:

1. REPRODUCTION: does a newly extracted signed D reproduce the
   stored baseline for that deck within +/-5 uV (inclusive)?
   Two stored numbers exist per deck and are reported separately:
     * stored_target_uv -- producer-rounded D_pair_mean_uv in
       autonomy016/circuit/results.json / summary.json
       (-572.86, -548.01, +38.09, +86.84);
     * pair_mean_uv -- mean of the 4 stored pair_avg_uv values,
       recomputed offline (-572.86, -548.0125, +38.09, +86.835).
   The reproduction *basis* is stored_target_uv (Mission021: use the
   stored target column for the inclusive +/-5 uV comparison);
   pair_mean_uv is retained separately and repro_vs_pair_mean is
   reported alongside so the 0.0025/0.005 uV rounding offset on the
   seed-109 rows is explicit instead of silently absorbed. For the hot
   (ff125) decks reproduction additionally requires the exceedance
   itself to reproduce: |D| > 500 uV. A hot baseline that "passes"
   the circuit gate is a failed baseline, not a pass.
2. CIRCUIT GATE: |D| <= 500 uV, both signs (+500 and -500 pass,
   anything beyond fails). This is a per-D screen only.

Hence D = -572.86 uV on pair_core125_s105_ff125 is reproduction
PASS and circuit FAIL simultaneously -- reproducing the stored hot
exceedance confirms the baseline and confirms the circuit failure.

Qualification: `qualified` is ALWAYS False from this module. A
synthetic/fake D is unqualified by construction; a live D on these
four seen, selection-biased seeds still cannot qualify the design
(fresh unseen seeds + corner criteria under separate approval).
Reproduction != acceptance (BASELINE_REQUEST020).

Polarity: polarity_ok=False blocks reproduction regardless of the
numeric D, and parity_flip=True (the Mission019 documented parity
exception) is rejected outright -- POLARITY.md section 5 supersedes
it; signs are never flipped to match an observed D.

Edge arithmetic uses Decimal(str(x)) so +/-5 uV and +/-500 uV
boundaries are exact decimal comparisons (binary float subtraction
would put e.g. -567.86 - (-572.86) at 5.0000000000568 > 5).
"""
import math
from decimal import Decimal, InvalidOperation

REPRO_TOL_UV = Decimal("5")
CIRCUIT_LIMIT_UV = Decimal("500")

# Order contractual: ff125 105, ff125 109, ffm40 105, ffm40 109.
DECKS = (
    {"name": "pair_core125_s105_ff125", "corner": "ff125",
     "seed": 105, "temp_c": 125, "hot": True,
     "stored_target_uv": -572.86, "pair_mean_uv": -572.86},
    {"name": "pair_core125_s109_ff125", "corner": "ff125",
     "seed": 109, "temp_c": 125, "hot": True,
     "stored_target_uv": -548.01, "pair_mean_uv": -548.0125},
    {"name": "pair_core125_s105_ffm40", "corner": "ffm40",
     "seed": 105, "temp_c": -40, "hot": False,
     "stored_target_uv": 38.09, "pair_mean_uv": 38.09},
    {"name": "pair_core125_s109_ffm40", "corner": "ffm40",
     "seed": 109, "temp_c": -40, "hot": False,
     "stored_target_uv": 86.84, "pair_mean_uv": 86.835},
)
_BY_NAME = {d["name"]: d for d in DECKS}


def _dec(x, what):
    try:
        d = Decimal(str(x))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{what} is not a finite number: {x!r}")
    if not d.is_finite() or (isinstance(x, float)
                             and not math.isfinite(x)):
        raise ValueError(f"{what} is not a finite number: {x!r}")
    return d


def decide(deck_name, d_uv, source_label="SYNTHETIC",
           polarity_ok=True, parity_flip=False):
    """Decide one deck's D. See module docstring for semantics."""
    if parity_flip:
        raise ValueError(
            "parity_flip rejected: the Mission019 parity exception "
            "is superseded by POLARITY.md section 5; signs are "
            "never flipped to match an observed D")
    if deck_name not in _BY_NAME:
        raise ValueError(f"unknown deck {deck_name!r}; expected one "
                         f"of {sorted(_BY_NAME)}")
    spec = _BY_NAME[deck_name]
    d = _dec(d_uv, "D_uv")
    stored = _dec(spec["stored_target_uv"], "stored_target_uv")
    pair_mean = _dec(spec["pair_mean_uv"], "pair_mean_uv")
    delta_stored = d - stored
    delta_pair = d - pair_mean
    repro_vs_stored = abs(delta_stored) <= REPRO_TOL_UV   # inclusive
    repro_vs_pair = abs(delta_pair) <= REPRO_TOL_UV       # inclusive
    hot = spec["hot"]
    hot_exceedance = (abs(d) > CIRCUIT_LIMIT_UV) if hot else None
    circuit_pass = abs(d) <= CIRCUIT_LIMIT_UV             # both signs
    synthetic = any(tag in str(source_label).upper()
                    for tag in ("SYNTHETIC", "FAKE"))

    reasons = []
    if not polarity_ok:
        reasons.append("polarity/phase mismatch blocks reproduction "
                       "(never flip signs; no 019 parity exception)")
    if not repro_vs_stored:
        reasons.append(
            f"D {d} uV outside +/-5 uV of stored target "
            f"{stored} uV (delta {delta_stored} uV)")
    if hot and not hot_exceedance:
        reasons.append(
            f"hot exceedance did not reproduce: |D|={abs(d)} uV "
            "<= 500 uV on an ff125 deck (failed baseline, not a "
            "circuit pass)")
    repro_pass = polarity_ok and repro_vs_stored and (
        hot_exceedance if hot else True)

    return {
        "deck": deck_name,
        "corner": spec["corner"],
        "seed": spec["seed"],
        "temp_c": spec["temp_c"],
        "hot": hot,
        "source_label": source_label,
        "synthetic": synthetic,
        "D_uv": float(d),
        "stored_target_uv": spec["stored_target_uv"],
        "pair_mean_uv": spec["pair_mean_uv"],
        "delta_vs_stored_uv": float(delta_stored),
        "delta_vs_pair_mean_uv": float(delta_pair),
        "repro_tol_uv": float(REPRO_TOL_UV),
        "repro_vs_stored": repro_vs_stored,
        "repro_vs_pair_mean": repro_vs_pair,
        "reproduction_basis": (
            "stored_target_uv (Mission021 stored column, inclusive "
            "+/-5 uV); pair_mean_uv retained separately"),
        "hot_exceedance_reproduced": hot_exceedance,
        "reproduction": "PASS" if repro_pass else "FAIL",
        "reproduction_reasons": reasons,
        "circuit_limit_uv": float(CIRCUIT_LIMIT_UV),
        "circuit_gate": "PASS" if circuit_pass else "FAIL",
        "polarity_ok": bool(polarity_ok),
        "qualified": False,
        "qualification": ("UNQUALIFIED_SYNTHETIC" if synthetic
                          else "UNQUALIFIED_SINGLE_D_DECISION_ONLY"),
        "live_authority": False,
        "sims_spent": 0,
    }


def decide_four(d_by_deck, source_label="SYNTHETIC",
                polarity_ok=True, parity_flip=False):
    """Decide all four decks; overall qualified remains False."""
    if parity_flip:
        raise ValueError(
            "parity_flip rejected: the Mission019 parity exception "
            "is superseded by POLARITY.md section 5")
    missing = [d["name"] for d in DECKS if d["name"] not in d_by_deck]
    if missing:
        raise ValueError(f"missing D for decks {missing}")
    rows = [decide(d["name"], d_by_deck[d["name"]],
                   source_label=source_label,
                   polarity_ok=polarity_ok) for d in DECKS]
    synthetic = any(r["synthetic"] for r in rows)
    return {
        "source_label": source_label,
        "synthetic": synthetic,
        "decks": rows,
        "reproduction": ("PASS" if all(
            r["reproduction"] == "PASS" for r in rows) else "FAIL"),
        "hot_exceedance_reproduced": all(
            r["hot_exceedance_reproduced"] for r in rows if r["hot"]),
        "circuit_gate": ("PASS" if all(
            r["circuit_gate"] == "PASS" for r in rows) else "FAIL"),
        "qualified": False,
        "qualification": ("UNQUALIFIED_SYNTHETIC" if synthetic
                          else "UNQUALIFIED_FOUR_SEEN_SEEDS_ONLY"),
        "live_authority": False,
        "sims_spent": 0,
        "note": ("Reproduction PASS validates extractor/baseline "
                 "only; it does not accept or qualify the circuit "
                 "(hot rows FAIL the |D|<=500 uV gate by design "
                 "of the stored baseline)."),
    }
