#!/usr/bin/env python3
"""Mission139 BG x2 post-layout: dyn112_x2 decks + Magic136 PEX caps.
Dynamic 9 PVT, startup 9 PVT (1.2ms), static noise x2 frozen + x1 chosen
anchor/A-side-PEX, trim verify 16 seeds (glob tt 501-516) rerun.
Usage: run_bg139.py [dyn|start|noise|trim|all]"""
import json, math, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE=pathlib.Path(__file__).resolve().parent; REC=HERE.parents[1]
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
PHASE=sys.argv[1] if len(sys.argv)>1 else "all"
CORNERS=[f"{c}{t}" for c in ("tt","ss","ff") for t in (-40,27,105)]
VECS='v(vrefA) v(vrefB) v(vnotch) v(vbuf) v(vout) v(xbgA.nb) v(xbgB.nb) v(xbgA.pg) v(xbgA.st) v(xbgB.st) i(vdd)'
NAMES='vrefA vrefB vnotch vbuf vout nbA nbB pgA stA stB idd'.split()
FROZEN={'ph1':0,'ph2':3.3,'ph3':3.3,'sch':3.3,'schb':0,'cks1':3.3,'cksb1':0,'cks2':0,
 'cksb2':3.3,'cks3':0,'cksb3':3.3,'cksh':3.3,'ckshb':0,'bch':3.3,'bchb':0,
 'ckq1':3.3,'ckqb1':0,'ckq2':0,'ckqb2':3.3,'ckqh':3.3,'ckqhb':0}
NODESET=('.nodeset v(xbgA.st)=0.05 v(xbgA.stb)=3.3 v(xbgB.st)=0.05 v(xbgB.stb)=3.3 '
 'v(xbgA.nb)=0.9 v(xbgB.nb)=0.9 v(xbgA.vbc)=1.52 v(xbgB.vbc)=1.52 v(xbgA.nn)=0.67 '
 'v(xbgB.nn)=0.67 v(vnotch)=1.216 v(vbuf)=1.216 v(vout)=1.216 v(xbgA.nt1)=0.71 '
 'v(xbgA.nt2)=0.71 v(xbgB.nt1)=0.71 v(xbgB.nt2)=0.71')
PEX=f".include {HERE}/pex_bg136.spice"

def body112(corner):
    base=(REC/f'mission112_dynshift/decks/dyn112_x2_{corner}.spice').read_text().splitlines()
    out=[]; skip=False
    for l in base[1:]:
        if l.startswith('.control'): skip=True
        if not skip: out.append(l)
    return out

def make_dyn(corner,variant):
    name=f"bg_dyn_{corner}_{variant}"
    caps=[PEX] if variant=='pex' else ['* schematic control']
    b=[l.replace('1.207','1.2164') if l.startswith('.ic') else l for l in body112(corner)]
    deck=[f'm139_{name}']+b+[NODESET]+caps+[
      '.control','op','print v(vrefA) v(vrefB) i(vdd)',
      'tran 100n 0.00046875 0 100n',
      f'wrdata {HERE}/raw/{name}.csv {VECS}','.endc','.end']
    return name,'\n'.join(deck)+'\n'

def make_start(corner,variant):
    name=f"bg_start_{corner}_{variant}"
    ub=[]
    for l in body112(corner):
        if l=='Vdd vdd 0 3.3': ub.append('Vdd vdd 0 PWL(0 0 10u 3.3)')
        elif l.startswith('.ic'): continue
        else: ub.append(l)
    caps=[PEX] if variant=='pex' else ['* schematic control']
    deck=[f'm139_{name}']+ub+caps+[
      '.control','tran 200n 0.0008 0 200n',
      f'wrdata {HERE}/raw/{name}.csv {VECS}','.endc','.end']
    return name,'\n'.join(deck)+'\n'

def make_noise_x2(corner,variant,fnoicor):
    name=f"bg_noise_x2_{corner}_{variant}_f{fnoicor}"
    sb=[]
    for l in body112(corner):
        m=re.match(r'(V\S+) (\S+) 0 PULSE\(.*\)',l)
        if m and m.group(2) in FROZEN: sb.append(f'{m.group(1)} {m.group(2)} 0 {FROZEN[m.group(2)]}')
        elif l.startswith('.ic'): continue
        elif l.startswith('.param fnoicor'): sb.append(f'.param fnoicor={fnoicor}')
        elif l=='Vdd vdd 0 3.3': sb.append('Vdd vdd 0 3.3 AC 1')
        else: sb.append(l)
    caps=[PEX] if variant=='pex' else ['* schematic control']
    deck=[f'm139_{name}']+sb+[NODESET]+caps+[
      '.control','op','print v(vrefA) v(vrefB) v(vout) i(vdd)',
      'noise v(vout) Vdd dec 25 0.1 1meg','setplot noise1',
      f'wrdata {HERE}/raw/{name}.csv onoise_spectrum','.endc','.end']
    return name,'\n'.join(deck)+'\n'

def a_side_caps():
    lines=[]
    for l in open(HERE/'pex_bg136.spice'):
        if not l.startswith('Cp'): continue
        p=l.split(); a,b=p[1],p[2]
        def aside(n): return n in('vdd','0','vrefA','ibpA','ibnA','icp1A','icn2A','ph1','ph2','ph3','sch','schb') or n.startswith(('xbgA.','xdacA.','xptatA.')) or re.fullmatch(r'[st]A\d|[st]Ab\d',n)
        if aside(a) and aside(b): lines.append(l.strip())
    return lines

