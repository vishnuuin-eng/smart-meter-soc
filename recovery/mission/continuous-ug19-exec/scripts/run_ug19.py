#!/usr/bin/env python3
"""UG19 cap19 contingency0 exact, owner-approved 2026-12-22 09:55 IST.
Proposal continuous-offline14-ug REPORT.md/proposal.json exact decks/gates/stop.
UG-T2=TOL2+method=gear deck1 fail-fast; UG-T1=TOL1+method=gear; trap TOL1 mandated.
F6 FAIL retained, PhaseB147 HOLD, limits 500/500/50 unchanged, unspent expires.
Deck construction verbatim run_aprime sc_body/VAR/CORNERS; only Vinj/write/
.options/.tran/title differ vs archived counterpart (T0 whitelist).
Extraction asserts raw column name v(out). Ledger pre-increment, sequential
order, first stopping-gate FAIL stops remaining decks, no retry/tuning.
Gate definitions frozen from run_aprime: K_j=s_j(e(+d)-e(-d))/(2d),
m_j=(e(+d)+e(-d))/2-e_base, F1 within-parity range, F2 |Kev-Kod|/2*Vos_gate,
F5 shifted-Q metric (primary K=new TOL1 row K, no tolerance mixing;
archived-K dual-reported), E_comb=max|Kj-K|*Vos_gate+m_max*(Vos_gate/d)^2+tail_max
(d=Vos_gate gated => no extrapolation). Q=max|e_base-s_j*K*Vos_fol| archived Vos_fol.
Controls base-only Q uses archived K_row (verdict invariance), dual K_nom.
"""
import json, os, time, hashlib, subprocess, difflib, importlib.util, statistics
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); MISSION=os.path.dirname(ROOT)
spec=importlib.util.spec_from_file_location('run_aprime',os.path.join(MISSION,'continuous-r-phase-a-prime-exec','scripts','run_aprime.py'))
A=importlib.util.module_from_spec(spec); spec.loader.exec_module(A); H=A.H
import numpy as np
DECKS=os.path.join(ROOT,'decks'); LOGS=os.path.join(ROOT,'logs')
os.makedirs(DECKS,exist_ok=True); os.makedirs(LOGS,exist_ok=True)
H.DECKS=DECKS; H.LOGS=LOGS
LEDGER=os.path.join(ROOT,'ledger.json'); RESULTS=os.path.join(ROOT,'results.json'); CAP=19
# n,name,subj,corner,vinj_mv,tol,stage
PLAN=[
(1,'ug_F5_hot_im05_gearT2','F5','hot',-0.5,'GEART2','UG'),
(2,'ug_F5_hot_im05_gearT1','F5','hot',-0.5,'GEART1','UG'),
(3,'ug_C05_cold_base_tol1','C05','cold',0.0,'TOL1','UG'),
(4,'ug_C05_cold_base_gearT2','C05','cold',0.0,'GEART2','UG'),
(5,'ug_C05_cold_base_gearT1','C05','cold',0.0,'GEART1','UG'),
(6,'ug_C05_tt_base','C05','tt',0.0,'TOL1','TB'),
(7,'ug_C05_tt_ip1494','C05','tt',1.493502,'TOL1','TB'),
(8,'ug_C05_tt_im1494','C05','tt',-1.493502,'TOL1','TB'),
(9,'ug_C05_cold_ip2257','C05','cold',2.256561,'TOL1','TB'),
(10,'ug_C05_cold_im2257','C05','cold',-2.256561,'TOL1','TB'),
(11,'ug_candB_tt_base','candB','tt',0.0,'TOL1','TB'),
(12,'ug_candB_tt_ip05','candB','tt',0.5,'TOL1','TB'),
(13,'ug_candB_tt_im05','candB','tt',-0.5,'TOL1','TB'),
(14,'ug_F5_tt_base','F5','tt',0.0,'TOL1','TB'),
(15,'ug_F5_tt_ip1','F5','tt',1.0,'TOL1','TB'),
(16,'ug_F5_tt_im1','F5','tt',-1.0,'TOL1','TB'),
(17,'ug_F5_cold_base','F5','cold',0.0,'TOL1','TB'),
(18,'ug_candB_cold_base','candB','cold',0.0,'TOL1','TB'),
(19,'ug_candB_hot_base','candB','hot',0.0,'TOL1','TB')]
# NOTE proposal vinj rounded 1.493502/2.256561 in deck table; Vos_gate exact below for E_comb/F2
VOS_GATE={'tt':1.4935019086787626,'cold':2.256560945151009}
BV2=json.load(open(os.path.join(MISSION,'continuous-b-v2-exec','results.json')))
CAP8=json.load(open(os.path.join(MISSION,'continuous-r-diagnostic-cap8-exec','results.json')))
REUSED=CAP8['decks']['diag_F5_hot_im05_tight']
led=json.load(open(LEDGER)) if os.path.exists(LEDGER) else {'caps':{'total':CAP,'contingency':0},'counts':{'total':0},'entries':[],
 'counting_rule':'every ngspice invocation=1 vs cap19 pre-incremented incl failures/timeout; contingency0; unspent expires no carry-over',
 'approval':'owner approved UG19 cap19 only 2026-12-22 09:55 IST; offline14-ug REPORT exact decks/gates/stop contingency0; F6 FAIL retained PhaseB147 HOLD limits500/500/50'}
