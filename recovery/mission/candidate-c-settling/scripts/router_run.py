#!/usr/bin/env python3
"""AEIC router bounded iteration for C-fixed.
Reuses CP008 generate_candidate_c model (registry equations + GF180 LUT,
calibrated kf) and rd005_solver_router route()/verify_candidate().
Specs preserved from CP008; ONE declared added proxy margin from ablation
evidence: Wmcasc<=150um (mcasc190->120 cut SC ff dx err 596->358uV;
msrc alone no effect). Model does NOT contain SC static-error physics;
router output is a candidate only, ngspice decides. Budget 60 evals."""
import json, math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.expanduser(
    "~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/"
    "recovery/cp008-integration/candidate-c"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_candidate_c as G
from prototypes.rd005_solver_router import Problem, EvalResult, route, verify_candidate
from harness import ROOT

C_SIZE = np.array([130., 1.8, 110., 7.9, 20., 190.])
tele0 = dict(G.TELE)
evals = [0]

def evaluate(u):
    evals[0] += 1
    s = 10 ** np.asarray(u, float)
    try:
        m = G.model(s)
    except Exception:
        return EvalResult(eq=None, margins=np.full(16, -1.0), ppa=1e3)
    mg = list(G.margins(m)) + [math.log10(150.0 / s[5])]  # mcasc proxy
    return EvalResult(eq=None, margins=np.array(mg),
                      ppa=m["gate_area_um2"] / 1000.0)

prob = Problem(name="candidate_c_ff_settling_fix", evaluate=evaluate,
               bounds=np.log10(G.BOUNDS), margin_tol=0.0, n_corners=1,
               plateau_window=150, margin_floor=0.01, kind_hint="inequality")
t0 = time.time()
r = route(prob, np.log10(C_SIZE), budget=60)
print("route", r.status, r.solver_path, "evals", r.evals,
      "verif", r.verification_evals, "ppa", r.ppa,
      "worst_margin", r.worst_margin, r.failure_class, r.reason)
out = dict(budget=60, evals_reported=r.evals,
           verification_evals=r.verification_evals,
           evaluate_calls_counted=evals[0], status=str(r.status),
           solver_path=list(r.solver_path), ppa=r.ppa,
           worst_margin=r.worst_margin, reason=r.reason,
           x_raw_um=(10 ** r.x).tolist() if r.x is not None else None,
           wall_s=time.time() - t0,
           telemetry_delta={k: G.TELE[k] - tele0[k] for k in G.TELE},
           specs=G.SPECS, margin_names=G.MARGIN_NAMES + ["wmcasc_proxy_le150"],
           c_model=G.model(C_SIZE))
if r.x is not None:
    s_raw = 10 ** r.x
    # quantize W->10um, L->0.05um; neighbor combos counted as evals
    import itertools
    opts = []
    for i in range(6):
        step = 10.0 if i in (0, 2, 4, 5) else 0.05
        lo = max(step, math.floor(s_raw[i] / step) * step)
        opts.append(sorted({round(lo, 4), round(lo + step, 4)}))
    best = None; ncombo = 0
    for combo in itertools.product(*opts):
        cand = np.array(combo)
        if np.any(cand < G.BOUNDS[:, 0]) or np.any(cand > G.BOUNDS[:, 1]):
            continue
        ncombo += 1
        rr = evaluate(np.log10(cand))
        if rr.worst_margin >= 0 and (best is None or rr.ppa < best[1].ppa):
            best = (cand, rr)
    out['quantize_combos_evaluated'] = ncombo
    if best is not None:
        s_q = best[0]
        ver = verify_candidate(prob, np.log10(s_q))
        out['x_quantized_um'] = s_q.tolist()
        out['quantized_model'] = G.model(s_q)
        out['quantized_margins'] = dict(zip(out['margin_names'],
            list(G.margins(G.model(s_q))) + [math.log10(150.0 / s_q[5])]))
        out['quantized_fresh_verify'] = dict(ok=bool(ver.ok),
            worst_margin=ver.worst_margin, failure_class=str(ver.failure_class))
        print("quantized", s_q, "verify", out['quantized_fresh_verify'])
        print("model", {k: round(v, 3) for k, v in out['quantized_model'].items()})
out['evaluate_calls_total'] = evals[0]
print("evaluate calls total (router+quantize):", evals[0])
json.dump(out, open(os.path.join(ROOT, 'router_results.json'), 'w'), indent=1)
