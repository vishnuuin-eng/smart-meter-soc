#!/usr/bin/env python3
"""REG recentring campaign, owner-approved 2026-12-21 23:14 IST, max 248
ngspice invocations, 4h stop, proposal continuous-next/REG_RECENTRING_PROPOSAL.md.
Every ngspice process = 1 ledger entry incl failures/repeats/MC decks.
Contingency (inside cap): <=6 replacements Phases1-3, <=12 MC, ONLY proven
infrastructure/extraction failure (syntax/host/missing output, no valid sim
result). Non-converged/out-of-spec = data, not replaceable.
One knob only: Xmbncs finger m=9..12 (W90..120). Adoption HOLD, F5 preferred
research, candB fallback, fnoicor=1/20mV FAIL retained. No push."""
import json, math, os, sys, time, hashlib, statistics, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
MISSION=os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(MISSION,'day2-shared-bias','scripts'))
import numpy as np
import harness2 as H
from harness2 import GEOM, as_dict, hdr, prints, NGSPICE, PDK
H.DECKS=os.path.join(ROOT,'decks'); H.LOGS=os.path.join(ROOT,'logs')
os.makedirs(H.DECKS,exist_ok=True); os.makedirs(H.LOGS,exist_ok=True)
LEDGER=os.path.join(ROOT,'ledger.json'); RESULTS=os.path.join(ROOT,'results.json')
CAP=248; DEADLINE=1797889440  # 2026-12-22 03:14 IST = approval 23:14 IST + 4h
LOCK=threading.Lock()
led=json.load(open(LEDGER)) if os.path.exists(LEDGER) else {'cap':CAP,'count':0,'entries':[],
  'counting_rule':'every ngspice invocation=1 incl failures/repeats/controls/MC decks; deck gen/python/hash=0',
  'contingency_rule':'inside cap; <=6 Ph1-3 + <=12 MC replacements only for proven infra/extraction failure; non-converged/out-of-spec not replaceable',
  'preflight_note':'1 ngspice --version check before Phase0 freeze counted conservatively as entry 1; effective contingency 17 under hard cap 248'}
R=json.load(open(RESULTS)) if os.path.exists(RESULTS) else {}
def save():
    with LOCK:
        json.dump(led,open(LEDGER,'w'),indent=1); json.dump(R,open(RESULTS,'w'),indent=1)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(65536),b''): h.update(b)
    return h.hexdigest()
def run_deck(name,body,phase='?',timeout=300,contingency=False,reason=None):
    """Count BEFORE launch; hard cap + deadline stop."""
    with LOCK:
        if led['count']>=CAP: raise SystemExit(f"STOP rule1: cap {CAP} reached before {name}")
        if time.time()>DEADLINE: raise SystemExit(f"STOP rule1: 4h wall clock before {name}")
        # contingency accounting
        if contingency:
            used=[e for e in led['entries'] if e.get('contingency')]
            lim=12 if phase=='phase4' else 6
            pool=[e for e in used if (e['phase']=='phase4')==(phase=='phase4')]
            if len(pool)>=lim: raise SystemExit(f"STOP rule6: contingency exhausted ({phase}) before {name}")
        led['count']+=1; n=led['count']
        entry={'n':n,'name':name,'phase':phase,'contingency':bool(contingency),
               'reason':reason,'status':'running','t_start':time.time()}
        led['entries'].append(entry)
        json.dump(led,open(LEDGER,'w'),indent=1)
    print(f"[{n}/{CAP}] {phase} {name}",flush=True)
    p=os.path.join(H.DECKS,name+'.spice'); open(p,'w').write(body)
    t0=time.time()
    try:
        r=subprocess.run([NGSPICE,'-b',p],cwd=H.DECKS,capture_output=True,text=True,timeout=timeout)
        log=r.stdout+r.stderr; rc=r.returncode
    except subprocess.TimeoutExpired as e:
        log=((e.stdout or b'').decode(errors='replace') if isinstance(e.stdout,bytes) else (e.stdout or ''))+'\nTIMEOUT\n'; rc='timeout'
    open(os.path.join(H.LOGS,name+'.log'),'w').write(log)
    with LOCK:
        entry['status']='done'; entry['rc']=rc; entry['wall_s']=round(time.time()-t0,3)
        json.dump(led,open(LEDGER,'w'),indent=1)
    if rc!=0: print(f"  !! {name} rc={rc}",flush=True)
    return log,time.time()-t0
H.run_deck=lambda name,body,timeout=300: run_deck(name,body,phase=getattr(H,'_phase','harness'),timeout=timeout)

# ---- bias variants (P1 bias_subckt verbatim + sink_scale tol perturbation, default 1) ----
def bias_subckt(s,name='bias_x'):
    d=as_dict(s); Wf,Lf=d['Wfold'],d['Lfold']; Wr=Wf/5.0
    fw=d.get('Wref_finger',Wr/2); fm=int(round(Wr/fw))
    ref=lambda nm,d_,g,ss,b:(f"X{nm} {d_} {g} {ss} {b} nfet_03v3 w={fw:g}u l={Lf:g}u m={fm} par={fm}")
    mode=d.get('bias_mode','R'); scale=d.get('src_scale',1.0); sink=d.get('sink_scale',1.0)
    L=[f".subckt {name} vdd vss pb_tail pb_fold nb_cascn pb_cascp",
       "Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1",
       ref('mbnr','pb_fold','pb_fold','vss','vss')]
    if mode=='R':
        L.append(f"Rnb nb_cascn vdd {d['Rnb_k']:g}k")
    elif mode=='REG':
        L.append(f"Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w={10*scale:g}u l=2u m=1 par=1")
    if mode=='REG':
        L.append(H._dev('mbncs','nb_cascn','nb_cascn','nx','nx','nfet_03v3',d['Wmbncs'],4))
        L.append(ref('mbnref','nx','nx','vss','vss'))
        L.append("Xmbpref px px vdd vdd pfet_03v3 w=10u l=2u m=3 par=3")
        L.append("Xmbpcs pb_cascp pb_cascp px px pfet_03v3 w=10u l=4u m=12 par=12")
    else:
        L.append(H._dev('mbncs','nb_cascn','nb_cascn','nx','vss','nfet_03v3',d['Wmbncs'],4))
        L.append(ref('mbnref','nx','pb_fold','vss','vss'))
        L.append("Xmbpref px pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1")
        L.append("Xmbpcs pb_cascp pb_cascp px vdd pfet_03v3 w=10u l=4u m=4 par=4")
    if mode=='R':
        L.append(f"Rpb pb_cascp vss {d.get('Rpb_k',162.):g}k")
    elif mode=='REG':
        L.append(f"Xsrcp pb_cascp pb_fold vss vss nfet_03v3 w={fw*sink:g}u l={Lf:g}u m={fm} par={fm}")
    L.append(".ends "+name)
    return "\n".join(L)+"\n"
H.bias_subckt=bias_subckt
C=as_dict(GEOM['C']); B={**as_dict(GEOM['B']),'Wref_finger':10.}
F5={**C,'Wmsrc':30.,'Wmcasc':120.,'Rnb_k':140.}
def REG(W): return {**F5,'bias_mode':'REG','Wmbncs':float(W)}
VAR={'F5':F5,'candB':B}
def parse_show_cols(log):
    devs={};names=None
    for line in log.splitlines():
        p=line.split()
        if len(p)>=2 and p[0]=='device':
            names=p[1:]
            for n in names: devs.setdefault(n.lower(),{})
            continue
        if names and len(p)==len(names)+1:
            try: vals=[float(x) for x in p[1:]]
            except ValueError: continue
            for n,val in zip(names,vals): devs[n.lower()][p[0].lower()]=val
    return devs
