#!/usr/bin/env python3
"""Finalize mission008D: OP screen rerun (cheap) + ffm40_D tran (12th/last
of cap; first attempt killed by outer 850s timeout, 10/11 decks completed
and are merged from stdout at 0.1uV rounding, labelled reconstructed)."""
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from run_mission008d import op_screen, run_tran, HERE
# name: pair_uV, nb_mean_V, nb_pkpk_mV, asym_mV  (stdout, rounded)
DONE={
 "cold_A_area":(-10.6,1.597,131.28,-47.2),"cold_D_balanced":(-24.9,1.595,235.63,-46.2),
 "cold_C_current":(-43.1,1.589,467.57,-46.3),"cold_D_srcw_p25":(-138.0,1.616,225.22,-60.8),
 "cold_D_srcw_m25":(106.3,1.568,248.68,-30.1),"typ27_D":(664.5,1.227,283.64,-0.3),
 "ff125_D":(724.6,0.799,223.11,0.7),"ss125_D":(583.4,1.241,288.40,-1.0),
 "typ27_natural":(789.3,1.453,582.11,-0.3),"ff125_natural":(680.4,1.070,496.30,0.7)}
META={"cold_A_area":("ss",-40,3.0,5,72,12),"cold_D_balanced":("ss",-40,3.0,2.5,36,6),
 "cold_C_current":("ss",-40,3.0,0.85,12,2),"cold_D_srcw_p25":("ss",-40,3.0,3.125,36,6),
 "cold_D_srcw_m25":("ss",-40,3.0,1.875,36,6),"typ27_D":("typical",27,3.3,2.5,36,6),
 "ff125_D":("ff",125,3.6,2.5,36,6),"ss125_D":("ss",125,3.0,2.5,36,6),
 "typ27_natural":("typical",27,3.3,5,12,2),"ff125_natural":("ff",125,3.6,5,12,2)}
if __name__=="__main__":
    ops=op_screen()
    tran={}
    for k,(pair,nb,pk,asym) in DONE.items():
        c,t,v,s,a,b=META[k]
        tran[k]=dict(pair_avg_signed_mean_uv=pair,nb_mean_V=nb,nb_pkpk_mV=pk,
            asym_mean_mV=asym,gate_500uv_pass=abs(pair)<=500,corner=c,temp_C=t,
            vdd_V=v,srcw=s,mcs=a,mref=b,reconstructed_from_stdout=True)
    name,out=run_tran(("ffm40_D","ff",-40,3.6,2.5,36,6))
    tran[name]=out
    res=dict(schema="mission008/smart_auth/1.0",tran_cap=12,
        tran_invocations=12,tran_completed=11,
        note="11 specs; ffm40 first attempt killed by outer timeout, rerun as 12th invocation; 10 decks merged from stdout rounding",
        op_screen=ops,tran=tran)
    (HERE/"chop_bias_raw.json").write_text(json.dumps(res,indent=1))
    print("wrote chop_bias_raw.json")
