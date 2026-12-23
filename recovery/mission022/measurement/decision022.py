#!/usr/bin/env python3
"""Mission022 workstream B: single-rule reproduction decision (0 sims).

SINGLE RULE (supersedes the Mission021 seed-109 contradiction):
the reproduction target is the STORED target column
``stored_target_uv`` -- the producer-rounded ``D_pair_mean_uv`` in
``autonomy016/circuit/results.json`` / ``summary.json``
(-572.86, -548.01, +38.09, +86.84 uV) -- and the inclusive
+/-5 uV comparison is made against that number and no other.

``pair_mean_uv`` (mean of the 4 stored ``pair_avg_uv`` values:
-572.86, -548.0125, +38.09, +86.835 uV) is retained as
INFORMATION ONLY. It is not a target, not an alternative basis,
and this module deliberately returns NO verdict field for it
(no ``repro_vs_pair_mean``): a second verdict is what let
Mission021's README / corrected owner-request draft state the
pair mean as the acceptance basis while decision021.py, the
checkpoint and the verdicts used the stored target. On the
seed-109 rows the two numbers differ by 0.0025 uV (ff125) and
0.005 uV (ffm40), which is enough to flip edge cases -- see the
discriminating values 81.838 / 91.838 uV on
pair_core125_s109_ffm40 in test_measurement022.py:

  D = 81.838: |81.838 - 86.84|  = 5.002  > 5  -> FAIL (stored rule)
              |81.838 - 86.835| = 4.997  <= 5 -> would pass pair-mean
  D = 91.838: |91.838 - 86.84|  = 4.998  <= 5 -> PASS (stored rule)
              |91.838 - 86.835| = 5.003  > 5  -> would fail pair-mean

Hot (ff125) reproduction additionally requires |D| > 500 uV (the
exceedance itself must reproduce). The circuit gate |D| <= 500 uV
is a separate per-D screen, both signs, inclusive. Hence
D = -572.86 uV is reproduction PASS + circuit FAIL.

``qualified`` is always False; synthetic is unqualified by
construction and four seen seeds cannot qualify live either.
Polarity mismatch blocks reproduction; the Mission019 parity
exception is rejected; signs are never flipped to match D.
Edge arithmetic uses Decimal(str(x)) so +/-5 and +/-500
boundaries are exact decimal comparisons.
"""
import math
from decimal import Decimal, InvalidOperation

REPRO_TOL_UV = Decimal("5")
CIRCUIT_LIMIT_UV = Decimal("500")
REPRODUCTION_BASIS = (
    "stored_target_uv ONLY (single rule, Mission022): inclusive "
    "+/-5 uV vs the stored producer-rounded D_pair_mean_uv column; "
    "pair_mean_uv is informational only, not a target and carries "
    "no verdict")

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
    """Decide one deck's D under the single stored-target rule.

    Returns exactly one reproduction verdict. There is no
    pair-mean verdict field by design (see module docstring)."""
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
    within_tol = abs(delta_stored) <= REPRO_TOL_UV  # inclusive, ONLY rule
    hot = spec["hot"]
    hot_exceedance = (abs(d) > CIRCUIT_LIMIT_UV) if hot else None
    circuit_pass = abs(d) <= CIRCUIT_LIMIT_UV
    synthetic = any(tag in str(source_label).upper()
                    for tag in ("SYNTHETIC", "FAKE"))

    reasons = []
    if not polarity_ok:
        reasons.append("polarity/phase mismatch blocks reproduction "
                       "(never flip signs; no 019 parity exception)")
    if not within_tol:
        reasons.append(
            f"D {d} uV outside inclusive +/-5 uV of stored target "
            f"{stored} uV (delta {delta_stored} uV); pair_mean_uv "
            f"{pair_mean} uV is informational only and cannot "
            "rescue this verdict")
    if hot and not hot_exceedance:
        reasons.append(
            f"hot exceedance did not reproduce: |D|={abs(d)} uV "
            "<= 500 uV on an ff125 deck (failed baseline, not a "
            "circuit pass)")
    repro_pass = polarity_ok and within_tol and (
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
        "delta_vs_stored_uv": float(delta_stored),
        "repro_tol_uv": float(REPRO_TOL_UV),
        "reproduction_basis": REPRODUCTION_BASIS,
        "reproduction": "PASS" if repro_pass else "FAIL",
        "reproduction_reasons": reasons,
        # Informational only -- NOT a target, NO verdict attached.
        "pair_mean_uv": spec["pair_mean_uv"],
        "delta_vs_pair_mean_uv": float(d - pair_mean),
        "pair_mean_role": "informational_only_not_a_target_no_verdict",
        "hot_exceedance_reproduced": hot_exceedance,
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
        "reproduction_basis": REPRODUCTION_BASIS,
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