R=json.load(open(RESULTS)) if os.path.exists(RESULTS) else {}
def save():
 json.dump(led,open(LEDGER,'w'),indent=1); json.dump(R,open(RESULTS,'w'),indent=1)
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(65536),b''): h.update(b)
 return h.hexdigest()
def body_for(name,subj,ckey,vinj,tol):
 corner,kw=A.CORNERS[ckey]
 body=A.sc_body(name,A.VAR[subj],corner,1.0,vinj*1e-3,**kw)
 opts={'TOL1':'.options reltol=1e-5 abstol=1e-12 vntol=1e-7\n','GEART2':'.options reltol=3e-6 abstol=3e-13 vntol=3e-8 method=gear\n','GEART1':'.options reltol=1e-5 abstol=1e-12 vntol=1e-7 method=gear\n'}[tol]
 maxstep='0.05n' if tol=='GEART2' else '0.1n'
 # insert options after temp line if present else after .lib line
 lines=body.splitlines(True); idx=None
 for i,l in enumerate(lines):
  if l.startswith('.options temp='): idx=i+1; break
 if idx is None:
  for i,l in enumerate(lines):
   if l.startswith('.lib '): idx=i+1; break
 assert idx is not None
 lines.insert(idx,opts); body=''.join(lines)
 assert '.tran 0.5n 3.9432e-05 0 0.5n uic' in body
 body=body.replace('.tran 0.5n 3.9432e-05 0 0.5n uic',f'.tran 0.5n 3.9432e-05 0 {maxstep} uic')
 return body
def ref_for(subj,ckey,vinj):
 # archived counterpart same subj/corner (any vinj) for whitelist diff
 cands=[f'a_inj_{subj}_{ckey}_ip1.spice',f'a_inj_{subj}_{ckey}_im1.spice']
 for c in cands:
  p=os.path.join(MISSION,'continuous-b-v2-exec','decks',c)
  if os.path.exists(p): return p
 p=os.path.join(MISSION,'continuous-b-triple-exec','decks',f'p1_sc_{subj}_{ckey}_a10.spice')
 assert os.path.exists(p),p; return p
