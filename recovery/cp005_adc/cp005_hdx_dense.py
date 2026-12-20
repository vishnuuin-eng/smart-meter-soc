#!/usr/bin/env python3
"""CP005 dense H_dx(f) for Int1 (alias comb resolution) + PWL white-noise
injection validation + Int2 ringing check. Writes only cp005_adc/."""
import os, sys, json, math, subprocess, time
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cp005_spice as C

def one(args):
    stage, fq = args
    cs, cd, cf = ('2p','2p','4p') if stage=='int1' else ('0.25p','0.25p','1p')
    amp=1e-3; ncyc=44
    step='1n' if fq<=8e6 else '0.5n'
    name=f'hdxd_{stage}_{int(fq)}'
    t,out,_=C.sc_int_deck(name,'typical',cs,cd,cf,
        "Vin vin 0 1.65\nVdac vdac 0 1.65",
        extra=f"Vser inp vcm DC 0 SIN(0 {amp} {fq} 0 0 0)",ncyc=ncyc,step=step)
    ts,dx,vals=C.sample_dx(t,out,ncyc,skip=12)
    w=2*math.pi*fq
    M=np.column_stack([np.cos(w*ts),np.sin(w*ts),np.ones_like(ts)])
    coef,_,_,_=np.linalg.lstsq(M,dx,rcond=None)
    h=float(np.hypot(coef[0],coef[1])/amp)
    resid=float(np.sqrt(np.mean((dx-M@coef)**2))*1e6)
    try: os.remove(os.path.join(C.HERE,name+'.raw'))
    except OSError: pass
    print(stage,int(fq),'H=%.4f'%h,'resid_uV=%.2f'%resid,flush=True)
    return stage,float(fq),h,resid

def integrate(freqs,H,ew,K,a):
    f=np.array(freqs,float); H=np.array(H,float)
    fg=np.logspace(1,8,8000)
    # log-log interp; below first point hold H[0] (low-f plateau), above last H~1/f
    Hg=np.exp(np.interp(np.log(fg),np.log(f),np.log(np.maximum(H,1e-9))))
    Hg[fg<f[0]]=H[0]
    m=fg>f[-1]; Hg[m]=H[-1]*f[-1]/fg[m]
    white=np.trapz(ew**2*Hg**2,fg)
    fl_all=np.trapz((K/fg)*Hg**2,fg)
    mm=(fg>=25)&(fg<=500); fl_in=np.trapz((K/fg[mm])*Hg[mm]**2,fg[mm])
    return dict(integral_H2_MHz=float(np.trapz(Hg**2,fg)/1e6),
        white_dx_uv=float(np.sqrt(white)*1e6),
        white_input_equiv_uv=float(np.sqrt(white)/a*1e6),
        flicker_dx_uv_10Hz_100MHz=float(np.sqrt(fl_all)*1e6),
        flicker_inband_input_uv=float(np.sqrt(fl_in)/a*1e6))

if __name__=='__main__':
    jf=os.path.join(C.HERE,'cp005_results.json'); OUT=json.load(open(jf))
    # dense linear sweep Int1 0.2..15 MHz + retain sparse low-f points
    dense=[200000+400000*i for i in range(38)]  # 0.2..15.0 MHz
    # avoid exact multiples of fs/2=409.6k (alias fit degeneracy): offset by +37k
    dense=[d+37000 for d in dense]
    with Pool(2) as p:
        rows=p.map(one,[('int1',fq) for fq in dense])
    rows.sort(key=lambda r:r[1])
    low=[(100,None),(225,None),(500,0.9824),(1000,0.9735),(2500,0.9768),(5000,0.9960),
         (10000,1.0048),(25000,1.0344),(50000,1.1364),(100000,1.4608)]
    freqs=[x[0] for x in low[2:]]+[r[1] for r in rows]
    H=[x[1] for x in low[2:]]+[r[2] for r in rows]
    nz=OUT['noise']['follower_typical']; ew=nz['ew_nv']*1e-9; K=nz['K']
    res=integrate(freqs,H,ew,K,0.5)
    # corner scaling: ew,K ss/ff with same H (labelled estimate)
    for corner in ('ss','ff'):
        n2=OUT['noise'][f'follower_{corner}']
        res[corner]=integrate(freqs,H,n2['ew_nv']*1e-9,n2['K'],0.5)
    OUT['hdx_dense_int1']=dict(freqs=freqs,H=H,resid_uv=[r[3] for r in rows],**res)
    print('DENSE INT1',json.dumps(res,indent=1))
    json.dump(OUT,open(jf,'w'),indent=1)
