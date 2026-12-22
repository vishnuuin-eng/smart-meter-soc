#!/usr/bin/env python3
"""Mission004 Phase C: electrical cascode 1:4 NMOS mirror, GF180MCU nfet_03v3.
Reuse mission003/mirror_elec PDK/models/deck style. Iref=100uA, Iout target 400uA
@Vout=1.65V. Targets: |err|<=2%, Rout>=500kohm, Vov(bottom & cascode)<=300mV,
compliance = lowest Vout with Iout>=98% of Iout@1.65 (interp; also err<=2% point).
Topologies: simple / standard cascode (diode stack ref) / wide-swing (low-V cascode,
Vb from real generator branch: diode device W=unit/4 carrying 100uA -> Vb~Vth+2Vov,
extra 100uA branch counted). Unit sizing from mission003 LUT, Vov_tt~220mV so
Vov@125C stays <=300mV. Output = 4 units everywhere. Budget cap 79 decks."""
import subprocess, re, json, os, math, statistics as st
ROOT=os.path.dirname(os.path.abspath(__file__)); NG=os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
PDK=os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
B={"cap":79,"invocations":0,"op_points":0,"log":[]}
def run(name,deck,n):
    assert B["invocations"]<B["cap"],"BUDGET CAP"
    open(f"{ROOT}/decks/{name}.spice","w").write(deck)
    p=subprocess.run([NG,"-b",f"{ROOT}/decks/{name}.spice"],capture_output=True,text=True,timeout=300)
    B["invocations"]+=1; B["op_points"]+=n; B["log"].append({"name":name,"op_points":n,"rc":p.returncode})
    open(f"{ROOT}/data/{name}.log","w").write(p.stdout+p.stderr); return p.stdout
def fing(w): nf=max(1,math.ceil(w/10-1e-9)); return w/nf,nf
def dev(name,d,g,s,w,L):
    wf,nf=fing(w); return f"X{name} {d} {g} {s} 0 nfet_03v3 w={wf}u l={L}u m={nf} par={nf}"
def parse(out):
    pts,cur={},None
    for line in out.splitlines():
        m=re.match(r"PT ([\d.eE+-]+)",line.strip())
        if m: cur=float(m.group(1)); pts[cur]={}; continue
        m=re.match(r"([\w@.\[\]()]+) = ([-\d.eE+]+)",line.strip())
        if m and cur is not None: pts[cur][m.group(1)]=float(m.group(2))
    return pts
# cand: name, topo, L, Wunit(bottom), Wcas_unit (None=simple), Wgen (WS only)
CANDS=[
 ("S_L1","simple",1.0,24,None,None),("S_L2","simple",2.0,50,None,None),("S_L4","simple",4.0,110,None,None),
 ("C_L0p5","cascode",0.5,12,12,None),("C_L1","cascode",1.0,24,24,None),
 ("C_L1p5","cascode",1.5,36,36,None),("C_L2","cascode",2.0,50,50,None),
 ("WS_L0p5","wideswing",0.5,12,12,3),("WS_L1","wideswing",1.0,24,24,6),
 ("WS_L1p5","wideswing",1.5,36,36,9),("WS_L2","wideswing",2.0,50,50,12.5),
 ("WS_L1_cas2x","wideswing",1.0,24,48,8),
]
def deck(c,corner="typical",temp=None,vdd=3.3,vouts=(1.65,),mismatch=False,rref=None,igen=100e-6):
    name,topo,L,Wu,Wc,Wg=c
    s=["cascode1to4",f".include {PDK}/design.ngspice",".options numdgt=10 abstol=1e-13"]
    if mismatch: s.append(".param sw_stat_mismatch=1")  # global off (design.ngspice default)
    s+=[f".lib {PDK}/sm141064.ngspice {corner}"]
    if temp is not None: s.append(f".options temp={temp}")
    s+=[f"Vdd vdd 0 {vdd}"]
    refnode="ref" if topo=="simple" else "top"
    s+=[f"Rref vdd {refnode} {rref}" if rref else f"Iref vdd {refnode} 0.0001"]
    if topo=="simple":
        s+=[dev("bref","ref","ref",0,Wu,L),dev("bout","out","ref",0,4*Wu,L)]
        pr="v(ref) v(out)"
    elif topo=="cascode":  # diode stack: cas gate=top, bottom gate=midr
        s+=[dev("cref","top","top","midr",Wc,L),dev("bref","midr","midr",0,Wu,L),
            dev("cout","out","top","mido",4*Wc,L),dev("bout","mido","midr",0,4*Wu,L)]
        pr="v(top) v(midr) v(mido)"
    else:  # wide-swing: Vb generator diode Wgen @ igen; bottom ref diode
        # WS: bottom gates = ref top node (Vgs_b=Vtop~Vth+Vov), cas gates=Vb~Vth+2Vov
        s+=[f"Igen vdd vb {igen}",dev("gen","vb","vb",0,Wg,L),
            dev("cref","top","vb","midr",Wc,L),dev("bref","midr","top",0,Wu,L),
            dev("cout","out","vb","mido",4*Wc,L),dev("bout","mido","top",0,4*Wu,L)]
        pr="v(vb) v(top) v(midr) v(mido)"
    s+=[f"Vout out 0 {vouts[0]}",".control"]
    extra="@m.xcout.m0[vth] @m.xcout.m0[gm] @m.xcout.m0[gds]" if Wc else "@m.xbout.m0[gds] @m.xbout.m0[gm]"
    for v in vouts:
        s+=[f"alter Vout = {v}","op",f"echo PT {v}",
            f"print {pr} i(vout) i(vdd) @m.xbref.m0[vth] @m.xbref.m0[vdsat] @m.xbout.m0[gm] @m.xbout.m0[gds] @m.xbout.m0[id] {extra}"]
    return "\n".join(s+[".endc",".end"])+"\n"
