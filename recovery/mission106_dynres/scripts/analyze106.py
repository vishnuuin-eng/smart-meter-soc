#!/usr/bin/env python3
"""Mission106 analysis: measured dynamic residual -> x4 SNDR verdict.
Group flicker spectra [M] (quiet-clone difference), retention var factors
[M] from delvto offset injection (dynamic tran chain vs frozen static):
 DEM mirror mp: 3*dyn^2/sum(dest static^2); servo sin/sfd: (dyn/static)^2;
 static groups (spc/snc/mirp/nbiasn/mc-static/DAC/PTAT/residual): 1.
Cascode mc dynamic extra [E]: measured dyn transfer x equiv dv sigma
(sigma from mp group, WL ratio sqrt2). Buffer eff 6.13-8.82uV [E] Mission104
retained; folding bound PSD(fdem)*sqrt500 [E] Mission105 psd x4, optional.
x4 = x1/2 (independent cores; Mission105 static ratio 0.4997 [M]).
Budget frozen Mission103. No spec relaxed."""
import json,math,pathlib
import numpy as np
M=pathlib.Path(__file__).resolve().parent.parent
res=json.load(open(M/"results/results106.json"))
tr,op,noise=res["tran"],res["op"],res["noise"]
VREF=1.216;SIG=0.020/math.sqrt(2);OTHER=0.41342515673820707;FOLD=0.5076
BUF=dict(lo=6.126589208608287,hi=8.823978600634812)
PSD25K_X4=dict(tt27=0.1439,ss105=0.1539)  # Mission105 [M]
def spec(name):
    a=np.loadtxt(M/f"raw/{name}.csv");return a[:,0],a[:,1]**2
def integ(f,psd,lo=0.1,hi=500):
    m=(f>=lo)&(f<=hi);return float(np.sqrt(max(np.trapz(psd[m],f[m]),0))*1e6)
def sndr(bg_uV):
    bg_in=SIG*(bg_uV*1e-6/VREF)*1e6
    tot=np.sqrt(FOLD**2+OTHER**2+bg_in**2)
    return float(20*np.log10(SIG*1e6/tot))
def dyn_uV(dev,corner,prefix="dv"):
    return (tr[f"tran_{prefix}_{dev}_{corner}"]["vout_hold_mean"]
            -tr[f"tran_base_{corner}"]["vout_hold_mean"])*1e6
def stat_uV(dev,corner,phase="ph1",prefix="dv"):
    return (op[f"op_{prefix}_{dev}_{corner}_{phase}"]["vref"]
            -op[f"op_base_{corner}_{phase}"]["vref"])*1e6
