#!/usr/bin/env python3
"""Mission112: dynamic mean-shift re-measure on Mission111 curvature stack
(bg111_r2s15, sin14mir15chop, standk6.405/standw14.705) + trim-target freeze.
Shift = dynamic chain vout mean (DEM+servo-chop+SC-notch+chop2 buffer,
x1 and x2 chosen) minus static frozen-phase OP vref, same codes/corner/temp.
Nominal trimmed codes per corner from Mission111 curv3 r2s15 rows.
Modes: anchor | dyn | freeze
GF180 3.3V schematic only, layout gated, NO push, production HOLD, <=105C.
"""
import sys, json, pathlib, concurrent.futures
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import run104 as R
import run111 as B

M = R.M
B.VARIANT = "bg111_r2s15"; B.STANDK = 6.405229194823418; B.STANDW = 14.705143678584497
CODES = {"tt": (112, 25), "ss": (106, 41), "ff": (118, 14)}  # 111 curv3 r2s15
TEMPS = [-40, 27, 85, 105]
NCYC = 24

def core(sfx, cc, pc, ph, sch):
    cp, cvs = R.dac(cc, f"s{sfx}", 8); tp, tvs = R.dac(pc, f"t{sfx}", 6)
    return (f"Xbg{sfx} vdd 0 vref{sfx} ibp{sfx} ibn{sfx} icp1{sfx} icn2{sfx} {ph} {sch} {B.VARIANT}\n"
      f"Cnt1{sfx} xbg{sfx}.nt1 0 20p\nCnt2{sfx} xbg{sfx}.nt2 0 20p\n" + R.loads(sfx) +
      f"Rref{sfx} vref{sfx} 0 100meg\n"
      f"Xdac{sfx} vdd 0 vref{sfx} {cp} bg109_dac_attstandwl3 standw={B.STANDW}u outw=6u rzlen=33u cgplen=160u\n{cvs}"
      f"Xptat{sfx} vdd 0 vref{sfx} xbg{sfx}.pg xbg{sfx}.vbc {tp} bg109_ptat_att3stand2 standk={B.STANDK}\n{tvs}"
      + R.nodeset(sfx, f"vref{sfx}"))

def dyn_job(spec):
    name, corner, temp, ncore = spec
    cc, pc = CODES[corner]
    clocks = R.dem_phases() + R.pulse("sch", "sch", R.T/4, R.T/2) + R.pulseb("schb", "schb", R.T/4, R.T/2)
    body = core("A", cc, pc, "ph1 ph2 ph3", "sch schb") + "CvrefA vrefA 0 0.001p\n"
    nodes = ["vrefA"]
    if ncore == 2:
        body += core("B", cc, pc, "ph2 ph3 ph1", "schb sch") + "CvrefB vrefB 0 0.001p\n"
        nodes.append("vrefB")
    body += R.sc_notch([(f"vref{s}", s) for s in ("A", "B")[:ncore]])
    body += R.chop2_buffer_chain(cq_p=10, post_wn=1, post_wp=2)
    nodes += ["vnotch", "vbuf", "vout"]
    wr = " ".join(f"v({n})" for n in nodes) + " i(vdd)"
    deck = (f"m112_{name}\n" + B.head(B.LIB[corner], temp) + B.inc() +
            f"Vdd vdd 0 3.3\n{clocks}{body}"
            f".control\nop\nprint v(vrefA) i(vdd)\ntran 100n {NCYC*R.T:.6g} 0 100n\n"
            f"wrdata {M}/raw/{name}.csv {wr}\n.endc\n.end\n")
    out = B.run_deck(name, deck, timeout=1800, rawfile=M/f"raw/{name}.csv")
    vals = R.prints(out); csv = M/f"raw/{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:
        return name, dict(fail=out[-400:])
    a = np.loadtxt(csv); t = a[:, 0]; m = t > (NCYC-12)*R.T
    r = dict(corner=corner, temp=temp, ncore=ncore, cc=cc, pc=pc,
             vrefA_op_frozenclk=vals.get("v(vrefa)"),
             idd_tran_uA=float(-np.mean(a[m, 1+2*len(nodes)])*1e6))
    for i, node in enumerate(nodes):
        x = a[m, 1+2*i]
        r[node+"_mean"] = float(np.mean(x))
        r[node+"_pp_uV"] = float((np.max(x)-np.min(x))*1e6)
    # hold-window mean (post-notch share settled), as 104/109
    ph = (t[m] % R.T)*1e6; hold = (ph < 8) | (ph > 12)
    xh = a[m, 1+2*nodes.index("vout")][hold]
    r["vout_hold_mean"] = float(np.mean(xh))
    r["vout_hold_pp_uV"] = float((np.max(xh)-np.min(xh))*1e6)
    return name, r

def static_job(spec):
    name, corner, temp = spec
    cc, pc = CODES[corner]
    return B.op_job((name, corner, temp, cc, pc, 0, 0, None))

def parallel(jobs, fn, workers=4):
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(fn, jobs))

def anchor():
    # reproduce 111 nominal OP (mid codes) tt27/ss105/ff-40 exact
    jobs = [(f"anc112_nom_{c}{t}", c, t, 128, 32, 0, 0, None)
            for c, t in (("tt", 27), ("ss", 105), ("ff", -40))]
    r = parallel(jobs, B.op_job)
    exp = {"anc112_nom_tt27": 1.202827, "anc112_nom_ss105": 1.210569, "anc112_nom_ff-40": 1.201392}
    for k, v in exp.items():
        print(k, r[k]["vref"], "exp", v, "diff_uV", (r[k]["vref"]-v)*1e6, flush=True)
    json.dump(r, open(M/"results/anchor112.json", "w"), indent=1)
    return r

