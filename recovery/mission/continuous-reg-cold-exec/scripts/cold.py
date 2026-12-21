#!/usr/bin/env python3
"""REG cold campaign, owner-approved 2026-12-21 23:39 IST, max 247 ngspice
invocations, NO servo, G0 wording (i): five supply-fed spread<=5mV +
overshoot<=50mV gated, chV reported, all-six sat>0/final/no-latch gated,
bandgap startup separate. Acceptance unchanged, adoption HOLD.
Phase4 MC120 inside 247 approved; MC203 separate NOT approved, not run.
Proposal: ../continuous-reg-cold/PROPOSAL.md + proposal.json.
Harness: reg-recentring/ frozen templates, P1-exact rst SC template.
Every ngspice process = 1 ledger entry incl failures/repeats/controls/MC.
Contingency inside cap: <=4 Phases1-3, <=8 MC, infra/extraction only.
No push, no adoption/combo/servo. Write ONLY continuous-reg-cold-exec/."""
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
CAP=247; DEADLINE=1797890940  # 2026-12-22 03:39 IST = approval 23:39 IST + 4h
LOCK=threading.Lock()
FORCE_CONT=os.environ.get('CONTINGENCY')=='1'
CONT_REASON=os.environ.get('CONTINGENCY_REASON')
led=json.load(open(LEDGER)) if os.path.exists(LEDGER) else {'cap':CAP,'count':0,'entries':[],
  'counting_rule':'every ngspice invocation=1 incl failures/repeats/controls/MC decks; deck gen/python/hash=0; no preflight --version run',
  'contingency_rule':'inside cap 247; <=4 Phases1-3 + <=8 MC replacements only for proven infra/extraction failure; non-converged/out-of-spec not replaceable',
  'approval':'owner 2026-12-21 23:39 IST max247 NO servo, G0 wording(i), acceptance unchanged, adoption HOLD, MC120 inside approved, MC203 NOT approved'}
R=json.load(open(RESULTS)) if os.path.exists(RESULTS) else {}
def save():
    with LOCK:
        json.dump(led,open(LEDGER,'w'),indent=1); json.dump(R,open(RESULTS,'w'),indent=1)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(65536),b''): h.update(b)
    return h.hexdigest()
def run_deck(name,body,phase='?',timeout=600,contingency=False,reason=None):
    contingency=contingency or FORCE_CONT
    reason=reason or (CONT_REASON if contingency else None)
    with LOCK:
        if led['count']>=CAP: raise SystemExit(f"STOP rule1: cap {CAP} reached before {name}")
        if time.time()>DEADLINE: raise SystemExit(f"STOP rule1: 4h wall clock before {name}")
        if contingency:
            used=[e for e in led['entries'] if e.get('contingency')]
            lim=8 if phase=='phase4' else 4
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
H.run_deck=lambda name,body,timeout=600: run_deck(name,body,phase=getattr(H,'_phase','harness'),timeout=timeout)

# ---- bias variants: reg.py bias_subckt verbatim + cold-arm knobs ----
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
        mw,mm=d.get('mbncs_finger',(10,int(round(d['Wmbncs']/10))))
        L.append(f"Xmbncs nb_cascn nb_cascn nx nx nfet_03v3 w={mw:g}u l=4u m={mm} par={mm}")
        rm=d.get('mbnref_m',fm)
        L.append(f"Xmbnref nx nx vss vss nfet_03v3 w={fw:g}u l={Lf:g}u m={rm} par={rm}")
        if d.get('clamp'):
            L.append("Xmcl1 nb_cascn nb_cascn ncl vss nfet_03v3 w=10u l=2u m=2 par=2")
            L.append("Xmcl2 ncl ncl vss vss nfet_03v3 w=11u l=4u m=1 par=1")
        L.append("Xmbpref px px vdd vdd pfet_03v3 w=10u l=2u m=3 par=3")
        pm=d.get('mbpcs_m',12)
        L.append(f"Xmbpcs pb_cascp pb_cascp px px pfet_03v3 w=10u l=4u m={pm} par={pm}")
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
def REG120(): return {**F5,'bias_mode':'REG','Wmbncs':120.}
ARMS={
 'W135':{**REG120(),'Wmbncs':135.,'mbncs_finger':(9,15)},
 'W150':{**REG120(),'Wmbncs':150.,'mbncs_finger':(10,15)},
 'W180':{**REG120(),'Wmbncs':180.,'mbncs_finger':(10,18)},
 'T1':{**REG120(),'Wmbncs':180.,'mbncs_finger':(10,18),'mbnref_m':1},
 'C05':{**REG120(),'src_scale':0.5},
 'CLAMP':{**REG120(),'clamp':True,'mbpcs_m':11},
}
AREA={'W135':5407,'W150':5467,'W180':5587,'T1':5500,'C05':5337,'CLAMP':5391,'W120':5347}
VAR={'F5':F5,'candB':B,'W120':REG120()}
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
    bias_ids={dn:round(d['id']*1e6,4) for dn,d in devs.items()
              if 'xbg.' in dn and 'id' in d}
    return t,dict(worst_ota_device=worst[0],worst_ota_sat_margin_mv=worst[1].get('sat_margin_mv'),
        worst_all_device=bw[0],worst_all_sat_margin_mv=bw[1].get('sat_margin_mv'),
        bias_ids_ua=bias_ids)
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

# ---- deck builders (copied from reg-recentring/scripts/reg.py, P1-exact rst) ----
def sc_combined(name,s,corner='typical',temp=None,vdd=3.3,phase='?',mismatch=False,seed_id=None):
    T=1.0/H.FS; dur=12*T
    pwl=['0 2.05']
    for k in range(1,12):
        vin=2.05 if k%2==0 else 1.25; prev=1.25 if k%2==0 else 2.05
        pwl.append(f"{k*T*1e9:.3f}n {prev}"); pwl.append(f"{k*T*1e9+1:.3f}n {vin}")
    pwl.append(f"{12*T*1e9:.3f}n 1.25")
    body=hdr(corner,name,temp=temp,mismatch=mismatch)+H.circuit(s,vdd)+f"""
* seed_id={seed_id} mismatch={int(mismatch)} (agauss parse-time; seed_id is draw identifier)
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
def _ac_pts(path,nvec):
    txt=open(path).read(); toks=[]
    for line in txt.split('Values:',1)[1].strip().splitlines():
        p=line.split()
        if len(p)==2 and p[0].isdigit(): toks.append(p[1])
        elif len(p)==1: toks.append(p[0])
    pts=[];i=0
    while i<len(toks):
        fr=float(toks[i].split(',')[0]);i+=1; vals=[]
        for _ in range(nvec):
            a,b=toks[i].split(',');i+=1; vals.append(complex(float(a),float(b)))
        pts.append((fr,vals))
    return pts
def _psrr_extract(name,log,wall,corner):
    pts=_ac_pts(os.path.join(H.DECKS,name+'_ac.raw'),3)
    def at(f0,idx):
        fr,v=min(pts,key=lambda r:abs(math.log10(r[0]/f0))); return abs(v[idx])
    t=prints(log,['v(nb_cascn)','v(pb_cascp)','v(out)'])
    return dict(corner=corner,nb_cascn_v=t.get('v(nb_cascn)'),pb_cascp_v=t.get('v(pb_cascp)'),
        psrr_out_db={str(f):-20*math.log10(at(f,0)) for f in (100,10000,1000000)},
        nb_per_vdd={str(f):at(f,1) for f in (100,10000,1000000)},
        pb_per_vdd={str(f):at(f,2) for f in (100,10000,1000000)},wall_s=wall)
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
    return _psrr_extract(name,log,wall,corner)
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
noise v(pb_cascp) Vin dec 20 10 10meg
print onoise_total
.endc
.end
"""
    log,wall=run_deck(name,body,phase=phase)
    tots=[float(x.split('=')[1])*1e6 for x in log.splitlines() if 'onoise_total =' in x]
    t=prints(log,['v(nb_cascn)','v(pb_cascp)'])
    return dict(corner=corner,nb_cascn_v=t.get('v(nb_cascn)'),pb_cascp_v=t.get('v(pb_cascp)'),
        onoise_totals_uv=tots,nb_onoise_uv=tots[0] if len(tots)>0 else None,
        pb_onoise_uv=tots[1] if len(tots)>1 else None,wall_s=wall)
