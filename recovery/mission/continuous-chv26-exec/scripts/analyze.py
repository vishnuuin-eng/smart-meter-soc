import os,json,statistics as st
E=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission/continuous-chv26-exec")
def read(p):
 lines=open(p).read().splitlines(); vars=[]; vals=[]; mode=None
 for l in lines:
  if l.startswith('Variables:'): mode='v'; continue
  if l.startswith('Values:'): mode='d'; continue
  if mode=='v':
   parts=l.split()
   if len(parts)>=2 and parts[0].isdigit(): vars.append(parts[1])
  elif mode=='d':
   parts=l.split()
   if parts: vals += [float(x) for x in parts[1:] if True] if parts[0].isdigit() else [float(x) for x in parts]
 # ngspice ascii: each point: index then values across lines; reconstruct by chunk
 n=len(vars); rows=[vals[i:i+n] for i in range(0,len(vals)-n+1,n)]
 return vars,rows
res={}
for f in sorted(os.listdir(f"{E}/decks")):
 if not f.endswith('.raw'): continue
 name=f[:-4]; vars,rows=read(f"{E}/decks/{f}")
 k=max(10,len(rows)//20); out={}
 for i,v in enumerate(vars):
  if i==0: continue
  col=[r[i] for r in rows]; fin=st.mean(col[-k:]); mx=max(col); tpk=rows[col.index(mx)][0]
  out[v]=dict(final=fin,max=mx,overshoot_mv=(mx-fin)*1e3,t_peak_us=tpk*1e6)
 res[name]=out
 nb='v(xafe.nbcv1)' if 'bgalone' not in name else 'v(nbcv1)'
 print(f"{name:28} nb_over={out[nb]['overshoot_mv']:8.1f}mV fin={out[nb]['final']:.4f} tpk={out[nb]['t_peak_us']:.1f}us", 
   ("vref_over=%.1f ibp_over=%.1f ibn_over=%.1f"%(out[[x for x in out if 'vref' in x][0]]['overshoot_mv'],out[[x for x in out if 'ibp' in x][0]]['overshoot_mv'],out[[x for x in out if 'ibn' in x][0]]['overshoot_mv'])))
json.dump(res,open(f"{E}/results.json","w"),indent=1)
