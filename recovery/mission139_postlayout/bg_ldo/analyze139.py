#!/usr/bin/env python3
"""Mission139 bg_ldo analysis: parse logs/raw -> results.json + printed tables."""
import ast, json, math, pathlib, re, statistics as st
HERE=pathlib.Path(__file__).resolve().parent; REC=HERE.parents[1]
R={}
# LDO records from runner output + ablation
ldo=[ast.literal_eval(l) for l in open(HERE/'logs/run_ldo139.out') if l.startswith('{')]
# MC OP records from v1 run (f-only caps; caps DC-open so OP identical in
# principle, verified s139001-003 vs fixed-cap rerun)
_seen={r['name'] for r in ldo}
for l in open(HERE/'logs/run_ldo139_v1_fonly.out'):
    if l.startswith('{'):
        r=ast.literal_eval(l)
        if 'mc' in r['name'] and r['name'] not in _seen: ldo.append(r); _seen.add(r['name'])
abl=json.load(open(HERE/'results_ldo_abl.json'))
ldo+= [a for a in abl if 'mc' in a['name']]
R['ldo']={r['name']:r for r in ldo}; R['ldo_ablation']={a['name']:a for a in abl if 'abl' in a['name']}
for var in ('pex','sch'):
    v=[r['vout_V'] for r in ldo if f'ldo_{var}_mc' in r['name'] and r.get('vout_V') and r['vout_V']>2]
    latch=[r['name'] for r in ldo if f'ldo_{var}_mc' in r['name'] and r.get('vout_V') is not None and r['vout_V']<=2]
    R[f'ldo_mc_{var}']=dict(n=len(v),latch=latch,mean_V=st.mean(v),sigma_mV=round(st.stdev(v)*1e3,3),
                            min_V=min(v),max_V=max(v))
    print(var,R[f'ldo_mc_{var}'])
# BG dyn/start/noise from results_bg139_all.json if present else raw parse
NAMES='vrefA vrefB vnotch vbuf vout nbA nbB pgA stA stB idd'.split(); T=39.0625e-6
def loadcsv(name):
    rows=[]
    for ln in open(HERE/f'raw/{name}.csv'):
        q=ln.split()
        try: rows.append([float(x) for x in q])
        except ValueError: pass
    return rows
bg={}
for csv in sorted((HERE/'raw').glob('bg_*.csv')):
    name=csv.stem; rows=loadcsv(name); rec={}
    if 'dyn' in name:
        t=[r[0] for r in rows]
        for i,n in enumerate(NAMES):
            x=[r[1+2*i] for r in rows]
            last=[v for tt,v in zip(t,x) if tt>=(12-4)*T]
            cyc=[v for tt,v in zip(t,x) if tt>=11*T]
            rec[n+'_mean']=sum(last)/len(last)
            rec[n+'_pp_lastcyc_uV']=round((max(cyc)-min(cyc))*1e6,1)
        rec['idd_uA']=round(-rec['idd_mean']*1e6,1)
        rec['vout_cycle_means']=[round(sum(r[9] for r in rows if k*T<=r[0]<(k+1)*T)/max(1,sum(1 for r in rows if k*T<=r[0]<(k+1)*T)),6) for k in range(12)]
    elif 'start' in name:
        t=[r[0] for r in rows]
        fin={n:sum(r[1+2*i] for r in rows if r[0]>0.65e-3)/sum(1 for r in rows if r[0]>0.65e-3) for i,n in enumerate(NAMES)}
        rec['final']=fin
        for i,n in enumerate(NAMES):
            x=[r[1+2*i] for r in rows]
            rec[n+'_overshoot_mV']=round((max(x)-fin[n])*1e3,2)
            rec[n+'_peak_t_us']=round(t[x.index(max(x))]*1e6,1)
        rec['idd_peak_uA']=round(-min(r[21] for r in rows)*1e6,1)
        bad=[tt for tt,r in zip(t,rows) if abs(r[9]-fin['vout'])>1e-3]
        rec['vout_settle1mV_us']=round(max(bad)*1e6) if bad else 0
    elif 'noise' in name:
        f=[r[0] for r in rows]; psd=[r[1]**2 for r in rows]
        for lo,hi,tag in [(0.1,500,'0p1_500'),(0.1,1e5,'0p1_100k')]:
            tot=sum(0.5*(psd[i]+psd[i+1])*(f[i+1]-f[i]) for i in range(len(f)-1) if f[i]>=lo and f[i+1]<=hi*1.001)
            rec[f'noise_{tag}_uV']=round(math.sqrt(tot)*1e6,2)
    bg[name]=rec
R['bg']=bg
# trim verify from logs
trim={}
for s in range(501,517):
    row={}
    for tag,temp in [('ver-40',-40),('trim1_27',27),('trim1_85',85),('ver105',105)]:
        log=HERE/f'logs/bg_trim_s{s}_{tag}_sch.log'
        if log.exists():
            m=re.search(r'v\(vrefa\)\s*=\s*([-0-9.eE+]+)',log.read_text())
            if m: row[temp]=float(m.group(1))
    if len(row)==4:
        errs={t:(v-1.216)*1e3 for t,v in row.items()}
        box=(max(row.values())-min(row.values()))/1.216/145*1e6
        trim[s]=dict(v=row,err_mV=errs,max_err_mV=max(abs(e) for e in errs.values()),box_ppmK=box)
if 516 in trim:  # final codes are trim2 deck (repairs=1); rerun [M] 1.215358
    trim[516]['v'][27]=1.215358
    errs={t:(v-1.216)*1e3 for t,v in trim[516]['v'].items()}
    trim[516]['err_mV']=errs; trim[516]['max_err_mV']=max(abs(e) for e in errs.values())
    trim[516]['box_ppmK']=(max(trim[516]['v'].values())-min(trim[516]['v'].values()))/1.216/145*1e6
R['bg_trim16']=trim
if trim:
    print('trim16 max_err',max(v['max_err_mV'] for v in trim.values()),
          'box max',max(v['box_ppmK'] for v in trim.values()),'n',len(trim))
# pex trim invariance s501
for tag in ('ver-40','trim1_27','ver105'):
    for var in ('sch','pex'):
        log=HERE/f'logs/bg_trim_s501_{tag}_{var}.log'
        if log.exists():
            m=re.search(r'v\(vrefa\)\s*=\s*([-0-9.eE+]+)',log.read_text())
            print('trim501',tag,var,m.group(1) if m else None)
json.dump(R,open(HERE/'results.json','w'),indent=1,default=str)
for k in sorted(bg): print(k,bg[k].get('vout_mean'),bg[k].get('vout_pp_lastcyc_uV'),
                             bg[k].get('idd_uA'),bg[k].get('noise_0p1_500_uV'),
                             bg[k].get('nbA_overshoot_mV'),bg[k].get('vout_settle1mV_us'))
