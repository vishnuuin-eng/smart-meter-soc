#!/usr/bin/env python3
"""Diagnostic: alternative trim actuators on MC per-seed data (post-hoc, same decks).
ptat = as-run single PTAT trim at 27C; const = constant voltage shift trim at 27C;
two_point = offset+slope fitted at -40/105 (2-temp trim bound, not single trim)."""
import json, pathlib
import numpy as np
M = pathlib.Path(__file__).parent.parent
r = json.load(open(M/'results/results067.json')); TEMPS=[-40,0,27,60,85,105]
out={}
for key, v in r['mc'].items():
    rows=v['per_seed']; out[key]={}
    for mode in ('ptat','const','two_point_-40_105'):
        npass=0; errs=[]; boxes=[]
        for s in rows:
            k=s['trim_k_uV_K']*1e-6
            V=np.array([1.216+s['err_mV'][str(t)]*1e-3+k*(t+273.15) for t in TEMPS])
            TK=np.array(TEMPS)+273.15
            if mode=='ptat': Vt=V-k*TK
            elif mode=='const': Vt=V-(s['v27']-1.216)
            else:
                b=(V[-1]-V[0])/(378.15-233.15); a=V[0]-b*233.15-1.216; Vt=V-a-b*TK
            me=float(np.max(np.abs(Vt-1.216))*1e3); box=float((Vt.max()-Vt.min())/1.216/145*1e6)
            errs.append(me); boxes.append(box); npass+=bool(me<=1.824 and box<=25)
        out[key][mode]=dict(yield_gate=f"{npass}/{len(rows)}",
            max_err_mean_mV=float(np.mean(errs)), box_mean_ppmK=float(np.mean(boxes)))
json.dump(out, open(M/'results/trim_analysis.json','w'), indent=1)
for k,v in out.items(): print(k, {m:(x['yield_gate'],round(x['max_err_mean_mV'],3),round(x['box_mean_ppmK'],2)) for m,x in v.items()})
