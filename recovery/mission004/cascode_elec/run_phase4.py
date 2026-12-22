#!/usr/bin/env python3
"""Phase4: W40 margin variant of WS_L1p5 (unit 5x8um, gen W10), tt+T125. 2 decks -> cum 78/79."""
import json, os
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"run_all.py")).read()
exec(src.split("VOUTS=")[0]); B["cap"]=2
c=("WS_L1p5_W40","wideswing",1.5,40,40,10)
V=[0.3,0.4,0.5,0.6,0.8,1.0,1.2,1.4,1.6,1.625,1.65,1.675,1.7,1.9,2.0]
res=json.load(open(f"{ROOT}/results.json"))
out={}
for nm,kw in [("tt",{}),("T125",dict(temp=125))]:
    pts=parse(run(f"cand_WS_L1p5_W40_{nm}",deck(c,vouts=V,**kw),len(V)))
    m=met(c,pts); q=pts[1.65]
    m["rout_pred_kohm"]=q["@m.xcout.m0[gm]"]/(q["@m.xcout.m0[gds]"]*q["@m.xbout.m0[gds]"])/1e3
    m["sweep_uA"]={str(v):-pts[v]["i(vout)"]*1e6 for v in sorted(pts)}
    out[nm]=m; print(nm,f"err={m['err_pct']:+.2f} Rout={m['Rout_kohm']:.0f}k VovB={m['vov_bottom_mV']:.0f} VovC={m['vov_cas_mV']:.0f} Vb={m['vb_or_top_V']:.3f} comp98={m['compliance_98pct_V']:.3f} pass={m['pass_tt']}")
wf,nf=fing(40)
res["candidates"]["WS_L1p5_W40"]=dict(topo="wideswing",L=1.5,Wunit=40,unit_fingers=f"{nf}x{wf:g}",
  Wcas_unit=40,cas_fingers=f"{nf}x{wf:g}",Wgen=10,gate_area_um2=area(c),extra_branch_uA=100,**out["tt"])
res["env"].setdefault("WS_L1p5_W40",{})["T125"]=out["T125"]
res["budget_cumulative"]["phase4"]=B["invocations"]; res["budget_cumulative"]["total"]=76+B["invocations"]
json.dump(res,open(f"{ROOT}/results.json","w"),indent=1)
print("cumulative",76+B["invocations"],"/79")
