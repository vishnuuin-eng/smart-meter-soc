#!/usr/bin/env python3
"""Resume after runtime restart: reconstruct from raws/log, run only remaining bg items."""
import ast, json, math, statistics, itertools, os
import run048 as m
R={}
def comp_from_raw(name,corner,temp,vdd,vid,vcm,kick=False):
    rows=m.parse_raw(f"{m.HERE}/raw/{name}.raw"); delay=None; energy=0; peak=0
    for a,b in zip(rows,rows[1:]):
        if delay is None and b[0]>0.5e-6 and abs(b[1]-b[2])>vdd/2: delay=(b[0]-0.5e-6)*1e9
        if 0.45e-6<b[0]<0.95e-6: energy+=-b[5]*vdd*(b[0]-a[0]); peak=max(peak,-b[5])
    last=min(rows,key=lambda r:abs(r[0]-0.90e-6))
    d=dict(corner=corner,temp=temp,vdd=vdd,vid_mV=vid*1e3,vcm=vcm,delay_ns=delay,outp=last[1],outb=last[2],
      correct=bool((last[1]>last[2])==(vid>0)),energy_pJ=energy*1e12,peak_i_uA=peak*1e6)
    if kick:
        seg=[r for r in rows if r[0]>0.49e-6]
        d.update(kick_p_mV=(max(r[3] for r in seg)-(vcm+vid/2))*1e3,kick_n_mV=(max(r[4] for r in seg)-(vcm-vid/2))*1e3,
                 kick_p_min_mV=(min(r[3] for r in seg)-(vcm+vid/2))*1e3,kick_n_min_mV=(min(r[4] for r in seg)-(vcm-vid/2))*1e3,
                 kick_diff_final_mV=((last[3]-last[4])-vid)*1e3)
    return d
R['comp_pvt']=[comp_from_raw(f"comp_{c}_{t}_{v}_{int(vid*1e6)}u",c,t,v,vid,1.65)
  for c,t,v in itertools.product(['tt','ss','ff'],[-40,27,105],[3.0,3.3,3.6]) for vid in [1e-3,5e-3,20e-3]]
R['comp_cm']=[comp_from_raw(f"comp_cm{int(cm*100)}_{c}{t}",c,t,3.3,5e-3,cm) for cm in [0.9,1.2,1.65,1.70,2.1] for c,t in [('tt',27),('ss',105)]]
R['comp_kick']=[]
for cap in ['2p','0.5p','4p']:
    for c,t in [('tt',27),('ss',105),('ff',-40)]:
        d=comp_from_raw(f"comp_kick{cap}_{c}{t}",c,t,3.3,5e-3,1.65,True); d['cap']=cap; R['comp_kick'].append(d)
# probit from log
from statistics import NormalDist; nd=NormalDist(); R['comp_mc']={}
pts={}
for line in open(f"{m.HERE}/run048.log"):
    for lab in ['tt27','ss105']:
        if line.startswith(lab+' '): pts.setdefault(lab,[]).append(ast.literal_eval(line[len(lab)+1:]))
for lab,p in pts.items():
    xs=[x['vid_mV'] for x in p]; ys=[nd.inv_cdf(min(max(x['p'],0.5/x['n']),1-0.5/x['n'])) for x in p]
    mx,my=statistics.mean(xs),statistics.mean(ys)
    slope=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs)
    R['comp_mc'][lab]=dict(points=p,sigma_mV=1/slope,mean_offset_mV=-(my-slope*mx)/slope)
# bg pvt/startup partial from log dict lines
bg_lines=[ast.literal_eval(l) for l in open(f"{m.HERE}/run048.log") if l.startswith("{'corner'") and 'vref' in l]
R['bg_pvt']=[d for d in bg_lines if 'ramp' not in d]
R['bg_startup']=[d for d in bg_lines if 'ramp' in d]
print('reconstructed',len(R['comp_pvt']),len(R['comp_cm']),len(R['comp_kick']),R['comp_mc'],len(R['bg_pvt']),len(R['bg_startup']),flush=True)
# remaining: startup rest
for ramp in ['20u','200u','1m']:
    for cpg in [None,'20p']:
        r=m.bg(f"bg_ramp{ramp}_{cpg}",'tt',27,3.3,ramp=ramp,cpg=cpg,tstop='1.6m' if ramp=='1m' else '300u',step='2u')
        r.pop('rows_tail'); r['ramp']=ramp; r['cpg']=cpg; R['bg_startup'].append(r); print(r,flush=True)
for c,t in [('ss',105),('ff',-40)]:
    r=m.bg(f"bg_ramp1u_{c}{t}",c,t,3.3,ramp='1u'); r.pop('rows_tail'); r['ramp']='1u'; r['cpg']='20p'; R['bg_startup'].append(r)