def op_metrics(log,vdd,keys):
    t=prints(log,keys); devs=parse_show_cols(log); margins={}
    for dn,d in devs.items():
        if 'vds' in d and 'vdsat' in d:
            margins[dn]=dict(id_ua=d.get('id',0)*1e6,
                sat_margin_mv=(abs(d['vds'])-abs(d['vdsat']))*1e3)
    ota={k:v for k,v in margins.items() if 'xota' in k}
    worst=min(ota.items(),key=lambda kv:kv[1]['sat_margin_mv']) if ota else (None,{})
    bw=min(margins.items(),key=lambda kv:kv[1]['sat_margin_mv']) if margins else (None,{})
    return t,dict(worst_ota_device=worst[0],worst_ota_sat_margin_mv=worst[1].get('sat_margin_mv'),
        worst_all_device=bw[0],worst_all_sat_margin_mv=bw[1].get('sat_margin_mv'))
OPKEYS=['i(vdd)','v(out)','v(pb_fold)','v(pb_tail)','v(nb_cascn)','v(pb_cascp)',
        'v(xota.nt)','v(xota.nd1)','v(xota.nd2)','v(xota.na)','v(xota.nb)','v(xota.no)']
def op_fields(t,vdd):
    return dict(idd_ua=-t.get('i(vdd)',0)*1e6,power_mw=-t.get('i(vdd)',0)*vdd*1e3,
        vout_v=t.get('v(out)'),offset_mv=(t.get('v(out)',1.65)-1.65)*1e3,
        pb_fold_v=t.get('v(pb_fold)'),pb_tail_v=t.get('v(pb_tail)'),
        nb_cascn_v=t.get('v(nb_cascn)'),pb_cascp_v=t.get('v(pb_cascp)'),
        nd1_v=t.get('v(xota.nd1)'),na_v=t.get('v(xota.na)'),
        na_minus_nd1_mv=(t.get('v(xota.na)',0)-t.get('v(xota.nd1)',0))*1e3)
def sndr_analytic(nv):
    nd_w=2.72*nv['ew_nv']/15.67
    nd=math.sqrt(nd_w**2+nv['flicker_nd_uv']**2+(64*math.sqrt(1000/819200.))**2+0.566**2)
    return dict(nd_total_uv=nd,sndr_201_db=20*math.log10(201/math.sqrt(2)*1000/nd),
                sndr_20_db=20*math.log10(20/math.sqrt(2)*1000/nd))

# ---- deck builders ----
def sc_combined(name,s,corner='typical',temp=None,vdd=3.3,phase='?',mismatch=False,seed_id=None):
    """Int1 SC .op+.tran combined (proposal pre-registered). Circuit = P1 sc_body
    rst pulse P1-exact (CORRECTED after Phase1 stop: start-high rst shifted
    output CM 1.39->1.76V and invalidated SC rows; see REPORT.md). OP prints
    nb/pb/na-nd1/power/offset + show all sat margins. Cross-check: W120 ss+V3.0
    vs P1 probe 412uV (tran-only) alert if |diff|>20uV."""
    T=1.0/H.FS; dur=12*T
    pwl=['0 2.05']
    for k in range(1,12):
        vin=2.05 if k%2==0 else 1.25; prev=1.25 if k%2==0 else 2.05
        pwl.append(f"{k*T*1e9:.3f}n {prev}"); pwl.append(f"{k*T*1e9+1:.3f}n {vin}")
    pwl.append(f"{12*T*1e9:.3f}n 1.25")
    body=hdr(corner,name,temp=temp,mismatch=mismatch)+H.circuit(s,vdd)+f"""
* seed_id={seed_id} mismatch={int(mismatch)} (agauss parse-time; seed_id is draw identifier, see REPORT)
Vcm vcm 0 1.65
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cs ns nb1 2p
Cd nd nb1 2p
Cf out n1 4p
Cl out 0 1p
.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
S1 ns vin phi1 0 swmod
S2 ns vcm phi2 0 swmod
S3 nb1 vcm phi1 0 swmod
S1d nd vdac phi1 0 swmod
S2d nd vcm phi2 0 swmod
S4 nb1 n1 phi2 0 swmod
Srst out n1 rst 0 swmod
Vin vin 0 PWL({' '.join(pwl)})
Vdac vdac 0 1.65
Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 534n {T*1e9:.4f}n)
Vphi2 phi2 0 PULSE(0 3.3 610n 2n 2n 534n {T*1e9:.4f}n)
Vrst rst 0 PULSE(0 3.3 0 2n 2n 40n 29.2969u)
.ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65
.tran 0.5n {dur:.6g} 0 0.5n uic
.control
op
print {' '.join(OPKEYS)}
show all
run
set filetype=ascii
write {H.DECKS}/{name}.raw v(out) v(nb_cascn)
.endc
.end
"""
    log,wall=run_deck(name,body,phase=phase)
    t,om=op_metrics(log,vdd,OPKEYS)
    names,rows=H.read_raw(os.path.join(H.DECKS,name+'.raw'))
    tt,outv=rows[:,0],rows[:,1]
    ts=np.array([n*T+(610+530)*1e-9 for n in range(12)])
    vals=np.interp(ts,tt,outv); dx=np.diff(vals)
    dx_err=[(abs(x)-0.2)*1e6 for x in dx[3:]]
    r=dict(corner=corner,temp_c=temp,vdd=vdd,dx_err_uv=[float(x) for x in dx_err],
        dx_err_absmax_uv=float(max(abs(x) for x in dx_err)),
        out_v=[float(x) for x in vals],wall_s=wall,seed_id=seed_id,mismatch=mismatch)
    r.update(op_fields(t,vdd)); r.update(om); return r
def ac_combined(name,s,corner='typical',temp=None,vdd=3.3,phase='?'):
    body=hdr(corner,name,temp=temp)+H.circuit(s,vdd)+f"""
Va inp 0 DC 1.65 AC 0.5
Vb innsrc 0 DC 0 AC -0.5
Cac innsrc inn 10n
Lservo out inn 100
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
.control
op
print {' '.join(OPKEYS)}
show all
ac dec 20 1k 10g
setplot ac1
set filetype=ascii
write {H.DECKS}/{name}_ac.raw v(out)
.endc
.end
"""
    log,wall=run_deck(name,body,phase=phase)
    t,om=op_metrics(log,vdd,OPKEYS)
    txt=open(os.path.join(H.DECKS,name+'_ac.raw')).read(); toks=[]
    for line in txt.split('Values:',1)[1].strip().splitlines():
        p=line.split()
        if len(p)==2 and p[0].isdigit(): toks.append(p[1])
        elif len(p)==1: toks.append(p[0])
    pts=[];i=0
    while i<len(toks):
        fr=float(toks[i].split(',')[0]);i+=1
        a,b=toks[i].split(',');i+=1; pts.append((fr,complex(float(a),float(b))))
    gain0=abs(min(pts,key=lambda r:abs(math.log10(r[0]/1e4)))[1]); gbw=pm=None
    for a,b in zip(pts,pts[1:]):
        if a[0]<1e5: continue
        ga,gb=abs(a[1]),abs(b[1])
        if ga>=1.0>gb:
            u=math.log10(ga)/(math.log10(ga)-math.log10(gb))
            gbw=10**(math.log10(a[0])+u*(math.log10(b[0])-math.log10(a[0])))
            ph=math.degrees(math.atan2(a[1].imag,a[1].real)); pm=180+ph if ph<0 else ph-180; break
    r=dict(corner=corner,temp_c=temp,vdd=vdd,gain_db=20*math.log10(gain0),gbw_hz=gbw,
           pm_deg=pm,wall_s=wall)
    r.update(op_fields(t,vdd)); r.update(om); return r
