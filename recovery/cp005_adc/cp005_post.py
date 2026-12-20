#!/usr/bin/env python3
"""CP005 post: slew 10-90 from follower raws; ND budget + CP004 behavioral
SNDR prediction with measured equivalents (labelled estimate)."""
import os,sys,json,math
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cp005_spice as C
jf=os.path.join(C.HERE,'cp005_results.json'); OUT=json.load(open(jf))
# --- slew 10-90 ---
slew={}
for corner in ('typical','ss','ff'):
    for stepv in (0.2,0.5,1.0):
        for sgn in (1,-1):
            name=f'slew_follower_{corner}_{int(stepv*1000)}{"p" if sgn>0 else "m"}'
            names,rows=C.read_raw(os.path.join(C.HERE,name+'.raw'))
            t=np.array([r[0] for r in rows]); o=np.array([r[1] for r in rows])
            v0,v1=1.65,1.65+sgn*stepv
            def tcross(frac):
                thr=v0+frac*(v1-v0); m=t>0.5e-6
                idx=np.where(m & ((o-thr)*sgn>=0))[0]
                return float((t[idx[0]]-0.5e-6)*1e9) if len(idx) else None
            t10,t90=tcross(0.1),tcross(0.9)
            slew[name]=dict(t10_ns=t10,t90_ns=t90,
                slew_10_90_v_per_us=float(0.8*stepv/((t90-t10)*1e-9)/1e6) if t10 and t90 else None)
            print(name,slew[name])
OUT['slew_10_90']=slew
# --- ND budget (input-referred, 25-500Hz, tt) ---
nz=OUT['noise']['follower_typical']; ew=nz['ew_nv']; K=nz['K']
nd_white=OUT['alias10k_int1']['nd_white_inband_input_uv']       # OTA white, alias-summed
nd_flick=OUT['hdx_dense_int1']['flicker_inband_input_uv']      # OTA flicker 25-500
nd_ktc=64*math.sqrt(1000/819200)                                # kT/C 64uV/sample white
nd_ref_sampled=11.73                                            # vdac node sigma uV (total)
nd_ref_inband=nd_ref_sampled*math.sqrt(1000/819200)             # if white per sample (bound)
nd_resid=0.566                                                  # CP004 quant/ND residual
def sndr(nd,amp_mv): return 20*math.log10(amp_mv/math.sqrt(2)*1000/nd)
budget={}
for label,comps in [
    ('white_only_measured',[nd_white,nd_ktc,nd_resid]),
    ('white+flicker_measured',[nd_white,nd_flick,nd_ktc,nd_resid]),
    ('white+flicker+ref_bound',[nd_white,nd_flick,nd_ktc,nd_ref_inband,nd_resid]),
    ('cp004_baseline_118.7uV',[118.7*math.sqrt(1000/819200),nd_resid]),
    ('cp004_227uV',[227.0*math.sqrt(1000/819200),nd_resid])]:
    nd=float(np.sqrt(sum(c*c for c in comps)))
    budget[label]=dict(nd_uv=nd,sndr_201_db=float(sndr(nd,201)),sndr_20_db=float(sndr(nd,20)))
    print(label,budget[label])
OUT['nd_budget']=dict(nd_white_uv=nd_white,nd_flicker_uv=nd_flick,nd_ktc_uv=float(nd_ktc),
    nd_ref_inband_bound_uv=float(nd_ref_inband),nd_resid_uv=nd_resid,budget=budget)
json.dump(OUT,open(jf,'w'),indent=1)
