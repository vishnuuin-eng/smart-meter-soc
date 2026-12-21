#!/usr/bin/env python3
"""Sensitivity-guided sizing — OFFLINE SYNTHETIC prototype (offline5).

UNREGISTERED. No registry mutation, no registration/adoption/fit claim,
no PDK, no ngspice, no GF180/SMIC180 claim. The surrogate below is
invented arithmetic (folded-cascode-flavoured exponents only); it is
NOT the dxmax evaluator (that stays UNREGISTERED, offline3/4), NOT a
device model, and sensitivities measured here do not transfer to any
real circuit. Purpose: qualify the *method plumbing* — normalised
log-sensitivities, step-size convergence, trust-region acceptance,
eval counting (feeds cpa_telemetry), abstention fences — failing-first,
before any separately approved live budget could use it.

Method: margins m_i(x) >= 0 feasible, x = ln(sizing vars).
S_ij = dm_i/dln(x_j) by central finite differences. Guided step =
softmax-weighted worst-margin gradient minus cost gradient, clipped
to a trust region, backtracking acceptance on the true (synthetic)
objective. Every evaluator call is counted; FD calls are not free.
"""
from __future__ import annotations
import math, random
from dataclasses import dataclass, field

LABEL = "UNREGISTERED_SYNTHETIC"
VARS = ("W_in", "W_fold", "Cc", "Itail")          # log-space variables
BOUNDS = ((-1.0, 2.5), (-1.0, 2.5), (-1.5, 1.5), (-1.5, 2.0))  # ln units [S]
MARGINS = ("gain", "gbw", "pm", "sigma", "power", "area")
PROVENANCES = ("synthetic",)  # anything else abstains in this prototype


class Abstain(ValueError):
    def __init__(self, code, msg):
        super().__init__(f"ABSTAIN[{code}]: {msg}"); self.code = code


@dataclass
class Counter:
    evals: int = 0
    by_kind: dict = field(default_factory=dict)
    def tick(self, kind):
        self.evals += 1; self.by_kind[kind] = self.by_kind.get(kind, 0) + 1


def _check_x(x):
    if len(x) != len(VARS):
        raise Abstain("DIMENSION", f"x len {len(x)} != {len(VARS)}")
    for v, (lo, hi), name in zip(x, BOUNDS, VARS):
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or not math.isfinite(v):
            raise Abstain("NONFINITE", f"{name}={v!r}")
        if not lo <= v <= hi:
            raise Abstain("OUT_OF_FENCE", f"{name} ln={v} outside [{lo},{hi}]")


def margins(x, counter: Counter | None = None, kind="eval"):
    """Invented surrogate margins [S]. >=0 feasible. Not a circuit."""
    _check_x(x)
    if counter is not None:
        counter.tick(kind)
    w_in, w_fold, cc, it = x
    gm = 0.5 * w_in + 0.5 * it            # ln gm proxy
    ro = -0.7 * it + 0.3 * w_fold         # ln ro proxy
    # Quadratic saturation terms [S] so FD step-convergence is a real
    # check, not exactness on a linear model.
    return {
        "gain":  gm + ro - 0.55 - 0.08 * (it - 0.3) ** 2 - 0.04 * it ** 3,
        "gbw":   gm - cc - 0.45 - 0.05 * cc ** 2,
        "pm":    0.55 + 0.45 * cc - 0.35 * gm + 0.2 * w_fold - 0.06 * cc ** 2,
        "sigma": 0.5 * w_in + 0.25 * w_fold - 0.55 - 0.03 * w_in ** 2 - 0.03 * w_in ** 3,
        "power": 0.75 - it,                            # Itail budget
        "area":  1.15 - 0.45 * w_in - 0.45 * w_fold - 0.25 * cc
                 - 0.04 * w_fold ** 2,
    }


def objective(x, counter=None, kind="eval", tau=0.08):
    """Soft-min of margins (smooth worst-margin). Higher is better."""
    m = margins(x, counter, kind)
    vals = list(m.values()); mn = min(vals)
    return mn - tau * math.log(sum(math.exp(-(v - mn) / tau) for v in vals)), m