def selfcheck():
 checks=[]
 for n,name,subj,ckey,vinj,tol,stage in PLAN:
  body=body_for(name,subj,ckey,vinj,tol); refp=ref_for(subj,ckey,vinj); ref=open(refp).read()
  diff=[l for l in difflib.unified_diff(ref.splitlines(),body.splitlines(),lineterm='') if l[:1] in '+-' and not l.startswith(('+++','---'))]
  ok_new=('+* amp=','+Vinj ','+Xota inp_ota','+write ','+tol_','+u_','+ug_','+.options reltol','+.tran ')
  ok_old=('-* amp=','-Vinj ','-Xota ','-write ','-a_inj_','-p1_sc_','-.tran ')
  bad=[l for l in diff if not (l.startswith(ok_new) or l.startswith(ok_old))]
  checks.append({'deck':name,'ref':os.path.relpath(refp,MISSION),'diff_lines':diff,'unexpected':bad})
  print(f'T0 selfcheck {name} vs {os.path.basename(refp)} diff={len(diff)} unexpected={bad}',flush=True)
  if bad: raise SystemExit(f'T0 STOP {name} {bad}; 0 spent')
 # reused cap8 deck7 hash verify vs its manifest
 man={}
 for line in open(os.path.join(MISSION,'continuous-r-diagnostic-cap8-exec','MANIFEST.sha256')):
  if line.strip(): h,p=line.split(None,1); man[p.strip().lstrip('./')]=h
 for rel in ('decks/diag_F5_hot_im05_tight.spice','decks/diag_F5_hot_im05_tight.raw','results.json'):
  actual=sha(os.path.join(MISSION,'continuous-r-diagnostic-cap8-exec',rel))
  ok=man.get(rel)==actual
  print(f'T0 reused hash {rel} manifest_match={ok}',flush=True)
  if not ok: raise SystemExit(f'T0 STOP reused hash {rel}; 0 spent')
 man19={}
 for line in open(os.path.join(MISSION,'continuous-t19-exec','MANIFEST.sha256')):
  if line.strip(): h,p2=line.split(None,1); man19[p2.strip().lstrip('./')]=h
 for rel in ('decks/tol_F5_hot_base.spice','decks/tol_F5_hot_base.raw','decks/tol_F5_hot_ip05.spice','decks/tol_F5_hot_ip05.raw','results.json'):
  actual=sha(os.path.join(MISSION,'continuous-t19-exec',rel)); ok=man19.get(rel)==actual
  print(f'U0 reused T19 hash {rel} manifest_match={ok}',flush=True)
  if not ok: raise SystemExit(f'U0 STOP reused T19 hash {rel}; 0 spent')
 import subprocess as _sp
 ver=_sp.run([H.NGSPICE,'--version'],capture_output=True,text=True).stdout
 print('U0 ngspice version:',[l for l in ver.splitlines() if 'ngspice-' in l],flush=True)
 if 'ngspice-42' not in ver: raise SystemExit('U0 STOP ngspice version mismatch; 0 spent')
 return checks
def extract(name):
 names,rows=H.read_raw(os.path.join(DECKS,name+'.raw'))
 assert 'v(out)' in names, names
 tt=rows[:,0]; outv=rows[:,names.index('v(out)')]
 out={}; T=3286e-9
 for tag,dt in (('sample',530),('mid',1500),('long',2500)):
  vals=np.interp([k*T+(610+dt)*1e-9 for k in range(12)],tt,outv)
  out[f'out_{tag}_v']=[float(x) for x in vals]; out[f'e_{tag}_uv']=A.e_steps(vals,1.0)
 tail=[out['e_long_uv'][j]-out['e_mid_uv'][j] for j in range(8)]
 return dict(D_uv=float(max(abs(a-b) for a,b in zip(out['e_sample_uv'],out['e_long_uv']))),
  tail_uv=[float(x) for x in tail],tail_absmax_uv=float(max(abs(x) for x in tail)),
  dxmax_long_uv=float(max(abs(x) for x in out['e_long_uv'])),
  dxmax_sample_uv=float(max(abs(x) for x in out['e_sample_uv'])),raw_columns=list(names),**out)
def run_one(n,name,subj,ckey,vinj,tol,stage):
 if led['counts']['total']>=CAP: raise SystemExit('STOP cap19')
 led['counts']['total']+=1
 entry={'n':led['counts']['total'],'plan_n':n,'name':name,'status':'running','t_start':time.time()}
 led['entries'].append(entry); save()
 print(f"[cap {led['counts']['total']}/19] {name} {tol}",flush=True)
 body=body_for(name,subj,ckey,vinj,tol)
 p=os.path.join(DECKS,name+'.spice'); open(p,'w').write(body)
 t0=time.time()
 try:
  r=subprocess.run([H.NGSPICE,'-b',p],cwd=DECKS,capture_output=True,text=True,timeout=300)
  log=r.stdout+r.stderr; rc=r.returncode
 except subprocess.TimeoutExpired as ex:
  log=((ex.stdout or b'').decode(errors='replace') if isinstance(ex.stdout,bytes) else (ex.stdout or ''))+'\nTIMEOUT\n'; rc='timeout'
 open(os.path.join(LOGS,name+'.log'),'w').write(log)
 entry['status']='done'; entry['rc']=rc; entry['wall_s']=round(time.time()-t0,3); save()
 base=dict(subj=subj,corner=ckey,vinj_mv=vinj,tol=tol,stage=stage,rc=rc,wall_s=entry['wall_s'],deck_sha256=sha(p))
 if rc!=0: return dict(error=f'ngspice rc={rc}',**base)
 try: return dict(**base,**extract(name))
 except Exception as e: return dict(error=f'extraction {type(e).__name__}: {e}',**base)