def met(c,pts):
    name,topo,L,Wu,Wc,Wg=c; q=pts[1.65]; i=-q["i(vout)"]
    vgs_b=q["v(ref)"] if topo=="simple" else (q["v(midr)"] if topo=="cascode" else q["v(top)"])
    d=dict(iout_uA=i*1e6,err_pct=(i/400e-6-1)*100,vgs_bottom_V=vgs_b,
           vth_bottom_V=q["@m.xbref.m0[vth]"],vov_bottom_mV=(vgs_b-q["@m.xbref.m0[vth]"])*1e3,
           vdsat_bottom_mV=q["@m.xbref.m0[vdsat]"]*1e3,
           gm_id_bottom=q["@m.xbout.m0[gm]"]/q["@m.xbout.m0[id]"])
    if Wc:
        vgc=(q["v(top)"] if topo=="cascode" else q["v(vb)"])-q["v(mido)"]
        d.update(vb_or_top_V=q["v(top)"] if topo=="cascode" else q["v(vb)"],
                 v_mid_ref_V=q["v(midr)"],v_mid_out_V=q["v(mido)"],
                 vov_cas_mV=(vgc-q["@m.xcout.m0[vth]"])*1e3,vth_cas_V=q["@m.xcout.m0[vth]"],
                 rout_pred_kohm=(q["@m.xcout.m0[gm]"]/(q["@m.xcout.m0[gds]"]*q["@m.xbout.m0[gds]"]))/fing(4*Wc)[1]/1e3,  # per-finger gm/gds -> /Nout_fingers
                 compliance_sat_est_V=q["v(mido)"]+(vgc-q["@m.xcout.m0[vth]"]))
    d["vov_max_mV"]=max(d["vov_bottom_mV"],d.get("vov_cas_mV",0))
    for dv in (0.01,0.025,0.05,0.10,0.25):
        a,b=round(1.65-dv,3),round(1.65+dv,3)
        if a in pts and b in pts:
            di=(-pts[b]["i(vout)"])-(-pts[a]["i(vout)"])
            d[f"Rout_deriv_{int(dv*1000)}mV_kohm"]=2*dv/di/1e3 if di>0 else None
    d["Rout_kohm"]=d.get("Rout_deriv_250mV_kohm") or d.get("Rout_deriv_100mV_kohm") or d.get("Rout_deriv_25mV_kohm")
    # compliance interp
    vs=sorted(pts); i165=i
    for thr,key in [(0.98*i165,"compliance_98pct_V"),(392e-6,"compliance_err2pct_V")]:
        comp=None
        if -pts[vs[0]]["i(vout)"]>=thr: comp=vs[0]  # below sweep range, upper bound
        for k in range(len(vs)-1):
            a,b=-pts[vs[k]]["i(vout)"],-pts[vs[k+1]]["i(vout)"]
            if a<thr<=b: comp=vs[k]+(thr-a)/(b-a)*(vs[k+1]-vs[k]); break
        d[key]=comp
    d["pass_tt"]=bool(abs(d["err_pct"])<=2 and (d["Rout_kohm"] or 0)>=500 and d["vov_max_mV"]<=300)
    return d
def area(c):
    name,topo,L,Wu,Wc,Wg=c
    a=5*Wu*L + (5*Wc*L if Wc else 0) + (Wg*L if Wg else 0)
    return a
VOUTS=[0.1,0.2,0.3,0.4,0.5,0.6,0.7,0.8,0.9,1.0,1.1,1.2,1.4,1.55,1.6,1.9,1.625,1.64,1.65,1.66,1.675,1.7,1.75,2.0,2.5,3.3]
res={}
for c in CANDS:
    pts=parse(run(f"cand_{c[0]}_tt",deck(c,vouts=VOUTS),len(VOUTS)))
    m=met(c,pts); m["sweep_uA"]={str(v):-pts[v]["i(vout)"]*1e6 for v in sorted(pts)}
    wf,nf=fing(c[3]); wcf,ncf=fing(c[4]) if c[4] else (None,None)
    res[c[0]]=dict(topo=c[1],L=c[2],Wunit=c[3],unit_fingers=f"{nf}x{wf:g}",Wcas_unit=c[4],
                   cas_fingers=(f"{ncf}x{wcf:g}" if c[4] else None),Wgen=c[5],
                   gate_area_um2=area(c),extra_branch_uA=100 if c[1]=="wideswing" else 0,**m)
    print(c[0],f"err={m['err_pct']:+.2f}% Rout={m['Rout_kohm'] or -1:.0f}k VovB={m['vov_bottom_mV']:.0f} VovC={m.get('vov_cas_mV',0):.0f} comp98={m['compliance_98pct_V']} area={area(c):.0f} pass={m['pass_tt']}")
