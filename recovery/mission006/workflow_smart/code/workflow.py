"""Generalized sizing workflow: blind baseline vs learned initializer.

Both methods share, by construction:
  * the same local search (greedy pattern search in log W / log L),
  * the same search penalty, bounds, step schedule and stopping rule,
  * exactly the same per-task query budget cap.
The ONLY difference is the starting point: nominal (baseline) vs a ridge
regression prediction trained on seen tasks (learned) vs the same ridge
trained on permuted labels (shuffled ablation control). Any eval-count
difference is therefore attributable to the initializer, and the ablation
must not beat the baseline if the learned claim is real.

The learned model is frozen (coefficients + training manifest hashed)
before holdout tasks are generated. Holdout generation is a separate
function taking a separate seed; disjointness of task conditions is
asserted, not assumed.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

import numpy as np

from contracts import (Budget, ContractError, EvalResult, Sizing, TaskSpec,
                       accept, stable_hash, task_to_dict)

NOMINAL = Sizing(w_um=10.0, l_um=1.0)
_STEP_SCHEDULE = (0.8, 0.4, 0.2, 0.1, 0.05)


def search_penalty(task: TaskSpec, sizing: Sizing, r: EvalResult) -> float:
    """Search-side objective. Acceptance never reads this."""
    p = 4.0 * math.log(r.id_a / task.id_target_a) ** 2
    if r.gm_id_per_v < task.gm_id_min_per_v:
        p += 2.0 * math.log(task.gm_id_min_per_v / r.gm_id_per_v) ** 2
    if r.rout_ohm < task.rout_min_ohm:
        p += 2.0 * math.log(task.rout_min_ohm / r.rout_ohm) ** 2
    sat = task.vd_v - r.vdsat_v
    if sat < task.sat_margin_min_v:
        p += 2.0 * (task.sat_margin_min_v - sat) ** 2
    p += 0.02 * math.log(sizing.area_um2)  # tie-break toward smaller area
    return p


@dataclass
class SolveRecord:
    task_id: str
    method: str
    budget_cap: int
    queries: int
    evals_to_first_feasible: int | None  # None = censored at cap
    final_sizing: Sizing
    final_result: EvalResult
    final_penalty: float
    abstained: bool = False
    extrapolation: bool = False
    history: list = field(default_factory=list)


def solve(task: TaskSpec, start: Sizing, budget_cap: int, evaluator,
          method: str, stop_at_first_feasible: bool = True) -> SolveRecord:
    """Greedy pattern search. Duplicate points count as queries (fair
    accounting) but are not re-simulated within this run; no cache is
    shared across methods, tasks, or phases."""
    budget = Budget(cap=budget_cap)
    cache: dict[tuple, EvalResult] = {}
    history: list[dict] = []
    first_feasible: int | None = None

    def query(sizing: Sizing) -> EvalResult:
        nonlocal first_feasible
        budget.spend()  # raises BudgetExhausted past the cap
        key = (round(sizing.w_um, 9), round(sizing.l_um, 9))
        if key not in cache:
            cache[key] = evaluator(task, sizing)
        result = cache[key]
        feasible = accept(task, sizing, result).passed
        history.append({"query": budget.spent, "w_um": sizing.w_um,
                        "l_um": sizing.l_um, "id_a": result.id_a,
                        "feasible_search_side": feasible})
        if feasible and first_feasible is None:
            first_feasible = budget.spent
        return result

    current = start
    cur_result = query(current)
    cur_pen = search_penalty(task, current, cur_result)
    done = stop_at_first_feasible and first_feasible is not None
    for step in _STEP_SCHEDULE:
        improved = True
        while improved and not done and budget.remaining > 0:
            improved = False
            log_w, log_l = math.log(current.w_um), math.log(current.l_um)
            for dw, dl in ((step, 0.0), (-step, 0.0),
                           (0.0, step), (0.0, -step)):
                if budget.remaining <= 0 or done:
                    break
                cand = Sizing.from_log(log_w + dw, log_l + dl)
                if cand == current:
                    continue
                res = query(cand)
                pen = search_penalty(task, cand, res)
                if pen < cur_pen - 1e-12:
                    current, cur_result, cur_pen = cand, res, pen
                    improved = True
                    if stop_at_first_feasible and first_feasible is not None:
                        done = True
                    break  # restart neighbours from the improved point
    return SolveRecord(task_id=task.task_id, method=method,
                       budget_cap=budget_cap, queries=budget.spent,
                       evals_to_first_feasible=first_feasible,
                       final_sizing=current, final_result=cur_result,
                       final_penalty=cur_pen, history=history)


# ---------------------------------------------------------------- learned

def _features(task: TaskSpec) -> np.ndarray:
    log_it = math.log(task.id_target_a * 1e6)       # log uA
    t = task.temp_c / 100.0
    return np.array([1.0, log_it, task.vg_v, task.vd_v, t,
                     task.gm_id_min_per_v, math.log(task.rout_min_ohm / 1e3),
                     log_it * task.vg_v, task.vg_v ** 2, t ** 2])


# Axes fenced for domain abstention, with the training range each came from.
_FENCE_AXES = ("log_id_ua", "vg_v", "temp_c")


def _fence_coords(task: TaskSpec) -> dict:
    return {"log_id_ua": math.log(task.id_target_a * 1e6),
            "vg_v": task.vg_v, "temp_c": task.temp_c}


@dataclass
class LearnedInitializer:
    """Ridge regression task-features -> (log W, log L), with domain fence.

    Abstains (returns None) when a task lies >25% of the training range
    beyond the training box on any fenced axis; the caller then falls
    back to the nominal start and records the abstention. Predictions
    outside the box but inside the fence are flagged extrapolation.
    """

    coef: np.ndarray            # shape (n_features, 2)
    feat_mean: np.ndarray
    feat_scale: np.ndarray
    fence_lo: dict
    fence_hi: dict
    train_manifest_hash: str
    freeze_hash: str = ""

    @classmethod
    def train(cls, tasks: list[TaskSpec], labels: list[Sizing],
              ridge: float = 1e-3) -> "LearnedInitializer":
        if len(tasks) != len(labels) or len(tasks) < 5:
            raise ContractError("need >=5 matched training pairs")
        x = np.array([_features(t) for t in tasks])
        y = np.array([[math.log(s.w_um), math.log(s.l_um)] for s in labels])
        mean, scale = x.mean(axis=0), x.std(axis=0)
        scale[scale == 0] = 1.0
        mean[0], scale[0] = 0.0, 1.0  # leave intercept column alone
        xs = (x - mean) / scale
        a = xs.T @ xs + ridge * np.eye(xs.shape[1])
        a[0, 0] -= ridge  # do not penalise intercept
        coef = np.linalg.solve(a, xs.T @ y)
        coords = [_fence_coords(t) for t in tasks]
        fence_lo = {k: min(c[k] for c in coords) for k in _FENCE_AXES}
        fence_hi = {k: max(c[k] for c in coords) for k in _FENCE_AXES}
        manifest = {"tasks": [task_to_dict(t) for t in tasks],
                    "labels": [[s.w_um, s.l_um] for s in labels]}
        model = cls(coef=coef, feat_mean=mean, feat_scale=scale,
                    fence_lo=fence_lo, fence_hi=fence_hi,
                    train_manifest_hash=stable_hash(manifest))
        model.freeze_hash = stable_hash({
            "train_manifest_hash": model.train_manifest_hash,
            "coef": coef.tolist(), "ridge": ridge})
        return model

    def predict(self, task: TaskSpec) -> tuple[Sizing | None, bool]:
        """Return (sizing or None if abstaining, is_extrapolation)."""
        coords = _fence_coords(task)
        extrapolation = False
        for k in _FENCE_AXES:
            lo, hi = self.fence_lo[k], self.fence_hi[k]
            span = max(hi - lo, 1e-9)
            if coords[k] < lo - 0.25 * span or coords[k] > hi + 0.25 * span:
                return None, True
            if coords[k] < lo or coords[k] > hi:
                extrapolation = True
        xs = (_features(task) - self.feat_mean) / self.feat_scale
        log_w, log_l = xs @ self.coef
        return Sizing.from_log(float(log_w), float(log_l)), extrapolation


# ------------------------------------------------------------ task family

def _make_task(rng: random.Random, task_id: str, evaluator,
               temps: list[float], w_range: tuple, vg_range: tuple,
               vd_range: tuple) -> TaskSpec:
    """Sample a ground-truth sizing, simulate it once, and set targets
    from the achieved metrics with slack. Feasible by construction.
    The ground-truth sizing is used ONLY to set targets; solvers and the
    learned model never see it (training labels are solver-found)."""
    w = math.exp(rng.uniform(math.log(w_range[0]), math.log(w_range[1])))
    l = math.exp(rng.uniform(math.log(0.6), math.log(3.0)))
    vg = rng.uniform(*vg_range)
    vd = rng.uniform(*vd_range)
    temp = rng.choice(temps)
    probe = TaskSpec(task_id=task_id, id_target_a=1e-4, vg_v=vg, vd_v=vd,
                     temp_c=temp, gm_id_min_per_v=1.0, rout_min_ohm=1.0)
    r = evaluator(probe, Sizing(w_um=w, l_um=l))
    return TaskSpec(task_id=task_id, id_target_a=r.id_a, vg_v=vg, vd_v=vd,
                    temp_c=temp,
                    gm_id_min_per_v=0.90 * r.gm_id_per_v,
                    rout_min_ohm=0.80 * r.rout_ohm)


def generate_seen_tasks(seed: int, n: int, evaluator) -> list[TaskSpec]:
    rng = random.Random(seed)
    return [_make_task(rng, f"seen-{i:02d}", evaluator,
                       temps=[-20.0, 27.0, 85.0], w_range=(3.0, 60.0),
                       vg_range=(0.85, 1.30), vd_range=(1.4, 2.4))
            for i in range(n)]


def generate_holdout_tasks(seed: int, n_interp: int, n_extrap: int,
                           evaluator) -> list[TaskSpec]:
    """Unseen variations. Interpolation: unseen temps/combinations inside
    the seen box. Extrapolation: temps and gate bias beyond the seen box
    (still inside the model fence, so the model must actually predict)."""
    rng = random.Random(seed)
    tasks = [_make_task(rng, f"holdout-interp-{i:02d}", evaluator,
                        temps=[0.0, 50.0, 70.0], w_range=(3.0, 60.0),
                        vg_range=(0.85, 1.30), vd_range=(1.4, 2.4))
             for i in range(n_interp)]
    tasks += [_make_task(rng, f"holdout-extrap-{i:02d}", evaluator,
                         temps=[-40.0, 110.0, 125.0], w_range=(40.0, 90.0),
                         vg_range=(1.30, 1.45), vd_range=(1.4, 2.4))
              for i in range(n_extrap)]
    return tasks


def assert_disjoint(seen: list[TaskSpec], holdout: list[TaskSpec]) -> None:
    seen_keys = {t.feature_tuple() for t in seen}
    overlap = [t.task_id for t in holdout if t.feature_tuple() in seen_keys]
    if overlap:
        raise ContractError(f"holdout tasks overlap seen set: {overlap}")
    ids = [t.task_id for t in seen + holdout]
    if len(ids) != len(set(ids)):
        raise ContractError("duplicate task ids")