SGN=A.SGN
def pair_row(subj,ckey,d,base_name,plus_name,minus):
 # minus: deck dict (may be reused)
 eb=R['decks'][base_name]['e_long_uv']; ep=R['decks'][plus_name]['e_long_uv']; em=minus['e_long_uv']
 kj=[SGN[j]*(ep[j]-em[j])/(2*d) for j in range(8)]
 k=statistics.mean(kj); kev=statistics.mean(kj[0::2]); kod=statistics.mean(kj[1::2])
 mid=[(ep[j]+em[j])/2-eb[j] for j in range(8)]; mmax=max(abs(x) for x in mid)
 vos=BV2['phaseA_reused'][f'{subj}_{ckey}']['vos_fol_mv']
 def q(e,v,kk): return max(abs(e[j]-SGN[j]*kk*v) for j in range(8))
 qb=q(eb,vos,k); qp=q(ep,vos+d,k); qm=q(em,vos-d,k)
 arch=BV2['phaseA_K_rows'].get(f'{subj}_{ckey}')
 row=dict(subj=subj,corner=ckey,d_mv=d,vos_fol_mv=vos,e_base_uv=eb,e_plus_uv=ep,e_minus_uv=em,
  K_j_uv_per_mv=kj,K_row_uv_per_mv=k,K_even_mean=kev,K_odd_mean=kod,
  F1_within_even_range_pct=A.rng_pct(kj[0::2]),F1_within_odd_range_pct=A.rng_pct(kj[1::2]),
  pooled_range_pct=A.rng_pct(kj),midpoint_resid_uv=mid,m_max_uv=mmax,
  Q_uv=qb,Q_shift_plus_uv=qp,Q_shift_minus_uv=qm,F5_shiftedQ_metric_uv=max(abs(qp-qb),abs(qm-qb)),
  K_archived_uv_per_mv=(arch['K_row_uv_per_mv'] if arch else None),
  Q_archivedK_uv=(q(eb,vos,arch['K_row_uv_per_mv']) if arch else None),
  Q_nominalK_uv=q(eb,vos,A.K_NOM))
 if ckey in VOS_GATE:
  vg=VOS_GATE[ckey]; tail=max(R['decks'][plus_name]['tail_absmax_uv'],minus['tail_absmax_uv'])
  row.update(vos_gate_mv=vg,F2_parity_contrib_uv=abs(kev-kod)/2*vg,
   E_comb_uv=max(abs(x-k) for x in kj)*vg+mmax*(vg/d)**2+tail,
   E_comb_terms=dict(Kdev=max(abs(x-k) for x in kj)*vg,curvature=mmax*(vg/d)**2,tail=tail),
   extrapolated=bool(vg>d+1e-9))
 return row
def _cmp(a,b):
 return dict(e_diff_uv=[a['e_long_uv'][j]-b['e_long_uv'][j] for j in range(8)],
  e_absmax_uv=max(abs(a['e_long_uv'][j]-b['e_long_uv'][j]) for j in range(8)),
  D_diff_uv=abs(a['D_uv']-b['D_uv']),tail_diff_uv=abs(a['tail_absmax_uv']-b['tail_absmax_uv']))
