#!/usr/bin/env python3
import json, os, re, sys
H=os.path.dirname(os.path.abspath(__file__))
ok=True
def chk(name,cond):
    global ok; print(name,"PASS" if cond else "FAIL"); ok=ok and cond
chk("gds exists",os.path.getsize(f"{H}/analog170_fill.gds")>1000000)
drc=open(f"{H}/drc170fill.lyrdb").read()
chk("drc items 45",drc.count("<item>")==45)
chk("dcf1a 39",drc.count("<category>'DCF.1a'</category>")==39)
chk("no antenna", "<category>'ANT" not in drc)
lvs=open(f"{H}/lvs170fill.log").read()
chk("lvs match","Netlists match" in lvs)
a=json.load(open(f"{H}/audit170.json"))
chk("clock dummy 0",all(v==0 for v in a["dummy_metal_area_within_10um_clock_labels"].values()))
chk("die M2 residual",a["die_density"]["M2"]["rest_of_die_avg_needed_pct"]==35.4)
print("probe170","PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