def noise_row(name,s,corner,fnoicor,phase):
    H._phase=phase
    r=H.noise_eval(name,s,corner,fnoicor=fnoicor); r.update(sndr_analytic(r))
    r.pop('geom',None); r.pop('gate_area_um2',None); return r
def psrr_row(name,s,corner,phase):
    body=hdr(corner,name)+H.circuit(s).replace('Vdd vdd 0 3.3','Vdd vdd 0 DC 3.3 AC 1')+f"""
Vin inp 0 DC 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
Cnb nb_cascn 0 2p
Cpb pb_cascp 0 2p
.control
op
print v(nb_cascn) v(pb_cascp) v(out)
ac dec 20 10 100meg
setplot ac1
set filetype=ascii
write {H.DECKS}/{name}_ac.raw v(out) v(nb_cascn) v(pb_cascp)
.endc
.end
"""
    log,wall=run_deck(name,body,phase=phase)
    txt=open(os.path.join(H.DECKS,name+'_ac.raw')).read(); toks=[]
    for line in txt.split('Values:',1)[1].strip().splitlines():
        p=line.split()
        if len(p)==2 and p[0].isdigit(): toks.append(p[1])
        elif len(p)==1: toks.append(p[0])
    pts=[];i=0
    while i<len(toks):
        fr=float(toks[i].split(',')[0]);i+=1; vals=[]
        for _ in range(3):
            a,b=toks[i].split(',');i+=1; vals.append(complex(float(a),float(b)))
        pts.append((fr,vals))
    def at(f0,idx):
        fr,v=min(pts,key=lambda r:abs(math.log10(r[0]/f0))); return abs(v[idx])
    t=prints(log,['v(nb_cascn)','v(pb_cascp)','v(out)'])
    return dict(corner=corner,nb_cascn_v=t.get('v(nb_cascn)'),pb_cascp_v=t.get('v(pb_cascp)'),
        psrr_out_db={str(f):-20*math.log10(at(f,0)) for f in (100,10000,1000000)},
        nb_per_vdd={str(f):at(f,1) for f in (100,10000,1000000)},
        pb_per_vdd={str(f):at(f,2) for f in (100,10000,1000000)},wall_s=wall)
def biasnoise_row(name,s,corner,phase):
    body=hdr(corner,name,fnoicor=0)+H.circuit(s)+f"""
Vin inp 0 DC 1.65 AC 1
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
Cnb nb_cascn 0 2p
Cpb pb_cascp 0 2p
.control
op
print v(nb_cascn) v(pb_cascp)
noise v(nb_cascn) Vin dec 20 10 10meg
print onoise_total
setplot noise1
set filetype=ascii
write {H.DECKS}/{name}_nbn.raw all
noise v(pb_cascp) Vin dec 20 10 10meg
print onoise_total
setplot noise2
write {H.DECKS}/{name}_pbn.raw all
.endc
.end
"""
    log,wall=run_deck(name,body,phase=phase); out={'corner':corner}
    for tag in ('nbn','pbn'):
        names,rows=H.read_raw(os.path.join(H.DECKS,f'{name}_{tag}.raw'))
        f,ono=rows[:,0],rows[:,1]
        out[tag]=dict(en_nv={str(v):float(ono[np.argmin(abs(f-v))]*1e9) for v in (100,1000,100000)},
            integ_uv_10_10meg=float(np.sqrt(np.trapz(ono**2,f))*1e6))
    out['onoise_totals_uv']=[float(x.split('=')[1])*1e6 for x in log.splitlines() if 'onoise_total =' in x]
    out['wall_s']=wall; return out
def int2_row(name,s,corner,temp=None,vdd=3.3,phase='?'):
    body=hdr(corner,name,temp=temp)+H.circuit(s,vdd)+f"""
Vcm vcm 0 1.65
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cs ns nb1 0.25p
Cd nd nb1 0.25p
Cf out n1 1p
Cl out 0 1p
.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
S1 ns vin phi1 0 swmod
S2 ns vcm phi2 0 swmod
S3 nb1 vcm phi1 0 swmod
S1d nd vdac phi1 0 swmod
S2d nd vcm phi2 0 swmod
S4 nb1 n1 phi2 0 swmod
Srst out n1 rst 0 swmod
S4h nb1 n1 phi2h 0 swmod
S2h ns vcm phi2h 0 swmod
S2dh nd vcm phi2h 0 swmod
Vin vin 0 2.05
Vdac vdac 0 1.65
Vphi1 phi1 0 PULSE(0 3.3 610n 2n 2n 534n 10u)
Vphi2 phi2 0 PULSE(0 3.3 1220n 2n 2n 2600n 10u)
Vrst rst 0 PULSE(0 3.3 0 2n 2n 500n 20u)
Vphi2h phi2h 0 PULSE(3.3 0 0 2n 2n 534n 10u)
.ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65
.tran 0.5n 4.0u 0 0.5n uic
.control
run
set filetype=ascii
write {H.DECKS}/{name}.raw v(out) v(nb_cascn)
.endc
.end
"""
    log,wall=run_deck(name,body,phase=phase)
    names,rows=H.read_raw(os.path.join(H.DECKS,name+'.raw'))
    t,outv=rows[:,0],rows[:,1]
    at=lambda ns: float(np.interp(ns*1e-9,t,outv))
    o530,o2120=at(1220+530),at(1220+2120)
    return dict(corner=corner,temp_c=temp,vdd=vdd,out_530ns_v=o530,out_long_v=o2120,
        settle_resid_uv=(o530-o2120)*1e6,dx_long_mv=(o2120-1.65)*1e3,wall_s=wall)
def op_row(name,s,corner='typical',temp=None,vdd=3.3,phase='?'):
    body=hdr(corner,name,temp=temp)+H.circuit(s,vdd)+f"""
Vin inp 0 DC 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
.control
op
print {' '.join(OPKEYS)}
show all
.endc
.end
"""
    log,wall=run_deck(name,body,phase=phase)
    t,om=op_metrics(log,vdd,OPKEYS)
    r=dict(corner=corner,temp_c=temp,vdd=vdd,wall_s=wall); r.update(op_fields(t,vdd)); r.update(om); return r

