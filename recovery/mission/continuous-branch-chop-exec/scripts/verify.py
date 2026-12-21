#!/usr/bin/env python3
"""Independent verification, 0 ngspice: recompute SC pair-avg/ripple/legacy
from decks/*.raw, noise group shares/ND from *_noise.raw, MC residual
sigma from stored per-draw resid + raw recompute for chop MC, ledger
caps/counts/entry audit. Writes verification into results.json."""
import json, math, os, statistics
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
DECKS=os.path.join(ROOT,'decks')
R=json.load(open(os.path.join(ROOT,'results.json')))
led=json.load(open(os.path.join(ROOT,'ledger.json')))
T=1/819200.0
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
checks=[]
def chk(name,ok,detail=""):
    checks.append(dict(name=name,pass_=bool(ok),detail=str(detail))); print(name,ok,detail)
# ledger
ng=[e for e in led['entries'] if e['kind']=='ngspice']
beh=[e for e in led['entries'] if e['kind']=='behavioural']
chk('ledger_ng_count',len(ng)==led['counts']['ngspice']<=170,f"{len(ng)} vs {led['counts']['ngspice']}")
chk('ledger_beh_count',len(beh)==led['counts']['behavioural']<=32,f"{len(beh)}")
chk('ledger_contingency',led['counts']['contingency_ng']<=12,led['counts']['contingency_ng'])
chk('ledger_all_done',all(e['status']=='done' for e in led['entries']))
# SC recompute all sections with deck names = keys
maxdiff=0.0; nsc=0; bad=[]
for sec in ('phase1a_chop','phase1b_cds','phase2_chop_mc','phase2_cds_mc','phase3_det19'):
    for k,v in R.get(sec,{}).items():
        if 'error' in v: bad.append((sec,k,v['error'])); continue
        names,rows=read_raw(os.path.join(DECKS,k+'.raw'))
        tt,outv=rows[:,0],rows[:,1]
        ts=np.array([n*T+1140e-9 for n in range(12)])
        vals=np.interp(ts,tt,outv); dx=np.diff(vals)
        dxs=[(x-0.2*math.copysign(1,x))*1e6 for x in dx[3:]]
        pair=[(dxs[i]+dxs[i+1])/2 for i in range(0,8,2)]
        rip=max(abs(dxs[i]-pair[i//2]) for i in range(8))/1000
        d=max(abs(max(abs(x) for x in pair)-v['pair_avg_absmax_uv']),
              abs(max(abs(x) for x in dxs)-v['dx_err_absmax_uv']),
              abs(rip-v['ripple_pk_mv'])*1000)
        maxdiff=max(maxdiff,d); nsc+=1
chk('sc_recompute',maxdiff<1e-6 and not bad,f"n={nsc} maxdiff_uv={maxdiff:.3g} bad={bad}")
# noise recompute phase0 + phase3
def inband(f,en):
    fg=np.logspace(math.log10(25),math.log10(500),2000)
    eg=np.exp(np.interp(np.log(fg),np.log(f),np.log(np.maximum(en,1e-30))))
    return float(np.trapz(eg**2,fg))
G={'input':{'xmp1','xmp2'},'fold':{'xmnf1','xmnf2'},'mirror_src':{'xmpref','xmpout'},
   'mirror_casc':{'xmpc1','xmpc2'},'ncasc':{'xmnc1','xmnc2'},'tail':{'xmtail'}}
maxdiff=0.0; nn=0
for sec,prefix in (('phase0','p0_'),('phase3_noise',''),('phase3_int2','')):
    for k,v in R.get(sec,{}).items():
        if 'error' in v: continue
        deck=(prefix+k+('_f1' if sec=='phase0' and not k.startswith('base') else '')) if sec=='phase0' else k
        names,rows=read_raw(os.path.join(DECKS,deck+'_noise.raw'))
        idx={n:i for i,n in enumerate(names)}; f=rows[:,0]
        psd=inband(f,rows[:,idx['inoise_spectrum']])
        nd=2*math.sqrt(psd)*1e6
        grp={}
        for n in names:
            if n.startswith('onoise.') and n.endswith('.m0'):
                parts=set(n.lower().split('.')); g='bias' if 'xbg' in parts else 'other'
                for gg,toks in G.items():
                    if parts&toks: g=gg
                grp[g]=grp.get(g,0)+inband(f,rows[:,idx[n]])/psd
        d=abs(nd-v['flicker_nd_uv'])
        for g,s in grp.items(): d=max(d,abs(s-v['group_share'].get(g,0))*100)
        maxdiff=max(maxdiff,d); nn+=1
chk('noise_recompute',maxdiff<1e-6,f"n={nn} maxdiff={maxdiff:.3g} (uV or pt)")
# MC sigma recompute from stored resid
for sec,gatekey in (('phase2_chop_mc','chop'),('phase2_cds_mc','cds')):
    if sec in R and 'g2' in R and gatekey in R['g2']:
        P=R[sec]
        if gatekey=='chop':
            for cond in ('tt','cold','hot'):
                vals=[v['resid_offset_mv'] for k,v in P.items() if f'_{cond}_' in k]
                sig=statistics.stdev(vals)
                chk(f'mc_sigma_chop_{cond}',abs(sig-R['g2']['chop'][f'sigma_{cond}_mv']['sigma'])<1e-12,
                    f"n={len(vals)} sigma={sig:.6f}mV")
        else:
            vals=[v['resid_offset_mv'] for v in P.values()]
            sig=statistics.stdev(vals)
            chk('mc_sigma_cds',abs(sig-R['g2']['cds']['sigma_tt_mv']['sigma'])<1e-12,
                f"n={len(vals)} sigma={sig:.6f}mV")
# gates arithmetic
if 'g0' in R:
    chk('g0_mirror_gate',R['g0']['chop_stops']==(R['g0']['mirror_share_method1']>0.211))
    chk('g0_disagree_gate',R['g0']['stop_all']==(R['g0']['max_disagreement_pt']>10))
R['verification']=dict(checks=checks,all_pass=all(c['pass_'] for c in checks),
                       n_checks=len(checks),ngspice_spent=0)
json.dump(R,open(os.path.join(ROOT,'results.json'),'w'),indent=1)
print('ALL_PASS' if R['verification']['all_pass'] else 'FAIL',len(checks))
