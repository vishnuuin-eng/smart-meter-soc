"""Mission 007 workstream C: strong optimizer + learning qualification.

Executes PROTOCOL.md exactly. Order is evidence:
 1. fresh seen tasks -> strong-optimizer labels (no early stop);
 2. train + freeze learned and shuffled-label models (hashes recorded);
 3. only then generate fresh holdout, assert disjoint from seen AND from
    the Mission 006 holdout;
 4. paired equal-budget runs: strong baseline / learned / shuffled,
    identical DE+NM optimizer, identical LHS population members 1..9,
    only member 0 differs; 2 replicates per task;
 5. independent acceptance (fresh ngspice eval + contracts.accept);
 6. must-fail controls;
 7. cross-family differential-pair tasks through the same optimizer and
    acceptance discipline (learned model not transferred; layout boundary
    stated, not attempted).
Writes ../results.json. No git push, no reserved gate, no spec change.
"""
from __future__ import annotations

import json
import math
import os
import random
import statistics
import sys
import time
from dataclasses import asdict

HERE = os.path.dirname(os.path.abspath(__file__))
M006_CODE = os.path.join(HERE, "..", "..", "..", "mission006",
                         "workflow_smart", "code")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(M006_CODE))

from contracts import (ContractError, Sizing, TaskSpec, accept,  # noqa: E402
                       task_to_dict)
from evaluator_ngspice import NgspiceEvaluator  # noqa: E402
from workflow import (NOMINAL, LearnedInitializer, assert_disjoint,  # noqa: E402
                      generate_holdout_tasks, generate_seen_tasks,
                      search_penalty)
from optimizer import strong_optimize  # noqa: E402
import diffpair as dp  # noqa: E402

# --- predeclared constants (PROTOCOL.md) ---
SEEN_SEED, HOLDOUT_SEED = 7007, 77007
N_SEEN, N_HOLDOUT_INTERP, N_HOLDOUT_EXTRAP = 36, 20, 10
TRAIN_CAP, HOLDOUT_CAP, REPLICATES = 60, 40, 2
SHUFFLE_SEED, REP_SEED_BASE, BOOT_SEED = 77042, 88001, 99001
DIFFPAIR_SEED, N_DIFFPAIR, DIFFPAIR_CAP = 66007, 6, 150
BOUNDS = [(math.log(1.0), math.log(100.0)), (math.log(0.5), math.log(4.0))]


def device_objective(task, evaluator):
    def objective(x):
        sizing = Sizing.from_log(x[0], x[1])
        r = evaluator(task, sizing)
        return (search_penalty(task, sizing, r),
                accept(task, sizing, r).passed)
    return objective


def censored(rec):
    return (rec["evals_to_first_feasible"]
            if rec["evals_to_first_feasible"] is not None else HOLDOUT_CAP)


def mcnemar(win, lose):
    n = win + lose
    if n == 0:
        return 1.0
    return min(1.0, 2.0 * sum(math.comb(n, k)
                              for k in range(min(win, lose) + 1)) / 2 ** n)


