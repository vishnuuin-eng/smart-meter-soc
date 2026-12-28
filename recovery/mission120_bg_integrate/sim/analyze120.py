#!/usr/bin/env python3
"""Mission120B analysis: stat/start/dyn x tt27/ss105/ff-40 x pex/sch.
Cols: vrefA vrefB vnotch vbuf vout nbA nbB pgA stA stB idd"""
import numpy as np, json, pathlib
SIM=pathlib.Path(__file__).resolve().parent
NAMES='vrefA vrefB vnotch vbuf vout nbA nbB pgA stA stB idd'.split()
T=39.0625e-6
def load(kind,corner,var):
    d=np.loadtxt(SIM/f'raw/{kind}120_{corner}_{var}.csv')
    return d[:,0], {n:d[:,1+2*i] for i,n in enumerate(NAMES)}
R={}
for corner in ['tt27','ss105','ff-40']:
 for var in ['sch','pex']:
  # static: last 0.2ms mean
  t,y=load('stat',corner,var); m=t>1.8e-3
  R[f'stat_{corner}_{var}']={n:float(y[n][m].mean()) for n in NAMES}
  R[f'stat_{corner}_{var}']['tmax']=float(t.max())
  # startup: nb peak (overshoot above final nb), vref peak, settle time
  # (last t where |vout-final|>1mV), final last 0.2ms
  t,y=load('start',corner,var); m=t>1.8e-3
  fin={n:float(y[n][m].mean()) for n in NAMES}
  out=dict(fin)
  for n in ['nbA','nbB','vrefA','vrefB','vout']:
      out[n+'_peak']=float(y[n].max()); out[n+'_peak_t_us']=float(t[y[n].argmax()]*1e6)
      out[n+'_overshoot_mV']=float((y[n].max()-fin[n])*1e3)
  bad=np.where(np.abs(y['vout']-fin['vout'])>1e-3)[0]
  out['vout_settle1mV_us']=float(t[bad[-1]]*1e6) if len(bad) else 0.0
  bad=np.where(np.abs(y['vrefA']-fin['vrefA'])>1e-3)[0]
  out['vrefA_settle1mV_us']=float(t[bad[-1]]*1e6) if len(bad) else 0.0
  out['idd_peak_uA']=float(-y['idd'].min()*1e6)
  R[f'start_{corner}_{var}']=out
  # dynamic: last 6 cycles mean/pp (pex OP-degenerate recovery pollutes
  # earlier cycles; sch settled from cycle 0)
  t,y=load('dyn',corner,var); m=t>=(24-6)*T
  out={}
  for n in NAMES:
      out[n+'_mean']=float(y[n][m].mean()); out[n+'_pp_uV']=float((y[n][m].max()-y[n][m].min())*1e6)
  # per-cycle vout pp/mean last 6, and cycle when vout mean within 0.2mV of final
  cyc=[]
  for k in range(24):
      mm=(t>=k*T)&(t<(k+1)*T)
      cyc.append((float(y['vout'][mm].mean()),float((y['vout'][mm].max()-y['vout'][mm].min())*1e6)))
  out['vout_cycle_means']=cyc
  R[f'dyn_{corner}_{var}']=out
json.dump(R,open(SIM/'results120.json','w'),indent=1)
for corner in ['tt27','ss105','ff-40']:
 for var in ['sch','pex']:
  s=R[f'stat_{corner}_{var}']; u=R[f'start_{corner}_{var}']; d=R[f'dyn_{corner}_{var}']
  print(f"{corner} {var}: stat vrefA {s['vrefA']:.6f} vrefB {s['vrefB']:.6f} vout {s['vout']:.6f} nbA {s['nbA']:.4f} Idd {-s['idd']*1e6:.1f}uA stA {s['stA']:.3f}")
  print(f"  start: vout fin {u['vout']:.6f} nbA peak {u['nbA_peak']:.4f}@{u['nbA_peak_t_us']:.1f}us over {u['nbA_overshoot_mV']:.1f}mV vrefA over {u['vrefA_overshoot_mV']:.2f}mV settle vout {u['vout_settle1mV_us']:.0f}us vrefA {u['vrefA_settle1mV_us']:.0f}us Iddpk {u['idd_peak_uA']:.0f}uA Iddfin {-u['idd']*1e6:.1f}uA")
  print(f"  dyn(last6): vout {d['vout_mean']:.6f} pp {d['vout_pp_uV']:.1f}uV vrefA {d['vrefA_mean']:.6f} pp {d['vrefA_pp_uV']/1e3:.2f}mV vnotch pp {d['vnotch_pp_uV']:.0f}uV vbuf pp {d['vbuf_pp_uV']:.0f}uV Idd {-d['idd_mean']*1e6:.1f}uA nbA {d['nbA_mean']:.4f}pp{d['nbA_pp_uV']/1e3:.1f}mV")
