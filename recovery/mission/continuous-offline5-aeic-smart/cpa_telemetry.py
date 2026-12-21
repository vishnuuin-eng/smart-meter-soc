#!/usr/bin/env python3
"""CPA telemetry schema v0.1 + emit/validate — OFFLINE (offline5).

CPA = cost per independently verified valid design (AEIC repo
prototypes/cpa_model.py, read-only reference):
  CPA = (C_char/N_reuse + C_opt + C_verify + C_human + C_fail) / N_valid
Headline CPA is UNKNOWN today because human time is unrecorded
(offline4). This module's job is to make that state machine-enforced:
a record may only carry a numeric CPA when every cost component is
present with declared provenance AND N_valid counts verified-valid
designs only AND human time was actually recorded. Otherwise CPA is
null with named reasons — never imputed, never 0.

Schema is stdlib-validated (no jsonschema dependency). Emit = JSONL,
one record per line, append-only by caller discipline.
"""
from __future__ import annotations
import json, math

SCHEMA = "aeic-cpa-telemetry/0.1"
PROVENANCE = ("measured", "estimated", "synthetic", "unknown")
VERDICTS = ("PASS", "FAIL", "CONDITIONAL_PASS", "BLOCKED", "ABSTAIN")
COST_FIELDS = ("char", "opt", "verify", "human", "fail")
REQUIRED = ("schema", "run_id", "task", "provenance", "verdict",
            "evals_by_kind", "budget_cap", "budget_used",
            "n_candidates", "n_verified_valid", "n_false_accept",
            "human_time_s", "costs", "cpa")


class Invalid(ValueError):
    pass


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) \
        and math.isfinite(v)


def compute_cpa(rec):
    """Return (cpa_or_None, reasons). Pure; does not mutate rec."""
    reasons = []
    costs = rec.get("costs") or {}
    total = 0.0
    for f in COST_FIELDS:
        c = costs.get(f)
        if not isinstance(c, dict) or c.get("value") is None \
                or c.get("provenance") in (None, "unknown"):
            reasons.append(f"cost.{f} missing/unknown-provenance")
        elif not _num(c["value"]) or c["value"] < 0:
            reasons.append(f"cost.{f} not a finite >=0 number")
        else:
            total += c["value"] / rec["n_reuse"] if f == "char" else c["value"]
    if rec.get("human_time_s") is None:
        reasons.append("human_time_s unrecorded (headline CPA unknown)")
    if not rec.get("n_verified_valid"):
        reasons.append("n_verified_valid=0: CPA undefined, report spend only")
    if reasons:
        return None, reasons
    return total / rec["n_verified_valid"], []


def validate(rec):
    """Raise Invalid with all defects found; return rec if clean."""
    errs = []
    if not isinstance(rec, dict):
        raise Invalid("record is not an object")
    for f in REQUIRED:
        if f not in rec:
            errs.append(f"missing field {f}")
    if errs:
        raise Invalid("; ".join(errs))
    if rec["schema"] != SCHEMA:
        errs.append(f"schema {rec['schema']!r} != {SCHEMA}")
    if rec["provenance"] not in PROVENANCE:
        errs.append(f"provenance {rec['provenance']!r} not in {PROVENANCE}")
    if rec["verdict"] not in VERDICTS:
        errs.append(f"verdict {rec['verdict']!r} not in {VERDICTS}")
    for f in ("budget_cap", "budget_used", "n_candidates",
              "n_verified_valid", "n_false_accept"):
        if not isinstance(rec[f], int) or isinstance(rec[f], bool) or rec[f] < 0:
            errs.append(f"{f} must be int >=0, got {rec[f]!r}")
    if isinstance(rec.get("budget_used"), int) and isinstance(rec.get("budget_cap"), int) \
            and rec["budget_used"] > rec["budget_cap"] \
            and not rec.get("budget_breach_declared"):
        errs.append("budget_used > budget_cap without budget_breach_declared")
    ev = rec["evals_by_kind"]
    if not isinstance(ev, dict) or any(not isinstance(v, int) or v < 0
                                       for v in ev.values()):
        errs.append("evals_by_kind must map kind->int>=0")
    elif sum(ev.values()) != rec["budget_used"]:
        errs.append(f"evals_by_kind sum {sum(ev.values())} != "
                    f"budget_used {rec['budget_used']} (eval accounting leak)")
    if rec["n_verified_valid"] > rec["n_candidates"]:
        errs.append("n_verified_valid > n_candidates (unverified counted?)")
    if rec["human_time_s"] is not None and not (_num(rec["human_time_s"])
                                                and rec["human_time_s"] >= 0):
        errs.append("human_time_s must be null or finite >=0")
    if not isinstance(rec.get("n_reuse"), int) or rec.get("n_reuse", 0) < 1:
        errs.append("n_reuse must be int >=1")
    # synthetic work can never mint a measured CPA
    if rec["provenance"] == "synthetic" and rec["cpa"] is not None \
            and rec.get("cpa_basis") != "synthetic_illustrative":
        errs.append("synthetic record with numeric CPA must declare "
                    "cpa_basis=synthetic_illustrative")
    # the core fence: claimed CPA must equal recomputed CPA (or both null)
    if not errs:
        expect, reasons = compute_cpa(rec)
        if expect is None and rec["cpa"] is not None:
            errs.append(f"CPA claimed ({rec['cpa']}) but not computable: "
                        + "; ".join(reasons))
        elif expect is not None and (rec["cpa"] is None
                                     or abs(rec["cpa"] - expect) > 1e-9 * max(1, expect)):
            errs.append(f"CPA {rec['cpa']} != recomputed {expect}")
    if errs:
        raise Invalid("; ".join(errs))
    return rec


def make_record(**kw):
    """Build + validate a record; CPA filled by compute_cpa, not caller."""
    rec = {"schema": SCHEMA, "n_reuse": 1, "cpa": None}
    rec.update(kw)
    rec["cpa"], rec["cpa_unknown_reasons"] = compute_cpa(rec) \
        if all(f in rec for f in ("costs", "n_verified_valid")) else (None, ["incomplete"])
    return validate(rec)


def emit(records, path):
    """Validate all, then write JSONL. Refuses partial writes on error."""
    for r in records:
        validate(r)
    with open(path, "w") as fh:
        for r in records:
            fh.write(json.dumps(r, sort_keys=True) + "\n")
    return len(records)


def read(path):
    out = []
    with open(path) as fh:
        for i, line in enumerate(fh, 1):
            if line.strip():
                try:
                    out.append(validate(json.loads(line)))
                except (json.JSONDecodeError, Invalid) as e:
                    raise Invalid(f"{path}:{i}: {e}") from e
    return out
