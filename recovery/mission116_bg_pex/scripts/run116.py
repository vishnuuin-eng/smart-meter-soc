#!/usr/bin/env python3
import os,re,subprocess,sys,json
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NG=os.path.expanduser('~/workspace/tools/ngspice/bin/ngspice')
names=sys.argv[1:] or sorted(f[:-6] for f in os.listdir(os.path.join(ROOT,'decks')) if f.endswith('.spice'))
res={}
for n in names:
    log=os.path.join(ROOT,'logs',n+'.log')
    r=subprocess.run([NG,'-b',os.path.join(ROOT,'decks',n+'.spice')],capture_output=True,text=True,timeout=900)
    open(log,'w').write(r.stdout+r.stderr)
    d={'rc':r.returncode}
    for k in ('vref_end','vref_avg','vref_pp','idd_end','nt1_end','nt2_end','pg_end','vbc_end','nb_end'):
        m=re.search(rf'^{k}\s+=\s+([-\d.e+]+)',r.stdout+r.stderr,re.M)
        if m: d[k]=float(m.group(1))
    res[n]=d
    print(n,d,flush=True)
json.dump(res,open(os.path.join(ROOT,'results116.json'),'w'),indent=1)