# ---- afe3 (all six OTAs) ----
ADC=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/adc")
DAY1=os.path.join(MISSION,'candidate-c-settling')
def gen_afe3_files(W=None):
    """Generate (0 invocations) experimental subckt files. REG W*, candB."""
    files={}
    if W is not None:
        bf=os.path.join(ROOT,f'bias_gen_reg_w{W}_exp.spice')
        open(bf,'w').write(f"* REG recentring W{W} replica bias, EXPERIMENTAL NOT ADOPTED. Xmbncs 10u x m={W//10} L4 diode replica; pb=na replica 30/2+120/4.\n"
            +bias_subckt(REG(W),f'bias_gen_reg_w{W}_exp'))
        gen=open(os.path.join(MISSION,'regulated-bias-p1','afe3_reg_gen.spice')).read()
        gen=(gen.replace('bias_gen_reg_p1_exp',f'bias_gen_reg_w{W}_exp')
                .replace('sd_channel_reg',f'sd_channel_reg_w{W}')
                .replace('afe3_reg',f'afe3_reg_w{W}'))
        gf=os.path.join(ROOT,f'afe3_reg_w{W}_gen.spice'); open(gf,'w').write(gen)
        files['REG']=(bf,gf,f'afe3_reg_w{W}')
    # candB ota+bias+afe3
    of=os.path.join(ROOT,'ota_fc_candb_exp.spice')
    open(of,'w').write("* candB OTA (B geom Win120/2 fold200/8 msrc30/2 mcasc120/4), EXPERIMENTAL control.\n"
        +H.ota_subckt(B,'ota_fc_candb_exp'))
    bf=os.path.join(ROOT,'bias_gen_candb_exp.spice')
    open(bf,'w').write("* candB bias Rnb111k/Rpb162k fold ref40/8, EXPERIMENTAL control.\n"
        +bias_subckt(B,'bias_gen_candb_exp'))
    gen=open(os.path.join(MISSION,'regulated-bias-p1','afe3_reg_gen.spice')).read()
    gen=(gen.replace('ota_fc_v3_aeic_cfix_f5_exp','ota_fc_candb_exp')
            .replace('bias_gen_reg_p1_exp','bias_gen_candb_exp')
            .replace('sd_channel_reg','sd_channel_candb')
            .replace('afe3_reg','afe3_candb'))
    gf=os.path.join(ROOT,'afe3_candb_gen.spice'); open(gf,'w').write(gen)
    files['candB']=(of,bf,gf,'afe3_candb')
    return files
def afe3_inc_top(variant,W=None):
    base=f"""
.include {ADC}/bias_gen_lp.spice
.include {ADC}/bandgap.spice
.include {ADC}/bias_gen.spice
.include {ADC}/ota_fc_v2.spice
.include {ADC}/ota_fc_v3.spice
.include {DAY1}/ota_fc_v3_aeic_cfix_f5_exp.spice
.include {ADC}/comp_latch.spice
.include {ADC}/clkgen_no.spice
.include {ADC}/sd_mod2.spice
.include {ADC}/afe3.spice
"""
    if variant=='REG':
        return base+f".include {ROOT}/bias_gen_reg_w{W}_exp.spice\n.include {ROOT}/afe3_reg_w{W}_gen.spice\n",f'afe3_reg_w{W}'
    if variant=='F5':
        return base+f".include {DAY1}/bias_gen_aeic_cfix_f5_exp.spice\n.include {MISSION}/day2-shared-bias/decks/afe3_f5_gen.spice\n",'afe3_f5'
    if variant=='candB':
        return base+f".include {ROOT}/ota_fc_candb_exp.spice\n.include {ROOT}/bias_gen_candb_exp.spice\n.include {ROOT}/afe3_candb_gen.spice\n",'afe3_candb'
    raise ValueError(variant)
AFE_NODES=['i(vdd)','v(xafe.pb_t1)','v(xafe.pb_t2)','v(xafe.vcm)','v(xafe.vdacp)','v(xafe.vdacn)','v(xafe.vref)']
for _ch in 'vin':
    for _i in (1,2): AFE_NODES+=[f'v(xafe.nbc{_ch}{_i})',f'v(xafe.pbc{_ch}{_i})',f'v(xafe.pbf{_ch}{_i})',f'v(xafe.pbt{_ch}{_i})']
for _ch in ('xchv','xchi','xchn'):
    for _i in (1,2):
        _o='out1' if _i==1 else 'out'
        AFE_NODES+=[f'v(xafe.{_ch}.{_o})',f'v(xafe.{_ch}.xota{_i}.nd1)',f'v(xafe.{_ch}.xota{_i}.na)',f'v(xafe.{_ch}.xota{_i}.nt)']
def afe3_op(name,variant,corner,temp=None,vdd=3.3,W=None,phase='?'):
    inc,top=afe3_inc_top(variant,W)
    body=f"""{name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {corner}
.lib {PDK}/sm141064.ngspice bjt_typical
.lib {PDK}/sm141064.ngspice res_typical
{'.options temp='+str(temp) if temp is not None else ''}
{inc}.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
Vdd vdd 0 {vdd}
Vphi1 phi1 0 0
Vphi2 phi2 0 0
Vclk2 clk2 0 0
Ven en 0 0
Vrst rst 0 {vdd}
Vdit0 dit0 0 PULSE(0 {vdd} 0.0u 2n 2n 0.61u 1.220703125u)
Vdit1 dit1 0 PULSE(0 {vdd} 0.37u 2n 2n 0.61u 1.220703125u)
Vdit2 dit2 0 PULSE(0 {vdd} 0.74u 2n 2n 0.61u 1.220703125u)
Vdit3 dit3 0 PULSE(0 {vdd} 1.11u 2n 2n 0.61u 1.220703125u)
Vdit4 dit4 0 PULSE(0 {vdd} 1.48u 2n 2n 0.61u 1.220703125u)
Vdit5 dit5 0 PULSE(0 {vdd} 1.85u 2n 2n 0.61u 1.220703125u)
Xafe vinv vini vinn rst phi1 phi2 clk2 en bitv biti bitn vdd 0 dit0 dit1 dit2 dit3 dit4 dit5 {top} params: rdout=11.9k rdinn=3.8k cdvcm=180p cdvdac=90p
Vinv vinv 0 1.85
Vini vini 0 1.45
Vinn vinn 0 1.75
.control
op
print {' '.join(AFE_NODES)}
show all
.endc
.end
"""
    log,wall=run_deck(name,body,phase=phase)
    t=prints(log,AFE_NODES); devs=parse_show_cols(log); otas={}
    for ch in ('xchv','xchi','xchn'):
        for i in (1,2):
            ms={dn:(abs(d['vds'])-abs(d['vdsat']))*1e3 for dn,d in devs.items()
                if f'xafe.{ch}.xota{i}.' in dn and 'vds' in d and 'vdsat' in d}
            if ms:
                w=min(ms.items(),key=lambda kv:kv[1])
                otas[f'{ch}_ota{i}']=dict(worst_sat_margin_mv=w[1],worst_device=w[0],
                    nd1_v=t.get(f'v(xafe.{ch}.xota{i}.nd1)'),na_v=t.get(f'v(xafe.{ch}.xota{i}.na)'),
                    na_minus_nd1_mv=((t.get(f'v(xafe.{ch}.xota{i}.na)',0)-t.get(f'v(xafe.{ch}.xota{i}.nd1)',0))*1e3))
    nbs=[t.get(f'v(xafe.nbc{c}{i})') for c in 'vin' for i in (1,2)]
    pbs=[t.get(f'v(xafe.pbc{c}{i})') for c in 'vin' for i in (1,2)]
    return dict(variant=variant,W=W,corner=corner,temp_c=temp,vdd=vdd,nodes=t,otas=otas,
        nb_values_v=nbs,pb_values_v=pbs,
        nb_spread_mv=(max(nbs)-min(nbs))*1e3 if all(v is not None for v in nbs) else None,
        pb_spread_mv=(max(pbs)-min(pbs))*1e3 if all(v is not None for v in pbs) else None,
        worst_margin_all6_mv=min((o['worst_sat_margin_mv'] for o in otas.values()),default=None),
        idd_ua=-t.get('i(vdd)',0)*1e6,power_mw=-t.get('i(vdd)',0)*vdd*1e3,wall_s=wall)
