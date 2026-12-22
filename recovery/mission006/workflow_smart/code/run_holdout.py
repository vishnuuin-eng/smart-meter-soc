"""Mission 006 slice D: unseen-holdout demonstration with actual evals.

Order of operations is part of the evidence:
  1. generate seen tasks, solve each blind (generous budget) -> labels;
  2. train learned initializer + shuffled-label ablation, FREEZE both
     (hash recorded);
  3. only then generate holdout tasks (different seed, unseen temps /
     combinations, plus extrapolation), assert disjoint from seen;
  4. per holdout task, baseline / learned / shuffled each get exactly
     the same query budget cap and the same local search;
  5. independent acceptance: fresh ngspice eval of each final sizing,
     verdict recomputed by contracts.accept (no search state);
  6. must-fail controls for the acceptance path itself.
Writes ../results.json. No push, no reserved campaign, no spec change.
"""
from __future__ import annotations

import json
import os
import random
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from contracts import ContractError, Sizing, accept, task_to_dict  # noqa: E402
from evaluator_ngspice import NgspiceEvaluator  # noqa: E402
from smartmeter_blockers import report as smartmeter_report  # noqa: E402
from workflow import (NOMINAL, LearnedInitializer, assert_disjoint,  # noqa: E402
                      generate_holdout_tasks, generate_seen_tasks, solve)

SEEN_SEED = 6006
HOLDOUT_SEED = 9001          # used only after the freeze in step 2
N_SEEN = 18
N_HOLDOUT_INTERP = 6
N_HOLDOUT_EXTRAP = 4
TRAIN_SOLVE_BUDGET = 36      # per seen task, blind, to produce labels
HOLDOUT_BUDGET = 14          # per holdout task, identical for all methods


def summarise(records: list[dict]) -> dict:
    feas = [r for r in records if r["acceptance_passed"]]
    etf = [r["evals_to_first_feasible"] for r in records
           if r["evals_to_first_feasible"] is not None]
    return {
        "tasks": len(records),
        "acceptance_passed": len(feas),
        "queries_total": sum(r["queries"] for r in records),
        "queries_mean": statistics.mean(r["queries"] for r in records),
        "evals_to_first_feasible_mean_uncensored":
            statistics.mean(etf) if etf else None,
        "evals_to_first_feasible_median_uncensored":
            statistics.median(etf) if etf else None,
        "censored_never_feasible": len(records) - len(etf),
        # Censored-aware cost: a never-feasible task costs the full cap.
        "cost_per_task_censored_at_cap": statistics.mean(
            r["evals_to_first_feasible"] if
            r["evals_to_first_feasible"] is not None else HOLDOUT_BUDGET
            for r in records),
        "mean_final_area_um2_feasible":
            statistics.mean(r["final_area_um2"] for r in feas)
            if feas else None,
        "abstentions": sum(1 for r in records if r["abstained"]),
        "extrapolation_predictions":
            sum(1 for r in records if r["extrapolation"]),
    }


