#!/usr/bin/env python3
"""Mission094-B2: production-style trim code search refinement for wide2
glob seeds with max_err>1.0mV after 1 Newton iteration (residual is
DAC INL in mV doubling with LSB; a real trim flow searches codes).
Try const-1/-2/-3 (residuals negative, gc<0) at 27/85C, pick min
|e27|+|e85|, verify -40/27/85/105 gate. Reads trim_wide094.json."""
import sys, json
sys.path.insert(0, 'scripts')
from common094 import *
from run094_trim_wide import op_job
import numpy as np

d = json.load(open(M / "results/trim_wide094.json"))
rows = {r["seed"]: r for r in d["mc_rows"]}
bad = [s for s, r in rows.items() if r["max_err_mV"] > 1.0]
print("refine seeds", bad, flush=True)
jobs = [(f"ref094_s{s}_cc{rows[s]['const']+dc}_{t}", "tt", t, rows[s]["const"] + dc,
         rows[s]["ptat"], "wide2", 1, 1, s) for s in bad for dc in (-1, -2, -3) for t in (27, 85)]
r = parallel(jobs, op_job, workers=8)
best = {}
for s in bad:
    cands = [(0, abs(rows[s]["err_mV"]["27"]) + abs(rows[s]["err_mV"]["85"]))]
    for dc in (-1, -2, -3):
        e = {t: (r[f"ref094_s{s}_cc{rows[s]['const']+dc}_{t}"]["v(vref)"] - 1.216) * 1e3 for t in (27, 85)}
        cands.append((dc, abs(e[27]) + abs(e[85])))
    best[s] = min(cands, key=lambda x: x[1])[0]
    print(s, "cands", [(dc, round(v, 2)) for dc, v in cands], "best dc", best[s], flush=True)
jobs = [(f"ref094_s{s}_verify_{t}", "tt", t, rows[s]["const"] + best[s],
         rows[s]["ptat"], "wide2", 1, 1, s) for s in bad for t in TEMPS_MC]
r2 = parallel(jobs, op_job, workers=8)
out = {}
for s in bad:
    V = np.array([r2[f"ref094_s{s}_verify_{t}"]["v(vref)"] for t in TEMPS_MC])
    err = (V - 1.216) * 1e3
    out[str(s)] = dict(const_new=rows[s]["const"] + best[s], dc=best[s],
        err_mV={str(t): float(e) for t, e in zip(TEMPS_MC, err)},
        max_err_mV=float(np.max(np.abs(err))),
        box_ppmK=float((V.max() - V.min()) / 1.216 / 145 * 1e6))
    print(s, out[str(s)], flush=True)
# combined gate count
npass = 0
for s, row in rows.items():
    me = out[str(s)]["max_err_mV"] if str(s) in out else row["max_err_mV"]
    bx = out[str(s)]["box_ppmK"] if str(s) in out else row["box_ppmK"]
    npass += (me <= GATE_ERR_MV and bx <= GATE_BOX)
print(f"combined gate pass {npass}/16", flush=True)
json.dump(dict(refined=out, combined_gate_pass=f"{npass}/16"),
          open(M / "results/trim_refine094.json", "w"), indent=1)
print("TRIM_REFINE094_DONE")
