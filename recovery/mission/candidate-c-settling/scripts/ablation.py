#!/usr/bin/env python3
"""Counted solver/search evaluations: one-at-a-time ablations from C, SC ff.
Each variant = 1 evaluation in the 200 budget ledger."""
import json, os, sys, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import GEOM, as_dict, sc_eval, gate_area, ROOT

C = as_dict(GEOM['C'])
VARIANTS = [
 ('ncasc80', dict(Wncasc=80.)),
 ('ncasc120', dict(Wncasc=120.)),
 ('mbncs80', dict(Wmbncs=80.)),
 ('mbncs120', dict(Wmbncs=120.)),
 ('ncasc80_mbncs80', dict(Wncasc=80., Wmbncs=80.)),
 ('mirrorA', dict(Wmsrc=30., Wmcasc=120.)),
 ('mcasc120', dict(Wmcasc=120.)),
 ('msrc30', dict(Wmsrc=30.)),
 ('foldB', dict(Wfold=200., Lfold=8.)),
 ('inputA', dict(Win=120., Lin=2.)),
 ('input110', dict(Win=110.)),
 ('rnb150k', dict(Rnb_k=150.)),
]
OUT = {}
for i, (name, delta) in enumerate(VARIANTS, 1):
    g = copy.deepcopy(C); g.update(delta)
    res, _ = sc_eval(f'abl_{name}_ff', g, 'ff')
    res['eval_index'] = i
    res['gate_area_um2'] = gate_area(g)
    OUT[name] = res
    print(f"eval {i:3d} {name:18s} dx_err {[round(x) for x in res['dx_err_uv']]} "
          f"out {min(res['out_v'][3:]):.4f}/{max(res['out_v'][3:]):.4f} "
          f"area {gate_area(g)[2]:.0f}", flush=True)
json.dump(OUT, open(os.path.join(ROOT, 'ablation_results.json'), 'w'), indent=1)
print('evals used:', len(VARIANTS))
