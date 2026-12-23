#!/usr/bin/env python3
"""AUTONOMY-015 child B phase2b addendum. Written after phase1/2 results
(12/24 used), before any phase2b sim. Same cap 24 total, same decks/extraction
(run015.py). Measured so far [TRANSISTOR_SIM]: core2x nominal tt27 -474.45
PASS, ff125 -697.61 FAIL, ss125 -179.68, ssm40 -66.78, ffm40 -10.98;
core15 ff125 -512.76 FAIL / ffm40 +139.22; core2x_in7 ff125 -547.62 FAIL /
ffm40 +25.52. No MC yet (no all-corner nominal pass).
Phase2b variants at ff125+ffm40 only (4 sims):
 core125    area x1.25 same device list. ESTIMATE (log-area interp of
            measured core15/core2x shifts) ff125 ~-423, ffm40 ~+201.
 core15_in7 area x1.5 + input m13->7. ESTIMATE (additivity of measured
            core15 D and in7 counter-shift +150.0 ff125 / +36.5 ffm40)
            ff125 ~-363, ffm40 ~+176.
If a variant passes both, complete its remaining 3 nominal corners; if both
pass, complete only the one with smaller max|D| on ff125/ffm40 (budget).
Paired MC seeds101-105 ONLY if completed variant passes all 5 nominal,
at its worst-|D| corner (5 sims). Worst-case total 12+4+3+5=24/24."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run015 as R
R.VARIANTS.update({"core125":(1.25,13),"core15_in7":(1.5,7)})

def main():
    for v in ("core125","core15_in7"):
        for c in ("ff125","ffm40"):
            R.chop_run(f"{v}_{c}_nom",c,v,False,None,"candidate_nominal")
        nv=R.nominal(v); print(v,{c:nv[c]["D_pair_mean_uv"] for c in nv},flush=True)
    passing=[v for v in ("core125","core15_in7")
             if len(R.nominal(v))>=2 and all(abs(R.nominal(v)[c]["D_pair_mean_uv"])<=500
                                             for c in ("ff125","ffm40"))]
    print("passing ff125+ffm40:",passing,flush=True)
    if not passing:
        print("no MC (pre-registered)"); print("ledger",len(R.ledger()),"/",R.CAP); return
    v=min(passing,key=lambda v:max(abs(R.nominal(v)[c]["D_pair_mean_uv"]) for c in ("ff125","ffm40")))
    print("completing",v,flush=True)
    for c in R.CORNERS5:
        if c not in R.nominal(v):
            R.chop_run(f"{v}_{c}_nom",c,v,False,None,"candidate_nominal")
    nv=R.nominal(v)
    print(v,"all-corner",{c:nv[c]["D_pair_mean_uv"] for c in R.CORNERS5},flush=True)
    if len(nv)==5 and all(abs(nv[c]["D_pair_mean_uv"])<=500 for c in R.CORNERS5):
        worst=max(R.CORNERS5,key=lambda c:abs(nv[c]["D_pair_mean_uv"]))
        print(f"MC {v} worst {worst} D={nv[worst]['D_pair_mean_uv']}",flush=True)
        for s in range(101,106):
            R.chop_run(f"pair_{v}_s{s}_{worst}",worst,v,True,s,"paired_mc")
    else:
        print("nominal all-corner FAIL -> no MC (pre-registered)")
    print("ledger",len(R.ledger()),"/",R.CAP)

if __name__=="__main__":
    main()
