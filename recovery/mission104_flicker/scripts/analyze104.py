#!/usr/bin/env python3
"""Mission104 system proof [E] on measured [M] inputs, Mission103 formula.
Budget frozen 103: SNDR20>=85dB incl BG multiplicative noise; BG total
<=38.9uVrms (0.1-500Hz fnoicor=1) with PGA fold+other; target34.2/ceiling68.4.
Dynamic residual model as 103: DEM+servo-chop removes dyn_frac of static
var (0.459-0.559 range [E/U]), residual PSD(fdem)*sqrt(500).
Buffer eff [E]: unchopped var (mirror+tail+bias shares from W&L scaling
decks) + chopped residual PSD(fchop)*sqrt(500) + post-notch kT/C term.
No spec relaxed. Labels [M]/[E]/[U]."""
import json,math,pathlib
import numpy as np
M=pathlib.Path(__file__).resolve().parent.parent
res=json.load(open(M/"results/results104.json"))
VREF=1.216;SIG_PK=0.020;SIG_RMS=SIG_PK/math.sqrt(2);OTHER=0.41342515673820707
def eff(static_uV,psd25k,dyn_frac):
    return float(np.sqrt(max(static_uV**2*(1-dyn_frac),0)+(psd25k*math.sqrt(500))**2))
def sndr(bg_uV,pga_fold):
    bg_in=SIG_RMS*(bg_uV*1e-6/VREF)*1e6
    tot=np.sqrt(pga_fold**2+OTHER**2+bg_in**2)
    return float(20*np.log10(SIG_RMS*1e6/tot)),float(bg_in),float(tot)
# --- buffer contributor shares [M->E] ---
bn=res["buf_noise"];base=bn["buf_sym_tt27"]["integ_0p1_500_uV"]
def share(name):  # W&Lx2 => area x4 => flicker var /4, delta=0.75*share
    return float((base**2-bn[name]["integ_0p1_500_uV"]**2)/0.75)
shares=dict(input_var=share("buf_sym_in2_tt27"),mirror_var=share("buf_sym_mir2_tt27"),
            tail_var=share("buf_sym_tail2_tt27"),bias_var=share("buf_sym_bias2_tt27"),
            sym_total_var=float(base**2),
            pfet_var=float(base**2-bn["buf_sym_pfetoff_tt27"]["integ_0p1_500_uV"]**2),
            nfet_var=float(base**2-bn["buf_sym_nfetoff_tt27"]["integ_0p1_500_uV"]**2),
            mosoff_var=float(bn["buf_sym_mosoff_tt27"]["integ_0p1_500_uV"]**2),
            anchor_total_var=float(bn["buf_anchor_tt27"]["integ_0p1_500_uV"]**2),
            anchor_pfet_var=float(bn["buf_anchor_tt27"]["integ_0p1_500_uV"]**2
                                  -bn["buf_anchor_pfetoff_tt27"]["integ_0p1_500_uV"]**2),
            anchor_nfet_var=float(bn["buf_anchor_tt27"]["integ_0p1_500_uV"]**2
                                  -bn["buf_anchor_nfetoff_tt27"]["integ_0p1_500_uV"]**2))
# unchopped var range: mirror+max(tail,0) [lo] .. +bias [hi, bias OP shifted in deck, cautious]
unchop_lo=shares["mirror_var"]+max(shares["tail_var"],0)
unchop_hi=unchop_lo+max(shares["bias_var"],0)
psd_buf=bn["buf_chop2_tt27"]["psd_amp_25k6_uVrtHz"]
ktc=float(np.sqrt(1.380649e-23*300/(10e-12))*1e6*np.sqrt(2*500/25600))  # Cq10 sampled, in 500Hz [E]
buf_eff={}
for tag,uv in(("lo",unchop_lo),("hi",unchop_hi)):
    buf_eff[tag]=float(np.sqrt(uv+(psd_buf*math.sqrt(500))**2+ktc**2))
# --- BG single/dual eff + SNDR ---
bg=res["bg_noise"];single=bg["bg_single_static"];dual=bg["bg_dual_static"]
ratio=float(dual["integ_0p1_500_uV"]/single["integ_0p1_500_uV"])
fold175=res["pga"]["pganoise_w1p75_ss105"]["fold_resid_uV"]
fold125=res["pga"]["pganoise_w1p25_ss105"]["fold_resid_uV"]
cand={}
for ncore,static,psd in((1,single["integ_0p1_500_uV"],single["psd_amp_25k6_uVrtHz"]),
                         (2,dual["integ_0p1_500_uV"],dual["psd_amp_25k6_uVrtHz"])):
    for tag,dyn in(("lo",0.459),("hi",0.559)):  # lo dyn removal = hi noise
        e=eff(static,psd,dyn)
        for btag,buf in buf_eff.items():
            tot=float(np.hypot(e,buf));s,bgin,totin=sndr(tot,fold125)
            cand[f"x{ncore}core_dyn{tag}_buf{btag}"]=dict(static_uV=static,bg_eff_uV=e,
                buffer_eff_uV=buf,total_uV=tot,sndr20_dB=s,bg_input_equiv_uV=bgin,
                total_input_uV=totin,vs_38p9_gate_uV=float(tot-38.9))
# x4 extrapolation from dual measured ratio [E] (not simulated)
for tag,dyn in(("lo",0.459),("hi",0.559)):
    e=eff(single["integ_0p1_500_uV"]/2,single["psd_amp_25k6_uVrtHz"]/2,dyn)
    tot=float(np.hypot(e,buf_eff["hi"]));s,_,_=sndr(tot,fold125)
    cand[f"x4core_extrap_dyn{tag}_bufhi"]=dict(bg_eff_uV=e,total_uV=tot,sndr20_dB=s)
# energy gate [E]: sigma_mean(1s)=0.46*sigma_total (103 PSD shape), factor2 V&I
for k,v in cand.items():
    v["energy_power_err_pct_rms_1s"]=float(2*0.46*v["total_uV"]*1e-6/VREF*100)
# hold-window ripple from tran raws [M]: exclude post share 8-12us phase
T=1/25600.0;hold={}
for name in("bgtran_single_chain","bgtran_dual_chain"):
    if not (M/f"raw/{name}.csv").exists():
        hold[name]="raw excluded from ZIP; rerun dual mode";continue
    a=np.loadtxt(M/f"raw/{name}.csv");t=a[:,0];m=t>12*T
    nodes=["vrefA","vnotch","vbuf","vout"] if "single" in name else ["vrefA","vrefB","vnotch","vbuf","vout"]
    ph=(t[m]%T)*1e6;hm=(ph<8)|(ph>12);x=a[m,1+2*(len(nodes)-1)][hm]
    hold[name]=dict(vout_hold_pp_uV=float((x.max()-x.min())*1e6),
                    vout_hold_rmsdev_uV=float(np.std(x)*1e6))
out=dict(budget=dict(bg_gate_uV=38.9,bg_target_uV=34.2,bg_ceiling_uV=68.4,
                     sndr20_gate_dB=85.0,other_noise_uV=OTHER,
                     pga_fold_w125_ss105_uV=fold125,pga_fold_w175_ss105_uV=fold175),
         buffer_shares_var_uV2=shares,buffer_unchopped_var_range=[unchop_lo,unchop_hi],
         buffer_psd25k_uVrtHz=psd_buf,buffer_ktc_uV=ktc,buffer_eff_uV=buf_eff,
         bg_static_ratio_dual_single=ratio,candidates=cand,hold_ripple=hold)
json.dump(out,open(M/"results/system104.json","w"),indent=1)
print(json.dumps(out,indent=1))
