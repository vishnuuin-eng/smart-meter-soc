#!/usr/bin/env python3
"""Independent verification: recompute metrics from raw .raw files + logs,
compare against results.json. No ngspice invocations."""
import json, math, os, sys, statistics
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
MISSION=os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(MISSION,'day2-shared-bias','scripts'))
import numpy as np, harness2 as H
R=json.load(open(os.path.join(ROOT,'results.json')))
led=json.load(open(os.path.join(ROOT,'ledger.json')))
checks=[]
def chk(name,cond,detail=''):
    checks.append(dict(name=name,pass_=bool(cond),detail=str(detail)))
    print(('PASS' if cond else 'FAIL'),name,detail)
# ledger caps
for pool,cap in led['caps'].items():
    chk(f'ledger {pool} <= {cap}', led['counts'][pool]<=cap, led['counts'][pool])
chk('ledger entries match counts B+A2',
    len(led['entries'])==led['counts']['B']+led['counts']['A2'],
    f"{len(led['entries'])} vs {led['counts']['B']+led['counts']['A2']}")
def recompute(deck,long_settle=False,az=False):
    names,rows=H.read_raw(os.path.join(ROOT,'decks',deck+'.raw'))
    t,out,n1=rows[:,0],rows[:,1],rows[:,2]
    T=3286e-9 if long_settle else 1.0/819200.0
    ts=np.array([n*T+1140e-9 for n in range(12)])
    vals=np.interp(ts,t,out); dx=np.diff(vals)
    dxmax=max(abs((abs(x)-0.2)*1e6) for x in dx[3:])
    out_d=dict(dxmax_uv=float(dxmax))
    if long_settle:
        tl=np.array([n*T+3110e-9 for n in range(12)])
        resid=(vals-np.interp(tl,t,out))*1e6
        out_d['resid_absmax_uv']=float(max(abs(x) for x in resid[4:]))
    if az:
        n1s=np.interp(ts,t,n1)
        out_d['resid_offset_mv']=float(-(np.mean(n1s[4:])-1.65)*1e3)
    return out_d
def compare(section,deck_fn,long_settle=False,az=False,tol_uv=1.0):
    bad=[]
    for k,v in section.items():
        if 'error' in v or 'dx_err_absmax_uv' not in v: continue
        rc=recompute(deck_fn(k),long_settle,az)
        if abs(rc['dxmax_uv']-v['dx_err_absmax_uv'])>tol_uv: bad.append((k,'dxmax',rc,v['dx_err_absmax_uv']))
        if long_settle and abs(rc['resid_absmax_uv']-v['resid_absmax_uv'])>tol_uv:
            bad.append((k,'resid',rc,v['resid_absmax_uv']))
        if az and abs(rc['resid_offset_mv']-v['resid_offset_mv'])>0.01:
            bad.append((k,'resid_off',rc,v['resid_offset_mv']))
    return bad
if 'b_controls_rerun' in R:
    bad=compare(R['b_controls_rerun'],lambda k:f'b_ctl2_{k}',long_settle=True)
    chk('B controls recompute from raw',not bad,bad[:3])
    g=R['b_control_gate']
    chk('B gate legacy reproduce',g['legacy_reproduce_pm20uv'])
    chk('B gate candB-hot resid <=500 (stop)',g['candB_hot_resid_uv']<=500,g['candB_hot_resid_uv'])
if 'a2_phase1_ng' in R:
    sec={k:v for k,v in R['a2_phase1_ng'].items() if not k.startswith('noise')}
    bad=compare(sec,lambda k:'a2_'+k,az=False)
    chk('A2 phase1 SC recompute from raw',not bad,bad[:3])
    mc=[R['a2_phase1_ng'][f'az2_mc_tt_{i}'] for i in range(8)]
    sig=statistics.stdev([v['resid_offset_mv'] for v in mc])
    chk('A2 phase1 resid sigma recompute',
        abs(sig-R['a2_feasibility_gate']['az2_mc_resid_offset_mv']['sigma'])<1e-9,sig)
if 'a2_det19' in R:
    bad=compare(R['a2_det19'],lambda k:f'a2p2_det_C05_{k}',az=True)
    chk('A2 det19 recompute from raw',not bad,bad[:3])
if 'a2_mc' in R:
    for secname in ('tt','cold'):
        sec=R['a2_mc'][secname]
        bad=compare(sec,lambda k,s=secname:f'a2p2_mc_{s}_{k}',az=True)
        chk(f'A2 MC {secname} recompute from raw (n={len(sec)})',not bad,bad[:3])
    cold=[v['dx_err_absmax_uv'] for v in R['a2_mc']['cold'].values()]
    chk('A2 MC cold mean+3sigma recompute',
        abs(statistics.mean(cold)+3*statistics.stdev(cold)
            -R['a2_gate']['cold_dxmax_mean_plus_3sigma_uv'])<1e-6,
        statistics.mean(cold)+3*statistics.stdev(cold))
    tt=[v['resid_offset_mv'] for v in R['a2_mc']['tt'].values()]
    chk('A2 MC tt resid sigma recompute',
        abs(statistics.stdev(tt)-R['a2_gate']['tt_resid_offset_mv']['sigma'])<1e-9,
        statistics.stdev(tt))
R['independent_verification']=dict(checks=checks,all_pass=all(c['pass_'] for c in checks),
    method='recompute dxmax/resid/resid-offset/stats from decks/*.raw via harness2.read_raw, tol 1uV/0.01mV; ledger cap/entry audit; 0 ngspice')
json.dump(R,open(os.path.join(ROOT,'results.json'),'w'),indent=1)
print('ALL_PASS',R['independent_verification']['all_pass'])
