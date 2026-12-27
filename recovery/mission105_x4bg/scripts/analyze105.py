#!/usr/bin/env python3
"""Mission105 system proof [E] on measured [M] inputs, Mission103 formula
(same as analyze104). Budget frozen 103: SNDR20>=85dB incl BG multiplicative
noise; BG total <=38.9uVrms (0.1-500Hz fnoicor=1) with PGA fold w1.25
0.5076uV + other 0.413uV; target34.2/ceiling68.4. Dynamic residual [E/U]:
DEM+servo-chop removes dyn_frac 0.459-0.559 of static var, residual
PSD(fdem)*sqrt(500). Buffer eff [E] from Mission104: 6.13-8.82uV.
No spec relaxed. Labels [M]/[E]/[U]."""
import json,math,pathlib
import numpy as np
M=pathlib.Path(__file__).resolve().parent.parent
res=json.load(open(M/"results/results105.json"))
VREF=1.216;SIG_RMS=0.020/math.sqrt(2);OTHER=0.41342515673820707;FOLD=0.5076
BUF_EFF=dict(lo=6.126589208608287,hi=8.823978600634812)  # Mission104 [E]
def eff(static_uV,psd25k,dyn_frac):
    return float(np.sqrt(max(static_uV**2*(1-dyn_frac),0)+(psd25k*math.sqrt(500))**2))
def sndr(bg_uV):
    bg_in=SIG_RMS*(bg_uV*1e-6/VREF)*1e6
    tot=np.sqrt(FOLD**2+OTHER**2+bg_in**2)
    return float(20*np.log10(SIG_RMS*1e6/tot)),float(bg_in),float(tot)
bg=res["bg_static"];cand={}
for name in sorted(bg):
    d=bg[name]
    if "integ_0p1_500_uV" not in d:continue
    # degenerate-OP decks (vref collapsed) are solver failures, not candidates
    vrefs=[d.get(f"vref{s}") for s in "ABCD" if d.get(f"vref{s}") is not None]
    valid=all(1.15<v<1.28 for v in vrefs)
    for tag,dyn in(("lo",0.459),("hi",0.559)):
        e=eff(d["integ_0p1_500_uV"],d["psd_amp_25k6_uVrtHz"],dyn)
        for btag,buf in BUF_EFF.items():
            tot=float(np.hypot(e,buf));s,bgin,totin=sndr(tot)
            cand[f"{name}_dyn{tag}_buf{btag}"]=dict(
                ncore=d["ncore"],corner=d["corner"],op_valid=valid,
                static_uV=d["integ_0p1_500_uV"],bg_eff_uV=e,buffer_eff_uV=buf,
                total_uV=tot,sndr20_dB=s,bg_input_equiv_uV=bgin,
                total_input_uV=totin,vs_38p9_gate_uV=float(tot-38.9),
                sndr_vs_85_dB=float(s-85.0),idd_static_uA=d["idd_uA"],
                energy_power_err_pct_rms_1s=float(2*0.46*tot*1e-6/VREF*100))
ratios={}
x1=bg["bg_x1_static_tt27"]["integ_0p1_500_uV"]
for n in(2,3,4):
    ratios[f"x{n}_tt27"]=bg[f"bg_x{n}_static_tt27"]["integ_0p1_500_uV"]/x1
ratios["x4_ss105_vs_x1_ss105"]=(bg["bg_x4_static_ss105"]["integ_0p1_500_uV"]
                                /bg["bg_x1_static_ss105"]["integ_0p1_500_uV"])
# PPA [M Idd / E area]: drawn 28.3k um2/core (099) + sin/mir delta ~1k/core;
# caps MIM 2fF/um2: Cnt 40p/core=20k/core, notch Cs 15p/core=7.5k/core,
# Chold20p=10k, post-notch 40p=20k, Cdec20p=10k; buffer gate ~6k.
ppa={}
for n in(1,2,3,4):
    area_k=(28.3+1.0)*n+20*n+7.5*n+10+20+10+6
    ppa[f"x{n}"]=dict(area_est_kum2=area_k,
        idd_static_tt27_uA=bg[f"bg_x{n}_static_tt27"]["idd_uA"] if n>1 else x1 and bg["bg_x1_static_tt27"]["idd_uA"])
for name,d in res.get("bg_tran",{}).items():
    if "idd_tran_uA" in d:ppa[name]=dict(idd_tran_uA=d["idd_tran_uA"],
        vout_pp_uV=d["vout_pp_uV"],vout_hold_pp_uV=d["vout_hold_pp_uV"],
        vout_minus_avgcore_mean_uV=d["vout_minus_avgcore_mean_uV"])
mc=None
if "bg_mc" in res:
    rows=[v for v in res["bg_mc"].values() if v.get("vavg") is not None]
    cores=np.array([[r[f"vref{s}"] for s in "ABCD"] for r in rows])*1e3
    vavg=np.array([r["vavg"] for r in rows])*1e3
    mc=dict(n_seeds=len(rows),core_vref_mean_mV=float(cores.mean()),
        core_vref_sigma_mV=float(cores.std(ddof=1)),
        vavg_mean_mV=float(vavg.mean()),vavg_sigma_mV=float(vavg.std(ddof=1)),
        sigma_ratio=float(vavg.std(ddof=1)/cores.std(ddof=1)),
        vavg_min_mV=float(vavg.min()),vavg_max_mV=float(vavg.max()),
        note="mismatch only, fixed DAC128 no re-trim: raw offset averaging, not trimmed yield")
out=dict(budget=dict(bg_gate_uV=38.9,bg_target_uV=34.2,bg_ceiling_uV=68.4,
                     sndr20_gate_dB=85.0,other_noise_uV=OTHER,pga_fold_w125_ss105_uV=FOLD),
         buffer_eff_uV=BUF_EFF,static_ratios=ratios,candidates=cand,ppa=ppa,mc=mc)
json.dump(out,open(M/"results/system105.json","w"),indent=1)
# compact table
for k,v in cand.items():
    if v["corner"]=="tt27" and k.endswith("bufhi"):
        print(f"{k:38s} static={v['static_uV']:7.2f} total={v['total_uV']:6.2f}uV "
              f"SNDR={v['sndr20_dB']:.2f}dB vs85={v['sndr_vs_85_dB']:+.2f} "
              f"Idd={v['idd_static_uA']:.0f}uA E={v['energy_power_err_pct_rms_1s']:.4f}%")
for k,v in cand.items():
    if v["corner"]!="tt27" and k.endswith("bufhi"):
        print(f"{k:38s} static={v['static_uV']:7.2f} total={v['total_uV']:6.2f}uV "
              f"SNDR={v['sndr20_dB']:.2f}dB op_valid={v['op_valid']}")
print("ratios",{k:round(v,4) for k,v in ratios.items()})
print("ppa",json.dumps(ppa,indent=1));print("mc",mc)