def _ug1_ok(v): return v['e_absmax_uv']<=5 and v['D_diff_uv']<=5 and v['tail_diff_uv']<=5
def gate_UG1_partial():
 # after deck2: F5_hot both gear bundles vs reused cap8 trap TOL1
 g=R.setdefault('gates',{}); fails=[]
 t=dict(limit_uv=5,
  F5_hot_gearT2_vs_cap8trapTOL1=_cmp(R['decks']['ug_F5_hot_im05_gearT2'],REUSED),
  F5_hot_gearT1_vs_cap8trapTOL1=_cmp(R['decks']['ug_F5_hot_im05_gearT1'],REUSED))
 t['verdict']='PASS' if all(_ug1_ok(t[k]) for k in t if k.startswith('F5')) else 'FAIL'
 g['UG1_partial_F5hot']=t
 if t['verdict']=='FAIL': fails.append(f"UG1 partial F5_hot FAIL {t}")
 return fails
def gate_TA():
 g=R.setdefault('gates',{}); fails=[]
 t=dict(limit_uv=5,
  F5_hot_gearT2_vs_cap8trapTOL1=_cmp(R['decks']['ug_F5_hot_im05_gearT2'],REUSED),
  F5_hot_gearT1_vs_cap8trapTOL1=_cmp(R['decks']['ug_F5_hot_im05_gearT1'],REUSED),
  C05_cold_gearT2_vs_trapTOL1=_cmp(R['decks']['ug_C05_cold_base_gearT2'],R['decks']['ug_C05_cold_base_tol1']),
  C05_cold_gearT1_vs_trapTOL1=_cmp(R['decks']['ug_C05_cold_base_gearT1'],R['decks']['ug_C05_cold_base_tol1']))
 t['verdict']='PASS' if all(_ug1_ok(v) for k,v in t.items() if isinstance(v,dict)) else 'FAIL'
 g['UG1_cross_method']=t
 if t['verdict']=='FAIL': fails.append(f"UG1 cross-method FAIL {t}")
 row=pair_row('F5','hot',0.5,'tol_F5_hot_base','tol_F5_hot_ip05',REUSED)
 R.setdefault('rows',{})['F5_hot_TOL1']=row
 t2=dict(m_max_uv=row['m_max_uv'],m_limit_uv=5,Q_uv=row['Q_uv'],Q_archivedK_uv=row['Q_archivedK_uv'],
  verdict='PASS' if row['m_max_uv']<=5 and row['Q_uv']>500 else 'FAIL')
 g['UG2_control_shift']=t2
 if t2['verdict']=='FAIL': fails.append(f"UG2 F5_hot m_max={row['m_max_uv']:.3f} Q={row['Q_uv']:.2f} FAIL")
 return fails
def gate_T3():
 g=R.setdefault('gates',{}); fails=[]; details={}
 for ckey,d,bn,pn,mn in [('tt',1.493502,'ug_C05_tt_base','ug_C05_tt_ip1494','ug_C05_tt_im1494'),
                         ('cold',2.256561,'ug_C05_cold_base_tol1','ug_C05_cold_ip2257','ug_C05_cold_im2257')]:
  row=pair_row('C05',ckey,d,bn,pn,R['decks'][mn]); R['rows'][f'C05_{ckey}_TOL1']=row
  checks=dict(F1_even=row['F1_within_even_range_pct']<=5,F1_odd=row['F1_within_odd_range_pct']<=5,
   F2=row['F2_parity_contrib_uv']<=50,m_max=row['m_max_uv']<=5,F5=row['F5_shiftedQ_metric_uv']<=50,
   E_comb=row['E_comb_uv']<=50,Q=row['Q_uv']<=500,
   D=all(R['decks'][x]['D_uv']<=500 for x in (bn,pn,mn)),
   tail=all(R['decks'][x]['tail_absmax_uv']<=50 for x in (bn,pn,mn)))
  details[ckey]=dict(checks=checks,verdict='PASS' if all(checks.values()) else 'FAIL',
   F1_even_pct=row['F1_within_even_range_pct'],F1_odd_pct=row['F1_within_odd_range_pct'],
   F2_uv=row['F2_parity_contrib_uv'],m_max_uv=row['m_max_uv'],F5_uv=row['F5_shiftedQ_metric_uv'],
   E_comb_uv=row['E_comb_uv'],Q_uv=row['Q_uv'],K_row=row['K_row_uv_per_mv'])
  if details[ckey]['verdict']=='FAIL': fails.append(f"UG3 C05_{ckey} FAIL {details[ckey]}")
 g['UG3_gated_C05']=dict(rows=details,verdict='PASS' if not fails else 'FAIL')
 return fails
