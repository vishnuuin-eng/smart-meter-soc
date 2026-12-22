#!/usr/bin/env python3
"""Phase2: WS topology fix (bottom gates=top), rerun WS cands only; env/MC finalists.
Deck accounting cumulative: run1 crashed 6 + run_all 31 = 37 before this script.
This script cap: 42 more -> total <=79 (<80)."""
import json, statistics as st, os
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"run_all.py")).read()
exec(src.split("VOUTS=")[0])  # definitions only: run/deck/met/CANDS/area/fing/parse
B["cap"]=42
VOUTS=[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0,1.1,1.2,1.4,1.55,1.6,1.625,1.64,1.65,1.66,1.675,1.7,1.75,1.9,2.0,2.5,3.3]
res=json.load(open(f"{ROOT}/results.json"))
cands=res["candidates"]
for c in CANDS:
    if c[1]!="wideswing": continue
    pts=parse(run(f"cand_{c[0]}_tt",deck(c,vouts=VOUTS),len(VOUTS)))
    m=met(c,pts); m["sweep_uA"]={str(v):-pts[v]["i(vout)"]*1e6 for v in sorted(pts)}
    wf,nf=fing(c[3]); wcf,ncf=fing(c[4])
    cands[c[0]]=dict(topo=c[1],L=c[2],Wunit=c[3],unit_fingers=f"{nf}x{wf:g}",Wcas_unit=c[4],
        cas_fingers=f"{ncf}x{wcf:g}",Wgen=c[5],gate_area_um2=area(c),extra_branch_uA=100,**m)
    print(c[0],f"err={m['err_pct']:+.2f}% Rout={m['Rout_kohm'] or -1:.0f}k pred={m.get('rout_pred_kohm',0):.0f}k VovB={m['vov_bottom_mV']:.0f} VovC={m.get('vov_cas_mV',0):.0f} Vb={m['vb_or_top_V']:.3f} midr={m['v_mid_ref_V']:.3f} mido={m['v_mid_out_V']:.3f} comp98={m['compliance_98pct_V']:.3f} compSat={m['compliance_sat_est_V']:.3f} area={area(c):.0f} pass={m['pass_tt']}")
json.dump(res,open(f"{ROOT}/results.json","w"),indent=1)
print("phase2 decks so far",B["invocations"],"cumulative",37+B["invocations"])
