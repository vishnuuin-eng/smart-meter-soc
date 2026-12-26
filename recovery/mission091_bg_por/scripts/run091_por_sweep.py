#!/usr/bin/env python3
"""Mission091 POR comparator DC trip/hysteresis sweep (diagnostic).
nt1 forced to nominal OP value per corner/temp (nominal091.json),
vref swept 0->1.35V and 1.35->0, por_out trip at 1.65V.
Also stuck-state check: vref=0.12 nt1=0.11 ff-40, and normal
delta margin. Comparator mismatch MC owed (not run)."""
import sys, json, pathlib, subprocess, concurrent.futures
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common091 import M, NG, LIB, hdr, BGINC
def deck(corner,temp,nt1,up):
    rng="0 1.35 0.005" if up else "1.35 0 -0.005"
    return (hdr(LIB[corner],temp)+BGINC+
        f"Vdd vdd 0 3.3\nVnt1 nt1 0 {nt1}\nVref vref 0 0\n"
        f"Xpor vdd 0 vref nt1 por_out por091_cmp\n"
        f".dc Vref {rng}\n"
        f".control\nrun\nwrdata {{CSV}} v(vref) v(por_out) i(vdd) v(xpor.db)\n.endc\n.end\n")
def run_one(job):
    name,d=job; csv=M/f"raw/{name}.csv"
    (M/f"decks/{name}.spice").write_text(d.replace("{CSV}",str(csv)))
    if not csv.exists():
        r=subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],capture_output=True,text=True,timeout=600)
        (M/f"logs/{name}.log").write_text(r.stdout+r.stderr)
    return name,csv.exists()
if __name__=="__main__":
    import numpy as np
    nom=json.load(open(M/"results/nominal091.json"))["summary"]
    cases=[("tt",27),("ss",-40),("ff",-40),("ss",105),("ff",105)]
    jobs=[]
    for c,t in cases:
        nt1=nom[c]["nt1"][str(t)]
        for up in(1,0):
            jobs.append((f"porsweep_{c}{t}_{'up' if up else 'dn'}",deck(c,t,nt1,up)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        dict(ex.map(run_one,jobs))
    res={}
    for c,t in cases:
        nt1=nom[c]["nt1"][str(t)]; trips={}
        for up in(1,0):
            d=np.loadtxt(M/f"raw/porsweep_{c}{t}_{'up' if up else 'dn'}.csv")
            vref,por,idd,db=d[:,1],d[:,3],d[:,5],d[:,7]
            if up:
                idx=np.where(por>1.65)[0]; trip=float(vref[idx[0]]) if len(idx) else None
            else:
                idx=np.where(por<1.65)[0]; trip=float(vref[idx[0]]) if len(idx) else None
            trips["up" if up else "dn"]=trip
            trips["idd_at_vref1.216_uA"]=float(-idd[np.argmin(abs(vref-1.216))]*1e6)
        res[f"{c}{t}"]=dict(nt1=nt1,trip_up_V=trips["up"],trip_dn_V=trips["dn"],
            hysteresis_mV=(None if trips["up"] is None or trips["dn"] is None
                           else (trips["up"]-trips["dn"])*1e3),
            delta_trip_up_mV=(None if trips["up"] is None else (trips["up"]-nt1)*1e3),
            idd_uA=trips["idd_at_vref1.216_uA"])
        print(f"{c}{t}",res[f"{c}{t}"])
    json.dump(res,open(M/"results/por_sweep091.json","w"),indent=1)
    print("PORSweep091_DONE")