def gate_T4():
 g=R.setdefault('gates',{}); fails=[]; details={}
 # candB_tt diagnostic
 row=pair_row('candB','tt',0.5,'ug_candB_tt_base','ug_candB_tt_ip05',R['decks']['ug_candB_tt_im05'])
 R['rows']['candB_tt_TOL1_diagnostic']=row; details['candB_tt_diagnostic']=dict(
  F1_even_pct=row['F1_within_even_range_pct'],F1_odd_pct=row['F1_within_odd_range_pct'],
  pooled_pct=row['pooled_range_pct'],m_max_uv=row['m_max_uv'],Q_uv=row['Q_uv'],gated=False)
 # F5_tt holdout
 row=pair_row('F5','tt',1.0,'ug_F5_tt_base','ug_F5_tt_ip1',R['decks']['ug_F5_tt_im1'])
 R['rows']['F5_tt_TOL1_holdout']=row
 ok=row['F1_within_even_range_pct']<=5 and row['F1_within_odd_range_pct']<=5 and row['m_max_uv']<=5
 details['F5_tt_holdout']=dict(F1_even_pct=row['F1_within_even_range_pct'],F1_odd_pct=row['F1_within_odd_range_pct'],
  m_max_uv=row['m_max_uv'],Q_uv=row['Q_uv'],verdict='PASS' if ok else 'FAIL')
 if not ok: fails.append(f"UG4 F5_tt holdout FAIL {details['F5_tt_holdout']}")
 for subj,ckey,bn,must in [('F5','cold','ug_F5_cold_base','PASS'),('candB','cold','ug_candB_cold_base','PASS'),('candB','hot','ug_candB_hot_base','FAIL')]:
  e=R['decks'][bn]['e_long_uv']; vos=BV2['phaseA_reused'][f'{subj}_{ckey}']['vos_fol_mv']
  karch=BV2['phaseA_K_rows'][f'{subj}_{ckey}']['K_row_uv_per_mv']
  Q=max(abs(e[j]-SGN[j]*karch*vos) for j in range(8))
  Qnom=max(abs(e[j]-SGN[j]*A.K_NOM*vos) for j in range(8))
  ok=(Q<=500) if must=='PASS' else (Q>500)
  details[f'{subj}_{ckey}']=dict(Q_archivedK_uv=Q,Q_nominalK_uv=Qnom,vos_fol_mv=vos,K_archived=karch,
   must=must,verdict='PASS' if ok else 'FAIL',D_uv=R['decks'][bn]['D_uv'],tail_uv=R['decks'][bn]['tail_absmax_uv'])
  if not ok: fails.append(f"UG4 {subj}_{ckey} Q={Q:.2f} must-{must} FAIL")
 g['UG4_controls_holdout']=dict(rows=details,verdict='PASS' if not fails else 'FAIL')
 return fails
