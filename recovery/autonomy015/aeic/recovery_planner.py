#!/usr/bin/env python3
"""AUTONOMY-015 recovery planner (strengthens C07).

014 recovery.decide gives ONE bounded decision. This builds a bounded
multi-step plan: classify -> decide -> (named strategy change) ->
re-measure gate -> stop/escalate, with an explicit budget and stop
criteria, routing reserved gates to the owner instead of planning
around them. Reuses 014 classify/decide; identical retry stays
refused. The planner does not execute decks.
"""
from _reuse import mod014

recovery014 = mod014("recovery")

RESERVED_KEYWORDS = ("por42", "phase b", "phaseb", "screen14",
                     "foundry send", "freeze", "tapeout",
                     "spec relaxation", "klayout install",
                     "production adoption", "rd-012")

# strategy-change menus per retryable class: each entry is a genuinely
# different deck/measurement/input change, never a rerun.
STRATEGY_MENU = {
    "convergence": ["stagger stimulus edge from clock edge",
                    "change measurement window / SCR extraction",
                    "tighten then relax tolerance fence in steps"],
    "timeout": ["reduce sweep points, keep corners",
                "split MC into paired-seed batches"],
    "deck_rejected": ["fix deck screening violation, re-screen",
                      "supply models via reviewed allowlist"],
    "no_measurements": ["fix .meas statements, known-answer check",
                        "add operating-point dump before transient"],
    "claim_defect": ["recompute from raw powers/samples",
                     "independent estimator cross-check"],
}


def is_reserved(text):
    t = (text or "").lower()
    return [k for k in RESERVED_KEYWORDS if k in t]


def plan_recovery(status, defects=(), missing=(), attempts=(),
                  max_attempts=3, budget_sims=24, context=""):
    """Return a typed plan dict. attempts = prior strategy strings."""
    reserved = is_reserved(context + " " + " ".join(defects))
    cls = recovery014.classify(status, defects, missing)
    if reserved:
        return {"failure_class": cls, "action": "escalate_owner_gate",
                "retry_allowed": False, "steps": [],
                "reason": f"reserved gate(s) {reserved}: planner must "
                          "not route around owner approval",
                "budget_sims": 0, "stop_criteria":
                "owner decision recorded"}
    attempts = list(attempts)
    menu = [s for s in STRATEGY_MENU.get(cls, []) if s not in attempts]
    first_strategy = menu[0] if menu else ""
    decision = recovery014.decide(cls, attempts, max_attempts,
                                  strategy=first_strategy)
    steps = []
    if decision["retry_allowed"] and first_strategy:
        remaining = max(0, max_attempts - len(attempts))
        per_step = max(1, budget_sims // max(1, remaining)) \
            if budget_sims else 0
        for i, strat in enumerate(menu[:remaining]):
            steps.append({
                "step": i + 1, "strategy_change": strat,
                "budget_sims": per_step,
                "gate": "re-measure with pre-registered criterion; "
                        "identical inputs+strategy refused",
                "on_fail": "next distinct strategy" if i + 1 < remaining
                           else "escalate_owner_gate with history"})
    return {"failure_class": cls, "action": decision["action"],
            "retry_allowed": decision["retry_allowed"],
            "reason": decision["reason"], "steps": steps,
            "attempts_used": len(attempts), "max_attempts": max_attempts,
            "budget_sims": sum(s["budget_sims"] for s in steps),
            "stop_criteria": "success = pre-registered gate measured "
                             "passing; exhaustion = escalate, never "
                             "weaken the criterion"}


def validate_plan(plan, attempts=()):
    """Machine check: bounded, no identical retry, reserved not planned."""
    defects = []
    if plan["action"] == "escalate_owner_gate" and plan["steps"]:
        defects.append("escalation plan must have no executable steps")
    strats = [s["strategy_change"] for s in plan["steps"]]
    if len(set(strats)) != len(strats):
        defects.append("duplicate strategy in plan (identical retry)")
    if set(strats) & set(attempts):
        defects.append("plan repeats an already-attempted strategy")
    if len(strats) > plan.get("max_attempts", 0):
        defects.append("plan exceeds attempt bound")
    if any(is_reserved(s) for s in strats):
        defects.append("plan step touches a reserved gate")
    return defects
