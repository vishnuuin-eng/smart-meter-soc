#!/usr/bin/env python3
"""Phase2 within remaining budget (91/120 spent in run_all incl probes).
Robust candidate: env failures in run1 (Rout@-40C, Vov@125C) -> L=2, Vov_t~0.22.
Knowledge holdout v2: choose L from lambda(L) table for Rout>=500k at actual Iout."""
import subprocess, re, json, os, math, statistics as st
ROOT=os.path.dirname(os.path.abspath(__file__)); NG=os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
PDK=os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
B={"start":91,"cap":120,"invocations":91,"op_points":417,"log":[]}
def run(name,deck,n):
    assert B["invocations"]<B["cap"]
    open(f"{ROOT}/decks/{name}.spice","w").write(deck)
    p=subprocess.run([NG,"-b",f"{ROOT}/decks/{name}.spice"],capture_output=True,text=True,timeout=300)
    B["invocations"]+=1; B["op_points"]+=n; B["log"].append({"name":name,"op_points":n,"rc":p.returncode})
    open(f"{ROOT}/data/{name}.log","w").write(p.stdout+p.stderr); return p.stdout
def fingers(w): nf=max(1,math.ceil(w/10)); return w/nf,nf
def parse(out):
    pts,cur={},None
    for line in out.splitlines():
        m=re.match(r"PT ([\d.eE+-]+)",line.strip())
        if m: cur=float(m.group(1)); pts[cur]={}; continue
        m=re.match(r"([\w@.\[\]()]+) = ([-\d.eE+]+)",line.strip())
        if m and cur is not None: pts[cur][m.group(1)]=float(m.group(2))
    return pts
def deck(wref,wout,L,iref=100e-6,corner="typical",temp=None,vdd=3.3,vouts=(1.65,),mismatch=False,rref=None):
    wfr,nfr=fingers(wref); wfo,nfo=fingers(wout)
    s=["mirror2",f".include {PDK}/design.ngspice"]
    if mismatch: s.append(".param sw_stat_mismatch=1")
    s+=[f".lib {PDK}/sm141064.ngspice {corner}"]
    if temp is not None: s.append(f".options temp={temp}")
    s+=[f"Vdd vdd 0 {vdd}", f"Rref vdd ref {rref}" if rref else f"Iref vdd ref {iref}",
        f"Xref ref ref 0 0 nfet_03v3 w={wfr}u l={L}u m={nfr} par={nfr}",
        f"Xout out ref 0 0 nfet_03v3 w={wfo}u l={L}u m={nfo} par={nfo}",
        f"Vout out 0 {vouts[0]}",".control"]
    for v in vouts:
        s+=[f"alter Vout = {v}","op",f"echo PT {v}",
            "print v(ref) i(vout) i(vdd) @m.xref.m0[vth] @m.xref.m0[vdsat] @m.xout.m0[gds] @m.xout.m0[gm] @m.xout.m0[id]"]
    return "\n".join(s+[".endc",".end"])+"\n"
def met(pts,ratio=1,iref=100e-6):
    q=pts[1.65]; i=-q["i(vout)"]
    d=dict(iout_uA=i*1e6,err_pct=(i/(ratio*iref)-1)*100,vgs=q["v(ref)"],vth=q["@m.xref.m0[vth]"],
           vov_mV=(q["v(ref)"]-q["@m.xref.m0[vth]"])*1e3,vdsat_mV=q["@m.xref.m0[vdsat]"]*1e3,
           gm_id=q["@m.xout.m0[gm]"]/q["@m.xout.m0[id]"],Rout_gds_kohm=1/q["@m.xout.m0[gds]"]/1e3)
    if 1.6 in pts and 1.7 in pts: d["Rout_deriv50m_kohm"]=0.1/((-pts[1.7]["i(vout)"])-(-pts[1.6]["i(vout)"]))/1e3
    return d