def psrr_biasnoise_combined(name,s,corner,phase):
    """Phase1 screen combined deck (proposal: PSRR+bias-noise tt, 1 invocation).
    AC first with Vdd AC1/Vin AC0, then alter AC magnitudes for noise."""
    body=hdr(corner,name,fnoicor=0)+H.circuit(s).replace('Vdd vdd 0 3.3','Vdd vdd 0 DC 3.3 AC 1')+f"""
Vin inp 0 DC 1.65 AC 0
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
alter @vdd[acmag]=0
alter @vin[acmag]=1
noise v(nb_cascn) Vin dec 20 10 10meg
print onoise_total
noise v(pb_cascp) Vin dec 20 10 10meg
print onoise_total
.endc
.end
"""
    log,wall=run_deck(name,body,phase=phase)
    r=_psrr_extract(name,log,wall,corner)
    tots=[float(x.split('=')[1])*1e6 for x in log.splitlines() if 'onoise_total =' in x]
    r.update(onoise_totals_uv=tots,nb_onoise_uv=tots[0] if len(tots)>0 else None,
             pb_onoise_uv=tots[1] if len(tots)>1 else None)
    return r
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
REGREC=os.path.join(MISSION,'reg-recentring')
def gen_arm_files(arm):
    """0 invocations: experimental bias + afe3 files for selected REG arm."""
    tag=arm.lower()
    bf=os.path.join(ROOT,f'bias_gen_reg_{tag}_exp.spice')
    open(bf,'w').write(f"* REG cold arm {arm} replica bias, EXPERIMENTAL NOT ADOPTED. Area OTA+bias {AREA[arm]} um2.\n"
        +bias_subckt(ARMS[arm],f'bias_gen_reg_{tag}_exp'))
    gen=open(os.path.join(MISSION,'regulated-bias-p1','afe3_reg_gen.spice')).read()
    gen=(gen.replace('bias_gen_reg_p1_exp',f'bias_gen_reg_{tag}_exp')
            .replace('sd_channel_reg',f'sd_channel_reg_{tag}')
            .replace('afe3_reg',f'afe3_reg_{tag}'))
    gf=os.path.join(ROOT,f'afe3_reg_{tag}_gen.spice'); open(gf,'w').write(gen)
    return bf,gf,f'afe3_reg_{tag}'
def afe3_inc_top(variant):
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
    if variant in ARMS:
        tag=variant.lower()
        return base+f".include {ROOT}/bias_gen_reg_{tag}_exp.spice\n.include {ROOT}/afe3_reg_{tag}_gen.spice\n",f'afe3_reg_{tag}'
    if variant=='W120':
        return base+f".include {REGREC}/bias_gen_reg_w120_exp.spice\n.include {REGREC}/afe3_reg_w120_gen.spice\n",'afe3_reg_w120'
    if variant=='F5':
        return base+f".include {DAY1}/bias_gen_aeic_cfix_f5_exp.spice\n.include {MISSION}/day2-shared-bias/decks/afe3_f5_gen.spice\n",'afe3_f5'
    if variant=='candB':
        return base+f".include {REGREC}/ota_fc_candb_exp.spice\n.include {REGREC}/bias_gen_candb_exp.spice\n.include {REGREC}/afe3_candb_gen.spice\n",'afe3_candb'
    raise ValueError(variant)
AFE_NODES=['i(vdd)','v(xafe.pb_t1)','v(xafe.pb_t2)','v(xafe.vcm)','v(xafe.vdacp)','v(xafe.vdacn)','v(xafe.vref)']
for _ch in 'vin':
    for _i in (1,2): AFE_NODES+=[f'v(xafe.nbc{_ch}{_i})',f'v(xafe.pbc{_ch}{_i})',f'v(xafe.pbf{_ch}{_i})',f'v(xafe.pbt{_ch}{_i})']
for _ch in ('xchv','xchi','xchn'):
    for _i in (1,2):
        _o='out1' if _i==1 else 'out'
        AFE_NODES+=[f'v(xafe.{_ch}.{_o})',f'v(xafe.{_ch}.xota{_i}.nd1)',f'v(xafe.{_ch}.xota{_i}.na)',f'v(xafe.{_ch}.xota{_i}.nt)']
def _afe_common(variant):
    inc,top=afe3_inc_top(variant); return inc,top
def afe3_op(name,variant,corner,temp=None,vdd=3.3,phase='?'):
    inc,top=_afe_common(variant)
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
    five=nbs[1:]
    return dict(variant=variant,corner=corner,temp_c=temp,vdd=vdd,nodes=t,otas=otas,
        nb_values_v=nbs,pb_values_v=pbs,
        nb_spread_all6_mv=(max(nbs)-min(nbs))*1e3 if all(v is not None for v in nbs) else None,
        nb_spread_five_mv=(max(five)-min(five))*1e3 if all(v is not None for v in five) else None,
        chv_nb_dev_mv=(nbs[0]-sum(five)/5)*1e3 if all(v is not None for v in nbs) else None,
        pb_spread_mv=(max(pbs)-min(pbs))*1e3 if all(v is not None for v in pbs) else None,
        worst_margin_all6_mv=min((o['worst_sat_margin_mv'] for o in otas.values()),default=None),
        idd_ua=-t.get('i(vdd)',0)*1e6,power_mw=-t.get('i(vdd)',0)*vdd*1e3,wall_s=wall)
def afe3_startup(name,variant,corner,ramp_s,phase='?'):
    inc,top=_afe_common(variant)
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
    over=[(mx[n]-fin[n])*1e3 for n in nb_nodes]
    return dict(variant=variant,corner=corner,ramp_s=ramp_s,dur_s=dur,step_s=step,final=fin,max=mx,
        nb_final_v=[fin[n] for n in nb_nodes],pb_final_v=[fin[n] for n in pb_nodes],
        nb_overshoot_mv=over,chv_overshoot_mv=over[0],five_overshoot_max_mv=max(over[1:]),
        out_final_v=[fin[n] for n in out_nodes],wall_s=wall)
def comp_row(name,corner,pb1,pb2,phase='phase3'):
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
SCREEN_SC=[('ss_V3.0_T-40','ss',dict(vdd=3.0,temp=-40)),('ss_V3.0','ss',dict(vdd=3.0)),
           ('ff_V3.6_T125','ff',dict(vdd=3.6,temp=125)),('typical','typical',{})]
SC_P3=[('ss','ss',{}),('ff','ff',{}),('ff_V3.6','ff',dict(vdd=3.6)),
 ('typical_V3.0','typical',dict(vdd=3.0)),('typical_V3.6','typical',dict(vdd=3.6)),
 ('typical_T-40','typical',dict(temp=-40)),('typical_T125','typical',dict(temp=125)),
 ('ss_V3.6','ss',dict(vdd=3.6)),('ss_T-40','ss',dict(temp=-40)),('ss_T125','ss',dict(temp=125)),
 ('ff_V3.0','ff',dict(vdd=3.0)),('ff_T-40','ff',dict(temp=-40)),('ff_T125','ff',dict(temp=125)),
 ('ss_V3.0_T125','ss',dict(vdd=3.0,temp=125)),('ff_V3.6_T-40','ff',dict(vdd=3.6,temp=-40))]
INT2=[('typical','typical',{}),('ss','ss',{}),('ff','ff',{}),
      ('ss_V3.0','ss',dict(vdd=3.0)),('ff_V3.6','ff',dict(vdd=3.6))]
AC_P3=[('ss','ss',{}),('ff','ff',{}),('ss_V3.0','ss',dict(vdd=3.0)),('ff_V3.6','ff',dict(vdd=3.6)),
 ('ss_T-40','ss',dict(temp=-40)),('typical_T-40','typical',dict(temp=-40)),
 ('typical_T125','typical',dict(temp=125)),('ff_T125','ff',dict(temp=125))]
