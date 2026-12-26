#!/usr/bin/env python3
"""Mission091 trim MC bounded subset: mismatch-only tt/ss/ff
n=6/corner seeds101-106 (subset of 090 seeds101-112, same
procedure: two-temp closed-loop solve, verify -40/27/85/105,
one Newton iteration if |err27/85|>0.35mV). Purpose: const-code
centring after -10mV recentre + no trim degradation. n=6 cannot
prove yield; 090 n=12/corner + global n=20 remains yield basis."""
import sys, json, pathlib
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common091 import M, deck_op, run_jobs, TEMPS_MC, GATE_ERR_MV, GATE_BOX
SETS=[("mis_tt","tt"),("mis_ss","ss"),("mis_ff","ff")]
SEEDS=list(range(101,107))
def solve_codes(v27,v85,gc27,gp85):
    gp27=gp85*300.15/358.15
    A=np.array([[gc27,gp27],[gc27,gp85]]); b=np.array([1.216-v27,1.216-v85])
    dcc,dpc=np.linalg.solve(A,b)
    cc=int(round(128+dcc)); pc=int(round(32+dpc))
    sat=not(0<=cc<=255 and 0<=pc<=63)
    return min(255,max(0,cc)),min(63,max(0,pc)),sat
def main():
    jobs=[]
    for sname,corner in SETS:
        for s in SEEDS:
            for t in(27,85):
                jobs.append((f"mc091_{sname}_s{s}_untrim_{t}",deck_op(corner,t,mismatch=1,seed=s)))
            jobs.append((f"mc091_{sname}_s{s}_gc_27",deck_op(corner,27,const_code=144,mismatch=1,seed=s)))
            jobs.append((f"mc091_{sname}_s{s}_gp_85",deck_op(corner,85,ptat_code=48,mismatch=1,seed=s)))
    r1=run_jobs(jobs); print("phase1",len(jobs),flush=True)
    codes={}
    for sname,corner in SETS:
        for s in SEEDS:
            v={t:r1[f"mc091_{sname}_s{s}_untrim_{t}"]["v(vref)"] for t in(27,85)}
            if any(x is None for x in v.values()): codes[(sname,s)]=None; continue
            gc=(r1[f"mc091_{sname}_s{s}_gc_27"]["v(vref)"]-v[27])/16
            gp=(r1[f"mc091_{sname}_s{s}_gp_85"]["v(vref)"]-v[85])/16
            cc,pc,sat=solve_codes(v[27],v[85],gc,gp)
            codes[(sname,s)]=dict(const=cc,ptat=pc,sat=sat,gc_mV=gc*1e3,gp85_mV=gp*1e3,untrim=v,iter=1)
    for it in(1,2):
        jobs=[]
        for sname,corner in SETS:
            for s in SEEDS:
                c=codes[(sname,s)]
                if c is None or c.get("done"): continue
                for t in TEMPS_MC:
                    jobs.append((f"mc091_{sname}_s{s}_trim{it}_{t}",
                        deck_op(corner,t,const_code=c["const"],ptat_code=c["ptat"],mismatch=1,seed=s)))
        if not jobs: break
        r=run_jobs(jobs); print(f"verify{it}",len(jobs),flush=True)
        for sname,corner in SETS:
            for s in SEEDS:
                c=codes[(sname,s)]
                if c is None or c.get("done"): continue
                v={t:r[f"mc091_{sname}_s{s}_trim{it}_{t}"]["v(vref)"] for t in TEMPS_MC}
                c[f"trim{it}"]=v; c["iter"]=it
                if any(x is None for x in v.values()):
                    c["done"]=True; c["fail"]="no_op_trim"; continue
                e27,e85=(v[27]-1.216)*1e3,(v[85]-1.216)*1e3
                if it==1 and (abs(e27)>0.35 or abs(e85)>0.35) and not c["sat"]:
                    gc=c["gc_mV"]*1e-3; gp85=c["gp85_mV"]*1e-3; gp27=gp85*300.15/358.15
                    A=np.array([[gc,gp27],[gc,gp85]])
                    dcc,dpc=np.linalg.solve(A,np.array([1.216-v[27],1.216-v[85]]))
                    c["const"]=min(255,max(0,int(round(c["const"]+dcc))))
                    c["ptat"]=min(63,max(0,int(round(c["ptat"]+dpc))))
                else: c["done"]=True
    res={}
    for sname,corner in SETS:
        rows=[]
        for s in SEEDS:
            c=codes[(sname,s)]
            if c is None: rows.append(dict(seed=s,fail="no_op_untrim")); continue
            v=c.get(f"trim{c['iter']}",{})
            if any(v.get(t) is None for t in TEMPS_MC):
                rows.append(dict(seed=s,fail="no_op_trim",const=c["const"],ptat=c["ptat"])); continue
            V=np.array([v[t] for t in TEMPS_MC]); err=(V-1.216)*1e3
            rows.append(dict(seed=s,const=c["const"],ptat=c["ptat"],sat=c["sat"],iter=c["iter"],
                untrim_err27_mV=round((c["untrim"][27]-1.216)*1e3,3),
                err_mV={str(t):round(float(e),4) for t,e in zip(TEMPS_MC,err)},
                max_err_mV=float(np.max(np.abs(err))),
                box_ppmK=float((V.max()-V.min())/1.216/145*1e6)))
        ok=[x for x in rows if "max_err_mV" in x]
        npass=sum(1 for x in ok if x["max_err_mV"]<=GATE_ERR_MV and x["box_ppmK"]<=GATE_BOX)
        res[sname]=dict(corner=corner,n=len(SEEDS),seeds=[SEEDS[0],SEEDS[-1]],
            yield_gate=f"{npass}/{len(ok)}",n_no_op=len(rows)-len(ok),
            n_sat=sum(1 for x in ok if x["sat"]),
            const_code_range=[min(x["const"] for x in ok),max(x["const"] for x in ok)],
            const_code_mean=float(np.mean([x["const"] for x in ok])),
            ptat_code_range=[min(x["ptat"] for x in ok),max(x["ptat"] for x in ok)],
            untrim_err27_mean_mV=float(np.mean([x["untrim_err27_mV"] for x in ok])),
            untrim_err27_sigma_mV=float(np.std([x["untrim_err27_mV"] for x in ok],ddof=1)),
            max_err_max_mV=float(max(x["max_err_mV"] for x in ok)),
            box_max_ppmK=float(max(x["box_ppmK"] for x in ok)),per_seed=rows)
        print(sname,res[sname]["yield_gate"],"const",res[sname]["const_code_range"],
              "mean",round(res[sname]["const_code_mean"],1),"ptat",res[sname]["ptat_code_range"],
              "untrim27 mean/sig mV",round(res[sname]["untrim_err27_mean_mV"],2),
              round(res[sname]["untrim_err27_sigma_mV"],2),
              "maxerr",round(res[sname]["max_err_max_mV"],3),flush=True)
    json.dump(res,open(M/"results/mc091.json","w"),indent=1)
    print("MC091_DONE")
if __name__=="__main__": main()
