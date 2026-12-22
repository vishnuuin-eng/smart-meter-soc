#!/usr/bin/env python3
"""Independent verify T19 stopped campaign: re-extract raws, ledger, abort log."""
import json,os,statistics,importlib.util
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); MISSION=os.path.dirname(ROOT)
spec=importlib.util.spec_from_file_location('run_aprime',os.path.join(MISSION,'continuous-r-phase-a-prime-exec','scripts','run_aprime.py'))
A=importlib.util.module_from_spec(spec); spec.loader.exec_module(A); H=A.H
import numpy as np
R=json.load(open(os.path.join(ROOT,'results.json'))); led=json.load(open(os.path.join(ROOT,'ledger.json')))
checks=[]
def ck(name,ok,detail=''):
 checks.append(dict(check=name,pass_=bool(ok),detail=str(detail))); print(name,'PASS' if ok else 'FAIL',detail)
ck('ledger_spent_3_cap19',led['counts']['total']==3 and led['caps']['total']==19,led['counts'])
ck('entries_3_rc', [e['rc'] for e in led['entries']]==[0,0,1],[e['rc'] for e in led['entries']])
ck('gate_fail_stopped',R['gate']['verdict']=='FAIL' and R['gate']['spent']==3 and R['gate']['expired_unspent']==16,R['gate'])
for name in ('tol_F5_hot_base','tol_F5_hot_ip05'):
 names,rows=H.read_raw(os.path.join(ROOT,'decks',name+'.raw'))
 ck(name+'_col_vout','v(out)' in names,names)
 tt=rows[:,0]; outv=rows[:,names.index('v(out)')]; T=3286e-9
 vals=np.interp([k*T+3110e-9 for k in range(12)],tt,outv); e=A.e_steps(vals,1.0)
 dev=max(abs(e[j]-R['decks'][name]['e_long_uv'][j]) for j in range(8))
 ck(name+'_e_recompute',dev<1e-6,f'maxdev={dev:.3g}uV')
log=open(os.path.join(ROOT,'logs','tol_F5_hot_im05_ultra.log')).read()
ck('ultra_timestep_too_small','TRAN:  Timestep too small; time = 3.286e-05' in log and 'pb_fold' in log)
ck('ultra_error_recorded','error' in R['decks']['tol_F5_hot_im05_ultra'],R['decks']['tol_F5_hot_im05_ultra'].get('error'))
ck('no_TB_decks_run',len(R['decks'])==3,list(R['decks']))
ck('phaseB_hold','HOLD' in R['gate']['phaseB147'])
# diagnostic only (not a gate): m/Q from decks1,2 + reused cap8 tight -0.5
eb=R['decks']['tol_F5_hot_base']['e_long_uv']; ep=R['decks']['tol_F5_hot_ip05']['e_long_uv']
em=R['phase0']['reused_cap8_deck7']['e_long_uv']
mid=[(ep[j]+em[j])/2-eb[j] for j in range(8)]
kj=[A.SGN[j]*(ep[j]-em[j])/1.0 for j in range(8)]; k=statistics.mean(kj)
vos=0.0019516000000496803; Q=max(abs(eb[j]-A.SGN[j]*k*vos) for j in range(8))
diag=dict(m_max_uv=max(abs(x) for x in mid),midpoint_uv=mid,K_row=k,Q_uv=Q,
 note='diagnostic only, T2 gate never evaluated because T-A stopped at deck3; not a pass claim')
print('DIAGNOSTIC',json.dumps(diag,indent=1))
out=dict(checks=checks,all_pass=all(c['pass_'] for c in checks),diagnostic_not_gate=diag)
json.dump(out,open(os.path.join(ROOT,'verification.json'),'w'),indent=1)
print('ALL_PASS' if out['all_pass'] else 'SOME_FAIL',sum(c['pass_'] for c in checks),'/',len(checks))