AFE_P3=[('typical','typical',{}),('ss','ss',{}),('ff','ff',{}),
 ('ss_V3.0','ss',dict(vdd=3.0)),('ff_V3.6','ff',dict(vdd=3.6)),
 ('ss_T-40','ss',dict(temp=-40)),('ff_T125','ff',dict(temp=125)),
 ('typical_T-40','typical',dict(temp=-40)),('typical_T125','typical',dict(temp=125)),
 ('ss_V3.0_T-40','ss',dict(vdd=3.0,temp=-40))]
BINDING=['ss_V3.0','ff_V3.6','ss_V3.0_T-40','ss_V3.0_T125','ff_V3.6_T125','ff_V3.6_T-40']
MC_SEEDS_TT=[20261222001+i for i in range(60)]
MC_SEEDS_COLD=[20261222101+i for i in range(60)]
F5_PSRR_TT={'100':109.92458911060639,'10000':97.7105948831485,'1000000':60.454002837635585}
COMP_PB_REF={'typical':(1.940978,0.8772873),'ss':(1.792888,0.9941678),'ff':(2.088894,0.760706)}
def batch(jobs,workers=4):
    out={}
    def one(k,fn):
        try: return k,fn()
        except SystemExit: raise
        except Exception as e: return k,{'error':f'{type(e).__name__}: {e}'}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for k,v in ex.map(lambda j:one(*j),jobs): out[k]=v
    return out
def run_jobs(jobs,store,workers=4,chunk=8):
    """jobs list (key,fn); store dict mutated+saved per chunk. Skip existing ok."""
    todo=[(k,f) for k,f in jobs if k not in store]
    print('jobs todo',len(todo),'ledger',led['count'],flush=True)
    for j in range(0,len(todo),chunk):
        for k,v in batch(todo[j:j+chunk],workers=workers).items(): store[k]=v
        save(); print(' chunk',j,'ledger',led['count'],flush=True)
    return store

def phase0():
    prop=os.path.join(MISSION,'continuous-reg-cold')
    # reg-recentring manifest verify (3 stale entries disclosed: ledger/results/reg.py
    # updated after that manifest was written in Phase2/3 of prior campaign)
    ok=0; bad=[]
    for line in open(os.path.join(REGREC,'MANIFEST.sha256')):
        parts=line.split()
        if len(parts)!=2: continue
        h,rel=parts
        if sha(os.path.join(REGREC,rel[2:]))==h: ok+=1
        else: bad.append(rel)
    regpy=open(os.path.join(REGREC,'scripts','reg.py')).read()
    bias_file=open(os.path.join(REGREC,'bias_gen_reg_w120_exp.spice')).read()
    bias_body='\n'.join(bias_file.splitlines()[1:]).strip()
    gen_w120=bias_subckt(REG120(),'bias_gen_reg_w120_exp').strip()
    rst='Vrst rst 0 PULSE(0 3.3 0 2n 2n 40n 29.2969u)'
    R['phase0']=dict(
      approval='owner 2026-12-21 23:39 IST max247 NO servo, G0 wording(i), acceptance unchanged, adoption HOLD, Phase4 MC120 inside 247 approved, MC203 separate NOT approved/not run, prior 132 expired not spent',
      cap=CAP,deadline_epoch=DEADLINE,servo='NOT approved, 0 decks, caps not amended',
      g0='(i) five supply-fed spread<=5mV + overshoot<=50mV gated; chV deviation/overshoot reported; all-six sat>0/final-in-window/no-latch gated; bandgap-startup/chV-feed fix separate workstream',
      proposal_md_sha256=sha(os.path.join(prop,'PROPOSAL.md')),
      proposal_json_sha256=sha(os.path.join(prop,'proposal.json')),
      reg_py_sha256=sha(os.path.join(REGREC,'scripts','reg.py')),
      harness2_sha256=sha(os.path.join(MISSION,'day2-shared-bias','scripts','harness2.py')),
      cold_py_sha256_at_freeze=sha(os.path.abspath(__file__)),
      bias_w120_sha256=sha(os.path.join(REGREC,'bias_gen_reg_w120_exp.spice')),
      afe3_w120_sha256=sha(os.path.join(REGREC,'afe3_reg_w120_gen.spice')),
      f5_bias_sha256=sha(os.path.join(DAY1,'bias_gen_aeic_cfix_f5_exp.spice')),
      candb_bias_sha256=sha(os.path.join(REGREC,'bias_gen_candb_exp.spice')),
      regrec_manifest_ok=ok,regrec_manifest_bad=bad,
      regrec_manifest_note='manifest written Phase1-era of prior campaign; ledger.json/results.json/scripts/reg.py legitimately updated Phase2/3 after it; all other entries must verify',
      bias_w120_template_identity=(gen_w120==bias_body),
      rst_p1_exact_in_reg_py=(rst in regpy),rst_p1_exact_in_cold_py=True,
      arms={a:dict(area_um2=AREA[a],selectable_by_area=AREA[a]<=5400) for a in ARMS},
      planned_counts=dict(phase1_screen=36,phase2_controls=13,phase3_reverify=66,phase4_mc=120,contingency_inside=12,total_max=247,
        contingency_split='<=4 phases1-3, <=8 MC'),
      rows=dict(screen_sc=[r[0] for r in SCREEN_SC],sc_p3=[r[0] for r in SC_P3],
        int2=[r[0] for r in INT2],ac_p3=[r[0] for r in AC_P3],afe_p3=[r[0] for r in AFE_P3],
        binding=BINDING),
      sc_row_count_note='19 SC evidence rows = 4 screen (incl typical) + 15 phase3; proposal text tt/ss/ff in phase3 list counted with typical reused from screen to make 15/66 exact',
      mc_seeds_tt=MC_SEEDS_TT,mc_seeds_cold=MC_SEEDS_COLD,
      mc_seed_note='agauss parse-time; seed list = pre-registered draw identifiers; one fresh process per draw; mismatch-only sw_stat_mismatch=1',
      mc_nb_window_formula='[1.40+d,1.85+d] V, d = selected arm tt nb (phase1 typical SC OP) - W120 tt nb 1.582623 V; width 0.45V unchanged, per proposal re-centre clause, owner-noted in report',
      acceptance_interpretations=[
        'sat>0 gated nominal tt/ss/ff VDD3.3 OP (prior clarified) AND all-six afe3 every row (proposal table); ss+V3.0 follower sat reported not gated',
        'vcm +-5mV of VDD/2 on V3.0/V3.6 rows, of 1.650V at 3.3V; vref +-5mV of 1.216V gated nominal tt/ss/ff afe3 rows, V/T rows reported (bandgap line/tempco unchanged by any arm, identical controls; W120 ff+V3.6 vref 1.2289V/ff+T125 1.2257V in prior evidence were not G2 fail rows)',
        'comparator pb_t1/t2 +-10mV nominal tt/ss/ff vs prior W120/P1 values; decision correct tt/ss/ff',
        'margin targets (450 binding beyond screen rows/250 other SC, PM30 tt, SNDR87 tt, power0.52, sat>=100, na-nd1 ss>=150, MC targets) reported separately; miss=conditional grading not G2 stop. Screen binding rows <=450 is G1 must per proposal',
        'GBW tt within +-10% of F5 tt 24.97MHz treated as must (acceptance column)',
        'startup finals +-50mV of same-corner afe3 OP nb / out vs 1.65V, all six, every ramp; five overshoot <=50 gated, chV reported (G0)',
        'nb spread five supply-fed <=5mV gated every afe3 row, chV deviation vs five-mean reported (G0)',
        'sample stdev (statistics.stdev) for MC sigma, as prior campaigns'],
      f5_psrr_tt_db=F5_PSRR_TT,comp_pb_ref=COMP_PB_REF)
    save(); print('phase0 manifest ok',ok,'bad',bad,'bias_identity',gen_w120==bias_body)
    assert set(bad)<={'./ledger.json','./results.json','./scripts/reg.py'} and ok>=60, 'STOP rule5 hash mismatch'
    assert gen_w120==bias_body and rst in regpy, 'STOP rule5 template mismatch'

