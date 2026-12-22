"""Holdout regression + promotion gate.

A candidate is promotable ONLY if: train passes, holdout passes, fresh
holdout (unseen combos) passes, independent verification passes, and
DRC/LVS/PEX all actually ran and passed. NOT_RUN physical verification
blocks promotion regardless of electrical results - the honest end state
of this demo is RESEARCH_CANDIDATE_NOT_PROMOTABLE.
"""
from __future__ import annotations
from .circuit import analytic, check, holdout_cases, mismatch_dvth_mV, REQ


def fresh_holdout(W_um, L_um):
    """Combos not in holdout_cases and not shown to the optimizer."""
    dv = mismatch_dvth_mV(W_um, L_um)
    cases = {
        "fresh_mismatch_minus_lambda_plus20": analytic(W_um, L_um, dvth_mV=-dv, lambda_scale=1.2),
        "fresh_mismatch_plus_kp_plus10": analytic(W_um, L_um, dvth_mV=+dv, kp_scale=1.1),
    }
    return {k: {**v, "fails": check(v, REQ["iout_tol_pct_holdout"])} for k, v in cases.items()}


def evaluate_candidate(W_um, L_um, physver=None, independent_verdict="ABSTAIN"):
    physver = physver or {"drc_status": "NOT_RUN", "lvs_status": "NOT_RUN", "pex_status": "NOT_RUN"}
    train = analytic(W_um, L_um)
    train_fails = check(train, REQ["iout_tol_pct_train"])
    hold = holdout_cases(W_um, L_um)
    fresh = fresh_holdout(W_um, L_um)
    hold_fails = {k: v["fails"] for k, v in hold.items() if v["fails"]}
    fresh_fails = {k: v["fails"] for k, v in fresh.items() if v["fails"]}
    blockers = []
    if train_fails:
        blockers.append(f"train FAIL {train_fails}")
    if hold_fails:
        blockers.append(f"holdout FAIL {hold_fails}")
    if fresh_fails:
        blockers.append(f"fresh holdout FAIL {fresh_fails}")
    if independent_verdict != "PASS":
        blockers.append(f"independent verification {independent_verdict} != PASS")
    for k in ("drc_status", "lvs_status", "pex_status"):
        if physver.get(k) != "PASS":
            blockers.append(f"{k}={physver.get(k)} (not PASS)")
    electrical_pass = not (train_fails or hold_fails or fresh_fails)
    return {"W_um": W_um, "L_um": L_um, "train": train, "train_fails": train_fails,
            "holdout_fails": hold_fails, "fresh_holdout_fails": fresh_fails,
            "electrical_pass": electrical_pass,
            "promotable": not blockers, "promotion_blockers": blockers,
            "status": "PROMOTABLE" if not blockers else
                      ("RESEARCH_CANDIDATE_NOT_PROMOTABLE" if electrical_pass else "REJECTED"),
            "label": "[E] analytic holdout; physical status as stated, never assumed"}
