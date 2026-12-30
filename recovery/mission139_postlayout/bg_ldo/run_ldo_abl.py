#!/usr/bin/env python3
"""LDO139 follow-up: missing MC seed pair + PEX cap ablation tt27/ss105."""
import json, math, pathlib, re, subprocess
HERE=pathlib.Path(__file__).resolve().parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
jobs=[]
for v in ('pex','sch'):
    jobs.append(f'ldo_{v}_mc_tt27_s139022')
for abl in ('noga','nosupcoup','vssonly','nofb'):
    for c in ('tt27','ss105'):
        name=f'ldo_abl_{abl}_{c}'
        src=(HERE/f'decks/ldo_pex_{c}_v3p3_il5m.spice').read_text()
        src=src.replace('pex_ldo136.spice',f'pex_ldo136_{abl}.spice')
        src=re.sub(r'wrdata \S+',f'wrdata {HERE}/raw/{name}.csv',src)
        (HERE/f'decks/{name}.spice').write_text(src)
        jobs.append(name)
res=[]
for name in jobs:
    r=subprocess.run([NG,'-b',str(HERE/f'decks/{name}.spice')],capture_output=True,text=True,timeout=300)
    (HERE/f'logs/{name}.log').write_text(r.stdout+r.stderr)
    rec=dict(name=name,rc=r.returncode)
    m=re.search(r'v\(out\)\s*=\s*([-0-9.eE+]+)',r.stdout); rec['vout_V']=float(m.group(1)) if m else None
    csv=HERE/f'raw/{name}.csv'
    if csv.exists() and 'abl' in name:
        rows=[]
        for ln in csv.read_text().splitlines():
            q=ln.split()
            try: rows.append([float(x) for x in q])
            except ValueError: pass
        pts=[(x[0],-20*math.log10(max(x[1],1e-12))) for x in rows if x[0]>0]
        band=[q for q in pts if 100<=q[0]<=1e7]
        mn=min(band,key=lambda x:x[1])
        rec.update(psrr_min_dB=round(mn[1],2),f_min_Hz=round(mn[0]),
          psrr_819k_dB=round(min(pts,key=lambda x:abs(math.log10(x[0]/819200)))[1],2))
    print(rec,flush=True); res.append(rec)
json.dump(res,open(HERE/'results_ldo_abl.json','w'),indent=1)
