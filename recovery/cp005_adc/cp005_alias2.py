#!/usr/bin/env python3
"""Alias H at f0=10kHz (fit-conditioned proxy for in-band alias sum)."""
import os,sys,json,math
import numpy as np
from multiprocessing import Pool
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import cp005_spice as C
def one(fq):
    amp=1e-3; ncyc=96; name=f'alias10k_{int(fq)}'
    t,out,_=C.sc_int_deck(name,'typical','2p','2p','4p',"Vin vin 0 1.65\nVdac vdac 0 1.65",
        extra=f"Vser inp vcm DC 0 SIN(0 {amp} {fq} 0 0 0)",ncyc=ncyc,step='1n' if fq<=8e6 else '0.5n')
    ts,dx,vals=C.sample_dx(t,out,ncyc,skip=12); w=2*math.pi*fq
    M=np.column_stack([np.cos(w*ts),np.sin(w*ts),np.ones_like(ts)])
    coef,_,_,_=np.linalg.lstsq(M,dx,rcond=None)
    h=float(np.hypot(coef[0],coef[1])/amp); resid=float(np.sqrt(np.mean((dx-M@coef)**2))*1e6)
    try: os.remove(os.path.join(C.HERE,name+'.raw'))
    except OSError: pass
    print(int(fq),'H=%.4f'%h,'resid_uV=%.3f'%resid,flush=True)
    return float(fq),h,resid
if __name__=='__main__':
    jf=os.path.join(C.HERE,'cp005_results.json'); OUT=json.load(open(jf))
    jobs=[10000+819200*k for k in range(0,21)]
    with Pool(2) as p: rows=p.map(one,jobs)
    rows.sort()
    A=sum(r[1]**2 for r in rows)
    ew=OUT['noise']['follower_typical']['ew_nv']*1e-9
    nd=float(ew*math.sqrt(A*500)/0.5*1e6); sig=float(nd/math.sqrt(1000/819200))
    OUT['alias10k_int1']=dict(rows=[list(r) for r in rows],A=float(A),
        nd_white_inband_input_uv=nd,white_sigma_equiv_uv=sig)
    print('A10k',A,'ND uV',nd,'sigma_equiv',sig)
    json.dump(OUT,open(jf,'w'),indent=1)
