#!/usr/bin/env python3
"""Independent verification, 0 ngspice: recompute ND/ratio/share2 from
raw with direct trapezoid on the raw frequency grid (log-log endpoint
interpolation at 25/500 Hz) - different integration path from pc.py
dense log-interp. Compare vs results.json; ledger audit."""
import json, math, os
import numpy as np
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R=json.load(open(os.path.join(ROOT,'results.json')))
led=json.load(open(os.path.join(ROOT,'ledger.json')))
def read_raw(path):
    txt=open(path).read(); head,vals=txt.split('Values:',1)
    nv=int([l for l in head.splitlines() if l.startswith('No. Variables')][0].split(':')[1])
    names=[]; inv=False
    for l in head.splitlines():
        if l.startswith('Variables:'): inv=True; continue
        if inv:
            p=l.split()
            if len(p)>=2 and p[0].isdigit(): names.append(p[1])
    return names,np.fromstring(vals,sep=' ').reshape(-1,nv+1)[:,1:]
def psd_direct(f,en,lo=25.,hi=500.):
    # endpoint values via log-log interp, then trapz on raw grid points inside
    def at(x): return math.exp(np.interp(math.log(x),np.log(f),np.log(np.maximum(en,1e-30))))
    m=(f>lo)&(f<hi)
    ff=np.concatenate([[lo],f[m],[hi]]); ee=np.concatenate([[at(lo)],en[m],[at(hi)]])
    return float(np.trapz(ee**2,ff))
def nd_of(deck):
    names,rows=read_raw(os.path.join(ROOT,'decks',deck+'_noise.raw'))
    idx={n:i for i,n in enumerate(names)}
    return 2*math.sqrt(psd_direct(rows[:,0],rows[:,idx['inoise_spectrum']]))*1e6
errs=[]
def cmp(label,a,b,tol=0.01):
    rel=abs(a/b-1); errs.append((label,rel,rel<=tol))
    print(f"{label}: verify={a:.6g} recorded={b:.6g} rel={rel*100:.3f}% {'OK' if rel<=tol else 'FAIL'}")
# C1 all ND + ratios
for key,v in R['c1'].items(): cmp(f"c1 {key} ND",nd_of(f'c1_{key}'),v['flicker_nd_uv'])
for cond,ratio in R['c1_summary']['ratios'].items():
    cmp(f"c1 ratio {cond}",nd_of(f'c1_{cond}_f1')/nd_of(f'c1_{cond}_f0'),ratio)
# C2 share2
base={'tt':'typical_t27','cold':'ss_t-40'}
for grp in ('input','fold','mirror_src','mirror_casc'):
    for cond in ('tt','cold'):
        for fno in (0,1):
            psd_x=(nd_of(f'c2_{grp}_{cond}_f{fno}')/2)**2
            psd_b=(nd_of(f'c1_{base[cond]}_f{fno}')/2)**2
            cmp(f"c2 share2 {grp} {cond} f{fno}",(1-psd_x/psd_b)/0.75,
                R['c2_summary']['groups'][grp]['rows'][f'{cond}_f{fno}']['share2'],tol=0.02)
# C3 en via DUT vector/gain, direct integration
for key,v in R['c3'].items():
    names,rows=read_raw(os.path.join(ROOT,'decks',f'c3_{key}_noise.raw'))
    idx={n:i for i,n in enumerate(names)}; f=rows[:,0]
    gain=np.maximum(rows[:,idx['onoise_spectrum']],1e-30)/np.maximum(rows[:,idx['inoise_spectrum']],1e-30)
    en=rows[:,idx[v['dut_vector']]]/gain
    cmp(f"c3 {key} en",math.sqrt(psd_direct(f,en))*1e6,v['inband_en_uv'])
# ledger audit
ng=[e for e in led['entries'] if e['kind']=='ngspice']
beh=[e for e in led['entries'] if e['kind']=='behavioural']
print(f"ledger ngspice entries={len(ng)} counts={led['counts']['ngspice']} cap50; "
      f"beh entries={len(beh)} counts={led['counts']['behavioural']} cap8; "
      f"contingency={led['counts']['contingency_ng']}; rc set={sorted(set(str(e['rc']) for e in ng))}")
assert len(ng)==led['counts']['ngspice']<=50 and len(beh)==led['counts']['behavioural']<=8
assert all(e['rc']==0 for e in ng)
bad=[e for e in errs if not e[2]]
print(f"VERIFY {'ALL_PASS' if not bad else 'FAIL '+str(bad)} checks={len(errs)} max_rel={max(e[1] for e in errs)*100:.3f}%")