def make_noise_x1(corner,variant,fnoicor):
    # Mission109 chosen x1 deck (bg104 core) anchor; pex = A-side caps only
    name=f"bg_noise_x1chosen_{corner}_{variant}_f{fnoicor}"
    src=(REC/f'mission109_dac_flicker/decks/bg_x1_chosen_{corner}.spice').read_text()
    src=src.replace(src.splitlines()[0],f'm139_{name}',1)
    src=re.sub(r'\.param fnoicor=\d',f'.param fnoicor={fnoicor}',src)
    src=src.replace('mission109_dac_flicker/src/quiet_','mission106_dynres/src/quiet_')
    src=re.sub(r'wrdata \S+',f'wrdata {HERE}/raw/{name}.csv',src)
    if variant=='pex':
        src=src.replace('.control','\n'.join(a_side_caps())+'\n.control',1)
    return name,src

def make_trim(seed,temp,variant='sch'):
    # rerun Mission112 frozen-trim verify deck (glob tt); pex adds A-side caps
    tag={-40:'ver-40',27:'trim1_27',85:'trim1_85',105:'ver105'}[temp]
    name=f"bg_trim_s{seed}_{tag}_{variant}"
    src=(REC/f'mission112_dynshift/decks/trim111_glob_tt_s{seed}_{tag}.spice').read_text()
    src=src.replace(src.splitlines()[0],f'm139_{name}',1)
    if variant=='pex':
        src=src.replace('.control','\n'.join(a_side_caps())+'\n.control',1)
    return name,src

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
    for key,pat in [('vrefA_op',r'v\(vrefA\)\s*=\s*([-0-9.eE+]+)'),
                    ('vout_op',r'v\(vout\)\s*=\s*([-0-9.eE+]+)'),
                    ('idd_op',r'i\(vdd\)\s*=\s*([-0-9.eE+]+)')]:
        m=re.search(pat,out); rec[key]=float(m.group(1)) if m else None
    csv=HERE/f'raw/{name}.csv'; rows=[]
    if csv.exists():
        for ln in csv.read_text().splitlines():
            q=ln.split()
            try: rows.append([float(x) for x in q])
            except ValueError: pass
    T=39.0625e-6
    if 'dyn' in name and rows:
        t=[r[0] for r in rows]
        for i,n in enumerate(NAMES):
            x=[r[1+2*i] for r in rows]
            last=[v for tt,v in zip(t,x) if tt>=(12-4)*T]
            cyc=[x[k] for k in range(len(x)) if t[k]>=(17)*T]
            rec[n+'_mean_last6']=sum(last)/len(last)
            rec[n+'_pp_lastcyc_uV']=round((max(cyc)-min(cyc))*1e6,1) if cyc else None
        rec['idd_uA']=round(-rec['idd_mean_last6']*1e6,1)
    elif 'start' in name and rows:
        t=[r[0] for r in rows]
        fin={n:sum(r[1+2*i] for r in rows if r[0]>0.65e-3)/max(1,sum(1 for r in rows if r[0]>0.65e-3)) for i,n in enumerate(NAMES)}
        rec['final']=fin
        for i,n in enumerate(NAMES):
            x=[r[1+2*i] for r in rows]
            rec[n+'_peak']=max(x); rec[n+'_overshoot_mV']=round((max(x)-fin[n])*1e3,2)
            rec[n+'_peak_t_us']=round(t[x.index(max(x))]*1e6,1)
        rec['idd_peak_uA']=round(-min(r[1+2*10] for r in rows)*1e6,1)
        bad=[tt for tt,r in zip(t,rows) if abs(r[1+2*4]-fin['vout'])>1e-3]
        rec['vout_settle1mV_us']=round(max(bad)*1e6) if bad else 0
    elif 'noise' in name and rows:
        f=[r[0] for r in rows]; psd=[r[1]**2 for r in rows]
        for lo,hi,tag in [(0.1,500,'0p1_500'),(0.1,1e5,'0p1_100k')]:
            tot=sum(0.5*(psd[i]+psd[i+1])*(f[i+1]-f[i]) for i in range(len(f)-1) if f[i]>=lo and f[i+1]<=hi*1.001)
            rec[f'noise_{tag}_uV']=round(math.sqrt(tot)*1e6,2)
    print(name,rec.get('vout_mean_last6'),rec.get('noise_0p1_500_uV'),rec.get('vrefA_op'),flush=True)
    return rec

JOBS=[]
if PHASE in('noise','all'):
    for c in ('tt27','ss105'):
        for v in ('pex','sch'):
            for f in (1,0): JOBS.append(make_noise_x2(c,v,f))
            JOBS.append(make_noise_x1(c,v,1))
    JOBS.append(make_noise_x1('tt27','sch',0))
if PHASE in('trim','all'):
    for s in range(501,517):
        for temp in (-40,27,85,105): JOBS.append(make_trim(s,temp))
    for temp in (-40,27,105): JOBS.append(make_trim(501,temp,'pex'))
if PHASE in('dyn','all'):
    for c in CORNERS: JOBS.append(make_dyn(c,'pex'))
    for c in ('tt27','ss105','ff-40'): JOBS.append(make_dyn(c,'sch'))
if PHASE in('start','all'):
    for c in ('tt27','ss105','ff-40','ss-40','ff105'): JOBS.append(make_start(c,'pex'))
    for c in ('tt27','ss105','ff-40'): JOBS.append(make_start(c,'sch'))
with ThreadPoolExecutor(max_workers=2) as ex:
    res=list(ex.map(run,JOBS))
out=HERE/f'results_bg139_{PHASE}.json'
if out.exists():
    old=json.load(open(out)); res=old+[r for r in res if r['name'] not in {o['name'] for o in old}]
json.dump(res,open(out,'w'),indent=1)
print('done',PHASE,len(res))