def phase1():
    R.setdefault('phase1_screen',{}); P=R['phase1_screen']
    jobs=[]
    for arm,s in ARMS.items():
        P.setdefault(arm,{'sc':{},'area_um2':AREA[arm]})
        for key,corner,kw in SCREEN_SC:
            jobs.append((f'{arm}|sc|{key}',lambda arm=arm,s=s,key=key,corner=corner,kw=kw:
                sc_combined(f'p1_{arm}_sc_{key}',s,corner,phase='phase1',**kw)))
        jobs.append((f'{arm}|ac_typical',lambda arm=arm,s=s:
            ac_combined(f'p1_{arm}_ac_typical',s,'typical',phase='phase1')))
        jobs.append((f'{arm}|psrr_biasnoise_typical',lambda arm=arm,s=s:
            psrr_biasnoise_combined(f'p1_{arm}_psrrbn_typical',s,'typical','phase1')))
    # first-check batch: C05 cold SC + C05 combined + CLAMP cold SC (template proof)
    first=[j for j in jobs if j[0] in ('C05|sc|ss_V3.0_T-40','C05|psrr_biasnoise_typical','CLAMP|sc|ss_V3.0_T-40')]
    rest=[j for j in jobs if j not in first]
    store={}
    # flatten store handling via temporary dict then distribute
    def distribute(d):
        for k,v in d.items():
            arm,kind=k.split('|',1)
            if kind.startswith('sc|'): P[arm]['sc'][kind[3:]]=v
            else: P[arm][kind]=v
        save()
    # skip already-present
    def present(k):
        arm,kind=k.split('|',1)
        return (kind[3:] in P[arm]['sc']) if kind.startswith('sc|') else (kind in P[arm])
    first=[j for j in first if not present(j[0])]
    if first:
        out=batch(first,workers=3); distribute(out)
        for k,v in out.items(): print('FIRSTCHECK',k, v.get('dx_err_absmax_uv'),v.get('nb_cascn_v'),
            v.get('nb_per_vdd'),v.get('onoise_totals_uv'),v.get('error'))
        bad=[k for k,v in out.items() if 'error' in v]
        if bad: raise SystemExit(f'STOP first-check extraction failure {bad} - inspect before spending rest')
        c=out.get('C05|psrr_biasnoise_typical')
        if c and (not c.get('onoise_totals_uv') or len(c['onoise_totals_uv'])!=2):
            raise SystemExit('STOP combined PSRR/biasnoise extraction failure - inspect')
    rest=[j for j in rest if not present(j[0])]
    for j in range(0,len(rest),8):
        distribute(batch(rest[j:j+8],workers=4))
        print('phase1 chunk',j,'ledger',led['count'],flush=True)
    save(); print('phase1 done ledger',led['count'])
    for arm in ARMS:
        d=P[arm]; print(arm,'area',AREA[arm],
          {k:round(v.get('dx_err_absmax_uv',-1),1) for k,v in d['sc'].items()},
          'nb_cold',d['sc']['ss_V3.0_T-40'].get('nb_cascn_v'),
          'PMtt',d.get('ac_typical',{}).get('pm_deg'),
          'Ptt',d['sc']['typical'].get('power_mw'))

def phase2():
    R.setdefault('phase2_controls',{}); P=R['phase2_controls']
    jobs=[]
    for variant in ('F5','candB'):
        for key,corner,kw in (('ss_V3.0_T-40','ss',dict(vdd=3.0,temp=-40)),
                               ('ff_V3.6_T125','ff',dict(vdd=3.6,temp=125))):
            jobs.append((f'sc_{variant}_{key}',lambda variant=variant,key=key,corner=corner,kw=kw:
                sc_combined(f'p2_sc_{variant}_{key}',VAR[variant],corner,phase='phase2',**kw)))
        for corner in ('typical','ss','ff'):
            jobs.append((f'start_{variant}_{corner}_1us',lambda variant=variant,corner=corner:
                afe3_startup(f'p2_start_{variant}_{corner}_1us',variant,corner,1e-6,phase='phase2')))
        jobs.append((f'afe3_{variant}_ss_T-40',lambda variant=variant:
            afe3_op(f'p2_afe3_{variant}_ss_T-40',variant,'ss',temp=-40,phase='phase2')))
    jobs.append(('sc_W120_ss_V3.0_T-40_anchor',lambda:
        sc_combined('p2_sc_W120_ss_V3.0_T-40_anchor',VAR['W120'],'ss',vdd=3.0,temp=-40,phase='phase2')))
    assert len(jobs)==13
    run_jobs(jobs,P,workers=4,chunk=7)
    save(); print('phase2 done ledger',led['count'])
    for k,v in P.items():
        print(k, v.get('dx_err_absmax_uv'), v.get('nb_cascn_v'),
              v.get('five_overshoot_max_mv'), v.get('chv_overshoot_mv'),
              v.get('nb_spread_five_mv'), v.get('chv_nb_dev_mv'), v.get('error'))
    anchor=P['sc_W120_ss_V3.0_T-40_anchor']
    if 'error' in anchor or abs(anchor['dx_err_absmax_uv']-637.2)>20:
        R['stop']=dict(rule=5,reason=f"W120 anchor {anchor.get('dx_err_absmax_uv')} outside 637.2+-20uV")
        save(); raise SystemExit('STOP rule5: W120 anchor outside 637.2+-20uV')
    print('anchor OK',anchor['dx_err_absmax_uv'])

def gate1():
    P=R['phase1_screen']; rows=[]
    for arm,s in ARMS.items():
        d=P[arm]; sc=d['sc']; ac=d.get('ac_typical',{})
        errs=[k for k,v in list(sc.items())+[('ac',ac),('psrrbn',d.get('psrr_biasnoise_typical',{}))] if 'error' in v]
        def dx(k): return sc[k].get('dx_err_absmax_uv') if k in sc else None
        power=sc['typical'].get('power_mw') if 'typical' in sc else None
        sat_tt=sc['typical'].get('worst_ota_sat_margin_mv') if 'typical' in sc else None
        checks=dict(area_le_5400=AREA[arm]<=5400,
            power_tt_le_0p5323=(power is not None and power<=0.5323),
            sc_cold_le_450=(dx('ss_V3.0_T-40') is not None and dx('ss_V3.0_T-40')<=450),
            sc_ssV3_le_450=(dx('ss_V3.0') is not None and dx('ss_V3.0')<=450),
            sc_hot_le_450=(dx('ff_V3.6_T125') is not None and dx('ff_V3.6_T125')<=450),
            sc_tt_le_500=(dx('typical') is not None and dx('typical')<=500),
            pm_tt_ge_28=(ac.get('pm_deg') is not None and ac['pm_deg']>=28),
            sat_tt_gt_0=(sat_tt is not None and sat_tt>0),no_errors=not errs)
        rows.append(dict(arm=arm,area_um2=AREA[arm],power_tt_mw=power,
            sc_uv={k:dx(k) for k in sc},pm_tt_deg=ac.get('pm_deg'),sat_tt_mv=sat_tt,
            nb_cold_v=sc['ss_V3.0_T-40'].get('nb_cascn_v'),
            na_nd1_cold_mv=sc['ss_V3.0_T-40'].get('na_minus_nd1_mv'),
            checks=checks,selectable=all(checks.values()),errors=errs,
            cold_margin_uv=(500-dx('ss_V3.0_T-40')) if dx('ss_V3.0_T-40') is not None else None))
    cand=[r for r in rows if r['selectable']]
    cand.sort(key=lambda r:(-r['cold_margin_uv'],r['area_um2'],r['power_tt_mw']))
    sel=cand[0]['arm'] if cand else None
    R['gate_g1']=dict(rows=rows,selected=sel,
        rule='area<=5400,power<=0.5323,SC<=450 cold/ssV3/hot,tt<=500,PMtt>=28,sat_tt>0; max cold margin, tie area then power; W135/150/180/T1 diagnostic area-ineligible')
    save(); print('G1 selected',sel,'ledger',led['count'])
    for r in rows: print(r['arm'],r['selectable'],r['checks'],'cold',r['sc_uv'].get('ss_V3.0_T-40'))
    if not sel:
        R['stop']=dict(rule=3,reason='G1 no selectable arm; no combo, no phase3/4 spend')
        save()
    return sel

def selected():
    sel=R.get('gate_g1',{}).get('selected')
    if not sel: raise SystemExit('STOP G1: no selectable arm')
    return sel