def paired_stats(records, method, baseline="strong_baseline"):
    """Paired by (task, replicate); cluster bootstrap over tasks."""
    base = {(r["task_id"], r["replicate"]): r for r in records[baseline]}
    pairs = [(base[(r["task_id"], r["replicate"])], r)
             for r in records[method]]
    savings = [censored(b) - censored(m) for b, m in pairs]
    by_task: dict[str, list[float]] = {}
    for (b, m), s in zip(pairs, savings):
        by_task.setdefault(m["task_id"], []).append(s)
    task_ids = sorted(by_task)
    rng = random.Random(BOOT_SEED)
    boot = []
    for _ in range(10000):
        sample = [rng.choice(task_ids) for _ in task_ids]
        vals = [s for t in sample for s in by_task[t]]
        boot.append(statistics.mean(vals))
    boot.sort()
    ci = [boot[int(0.025 * len(boot))], boot[int(0.975 * len(boot)) - 1]]
    # Wilcoxon signed-rank on paired censored costs (scipy).
    from scipy.stats import wilcoxon
    diffs = [d for d in savings if d != 0]
    if len(diffs) >= 1 and any(d != 0 for d in diffs):
        try:
            w = wilcoxon([censored(b) for b, _ in pairs],
                         [censored(m) for _, m in pairs])
            wilcoxon_p = float(w.pvalue)
        except ValueError:
            wilcoxon_p = None
    else:
        wilcoxon_p = None
    win = sum(1 for b, m in pairs
              if m["acceptance_passed"] and not b["acceptance_passed"])
    lose = sum(1 for b, m in pairs
               if not m["acceptance_passed"] and b["acceptance_passed"])
    return {
        "n_pairs": len(pairs), "n_tasks": len(task_ids),
        "mean_saving_evals_censored": statistics.mean(savings),
        "median_saving_evals_censored": statistics.median(savings),
        "cluster_bootstrap_95ci_mean_saving": ci,
        "wilcoxon_signed_rank_p": wilcoxon_p,
        "pass_discordant_win_vs_baseline": win,
        "pass_discordant_lose_vs_baseline": lose,
        "mcnemar_exact_two_sided_p": mcnemar(win, lose),
        "pairs_saving_positive": sum(1 for s in savings if s > 0),
        "pairs_saving_zero": sum(1 for s in savings if s == 0),
        "pairs_saving_negative": sum(1 for s in savings if s < 0),
    }


def summarise(records):
    feas = [r for r in records if r["acceptance_passed"]]
    etf = [r["evals_to_first_feasible"] for r in records
           if r["evals_to_first_feasible"] is not None]
    return {
        "runs": len(records),
        "acceptance_passed": len(feas),
        "pass_rate": len(feas) / len(records),
        "queries_total": sum(r["queries"] for r in records),
        "sim_evals_total": sum(r["sim_evals"] for r in records),
        "mean_censored_cost": statistics.mean(censored(r) for r in records),
        "median_censored_cost": statistics.median(
            censored(r) for r in records),
        "evals_to_first_feasible_mean_uncensored":
            statistics.mean(etf) if etf else None,
        "censored_never_feasible": len(records) - len(etf),
        "first_query_feasible": sum(1 for r in records
                                    if r["evals_to_first_feasible"] == 1),
        "abstentions": sum(1 for r in records if r["abstained"]),
        "extrapolation_predictions": sum(1 for r in records
                                         if r["extrapolation"]),
        "mean_final_area_um2_feasible":
            statistics.mean(r["final_area_um2"] for r in feas)
            if feas else None,
    }