def main() -> None:
    t0 = time.time()
    evaluator = NgspiceEvaluator()
    counts = {}

    # 1. Seen tasks + blind labels.
    seen = generate_seen_tasks(SEEN_SEED, N_SEEN, evaluator)
    counts["seen_task_generation_evals"] = evaluator.sim_evals
    labels, train_records = [], []
    for task in seen:
        rec = solve(task, NOMINAL, TRAIN_SOLVE_BUDGET, evaluator,
                    method="train-blind", stop_at_first_feasible=False)
        labels.append(rec.final_sizing)
        train_records.append({
            "task_id": task.task_id, "queries": rec.queries,
            "evals_to_first_feasible": rec.evals_to_first_feasible,
            "label_w_um": rec.final_sizing.w_um,
            "label_l_um": rec.final_sizing.l_um})
    counts["training_solve_sim_evals"] = (evaluator.sim_evals
                                          - counts["seen_task_generation_evals"])

    # 2. Train + freeze learned and shuffled-label ablation.
    learned = LearnedInitializer.train(seen, labels)
    shuffled_labels = labels[:]
    random.Random(4242).shuffle(shuffled_labels)
    shuffled = LearnedInitializer.train(seen, shuffled_labels)
    freeze = {"learned_freeze_hash": learned.freeze_hash,
              "learned_train_manifest_hash": learned.train_manifest_hash,
              "shuffled_freeze_hash": shuffled.freeze_hash,
              "frozen_before_holdout_generation": True}

    # 3. Holdout, generated only after the freeze.
    before = evaluator.sim_evals
    holdout = generate_holdout_tasks(HOLDOUT_SEED, N_HOLDOUT_INTERP,
                                     N_HOLDOUT_EXTRAP, evaluator)
    counts["holdout_task_generation_evals"] = evaluator.sim_evals - before
    assert_disjoint(seen, holdout)

    # 4+5. Equal-budget runs + independent acceptance (fresh eval).
    per_method: dict[str, list[dict]] = {"baseline": [], "learned": [],
                                         "shuffled": []}
    for task in holdout:
        starts = {"baseline": (NOMINAL, False, False)}
        for name, model in (("learned", learned), ("shuffled", shuffled)):
            pred, extrap = model.predict(task)
            starts[name] = (pred if pred is not None else NOMINAL,
                            pred is None, extrap)
        for method, (start, abstained, extrap) in starts.items():
            rec = solve(task, start, HOLDOUT_BUDGET, evaluator,
                        method=method, stop_at_first_feasible=True)
            fresh = evaluator(task, rec.final_sizing)  # acceptance eval
            verdict = accept(task, rec.final_sizing, fresh)
            per_method[method].append({
                "task_id": task.task_id,
                "kind": "extrapolation" if "extrap" in task.task_id
                        else "interpolation",
                "budget_cap": HOLDOUT_BUDGET,
                "queries": rec.queries,
                "evals_to_first_feasible": rec.evals_to_first_feasible,
                "start_w_um": start.w_um, "start_l_um": start.l_um,
                "final_w_um": rec.final_sizing.w_um,
                "final_l_um": rec.final_sizing.l_um,
                "final_area_um2": rec.final_sizing.area_um2,
                "abstained": abstained, "extrapolation": extrap,
                "acceptance_passed": verdict.passed,
                "acceptance_checks": verdict.checks,
                "acceptance_margins": verdict.margins,
            })
    counts["holdout_solve_plus_acceptance_sim_evals"] = (
        evaluator.sim_evals - before
        - counts["holdout_task_generation_evals"])

    # 6. Must-fail controls on the acceptance path.
    ctrl_task = holdout[0]
    good = per_method["learned"][0]
    bad_sizing = Sizing(w_um=max(1.0, good["final_w_um"] * 0.4),
                        l_um=good["final_l_um"])
    bad_verdict = accept(ctrl_task, bad_sizing,
                         evaluator(ctrl_task, bad_sizing))
    nan_rejected = False
    try:
        Sizing(w_um=float("nan"), l_um=1.0)
    except ContractError:
        nan_rejected = True
    oob_rejected = False
    try:
        Sizing(w_um=1e6, l_um=1.0)
    except ContractError:
        oob_rejected = True
    controls = {
        "shrunk_w_control_rejected": not bad_verdict.passed,
        "shrunk_w_control_checks": bad_verdict.checks,
        "nan_sizing_rejected_at_boundary": nan_rejected,
        "out_of_bounds_sizing_rejected_at_boundary": oob_rejected,
    }

    summary = {m: summarise(rs) for m, rs in per_method.items()}
    # Paired analysis (same tasks, same cap): discordant pass/fail pairs
    # and exact two-sided McNemar p-value; non-abstained subset for the
    # learned model, where abstention = identical-to-baseline fallback.
    import math as _math
    paired = {}
    base = {r["task_id"]: r for r in per_method["baseline"]}
    for method in ("learned", "shuffled"):
        recs = per_method[method]
        win = sum(1 for r in recs if r["acceptance_passed"]
                  and not base[r["task_id"]]["acceptance_passed"])
        lose = sum(1 for r in recs if not r["acceptance_passed"]
                   and base[r["task_id"]]["acceptance_passed"])
        n_disc = win + lose
        p = (min(1.0, 2.0 * sum(_math.comb(n_disc, k)
                                for k in range(min(win, lose) + 1))
                 / 2 ** n_disc) if n_disc else 1.0)
        active = [r for r in recs if not r["abstained"]]
        paired[method] = {
            "discordant_win_vs_baseline": win,
            "discordant_lose_vs_baseline": lose,
            "mcnemar_exact_two_sided_p": p,
            "non_abstained_tasks": len(active),
            "non_abstained_passed": sum(
                1 for r in active if r["acceptance_passed"]),
            "baseline_passed_on_same_subset": sum(
                1 for r in active
                if base[r["task_id"]]["acceptance_passed"]),
            "first_query_feasible": sum(
                1 for r in recs if r["evals_to_first_feasible"] == 1),
        }
    # Amortisation: training cost is real and reported, not hidden.
    train_cost = (counts["seen_task_generation_evals"]
                  + counts["training_solve_sim_evals"])
    saving = (summary["baseline"]["cost_per_task_censored_at_cap"]
              - summary["learned"]["cost_per_task_censored_at_cap"])
    break_even = (train_cost / saving) if saving > 0 else None

    results = {
        "mission": "006 slice D",
        "claim_level": "transistor-level ngspice OP on GF180MCU "
                       "nfet_03v3, typical corner; sizing-workflow "
                       "evidence only, not silicon, not production IP",
        "evaluator": "ngspice-42, GF180MCU sm141064 typical, "
                     "design.ngspice defaults (fnoicor=0; OP only, "
                     "no noise claim)",
        "protocol": {
            "seen_seed": SEEN_SEED, "holdout_seed": HOLDOUT_SEED,
            "n_seen": N_SEEN, "n_holdout_interp": N_HOLDOUT_INTERP,
            "n_holdout_extrap": N_HOLDOUT_EXTRAP,
            "train_solve_budget_per_task": TRAIN_SOLVE_BUDGET,
            "holdout_budget_per_task_all_methods": HOLDOUT_BUDGET,
            "equal_budget": True,
            "same_local_search_all_methods": True,
            "acceptance": "fresh ngspice eval + contracts.accept, "
                          "independent of search penalty and model",
        },
        "freeze": freeze,
        "eval_counts": {**counts, "total_sim_evals": evaluator.sim_evals},
        "training_records": train_records,
        "seen_tasks": [task_to_dict(t) for t in seen],
        "holdout_tasks": [task_to_dict(t) for t in holdout],
        "holdout_records": per_method,
        "summary": summary,
        "paired_vs_baseline": paired,
        "amortisation": {
            "training_cost_sim_evals_incl_task_generation": train_cost,
            "saving_per_holdout_task_censored": saving,
            "break_even_tasks": break_even,
            "note": "break-even counts simulator evals only; human, "
                    "failure and integration cost excluded, so cost "
                    "per valid design remains UNKNOWN in full terms",
        },
        "must_fail_controls": controls,
        "smartmeter_blockers": smartmeter_report(),
        "wall_time_s": round(time.time() - t0, 1),
    }
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "results.json")
    with open(out, "w") as fh:
        json.dump(results, fh, indent=2)
    print(json.dumps({"summary": summary,
                      "amortisation": results["amortisation"],
                      "eval_counts": results["eval_counts"],
                      "controls": controls,
                      "wall_time_s": results["wall_time_s"]}, indent=2))


if __name__ == "__main__":
    main()