VOUTS=[0.1,0.2,0.3,0.4,0.6,0.9,1.2,1.55,1.6,1.625,1.64,1.65,1.66,1.675,1.7,1.75,2.0,2.5,3.0,3.3]
res={}
# robust candidates: L2 W50 (NF5x10), L1.5 W36.5 (NF4)
for name,L,W in [("R_L2_W50",2.0,50.0),("R_L1p5_W36p5",1.5,36.5)]:
    pts=parse(run(f"cand_{name}_tt_sweep",deck(W,W,L,vouts=VOUTS),len(VOUTS)))
    m=met(pts); i165=-pts[1.65]["i(vout)"]; comp=None; vs=sorted(pts)
    for i in range(len(vs)-1):
        a,b=-pts[vs[i]]["i(vout)"],-pts[vs[i+1]]["i(vout)"]
        if a<0.98*i165<=b: comp=vs[i]+(0.98*i165-a)/(b-a)*(vs[i+1]-vs[i]); break
    m["compliance_98pct_V"]=comp; m["sweep_uA"]={str(v):-pts[v]["i(vout)"]*1e6 for v in vs}
    m["Rout_deriv_kohm"]={str(d):2*d/((-pts[round(1.65+d,3)]["i(vout)"])-(-pts[round(1.65-d,3)]["i(vout)"]))/1e3 for d in (0.01,0.025,0.05,0.10)}
    res[name]=dict(L=L,Wtot=W,Wf=fingers(W)[0],NF=fingers(W)[1],**m); print(name,m)
# env for R_L2 only (budget)
env={}
for corner in ["ss","ff"]:
    env[corner]=met(parse(run(f"env_R_L2_{corner}",deck(50,50,2.0,corner=corner,vouts=(1.6,1.65,1.7)),3)))
for T in [-40,85,125]:
    env[f"T{T}"]=met(parse(run(f"env_R_L2_T{T}",deck(50,50,2.0,temp=T,vouts=(1.6,1.65,1.7)),3)))
rref=(3.3-res["R_L2_W50"]["vgs"])/100e-6
for vdd in [3.0,3.6]:
    pts=parse(run(f"env_R_L2_Vdd{vdd}_Rref",deck(50,50,2.0,vdd=vdd,rref=f"{rref:.1f}"),1))
    env[f"Vdd{vdd}_Rref{rref/1e3:.2f}k"]=dict(iout_uA=-pts[1.65]["i(vout)"]*1e6,iref_uA=-pts[1.65]["i(vdd)"]*1e6,
        ratio_err_pct=((-pts[1.65]["i(vout)"])/(-pts[1.65]["i(vdd)"])-1)*100,vgs=pts[1.65]["v(ref)"])
print("ENV",json.dumps(env,indent=1))
# mismatch MC n=12 for robust chosen (sigma only, small-n caveat; run1 n=30 at L1 preserved)
mc=[]
for i in range(12):
    pts=parse(run(f"mc_R_L2_{i:02d}",deck(50,50,2.0,mismatch=True),1)); mc.append(-pts[1.65]["i(vout)"]*1e6)
mc_stats=dict(n=len(mc),mean_uA=st.mean(mc),sigma_uA=st.stdev(mc),sigma_pct=st.stdev(mc)/st.mean(mc)*100,min_uA=min(mc),max_uA=max(mc))
print("MC_R_L2",mc_stats,mc)
# knowledge holdout v2: L from lambda table; Wref from LUT Wreq(Vov~0.22) interp of sizing_pareto
# H1 L2 W25/25 ; H2 L6 Wref~165 (interp L6 .2/.25: check csv in report) Wout330 ; H3 L8 Wref228 Wout912
hold={}
for name,iref,ratio,L,wref in [("H1_50u_1to1",50e-6,1,2.0,25.0),("H2_100u_1to2",100e-6,2,6.0,165.0),("H3_100u_1to4",100e-6,4,8.0,228.0)]:
    pts=parse(run(f"hold_{name}_knowledge_v2",deck(wref,wref*ratio,L,iref=iref,vouts=(1.6,1.65,1.7)),3))
    m=met(pts,ratio,iref); m.update(L=L,wref=wref,wout=wref*ratio,NFref=fingers(wref)[1],NFout=fingers(wref*ratio)[1])
    m["pass_err_vov"]=abs(m["err_pct"])<=2.5 and m["vov_mV"]<=300; m["pass_rout500k"]=m["Rout_gds_kohm"]>=500
    hold[name]=m; print(name,m)
json.dump(dict(budget=B,candidates=res,env_R_L2=env,mismatch_R_L2=dict(samples_uA=mc,stats=mc_stats),holdout_knowledge_v2=hold),
          open(f"{ROOT}/data/results_phase2.json","w"),indent=1)
print("BUDGET total",B["invocations"],"/120 OP",B["op_points"])