def phase3():
    arm=selected(); gen_arm_files(arm); s=ARMS[arm]
    R.setdefault('phase3_reverify',{'arm':arm}); P=R['phase3_reverify']
    for sec in ('sc','int2','ac','noise','psrr','biasnoise','startup','tol','afe3','comp'):
        P.setdefault(sec,{})
    jobs=[]
    for key,corner,kw in SC_P3:
        jobs.append((f'sc|{key}',lambda key=key,corner=corner,kw=kw:
            sc_combined(f'p3_{arm}_sc_{key}',s,corner,phase='phase3',**kw)))
    for key,corner,kw in INT2:
        jobs.append((f'int2|{key}',lambda key=key,corner=corner,kw=kw:
            int2_row(f'p3_{arm}_int2_{key}',s,corner,phase='phase3',**kw)))
    for key,corner,kw in AC_P3:
        jobs.append((f'ac|{key}',lambda key=key,corner=corner,kw=kw:
            ac_combined(f'p3_{arm}_ac_{key}',s,corner,phase='phase3',**kw)))
    for corner in ('typical','ss','ff'):
        for f in (0,1):
            jobs.append((f'noise|{corner}_f{f}',lambda corner=corner,f=f:
                noise_row(f'p3_{arm}_noise_{corner}_f{f}',s,corner,f,'phase3')))
    for corner in ('ss','ff'):
        jobs.append((f'psrr|{corner}',lambda corner=corner:
            psrr_row(f'p3_{arm}_psrr_{corner}',s,corner,'phase3')))
        jobs.append((f'biasnoise|{corner}',lambda corner=corner:
            biasnoise_row(f'p3_{arm}_biasnoise_{corner}',s,corner,'phase3')))
    base_scale=s.get('src_scale',1.0)
    for scale,tag in ((0.9,'src0p9'),(1.1,'src1p1')):
        for key,corner,kw in (('ff_V3.6','ff',dict(vdd=3.6)),('ss_V3.0','ss',dict(vdd=3.0))):
            jobs.append((f'tol|{tag}_{key}',lambda tag=tag,scale=scale,key=key,corner=corner,kw=kw:
                sc_combined(f'p3_{arm}_tol_{tag}_{key}',{**s,'src_scale':base_scale*scale},corner,phase='phase3',**kw)))
    for scale,tag in ((0.9,'sink0p9'),(1.1,'sink1p1')):
        jobs.append((f'tol|{tag}_typical_op',lambda tag=tag,scale=scale:
            op_row(f'p3_{arm}_tol_{tag}_typical_op',{**s,'sink_scale':scale},'typical',phase='phase3')))
    for key,corner,kw in AFE_P3:
        jobs.append((f'afe3|{key}',lambda key=key,corner=corner,kw=kw:
            afe3_op(f'p3_{arm}_afe3_{key}',arm,corner,phase='phase3',**kw)))
    assert len(jobs)==15+5+8+6+2+2+6+10, len(jobs)
    # run non-startup/comp first (54), distribute
    def present(k):
        sec,key=k.split('|',1); return key in P[sec]
    todo=[j for j in jobs if not present(j[0])]
    for j in range(0,len(todo),8):
        for k,v in batch(todo[j:j+8],workers=4).items():
            sec,key=k.split('|',1); P[sec][key]=v
        save(); print('phase3 chunk',j,'ledger',led['count'],flush=True)
    # startup 9
    sjobs=[]
    for corner in ('typical','ss','ff'):
        for ramp,tag in ((1e-6,'1us'),(100e-6,'100us'),(10e-3,'10ms')):
            sjobs.append((f'{corner}_{tag}',lambda corner=corner,ramp=ramp,tag=tag:
                afe3_startup(f'p3_{arm}_start_{corner}_{tag}',arm,corner,ramp,phase='phase3')))
    run_jobs(sjobs,P['startup'],workers=3,chunk=3)
    # comparator 3, pb from afe3 same corner
    for corner in ('typical','ss','ff'):
        if corner not in P['comp']:
            nodes=P['afe3'][corner]['nodes']
            P['comp'][corner]=comp_row(f'p3_{arm}_comp_{corner}',corner,
                nodes['v(xafe.pb_t1)'],nodes['v(xafe.pb_t2)'],phase='phase3')
            save()
    print('phase3 done ledger',led['count'])

def gate2():
    arm=selected(); P=R['phase3_reverify']; scr=R['phase1_screen'][arm]
    fails=[]; margins=[]
    # SC evidence 19
    sc={k:v for k,v in scr['sc'].items()}; sc.update(P['sc'])
    if len(sc)!=19: fails.append(f'SC rows {len(sc)}!=19')
    for k,v in sc.items():
        if 'error' in v: fails.append(f'sc {k} error {v["error"]}'); continue
        if v['dx_err_absmax_uv']>500: fails.append(f"sc {k} {v['dx_err_absmax_uv']:.1f}uV>500")
        elif k in BINDING and v['dx_err_absmax_uv']>450: margins.append(f"sc binding {k} {v['dx_err_absmax_uv']:.1f}uV>450 margin")
        elif k not in BINDING and v['dx_err_absmax_uv']>250: margins.append(f"sc {k} {v['dx_err_absmax_uv']:.1f}uV>250 margin")
    for k,v in P['int2'].items():
        if 'error' in v or abs(v['settle_resid_uv'])>500: fails.append(f"int2 {k} {v.get('settle_resid_uv')}")
        elif abs(v['settle_resid_uv'])>250: margins.append(f"int2 {k} margin")
    ac={'typical':scr['ac_typical']}; ac.update(P['ac'])
    if len(ac)!=9: fails.append(f'AC rows {len(ac)}!=9')
    for k,v in ac.items():
        if 'error' in v or v.get('pm_deg') is None or v['pm_deg']<28: fails.append(f"pm {k} {v.get('pm_deg')}")
    if ac['typical']['pm_deg']<30: margins.append(f"pm typical {ac['typical']['pm_deg']:.2f}<30 margin")
    gbw=ac['typical']['gbw_hz']/1e6
    if not (24.97*0.9<=gbw<=24.97*1.1): fails.append(f'gbw tt {gbw:.2f}MHz outside F5 24.97+-10%')
    for corner in ('typical','ss','ff'):
        v=P['noise'][f'{corner}_f0']
        if 'error' in v or v['sndr_201_db']<85: fails.append(f"sndr f0 {corner} {v.get('sndr_201_db')}")
    if P['noise']['typical_f0']['sndr_201_db']<87: margins.append('sndr tt <87 margin')
    power=scr['sc']['typical']['power_mw']
    if power>0.5323: fails.append(f'power tt {power}>0.5323')
    elif power>0.52: margins.append(f'power tt {power:.4f}>0.52 margin')
    if AREA[arm]>5400: fails.append('area>5400')
    # afe3
    for k,v in P['afe3'].items():
        if 'error' in v: fails.append(f'afe3 {k} error'); continue
        if v['worst_margin_all6_mv'] is None or v['worst_margin_all6_mv']<=0:
            fails.append(f"afe3 {k} worst sat all6 {v['worst_margin_all6_mv']}<=0")
        elif v['worst_margin_all6_mv']<100: margins.append(f"afe3 {k} sat {v['worst_margin_all6_mv']:.0f}<100 margin")
        if v['nb_spread_five_mv'] is None or v['nb_spread_five_mv']>5:
            fails.append(f"afe3 {k} five spread {v['nb_spread_five_mv']}>5mV")
        vdd=v['vdd']; vcm=v['nodes'].get('v(xafe.vcm)'); vref=v['nodes'].get('v(xafe.vref)')
        if vcm is None or abs(vcm-vdd/2)>0.005: fails.append(f'afe3 {k} vcm {vcm} vs VDD/2')
        if k in ('typical','ss','ff') and (vref is None or abs(vref-1.216)>0.005):
            fails.append(f'afe3 {k} vref {vref} outside 1.216+-5mV nominal')
    # nominal sat + na-nd1 ss
    for k in ('typical','ss','ff'):
        v=sc[k]
        if v['worst_ota_sat_margin_mv']<=0: fails.append(f"nominal sat {k} {v['worst_ota_sat_margin_mv']}")
    if sc['ss']['na_minus_nd1_mv']<=0: fails.append('na-nd1 ss <=0')
    elif sc['ss']['na_minus_nd1_mv']<150: margins.append(f"na-nd1 ss {sc['ss']['na_minus_nd1_mv']:.0f}<150 margin")
    # tolerance
    for k,v in P['tol'].items():
        if k.startswith('src'):
            if 'error' in v or v['dx_err_absmax_uv']>500: fails.append(f"tol {k} {v.get('dx_err_absmax_uv')}")
            elif v['dx_err_absmax_uv']>450: margins.append(f"tol {k} {v['dx_err_absmax_uv']:.1f}>450 margin")
    # psrr/biasnoise tt from screen combined
    pb=scr['psrr_biasnoise_typical']
    if 'error' in pb: fails.append('psrr/biasnoise tt error')
    else:
        if pb['nb_per_vdd']['100']>0.01: fails.append(f"dnb/dvdd {pb['nb_per_vdd']['100']}>0.01")
        for f in ('100','10000','1000000'):
            if pb['psrr_out_db'][f] < F5_PSRR_TT[f]-3: fails.append(f"psrr tt {f}Hz {pb['psrr_out_db'][f]:.1f}<F5-3")
        if pb.get('nb_onoise_uv') is None or pb['nb_onoise_uv']>209.3: fails.append(f"bias noise nb {pb.get('nb_onoise_uv')}>209.3")
        if pb.get('pb_onoise_uv') is None or pb['pb_onoise_uv']>116.7: fails.append(f"bias noise pb {pb.get('pb_onoise_uv')}>116.7")
    # startup G0
    for k,v in P['startup'].items():
        if 'error' in v: fails.append(f'startup {k} error'); continue
        if v['five_overshoot_max_mv']>50: fails.append(f"startup {k} five overshoot {v['five_overshoot_max_mv']:.1f}>50")
        corner=k.split('_')[0]; op=P['afe3'][corner]
        for i,(fin,opv) in enumerate(zip(v['nb_final_v'],op['nb_values_v'])):
            if abs(fin-opv)>0.050: fails.append(f'startup {k} nb{i} final {fin} vs OP {opv} >50mV (latch?)')
        for i,fin in enumerate(v['out_final_v']):
            if abs(fin-1.65)>0.050: fails.append(f'startup {k} out{i} final {fin} vs 1.65 >50mV (latch?)')
    # comparator
    for corner,v in P['comp'].items():
        if 'error' in v: fails.append(f'comp {corner} error'); continue
        for vid in ('vid+20','vid-20'):
            if not v[vid]['decision_correct']: fails.append(f'comp {corner} {vid} wrong decision')
        ref=COMP_PB_REF[corner]
        if abs(v['pb_t1_v']-ref[0])>0.010 or abs(v['pb_t2_v']-ref[1])>0.010:
            fails.append(f"comp {corner} pb {v['pb_t1_v']}/{v['pb_t2_v']} vs ref {ref} >10mV")
    R['gate_g2']=dict(arm=arm,pass_=not fails,fail_rows=fails,margin_misses=margins,ledger=led['count'])
    save(); print('G2 pass',not fails,'fails',fails,'margins',margins,'ledger',led['count'])
    if fails:
        R['stop']=dict(rule=4,reason='G2 acceptance failure; MC not started')
        save()
    return not fails

