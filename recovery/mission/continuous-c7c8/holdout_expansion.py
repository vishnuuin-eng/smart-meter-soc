#!/usr/bin/env python3
"""C7 offline holdout expansion. NO ngspice, NO new live budget.
Replays transcribed ngspice rows from AEIC tests/test_mission_day2_model_defects.py
(calib A/B/C typical; holdout F1/F2/F4/F5 x tt/ss/ff) through the Day2 corrected
model, plus fence/abstention and monotonicity sweeps, plus LUT holdout recompute
from existing cp008 holdout.json. Writes holdout_results.json beside this file.
Caveat: F* gm_mcasc in source CFG is scaled W^0.37 from C (fixed I), not OP-extracted.
"""
import json, math, pathlib, statistics, sys
HERE = pathlib.Path(__file__).resolve().parent
AEIC = pathlib.Path.home()/"workspace/analog-ai-research/ai-analog-engineer-research"
sys.path.insert(0, str(AEIC/"prototypes"))
import mission_day2_model as M  # noqa: E402

CFG = {  # Wfold, gm_ncasc uS, gm_mcasc uS, Wmcasc, {corner:(pm_deg, fu_mhz)} ngspice
 "A":(50,155,136.4,120,{"typical":(33.37,23.92),"ss":(34.64,23.84),"ff":(33.31,24.81)}),
 "B":(200,146,128.8,120,{"typical":(29.14,23.32),"ss":(30.72,23.25),"ff":(29.35,24.17)}),
 "C":(110,145,152.7,190,{"typical":(32.39,23.74),"ss":(33.62,23.52),"ff":(32.47,24.63)}),
 "F1":(110,145,129.0,120,{"typical":(29.35,25.46),"ss":(33.22,25.08),"ff":(28.35,26.12)}),
 "F2":(110,145,129.0,120,{"typical":(31.66,25.04),"ss":(33.43,24.86),"ff":(29.36,25.93)}),
 "F4":(110,145,140.3,150,{"typical":(32.42,24.34),"ss":(33.74,24.12),"ff":(30.30,25.25)}),
 "F5":(110,145,129.0,120,{"typical":(31.00,24.97),"ss":(30.53,24.07),"ff":(29.11,25.95)}),
}
HEAD = {"A":(173,63,326),"B":(174,64,326),"C":(158,58,310),"F1":(120,46,271),
        "F2":(174,64,326),"F4":(195,72,345),"F5":(519,366,672)}  # typ,ss,ff na-nd1 mV
CALIB, HOLD = ("A","B","C"), ("F1","F2","F4","F5")

def stats(errs):
    return {"n":len(errs),"mae":round(statistics.mean(abs(e) for e in errs),3),
            "bias":round(statistics.mean(errs),3),"max_abs":round(max(abs(e) for e in errs),3),
            "rms":round(math.sqrt(statistics.mean(e*e for e in errs)),3)}

rows, pm_err = [], {}
for name,(wf,gnc,gmc,wmc,corners) in CFG.items():
    for corner,(pm_act,fu) in corners.items():
        pm,gb = M.corrected_pm_deg(fu,gnc,wf,gmc,wmc,corner)
        e = pm-pm_act; rows.append({"cand":name,"corner":corner,"split":"calib" if name in CALIB and corner=="typical" else "holdout",
            "pm_pred":round(pm,2),"pm_ngspice":pm_act,"err_deg":round(e,2),
            "within_guardband_2deg":abs(e)<=gb,"pred_minus_gb_ge_28":pm-gb>=28.0,"ngspice_ge_28":pm_act>=28.0})
        pm_err.setdefault(name,[]).append(e); pm_err.setdefault(corner,[]).append(e)
        pm_err.setdefault("holdout" if rows[-1]["split"]=="holdout" else "calib",[]).append(e)

# False-accept / false-reject of (pred-guardband>=28) vs ngspice>=28 on all 21 rows
fa=[r for r in rows if r["pred_minus_gb_ge_28"] and not r["ngspice_ge_28"]]
fr=[r for r in rows if not r["pred_minus_gb_ge_28"] and r["ngspice_ge_28"]]