def main():
 checks=selfcheck()
 R.setdefault('phase0',dict(approval=led['approval'],cap=CAP,contingency=0,
  plan=[list(p) for p in PLAN],selfcheck=[{k:c[k] for k in ('deck','ref','unexpected')} for c in checks],
  hashes=dict(proposal_report_sha256=sha(os.path.join(MISSION,'continuous-offline14-ug','REPORT.md')),
   proposal_json_sha256=sha(os.path.join(MISSION,'continuous-offline14-ug','proposal.json')),
   run_aprime_sha256=sha(os.path.join(MISSION,'continuous-r-phase-a-prime-exec','scripts','run_aprime.py')),
   cap8_results_sha256=sha(os.path.join(MISSION,'continuous-r-diagnostic-cap8-exec','results.json')),
   cap8_tight_deck_sha256=sha(os.path.join(MISSION,'continuous-r-diagnostic-cap8-exec','decks','diag_F5_hot_im05_tight.spice')),
   cap8_tight_raw_sha256=sha(os.path.join(MISSION,'continuous-r-diagnostic-cap8-exec','decks','diag_F5_hot_im05_tight.raw')),
   bv2_results_sha256=sha(os.path.join(MISSION,'continuous-b-v2-exec','results.json'))),
  reused_cap8_deck7=dict(e_long_uv=REUSED['e_long_uv'],D_uv=REUSED['D_uv'],tail_absmax_uv=REUSED['tail_absmax_uv']),
  retained='F6 FAIL retained; PhaseB147 HOLD whatever UG19 outcome; adoption/architecture/freeze HOLD; F5 preferred research candB fallback; fnoicor1/20mV/tt sigma FAIL retained; PPA unchanged die3.3 logic1.037 SRAM3.109 AFE4.77mW FW14718 CPA unknown'))
 R.setdefault('decks',{}); R.setdefault('gates',{}); R.setdefault('rows',{})
 _t19=json.load(open(os.path.join(MISSION,'continuous-t19-exec','results.json')))
 for _n in ('tol_F5_hot_base','tol_F5_hot_ip05'):
  R['decks'].setdefault(_n,dict(_t19['decks'][_n],reused_from='continuous-t19-exec',spend=0))
 save()
 if R.get('stopped'): print('already stopped',R['stopped']); return
 stopping=[]
 for n,name,subj,ckey,vinj,tol,stage in PLAN:
  if name in R['decks'] and 'error' not in R['decks'][name]:
   print(name,'already done skip no re-spend',flush=True)
  elif name in R['decks']:
   stopping=[f"{name}: prior error {R['decks'][name]['error']} STOP no retry"]; break
  else:
   R['decks'][name]=run_one(n,name,subj,ckey,vinj,tol,stage); save()
   d=R['decks'][name]
   print(' done',name,'ERROR '+d['error'] if 'error' in d else f"e_long={[round(x,2) for x in d['e_long_uv']]} D={d['D_uv']:.2f} tail={d['tail_absmax_uv']:.2f} wall={d['wall_s']}",flush=True)
   # record gear maxord/default from log if present
   log=open(os.path.join(LOGS,name+'.log')).read()
   mo=[l.strip() for l in log.splitlines() if 'maxord' in l.lower() or 'method' in l.lower()]
   R['decks'][name]['log_method_lines']=mo[:10]; save()
  d=R['decks'][name]
  if 'error' in d: stopping=[f"{name}: {d['error']} STOP contingency0"]; break
  if n==2:
   stopping=gate_UG1_partial(); save(); print('UG1 partial',json.dumps(R['gates']['UG1_partial_F5hot'],indent=1),flush=True)
   if stopping: break
  if n==5:
   stopping=gate_TA(); save(); print('UG1/UG2',json.dumps({k:R['gates'][k] for k in ('UG1_cross_method','UG2_control_shift')},indent=1),flush=True)
   if stopping: break
  if n==10:
   stopping=gate_T3(); save(); print('UG3',json.dumps(R['gates']['UG3_gated_C05'],indent=1),flush=True)
   if stopping: break
  if n==19:
   stopping=gate_T4(); save(); print('UG4',json.dumps(R['gates']['UG4_controls_holdout'],indent=1),flush=True)
 if stopping: R['stopped']=stopping
 complete=all(p[1] in R['decks'] and 'error' not in R['decks'][p[1]] for p in PLAN)
 R['gate']=dict(verdict='PASS' if complete and not stopping else 'FAIL',complete_planned=complete,bundles='UG-T2 gear TOL2 + UG-T1 gear TOL1 vs trap TOL1',
  stopping_failures=stopping,spent=led['counts']['total'],cap=CAP,expired_unspent=CAP-led['counts']['total'],
  gates={k:v.get('verdict') for k,v in R['gates'].items()},
  phaseB147='HOLD; fresh owner decision required even if UG19 PASS stating cross-method fence and trap TOL-2 never converged, re-priced TOL1',
  claim_if_pass='C05 tt/cold gated extraction at TOL1 only; hot/candB/F5 MC unclaimed',
  retained=R['phase0']['retained'])
 save(); print('GATE',json.dumps(R['gate'],indent=1),flush=True)
if __name__=='__main__': main()
