"""Strong conventional baseline optimizer for Mission 007 workstream C.

Differential evolution (DE/rand/1/bin) + Nelder-Mead polish, bounded,
penalty objective supplied by caller. Dimension-agnostic: the same code
sizes the single-device family (2 vars) and the differential pair (5 vars).

Predeclared parameters (PROTOCOL.md, literature defaults, not tuned on any
holdout): F=0.7, CR=0.9, population = max(10, 3*dim) unless overridden,
DE phase <= 80% of budget, Nelder-Mead polish with the remainder,
early stop at first feasible point when stop_at_first_feasible.

Accounting: every objective query counts against the cap, including
duplicates (duplicates are not re-evaluated within a run; no cache is
shared across runs). Exceeding the cap is impossible by construction:
the query function refuses past-cap queries and the search unwinds.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field


class _BudgetDone(Exception):
    pass


@dataclass
class OptRecord:
    queries: int
    evals_to_first_feasible: int | None
    best_x: list
    best_penalty: float
    best_feasible: bool
    history: list = field(default_factory=list)  # (query, x, penalty, feasible)


def _lhs(rng: random.Random, n: int, bounds: list[tuple[float, float]]):
    dim = len(bounds)
    cols = []
    for d in range(dim):
        perm = list(range(n))
        rng.shuffle(perm)
        lo, hi = bounds[d]
        cols.append([lo + (perm[i] + rng.random()) / n * (hi - lo)
                     for i in range(n)])
    return [[cols[d][i] for d in range(dim)] for i in range(n)]


def _clip(x, bounds):
    return [min(max(v, lo), hi) for v, (lo, hi) in zip(x, bounds)]


def strong_optimize(objective, bounds, budget_cap, seed, init_x=None,
                    pop_size=None, de_frac=0.8, f_factor=0.7, cr=0.9,
                    stop_at_first_feasible=True):
    """objective(x) -> (penalty: float, feasible: bool).

    init_x, if given, replaces population member 0 (the ONLY difference
    between baseline / learned / shuffled in the paired experiment).
    Returns OptRecord. Queries never exceed budget_cap.
    """
    if budget_cap <= 0:
        raise ValueError("budget_cap must be positive")
    dim = len(bounds)
    pop_n = pop_size or max(10, 3 * dim)
    pop_n = min(pop_n, budget_cap)
    rng = random.Random(seed)
    de_cap = max(pop_n, int(round(de_frac * budget_cap)))
    de_cap = min(de_cap, budget_cap)

    state = {"queries": 0, "first_feasible": None, "best_x": None,
             "best_pen": math.inf, "best_feas": False, "history": []}
    cache: dict[tuple, tuple[float, bool]] = {}

    def query(x):
        if state["queries"] >= budget_cap:
            raise _BudgetDone
        x = _clip([float(v) for v in x], bounds)
        if not all(math.isfinite(v) for v in x):
            raise ValueError(f"non-finite search point {x}")
        state["queries"] += 1
        key = tuple(round(v, 9) for v in x)
        if key not in cache:
            pen, feas = objective(list(x))
            if not math.isfinite(pen):
                pen = 1e18
            cache[key] = (float(pen), bool(feas))
        pen, feas = cache[key]
        state["history"].append((state["queries"], list(x), pen, feas))
        if feas and state["first_feasible"] is None:
            state["first_feasible"] = state["queries"]
        # Best point: feasible beats infeasible; then lower penalty.
        if (state["best_x"] is None
                or (feas and not state["best_feas"])
                or (feas == state["best_feas"] and pen < state["best_pen"])):
            state["best_x"], state["best_pen"], state["best_feas"] = \
                list(x), pen, feas
        return pen, feas

    def done():
        return (stop_at_first_feasible
                and state["first_feasible"] is not None)

    try:
        # --- DE phase -------------------------------------------------
        pop = _lhs(rng, pop_n, bounds)
        if init_x is not None:
            pop[0] = _clip([float(v) for v in init_x], bounds)
        pop_pen, pop_feas = [], []
        for x in pop:
            pen, feas = query(x)
            pop_pen.append(pen)
            pop_feas.append(feas)
            if done():
                break
        while not done() and state["queries"] < de_cap:
            for i in range(pop_n):
                if done() or state["queries"] >= de_cap:
                    break
                idx = [j for j in range(pop_n) if j != i]
                a, b, c = (pop[j] for j in rng.sample(idx, 3))
                j_rand = rng.randrange(dim)
                trial = []
                for d in range(dim):
                    mutant = a[d] + f_factor * (b[d] - c[d])
                    v = mutant if (rng.random() < cr or d == j_rand) \
                        else pop[i][d]
                    lo, hi = bounds[d]
                    # Reflect into bounds (standard DE bound handling).
                    if v < lo:
                        v = lo + (lo - v) % (hi - lo)
                    elif v > hi:
                        v = hi - (v - hi) % (hi - lo)
                    trial.append(v)
                pen, feas = query(trial)
                # Selection: feasible beats infeasible, then penalty.
                if (feas and not pop_feas[i]) or (
                        feas == pop_feas[i] and pen <= pop_pen[i]):
                    pop[i], pop_pen[i], pop_feas[i] = trial, pen, feas
        # --- Nelder-Mead polish from best-so-far ----------------------
        if not done() and state["queries"] < budget_cap \
                and state["best_x"] is not None:
            _nelder_mead(query, state["best_x"], bounds, done,
                         lambda: state["queries"] >= budget_cap)
    except _BudgetDone:
        pass

    return OptRecord(queries=state["queries"],
                     evals_to_first_feasible=state["first_feasible"],
                     best_x=state["best_x"], best_penalty=state["best_pen"],
                     best_feasible=state["best_feas"],
                     history=state["history"])


def _nelder_mead(query, x0, bounds, done, exhausted,
                 alpha=1.0, gamma=2.0, rho=0.5, sigma=0.5):
    """Bounded Nelder-Mead; simplex step 10% of each bound span."""
    dim = len(bounds)
    simplex = [list(x0)]
    for d in range(dim):
        x = list(x0)
        step = 0.10 * (bounds[d][1] - bounds[d][0])
        x[d] = x[d] + step if x[d] + step <= bounds[d][1] else x[d] - step
        simplex.append(_clip(x, bounds))
    vals = []
    for x in simplex:
        if done() or exhausted():
            return
        vals.append(query(x))

    def rank(v):  # feasible first, then penalty
        return (0 if v[1] else 1, v[0])

    while not done() and not exhausted():
        order = sorted(range(dim + 1), key=lambda i: rank(vals[i]))
        simplex = [simplex[i] for i in order]
        vals = [vals[i] for i in order]
        centroid = [sum(simplex[i][d] for i in range(dim)) / dim
                    for d in range(dim)]
        worst = simplex[-1]
        xr = _clip([centroid[d] + alpha * (centroid[d] - worst[d])
                    for d in range(dim)], bounds)
        vr = query(xr)
        if rank(vr) < rank(vals[0]):
            if done() or exhausted():
                return
            xe = _clip([centroid[d] + gamma * (xr[d] - centroid[d])
                        for d in range(dim)], bounds)
            ve = query(xe)
            simplex[-1], vals[-1] = (xe, ve) if rank(ve) < rank(vr) \
                else (xr, vr)
        elif rank(vr) < rank(vals[-2]):
            simplex[-1], vals[-1] = xr, vr
        else:
            if done() or exhausted():
                return
            if rank(vr) < rank(vals[-1]):  # outside contraction
                xc = _clip([centroid[d] + rho * (xr[d] - centroid[d])
                            for d in range(dim)], bounds)
            else:                          # inside contraction
                xc = _clip([centroid[d] + rho * (worst[d] - centroid[d])
                            for d in range(dim)], bounds)
            vc = query(xc)
            if rank(vc) < min(rank(vr), rank(vals[-1])):
                simplex[-1], vals[-1] = xc, vc
            else:  # shrink toward best
                for i in range(1, dim + 1):
                    if done() or exhausted():
                        return
                    simplex[i] = _clip(
                        [simplex[0][d] + sigma * (simplex[i][d]
                                                  - simplex[0][d])
                         for d in range(dim)], bounds)
                    vals[i] = query(simplex[i])
