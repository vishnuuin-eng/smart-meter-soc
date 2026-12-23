#!/usr/bin/env python3
"""AUTONOMY-015 child B phase2c addendum. Written after phase2b (19/24),
before phase2c sims. core15_in7 completed nominal: tt27 -158.66, ff125
-338.48, ffm40 +114.10 PASS but ss125 -2298.36 / ssm40 -961.05 FAIL
(input m13->7 counter-shift falsified at ss/low-Vdd; fold plateau collapse).
core125 passed ff125 -424.40 / ffm40 +207.78 but was not completed (budget
rule picked core15_in7). Remaining budget 5: complete core125 tt27/ss125/
ssm40 nominal (3 sims, total 22/24). ESTIMATE by base->core2x interpolation:
tt ~-320, ss125 ~-183, ssm40 ~-79, all PASS. If all-corner nominal PASS,
paired MC is NOT run here: n=5 needs 5 sims, only 2 remain under cap;
MC deferred to next bounded task at worst-|D| corner. 2 reserve unspent."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run015 as R
R.VARIANTS.update({"core125":(1.25,13),"core15_in7":(1.5,7)})
for c in ("tt27","ss125","ssm40"):
    R.chop_run(f"core125_{c}_nom",c,"core125",False,None,"candidate_nominal")
nv=R.nominal("core125")
print("core125 all-corner",{c:nv[c]["D_pair_mean_uv"] for c in R.CORNERS5})
print("all PASS:",all(abs(nv[c]["D_pair_mean_uv"])<=500 for c in R.CORNERS5))
print("ledger",len(R.ledger()),"/",R.CAP)
