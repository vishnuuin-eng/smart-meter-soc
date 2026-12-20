#!/usr/bin/env python3
"""CP005 alias-frequency H_dx: in-band PSD of dx sequence =
sum_k S_e(f0+k*fs)|H_dx(f0+k*fs)|^2. Measure f0=225Hz, k=0..20 and
f0=5000Hz k=1,2,4,8 (null-width check). Int1 tt."""
import os, sys, json, math
import numpy as np
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cp005_spice as C
from cp005_hdx_dense import one

if __name__=='__main__':
    jf=os.path.join(C.HERE,'cp005_results.json'); OUT=json.load(open(jf))
    jobs=[('int1',225+819200*k) for k in range(1,21)]+[('int1',5000+819200*k) for k in (1,2,4,8)]
    # one() writes hdxd_ decks; rename tag via freq uniqueness is fine
    with Pool(2) as p: rows=p.map(one,jobs)
    rows.sort(key=lambda r:r[1])
    for r in rows: print(r)
    alias225=[r for r in rows if abs((r[1]-225)/819200-round((r[1]-225)/819200))<1e-6]
    H0=1.0309  # measured 225Hz sparse (fit-arc caution) ; also 0.982@500Hz
    A225=H0**2+sum(r[2]**2 for r in alias225)
    ew=OUT['noise']['follower_typical']['ew_nv']*1e-9
    # in-band white ND (input-referred): ew*sqrt(A*500)/a1, A approx const 25-500Hz
    nd_white_input_uv=float(ew*math.sqrt(A225*500)/0.5*1e6)
    # equivalent white per-sample sigma giving same in-band ND: ND=sigma*sqrt(2*500/fs)
    sigma_equiv_uv=float(nd_white_input_uv/math.sqrt(1000/819200))
    OUT['alias_int1']=dict(rows=[list(r) for r in rows],H0_225=H0,A225=float(A225),
        nd_white_inband_input_uv=nd_white_input_uv,
        white_sigma_equiv_uv=sigma_equiv_uv)
    print('A225',A225,'NDwhite_inband_input uV',nd_white_input_uv,'sigma_equiv uV/sample',sigma_equiv_uv)
    json.dump(OUT,open(jf,'w'),indent=1)
