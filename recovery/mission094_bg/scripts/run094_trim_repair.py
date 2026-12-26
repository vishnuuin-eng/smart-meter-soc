#!/usr/bin/env python3
"""Mission094-B4: repair/refine wide2b (standk2.74) trim MC: seeds
failing gate after Newton get const-code search dc=-3..+1 at 27/85
(seed405 Newton diverged from collapsed iter1 OP: restart from
cc_raw/pc_raw solve); seed416 -40 collapsed OP verified by tran.
Plus ss/ff mismatch subset (301-308) untrim+solve for PTAT/const
code headroom at corners. Reads trim_wide094b.json."""
import sys, json
sys.path.insert(0, 'scripts')
from common094 import *
from run094_trim_wide2 import op_job, solve_codes
from run094_trim_wide import INC, VARIANTS
import numpy as np

d = json.load(open(M / "results/trim_wide094b.json"))
rows = {r["seed"]: r for r in d["mc_rows"]}
gc = d["gains"]["gc_mV"] * 1e-3; gp = d["gains"]["gp85_mV"] * 1e-3
bad = [s for s, r in rows.items() if r["max_err_mV"] > GATE_ERR_MV and r["max_err_mV"] < 20]
print("search seeds", bad, flush=True)
base = {}
for s in bad:
    r = rows[s]
    base[s] = (round(r["cc_raw"]), round(r["pc_raw"])) if r["max_err_mV"] > 20 else (r["const"], r["ptat"])
jobs = [(f"rep094_s{s}_cc{base[s][0]+dc}_{t}", "tt", t, base[s][0] + dc, base[s][1],
         "wide2", 1, 1, s) for s in bad for dc in (-3, -2, -1, 0, 1) for t in (27, 85)]
r = parallel(jobs, op_job, workers=8)
best = {}
for s in bad:
    cands = []
    for dc in (-3, -2, -1, 0, 1):
        e = {t: (r[f"rep094_s{s}_cc{base[s][0]+dc}_{t}"]["v(vref)"] - 1.216) * 1e3 for t in (27, 85)}
        if all(abs(x) < 20 for x in e.values()):
            cands.append((dc, abs(e[27]) + abs(e[85])))
    best[s] = min(cands, key=lambda x: x[1])[0]
    print(s, "base", base[s], "cands", [(dc, round(v, 2)) for dc, v in cands], "best", best[s], flush=True)
jobs = [(f"rep094_s{s}_verify_{t}", "tt", t, base[s][0] + best[s], base[s][1],
         "wide2", 1, 1, s) for s in bad for t in TEMPS_MC]
r2 = parallel(jobs, op_job, workers=8)
out = {}
for s in bad:
    V = np.array([r2[f"rep094_s{s}_verify_{t}"]["v(vref)"] for t in TEMPS_MC])
    err = (V - 1.216) * 1e3
    out[str(s)] = dict(const_new=int(base[s][0] + best[s]), ptat=int(base[s][1]),
        err_mV={str(t): float(e) for t, e in zip(TEMPS_MC, err)},
        max_err_mV=float(np.max(np.abs(err))),
        box_ppmK=float((V.max() - V.min()) / 1.216 / 145 * 1e6))
    print(s, out[str(s)], flush=True)

# seed416 -40C tran verify (OP deck collapsed; tran-reached state)
sub, params, bits, centre, _ = VARIANTS["wide2"]
csv = M / "raw/rep094_s416_tran_-40.csv"
deck = (hdr(LIB["tt"], -40, mismatch=1, glob=1, seed=416) +
        ".options method=gear reltol=0.003 trtol=2 abstol=1e-11 vntol=3e-6\n" + INC +
        body(-40, const_code=rows[416]["const"], ptat_code=rows[416]["ptat"],
             vdd_src="PWL(0 0 50u 3.3 200u 3.3)", loads=TRAN_LOADS,
             dac_sub=sub, dac_params=params, dac_bits=bits, ptat_params="standk=2.74") +
        f".ic v(vref)=0 v(xbg.pg)=0\n.tran 0.5u 200u 0 0.5u uic\n"
        f".control\nrun\nwrdata {csv} v(vref) i(vdd)\n.endc\n.end\n")
run_deck("rep094_s416_tran_-40", deck, rawfile=csv)
a = np.loadtxt(csv); t = a[:, 0] * 1e6; vref = a[:, 1]
v416 = float(np.median(vref[t > 150]))
print("s416 tran -40 vref", v416, "err mV", (v416 - 1.216) * 1e3, flush=True)
out["416_tran_-40"] = dict(vref=v416, err_mV=(v416 - 1.216) * 1e3)

# ss/ff mismatch code headroom subset
jobs = [(f"rep094_{c}_s{s}_untrim_{t}", c, t, 128, 32, "wide2", 1, 0, s)
        for c in ("ss", "ff") for s in range(301, 309) for t in (27, 85)]
r3 = parallel(jobs, op_job, workers=8)
head = {}
for c in ("ss", "ff"):
    ccs, pcs, uns = [], [], []
    for s in range(301, 309):
        v = {t: r3[f"rep094_{c}_s{s}_untrim_{t}"]["v(vref)"] for t in (27, 85)}
        if any(x is None or abs(x - 1.216) > 0.2 for x in v.values()):
            print(c, s, "OP collapse", v, flush=True); continue
        cc, pc, sat, cc_raw, pc_raw = solve_codes(v[27], v[85], gc, gp)
        ccs.append(cc_raw); pcs.append(pc_raw); uns.append((v[27] - 1.216) * 1e3)
    head[c] = dict(n=len(ccs), untrim27_mean_mV=float(np.mean(uns)),
                   cc_raw_mean=float(np.mean(ccs)), cc_raw_range=[float(min(ccs)), float(max(ccs))],
                   pc_raw_mean=float(np.mean(pcs)), pc_raw_range=[float(min(pcs)), float(max(pcs))])
    print("headroom", c, head[c], flush=True)

npass = 0
for s, row in rows.items():
    if str(s) in out:
        me, bx = out[str(s)]["max_err_mV"], out[str(s)]["box_ppmK"]
    elif s == 416:
        me = max(abs(out["416_tran_-40"]["err_mV"]), abs(row["err_mV"]["27"]),
                 abs(row["err_mV"]["85"]), abs(row["err_mV"]["105"])); bx = row["box_ppmK"]
    else:
        me, bx = row["max_err_mV"], row["box_ppmK"]
    npass += (me <= GATE_ERR_MV and bx <= 25)
print(f"combined wide2b gate pass {npass}/16", flush=True)
json.dump(dict(repaired=out, headroom=head, combined_gate_pass=f"{npass}/16"),
          open(M / "results/trim_repair094.json", "w"), indent=1)
print("TRIM_REPAIR094_DONE")
