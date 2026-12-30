#!/usr/bin/env python3
"""Mission140B BG x2 shield fix: dyn112_x2 decks + Magic140 PEX caps
+ explicit Cout140 2.032pF (MIM device, not in parasitic cap file).
Dyn 9 PVT pex, sch anchors tt27/ss105/ff-40, sch+cout tt27 control,
startup tt27/ss105/ff-40 pex + tt27 sch. Same decks/measurement as
Mission139 (12cyc, mean last 4cyc, pp last cyc)."""
import json, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE=pathlib.Path(__file__).resolve().parent; REC=HERE.parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
CORNERS=[f"{c}{t}" for c in ("tt","ss","ff") for t in (-40,27,105)]
VECS='v(vrefA) v(vrefB) v(vnotch) v(vbuf) v(vout) v(xbgA.nb) v(xbgB.nb) v(xbgA.pg) v(xbgA.st) v(xbgB.st) i(vdd)'
NAMES='vrefA vrefB vnotch vbuf vout nbA nbB pgA stA stB idd'.split()
NODESET=('.nodeset v(xbgA.st)=0.05 v(xbgA.stb)=3.3 v(xbgB.st)=0.05 v(xbgB.stb)=3.3 '
 'v(xbgA.nb)=0.9 v(xbgB.nb)=0.9 v(xbgA.vbc)=1.52 v(xbgB.vbc)=1.52 v(xbgA.nn)=0.67 '
 'v(xbgB.nn)=0.67 v(vnotch)=1.216 v(vbuf)=1.216 v(vout)=1.216 v(xbgA.nt1)=0.71 '
 'v(xbgA.nt2)=0.71 v(xbgB.nt1)=0.71 v(xbgB.nt2)=0.71')
PEX=[f".include {HERE}/pex_bg140.spice","Ccout140 vout 0 2.032p"]

def body112(corner):
    base=(REC/f'mission112_dynshift/decks/dyn112_x2_{corner}.spice').read_text().splitlines()
    out=[]; skip=False
    for l in base[1:]:
        if l.startswith('.control'): skip=True
        if not skip: out.append(l)
    return out

def make_dyn(corner,variant):
    name=f"bg140_dyn_{corner}_{variant}"
    caps=PEX if variant=='pex' else (["Ccout140 vout 0 2.032p"] if variant=='schcout' else ['* schematic control'])
    b=[l.replace('1.207','1.2164') if l.startswith('.ic') else l for l in body112(corner)]
    deck=[f'm140_{name}']+b+[NODESET]+caps+[
      '.control','op','print v(vrefA) v(vrefB) i(vdd)',
      'tran 100n 0.00046875 0 100n',
      f'wrdata {HERE}/raw/{name}.csv {VECS}','.endc','.end']
    return name,'\n'.join(deck)+'\n'

def make_start(corner,variant):
    name=f"bg140_start_{corner}_{variant}"
    ub=[]
    for l in body112(corner):
        if l=='Vdd vdd 0 3.3': ub.append('Vdd vdd 0 PWL(0 0 10u 3.3)')
        elif l.startswith('.ic'): continue
        else: ub.append(l)
    caps=PEX if variant=='pex' else ['* schematic control']
    deck=[f'm140_{name}']+ub+caps+[
      '.control','tran 200n 0.0008 0 200n',
      f'wrdata {HERE}/raw/{name}.csv {VECS}','.endc','.end']
    return name,'\n'.join(deck)+'\n'

def run(job):
    name,deck=job
    (HERE/f'decks/{name}.spice').write_text(deck)
    try:
        r=subprocess.run([NG,'-b',str(HERE/f'decks/{name}.spice')],capture_output=True,text=True,timeout=1800)
        out=r.stdout+r.stderr; rc=r.returncode
    except subprocess.TimeoutExpired:
        out='TIMEOUT'; rc=-1
    (HERE/f'logs/{name}.log').write_text(out)
    rec=dict(name=name,rc=rc)
    csv=HERE/f'raw/{name}.csv'; rows=[]
    if csv.exists():
        for ln in csv.read_text().splitlines():
            try: rows.append([float(x) for x in ln.split()])
            except ValueError: pass
    T=39.0625e-6
    if 'dyn' in name and rows:
        t=[r[0] for r in rows]
        for i,n in enumerate(NAMES):
            x=[r[1+2*i] for r in rows]
            last=[v for tt,v in zip(t,x) if tt>=(12-4)*T]
            cyc=[v for tt,v in zip(t,x) if tt>=11*T]
            rec[n+'_mean']=sum(last)/len(last)
            rec[n+'_pp_lastcyc_uV']=round((max(cyc)-min(cyc))*1e6,1)
        rec['idd_uA']=round(-rec['idd_mean']*1e6,1)
    elif 'start' in name and rows:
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
    print(name,rec.get('vout_mean'),rec.get('vout_pp_lastcyc_uV'),rec.get('idd_uA'),flush=True)
    return rec

if __name__=='__main__':
    JOBS=[make_dyn(c,'pex') for c in CORNERS]
    JOBS+=[make_dyn(c,'sch') for c in ('tt27','ss105','ff-40')]
    JOBS.append(make_dyn('tt27','schcout'))
    JOBS+=[make_start(c,'pex') for c in ('tt27','ss105','ff-40')]
    JOBS.append(make_start('tt27','sch'))
    with ThreadPoolExecutor(max_workers=2) as ex:
        res=list(ex.map(run,JOBS))
    json.dump(res,open(HERE/'results140.json','w'),indent=1)
    print('done',len(res))
