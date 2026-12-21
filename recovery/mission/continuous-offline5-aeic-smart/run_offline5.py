#!/usr/bin/env python3
"""Generate results.json + telemetry_sample.jsonl [S]. Offline only."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sensitivity_sizing as ss, cpa_telemetry as ct, backlog as bl

HERE = os.path.dirname(os.path.abspath(__file__))
X0 = [0.0, 0.0, 0.0, 0.0]

c = ss.Counter(); S = ss.sensitivities(X0, c)
conv_c = ss.Counter(); conv = ss.step_convergence(X0, conv_c)
guided = ss.guided(X0, budget=120)
baselines = [ss.random_baseline(X0, budget=guided["evals"], seed=s)
             for s in range(5)]

# Telemetry: the guided run, honestly — synthetic, human time unrecorded
# for real work, so CPA stays null/unknown. Costs unknown, not zero.
rec = ct.make_record(
    run_id="offline5-sensitivity-synthetic", task="sensitivity-guided sizing [S]",
    provenance="synthetic", verdict="PASS" if guided["feasible"] else "FAIL",
    evals_by_kind=guided["evals_by_kind"], budget_cap=120,
    budget_used=guided["evals"], n_candidates=1,
    n_verified_valid=0,  # synthetic feasibility is NOT verified validity
    n_false_accept=0, human_time_s=None, n_reuse=1,
    costs={f: {"value": None, "provenance": "unknown"} for f in ct.COST_FIELDS})
ct.emit([rec], os.path.join(HERE, "telemetry_sample.jsonl"))

results = {
    "label": "UNREGISTERED_SYNTHETIC_OFFLINE5", "live_evals": 0,
    "start_margins": ss.margins(X0),
    "sensitivities_at_start": S, "ranking_l2": ss.ranking(S),
    "fd_step_convergence_max_abs": conv,
    "guided": {k: guided[k] for k in ("x", "margins", "feasible", "evals",
                                      "evals_by_kind", "history")},
    "random_baseline_same_budget": [
        {"seed": s, "feasible": b["feasible"], "evals": b["evals"],
         "worst_margin": min(b["margins"].values())}
        for s, b in enumerate(baselines)],
    "cpa_telemetry_sample": {"cpa": rec["cpa"],
                             "cpa_unknown_reasons": rec["cpa_unknown_reasons"]},
    "backlog": bl.summary(),
}
with open(os.path.join(HERE, "results.json"), "w") as fh:
    json.dump(results, fh, indent=1, sort_keys=True)
print(json.dumps({k: results[k] for k in
                  ("guided", "random_baseline_same_budget",
                   "cpa_telemetry_sample")}, indent=1))
print("backlog:", json.dumps(results["backlog"], indent=1))
