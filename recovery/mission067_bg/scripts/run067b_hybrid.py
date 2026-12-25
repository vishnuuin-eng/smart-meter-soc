#!/usr/bin/env python3
"""Rerun hybrid only with VOFF offset reference; merge into results067.json,
preserving first-pass hybrid as *_vt0offset."""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
# import run067 would execute all; instead exec only definitions up to res=
src = pathlib.Path(__file__).with_name('run067.py').read_text()
head = src.split('res = {')[0]
g = {'__file__': str(pathlib.Path(__file__).with_name('run067.py'))}; exec(head, g)
deck_op, run_jobs, trim_eval, TEMPS, SEEDS = g['deck_op'], g['run_jobs'], g['trim_eval'], g['TEMPS'], list(range(101,131))
import numpy as np
M = g['M']
res = json.load(open(M/'results/results067.json'))
# preserve first pass
res['nominal']['hybrid_vt0offset'] = res['nominal'].pop('hybrid')
for c in ('tt','ss','ff'):
    if f'hybrid_{c}' in res['mc']: res['mc'][f'hybrid_vt0offset_{c}'] = res['mc'].pop(f'hybrid_{c}')
res['calibration']['VOFF_V'] = g['VOFF']
res['calibration']['note_hybrid_offset'] = ("first pass used +VT0=25.864mV but measured dvbe(27,tt)=-27.1825mV "
  "(Qp mirror ~0.52u not 0.55u), leaving -41nA offset current absorbed by trim; rerun with VOFF=27.1825mV")
# nominal + sensitivity
jobs=[]
for c in ('tt','ss','ff'):
    for t in TEMPS: jobs.append((f"nom_hybrid_{c}{t}", deck_op('hybrid',c,t)))
for sc in (0.8,0.9,1.1,1.2):
    for c in ('tt','ss','ff'):
        for t in TEMPS: jobs.append((f"sens_hybrid_x{sc}_{c}{t}", deck_op('hybrid',c,t,coef_scale=sc)))
for be in (-0.01,-0.005,0.005,0.01):
    for t in TEMPS: jobs.append((f"sens_hybrid_bias{be}_tt{t}", deck_op('hybrid','tt',t,bias_err=be)))
out = run_jobs(jobs)
res['nominal']['hybrid']={}
for c in ('tt','ss','ff'):
    V=[out[f"nom_hybrid_{c}{t}"]['v(vref)'] for t in TEMPS]
    e=trim_eval(TEMPS,V); e['vref']={str(t):out[f"nom_hybrid_{c}{t}"]['v(vref)'] for t in TEMPS}
    e['idd_uA_27']=-out[f"nom_hybrid_{c}27"]['i(vdd)']*1e6
    e['dvbe_mV']={str(t):(out[f"nom_hybrid_{c}{t}"]['v(vp)']-out[f"nom_hybrid_{c}{t}"]['v(vc)'])*1e3 for t in TEMPS}
    res['nominal']['hybrid'][c]=e
    print('hybrid nom',c,round(e['max_err_mV'],3),round(e['box_ppmK'],2),'v27',round(e['v27'],5),flush=True)
for sc in (0.8,0.9,1.1,1.2):
    res['sensitivity'][f'hybrid_coef_x{sc}']={c:trim_eval(TEMPS,[out[f"sens_hybrid_x{sc}_{c}{t}"]['v(vref)'] for t in TEMPS]) for c in ('tt','ss','ff')}
for be in (-0.01,-0.005,0.005,0.01):
    res['sensitivity'][f'hybrid_bias_err_{be}']=trim_eval(TEMPS,[out[f"sens_hybrid_bias{be}_tt{t}"]['v(vref)'] for t in TEMPS])
# MC hybrid tt/ss/ff 30 seeds
jobs=[]
for c in ('tt','ss','ff'):
    for s in SEEDS:
        for t in TEMPS: jobs.append((f"mc_hybrid_{c}_s{s}_{t}", deck_op('hybrid',c,t,mismatch=1,seed=s)))
print('MC hybrid jobs',len(jobs),flush=True)
mc=run_jobs(jobs); GATE=0.0015*1.216*1e3
for c in ('tt','ss','ff'):
    rows=[]
    for s in SEEDS:
        V=[mc[f"mc_hybrid_{c}_s{s}_{t}"]['v(vref)'] for t in TEMPS]
        e=trim_eval(TEMPS,V); e['seed']=s; rows.append(e)
    def stats(k):
        a=np.array([r[k] for r in rows]); return dict(mean=float(a.mean()),sigma=float(a.std(ddof=1)),min=float(a.min()),max=float(a.max()))
    npass=sum(1 for r in rows if r['max_err_mV']<=GATE and r['box_ppmK']<=25)
    res['mc'][f'hybrid_{c}']=dict(n=len(rows),n_no_op=0,v27_V=stats('v27'),trim_k_uV_K=stats('trim_k_uV_K'),
        max_err_mV=stats('max_err_mV'),box_ppmK=stats('box_ppmK'),yield_gate=f"{npass}/{len(rows)}",
        yield_pct=100*npass/len(rows),worst_seed=max(rows,key=lambda r:r['max_err_mV'])['seed'],per_seed=rows)
    print('MC hybrid',c,npass,'/30 maxerr mean/max',round(res['mc'][f'hybrid_{c}']['max_err_mV']['mean'],3),
          round(res['mc'][f'hybrid_{c}']['max_err_mV']['max'],3),'box mean/max',
          round(res['mc'][f'hybrid_{c}']['box_ppmK']['mean'],2),round(res['mc'][f'hybrid_{c}']['box_ppmK']['max'],2),flush=True)
json.dump(res,open(M/'results/results067.json','w'),indent=1)
print('RUN067B_DONE')