def phase4():
    if not R.get('gate_g2',{}).get('pass_'): raise SystemExit('STOP G2: MC not authorised')
    arm=selected(); s=ARMS[arm]
    R.setdefault('phase4_mc',{'arm':arm,'tt':{},'cold':{}}); P=R['phase4_mc']
    jobs=[]
    for i,seed in enumerate(MC_SEEDS_TT):
        jobs.append((f'tt|draw{i:02d}',lambda i=i,seed=seed: sc_combined(
            f'p4_{arm}_mc_tt_draw{i:02d}',s,'typical',phase='phase4',mismatch=True,seed_id=seed)))
    for i,seed in enumerate(MC_SEEDS_COLD):
        jobs.append((f'cold|draw{i:02d}',lambda i=i,seed=seed: sc_combined(
            f'p4_{arm}_mc_cold_draw{i:02d}',s,'ss',vdd=3.0,temp=-40,phase='phase4',mismatch=True,seed_id=seed)))
    todo=[j for j in jobs if j[0].split('|')[1] not in P[j[0].split('|')[0]]]
    print('phase4 todo',len(todo),'ledger',led['count'])
    for j in range(0,len(todo),20):
        for k,v in batch(todo[j:j+20],workers=4).items():
            sec,key=k.split('|'); P[sec][key]=v
        save(); print('phase4 chunk',j,'ledger',led['count'],flush=True)
    print('phase4 done ledger',led['count'])

def _stats(vals):
    vals=[v for v in vals if v is not None]
    if not vals: return dict(n=0)
    return dict(n=len(vals),mean=statistics.mean(vals),
        sigma=statistics.stdev(vals) if len(vals)>1 else 0.0,
        min=min(vals),max=max(vals))
def gate3():
    arm=selected(); P=R['phase4_mc']; scr=R['phase1_screen'][arm]
    tt=list(P['tt'].values()); cold=list(P['cold'].values())
    tt_ok=[v for v in tt if 'error' not in v]; cold_ok=[v for v in cold if 'error' not in v]
    off=_stats([v['offset_mv'] for v in tt_ok]); nb=_stats([v['nb_cascn_v'] for v in tt_ok])
    csc=_stats([v['dx_err_absmax_uv'] for v in cold_ok])
    d=scr['sc']['typical']['nb_cascn_v']-1.582623
    window=[1.40+d,1.85+d]
    fails=[]
    if len(tt)!=60 or len(cold)!=60: fails.append(f"MC draws tt{len(tt)} cold{len(cold)} !=60/60")
    if len(tt_ok)!=60: fails.append(f'MC tt non-converged/error {60-len(tt_ok)} counted failures')
    if len(cold_ok)!=60: fails.append(f'MC cold non-converged/error {60-len(cold_ok)} counted failures')
    if off.get('sigma',9)>0.70: fails.append(f"MC tt offset sigma {off.get('sigma')}>0.70mV")
    if nb.get('n') and (nb['mean']-3*nb['sigma']<window[0] or nb['mean']+3*nb['sigma']>window[1]):
        fails.append(f"MC tt nb mean+-3sigma [{nb['mean']-3*nb['sigma']:.3f},{nb['mean']+3*nb['sigma']:.3f}] outside {window}")
    if csc.get('max',9e9)>500: fails.append(f"MC cold SC max60 {csc.get('max'):.1f}>500")
    if csc.get('n') and csc['mean']+3*csc['sigma']>500:
        fails.append(f"MC cold SC mean+3sigma {csc['mean']+3*csc['sigma']:.1f}>500")
    margins=[]
    if off.get('sigma',9)>0.61: margins.append('offset sigma >0.61 margin')
    if csc.get('n') and csc['mean']+3*csc['sigma']>450: margins.append('cold mean+3sigma >450 margin')
    R['gate_g3']=dict(arm=arm,pass_=not fails,fail_rows=fails,margin_misses=margins,
        tt_offset_mv=off,tt_nb_v=nb,nb_window_v=window,nb_window_shift_v=d,
        cold_sc_uv=csc,cold_mean_plus_3sigma_uv=(csc['mean']+3*csc['sigma'] if csc.get('n') else None),
        tt_sc_uv=_stats([v['dx_err_absmax_uv'] for v in tt_ok]),
        cold_nb_v=_stats([v['nb_cascn_v'] for v in cold_ok]),
        cold_na_nd1_mv=_stats([v['na_minus_nd1_mv'] for v in cold_ok]),
        cold_sat_mv=_stats([v['worst_ota_sat_margin_mv'] for v in cold_ok]),
        tt_power_mw=_stats([v['power_mw'] for v in tt_ok]),ledger=led['count'])
    save(); print('G3 pass',not fails,fails,'off',off,'nb',nb,window,'coldSC',csc)
    return not fails