head_rows, head_err = [], []
for name,(typ,ss,ff) in HEAD.items():
    for corner,act in (("ss",ss),("ff",ff)):
        est,unc = M.corner_headroom_mv(typ,corner); head_err.append(est-act)
        head_rows.append({"cand":name,"corner":corner,"split":"calib" if name in CALIB else "holdout",
                          "est_mv":est,"ngspice_mv":act,"err_mv":round(est-act,1),"within_unc_50mv":abs(est-act)<=unc})

# Monotonicity / sensitivity sweeps (model-only, labelled estimated)
sweep_wmc=[{"w_mcasc_um":w,"mirror_cap_pf":round(M.mirror_node_cap_pf(w),3),
            "pm_deg":round(M.corrected_pm_deg(25.0,145,110,129.0*(w/120)**0.37,w)[0],2)}
           for w in (40,80,120,150,190,250,400)]
sweep_wfold=[{"w_fold_um":w,"nd_cap_pf":round(M.nd_node_cap_pf(w),3),
              "pm_deg":round(M.corrected_pm_deg(25.0,145,w,129.0,120)[0],2)}
             for w in (20,50,110,200,400,600)]

# Fence/abstention grid: every out-of-fence input must abstain, in-fence must not
fence=[]
for w in (10,39,40,120,400,401):
    try: M.mirror_node_cap_pf(w); fence.append({"input":f"Wmcasc={w}","abstained":False})
    except M.ModelAbstention: fence.append({"input":f"Wmcasc={w}","abstained":True})
for c in ("typical","ss","ff","fs","sf","typical_T125"):
    try: M.corrected_pm_deg(25,145,110,129,120,c); fence.append({"input":f"corner={c}","abstained":False})
    except M.ModelAbstention: fence.append({"input":f"corner={c}","abstained":True})

# LUT holdout recompute from existing file (no characterization rerun)
lut=None
hp = HERE.parents[1]/"cp008-integration/lut/data/holdout.json"
if hp.exists():
    d=json.loads(hp.read_text()); recs=d if isinstance(d,list) else d.get("records",d.get("holdout",[]))
    lut={"file":str(hp),"n_records":len(recs),"by_group":{}}
    def pct(vals):
        vals=sorted(abs(v) for v in vals)
        return {"n":len(vals),"p50":round(vals[len(vals)//2],3),
                "p95":round(vals[min(len(vals)-1,int(0.95*len(vals)))],3),"max":round(vals[-1],3)}
    for qty in ("id_a","gm_id_per_v","gds_id_per_v","cgg_per_w_f_um"):
        lut[qty+"_err_pct"]=pct([r["err_pct"][qty] for r in recs])
        for gk in ("device","corner","saturation"):
            for gv in sorted({str(r[gk]) for r in recs}):
                lut["by_group"][f"{qty}|{gk}={gv}"]=pct(
                    [r["err_pct"][qty] for r in recs if str(r[gk])==gv])

out={"schema":"aeic-gf180-mission/c7-holdout-expansion/1.0","live_evals_used":0,
 "source":"AEIC tests/test_mission_day2_model_defects.py CFG/HEAD (transcribed ngspice); F* gm_mcasc scaled W^0.37, not OP-extracted",
 "pm_rows":rows,"pm_stats":{k:stats(v) for k,v in pm_err.items()},
 "pm_guardband_coverage":f"{sum(r['within_guardband_2deg'] for r in rows)}/{len(rows)}",
 "false_accept_pred_minus_gb":fa,"false_reject_pred_minus_gb":fr,
 "headroom_rows":head_rows,"headroom_stats_all":stats(head_err),
 "headroom_coverage_50mv":f"{sum(r['within_unc_50mv'] for r in head_rows)}/{len(head_rows)}",
 "sweep_wmcasc_model_only":sweep_wmc,"sweep_wfold_model_only":sweep_wfold,
 "fence_grid":fence,"lut_holdout_recompute":lut}
(HERE/"holdout_results.json").write_text(json.dumps(out,indent=1)+"\n")
print(json.dumps({k:out[k] for k in ("pm_stats","pm_guardband_coverage","headroom_stats_all",
      "headroom_coverage_50mv","lut_holdout_recompute")},indent=1))
print("false_accept",fa,"false_reject",[(r["cand"],r["corner"]) for r in fr])
