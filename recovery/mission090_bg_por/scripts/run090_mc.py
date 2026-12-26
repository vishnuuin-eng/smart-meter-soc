#!/usr/bin/env python3
"""Mission090-B BG trim MC with transistor PTAT DAC.
Sets (bounded, stated):
 A mismatch-only per corner tt/ss/ff, n=12/corner seeds101-112,
   sw_stat_mismatch=1 sw_stat_global=0 (comparable to 068/089).
 B global+mismatch tt only, n=20 seeds201-220,
   sw_stat_mismatch=1 sw_stat_global=1 (foundry MC mode; corner lib
   tt so global variation not double-counted with ss/ff libs).
Procedure per seed = closed-loop two-temp trim emulation:
 1 untrimmed (const128,ptat32) at -40/27/85/105
 2 actuator gains measured per seed: const+16 @27, ptat+16 @85
 3 solve integer codes for V(27)=V(85)=1.216 (2x2, gains scaled:
   const gain ~T-indep, ptat gain ~T/T85 - nominal-verified approx),
   clamp const0..255 ptat0..63 (saturation counted)
 4 verify trimmed at -40/27/85/105; if |err27| or |err85| >0.35mV,
   one Newton correction iteration from measured residuals, re-verify
   (production closed-loop search equivalent, max 2 iterations).
Gate max|err|<=1.824mV AND box<=25ppm/K over -40..105.
ff-40 Vdd3.6 OP collapse check + tran ramp included (089 retained)."""
import sys, json, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common090 import M, deck_op, run_jobs, TEMPS_MC, GATE_ERR_MV, GATE_BOX

SETS = [("mis_tt", "tt", list(range(101, 113)), 1, 0),
        ("mis_ss", "ss", list(range(101, 113)), 1, 0),
        ("mis_ff", "ff", list(range(101, 113)), 1, 0),
        ("glob_tt", "tt", list(range(201, 221)), 1, 1)]

def solve_codes(v27, v85, gc27, gp85):
    # V(T)=V0(T)+gc*(cc-128)+gp(T)*(pc-32); gp27=gp85*300.15/358.15
    gp27 = gp85 * 300.15 / 358.15
    A = np.array([[gc27, gp27], [gc27, gp85]])
    b = np.array([1.216 - v27, 1.216 - v85])
    try:
        dcc, dpc = np.linalg.solve(A, b)
    except np.linalg.LinAlgError:
        return 128, 32, True
    cc = int(round(128 + dcc)); pc = int(round(32 + dpc))
    sat = not (0 <= cc <= 255 and 0 <= pc <= 63)
    return min(255, max(0, cc)), min(63, max(0, pc)), sat

