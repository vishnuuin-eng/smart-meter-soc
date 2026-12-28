#!/usr/bin/env python3
import os,re,json,glob
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
res={}
for log in sorted(glob.glob(os.path.join(ROOT,'logs','*.log'))):
    n=os.path.basename(log)[:-4]; txt=open(log,errors='ignore').read(); d={}
    for k in ('vref_end','vref_avg','vref_pp','idd_end','nt1_end','nt2_end','pg_end','vbc_end','nb_end','vbuf_avg','vbuf_pp','vnotch_avg','vnotch_pp','vout_avg','vout_pp'):
        m=re.search(rf'^{k}\s+=\s+([-\d.e+]+)',txt,re.M)
        if m: d[k]=float(m.group(1))
    if d: res[n]=d
json.dump(res,open(os.path.join(ROOT,'results116.json'),'w'),indent=1)
for n in sorted(res): print(n,res[n])