out={}
for corner in("tt27","ss105"):
    f,Sbase=spec(f"bg_x1_base_{corner}")
    groups={}
    for g in("mp","mc","sin","sfd","snc","spc","mirp","nbiasn"):
        _,Soff=spec(f"bg_x1_{g}off_{corner}");groups[g]=Sbase-Soff
    for g,k in(("dac","dacoff"),("ptat","ptatoff")):
        _,Soff=spec(f"bg_x1_{k}_{corner}");groups[g]=Sbase-Soff
    _,Sfloor=spec(f"bg_x1_mosoff_{corner}")
    Sresid=Sbase-sum(groups.values())
    # retention factors [M]
    h=[stat_uV("mp1",corner,ph) for ph in("ph1","ph2","ph3")]
    # ss105 dv=2mV dynamic ratios are nonlinear (sin -0.177, sfd -0.600);
    # dv=0.5mV ratios (sin -0.280, sfd -0.238) approach ideal -1/3 sample-sign
    # average. Conservative factor = max(dv0.5 measured, 1/9 ideal) at ss105;
    # tt27 dv2 verified linear (sin1m mirror, mc dv05) and exceeds 1/9.
    if corner=="ss105":
        dyn_mp=dyn_uV("mp1",corner,prefix="dv05")*4
        r_sin=dyn_uV("sin1",corner,prefix="dv05")/stat_uV("sin1",corner,prefix="dv05")
        r_sfd=dyn_uV("sfd1",corner,prefix="dv05")/stat_uV("sfd1",corner,prefix="dv05")
        f_sin=max(r_sin**2,1/9);f_sfd=max(r_sfd**2,1/9)
    else:
        dyn_mp=dyn_uV("mp1",corner)
        r_sin=dyn_uV("sin1",corner)/stat_uV("sin1",corner)
        r_sfd=dyn_uV("sfd1",corner)/stat_uV("sfd1",corner)
        f_sin=r_sin**2;f_sfd=r_sfd**2
    f_mp=3*dyn_mp**2/sum(x*x for x in h)
    factors=dict(mp=f_mp,sin=f_sin,sfd=f_sfd,mc=1.0,snc=1.0,spc=1.0,
                 mirp=1.0,nbiasn=1.0,dac=1.0,ptat=1.0)
    Seff=Sresid+sum(factors[g]*groups[g] for g in groups)
    eff_x1=integ(f,Seff);static_x1=integ(f,Sbase)
    # cascode dynamic extra [E]: equiv dv sigma from mp group
    mp_uV=integ(f,groups["mp"])
    sig_dv_mp_mV=2.0*mp_uV/math.sqrt(sum(x*x for x in h))  # per 2mV dv
    sig_dv_mc_mV=sig_dv_mp_mV*math.sqrt(2)  # L3 vs L6, var ~1/WL
    if corner=="ss105" and "tran_dv_mc2_ss105" in tr:
        mc_dyn=[dyn_uV(d,corner) for d in("mc1","mc2","mc3")]
    else:
        mc_dyn=[dyn_uV("mc1",corner)]*3
    mc_extra_x1=float(np.sqrt(sum((d/2.0*sig_dv_mc_mV)**2 for d in mc_dyn)))
    eff_x1_tot=float(np.hypot(eff_x1,mc_extra_x1))
    x4=eff_x1_tot/2;fold_bound=PSD25K_X4[corner]*math.sqrt(500)
    cand={}
    for btag,buf in BUF.items():
        for ftag,fe in(("nofold",0.0),("foldbound",fold_bound)):
            tot=float(np.sqrt(x4**2+buf**2+fe**2))
            cand[f"buf{btag}_{ftag}"]=dict(total_uV=tot,sndr20_dB=sndr(tot),
                vs_38p9_gate_uV=tot-38.9,sndr_vs_85_dB=sndr(tot)-85)
    out[corner]=dict(
        static_x1_uV=static_x1,
        group_uV={g:integ(f,groups[g]) for g in groups},
        group_var_pct={g:100*integ(f,groups[g])**2/static_x1**2 for g in groups},
        resid_uV=integ(f,Sresid),floor_mosoff_uV=integ(f,Sfloor),
        mp_dest_static_uV_per2mV=h,mp_dyn_uV_per2mV=dyn_mp,
        sin_dyn_uV=dyn_uV("sin1",corner),sin_static_uV=stat_uV("sin1",corner),
        sfd_dyn_uV=dyn_uV("sfd1",corner),sfd_static_uV=stat_uV("sfd1",corner),
        mc_dyn_uV_per2mV=mc_dyn,sig_dv_mp_mV=sig_dv_mp_mV,
        mc_extra_x1_uV=mc_extra_x1,
        retention_var_factors=factors,
        eff_x1_uV=eff_x1,eff_x1_with_mc_uV=eff_x1_tot,x4_core_uV=x4,
        implied_dyn_frac=1-(eff_x1_tot/static_x1)**2,
        fold_bound_x4_uV=fold_bound,candidates=cand,
        energy_power_err_pct_rms_1s=float(2*0.46*cand["bufhi_foldbound"]["total_uV"]*1e-6/VREF*100))
json.dump(out,open(M/"results/system106.json","w"),indent=1)
for c,d in out.items():
    print(c,f"static_x1={d['static_x1_uV']:.2f} eff_x1={d['eff_x1_with_mc_uV']:.2f} "
          f"x4core={d['x4_core_uV']:.2f}uV implied_dyn_frac={d['implied_dyn_frac']:.3f}")
    print(" groups uV:",{g:round(v,1) for g,v in d['group_uV'].items()},
          "resid",round(d['resid_uV'],1),"floor",round(d['floor_mosoff_uV'],1))
    print(" factors:",{g:round(v,4) for g,v in d['retention_var_factors'].items() if g in('mp','sin','sfd')},
          "mc_extra_x1",round(d['mc_extra_x1_uV'],2))
    for k,v in d['candidates'].items():
        print(f"  {k}: total={v['total_uV']:.2f}uV SNDR={v['sndr20_dB']:.2f}dB vs85={v['sndr_vs_85_dB']:+.2f}")
