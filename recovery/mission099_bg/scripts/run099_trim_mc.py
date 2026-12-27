#!/usr/bin/env python3
"""Mission099 Task1: FULL trim MC after x2 widening, standk=3.7.
Fresh seeds: global+mismatch tt n=64 (501-564), mismatch ss n=32
(601-632), mismatch ff n=32 (701-732). Two-temp (27+85C) closed-loop
const+PTAT solve with nominal per-corner gains, one Newton iteration
if |e27|/|e85|>0.35mV, then production-style const-code search
(cc-3..+3 at 27/85) if max|err|>1.0mV; verify -40/27/85/105C.
Gates (091-094 provisional internal): max|err|<=1.824mV vs 1.216V,
box<=25ppm/K over -40..105C. OP collapsed rows (vref outside
1.05-1.35V, known solver alternate state) repaired by DC vdd-sweep
continuation (run099_op_repair.py) and counted, never dropped.
ff set -40 verify = ff-40 collapse margin check (with anchor margins).
Schematic only, <=105C, no push, production HOLD, POR42 not executed."""
import sys, json
sys.path.insert(0, 'scripts')
from common099 import *
import numpy as np
from scipy import stats

GAINS = {"tt": (-0.585, -0.692), "ss": (-0.586, -0.692), "ff": (-0.586, -0.690)}  # mV/code, anchor099
SETS = [("glob_tt", "tt", 1, 1, range(501, 565)),
        ("mis_ss", "ss", 1, 0, range(601, 633)),
        ("mis_ff", "ff", 1, 0, range(701, 733))]

def op_job(spec):
    name, corner, temp, cc, pc, mis, glob, seed = spec
    d = (hdr(LIB[corner], temp, mismatch=mis, glob=glob, seed=seed) + INC +
         body(temp, const_code=cc, ptat_code=pc) + NODESET +
         ".control\nop\nprint v(vref) i(vdd) v(xbg.st)\n.endc\n.end\n")
    out = run_deck(name, d)
    vals = parse_prints(out)
    v = vals.get("v(vref)")
    repaired = False
    if v is None or not (1.05 < v < 1.35):
        csv = M / f"raw/{name}_dcs.csv"
        d2 = (hdr(LIB[corner], temp, mismatch=mis, glob=glob, seed=seed) + INC +
              body(temp, const_code=cc, ptat_code=pc) + NODESET +
              f".control\ndc vdd 0 3.3 0.05\nwrdata {csv} v(vref) v(xbg.st)\n.endc\n.end\n")
        run_deck(name + "_dcs", d2, rawfile=csv)
        if csv.exists():
            a = np.loadtxt(csv); v = float(a[-1, 1]); repaired = True
    return name, dict(vref=v, repaired=repaired,
                      idd_uA=-vals["i(vdd)"] * 1e6 if "i(vdd)" in vals and not repaired else None)

def solve(v27, v85, corner):
    gc, gp85 = [g / 1e3 for g in GAINS[corner]]
    gp27 = gp85 * 300.15 / 358.15
    A = np.array([[gc, gp27], [gc, gp85]])
    dcc, dpc = np.linalg.solve(A, np.array([VREF_TGT - v27, VREF_TGT - v85]))
    cc_raw, pc_raw = 128 + dcc, 32 + dpc
    sat = not (0 <= cc_raw <= 255 and 0 <= pc_raw <= 63)
    return (int(min(255, max(0, round(cc_raw)))), int(min(63, max(0, round(pc_raw)))),
            sat, float(cc_raw), float(pc_raw))

