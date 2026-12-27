#!/usr/bin/env python3
"""Mission099 trim-target curvature centring verification subset.
Full MC at target 1.2160V: err-40 mean -0.77..-0.93mV (curvature),
ff 31/32 gate (seed721 maxerr1.877>1.824). Shift analysis [E] says
target +0.4mV centres errors. Verify with real decks: worst-8 rows
per set (by maxerr) re-trimmed from cached untrim values with
target=1.2164V, same solve/Newton/search flow, verify -40/27/85/105
vs unchanged gate max|err|<=1.824mV, box<=25ppm/K. Gate NOT relaxed;
trim target offset is a trim-flow choice. Schematic only, no push."""
import sys, json
sys.path.insert(0, 'scripts')
from common099 import *
from run099_trim_mc import op_job, GAINS
import numpy as np

TARGET = 1.2164
SETS = [("glob_tt", "tt", 1, 1), ("mis_ss", "ss", 1, 0), ("mis_ff", "ff", 1, 0)]

def solve_t(v27, v85, corner):
    gc, gp85 = [g / 1e3 for g in GAINS[corner]]
    gp27 = gp85 * 300.15 / 358.15
    dcc, dpc = np.linalg.solve(np.array([[gc, gp27], [gc, gp85]]),
                               np.array([TARGET - v27, TARGET - v85]))
    return int(min(255, max(0, round(128 + dcc)))), int(min(63, max(0, round(32 + dpc))))

if __name__ == "__main__":
    mc = json.load(open(M / "results/trim_mc099.json"))
    out = {}
    for sname, corner, mis, glob in SETS:
        rows = sorted(mc[sname]["rows"], key=lambda r: -r["max_err_mV"])[:8]
        st = {}
        for r in rows:
            s = r["seed"]
            v27 = VREF_TGT + r["untrim_err27_mV"] / 1e3
            v85 = VREF_TGT + r["untrim_err85_mV"] / 1e3
            cc, pc = solve_t(v27, v85, corner)
            st[s] = dict(const=cc, ptat=pc, old_maxerr=r["max_err_mV"])
        for it in (1, 2):
            jobs = [(f"tgt099_{sname}_s{s}_trim{it}_{t}", corner, t, st[s]["const"],
                     st[s]["ptat"], mis, glob, s) for s in st for t in (27, 85)]
            r_ = parallel(jobs, op_job, workers=4)
            for s in st:
                v = {t: r_[f"tgt099_{sname}_s{s}_trim{it}_{t}"]["vref"] for t in (27, 85)}
                st[s][f"trim{it}"] = v
                e27, e85 = (v[27] - TARGET) * 1e3, (v[85] - TARGET) * 1e3
                if it == 1 and (abs(e27) > 0.35 or abs(e85) > 0.35):
                    gc, gp85 = [g / 1e3 for g in GAINS[corner]]
                    gp27 = gp85 * 300.15 / 358.15
                    dcc, dpc = np.linalg.solve(np.array([[gc, gp27], [gc, gp85]]),
                                               np.array([TARGET - v[27], TARGET - v[85]]))
                    st[s]["const"] = int(min(255, max(0, round(st[s]["const"] + dcc))))
                    st[s]["ptat"] = int(min(63, max(0, round(st[s]["ptat"] + dpc))))
        # const-code search (same as full MC) on 27/85 vs TARGET
        for s in st:
            v = st[s]["trim2"]
            if max(abs(v[27]-TARGET), abs(v[85]-TARGET))*1e3 > 1.0:
                dcs = (-3,-2,-1) if (v[27]-TARGET)+(v[85]-TARGET) < 0 else (1,2,3)
                jobs = [(f"tgt099_{sname}_s{s}_srch{dc:+d}_{t}", corner, t,
                         min(255,max(0,st[s]["const"]+dc)), st[s]["ptat"], mis, glob, s)
                        for dc in dcs for t in (27,85)]
                rs = parallel(jobs, op_job, workers=4)
                cands = [(0, abs(v[27]-TARGET)+abs(v[85]-TARGET))]
                for dc in dcs:
                    ee = {t: rs[f"tgt099_{sname}_s{s}_srch{dc:+d}_{t}"]["vref"] for t in (27,85)}
                    cands.append((dc, abs(ee[27]-TARGET)+abs(ee[85]-TARGET)))
                dc_best = min(cands, key=lambda x: x[1])[0]
                if dc_best != 0:
                    st[s]["const"] = min(255, max(0, st[s]["const"]+dc_best))
                    st[s]["trim2"] = {t: rs[f"tgt099_{sname}_s{s}_srch{dc_best:+d}_{t}"]["vref"]
                                      for t in (27,85)}
        jobs = [(f"tgt099_{sname}_s{s}_ver{t}", corner, t, st[s]["const"], st[s]["ptat"],
                 mis, glob, s) for s in st for t in (-40, 105)]
        r_ = parallel(jobs, op_job, workers=4)
        res = []
        for s in st:
            last = "trim2" if "trim2" in st[s] and st[s].get("trim2") != st[s].get("trim1") else "trim1"
            # trim2 decks exist for all (rerun same codes if no Newton); use trim2
            v = {27: st[s]["trim2"][27], 85: st[s]["trim2"][85],
                 -40: r_[f"tgt099_{sname}_s{s}_ver-40"]["vref"],
                 105: r_[f"tgt099_{sname}_s{s}_ver105"]["vref"]}
            V = np.array([v[t] for t in TEMPS_MC])
            err = (V - VREF_TGT) * 1e3
            res.append(dict(seed=s, const=st[s]["const"], ptat=st[s]["ptat"],
                            old_maxerr=st[s]["old_maxerr"],
                            err_mV={str(t): float(e) for t, e in zip(TEMPS_MC, err)},
                            max_err_mV=float(np.max(np.abs(err))),
                            box_ppmK=float((V.max() - V.min()) / VREF_TGT / 145 * 1e6),
                            gate_pass=bool(np.max(np.abs(err)) <= GATE_ERR_MV)))
            print(sname, res[-1], flush=True)
        out[sname] = res
    json.dump(dict(target=TARGET, sets=out), open(M / "results/trim_target099.json", "w"), indent=1)
    print("TRIM_TARGET099_DONE")