R['bg_line']=[]
for v in [3.0,3.3,3.6]:
    r=m.bg(f"bg_line{v}",'tt',27,v); r.pop('rows_tail'); R['bg_line'].append(r); print('line',r,flush=True)
r=m.bg("bg_psrr_step",'tt',27,3.3,tstop='500u',step='1u',extra_vdd="PWL(0 0 1u 0 21u 3.3 200u 3.3 201u 3.4 500u 3.4)")
tail=r.pop('rows_tail'); pre=[x[1] for x in tail if 190e-6<x[0]<199e-6]; post=[x[1] for x in tail if x[0]>450e-6]
# rows_tail only last 200 rows may miss pre window; recompute from raw
rows=m.parse_raw(f"{m.HERE}/raw/bg_psrr_step.raw")
pre=[x[1] for x in rows if 190e-6<x[0]<199e-6]; post=[x[1] for x in rows if x[0]>450e-6]
peak_step=max(x[1] for x in rows if x[0]>200e-6)
R['bg_psrr_step']=dict(vref_pre=statistics.mean(pre),vref_post=statistics.mean(post),
  dvref_mV=(statistics.mean(post)-statistics.mean(pre))*1e3,peak_after_step=peak_step,
  psrr_dc_dB=-20*math.log10(abs(statistics.mean(post)-statistics.mean(pre))/0.1),final=r)
print(R['bg_psrr_step'],flush=True)
# ripple + noise + ac: reuse main's decks by extracting? write here
import subprocess
body=m.hdr('tt',27)+""".include src/bias_gen_lp.spice
.include src/ota_fc_v3.spice
.include src/bandgap.spice
Vdd0 vdd0 0 PULSE(0 3.3 1u 20u 20u 10m 20m)
Vrip vdd vdd0 SIN(0 0.05 100k 250u)
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap
Xldp1 ibp ibp vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1 icp1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibn ibn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2 icn2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 10meg
Cpg xbg.pg vdd 20p
.tran 0.2u 400u
.control
run
set filetype=ascii
write raw/bg_ripple100k.raw v(vref) v(vdd)
.endc
.end
"""
rows=m.run("bg_ripple100k",body,2); seg=[x for x in rows if x[0]>300e-6]
amp=(max(x[1] for x in seg)-min(x[1] for x in seg))/2
R['bg_ripple100k']=dict(vref_ripple_pk_mV=amp*1e3,psrr_100k_dB=-20*math.log10(amp/0.05) if amp>0 else None)
print(R['bg_ripple100k'],flush=True)
for name,analysis,wr in [('bg_noise',".noise v(vref) vdd dec 10 1 10meg","onoise_spectrum"),
                         ('bg_ac',".ac dec 10 1 10meg","v(vref)")]:
    body=m.hdr('tt',27)+f""".include src/bias_gen_lp.spice
.include src/ota_fc_v3.spice
.include src/bandgap.spice
Vdd vdd 0 DC 3.3 AC 1
Xbg vdd 0 vref ibp ibn icp1 icn2 bandgap
Xldp1 ibp ibp vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1 icp1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibn ibn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2 icn2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 10meg
Cpg xbg.pg vdd 20p
.nodeset v(vref)=1.216 v(xbg.nt1)=0.75 v(xbg.nt2)=0.75 v(xbg.pg)=2.2 v(ibp)=2.1 v(icn2)=0.95
{analysis}
.control
run
{'print onoise_total' if name=='bg_noise' else ''}
set filetype=ascii
write raw/{name}.raw {wr}
.endc
.end
"""
    open(f"{m.HERE}/decks/{name}.spice","w").write(body)
    rr=subprocess.run(["ngspice","-b",f"decks/{name}.spice"],cwd=m.HERE,capture_output=True,text=True,timeout=600)
    open(f"{m.HERE}/logs/{name}.log","w").write(rr.stdout+rr.stderr)
    R[name+'_log_tail']=(rr.stdout+rr.stderr)[-2500:]; print(name,R[name+'_log_tail'][-500:],flush=True)
for label,mm,glob,n in [('mm',1,0,21),('global',0,1,11),('both',1,1,11)]:
    vals=[]
    for k in range(n):
        r=m.bg(f"bgmc_{label}_{k}",'tt',27,3.3,mm=mm,glob=glob,tstop='200u'); vals.append(r['vref']); print(label,k,r['vref'],flush=True)
    R[f'bg_mc_{label}']=dict(n=n,vals=vals,mean=statistics.mean(vals),sigma_mV=statistics.stdev(vals)*1e3,min=min(vals),max=max(vals))
json.dump(R,open(f"{m.HERE}/results.json","w"),indent=1)
print("DONE")
