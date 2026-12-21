#!/usr/bin/env python3
"""PVT stress SC checks beyond CP008 matrix (declared extra).
F2/F3 decks count as search evals; B/C are baseline context."""
import json, os, sys, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from harness import GEOM, as_dict, sc_eval, ROOT
C = as_dict(GEOM['C'])
CANDS = {
 'B': as_dict(GEOM['B']), 'C': C,
 'F2_mirrorA': {**C, 'Wmsrc': 30., 'Wmcasc': 120.},
 'F3_mirrorA_rnb130': {**C, 'Wmsrc': 30., 'Wmcasc': 120., 'Rnb_k': 130.},
 'F3b_mirrorA_rnb120': {**C, 'Wmsrc': 30., 'Wmcasc': 120., 'Rnb_k': 120.},
}
CONDS = [('ff_T125', 'ff', dict(temp=125)), ('ss_T125', 'ss', dict(temp=125)),
         ('ff_T-40', 'ff', dict(temp=-40)), ('ss_T-40', 'ss', dict(temp=-40)),
         ('typ_V3.6', 'typical', dict(vdd=3.6)), ('typ_V3.0', 'typical', dict(vdd=3.0)),
         ('ff_V3.6', 'ff', dict(vdd=3.6)), ('ss_V3.0', 'ss', dict(vdd=3.0))]
OUT = {}
for name, g in CANDS.items():
    OUT[name] = {}
    for tag, corner, kw in CONDS:
        res, _ = sc_eval(f'stress_{name}_{tag}', g, corner, **kw)
        OUT[name][tag] = res
    print(name, {tag: round(OUT[name][tag]['dx_err_absmax_uv']) for tag, _, _ in CONDS},
          flush=True)
json.dump(OUT, open(os.path.join(ROOT, 'stress_results.json'), 'w'), indent=1)