def run_set(sname, corner, mis, glob, seeds):
    seeds = list(seeds)
    jobs = [(f"trim099_{sname}_s{s}_untrim{t}", corner, t, 128, 32, mis, glob, s)
            for s in seeds for t in (27, 85)]
    r = parallel(jobs, op_job, workers=4)
    st = {}
    for s in seeds:
        v = {t: r[f"trim099_{sname}_s{s}_untrim{t}"]["vref"] for t in (27, 85)}
        cc, pc, sat, ccr, pcr = solve(v[27], v[85], corner)
        st[s] = dict(seed=s, const=cc, ptat=pc, sat=sat, cc_raw=ccr, pc_raw=pcr,
                     untrim={str(t): v[t] for t in v}, n_meas=2, stage="solve",
                     repairs=sum(r[f"trim099_{sname}_s{s}_untrim{t}"]["repaired"] for t in (27, 85)))
    print(sname, "untrim done", flush=True)
    # trim verify 27/85, Newton iterate once if needed
    for it in (1, 2):
        todo = [s for s in seeds if st[s]["stage"] in ("solve", "newton")]
        if not todo: break
        jobs = [(f"trim099_{sname}_s{s}_trim{it}_{t}", corner, t, st[s]["const"],
                 st[s]["ptat"], mis, glob, s) for s in todo for t in (27, 85)]
        r = parallel(jobs, op_job, workers=4)
        for s in todo:
            v = {t: r[f"trim099_{sname}_s{s}_trim{it}_{t}"]["vref"] for t in (27, 85)}
            st[s]["n_meas"] += 2
            st[s]["repairs"] += sum(r[f"trim099_{sname}_s{s}_trim{it}_{t}"]["repaired"] for t in (27, 85))
            st[s][f"trim{it}"] = {str(t): v[t] for t in v}
            st[s]["idd_trim27_uA"] = r[f"trim099_{sname}_s{s}_trim{it}_27"]["idd_uA"]
            e27, e85 = (v[27] - VREF_TGT) * 1e3, (v[85] - VREF_TGT) * 1e3
            if it == 1 and (abs(e27) > 0.35 or abs(e85) > 0.35) and not st[s]["sat"]:
                gc, gp85 = [g / 1e3 for g in GAINS[corner]]
                gp27 = gp85 * 300.15 / 358.15
                dcc, dpc = np.linalg.solve(np.array([[gc, gp27], [gc, gp85]]),
                                           np.array([VREF_TGT - v[27], VREF_TGT - v[85]]))
                st[s]["const"] = int(min(255, max(0, round(st[s]["const"] + dcc))))
                st[s]["ptat"] = int(min(63, max(0, round(st[s]["ptat"] + dpc))))
                st[s]["stage"] = "newton"
            else:
                st[s]["stage"] = "verify"
        print(sname, f"trim{it} done", flush=True)
    # verify -40/105
    jobs = [(f"trim099_{sname}_s{s}_ver{t}", corner, t, st[s]["const"], st[s]["ptat"],
             mis, glob, s) for s in seeds for t in (-40, 105)]
    r = parallel(jobs, op_job, workers=4)
    for s in seeds:
        last = "trim2" if "trim2" in st[s] else "trim1"
        v = {int(t): x for t, x in st[s][last].items()}
        for t in (-40, 105):
            v[t] = r[f"trim099_{sname}_s{s}_ver{t}"]["vref"]
            st[s]["repairs"] += r[f"trim099_{sname}_s{s}_ver{t}"]["repaired"]
        st[s]["n_meas"] += 2
        st[s]["ver"] = {str(t): v[t] for t in TEMPS_MC}
    # const-code search for maxerr>1.0
    def errs(s):
        V = np.array([st[s]["ver"][str(t)] for t in TEMPS_MC])
        return (V - VREF_TGT) * 1e3, float((V.max() - V.min()) / VREF_TGT / 145 * 1e6)
    bad = [s for s in seeds if np.max(np.abs(errs(s)[0])) > 1.0 and not st[s]["sat"]]
    print(sname, "search seeds", bad, flush=True)
    if bad:
        # sign-directed search: gc<0, residual e27+e85<0 needs cc down
        def dcs(s):
            e, _ = errs(s)
            return (-3, -2, -1) if e[1] + e[2] < 0 else (1, 2, 3)
        jobs = [(f"trim099_{sname}_s{s}_srch{dc:+d}_{t}", corner, t,
                 min(255, max(0, st[s]["const"] + dc)), st[s]["ptat"], mis, glob, s)
                for s in bad for dc in dcs(s) for t in (27, 85)]
        r = parallel(jobs, op_job, workers=4)
        for s in bad:
            e, _ = errs(s)
            cands = [(0, abs(e[1]) + abs(e[2]))]
            for dc in dcs(s):
                ee = {t: (r[f"trim099_{sname}_s{s}_srch{dc:+d}_{t}"]["vref"] - VREF_TGT) * 1e3
                      for t in (27, 85)}
                cands.append((dc, abs(ee[27]) + abs(ee[85])))
                st[s]["repairs"] += sum(r[f"trim099_{sname}_s{s}_srch{dc:+d}_{t}"]["repaired"]
                                        for t in (27, 85))
            dc_best = min(cands, key=lambda x: x[1])[0]
            st[s]["search_dc"] = dc_best; st[s]["n_meas"] += 6
            if dc_best != 0:
                st[s]["const"] = min(255, max(0, st[s]["const"] + dc_best))
                for t in (27, 85):
                    st[s]["ver"][str(t)] = r[f"trim099_{sname}_s{s}_srch{dc_best:+d}_{t}"]["vref"]
                jobs2 = [(f"trim099_{sname}_s{s}_srchver{t}", corner, t, st[s]["const"],
                          st[s]["ptat"], mis, glob, s) for t in (-40, 105)]
                r2 = parallel(jobs2, op_job, workers=4)
                for t in (-40, 105):
                    st[s]["ver"][str(t)] = r2[f"trim099_{sname}_s{s}_srchver{t}"]["vref"]
                    st[s]["repairs"] += r2[f"trim099_{sname}_s{s}_srchver{t}"]["repaired"]
                st[s]["n_meas"] += 2
    rows = []
    for s in seeds:
        e, box = errs(s)
        rows.append(dict(seed=s, const=st[s]["const"], ptat=st[s]["ptat"], sat=st[s]["sat"],
            cc_raw=st[s]["cc_raw"], pc_raw=st[s]["pc_raw"], n_meas=st[s]["n_meas"],
            repairs=st[s]["repairs"], search_dc=st[s].get("search_dc"),
            untrim_err27_mV=(st[s]["untrim"]["27"] - VREF_TGT) * 1e3,
            untrim_err85_mV=(st[s]["untrim"]["85"] - VREF_TGT) * 1e3,
            err_mV={str(t): float(x) for t, x in zip(TEMPS_MC, e)},
            max_err_mV=float(np.max(np.abs(e))), box_ppmK=box,
            gate_pass=bool(np.max(np.abs(e)) <= GATE_ERR_MV and box <= GATE_BOX),
            idd_trim27_uA=st[s].get("idd_trim27_uA")))
    def tail(mu, sig, lo, hi):
        return float(stats.norm.cdf((lo - mu) / sig) + 1 - stats.norm.cdf((hi - mu) / sig))
    cc = sigma_ci([x["cc_raw"] for x in rows]); pc = sigma_ci([x["pc_raw"] for x in rows])
    summ = dict(n=len(rows), untrim27_mV=sigma_ci([x["untrim_err27_mV"] for x in rows]),
        cc_raw=cc, pc_raw=pc,
        gauss_tail_const=tail(cc["mean"], cc["sigma"], 0, 255),
        gauss_tail_ptat=tail(pc["mean"], pc["sigma"], 0, 63),
        n_sat=sum(x["sat"] for x in rows),
        gate_pass=f"{sum(x['gate_pass'] for x in rows)}/{len(rows)}",
        max_err_mV=sigma_ci([x["max_err_mV"] for x in rows]),
        box_ppmK=sigma_ci([x["box_ppmK"] for x in rows]),
        err_m40_mV=sigma_ci([x["err_mV"]["-40"] for x in rows]),
        const_range=[min(x["const"] for x in rows), max(x["const"] for x in rows)],
        ptat_range=[min(x["ptat"] for x in rows), max(x["ptat"] for x in rows)],
        total_repairs=sum(x["repairs"] for x in rows),
        n_meas_max=max(x["n_meas"] for x in rows),
        idd_trim27_uA=sigma_ci([x["idd_trim27_uA"] for x in rows if x["idd_trim27_uA"]]))
    print(sname, json.dumps(summ), flush=True)
    return dict(rows=rows, summary=summ)

if __name__ == "__main__":
    out = {}
    for sname, corner, mis, glob, seeds in SETS:
        out[sname] = run_set(sname, corner, mis, glob, seeds)
        json.dump(out, open(M / "results/trim_mc099.json", "w"), indent=1)
    print("TRIM_MC099_DONE")