def afe3_startup(name,corner,ramp_s,W,phase='phase2'):
    inc,top=afe3_inc_top('REG',W)
    dur=ramp_s+100e-6 if ramp_s<1e-3 else ramp_s+200e-6
    step=min(dur/2000,1e-6) if ramp_s<1e-3 else 5e-6
    nodes=['v(vdd)','v(xafe.pb_t1)','v(xafe.pb_t2)','v(xafe.vcm)','v(xafe.vref)']
    for c in 'vin':
        for i in (1,2): nodes+=[f'v(xafe.nbc{c}{i})',f'v(xafe.pbc{c}{i})']
    for ch in ('xchv','xchi','xchn'): nodes+=[f'v(xafe.{ch}.out1)',f'v(xafe.{ch}.out)']
    body=f"""{name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {corner}
.lib {PDK}/sm141064.ngspice bjt_typical
.lib {PDK}/sm141064.ngspice res_typical
{inc}.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
Vdd vdd 0 PWL(0 0 {ramp_s:g} 3.3 {dur:g} 3.3)
Vphi1 phi1 0 0
Vphi2 phi2 0 0
Vclk2 clk2 0 0
Ven en 0 0
Vrst rst 0 PWL(0 0 {ramp_s:g} 3.3 {dur:g} 3.3)
Vdit0 dit0 0 0
Vdit1 dit1 0 0
Vdit2 dit2 0 0
Vdit3 dit3 0 0
Vdit4 dit4 0 0
Vdit5 dit5 0 0
Xafe vinv vini vinn rst phi1 phi2 clk2 en bitv biti bitn vdd 0 dit0 dit1 dit2 dit3 dit4 dit5 {top} params: rdout=11.9k rdinn=3.8k cdvcm=180p cdvdac=90p
Vinv vinv 0 1.85
Vini vini 0 1.45
Vinn vinn 0 1.75
.options abstol=1e-9 vntol=1e-5 reltol=1e-3
.tran {step:g} {dur:g} 0 {step:g} uic
.control
run
set filetype=ascii
write {H.DECKS}/{name}.raw {' '.join(nodes)}
.endc
.end
"""
    log,wall=run_deck(name,body,phase=phase,timeout=900)
    nm,rows=H.read_raw(os.path.join(H.DECKS,name+'.raw'))
    t=rows[:,0]; k=max(10,len(t)//20)
    fin={nodes[i]:float(np.mean(rows[-k:,i+1])) for i in range(len(nodes))}
    mx={nodes[i]:float(np.max(rows[:,i+1])) for i in range(len(nodes))}
    nb_nodes=[f'v(xafe.nbc{c}{i})' for c in 'vin' for i in (1,2)]
    pb_nodes=[f'v(xafe.pbc{c}{i})' for c in 'vin' for i in (1,2)]
    out_nodes=[f'v(xafe.{ch}.{o})' for ch in ('xchv','xchi','xchn') for o in ('out1','out')]
    return dict(corner=corner,ramp_s=ramp_s,dur_s=dur,step_s=step,final=fin,max=mx,
        nb_final_v=[fin[n] for n in nb_nodes],pb_final_v=[fin[n] for n in pb_nodes],
        nb_overshoot_mv=[(mx[n]-fin[n])*1e3 for n in nb_nodes],
        out_final_v=[fin[n] for n in out_nodes],wall_s=wall)
def comp_row(name,corner,pb1,pb2,phase='phase2'):
    """One deck, two comparators Vid=+20/-20mV, pb from same-corner afe3 OP."""
    body=hdr(corner,name)+f"""
.include {ADC}/comp_latch.spice
Vdd vdd 0 3.3
Vinp1 inp1 0 1.66
Vinn1 inn1 0 1.64
Vinp2 inp2 0 1.64
Vinn2 inn2 0 1.66
Vclk1 clk1n 0 PULSE(3.3 0 0.5u 2n 2n 1.0u 4u)
Vclk2 clk2 0 PULSE(0 3.3 0.52u 2n 2n 1.0u 4u)
Vpb1 pb_t1 0 {pb1}
Vpb2 pb_t2 0 {pb2}
Xcmp1 inp1 inn1 outp1 outb1 clk1n clk2 pb_t1 pb_t2 vdd 0 comp_latch
Xcmp2 inp2 inn2 outp2 outb2 clk1n clk2 pb_t1 pb_t2 vdd 0 comp_latch
Clp1 outp1 0 20f
Clb1 outb1 0 20f
Clp2 outp2 0 20f
Clb2 outb2 0 20f
.ic v(outp1)=3.3 v(outb1)=3.3 v(outp2)=3.3 v(outb2)=3.3
.tran 0.2n 2u
.control
run
set filetype=ascii
write {H.DECKS}/{name}.raw v(outp1) v(outb1) v(outp2) v(outb2)
.endc
.end
"""
    log,wall=run_deck(name,body,phase=phase)
    nm,rows=H.read_raw(os.path.join(H.DECKS,name+'.raw')); t=rows[:,0]
    res={'corner':corner,'pb_t1_v':pb1,'pb_t2_v':pb2,'wall_s':wall}
    for idx,vid in ((1,20),(2,-20)):
        diff=rows[:,2*idx-1]-rows[:,2*idx]; expect=1 if vid>0 else -1
        ii=np.where((t>0.52e-6)&(expect*diff>1.65))[0]
        final=float(np.interp(1.4e-6,t,diff))
        res[f'vid{vid:+d}']=dict(decision_correct=bool(expect*final>1.65),final_diff_v=final,
            delay_from_clk2_ns=float((t[ii[0]]-0.52e-6)*1e9) if len(ii) else None)
    return res

# ---- row matrices (pre-registered Phase 0) ----
SC_P1=[('typical','typical',{}),('ss','ss',{}),('ff','ff',{}),
       ('ss_V3.0','ss',dict(vdd=3.0)),('ff_V3.6','ff',dict(vdd=3.6))]
AC_P1=[('typical','typical',{}),('ss','ss',{}),('ff','ff',{})]
SC_2A=[('typical_V3.0','typical',dict(vdd=3.0)),('typical_V3.6','typical',dict(vdd=3.6)),
 ('typical_T-40','typical',dict(temp=-40)),('typical_T125','typical',dict(temp=125)),
 ('ss_V3.6','ss',dict(vdd=3.6)),('ss_T-40','ss',dict(temp=-40)),('ss_T125','ss',dict(temp=125)),
 ('ff_V3.0','ff',dict(vdd=3.0)),('ff_T-40','ff',dict(temp=-40)),('ff_T125','ff',dict(temp=125)),
 ('ss_V3.0_T-40','ss',dict(vdd=3.0,temp=-40)),('ss_V3.0_T125','ss',dict(vdd=3.0,temp=125)),
 ('ff_V3.6_T125','ff',dict(vdd=3.6,temp=125)),('ff_V3.6_T-40','ff',dict(vdd=3.6,temp=-40))]
INT2_2B=[('typical','typical',{}),('ss','ss',{}),('ff','ff',{}),
         ('ss_V3.0','ss',dict(vdd=3.0)),('ff_V3.6','ff',dict(vdd=3.6))]
AC_2C=[('ss_V3.0','ss',dict(vdd=3.0)),('ff_V3.6','ff',dict(vdd=3.6)),
 ('ss_T-40','ss',dict(temp=-40)),('typical_T-40','typical',dict(temp=-40)),
 ('typical_T125','typical',dict(temp=125)),('ff_T125','ff',dict(temp=125))]
AFE_2I=[('typical','typical',{}),('ss','ss',{}),('ff','ff',{}),
 ('ss_V3.0','ss',dict(vdd=3.0)),('ff_V3.6','ff',dict(vdd=3.6)),
 ('ss_T-40','ss',dict(temp=-40)),('ff_T125','ff',dict(temp=125)),
 ('typical_T-40','typical',dict(temp=-40)),('typical_T125','typical',dict(temp=125))]
BINDING=['ss_V3.0','ff_V3.6','ss_V3.0_T-40','ss_V3.0_T125','ff_V3.6_T125','ff_V3.6_T-40']
MC_SEEDS_4A=[20261221001+i for i in range(60)]
MC_SEEDS_4B=[20261221101+i for i in range(60)]
def batch(jobs,workers=4):
    """jobs: list (key, callable). Returns dict key->result or {'error':...}."""
    out={}
    def one(k,fn):
        try: return k,fn()
        except SystemExit: raise
        except Exception as e: return k,{'error':f'{type(e).__name__}: {e}'}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for k,v in ex.map(lambda j:one(*j),jobs): out[k]=v
    return out
def put(sec,key,val):
    R.setdefault(sec,{})[key]=val; save(); print(sec,key,flush=True)

def phase0():
    p1=os.path.join(MISSION,'regulated-bias-p1')
    # verify P1 manifest (self-entry placeholder excluded, disclosed)
    ok=bad=0; badlist=[]
    for line in open(os.path.join(p1,'MANIFEST.sha256')):
        parts=line.split()
        if len(parts)!=2: continue
        h,rel=parts
        if rel=='./MANIFEST.sha256': continue
        if sha(os.path.join(p1,rel[2:]))==h: ok+=1
        else: bad+=1; badlist.append(rel)
    harness=os.path.join(MISSION,'day2-shared-bias','scripts','harness2.py')
    gen_afe3_files()  # candB files; REG W* after G1
    # offline template identity: bias/OTA subckt text vs P1 deck
    p1deck=open(os.path.join(p1,'decks','sc_REG_ss_V3.0.spice')).read()
    bias60=bias_subckt(REG(60)).strip(); ota=H.ota_subckt(F5).strip()
    R['phase0']=dict(
      approval='owner 2026-12-21 23:14 IST max248, gates G1/G2/G3 unchanged, 4h stop, adoption HOLD, AZ60/blind18 not approved',
      cap=CAP,deadline_epoch=DEADLINE,
      p1_manifest_ok=ok,p1_manifest_bad=badlist,
      p1_manifest_note='MANIFEST.sha256 self-entry is empty-hash placeholder, excluded; all other entries verified',
      harness2_sha256=sha(harness),p1_py_sha256=sha(os.path.join(p1,'scripts','p1.py')),
      reg_py_sha256_at_freeze=sha(os.path.abspath(__file__)),
      bias_W60_subckt_in_p1_deck=bias60 in p1deck,ota_subckt_in_p1_deck=ota in p1deck,
      template_deltas_vs_p1=['SC: .op+show before tran, rst starts high releases 500ns (OP follower), raw adds v(nb_cascn); subckts/caps/switches/clocks/input PWL identical',
        'AC: extra OP prints+show only','noise/int2: harness/P1 identical','psrr/biasnoise: corner generalised',
        'afe3 nominal: extra i(vdd)/pbt prints only; V rows digital rails=vdd','startup/comp: new decks per proposal 2g/2j (afe3 tran / dual-polarity comp)'],
      w_grid=[90,100,110,120],binding_rows=BINDING,
      mc_seeds_4a=MC_SEEDS_4A,mc_seeds_4b=MC_SEEDS_4B,
      mc_seed_note='agauss evaluated at parse time; ngspice seed commands do not reproduce a trial (prior measured, adc/run_transistor_mc.py). Seed list = pre-registered draw identifiers in deck titles; one fresh process per draw; distribution reproducible, individual draws not.',
      mc_model_note='sw_stat_mismatch=1, sw_stat_global=0 (design.ngspice default) = mismatch-only, comparable to prior F5/candB sigma',
      acceptance_interpretations=[
        'vcm +-5mV of 1.650 applies VDD=3.3 afe3 rows; V3.0/V3.6 rows checked vs VDD/2+-5mV (divider identity, literal 1.650 impossible by construction); vref +-5mV of 1.216 all rows',
        'comparator pb_t1/t2 +-10mV of P1 REG applies nominal tt/ss/ff rows; V/T rows reported',
        'margin targets (450 binding/250 other SC, PM30 tt, SNDR87 tt, power0.52, sat>=100, na-nd1>=150, MC targets) reported separately from must limits; miss = conditional grading, not G2 stop',
        'W120 ss+V3.0 combined-deck SC cross-checked vs P1 probe 412uV; alert/stop-rule5 review if |diff|>20uV'],
      planned_counts=dict(phase1=32,phase2=64,phase3=14,phase4=120,contingency=18,total=248,
        note='plus 1 preflight version invocation counted in ledger; hard cap 248 binds, effective contingency 17'),
      rows=dict(sc_p1=[r[0] for r in SC_P1],ac_p1=[r[0] for r in AC_P1],
        sc_2a=[r[0] for r in SC_2A],int2_2b=[r[0] for r in INT2_2B],ac_2c=[r[0] for r in AC_2C],
        afe_2i=[r[0] for r in AFE_2I]))
    save(); print('phase0',ok,'manifest ok, bad',badlist,'bias_in_deck',bias60 in p1deck,'ota_in_deck',ota in p1deck)
    assert ok>100 and bad==0 and bias60 in p1deck and ota in p1deck, 'STOP rule4 hash/template mismatch'

def phase1():
    if led['count']==0:
        led['count']=1; led['entries'].append({'n':1,'name':'preflight_ngspice_version','phase':'phase0',
            'contingency':False,'reason':'ngspice --version before freeze, counted conservatively','status':'done','rc':0})
        save()
    R.setdefault('phase1',{})
    jobs=[]
    for W in (90,100,110,120):
        R['phase1'].setdefault(f'W{W}',{'sc':{},'ac':{}})
        for key,corner,kw in SC_P1:
            if key not in R['phase1'][f'W{W}']['sc']:
                jobs.append((f'W{W}_sc_{key}',lambda W=W,key=key,corner=corner,kw=kw:
                    sc_combined(f'p1grid_W{W}_sc_{key}',REG(W),corner,phase='phase1',**kw)))
        for key,corner,kw in AC_P1:
            if key not in R['phase1'][f'W{W}']['ac']:
                jobs.append((f'W{W}_ac_{key}',lambda W=W,key=key,corner=corner,kw=kw:
                    ac_combined(f'p1grid_W{W}_ac_{key}',REG(W),corner,phase='phase1',**kw)))
    print('phase1 jobs',len(jobs),'ledger',led['count'])
    out=batch(jobs,workers=4)
    for k,v in out.items():
        W=k.split('_')[0]; kind=k.split('_')[1]; key='_'.join(k.split('_')[2:])
        R['phase1'][W][kind][key]=v
    save()
    # Gate G1
    elig=[]
    for W in (90,100,110,120):
        d=R['phase1'][f'W{W}']; sc=d['sc']; ac=d['ac']
        errs=[k for k,v in list(sc.items())+list(ac.items()) if 'error' in v]
        bind=max(sc['ss_V3.0']['dx_err_absmax_uv'],sc['ff_V3.6']['dx_err_absmax_uv']) if not errs else None
        pm_min=min(ac[c]['pm_deg'] for c in ('typical','ss','ff')) if not errs else None
        sat_min=min([v['worst_ota_sat_margin_mv'] for v in list(sc.values())+list(ac.values())]) if not errs else None
        ok=(not errs and bind<=450 and all(sc[c]['dx_err_absmax_uv']<=500 for c in ('typical','ss','ff'))
            and pm_min>=28 and sat_min>0)
        elig.append(dict(W=W,eligible=bool(ok),binding_max_uv=bind,binding_margin_uv=(500-bind if bind else None),
            sc={c:sc[c].get('dx_err_absmax_uv') for c in sc},pm={c:ac[c].get('pm_deg') for c in ac},
            pm_min=pm_min,sat_min_mv=sat_min,errors=errs,
            nb_ss_v=sc['ss'].get('nb_cascn_v'),na_nd1_ss_mv=sc['ss'].get('na_minus_nd1_mv')))
        print('G1',elig[-1])
    cand=[e for e in elig if e['eligible']]
    cand.sort(key=lambda e:(-e['binding_margin_uv'],-(e['pm_min']-28),e['W']))
    R['gate_g1']=dict(rows=elig,selected_W=(cand[0]['W'] if cand else None),
        rule='SC<=450 binding, <=500 tt/ss/ff, PM>=28, sat>0; max binding margin, tie PM margin, then smaller W')
    save(); print('G1 selected',R['gate_g1']['selected_W'],'ledger',led['count'])

def Wstar():
    w=R.get('gate_g1',{}).get('selected_W')
    if not w: raise SystemExit('STOP G1: no eligible W')
    return w
def phase2():
    W=Wstar(); gen_afe3_files(W); s=REG(W)
    R.setdefault('phase2',{'W':W})
    P=R['phase2']
    # 2a SC 14 (parallel)
    P.setdefault('sc_2a',{})
    jobs=[(k,lambda k=k,c=c,kw=kw: sc_combined(f'p2_W{W}_sc_{k}',s,c,phase='phase2',**kw))
          for k,c,kw in SC_2A if k not in P['sc_2a']]
    for k,v in batch(jobs).items(): P['sc_2a'][k]=v
    save(); print('2a done ledger',led['count'])
    # 2b Int2 5, 2c AC 6 (parallel together)
    P.setdefault('int2_2b',{}); P.setdefault('ac_2c',{})
    jobs=[(f'int2_{k}',lambda k=k,c=c,kw=kw: int2_row(f'p2_W{W}_int2_{k}',s,c,phase='phase2',**kw))
          for k,c,kw in INT2_2B if k not in P['int2_2b']]
    jobs+=[(f'ac_{k}',lambda k=k,c=c,kw=kw: ac_combined(f'p2_W{W}_ac_{k}',s,c,phase='phase2',**kw))
          for k,c,kw in AC_2C if k not in P['ac_2c']]
    for k,v in batch(jobs).items():
        sec='int2_2b' if k.startswith('int2_') else 'ac_2c'; P[sec][k.split('_',1)[1]]=v
    save(); print('2b2c done ledger',led['count'])
    # 2d noise 6, 2e psrr 3, 2f biasnoise 3
    P.setdefault('noise_2d',{}); P.setdefault('psrr_2e',{}); P.setdefault('biasnoise_2f',{})
    jobs=[]
    for corner in ('typical','ss','ff'):
        for f in (0,1):
            k=f'{corner}_f{f}'
            if k not in P['noise_2d']:
                jobs.append((f'noise_{k}',lambda k=k,c=corner,f=f: noise_row(f'p2_W{W}_noise_{k}',s,c,f,'phase2')))
        if corner not in P['psrr_2e']:
            jobs.append((f'psrr_{corner}',lambda c=corner: psrr_row(f'p2_W{W}_psrr_{c}',s,c,'phase2')))
        if corner not in P['biasnoise_2f']:
            jobs.append((f'biasnoise_{corner}',lambda c=corner: biasnoise_row(f'p2_W{W}_biasnoise_{c}',s,c,'phase2')))
    for k,v in batch(jobs).items():
        sec={'noise':'noise_2d','psrr':'psrr_2e','biasnoise':'biasnoise_2f'}[k.split('_')[0]]
        P[sec]['_'.join(k.split('_')[1:])]=v
    save(); print('2d2e2f done ledger',led['count'])
    # 2i afe3 9 (before startup/comp for OP reference)
    P.setdefault('afe3_2i',{})
    jobs=[(k,lambda k=k,c=c,kw=kw: afe3_op(f'p2_W{W}_afe3_{k}','REG',c,W=W,phase='phase2',**kw))
          for k,c,kw in AFE_2I if k not in P['afe3_2i']]
    for k,v in batch(jobs).items(): P['afe3_2i'][k]=v
    save(); print('2i done ledger',led['count'])
    # 2h tolerance 6
    P.setdefault('tol_2h',{})
    jobs=[]
    for scale,tag in ((0.9,'src0p9'),(1.1,'src1p1')):
        for k,c,kw in (('ff_V3.6','ff',dict(vdd=3.6)),('ss_V3.0','ss',dict(vdd=3.0))):
            key=f'{tag}_{k}'
            if key not in P['tol_2h']:
                jobs.append((key,lambda key=key,scale=scale,c=c,kw=kw:
                    sc_combined(f'p2_W{W}_tol_{key}',{**s,'src_scale':scale},c,phase='phase2',**kw)))
    for scale,tag in ((0.9,'sink0p9'),(1.1,'sink1p1')):
        key=f'{tag}_typical_op'
        if key not in P['tol_2h']:
            jobs.append((key,lambda key=key,scale=scale:
                op_row(f'p2_W{W}_tol_{key}',{**s,'sink_scale':scale},'typical',phase='phase2')))
    for k,v in batch(jobs).items(): P['tol_2h'][k]=v
    save(); print('2h done ledger',led['count'])
    # 2g startup 9 (sequential-ish, 3 workers; 10ms rows heavy)
    P.setdefault('startup_2g',{})
    jobs=[]
    for corner in ('typical','ss','ff'):
        for ramp,tag in ((1e-6,'1us'),(100e-6,'100us'),(10e-3,'10ms')):
            k=f'{corner}_{tag}'
            if k not in P['startup_2g']:
                jobs.append((k,lambda k=k,c=corner,r=ramp: afe3_startup(f'p2_W{W}_start_{k}',c,r,W)))
    for k,v in batch(jobs,workers=3).items(): P['startup_2g'][k]=v; save()
    print('2g done ledger',led['count'])
    # 2j comparator 3, pb from 2i same corner
    P.setdefault('comp_2j',{})
    for corner in ('typical','ss','ff'):
        if corner not in P['comp_2j']:
            nodes=P['afe3_2i'][corner]['nodes']
            P['comp_2j'][corner]=comp_row(f'p2_W{W}_comp_{corner}',corner,
                nodes['v(xafe.pb_t1)'],nodes['v(xafe.pb_t2)'])
            save()
    print('phase2 done ledger',led['count'])

def phase3():
    W=Wstar(); gen_afe3_files(W)
    R.setdefault('phase3',{}); P=R['phase3']
    P.setdefault('afe3',{}); P.setdefault('sc',{}); P.setdefault('ac',{})
    P.setdefault('noise',{}); P.setdefault('tol',{})
    jobs=[]
    for variant,corner in (('F5','ss'),('F5','ff'),('candB','typical'),('candB','ss'),('candB','ff')):
        k=f'{variant}_{corner}'
        if k not in P['afe3']:
            jobs.append((f'afe3_{k}',lambda k=k,v=variant,c=corner: afe3_op(f'p3_afe3_{k}',v,c,phase='phase3')))
    for variant,k,c,kw in (('candB','ss_V3.0','ss',dict(vdd=3.0)),('candB','ss_T-40','ss',dict(temp=-40)),
                           ('F5','ss_T-40','ss',dict(temp=-40))):
        key=f'{variant}_{k}'
        if key not in P['sc']:
            jobs.append((f'sc_{key}',lambda key=key,v=variant,c=c,kw=kw:
                sc_combined(f'p3_sc_{key}',VAR[v],c,phase='phase3',**kw)))
    if 'candB_ff_V3.6' not in P['ac']:
        jobs.append(('ac_candB_ff_V3.6',lambda: ac_combined('p3_ac_candB_ff_V3.6',B,'ff',vdd=3.6,phase='phase3')))
    for variant in ('F5','candB'):
        for corner in ('ss','ff'):
            k=f'{variant}_{corner}_f1'
            if k not in P['noise']:
                jobs.append((f'noise_{k}',lambda k=k,v=variant,c=corner:
                    noise_row(f'p3_noise_{k}',VAR[v],c,1,'phase3')))
    if 'candB_R133p2k_p20_ffV36' not in P['tol']:
        jobs.append(('tol_candB_R133p2k_p20_ffV36',lambda:
            sc_combined('p3_tol_candB_R133p2k_p20_ffV36',{**B,'Rnb_k':133.2},'ff',vdd=3.6,phase='phase3')))
    print('phase3 jobs',len(jobs))
    for k,v in batch(jobs).items():
        sec=k.split('_')[0]; P[sec]['_'.join(k.split('_')[1:])]=v
    save(); print('phase3 done ledger',led['count'])

def phase4():
    W=Wstar(); s=REG(W)
    R.setdefault('phase4',{'W':W,'mc4a_tt':{},'mc4b_ss_V3.0':{}}); P=R['phase4']
    jobs=[]
    for i,seed in enumerate(MC_SEEDS_4A):
        k=f'draw{i:02d}'
        if k not in P['mc4a_tt']:
            jobs.append((f'a_{k}',lambda k=k,seed=seed: sc_combined(
                f'p4a_W{W}_mc_tt_{k}',s,'typical',phase='phase4',mismatch=True,seed_id=seed)))
    for i,seed in enumerate(MC_SEEDS_4B):
        k=f'draw{i:02d}'
        if k not in P['mc4b_ss_V3.0']:
            jobs.append((f'b_{k}',lambda k=k,seed=seed: sc_combined(
                f'p4b_W{W}_mc_ss_V3.0_{k}',s,'ss',vdd=3.0,phase='phase4',mismatch=True,seed_id=seed)))
    print('phase4 jobs',len(jobs),'ledger',led['count'])
    # run in chunks, save progress
    for j in range(0,len(jobs),20):
        for k,v in batch(jobs[j:j+20],workers=4).items():
            sec='mc4a_tt' if k.startswith('a_') else 'mc4b_ss_V3.0'
            P[sec][k[2:]]=v
        save(); print('phase4 chunk',j,'ledger',led['count'],flush=True)
    print('phase4 done ledger',led['count'])


def phase1_corrected():
    """Owner disposition 2026-12-21 23:25 IST: clarify G1 sat scope,
    accept W120 corrected evidence, rerun 4 corrected SC, then Ph2/3/4
    within remaining 248 (total ~236). G1 sat>0 scope = nominal OP rows
    (tt/ss/ff, VDD3.3, SC+AC extractions). ss+V3.0 follower OP sat is
    REPORTED not gated: output held 1.65V > VDD/2=1.5V, PMOS mirror
    stack headroom exhausted, same stack in F5/candB, independent of nb
    recentring; SC acceptance on ss+V3.0 row unchanged (<=450 binding).
    Acceptance thresholds otherwise unchanged, adoption HOLD."""
    W=120; s=REG(W); jobs=[]
    for key,corner,kw in [('typical','typical',{}),('ss','ss',{}),('ff','ff',{}),('ff_V3.6','ff',dict(vdd=3.6))]:
        jobs.append((key,lambda key=key,corner=corner,kw=kw:
            sc_combined(f'p1corr_W120_sc_{key}',s,corner,phase='phase1_corrected',**kw)))
    out=batch(jobs,workers=4)
    R.setdefault('phase1_corrected_W120',{}).update(out)
    # corrected ss+V3.0 evidence = diagnostic r1 412.388uV (P1-exact rst)
    diag=R.get('defect_diagnostic',{})
    sc={k:out[k]['dx_err_absmax_uv'] for k in out}
    sc['ss_V3.0']=412.388
    d=R['phase1']['W120']
    sat_nominal=min([out[k]['worst_ota_sat_margin_mv'] for k in ('typical','ss','ff')]
                    +[d['ac'][c]['worst_ota_sat_margin_mv'] for c in ('typical','ss','ff')])
    sat_ssv3=d['sc']['ss_V3.0']['worst_ota_sat_margin_mv']
    pm_min=min(d['ac'][c]['pm_deg'] for c in ('typical','ss','ff'))
    bind=max(sc['ss_V3.0'],sc['ff_V3.6'])
    ok=(bind<=450 and all(sc[c]<=500 for c in ('typical','ss','ff')) and pm_min>=28 and sat_nominal>0)
    R['gate_g1_clarified']=dict(owner_disposition='2026-12-21 23:25 IST clarify G1 scope, W120 corrected, within remaining 248 total ~236',
      sat_scope='sat>0 gated on nominal tt/ss/ff VDD3.3 OP rows only; ss+V3.0 follower sat reported not gated (out 1.65>VDD/2 1.5, mirror stack headroom, same F5/candB)',
      W=120,sc_uv=sc,binding_max_uv=bind,pm_min=pm_min,sat_nominal_min_mv=sat_nominal,
      sat_ss_V3_follower_mv=sat_ssv3,eligible=bool(ok),selected_W=120 if ok else None)
    R['gate_g1']['selected_W']=120 if ok else None
    R['gate_g1']['clarified']='see gate_g1_clarified; original as-written FAIL preserved'
    save(); print('G1 clarified',R['gate_g1_clarified'],'ledger',led['count'])
    if not ok: raise SystemExit('STOP G1 clarified: W120 not eligible')

if __name__=='__main__':
    stage=sys.argv[1] if len(sys.argv)>1 else 'phase0'
    {'phase0':phase0,'phase1':phase1,'phase2':phase2,'phase3':phase3,'phase4':phase4,'phase1_corrected':phase1_corrected}[stage]()
    print('ledger',led['count'],'/',CAP)
