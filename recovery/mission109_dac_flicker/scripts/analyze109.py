#!/usr/bin/env python3
"""Mission109 analysis: DAC flicker lever -> SNDR margin.
Method: Mission106 measured eff x1 (DEM/servo-chop retention) with DAC+PTAT
static (retention var=1). Candidate changes only DAC/PTAT att+stand devices,
OP/Idd preserved, so eff_cand_var = eff106_var - (static_base_var -
static_cand_var) [M inputs, E arithmetic; other groups assumed unchanged].
Buffer eff 6.13-8.82uV [E] Mission104 retained; folding bound Mission106
x4 scaled by candidate/base PSD(25.6k) ratio and sqrt(4/N) for xN.
Budget frozen Mission103: SNDR20>=85dB, BG total <=38.9uV. No relaxation."""
import json,math,pathlib
import numpy as np
M=pathlib.Path(__file__).resolve().parent.parent
res=json.load(open(M/"results/results109.json"))
noise,op=res["noise"],res["op"]
VREF=1.216;SIG=0.020/math.sqrt(2);OTHER=0.41342515673820707;FOLD=0.5076
BUF=dict(lo=6.126589208608287,hi=8.823978600634812)
# Mission106 [M]: eff x1 with mc extra, group uV, fold bound x4
M106=dict(tt27=dict(eff=70.35973227380528,dac=60.32241755372688,
                    ptat=20.717897610986817,fold4=3.2177018196221976),
          ss105=dict(eff=66.27,dac=55.89861208133879,
                     ptat=24.79171604018114,fold4=3.4413086173721767))
# ss105 eff exact from system106: recompute below if present in report values
M106["ss105"]["eff"]=66.26557326644075  # Mission106 system106 exact
def sndr(bg_uV):
    bg_in=SIG*(bg_uV*1e-6/VREF)*1e6
    tot=np.sqrt(FOLD**2+OTHER**2+bg_in**2)
    return float(20*np.log10(SIG*1e6/tot))
def integ(name):return noise[name]["integ_0p1_500_uV"]
out={}
base_tt=integ("bg_x1_base_tt27")
groups={}
for g in("ampin","ampload","ampbias","pref","stand","seg","segsw","att","nbc",
          "attdiode","attdump","attout","all"):
    t=integ(f"bg_x1_dacq_{g}_tt27")
    groups[g]=float(math.sqrt(max(base_tt**2-t**2,0)))
out["dac_subgroups_tt27_uV"]=groups
for corner in("tt27","ss105"):
    base=integ(f"bg_x1_base_{corner}");eff=M106[corner]["eff"]
    cand={}
    for name in("ampwl2","ampwl3","srcwl2","srcwl3","allwl2","allwl3","chop",
                 "attstandwl2","attstandwl3","attstandwl4","dac3only","chosen"):
        key=f"bg_x1_{name}_{corner}"
        if key not in noise or "integ_0p1_500_uV" not in noise[key]:continue
        st=integ(key);eff_c=math.sqrt(max(eff**2-(base**2-st**2),0))
        psd_r=noise[key]["psd_amp_25k6_uVrtHz"]/noise[f"bg_x1_base_{corner}"]["psd_amp_25k6_uVrtHz"]
        entry=dict(static_x1_uV=st,eff_x1_uV=eff_c,vref=noise[key]["vref"],
                   idd_uA=noise[key]["idd_uA"],psd25k_ratio=psd_r)
        for n in(1,2,3,4):
            core=eff_c/math.sqrt(n)
            fold=M106[corner]["fold4"]*psd_r*math.sqrt(4/n)
            tots={f"buf{b}_{f}":float(math.sqrt(core**2+buf**2+(fold if f=="foldbound" else 0)**2))
                  for b,buf in BUF.items() for f in("nofold","foldbound")}
            entry[f"x{n}"]=dict(core_uV=core,fold_bound_uV=fold,
                total_worst_uV=max(tots.values()),
                sndr_worst_dB=sndr(max(tots.values())),
                sndr_best_dB=sndr(min(tots.values())))
        cand[name]=entry
    out[corner]=dict(base_static_uV=base,eff106_x1_uV=eff,candidates=cand)
# temp box + two-temp (27/85) trim residual, tt lib
for tag,prefix in(("base","op_base_tt"),("chosen","op_chosen_tt")):
    temps=[-40,27,85,105];vs=[op[f"{prefix}{t}"]["vref"] for t in temps]
    box=(max(vs)-min(vs))/1.216/145*1e6
    # const+PTAT trim: a+b*(T-27) zero error at 27 and 85 vs 1.20743 target shape
    b=-(vs[2]-vs[1])/58.0;a=-(vs[1]-vs[1])
    resid=[(v+a+b*(t-27))-vs[1] for v,t in zip(vs,temps)]
    out[f"temp_{tag}"]=dict(temps=temps,vref=vs,box_ppm_K=float(box),
        trim27_85_resid_mV=[float(r*1e3) for r in resid])
json.dump(out,open(M/"results/system109.json","w"),indent=1)
print("DAC subgroups tt27 uV:",{g:round(v,2) for g,v in groups.items()})
for corner in("tt27","ss105"):
    print(corner,"base static",round(out[corner]["base_static_uV"],2))
    for name,e in out[corner]["candidates"].items():
        print(f" {name}: static={e['static_x1_uV']:.2f} eff_x1={e['eff_x1_uV']:.2f} "
              f"x4 SNDRworst={e['x4']['sndr_worst_dB']:.2f} x3={e['x3']['sndr_worst_dB']:.2f} "
              f"x2={e['x2']['sndr_worst_dB']:.2f} x1={e['x1']['sndr_worst_dB']:.2f} "
              f"vref={e['vref']:.5f} idd={e['idd_uA']:.1f}")
for tag in("base","chosen"):
    d=out[f"temp_{tag}"];print(tag,"temp vref",[round(v,5) for v in d["vref"]],
        "box ppm/K",round(d["box_ppm_K"],1),
        "trim resid mV",[round(r,3) for r in d["trim27_85_resid_mV"]])