def sensitivities(x, counter, h=1e-3):
    """Central FD S_ij = dm_i/dln x_j. Costs exactly 2*len(VARS) evals.
    Abstains if h is absurd or a perturbed point leaves the fence
    (one-sided FD at a fence would silently bias S — refuse instead)."""
    _check_x(x)
    if not (1e-6 <= h <= 0.05):
        raise Abstain("STEP", f"h={h} outside [1e-6,0.05] ln units")
    S = {m: [] for m in MARGINS}
    for j in range(len(VARS)):
        xp, xm = list(x), list(x); xp[j] += h; xm[j] -= h
        try:
            mp = margins(xp, counter, "fd"); mm = margins(xm, counter, "fd")
        except Abstain as e:
            raise Abstain("OUT_OF_FENCE",
                          f"FD probe for {VARS[j]} leaves fence; "
                          f"move interior or shrink h ({e})") from e
        for m in MARGINS:
            S[m].append((mp[m] - mm[m]) / (2 * h))
    return S


def step_convergence(x, counter):
    """|S(h)-S(h/2)| max entry — FD truncation check [S]. Costs 16 evals."""
    s1 = sensitivities(x, counter, h=0.04)
    s2 = sensitivities(x, counter, h=0.02)
    return max(abs(a - b) for m in MARGINS for a, b in zip(s1[m], s2[m]))


def ranking(S):
    """Variables ranked by worst-margin leverage: max_i |S_ij| weighted
    only over near-binding margins is caller policy; here plain L2 norm,
    labelled as such (a ranking is not an attribution claim)."""
    return sorted(((VARS[j], math.sqrt(sum(S[m][j] ** 2 for m in MARGINS)))
                   for j in range(len(VARS))), key=lambda t: -t[1])


def guided(x0, budget=120, trust=0.35, tau=0.08, provenance="synthetic"):
    """Sensitivity-guided search. Returns dict; evals counted honestly
    (FD + line-search + initial). Stops at feasibility (all margins>=0)
    or budget; never exceeds budget by construction of the loop guard."""
    if provenance not in PROVENANCES:
        raise Abstain("REGIME", f"provenance {provenance!r}: synthetic only; "
                                "live/measured evaluators need separate approval")
    if budget < 1:
        raise Abstain("MISSING", "budget must be >=1 (no unbounded search)")
    _check_x(x0)
    c = Counter(); x = [float(v) for v in x0]
    obj, m = objective(x, c, "init", tau)
    hist = [(c.evals, min(m.values()))]
    while min(m.values()) < 0 and c.evals < budget:
        if c.evals + 2 * len(VARS) + 1 > budget:
            break
        S = sensitivities(x, c)
        # softmax weights on near-worst margins -> ascent direction
        mn = min(m.values())
        w = {k: math.exp(-(v - mn) / tau) for k, v in m.items()}
        z = sum(w.values()); w = {k: v / z for k, v in w.items()}
        g = [sum(w[k] * S[k][j] for k in MARGINS) for j in range(len(VARS))]
        nrm = math.sqrt(sum(v * v for v in g)) or 1.0
        accepted = False
        step = trust
        while step >= 1e-3 and c.evals < budget:
            cand = [min(max(x[j] + step * g[j] / nrm, BOUNDS[j][0] + 2e-3),
                        BOUNDS[j][1] - 2e-3) for j in range(len(VARS))]
            o2, m2 = objective(cand, c, "line", tau)
            if o2 > obj + 1e-9:
                x, obj, m, accepted = cand, o2, m2, True; break
            step /= 2
        hist.append((c.evals, min(m.values())))
        if not accepted:
            break
    return {"label": LABEL, "x": x, "margins": m,
            "feasible": min(m.values()) >= 0, "evals": c.evals,
            "evals_by_kind": dict(c.by_kind), "history": hist,
            "budget": budget}


def random_baseline(x0, budget=120, seed=0, radius=0.6):
    """Same-budget random-restart-around-x0 baseline [S]. Deterministic."""
    _check_x(x0); rng = random.Random(seed); c = Counter()
    best_x, best_m = list(x0), margins(x0, c, "init")
    while min(best_m.values()) < 0 and c.evals < budget:
        cand = [min(max(x0[j] + rng.uniform(-radius, radius),
                        BOUNDS[j][0]), BOUNDS[j][1]) for j in range(len(VARS))]
        m = margins(cand, c, "random")
        if min(m.values()) > min(best_m.values()):
            best_x, best_m = cand, m
    return {"label": LABEL, "x": best_x, "margins": best_m,
            "feasible": min(best_m.values()) >= 0, "evals": c.evals,
            "evals_by_kind": dict(c.by_kind), "budget": budget}