# ---- select: smallest-area passing wide-swing (compliance) + smallest-area passing std cascode
def pick(topo):
    p=[c for c in CANDS if c[1]==topo and res[c[0]]["pass_tt"]]
    return min(p,key=area) if p else None
sel_ws,sel_c=pick("wideswing"),pick("cascode")
print("selected WS",sel_ws,"C",sel_c)
# ---- PVT env on both selected (sweep subset incl compliance region + deriv points)
ENV_V=[0.3,0.4,0.5,0.6,0.8,1.0,1.2,1.4,1.6,1.625,1.65,1.675,1.7,1.9,2.0]
env={}
for c in [x for x in (sel_ws,sel_c) if x]:
    env[c[0]]={}
    conds=[("ss",dict(corner="ss")),("ff",dict(corner="ff")),
           ("T-40",dict(temp=-40)),("T85",dict(temp=85)),("T125",dict(temp=125)),
           ("Vdd3.0",dict(vdd=3.0)),("Vdd3.6",dict(vdd=3.6))]
    for nm,kw in conds:
        pts=parse(run(f"env_{c[0]}_{nm}",deck(c,vouts=ENV_V,**kw),len(ENV_V)))
        m=met(c,pts); env[c[0]][nm]=m
        print("env",c[0],nm,f"err={m['err_pct']:+.2f} Rout={m['Rout_kohm'] or -1:.0f}k VovMax={m['vov_max_mV']:.0f} comp98={m['compliance_98pct_V']}")
# Rref supply sensitivity for WS selected: R sized for 100uA@3.3 into its ref node (from tt v(top))
rref=None
if sel_ws:
    vtop=res[sel_ws[0]]["vb_or_top_V"] if False else None
    # v(top) not stored for WS (vb stored); use sweep deck log value via tt res v_mid? -> recompute from data log parse
    pts=parse(open(f"{ROOT}/data/cand_{sel_ws[0]}_tt.log").read()); vtop=pts[1.65]["v(top)"]
    rref=(3.3-vtop)/100e-6; env[sel_ws[0]]["Rref_ohm"]=rref
    for vdd in (3.0,3.6):
        pts=parse(run(f"env_{sel_ws[0]}_Vdd{vdd}_Rref",deck(sel_ws,vdd=vdd,vouts=(1.4,1.65,1.9),rref=rref),3))
        m=met(sel_ws,pts); env[sel_ws[0]][f"Vdd{vdd}_Rref"]=m
        print("env Rref",vdd,f"Iout={m['iout_uA']:.1f} err_vs400={m['err_pct']:+.2f} (Iref moves with Vdd)")
    # Vb-generator current sensitivity +-25%
    for ig in (75e-6,125e-6):
        pts=parse(run(f"sens_{sel_ws[0]}_Igen{int(ig*1e6)}",deck(sel_ws,vouts=ENV_V,igen=ig),len(ENV_V)))
        m=met(sel_ws,pts); env[sel_ws[0]][f"Igen{int(ig*1e6)}u"]=m
        print("sens Igen",ig,f"Vb={m['vb_or_top_V']:.3f} err={m['err_pct']:+.2f} Rout={m['Rout_kohm'] or -1:.0f}k comp98={m['compliance_98pct_V']}")
# ---- mismatch MC: WS selected n=20, cascode selected n=12 (unseeded agauss, sw_stat_mismatch=1)
mc={}
for c,n in [(sel_ws,20),(sel_c,12)]:
    if not c: continue
    samp=[]
    for i in range(n):
        pts=parse(run(f"mc_{c[0]}_{i:02d}",deck(c,mismatch=True),1))
        samp.append(-pts[1.65]["i(vout)"]*1e6)
    mu,sd=st.mean(samp),st.stdev(samp)
    mc[c[0]]=dict(n=n,samples_uA=samp,mean_uA=mu,sigma_uA=sd,sigma_pct=sd/400*100,
                  min_uA=min(samp),max_uA=max(samp),
                  mean_err_pct=(mu/400-1)*100,
                  frac_within_2pct=sum(392<=x<=408 for x in samp)/n)
    print("MC",c[0],mc[c[0]])
json.dump(dict(budget=B,targets=dict(iref_uA=100,iout_uA=400,vout_V=1.65,err_pct=2,Rout_kohm=500,vov_mV=300),
               candidates=res,selected=dict(wideswing=sel_ws[0] if sel_ws else None,cascode=sel_c[0] if sel_c else None),
               env=env,mismatch=mc),open(f"{ROOT}/results.json","w"),indent=1)
print("BUDGET",B["invocations"],"/",B["cap"],"OP",B["op_points"])