def main():
    t0 = time.time()
    evaluator = NgspiceEvaluator()
    counts = {}

    # 1. Seen tasks + strong-optimizer labels.
    seen = generate_seen_tasks(SEEN_SEED, N_SEEN, evaluator)
    counts["seen_task_generation_sim_evals"] = evaluator.sim_evals
    labels, train_records = [], []
    nominal_x = [math.log(NOMINAL.w_um), math.log(NOMINAL.l_um)]
    for i, task in enumerate(seen):
        before = evaluator.sim_evals
        rec = strong_optimize(device_objective(task, evaluator), BOUNDS,
                              TRAIN_CAP, seed=SEEN_SEED * 100 + i,
                              init_x=nominal_x,
                              stop_at_first_feasible=False)
        label = Sizing.from_log(rec.best_x[0], rec.best_x[1])
        labels.append(label)
        train_records.append({
            "task_id": task.task_id, "queries": rec.queries,
            "sim_evals": evaluator.sim_evals - before,
            "evals_to_first_feasible": rec.evals_to_first_feasible,
            "label_feasible_search_side": rec.best_feasible,
            "label_w_um": label.w_um, "label_l_um": label.l_um})
    counts["training_solve_sim_evals"] = (
        evaluator.sim_evals - counts["seen_task_generation_sim_evals"])
    counts["training_solve_queries"] = sum(r["queries"]
                                           for r in train_records)

    # 2. Train + freeze learned and shuffled.
    learned = LearnedInitializer.train(seen, labels)
    shuffled_labels = labels[:]
    random.Random(SHUFFLE_SEED).shuffle(shuffled_labels)
    shuffled = LearnedInitializer.train(seen, shuffled_labels)
    freeze = {"learned_freeze_hash": learned.freeze_hash,
              "learned_train_manifest_hash": learned.train_manifest_hash,
              "shuffled_freeze_hash": shuffled.freeze_hash,
              "frozen_before_holdout_generation": True}

    # 3. Fresh holdout; disjoint from seen and from Mission 006 holdout.
    before = evaluator.sim_evals
    holdout = generate_holdout_tasks(HOLDOUT_SEED, N_HOLDOUT_INTERP,
                                     N_HOLDOUT_EXTRAP, evaluator)
    counts["holdout_task_generation_sim_evals"] = \
        evaluator.sim_evals - before
    assert_disjoint(seen, holdout)
    m006_path = os.path.join(HERE, "..", "..", "..", "mission006",
                             "workflow_smart", "results.json")
    m006_disjoint = None
    if os.path.exists(m006_path):
        with open(m006_path) as fh:
            m006_holdout = json.load(fh)["holdout_tasks"]
        m006_keys = {TaskSpec(**t).feature_tuple() for t in m006_holdout}
        overlap = [t.task_id for t in holdout
                   if t.feature_tuple() in m006_keys]
        if overlap:
            raise ContractError(f"overlap with Mission 006 holdout: {overlap}")
        m006_disjoint = True

    # 4+5. Paired equal-budget runs + independent acceptance.
    methods = ("strong_baseline", "learned", "shuffled")
    per_method = {m: [] for m in methods}
    before = evaluator.sim_evals
    for ti, task in enumerate(holdout):
        starts = {"strong_baseline": (NOMINAL, False, False)}
        for name, model in (("learned", learned), ("shuffled", shuffled)):
            pred, extrap = model.predict(task)
            starts[name] = (pred if pred is not None else NOMINAL,
                            pred is None, extrap)
        for rep in range(REPLICATES):
            seed = REP_SEED_BASE + ti * 100 + rep
            for method in methods:
                start, abstained, extrap = starts[method]
                sim_before = evaluator.sim_evals
                rec = strong_optimize(
                    device_objective(task, evaluator), BOUNDS, HOLDOUT_CAP,
                    seed=seed,
                    init_x=[math.log(start.w_um), math.log(start.l_um)],
                    stop_at_first_feasible=True)
                final = Sizing.from_log(rec.best_x[0], rec.best_x[1])
                fresh = evaluator(task, final)  # acceptance eval, counted
                verdict = accept(task, final, fresh)
                per_method[method].append({
                    "task_id": task.task_id,
                    "kind": "extrapolation" if "extrap" in task.task_id
                            else "interpolation",
                    "replicate": rep, "optimizer_seed": seed,
                    "budget_cap": HOLDOUT_CAP, "queries": rec.queries,
                    "sim_evals_incl_acceptance":
                        evaluator.sim_evals - sim_before,
                    "sim_evals": evaluator.sim_evals - sim_before - 1,
                    "evals_to_first_feasible": rec.evals_to_first_feasible,
                    "start_w_um": start.w_um, "start_l_um": start.l_um,
                    "final_w_um": final.w_um, "final_l_um": final.l_um,
                    "final_area_um2": final.area_um2,
                    "abstained": abstained, "extrapolation": extrap,
                    "acceptance_passed": verdict.passed,
                    "acceptance_checks": verdict.checks,
                    "acceptance_margins": verdict.margins})
    counts["holdout_solve_plus_acceptance_sim_evals"] = \
        evaluator.sim_evals - before

    # 6. Must-fail controls.
    ctrl_task = holdout[0]
    good = per_method["learned"][0]
    bad = Sizing(w_um=max(1.0, good["final_w_um"] * 0.4),
                 l_um=good["final_l_um"])
    bad_verdict = accept(ctrl_task, bad, evaluator(ctrl_task, bad))
    nan_rejected = oob_rejected = False
    try:
        Sizing(w_um=float("nan"), l_um=1.0)
    except ContractError:
        nan_rejected = True
    try:
        Sizing(w_um=1e6, l_um=1.0)
    except ContractError:
        oob_rejected = True
    controls = {"shrunk_w_control_rejected": not bad_verdict.passed,
                "shrunk_w_control_checks": bad_verdict.checks,
                "nan_sizing_rejected_at_boundary": nan_rejected,
                "out_of_bounds_sizing_rejected_at_boundary": oob_rejected}

    summary = {m: summarise(rs) for m, rs in per_method.items()}
    paired = {m: paired_stats(per_method, m)
              for m in ("learned", "shuffled")}
    train_cost = (counts["seen_task_generation_sim_evals"]
                  + counts["training_solve_sim_evals"])
    saving = paired["learned"]["mean_saving_evals_censored"]
    ci = paired["learned"]["cluster_bootstrap_95ci_mean_saving"]
    shuffled_saving = paired["shuffled"]["mean_saving_evals_censored"]
    promotion = bool(ci[0] > 0 and shuffled_saving < saving)
    amortisation = {
        "training_cost_sim_evals_incl_task_generation": train_cost,
        "training_cost_queries": counts["training_solve_queries"]
        + counts["seen_task_generation_sim_evals"],
        "mean_saving_per_task_evals_censored": saving,
        "saving_95ci": ci,
        "break_even_tasks_at_point_estimate":
            train_cost / saving if saving > 0 else None,
        "break_even_tasks_at_ci_low":
            train_cost / ci[0] if ci[0] > 0 else None,
        "note": "simulator evals only; human/failure/integration cost "
                "excluded, full cost per valid design UNKNOWN. "
                "Mission 006 break-even was ~89.6 tasks vs a weak "
                "baseline; this is vs the strong baseline."}

    # 7. Cross-family differential pair.
    dp_eval = dp.DiffPairEvaluator()
    dp_tasks = dp.generate_diffpair_tasks(DIFFPAIR_SEED, N_DIFFPAIR, dp_eval)
    dp_gen_evals = dp_eval.sim_evals
    dp_records = []
    nominal_dp_x = [math.log(20.0), math.log(1.0), math.log(20.0),
                    math.log(1.0), 0.9]
    for i, task in enumerate(dp_tasks):
        def objective(x, task=task):
            m = dp_eval(x)
            return (dp.penalty_diffpair(task, m),
                    dp.accept_diffpair(task, m)["passed"])
        before = dp_eval.sim_evals
        rec = strong_optimize(objective, dp.BOUNDS, DIFFPAIR_CAP,
                              seed=DIFFPAIR_SEED + 1 + i,
                              init_x=nominal_dp_x,
                              stop_at_first_feasible=True)
        final_metrics = dp_eval(rec.best_x)  # fresh acceptance eval
        verdict = dp.accept_diffpair(task, final_metrics)
        dp_records.append({
            "task": asdict(task), "budget_cap": DIFFPAIR_CAP,
            "queries": rec.queries,
            "sim_evals_incl_acceptance": dp_eval.sim_evals - before,
            "evals_to_first_feasible": rec.evals_to_first_feasible,
            "acceptance_passed": verdict["passed"],
            "acceptance_checks": verdict["checks"],
            "final_metrics": final_metrics})
    # Must-fail control: shrink W_in of first final sizing by 0.4x.
    first = dp_records[0]["final_metrics"]["sizing"]
    bad_x = [math.log(first["w_in_um"] * 0.4), math.log(first["l_in_um"]),
             math.log(first["w_p_um"]), math.log(first["l_p_um"]),
             first["vb_tail_v"]]
    bad_metrics = dp_eval(bad_x)
    bad_dp = dp.accept_diffpair(dp_tasks[0], bad_metrics)
    cross_family = {
        "family": "NMOS diff pair + PMOS mirror load + NMOS tail device, "
                  "GF180MCU typical, VDD=3.3V Vcm=1.65V 27C",
        "variables": ["log W_in", "log L_in", "log W_p", "log L_p",
                      "Vb_tail (W_tail=20um L_tail=1um fixed)"],
        "learned_model_transferred": False,
        "layout_attempted": False,
        "layout_boundary": "no readily reusable diff-pair layout generator "
                           "from Mission 003/004 mirror primitives; "
                           "layout/DRC/LVS/PEX not claimed",
        "task_generation_sim_evals": dp_gen_evals,
        "records": dp_records,
        "passed": sum(1 for r in dp_records if r["acceptance_passed"]),
        "tasks": len(dp_records),
        "must_fail_control_shrunk_w_in_rejected": not bad_dp["passed"],
        "must_fail_control_checks": bad_dp["checks"],
        "total_sim_evals": dp_eval.sim_evals}

    counts["total_single_device_sim_evals"] = evaluator.sim_evals
    counts["cross_family_sim_evals"] = dp_eval.sim_evals
    counts["grand_total_sim_evals"] = evaluator.sim_evals + dp_eval.sim_evals

    results = {
        "mission": "007 workstream C",
        "claim_level": "transistor-level ngspice OP on GF180MCU typical "
                       "corner; sizing-workflow evidence only, not silicon, "
                       "not production IP, no noise/flicker claim",
        "protocol_file": "PROTOCOL.md (predeclared before running)",
        "optimizer": "DE/rand/1/bin pop10 F=0.7 CR=0.9 LHS init + "
                     "Nelder-Mead polish, identical all methods; only "
                     "population member 0 differs",
        "protocol": {
            "seen_seed": SEEN_SEED, "holdout_seed": HOLDOUT_SEED,
            "n_seen": N_SEEN, "n_holdout_interp": N_HOLDOUT_INTERP,
            "n_holdout_extrap": N_HOLDOUT_EXTRAP,
            "train_cap_per_task": TRAIN_CAP,
            "holdout_cap_per_run_all_methods": HOLDOUT_CAP,
            "replicates_per_task": REPLICATES,
            "equal_budget": True, "common_random_numbers": True,
            "disjoint_from_mission006_holdout_asserted": m006_disjoint,
            "acceptance": "fresh ngspice eval + contracts.accept"},
        "freeze": freeze,
        "eval_counts": counts,
        "training_records": train_records,
        "training_labels_feasible": sum(
            1 for r in train_records if r["label_feasible_search_side"]),
        "seen_tasks": [task_to_dict(t) for t in seen],
        "holdout_tasks": [task_to_dict(t) for t in holdout],
        "holdout_records": per_method,
        "summary": summary,
        "paired_vs_strong_baseline": paired,
        "amortisation": amortisation,
        "promotion_criterion_predeclared":
            "bootstrap 95% CI of mean saving excludes 0 AND shuffled "
            "saving < learned saving",
        "promotion_criterion_met": promotion,
        "must_fail_controls": controls,
        "cross_family_diffpair": cross_family,
        "wall_time_s": round(time.time() - t0, 1),
    }
    out = os.path.join(HERE, "..", "results.json")
    with open(out, "w") as fh:
        json.dump(results, fh, indent=2)
    print(json.dumps({"summary": summary, "paired": paired,
                      "amortisation": amortisation,
                      "promotion_criterion_met": promotion,
                      "eval_counts": counts, "controls": controls,
                      "cross_family_passed":
                          f"{cross_family['passed']}/{cross_family['tasks']}",
                      "cross_family_etf": [r["evals_to_first_feasible"]
                                           for r in dp_records],
                      "wall_time_s": results["wall_time_s"]}, indent=2))


if __name__ == "__main__":
    main()
