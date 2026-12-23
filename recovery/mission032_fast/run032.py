import pathlib,re,json,statistics,bisect,subprocess,concurrent.futures,sys
B=pathlib.Path.home()/"workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery"
M=B/"mission032_fast"
def deck(src,name,subs):
 t=pathlib.Path(src).read_text()
 for a,b in subs: t=t.replace(a,b)
 t=re.sub(r'write \S+\.raw',f'write {M}/raw/{name}.raw',t)
 (M/'decks'/f'{name}.spice').write_text(t); return name
jobs=[]
# bias recenter: Rnb sweep clean nominal ff105/ffm40
for r in [25,35,45,60,80]:
 for c in ['ff105','ffm40']:
  jobs.append(deck(B/f'mission030_sim/decks/nom_clean029_{c}.spice',f'rnb{r}_{c}',[('Rnb nb_cascn nx 45k',f'Rnb nb_cascn nx {r}k')]))
# trim test: mission026 integrated core125 code0/+14, 125->105
for code in ['code0','codep14']:
 jobs.append(deck(B/f'mission026/circuit/integrated_ff125_{code}.spice',f'trim_{code}_ff105',[('temp=125','temp=105')]))
 jobs.append(deck(B/f'mission026/circuit/integrated_ffm40_{code}.spice',f'trim_{code}_ffm40',[]))
def run(name):
 r=subprocess.run(['ngspice','-b',str(M/'decks'/f'{name}.spice')],capture_output=True,text=True,timeout=300)
 (M/'logs'/f'{name}.log').write_text(r.stdout+r.stderr); return name,r.returncode
with concurrent.futures.ThreadPoolExecutor(4) as e: print(list(e.map(run,jobs)))
# D extraction (mission030 convention)
def D_of(p):
 txt=p.read_text(errors='ignore'); nv=int(re.search(r'No\. Variables: (\d+)',txt).group(1))
 varsec=txt.split('\nVariables:')[1].split('Values:')[0]; vars=[l.split()[1] for l in varsec.strip().splitlines() if l.strip()]
 nums=[float(x) for x in re.findall(r'[-+]?\d+\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+',txt.split('Values:')[1])]
 rows=[nums[i:i+nv] for i in range(0,len(nums)-nv+1,nv)]
 ti,oi,ii=vars.index('time'),vars.index('v(out)'),vars.index('i(vdd)')
 t=[r[ti]*1e9 for r in rows]; v=[r[oi] for r in rows]; T=1220.7031
 def interp(x):
  i=bisect.bisect_left(t,x)
  return v[0] if i==0 else v[-1] if i>=len(t) else v[i-1]+(v[i]-v[i-1])*(x-t[i-1])/(t[i]-t[i-1])
 vs=[interp(n*T+1140) for n in range(12)]
 diffs=[vs[i+1]-vs[i] for i in range(11)][3:]; signs=[1,-1,1,-1,1,-1,1,-1]
 dx=[(d-s*0.2)*1e6 for d,s in zip(diffs,signs)]; pair=[(dx[i]+dx[i+1])/2 for i in range(0,8,2)]
 cur=[r[ii] for r in rows[len(rows)//2:]]
 return dict(D_uv=round(sum(pair)/4,1),idd_mA=round(-sum(cur)/len(cur)*1000,3))
res={n:D_of(M/'raw'/f'{n}.raw') for n in jobs}
print(json.dumps(res,indent=1))
# MC at best Rnb (min |D105|+|D-40| nominal) clean ff105+ffm40 seeds101-111
best=min([25,35,45,60,80],key=lambda r:abs(res[f'rnb{r}_ff105']['D_uv'])+abs(res[f'rnb{r}_ffm40']['D_uv']))
print('BEST_RNB',best)
mcjobs=[]
for s in range(101,112):
 for c in ['ff105','ffm40']:
  mcjobs.append(deck(B/f'mission030_sim/decks/mc_clean029_s{s}_{c}.spice',f'mc_rnb{best}_s{s}_{c}',[('Rnb nb_cascn nx 45k',f'Rnb nb_cascn nx {best}k')]))
with concurrent.futures.ThreadPoolExecutor(4) as e: print(list(e.map(run,mcjobs)))
for n in mcjobs: res[n]=D_of(M/'raw'/f'{n}.raw')
mc={}
for c in ['ff105','ffm40']:
 vals=[res[f'mc_rnb{best}_s{s}_{c}']['D_uv'] for s in range(101,112)]
 mc[c]=dict(vals=vals,mean=round(statistics.mean(vals),1),sd=round(statistics.stdev(vals),1),
  screen=round(abs(statistics.mean(vals))+3*statistics.stdev(vals),1),maxabs=round(max(abs(x) for x in vals),1))
print('MC_BEST',best,json.dumps(mc,indent=1))
(M/'results032.json').write_text(json.dumps(dict(nominal_trim=res,best_rnb_k=best,mc=mc),indent=1))
