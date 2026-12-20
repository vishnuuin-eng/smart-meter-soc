#!/usr/bin/env python3
"""CP005 validation: inject bandlimited white noise (PWL, known PSD) in
series with Int1 OTA inp, measure per-cycle dx variance directly.
ZOH source dt=4ns, sigma_s: one-sided PSD S=2*sigma_s^2*dt (flat to
~1/(2dt), sinc rolloff). Choose S=(50nV/rtHz)^2 for SNR vs numerics.
Predicted dx sigma = sqrt(S * integral_H2) using dense H integral.
Also Int2 zero-injection ringing check."""
import os, sys, json, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cp005_spice as C

def pwl_white(name,seed,ncyc=256,dt=4e-9,psd_nv=50.0):
    rng=np.random.default_rng(seed)
    dur=ncyc*C.T; n=int(dur/dt)+2
    sigma=psd_nv*1e-9/math.sqrt(2*dt)
    vals=rng.standard_normal(n)*sigma
    lines=[]
    for i,v in enumerate(vals):
        lines.append(f"{i*dt:.9g} {v:.9g}")
    pwl='PWL('+' '.join(lines)+')'
    t,out,_=C.sc_int_deck(name,'typical','2p','2p','4p',
        "Vin vin 0 1.65\nVdac vdac 0 1.65",
        extra=f"Vser inp vcm {pwl}",ncyc=ncyc,step='1n')
    ts,dx,vals_out=C.sample_dx(t,out,ncyc,skip=16)
    try: os.remove(os.path.join(C.HERE,name+'.raw'))
    except OSError: pass
    return dx,sigma

if __name__=='__main__':
    jf=os.path.join(C.HERE,'cp005_results.json'); OUT=json.load(open(jf))
    res={}
    for seed in (20261220,20261221):
        dx,sigma=pwl_white(f'white_pwl_int1_{seed}',seed)
        # dx variance; also lag-1 correlation (white per-sample check)
        d=dx-dx.mean()
        res[str(seed)]=dict(n=len(dx),dx_sigma_uv=float(np.std(dx)*1e6),
            dx_mean_uv=float(np.mean(dx)*1e6),
            lag1_corr=float(np.corrcoef(d[:-1],d[1:])[0,1]),
            src_sigma_mv=float(sigma*1e3))
        print(seed,res[str(seed)],flush=True)
    # scale to OTA ew: dx_sigma proportional to sqrt(PSD)
    ew=OUT['noise']['follower_typical']['ew_nv']
    sig=np.mean([r['dx_sigma_uv'] for r in res.values()])
    res['scaled_to_ew']=dict(ew_nv=ew,dx_sigma_uv=float(sig*ew/50.0),
        input_equiv_uv=float(sig*ew/50.0/0.5))
    print('scaled',res['scaled_to_ew'])
    OUT['white_pwl_int1']=res
    # Int2 zero-injection: ringing / deterministic dx pattern
    t,out,_=C.sc_int_deck('int2_zero_inj','typical','0.25p','0.25p','1p',
        "Vin vin 0 1.65\nVdac vdac 0 1.65",extra="Vser inp vcm DC 0",ncyc=40,step='0.5n')
    ts,dx,vals=C.sample_dx(t,out,40,skip=8)
    # waveform in last phi2: peak-to-peak in final 200ns
    t0=39*C.T+610e-9; m=(t>=t0)&(t<=t0+534e-9)
    OUT['int2_zero_inj']=dict(dx_uv=[float(x*1e6) for x in dx],
        out_end_v=[float(x) for x in vals[8:]],
        phi2_pp_mv=float((out[m].max()-out[m].min())*1e3),
        phi2_last200ns_pp_uv=float((out[m&(t>t0+334e-9)].max()-out[m&(t>t0+334e-9)].min())*1e6))
    print('int2 zero',OUT['int2_zero_inj'])
    try: os.remove(os.path.join(C.HERE,'int2_zero_inj.raw'))
    except OSError: pass
    json.dump(OUT,open(jf,'w'),indent=1)
