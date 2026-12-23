#!/usr/bin/env python3
"""AUTONOMY-014 failure-recovery engine.

Classifies a failure, then decides ONE bounded next action.  Core
rules, each bought by a real mission failure:
- never retry identically (same inputs+strategy): a deterministic
  failure repeated is budget burned, not evidence (T19/U18/UG19);
- missing input / NaN -> ABSTAIN and name it; never invent a value;
- tool missing / deck blocked -> escalate as BLOCKED, never PASS;
- convergence failure -> change the deck/measurement strategy once,
  then escalate; the circuit verdict stays void either way;
- claim defect -> quarantine the claim, fix measurement/bookkeeping
  before any circuit conclusion;
- every path is bounded by max_attempts; exhaustion escalates to the
  owner with the full attempt history.
Deterministic: same (failure, history) -> same decision.
"""
import re

CLASSES = ("missing_input", "nan_input", "constraint_infeasible",
           "tool_missing", "timeout", "convergence", "deck_rejected",
           "no_measurements", "claim_defect", "budget_exceeded",
           "agent_exception", "unknown")

_PATTERNS = [
    ("convergence", re.compile(r"timestep|singular|convergence|gmin", re.I)),
    ("tool_missing", re.compile(r"not executable|no such file|tool.*missing|blocked", re.I)),
    ("timeout", re.compile(r"timeout|exceeded.*bound|timed out", re.I)),
    ("nan_input", re.compile(r"\bnan\b|non-finite", re.I)),
    ("missing_input", re.compile(r"missing|abstain|unknown.*input|supply", re.I)),
    ("constraint_infeasible", re.compile(r"infeasible|conflict|exceeds.*budget|area conflict", re.I)),
    ("claim_defect", re.compile(r"defect|contradicts|ideal-element|estimator", re.I)),
    ("budget_exceeded", re.compile(r"bound reached|budget.*exceeded|max_.*reached", re.I)),
]


def classify(status, defects=(), missing=(), failure_class=None):
    if failure_class in CLASSES:
        return failure_class
    text = " ".join(list(defects) + list(missing))
    for cls, pat in _PATTERNS:
        if pat.search(text):
            return cls
    if status == "ABSTAIN":
        return "missing_input"
    if status == "DEFECT":
        return "claim_defect"
    return "unknown"


# class -> (action, strategy_change_required)
_POLICY = {
    "missing_input": ("abstain_and_request_input", False),
    "nan_input": ("abstain_and_request_input", False),
    "constraint_infeasible": ("escalate_owner_gate", False),
    "tool_missing": ("escalate_blocked", False),
    "timeout": ("retry_with_reduced_scope", True),
    "convergence": ("retry_with_changed_strategy", True),
    "deck_rejected": ("fix_deck_then_retry", True),
    "no_measurements": ("fix_testbench_then_retry", True),
    "claim_defect": ("quarantine_claim_fix_measurement", True),
    "budget_exceeded": ("escalate_owner_gate", False),
    "agent_exception": ("quarantine_and_escalate", False),
    "unknown": ("quarantine_and_escalate", False),
}


def decide(failure_class, attempts=(), max_attempts=3, strategy=""):
    """attempts: iterable of prior strategy strings for this failure.
    Returns a typed decision dict.  A retry is allowed only with a
    strategy different from every prior attempt and within bound."""
    attempts = list(attempts)
    if failure_class not in _POLICY:
        failure_class = "unknown"
    action, needs_change = _POLICY[failure_class]
    retryable = action.startswith(("retry", "fix_"))
    if retryable:
        if len(attempts) >= max_attempts:
            return {"failure_class": failure_class,
                    "action": "escalate_owner_gate", "retry_allowed": False,
                    "reason": f"attempt bound {max_attempts} exhausted; "
                              f"history {attempts}",
                    "attempts_used": len(attempts),
                    "max_attempts": max_attempts}
        if strategy and strategy in attempts:
            return {"failure_class": failure_class,
                    "action": "escalate_owner_gate", "retry_allowed": False,
                    "reason": f"identical retry refused: strategy "
                              f"{strategy!r} already attempted; change "
                              "the deck/measurement/inputs or escalate",
                    "attempts_used": len(attempts),
                    "max_attempts": max_attempts}
        if needs_change and not strategy:
            return {"failure_class": failure_class,
                    "action": "require_strategy_change",
                    "retry_allowed": False,
                    "reason": "retry needs a named strategy change; "
                              "identical rerun is not recovery",
                    "attempts_used": len(attempts),
                    "max_attempts": max_attempts}
    return {"failure_class": failure_class, "action": action,
            "retry_allowed": retryable,
            "reason": f"policy for {failure_class}",
            "attempts_used": len(attempts), "max_attempts": max_attempts,
            "strategy": strategy}