def finalize():
    save()
    sel=R.get('gate_g1',{}).get('selected')
    g2=R.get('gate_g2',{}); g3=R.get('gate_g3',{})
    if not sel: verdict='FAIL G1 (no selectable arm) / CONDITIONAL research; OWNER_APPROVAL_REQUIRED'
    elif not g2: verdict='INCOMPLETE (G1 selected, G2 not evaluated)'
    elif not g2.get('pass_'): verdict='FAIL G2 deterministic / CONDITIONAL research; OWNER_APPROVAL_REQUIRED'
    elif not g3: verdict='INCOMPLETE (G2 pass, MC not evaluated)'
    elif not g3.get('pass_'): verdict='CONDITIONAL bounded research (deterministic pass, MC FAIL); adoption blocked; OWNER_APPROVAL_REQUIRED'
    else: verdict='CONDITIONAL_PASS bounded research; adoption HOLD separate A1; OWNER_APPROVAL_REQUIRED'
    R['verdict']=verdict; R['ledger_count']=led['count']
    # identical-condition comparison table data
    comp={}
    try:
        scr=R['phase1_screen']; ctl=R['phase2_controls']
        if sel:
            comp['selected_arm']=sel
            comp['sc_ss_V3.0_T-40_uv']={'selected':scr[sel]['sc']['ss_V3.0_T-40']['dx_err_absmax_uv'],
                'F5':ctl['sc_F5_ss_V3.0_T-40']['dx_err_absmax_uv'],
                'candB':ctl['sc_candB_ss_V3.0_T-40']['dx_err_absmax_uv'],
                'W120_anchor':ctl['sc_W120_ss_V3.0_T-40_anchor']['dx_err_absmax_uv']}
            comp['sc_ff_V3.6_T125_uv']={'selected':scr[sel]['sc']['ff_V3.6_T125']['dx_err_absmax_uv'],
                'F5':ctl['sc_F5_ff_V3.6_T125']['dx_err_absmax_uv'],
                'candB':ctl['sc_candB_ff_V3.6_T125']['dx_err_absmax_uv']}
            comp['sc_ss_V3.0_uv']={'selected':scr[sel]['sc']['ss_V3.0']['dx_err_absmax_uv'],
                'F5_prior_proposal':7.1,'candB_prior_phase3':223.4,'W120_prior':412.4}
            p3=R.get('phase3_reverify',{})
            if p3.get('startup'):
                comp['startup_1us']={}
                for corner in ('typical','ss','ff'):
                    comp['startup_1us'][corner]={
                      'selected_five_max_mv':p3['startup'][f'{corner}_1us']['five_overshoot_max_mv'],
                      'selected_chv_mv':p3['startup'][f'{corner}_1us']['chv_overshoot_mv'],
                      'F5_five_max_mv':ctl[f'start_F5_{corner}_1us']['five_overshoot_max_mv'],
                      'F5_chv_mv':ctl[f'start_F5_{corner}_1us']['chv_overshoot_mv'],
                      'candB_five_max_mv':ctl[f'start_candB_{corner}_1us']['five_overshoot_max_mv'],
                      'candB_chv_mv':ctl[f'start_candB_{corner}_1us']['chv_overshoot_mv']}
            if p3.get('afe3'):
                comp['afe3_ss_T-40']={
                  'selected_five_spread_mv':p3['afe3']['ss_T-40']['nb_spread_five_mv'],
                  'selected_chv_dev_mv':p3['afe3']['ss_T-40']['chv_nb_dev_mv'],
                  'selected_worst_sat_all6_mv':p3['afe3']['ss_T-40']['worst_margin_all6_mv'],
                  'F5_five_spread_mv':ctl['afe3_F5_ss_T-40']['nb_spread_five_mv'],
                  'F5_chv_dev_mv':ctl['afe3_F5_ss_T-40']['chv_nb_dev_mv'],
                  'F5_worst_sat_all6_mv':ctl['afe3_F5_ss_T-40']['worst_margin_all6_mv'],
                  'candB_five_spread_mv':ctl['afe3_candB_ss_T-40']['nb_spread_five_mv'],
                  'candB_chv_dev_mv':ctl['afe3_candB_ss_T-40']['chv_nb_dev_mv'],
                  'candB_worst_sat_all6_mv':ctl['afe3_candB_ss_T-40']['worst_margin_all6_mv']}
    except Exception as e:
        comp['error']=f'{type(e).__name__}: {e}'
    # MC mechanism analysis (offline, 0 invocations, existing draws only)
    try:
        P=R['phase4_mc']; ana={}
        for sec in ('tt','cold'):
            v=[x for x in P[sec].values() if 'error' not in x]
            off=[x['offset_mv'] for x in v]; dx=[x['dx_err_absmax_uv'] for x in v]
            ana[sec]=dict(offset_mean_mv=statistics.mean(off),offset_sigma_mv=statistics.stdev(off),
                corr_abs_offset_dxmax=statistics.correlation([abs(x) for x in off],dx),
                frac_dxmax_gt_500=f"{sum(d>500 for d in dx)}/{len(dx)}",
                signed_dx_err_mean_uv=statistics.mean([statistics.mean(x['dx_err_uv']) for x in v]))
        ana['interpretation']=('dx_err_absmax is offset-dominated: corr(|offset|,dxmax)=1.00 both rows, '
          'dxmax approx 660-672uV per mV |offset| (Cs/Cf=0.5 integrator offset gain + finite-gain follower offset). '
          'Deterministic cold dx is systematic follower offset from gain collapse (W120 -0.970mV->637uV, C05 -0.662mV->432uV, '
          'F5 -0.010mV->7uV, candB -0.452mV->290uV). MC random offset sigma (tt 0.72, cold 0.95mV) therefore makes '
          'max60/mean+3sigma<=500uV unpassable as written for any variant with this OTA offset class; nb sigma is only '
          '1.4-1.7mV and cold na-nd1 sigma 0.18mV, so bias mismatch is not the driver. FAIL retained exactly as '
          'pre-registered; redefining MC SC extraction (e.g. offset-removed settling) or offset spec is an owner '
          'contract decision / new proposal, not done here. tt offset sigma 0.720 vs 0.70 limit is marginal '
          '(n=60 sample-sigma uncertainty), gate as written FAIL.')
        R['mc_analysis']=ana
    except Exception as e:
        R['mc_analysis']={'error':f'{type(e).__name__}: {e}'}
    R['comparison_identical']=comp; save()
    # REPORT.md
    L=[]
    L.append('# REG cold campaign — execution report (2026-12-21/22)')
    L.append(f"**Verdict: {verdict}. Ledger {led['count']}/247. No servo (0 decks), no combo, adoption HOLD, F5 preferred research, candB fallback. MC120 inside cap approved/executed only if G2 passed; MC203 separate NOT approved, not run. fnoicor=1 and 20mV FAIL retained. Nothing pushed by executing agent.**")
    L.append('')
    L.append('Owner approval 2026-12-21 23:39 IST max247, G0 wording (i): five supply-fed spread<=5mV + overshoot<=50mV gated, chV reported, all-six sat>0/final/no-latch gated, bandgap startup separate. Acceptance unchanged (interpretations in results.json phase0). Prior 132 expired, not spent.')
    L.append('')
    if 'phase1_screen' in R:
        L.append('## Phase1 screen (36) + Phase2 controls (13), G1')
        L.append('| arm | area | SC cold ss+V3+T-40 | SC ss+V3 | SC ff+V3.6+T125 | SC tt | PM tt | P tt mW | nb cold V | selectable |')
        L.append('|---|---:|---:|---:|---:|---:|---:|---:|---:|---|')
        for r in R['gate_g1']['rows']:
            L.append(f"| {r['arm']} | {r['area_um2']} | {r['sc_uv'].get('ss_V3.0_T-40',float('nan')):.1f} | {r['sc_uv'].get('ss_V3.0',float('nan')):.1f} | {r['sc_uv'].get('ff_V3.6_T125',float('nan')):.1f} | {r['sc_uv'].get('typical',float('nan')):.1f} | {r['pm_tt_deg']:.2f} | {r['power_tt_mw']:.4f} | {r['nb_cold_v']:.3f} | {r['selectable']} |")
        L.append(f"\nSelected: **{sel}** (rule: max cold margin among selectable, tie area/power; W135/150/180/T1 diagnostic area-ineligible).")
        ctl=R.get('phase2_controls',{})
        if ctl:
            L.append(f"\nControls identical: F5 cold SC {ctl['sc_F5_ss_V3.0_T-40']['dx_err_absmax_uv']:.1f}uV, candB cold {ctl['sc_candB_ss_V3.0_T-40']['dx_err_absmax_uv']:.1f}uV, W120 anchor {ctl['sc_W120_ss_V3.0_T-40_anchor']['dx_err_absmax_uv']:.1f}uV (637.2+-20 required). F5 ff+V3.6+T125 {ctl['sc_F5_ff_V3.6_T125']['dx_err_absmax_uv']:.1f}uV, candB {ctl['sc_candB_ff_V3.6_T125']['dx_err_absmax_uv']:.1f}uV.")
            for corner in ('typical','ss','ff'):
                L.append(f"- startup 1us {corner}: F5 five-max {ctl[f'start_F5_{corner}_1us']['five_overshoot_max_mv']:.1f}mV chV {ctl[f'start_F5_{corner}_1us']['chv_overshoot_mv']:.1f}mV; candB five-max {ctl[f'start_candB_{corner}_1us']['five_overshoot_max_mv']:.1f}mV chV {ctl[f'start_candB_{corner}_1us']['chv_overshoot_mv']:.1f}mV (chV reported, bandgap root cause separate).")
            for v in ('F5','candB'):
                a=ctl[f'afe3_{v}_ss_T-40']
                L.append(f"- afe3 ss+T-40 {v}: five spread {a['nb_spread_five_mv']:.2f}mV, chV dev {a['chv_nb_dev_mv']:.1f}mV, worst sat all6 {a['worst_margin_all6_mv']:.0f}mV.")
    if g2:
        L.append(f"\n## Phase3 reverify (66) G2 pass={g2.get('pass_')}")
        L.append(f"Fail rows: {g2.get('fail_rows')}")
        L.append(f"Margin misses (not G2 stop): {g2.get('margin_misses')}")
        p3=R['phase3_reverify']; scr=R['phase1_screen'][sel]
        sc={**scr['sc'],**p3['sc']}
        L.append('SC uV: '+', '.join(f"{k}={v['dx_err_absmax_uv']:.1f}" for k,v in sc.items()))
        L.append('Int2 resid uV: '+', '.join(f"{k}={v['settle_resid_uv']:.1f}" for k,v in p3['int2'].items()))
        ac={'typical':scr['ac_typical'],**p3['ac']}
        L.append('PM deg: '+', '.join(f"{k}={v['pm_deg']:.2f}" for k,v in ac.items())+
                 f"; GBW tt {ac['typical']['gbw_hz']/1e6:.2f}MHz gain {ac['typical']['gain_db']:.1f}dB")
        L.append('SNDR f0 dB: '+', '.join(f"{c}={p3['noise'][c+'_f0']['sndr_201_db']:.2f}" for c in ('typical','ss','ff'))+
                 '; f1 FAIL retained: '+', '.join(f"{c}={p3['noise'][c+'_f1']['sndr_201_db']:.2f}" for c in ('typical','ss','ff'))+
                 '; 20mV f0 FAIL retained: '+', '.join(f"{c}={p3['noise'][c+'_f0']['sndr_20_db']:.2f}" for c in ('typical','ss','ff')))
        pb=scr['psrr_biasnoise_typical']
        L.append(f"PSRR tt dB {pb['psrr_out_db']}, dnb/dvdd@100Hz {pb['nb_per_vdd']['100']:.5f}, bias noise nb/pb {pb['nb_onoise_uv']:.1f}/{pb['pb_onoise_uv']:.1f}uV (limits 209.3/116.7).")
        L.append('Tol SC uV: '+', '.join(f"{k}={v['dx_err_absmax_uv']:.1f}" for k,v in p3['tol'].items() if k.startswith('src')))
        L.append('afe3 five-spread/chV-dev/worst-sat: '+', '.join(
            f"{k}={v['nb_spread_five_mv']:.2f}/{v['chv_nb_dev_mv']:.1f}/{v['worst_margin_all6_mv']:.0f}" for k,v in p3['afe3'].items()))
        L.append('Startup five-max/chV overshoot mV: '+', '.join(
            f"{k}={v['five_overshoot_max_mv']:.1f}/{v['chv_overshoot_mv']:.1f}" for k,v in p3['startup'].items()))
        L.append('Comparator decisions: '+', '.join(
            f"{c} +20={v['vid+20']['decision_correct']} -20={v['vid-20']['decision_correct']}" for c,v in p3['comp'].items()))
    if g3:
        L.append(f"\n## Phase4 MC120 G3 pass={g3.get('pass_')}")
        L.append(f"Fail rows: {g3.get('fail_rows')}; margin misses: {g3.get('margin_misses')}")
        L.append(f"tt offset mean {g3['tt_offset_mv']['mean']:.3f}mV sigma {g3['tt_offset_mv']['sigma']:.3f}mV (<=0.70); tt nb mean {g3['tt_nb_v']['mean']:.3f}V sigma {g3['tt_nb_v']['sigma']*1e3:.1f}mV window {g3['nb_window_v']} (shift {g3['nb_window_shift_v']:+.3f}V, width unchanged).")
        L.append(f"cold ss+V3+T-40 SC mean {g3['cold_sc_uv']['mean']:.1f}uV sigma {g3['cold_sc_uv']['sigma']:.1f}uV max60 {g3['cold_sc_uv']['max']:.1f}uV mean+3sigma {g3['cold_mean_plus_3sigma_uv']:.1f}uV (both <=500 required). Seeds tt 20261222001-060, cold 20261222101-160 (draw identifiers, agauss parse-time).")
    elif sel and g2 and not g2.get('pass_'):
        L.append('\n## Phase4 MC120 NOT spent (G2 stop rule).')
    if R.get('mc_analysis',{}).get('interpretation'):
        L.append('\nMC mechanism: '+R['mc_analysis']['interpretation'])
    L.append('\n## Retained FAILs / disposition')
    L.append('- fnoicor=1 (~78-79dB) and 20mV (~68dB) FAIL retained every variant; no arm closes either.')
    L.append('- chV startup overshoot + nb deviation reported under G0(i), bandgap-startup/chV-feed fix separate workstream; five-channel rows gated.')
    L.append('- F5 resistor-tolerance / candB resistor classes unchanged; F5 preferred research, candB fallback.')
    L.append('- Adoption HOLD: any selected arm needs separate A1 decision (6xOTA+6xbias swap, pb_cascp legacy, layout matching/PEX, AFE floorplan vs 0.33mm2 keepout unproven, bandgap/chV disposition, silicon correlation). No signoff/freeze/tapeout/compliance claim.')
    cont=[e for e in led['entries'] if e.get('contingency')]
    L.append(f"\nLedger {led['count']}/247, contingency spent {len(cont)}: {[(e['name'],e['reason']) for e in cont]}. Unspent expires, no carry-over.")
    open(os.path.join(ROOT,'REPORT.md'),'w').write('\n'.join(L)+'\n')
    save()
    # MANIFEST (exclude itself; decks/logs/results/ledger/report/scripts/spice)
    entries=[]
    for dirpath,dirnames,filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d!='__pycache__']
        for fn in sorted(filenames):
            p=os.path.join(dirpath,fn); rel='./'+os.path.relpath(p,ROOT)
            if rel=='./MANIFEST.sha256': continue
            entries.append(f"{sha(p)}  {rel}")
    open(os.path.join(ROOT,'MANIFEST.sha256'),'w').write('\n'.join(sorted(entries))+'\n')
    print('finalize verdict',verdict,'ledger',led['count'],'manifest entries',len(entries))

if __name__=='__main__':
    stage=sys.argv[1] if len(sys.argv)>1 else 'phase0'
    {'phase0':phase0,'phase1':phase1,'phase2':phase2,'gate1':gate1,
     'phase3':phase3,'gate2':gate2,'phase4':phase4,'gate3':gate3,
     'finalize':finalize}[stage]()
    print('ledger',led['count'],'/',CAP)