def main():
    res = {}
    # phase 1+2: untrimmed + gain probes
    jobs = []
    for sname, corner, seeds, mis, glob in SETS:
        for s in seeds:
            for t in (27, 85):
                jobs.append((f"mc_{sname}_s{s}_untrim_{t}",
                             deck_op(corner, t, mismatch=mis, glob=glob, seed=s)))
            jobs.append((f"mc_{sname}_s{s}_gc_27",
                         deck_op(corner, 27, const_code=144, mismatch=mis, glob=glob, seed=s)))
            jobs.append((f"mc_{sname}_s{s}_gp_85",
                         deck_op(corner, 85, ptat_code=48, mismatch=mis, glob=glob, seed=s)))
    r1 = run_jobs(jobs)
    print("phase1 decks", len(jobs), flush=True)
    codes = {}
    for sname, corner, seeds, mis, glob in SETS:
        for s in seeds:
            v = {t: r1[f"mc_{sname}_s{s}_untrim_{t}"]["v(vref)"] for t in (27, 85)}
            if any(x is None for x in v.values()):
                codes[(sname, s)] = None; continue
            gc = (r1[f"mc_{sname}_s{s}_gc_27"]["v(vref)"] - v[27]) / 16
            gp = (r1[f"mc_{sname}_s{s}_gp_85"]["v(vref)"] - v[85]) / 16
            cc, pc, sat = solve_codes(v[27], v[85], gc, gp)
            codes[(sname, s)] = dict(const=cc, ptat=pc, sat=sat, gc_mV=gc * 1e3,
                                     gp85_mV=gp * 1e3, untrim=v, iter=1)
    # phase 3 verify, phase 4 correction if needed
    for it in (1, 2):
        jobs = []
        for sname, corner, seeds, mis, glob in SETS:
            for s in seeds:
                c = codes[(sname, s)]
                if c is None or c.get("done"): continue
                for t in TEMPS_MC:
                    jobs.append((f"mc_{sname}_s{s}_trim{it}_{t}",
                                 deck_op(corner, t, const_code=c["const"], ptat_code=c["ptat"],
                                         mismatch=mis, glob=glob, seed=s)))
        if not jobs: break
        r = run_jobs(jobs)
        print(f"verify iter{it} decks", len(jobs), flush=True)
        for sname, corner, seeds, mis, glob in SETS:
            for s in seeds:
                c = codes[(sname, s)]
                if c is None or c.get("done"): continue
                v = {t: r[f"mc_{sname}_s{s}_trim{it}_{t}"]["v(vref)"] for t in TEMPS_MC}
                c[f"trim{it}"] = v; c["iter"] = it
                if any(x is None for x in v.values()):
                    c["done"] = True; c["fail"] = "no_op_trim"; continue
                e27, e85 = (v[27] - 1.216) * 1e3, (v[85] - 1.216) * 1e3
                if it == 1 and (abs(e27) > 0.35 or abs(e85) > 0.35) and not c["sat"]:
                    # Newton correction using per-seed gains
                    gc = c["gc_mV"] * 1e-3; gp85 = c["gp85_mV"] * 1e-3
                    gp27 = gp85 * 300.15 / 358.15
                    A = np.array([[gc, gp27], [gc, gp85]])
                    dcc, dpc = np.linalg.solve(A, np.array([1.216 - v[27], 1.216 - v[85]]))
                    c["const"] = min(255, max(0, int(round(c["const"] + dcc))))
                    c["ptat"] = min(63, max(0, int(round(c["ptat"] + dpc))))
                else:
                    c["done"] = True
    # ff-40 collapse check
    jobs = [(f"ffm40_v{v}", deck_op("ff", -40, vdd=v)) for v in (3.3, 3.45, 3.5, 3.55, 3.6)]
    jobs += [(f"pvt_{c}_{t}_v{v}", deck_op(c, t, vdd=v))
             for c in ("tt", "ss") for t in (-40, 105) for v in (3.0, 3.6)]
    rp = run_jobs(jobs)
    res["ffm40_collapse"] = {k: v["v(vref)"] for k, v in rp.items()}
    # summarise
    for sname, corner, seeds, mis, glob in SETS:
        rows = []
        for s in seeds:
            c = codes[(sname, s)]
            if c is None:
                rows.append(dict(seed=s, fail="no_op_untrim")); continue
            v = c.get(f"trim{c['iter']}", {})
            if any(v.get(t) is None for t in TEMPS_MC):
                rows.append(dict(seed=s, fail="no_op_trim", const=c["const"], ptat=c["ptat"])); continue
            V = np.array([v[t] for t in TEMPS_MC]); err = (V - 1.216) * 1e3
            rows.append(dict(seed=s, const=c["const"], ptat=c["ptat"], sat=c["sat"],
                             iter=c["iter"], gc_mV=round(c["gc_mV"], 4),
                             gp85_mV=round(c["gp85_mV"], 4),
                             slope_lsb_uVK=round(abs(c["gp85_mV"]) * 1e3 / 358.15, 3),
                             untrim_err_mV={str(t): round((c["untrim"][t] - 1.216) * 1e3, 3) for t in (27, 85)},
                             err_mV={str(t): round(float(e), 4) for t, e in zip(TEMPS_MC, err)},
                             max_err_mV=float(np.max(np.abs(err))),
                             box_ppmK=float((V.max() - V.min()) / 1.216 / 145 * 1e6)))
        ok = [x for x in rows if "max_err_mV" in x]
        npass = sum(1 for x in ok if x["max_err_mV"] <= GATE_ERR_MV and x["box_ppmK"] <= GATE_BOX)
        def st(key):
            a = np.array([x[key] for x in ok]); return dict(mean=float(a.mean()), sigma=float(a.std(ddof=1)), min=float(a.min()), max=float(a.max()))
        res[sname] = dict(corner=corner, n=len(seeds), seeds=[seeds[0], seeds[-1]],
                          mismatch=mis, glob=glob, n_ok=len(ok), n_no_op=len(rows) - len(ok),
                          yield_gate=f"{npass}/{len(ok)}",
                          n_sat=sum(1 for x in ok if x["sat"]),
                          n_iter2=sum(1 for x in ok if x["iter"] == 2),
                          max_err_mV=st("max_err_mV") if ok else None,
                          box_ppmK=st("box_ppmK") if ok else None,
                          slope_lsb_uVK=st("slope_lsb_uVK") if ok else None,
                          const_code_range=[min(x["const"] for x in ok), max(x["const"] for x in ok)] if ok else None,
                          ptat_code_range=[min(x["ptat"] for x in ok), max(x["ptat"] for x in ok)] if ok else None,
                          per_seed=rows)
        print(sname, res[sname]["yield_gate"], "no_op", res[sname]["n_no_op"],
              "sat", res[sname]["n_sat"], "iter2", res[sname]["n_iter2"],
              "maxerr max", round(res[sname]["max_err_mV"]["max"], 3) if ok else None,
              "slopeLSB mean/sig", round(res[sname]["slope_lsb_uVK"]["mean"], 3),
              round(res[sname]["slope_lsb_uVK"]["sigma"], 3), flush=True)
    print("ffm40", res["ffm40_collapse"])
    json.dump(res, open(M / "results/mc090.json", "w"), indent=1)
    print("MC090_DONE")

if __name__ == "__main__":
    main()
