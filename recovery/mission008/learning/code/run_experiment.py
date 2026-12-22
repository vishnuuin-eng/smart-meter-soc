"""Mission 008 slice C: cap sweep 20/40/80/160 + OOD, fresh holdout.

Executes ../PROTOCOL.md exactly (predeclared before any run). Each cap is
a separate run of the exact Mission 007 optimizer (DE phase = 80% of cap,
so truncating a long run would NOT reproduce smaller caps). A deterministic
objective cache is shared within each (task, replicate) unit across methods
and caps for compute only: query sequences/endpoints are identical to
uncached runs, every query counts in full, actual ngspice calls are
reported separately. No git push, no reserved gate, no spec change.
"""
from __future__ import annotations

import json
import math
import os
import random
import statistics
import sys
import time
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
RECOVERY = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(RECOVERY, "mission007", "learning", "code"))
sys.path.insert(0, os.path.join(RECOVERY, "mission006", "workflow_smart",
                                "code"))

from contracts import (ContractError, Sizing, TaskSpec, accept,  # noqa: E402
                       task_to_dict)
from evaluator_ngspice import NgspiceEvaluator  # noqa: E402
from workflow import (NOMINAL, LearnedInitializer, assert_disjoint,  # noqa: E402
                      generate_holdout_tasks, generate_seen_tasks,
                      search_penalty)
from optimizer import strong_optimize  # noqa: E402

# --- predeclared constants (PROTOCOL.md) ---
SEEN_SEED, HOLDOUT_SEED = 81008, 88008
N_SEEN, N_INTERP, N_OOD = 36, 24, 12
TRAIN_CAP, REPLICATES = 60, 2
CAPS = (20, 40, 80, 160)
METHODS = ("strong_baseline", "learned_full", "learned_cheap", "shuffled")
SHUFFLE_SEED, REP_SEED_BASE, BOOT_SEED = 87042, 98001, 99008
WORKERS = 4
BOUNDS = [(math.log(1.0), math.log(100.0)), (math.log(0.5), math.log(4.0))]
NOMINAL_X = [math.log(NOMINAL.w_um), math.log(NOMINAL.l_um)]


def raw_objective(task, evaluator):
    def objective(x):
        sizing = Sizing.from_log(x[0], x[1])
        r = evaluator(task, sizing)
        return (search_penalty(task, sizing, r),
                accept(task, sizing, r).passed)
    return objective


class CachedObjective:
    """Deterministic-function cache. Returns exactly what the wrapped
    objective returns; only avoids re-simulating identical points.
    Queries are still counted by the optimizer, in full."""

    def __init__(self, fn):
        self.fn = fn
        self.cache = {}
        self.hits = 0
        self.misses = 0

    def __call__(self, x):
        key = tuple(round(float(v), 9) for v in x)
        if key in self.cache:
            self.hits += 1
            return self.cache[key]
        self.misses += 1
        out = self.fn(list(x))
        self.cache[key] = out
        return out


def cheap_label_from_full(rec):
    """Early-stop (cheap) label/cost read from a full no-early-stop run
    with identical schedule/seed/member-0: label = first feasible point
    (or best-at-cap if none), cost = min(etf, cap)."""
    if rec.evals_to_first_feasible is not None:
        q, x, _pen, feas = rec.history[rec.evals_to_first_feasible - 1]
        assert feas and q == rec.evals_to_first_feasible
        return Sizing.from_log(x[0], x[1]), rec.evals_to_first_feasible, True
    return (Sizing.from_log(rec.best_x[0], rec.best_x[1]),
            rec.queries, rec.best_feasible)


# --------------------------------------------------------------- workers

def _train_unit(args):
    i, task = args
    evaluator = NgspiceEvaluator()
    rec = strong_optimize(raw_objective(task, evaluator), BOUNDS, TRAIN_CAP,
                          seed=SEEN_SEED * 100 + i, init_x=NOMINAL_X,
                          stop_at_first_feasible=False)
    label = Sizing.from_log(rec.best_x[0], rec.best_x[1])
    cheap_label, cheap_queries, cheap_feas = cheap_label_from_full(rec)
    return {
        "task_id": task.task_id, "queries": rec.queries,
        "sim_evals": evaluator.sim_evals,
        "evals_to_first_feasible": rec.evals_to_first_feasible,
        "label_feasible_search_side": rec.best_feasible,
        "label_w_um": label.w_um, "label_l_um": label.l_um,
        "cheap_queries_standalone": cheap_queries,
        "cheap_label_feasible_search_side": cheap_feas,
        "cheap_label_w_um": cheap_label.w_um,
        "cheap_label_l_um": cheap_label.l_um,
    }


