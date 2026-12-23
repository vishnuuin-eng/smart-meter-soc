#!/usr/bin/env python3
"""AUTONOMY-015 orchestration planner (strengthens C11).

014 orchestrator executes a fixed 10-agent DAG with resume/replay.
This plans task graphs before execution: topological order, critical
path, ready set given completed work, budget allocation, reserved-
gate tasks blocked (never scheduled), and failure replanning via
recovery_planner. Planning only; execution stays with 014.
"""
from recovery_planner import is_reserved, plan_recovery


def plan_tasks(tasks, completed=(), total_budget_sims=None):
    """tasks: [{id, depends_on:[], budget_sims, owner_gate:bool,
    description}]. Returns typed plan; cycles/unknown deps are
    defects, reserved/owner tasks are BLOCKED_OWNER not scheduled."""
    by = {}
    defects = []
    for t in tasks:
        if t["id"] in by:
            defects.append(f"duplicate task id {t['id']}")
        by[t["id"]] = t
    for t in tasks:
        for d in t.get("depends_on", []):
            if d not in by and d not in completed:
                defects.append(f"{t['id']}: unknown dependency {d}")
    if defects:
        return {"status": "DEFECT", "defects": defects, "order": []}
    # Kahn topological sort, deterministic by id among ready
    done = set(completed)
    order, remaining = [], {t["id"] for t in tasks} - done
    while remaining:
        ready = sorted(tid for tid in remaining
                       if all(d in done or d in order
                              for d in by[tid].get("depends_on", [])))
        if not ready:
            return {"status": "DEFECT",
                    "defects": [f"dependency cycle among "
                                f"{sorted(remaining)}"], "order": []}
        order.append(ready[0])
        remaining.remove(ready[0])
    # critical path by budget_sims (longest dependency chain)
    dist, prev = {}, {}
    for tid in order:
        deps = [d for d in by[tid].get("depends_on", []) if d in by]
        best = max(deps, key=lambda d: dist[d], default=None)
        dist[tid] = by[tid].get("budget_sims", 0) + \
            (dist[best] if best else 0)
        prev[tid] = best
    end = max(order, key=lambda t: dist[t], default=None)
    path = []
    while end:
        path.append(end)
        end = prev[end]
    path.reverse()
    blocked, scheduled = [], []
    for tid in order:
        t = by[tid]
        reserved = is_reserved(t.get("description", ""))
        if t.get("owner_gate") or reserved:
            blocked.append({"id": tid, "state": "BLOCKED_OWNER",
                            "reason": "owner/reserved gate "
                                      f"{reserved or 'owner_gate'}: "
                                      "not scheduled by planner"})
        else:
            scheduled.append(tid)
    total = sum(by[t].get("budget_sims", 0) for t in scheduled)
    budget_defect = []
    if total_budget_sims is not None and total > total_budget_sims:
        budget_defect.append(f"scheduled budget {total} sims exceeds "
                             f"total budget {total_budget_sims}")
    ready_now = sorted(t for t in scheduled
                       if all(d in done for d in
                              by[t].get("depends_on", [])))
    return {"status": "FAIL" if budget_defect else "OK",
            "defects": budget_defect, "order": order,
            "scheduled": scheduled, "blocked_owner": blocked,
            "ready_now": ready_now,
            "critical_path": path,
            "critical_path_sims": dist[path[-1]] if path else 0,
            "scheduled_budget_sims": total}


def plan_from_blockers(engine):
    """Task graph directly from the blocker engine: one task per open
    blocker, dependencies and budgets carried over, owner gates
    blocked. Closed blockers count as completed."""
    tasks, completed = [], []
    for b in engine.blockers.values():
        if b["status"] == "CLOSED":
            completed.append(b["id"])
        else:
            tasks.append({"id": b["id"],
                          "depends_on": [d for d in b["depends_on"]],
                          "budget_sims": b["budget"]["max_sims"]
                          - b["budget"]["spent_sims"],
                          "owner_gate": b["owner_gate"],
                          "description": b["title"]})
    # deps on closed blockers are satisfied; keep them for the planner
    return plan_tasks(tasks, completed=completed)


def replan_after_failure(task_id, status, defects=(), missing=(),
                         attempts=(), budget_sims=24):
    """Failure of a scheduled task -> bounded recovery plan (014
    recovery via recovery_planner); reserved context escalates."""
    plan = plan_recovery(status, defects, missing, attempts,
                         budget_sims=budget_sims, context=task_id)
    return {"task": task_id, "recovery": plan,
            "next_state": "RETRY_WITH_STRATEGY_CHANGE"
            if plan["retry_allowed"] else "ESCALATED"}
