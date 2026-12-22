#!/usr/bin/env python3
"""Independent verify U18 stopped campaign."""
import json,os,hashlib
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
R=json.load(open(os.path.join(ROOT,'results.json'))); led=json.load(open(os.path.join(ROOT,'ledger.json')))
checks=[]
def ck(n,ok,d=''):
 checks.append(dict(check=n,pass_=bool(ok),detail=str(d))); print(n,'PASS' if ok else 'FAIL',d)
ck('ledger_2_cap18_cont1',led['counts']['total']==2 and led['caps']=={'total':18,'contingency':1},led['counts'])
ck('entries_rc11',[e['rc'] for e in led['entries']]==[1,1])
ck('names',[e['name'] for e in led['entries']]==['u_F5_hot_im05_ultraR','u_F5_hot_im05_ultraM'])
for name,node in [('u_F5_hot_im05_ultraR','pb_fold'),('u_F5_hot_im05_ultraM','xota.no')]:
 log=open(os.path.join(ROOT,'logs',name+'.log')).read()
 ck(name+'_timestep','Timestep too small; time = 3.286e-05' in log and node in log)
 ck(name+'_error','error' in R['decks'][name])
 deck=open(os.path.join(ROOT,'decks',name+'.spice')).read()
 ck(name+'_itl4','itl4=50' in deck)
ck('gate_fail_expired16',R['gate']['verdict']=='FAIL' and R['gate']['spent']==2 and R['gate']['expired_unspent']==16)
ck('no_gates_evaluated',R['gates']=={},R['gates'])
ck('phaseB_hold','HOLD' in R['gate']['phaseB147'])
ck('only_2_new_decks',sorted(k for k in R['decks'] if k.startswith('u_'))==['u_F5_hot_im05_ultraM','u_F5_hot_im05_ultraR'])
out=dict(checks=checks,all_pass=all(c['pass_'] for c in checks))
json.dump(out,open(os.path.join(ROOT,'verification.json'),'w'),indent=1)
print('ALL_PASS' if out['all_pass'] else 'SOME_FAIL',sum(c['pass_'] for c in checks),'/',len(checks))