def _holdout_unit(args):
    """One (task, replicate): all methods x caps, shared compute cache.
    Run order (cache hits only, cannot affect results): caps ascending,
    methods in METHODS order."""
    ti, task, rep, starts = args
    evaluator = NgspiceEvaluator()
    objective = CachedObjective(raw_objective(task, evaluator))
    seed = REP_SEED_BASE + ti * 100 + rep
    kind = "ood" if "extrap" in task.task_id else "interpolation"
    records = []
    for cap in CAPS:
        for method in METHODS:
            start, abstained, extrap = starts[method]
            sim_before = evaluator.sim_evals
            hits_before, miss_before = objective.hits, objective.misses
            rec = strong_optimize(
                objective, BOUNDS, cap, seed=seed,
                init_x=[math.log(start.w_um), math.log(start.l_um)],
                stop_at_first_feasible=True)
            final = Sizing.from_log(rec.best_x[0], rec.best_x[1])
            fresh = evaluator(task, final)  # acceptance, uncached, counted
            verdict = accept(task, final, fresh)
            records.append({
                "task_id": task.task_id, "kind": kind, "replicate": rep,
                "optimizer_seed": seed, "method": method, "budget_cap": cap,
                "queries": rec.queries,
                "evals_to_first_feasible": rec.evals_to_first_feasible,
                "censored_cost": (rec.evals_to_first_feasible
                                  if rec.evals_to_first_feasible is not None
                                  else cap),
                "start_w_um": start.w_um, "start_l_um": start.l_um,
                "final_w_um": final.w_um, "final_l_um": final.l_um,
                "final_area_um2": final.area_um2,
                "abstained": abstained, "extrapolation_flag": extrap,
                "acceptance_passed": verdict.passed,
                "acceptance_checks": verdict.checks,
                "acceptance_margins": verdict.margins,
                "cache_hits": objective.hits - hits_before,
                "cache_misses_sim_evals_search":
                    objective.misses - miss_before,
                "sim_evals_spent_incl_acceptance":
                    evaluator.sim_evals - sim_before,
            })
    return {"records": records, "sim_evals_spent": evaluator.sim_evals,
            "cache_hits": objective.hits, "cache_misses": objective.misses}


# --------------------------------------------------------------- stats

def mcnemar(win, lose):
    n = win + lose
    if n == 0:
        return 1.0
    return min(1.0, 2.0 * sum(math.comb(n, k)
                              for k in range(min(win, lose) + 1)) / 2 ** n)


def holm(pvals):
    """Holm-adjusted p-values, same order as input (None passes through)."""
    idx = [i for i, p in enumerate(pvals) if p is not None]
    order = sorted(idx, key=lambda i: pvals[i])
    adj, running = [None] * len(pvals), 0.0
    m = len(order)
    for rank, i in enumerate(order):
        running = max(running, (m - rank) * pvals[i])
        adj[i] = min(1.0, running)
    return adj


def paired_stats(records, method, cap, kind, baseline="strong_baseline"):
    base = {(r["task_id"], r["replicate"]): r for r in records
            if r["method"] == baseline and r["budget_cap"] == cap
            and r["kind"] == kind}
    mine = [r for r in records if r["method"] == method
            and r["budget_cap"] == cap and r["kind"] == kind]
    pairs = [(base[(r["task_id"], r["replicate"])], r) for r in mine]
    savings = [b["censored_cost"] - m["censored_cost"] for b, m in pairs]
    by_task = {}
    for (b, m), s in zip(pairs, savings):
        by_task.setdefault(m["task_id"], []).append(s)
    task_ids = sorted(by_task)
    rng = random.Random(BOOT_SEED)
    boot = sorted(statistics.mean([s for t in (rng.choice(task_ids)
                                               for _ in task_ids)
                                   for s in by_task[t]])
                  for _ in range(10000))
    ci = [boot[int(0.025 * len(boot))], boot[int(0.975 * len(boot)) - 1]]
    from scipy.stats import wilcoxon
    wilcoxon_p = None
    if any(s != 0 for s in savings):
        try:
            wilcoxon_p = float(wilcoxon(
                [b["censored_cost"] for b, _ in pairs],
                [m["censored_cost"] for _, m in pairs]).pvalue)
        except ValueError:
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


