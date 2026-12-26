#!/usr/bin/env python3
"""Mission091 nominal: bg091+bg091_dac (recentred) corners x temps
mid codes; baseline bg061_donly+bg068_dac 27/85 for delta;
const extremes tt27; ff-40 Vdd sweep (090 OP-collapse retained check)."""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common091 import M, deck_op, run_jobs
jobs=[(f"nom091_{c}_{t}",deck_op(c,t)) for c in("tt","ss","ff") for t in(-40,27,85,105)]
jobs+=[(f"nom090base_{c}_{t}",deck_op(c,t,core="bg061_donly",dac="bg068_dac"))
       for c in("tt","ss","ff") for t in(27,85)]
jobs+=[(f"nom091_tt_27_c{code}",deck_op("tt",27,const_code=code)) for code in(0,255)]
jobs+=[(f"nom091_ffm40_v{v}",deck_op("ff",-40,vdd=v)) for v in(3.0,3.3,3.45,3.5,3.55,3.6)]
res=run_jobs(jobs)
out={"raw":res,"summary":{}}
for c in("tt","ss","ff"):
    V={t:res[f"nom091_{c}_{t}"]["v(vref)"] for t in(-40,27,85,105)}
    B={t:res[f"nom090base_{c}_{t}"]["v(vref)"] for t in(27,85)}
    out["summary"][c]=dict(
        vref={str(k):v for k,v in V.items()},
        offset27_mV=(V[27]-1.216)*1e3,
        recentre_delta27_mV=(V[27]-B[27])*1e3,
        recentre_delta85_mV=(V[85]-B[85])*1e3,
        slope27_85_uVK=(V[85]-V[27])/58*1e6,
        slope_base27_85_uVK=(B[85]-B[27])/58*1e6,
        idd27_uA=-res[f"nom091_{c}_27"]["i(vdd)"]*1e6,
        idd27_base_uA=-res[f"nom090base_{c}_27"]["i(vdd)"]*1e6,
        nt1={str(t):res[f"nom091_{c}_{t}"]["v(xbg.nt1)"] for t in(-40,27,85,105)},
        st27=res[f"nom091_{c}_27"]["v(xbg.st)"],
        delta_vref_nt1_27=V[27]-res[f"nom091_{c}_27"]["v(xbg.nt1)"])
    print(c, out["summary"][c])
out["const_extremes_tt27"]={str(code):res[f"nom091_tt_27_c{code}"]["v(vref)"] for code in(0,255)}
out["ffm40_vdd_sweep"]={str(v):res[f"nom091_ffm40_v{v}"]["v(vref)"] for v in(3.0,3.3,3.45,3.5,3.55,3.6)}
print("const extremes",out["const_extremes_tt27"],"ffm40",out["ffm40_vdd_sweep"])
json.dump(out,open(M/"results/nominal091.json","w"),indent=1)
print("NOMINAL091_DONE")
