#!/usr/bin/env python3
"""Independent verify UG19 stopped campaign."""
import json,os
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
R=json.load(open(os.path.join(ROOT,'results.json'))); led=json.load(open(os.path.join(ROOT,'ledger.json')))
checks=[]
def ck(n,ok,d=''):
 checks.append(dict(check=n,pass_=bool(ok),detail=str(d))); print(n,'PASS' if ok else 'FAIL',d)
ck('ledger_1_cap19_cont0',led['counts']['total']==1 and led['caps']=={'total':19,'contingency':0},led['counts'])
ck('entry_rc1_name',[e['rc'] for e in led['entries']]==[1] and led['entries'][0]['name']=='ug_F5_hot_im05_gearT2')
log=open(os.path.join(ROOT,'logs','ug_F5_hot_im05_gearT2.log')).read()
ck('timestep_pb_fold','Timestep too small; time = 2.3002e-05' in log and 'pb_fold' in log)
ck('deck_gear_bundle','method=gear' in open(os.path.join(ROOT,'decks','ug_F5_hot_im05_gearT2.spice')).read() and 'reltol=3e-6' in open(os.path.join(ROOT,'decks','ug_F5_hot_im05_gearT2.spice')).read())
ck('no_itl4','itl4' not in open(os.path.join(ROOT,'decks','ug_F5_hot_im05_gearT2.spice')).read())
ck('error_recorded','error' in R['decks']['ug_F5_hot_im05_gearT2'])
ck('gate_fail_expired18',R['gate']['verdict']=='FAIL' and R['gate']['spent']==1 and R['gate']['expired_unspent']==18)
ck('no_gates_evaluated',R['gates']=={},R['gates'])
ck('phaseB_hold','HOLD' in R['gate']['phaseB147'])
ck('only_1_new_deck',sorted(k for k in R['decks'] if k.startswith('ug_'))==['ug_F5_hot_im05_gearT2'])
ck('g0_selfcheck_clean',all(not c['unexpected'] for c in R['phase0']['selfcheck']) and len(R['phase0']['selfcheck'])==19)
out=dict(checks=checks,all_pass=all(c['pass_'] for c in checks))
json.dump(out,open(os.path.join(ROOT,'verification.json'),'w'),indent=1)
print('ALL_PASS' if out['all_pass'] else 'SOME_FAIL',sum(c['pass_'] for c in checks),'/',len(checks))