def dyn():
    sjobs = [(f"stat112_{c}{t}", c, t) for c in CODES for t in TEMPS]
    sr = parallel(sjobs, static_job)
    djobs = [(f"dyn112_x{n}_{c}{t}", c, t, n) for n in (1, 2) for c in CODES for t in TEMPS]
    dr = parallel(djobs, dyn_job)
    out = {}
    for n in (1, 2):
        for c in CODES:
            for t in TEMPS:
                k = f"dyn112_x{n}_{c}{t}"; d = dr[k]; s = sr[f"stat112_{c}{t}"]
                if "fail" in d:
                    out[k] = d; print(k, "FAIL", d["fail"][-200:], flush=True); continue
                d["vref_static"] = s["vref"]; d["idd_static_uA"] = s["idd_uA"]
                d["shift_mV"] = (d["vout_mean"]-s["vref"])*1e3
                d["shift_hold_mV"] = (d["vout_hold_mean"]-s["vref"])*1e3
                out[k] = d
                print(k, f"static={s['vref']:.6f} vout={d['vout_mean']:.6f} "
                      f"shift={d['shift_mV']:+.3f}mV hold={d['shift_hold_mV']:+.3f} "
                      f"pp={d['vout_pp_uV']:.0f}uV idd={d['idd_tran_uA']:.0f}uA", flush=True)
    json.dump(out, open(M/"results/dyn112.json", "w"), indent=1)
    return out

def freeze():
    """Apply measured x2 shift(corner,temp) to 111 trim MC128 static errs;
    search static-target offset delta (mV, added to err) maximising gate
    pass, then minimising worst |err|. Gate unchanged 1.824mV/25ppmK."""
    dynr = json.load(open(M/"results/dyn112.json"))
    shift = {(d["corner"], d["temp"]): d["shift_mV"] for d in dynr.values()
             if d.get("ncore") == 2 and "shift_mV" in d}
    mc = json.load(open(M/"results/trim_mc111_input.json"))
    sets = {"glob_tt": "tt", "mis_ss": "ss", "mis_ff": "ff"}
    def evaluate(delta):
        rows = []
        for sname, corner in sets.items():
            for row in mc[sname]["rows"]:
                e = {t: row["err_mV"][str(t)] + shift[(corner, t)] + delta for t in TEMPS}
                V = np.array([1.216 + e[t]/1e3 for t in TEMPS])
                box = float((V.max()-V.min())/1.216/145*1e6)
                rows.append(dict(set=sname, seed=row["seed"], err_mV=e,
                                 max_err_mV=float(max(abs(x) for x in e.values())),
                                 box_ppmK=box,
                                 gate_pass=bool(max(abs(x) for x in e.values()) <= 1.824 and box <= 25)))
        return rows
    best = None
    for delta in np.arange(-1.2, 0.2001, 0.005):
        rows = evaluate(float(delta))
        npass = sum(r["gate_pass"] for r in rows)
        worst = max(r["max_err_mV"] for r in rows)
        key = (npass, -worst)
        if best is None or key > best[0]:
            best = (key, float(delta), rows)
    # also report delta=0 (target 1.2164 as-is) and pure shift compensation
    sh = np.array(list(shift.values()))
    res = dict(shift_x2_mV={f"{c}{t}": shift[(c, t)] for c in CODES for t in TEMPS},
               shift_mean_mV=float(sh.mean()), shift_min_mV=float(sh.min()),
               shift_max_mV=float(sh.max()), shift_sd_mV=float(sh.std(ddof=1)))
    for label, delta in (("as_is_delta0", 0.0), ("mean_comp", -float(sh.mean())),
                         ("optimal", best[1])):
        rows = evaluate(delta)
        res[label] = dict(delta_mV=delta, static_target_V=1.2164+delta/1e3,
                          gate_pass=f"{sum(r['gate_pass'] for r in rows)}/128",
                          worst_max_err_mV=max(r["max_err_mV"] for r in rows),
                          fails=[(r["set"], r["seed"], round(r["max_err_mV"], 3))
                                 for r in rows if not r["gate_pass"]],
                          per_set={s: f"{sum(r['gate_pass'] for r in rows if r['set']==s)}/"
                                      f"{sum(1 for r in rows if r['set']==s)}" for s in sets})
        print(label, res[label], flush=True)
    res["optimal_rows"] = best[2]
    json.dump(res, open(M/"results/freeze112.json", "w"), indent=1)
    return res

if __name__ == "__main__":
    R.buf104_src()
    mode = sys.argv[1] if len(sys.argv) > 1 else "anchor"
    if mode == "anchor": anchor()
    elif mode == "dyn": dyn()
    elif mode == "freeze": freeze()
    elif mode == "trim":
        # rerun full 128 trim MC at frozen static target 1.21555V
        # (delta -0.85mV: centres dynamic err mean ~0, see freeze)
        B.VREF_TGT = 1.21555
        gains = json.load(open(M/"results/anchor111.json"))["gains"]
        B.trim_mc(gains)
        (M/"results/trim_mc111.json").rename(M/"results/trim_mc112_frozen.json")
        print("TRIM112_FROZEN_DONE target", B.VREF_TGT)
    print("MISSION112_DONE", mode)