def summarise(records, method, cap, kind):
    rs = [r for r in records if r["method"] == method
          and r["budget_cap"] == cap and r["kind"] == kind]
    feas = [r for r in rs if r["acceptance_passed"]]
    etf = [r["evals_to_first_feasible"] for r in rs
           if r["evals_to_first_feasible"] is not None]
    return {
        "runs": len(rs), "acceptance_passed": len(feas),
        "pass_rate": len(feas) / len(rs),
        "queries_total": sum(r["queries"] for r in rs),
        "mean_censored_cost": statistics.mean(r["censored_cost"]
                                              for r in rs),
        "median_censored_cost": statistics.median(r["censored_cost"]
                                                  for r in rs),
        "evals_to_first_feasible_mean_uncensored":
            statistics.mean(etf) if etf else None,
        "censored_never_feasible": len(rs) - len(etf),
        "first_query_feasible": sum(1 for r in rs
                                    if r["evals_to_first_feasible"] == 1),
        "abstentions": sum(1 for r in rs if r["abstained"]),
        "mean_final_area_um2_feasible_descriptive":
            statistics.mean(r["final_area_um2"] for r in feas)
            if feas else None,
    }


# --------------------------------------------------------------- main

def main():
    t0 = time.time()
    evaluator = NgspiceEvaluator()
    counts = {}

    # 1. Fresh seen tasks + full labels (cheap derived exactly, see above).
    seen = generate_seen_tasks(SEEN_SEED, N_SEEN, evaluator)
    counts["seen_task_generation_sim_evals"] = evaluator.sim_evals
    with Pool(WORKERS) as pool:
        train_records = pool.map(_train_unit, list(enumerate(seen)))
    labels = [Sizing(w_um=r["label_w_um"], l_um=r["label_l_um"])
              for r in train_records]
    cheap_labels = [Sizing(w_um=r["cheap_label_w_um"],
                           l_um=r["cheap_label_l_um"])
                    for r in train_records]
    counts["training_full_solve_queries"] = sum(r["queries"]
                                                for r in train_records)
    counts["training_full_solve_sim_evals_spent"] = sum(
        r["sim_evals"] for r in train_records)
    counts["training_cheap_solve_queries_standalone"] = sum(
        r["cheap_queries_standalone"] for r in train_records)
    print(f"training done {time.time()-t0:.0f}s "
          f"full labels feasible "
          f"{sum(r['label_feasible_search_side'] for r in train_records)}"
          f"/{N_SEEN}, cheap queries "
          f"{counts['training_cheap_solve_queries_standalone']} vs full "
          f"{counts['training_full_solve_queries']}", flush=True)

    # 2. Train + freeze all models BEFORE holdout generation.
    learned_full = LearnedInitializer.train(seen, labels)
    learned_cheap = LearnedInitializer.train(seen, cheap_labels)
    shuffled_labels = labels[:]
    random.Random(SHUFFLE_SEED).shuffle(shuffled_labels)
    shuffled = LearnedInitializer.train(seen, shuffled_labels)
    models = {"learned_full": learned_full, "learned_cheap": learned_cheap,
              "shuffled": shuffled}
    freeze = {f"{k}_freeze_hash": m.freeze_hash for k, m in models.items()}
    freeze.update({f"{k}_train_manifest_hash": m.train_manifest_hash
                   for k, m in models.items()})
    freeze["frozen_before_holdout_generation"] = True
    with open(os.path.join(HERE, "..", "checkpoint_training.json"),
              "w") as fh:
        json.dump({"freeze": freeze, "training_records": train_records,
                   "seen_tasks": [task_to_dict(t) for t in seen],
                   "counts_so_far": counts}, fh, indent=2)

    # 3. Fresh holdout; disjoint vs seen and vs M006 + M007 holdouts.
    before = evaluator.sim_evals
    holdout = generate_holdout_tasks(HOLDOUT_SEED, N_INTERP, N_OOD, evaluator)
    counts["holdout_task_generation_sim_evals"] = \
        evaluator.sim_evals - before
    assert_disjoint(seen, holdout)
    disjoint = {}
    for name, rel in (("mission006", ("mission006", "workflow_smart",
                                      "results.json")),
                      ("mission007", ("mission007", "learning",
                                      "results.json"))):
        path = os.path.join(RECOVERY, *rel)
        with open(path) as fh:
            prior = json.load(fh)["holdout_tasks"]
        prior_keys = {TaskSpec(**t).feature_tuple() for t in prior}
        overlap = [t.task_id for t in holdout
                   if t.feature_tuple() in prior_keys]
        if overlap:
            raise ContractError(f"overlap with {name} holdout: {overlap}")
        disjoint[name] = True

    # 4. Paired runs: methods x caps, per (task, replicate) unit.
    units = []
    for ti, task in enumerate(holdout):
        starts = {"strong_baseline": (NOMINAL, False, False)}
        for name, model in models.items():
            pred, extrap = model.predict(task)
            starts[name] = (pred if pred is not None else NOMINAL,
                            pred is None, extrap)
        for rep in range(REPLICATES):
            units.append((ti, task, rep, starts))
    records, sim_spent, hits, misses = [], 0, 0, 0
    with Pool(WORKERS) as pool:
        for done, out in enumerate(pool.imap_unordered(_holdout_unit, units),
                                   1):
            records += out["records"]
            sim_spent += out["sim_evals_spent"]
            hits += out["cache_hits"]
            misses += out["cache_misses"]
            if done % 12 == 0 or done == len(units):
                print(f"holdout units {done}/{len(units)} "
                      f"{time.time()-t0:.0f}s", flush=True)
    records.sort(key=lambda r: (r["kind"], r["task_id"], r["replicate"],
                                r["budget_cap"], METHODS.index(r["method"])))
    counts["holdout_queries_query_equivalent"] = sum(r["queries"]
                                                     for r in records)
    counts["holdout_acceptance_evals"] = len(records)
    counts["holdout_sim_evals_spent_incl_acceptance"] = sim_spent
    counts["holdout_cache_hits"] = hits
    counts["holdout_cache_misses"] = misses
    counts["grand_total_sim_evals_spent"] = (
        evaluator.sim_evals
        + counts["training_full_solve_sim_evals_spent"] + sim_spent)

    # 5. Must-fail controls.
    ctrl_task = holdout[0]
    good = next(r for r in records if r["method"] == "learned_full"
                and r["task_id"] == ctrl_task.task_id
                and r["budget_cap"] == 40 and r["replicate"] == 0)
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
    counts["control_sim_evals"] = 1
    counts["grand_total_sim_evals_spent"] += 1

    # 6. Statistics per stratum x cap; strata never pooled.
    summary, paired = {}, {}
    for kind in ("interpolation", "ood"):
        summary[kind], paired[kind] = {}, {}
        for cap in CAPS:
            summary[kind][str(cap)] = {m: summarise(records, m, cap, kind)
                                       for m in METHODS}
            paired[kind][str(cap)] = {
                m: paired_stats(records, m, cap, kind)
                for m in METHODS[1:]}
    holm_adj = holm([paired["interpolation"][str(c)]["learned_full"]
                     ["wilcoxon_signed_rank_p"] for c in CAPS])
    for c, adj in zip(CAPS, holm_adj):
        paired["interpolation"][str(c)]["learned_full"][
            "wilcoxon_p_holm_across_4_caps"] = adj

    # Non-abstained OOD subset, descriptive only.
    ood_nonabst = {}
    for cap in CAPS:
        base = {(r["task_id"], r["replicate"]): r for r in records
                if r["method"] == "strong_baseline"
                and r["budget_cap"] == cap and r["kind"] == "ood"}
        entry = {}
        for m in ("learned_full", "learned_cheap"):
            mine = [r for r in records if r["method"] == m
                    and r["budget_cap"] == cap and r["kind"] == "ood"
                    and not r["abstained"]]
            entry[m] = {
                "non_abstained_runs": len(mine),
                "passed": sum(r["acceptance_passed"] for r in mine),
                "baseline_passed_same_pairs": sum(
                    base[(r["task_id"], r["replicate"])]["acceptance_passed"]
                    for r in mine),
                "mean_saving_same_pairs_descriptive":
                    statistics.mean(
                        base[(r["task_id"], r["replicate"])]["censored_cost"]
                        - r["censored_cost"] for r in mine) if mine else None}
        ood_nonabst[str(cap)] = entry

    # 7. Amortisation per cap (interpolation), full vs cheap.
    train_cost = {
        "learned_full": counts["seen_task_generation_sim_evals"]
        + counts["training_full_solve_queries"],
        "learned_cheap": counts["seen_task_generation_sim_evals"]
        + counts["training_cheap_solve_queries_standalone"]}
    amortisation = {"training_cost_query_equivalent": train_cost,
                    "per_cap_interpolation": {},
                    "note": "simulator queries only (uncached equivalent); "
                            "human/failure/integration cost excluded, "
                            "full cost per valid design (CPA) UNKNOWN"}
    for cap in CAPS:
        entry = {}
        for m in ("learned_full", "learned_cheap"):
            s = paired["interpolation"][str(cap)][m]
            saving = s["mean_saving_evals_censored"]
            ci = s["cluster_bootstrap_95ci_mean_saving"]
            entry[m] = {
                "mean_saving_per_run": saving, "saving_95ci": ci,
                "break_even_tasks_at_point_estimate":
                    train_cost[m] / saving if saving > 0 else None,
                "break_even_tasks_at_ci_low":
                    train_cost[m] / ci[0] if ci[0] > 0 else None}
        amortisation["per_cap_interpolation"][str(cap)] = entry

    p40 = paired["interpolation"]["40"]
    replication = bool(
        p40["learned_full"]["cluster_bootstrap_95ci_mean_saving"][0] > 0
        and p40["shuffled"]["mean_saving_evals_censored"]
        < p40["learned_full"]["mean_saving_evals_censored"])

    results = {
        "mission": "008 slice C learning qualification",
        "claim_level": "transistor-level ngspice OP on GF180MCU typical "
                       "corner; sizing-workflow evidence only, not silicon, "
                       "not production IP, no noise/flicker claim",
        "protocol_file": "PROTOCOL.md (predeclared before running)",
        "optimizer": "Mission 007 DE/rand/1/bin pop10 F=0.7 CR=0.9 LHS init "
                     "+ Nelder-Mead polish, DE phase 80% of cap, identical "
                     "all methods; only population member 0 differs; each "
                     "cap run separately (truncation invalid, see protocol)",
        "cache_note": "deterministic objective cache within (task,replicate) "
                      "across methods/caps for compute only; queries counted "
                      "in full; acceptance evals fresh/uncached",
        "protocol": {
            "seen_seed": SEEN_SEED, "holdout_seed": HOLDOUT_SEED,
            "n_seen": N_SEEN, "n_interpolation": N_INTERP, "n_ood": N_OOD,
            "train_cap_per_task": TRAIN_CAP, "caps": list(CAPS),
            "replicates_per_task": REPLICATES, "methods": list(METHODS),
            "equal_budget_per_cap": True, "common_random_numbers": True,
            "disjoint_from_prior_holdouts_asserted": disjoint,
            "cheap_training": "same 36 seen tasks/optimizer/seeds/cap60, "
                              "early stop at first feasible, label=first "
                              "feasible else best-at-60; derived exactly "
                              "from full-run history, standalone cost "
                              "charged; no shuffled-cheap control",
            "acceptance": "fresh ngspice eval + contracts.accept"},
        "freeze": freeze,
        "eval_counts": counts,
        "training_records": train_records,
        "training_labels_feasible_full": sum(
            r["label_feasible_search_side"] for r in train_records),
        "training_labels_feasible_cheap": sum(
            r["cheap_label_feasible_search_side"] for r in train_records),
        "seen_tasks": [task_to_dict(t) for t in seen],
        "holdout_tasks": [task_to_dict(t) for t in holdout],
        "holdout_records": records,
        "summary_by_stratum_cap": summary,
        "paired_vs_strong_baseline_by_stratum_cap": paired,
        "ood_non_abstained_descriptive": ood_nonabst,
        "amortisation": amortisation,
        "replication_criterion_predeclared":
            "cap40 interpolation learned_full bootstrap 95% CI excludes 0 "
            "AND shuffled mean saving < learned mean saving",
        "replication_criterion_met": replication,
        "must_fail_controls": controls,
        "cpa": "UNKNOWN (human/integration/failure cost not measured)",
        "wall_time_s": round(time.time() - t0, 1),
    }
    with open(os.path.join(HERE, "..", "results.json"), "w") as fh:
        json.dump(results, fh, indent=2)
    print(json.dumps({
        "summary_interpolation": summary["interpolation"],
        "summary_ood": summary["ood"],
        "paired_interpolation": paired["interpolation"],
        "paired_ood": paired["ood"],
        "amortisation": amortisation,
        "replication_criterion_met": replication,
        "eval_counts": counts, "controls": controls,
        "wall_time_s": results["wall_time_s"]}, indent=2))


if __name__ == "__main__":
    main()
