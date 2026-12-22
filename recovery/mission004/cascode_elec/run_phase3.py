#!/usr/bin/env python3
"""Phase3: PVT env finalists + Rref/Igen sens + mismatch MC. Cumulative deck cap 79
(37 pre-phase2 + 5 phase2 = 42 before this script; cap here 37)."""
import json, statistics as st, os, sys
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"run_all.py")).read()
exec(src.split("VOUTS=")[0])
B["cap"]=34  # 3 decks spent in crashed first phase3 attempt (ss/ff/T-40 logs reused below)
res=json.load(open(f"{ROOT}/results.json")); cands=res["candidates"]
# fix rout_pred: @m gm/gds are m/par totals -> no /Nfingers (recompute from tt logs, no decks)
for c in CANDS:
    if not c[4]: continue
    pts=parse(open(f"{ROOT}/data/cand_{c[0]}_tt.log").read()); q=pts[1.65]
    cands[c[0]]["rout_pred_kohm"]=q["@m.xcout.m0[gm]"]/(q["@m.xcout.m0[gds]"]*q["@m.xbout.m0[gds]"])/1e3
    cands[c[0]]["rout_pred_note"]="gm_c/(gds_c*gds_b) totals, excl gmb -> lower bound vs secant"
by={c[0]:c for c in CANDS}
ENV_V=[0.3,0.4,0.5,0.6,0.8,1.0,1.2,1.4,1.6,1.625,1.65,1.675,1.7,1.9,2.0]
env=res.get("env",{})
plan=[("WS_L1p5",[("ss",dict(corner="ss")),("ff",dict(corner="ff")),("T-40",dict(temp=-40)),
                   ("T85",dict(temp=85)),("T125",dict(temp=125)),("Vdd3.0",dict(vdd=3.0)),("Vdd3.6",dict(vdd=3.6))]),
      ("C_L1",[("ss",dict(corner="ss")),("ff",dict(corner="ff")),("T-40",dict(temp=-40)),
                ("T125",dict(temp=125)),("Vdd3.0",dict(vdd=3.0))])]
for nm,conds in plan:
    c=by[nm]; env.setdefault(nm,{})
    for cn,kw in conds:
        if nm=="WS_L1p5" and cn in ("ss","ff","T-40") and os.path.exists(f"{ROOT}/data/env_{nm}_{cn}.log"):
            pts=parse(open(f"{ROOT}/data/env_{nm}_{cn}.log").read())  # reuse crashed-attempt decks
        else:
            pts=parse(run(f"env_{nm}_{cn}",deck(c,vouts=ENV_V,**kw),len(ENV_V)))
        m=met(c,pts); env[nm][cn]=m
        print("env",nm,cn,f"err={m['err_pct']:+.2f} Rout={m['Rout_kohm'] or -1:.0f}k VovB={m['vov_bottom_mV']:.0f} VovC={m.get('vov_cas_mV',0):.0f} comp98={m['compliance_98pct_V']} pass={m['pass_tt']}")
# Rref supply (WS_L1p5): R sized 100uA@3.3 into top node; 1 deck Vdd3.0
c=by["WS_L1p5"]; pts=parse(open(f"{ROOT}/data/cand_WS_L1p5_tt.log").read()); vtop=pts[1.65]["v(top)"]
rref=(3.3-vtop)/100e-6; env["WS_L1p5"]["Rref_ohm"]=rref
pts=parse(run("env_WS_L1p5_Vdd3.0_Rref",deck(c,vdd=3.0,vouts=(1.4,1.65,1.9),rref=rref),3))
m=met(c,pts); env["WS_L1p5"]["Vdd3.0_Rref"]=m
print(f"Rref={rref:.0f}ohm Vdd3.0 Iout={m['iout_uA']:.1f}uA err_vs400={m['err_pct']:+.2f}% (Iref moves, ratio preserved if err~tt)")
# Igen sensitivity -25% (Vb low = worst compliance/Rout)
pts=parse(run("sens_WS_L1p5_Igen75",deck(c,vouts=ENV_V,igen=75e-6),len(ENV_V)))
m=met(c,pts); env["WS_L1p5"]["Igen75u"]=m
print(f"Igen75 Vb={m['vb_or_top_V']:.3f} err={m['err_pct']:+.2f} Rout={m['Rout_kohm']:.0f}k comp98={m['compliance_98pct_V']}")
res["env"]=env
if "--mc" in sys.argv:
    mc=res.get("mismatch",{})
    for nm,n in [("WS_L1p5",12),("WS_L1",8)]:
        c=by[nm]; samp=[]
        for i in range(n):
            pts=parse(run(f"mc_{nm}_{i:02d}",deck(c,mismatch=True),1))
            samp.append(-pts[1.65]["i(vout)"]*1e6)
        mu,sd=st.mean(samp),st.stdev(samp)
        mc[nm]=dict(n=n,samples_uA=samp,mean_uA=mu,sigma_uA=sd,sigma_pct=sd/400*100,
                    min_uA=min(samp),max_uA=max(samp),mean_err_pct=(mu/400-1)*100,
                    frac_within_2pct=sum(392<=x<=408 for x in samp)/n)
        print("MC",nm,mc[nm])
    res["mismatch"]=mc
    res["selected"]=dict(primary="WS_L1p5",runner_compact="WS_L1",cascode_comparator="C_L1")
res["budget_cumulative"]=dict(pre_phase2=37,phase2=5,phase3_crashed=3,phase3=B["invocations"],
                              total=45+B["invocations"],cap=79,op_points_phase3=B["op_points"],log_phase3=B["log"])
json.dump(res,open(f"{ROOT}/results.json","w"),indent=1)
print("phase3 decks",B["invocations"],"cumulative",45+B["invocations"],"/79")
