#!/usr/bin/env python3
"""Owner-approved 2026-12-22 00:42 IST: branch-chop/CDS campaign
max170 ngspice + 32 behavioural, flicker SNDR f0+f1 acceptance,
adoption HOLD. Proposal continuous-branch-chop/REPORT.md sec4 exact
phases/stop gates. Subject C05 Int1-only primary. AZ IOS FAIL retained,
fnoicor=1 FAIL and 20mV FAIL retained dual-reported. No adoption/freeze/
RTL/D-27 design, no push/ZIP/state edit (parent).

FREEZE (before first deck, stage=freeze writes results.json:freeze):
- C05 OTA Win130/1.8 Wfold110/7.9 Wmsrc30/2 Wmcasc120/4 Wncasc40/4
  tail80/2; REG bias src_scale0.5 Wmbncs120 (ba2.py verbatim logic).
  candB B-geom R-bias Wref_finger10; F5 C-geom Wmsrc30 Wmcasc120 Rnb140.
- SC Int1 deck = ba2 chopfix topology/timing (Cs=Cd=2p Cf=4p Cl=1p,
  phi1 534ns phi2 610+534ns T=1220.703ns fs819.2k, vin PWL +-0.4V,
  sample nT+1140ns, steps dx[3:] i.e. 8 signed dx_err).
  Chop: branch swap nd1/nd2 (input+fold) + input-gate swap, ideal
  switches ron sweep, toggle centred in dead time (delay T-38ns,
  width=period/2), fchop fs/2 primary fs/4 fs/8. Cov decks ron100 fs/2:
  4 caps Cov each clock->nd1c/nd2c.
  Extraction: pair_avg = mean of consecutive dx_err_signed pairs
  (0,1)(2,3)(4,5)(6,7) of the 8 steps; pair_avg_absmax gated 500uV;
  ripple_pk_mv = max|dx_err_signed - its pair_avg|/1000 gated 5mV;
  legacy dxmax dual-reported. Residual offset primary (MC) =
  mean(pair_avg)/2 (NG=2) mV; secondary n1 pair-avg error mV.
- CDS-embedded: Cs/Cd bottom plate wired to n1 in BOTH phases (offset
  sampled on Cs during phi1, Cf never disconnected); only ns/nd switch
  vin/vdac<->vcm. Ping-pong: dual OTA, Caz series inn, swap each cycle
  at boundary; idle OTA unity-feedback AZ (out shorted inn, Caz far
  plate to vcm), active Caz n1->inn and out->out node; ron20 switches.
  CDS screen gate legacy dxmax<=500 per variant tt/cold/hot; arm passes
  if any variant passes all 3; winner variant = passing variant with
  lowest max dxmax. CDS MC residual primary = mean(dx_err_signed)/2 mV.
- Phase0 noise: follower, noise dec20 10..100meg summary1 (per-device
  onoise_* vectors), in-band 25-500Hz PSD integral (log-interp dense),
  flicker_ND=2*inband_en (mission convention), ew median 0.8-2MHz.
  Groups by device-name token: input mp1/mp2, fold mnf1/mnf2,
  mirror_src mpref/mpout, mirror_casc mpc1/mpc2, ncasc mnc1/mnc2,
  tail mtail, bias xbg*, other. Mirror share = src+casc PSD share of
  total in-band PSD (flicker-dominated f1; 50Hz share dual-reported).
  Area-x4: W and L both x2 for group only, bias geom unchanged C05;
  share2=(1-PSD_ratio)/0.75. G0: mirror share(method1 f1)>21.1% =>
  chop stops, CDS may continue; |share1-share2|>10pt any of 4 groups
  => stop all.
- Corners: tt typical, ss, ff, cold=ss V3.0 T-40, hot=ff V3.6 T125.
- Phase2 MC ron100 fs/2 chop 32tt+16cold+16hot; CDS winner 16tt;
  mismatch sw_stat_mismatch=1 fresh process/draw, seed_id labels
  chop tt 20261222001+, cold +101, hot +201, cds tt +301.
- Behavioural 32: (18) 2nd-order 1-bit DSM [E model: u1+=0.5(x-y)+
  0.5*s*Vos/0.4, u2+=0.5(u1-y), y=sign(u2), x=signal/0.4 sine 500Hz
  coherent, N=(2048+16)*128, sinc3 CIC OSR128 decimate, in-band
  25-500Hz excl signal bin, paired Vos=0 internal control per eval,
  intermod=sqrt(|ND^2-ND0^2|)] Vos{0.565,1.7}mV x fchop{fs/2,fs/4,fs/8}
  x signal{201,20,0}mVpk; (8) folding/injection/feedthrough scenario
  grid dQ{1,5,10}fC, Cov{2,5}fF, white-fold incr{0.3,0.8,1.3}uV using
  analytic.py formulas + Phase0 mirror share; (6) CDS kT/C+injection
  Caz{1,2,4}pF x dQ{1,5}fC. Each parameter set =1 eval.
- Projection [E]: NDtot^2=3.25^2+resid_fl^2+intermod^2+fold_incr^2,
  chop resid_fl^2=mirror_share*NDfl^2+(1-mirror_share)*NDharm^2
  (NDharm fs/2 f1 0.337uV analytic, scaled by (NDfl/NDfl_f1)^2 for f0),
  fold_incr 0.8uV chop / 0.5uV CDS; CDS resid=sqrt(ktc^2+inj_samp^2
  +0.5^2) Caz=winner (embedded equiv 2pF). SNDR=20log10(201/sqrt2*1000
  /NDtot) dB; 20mV dual. G2: sigma>0.288mV or intermod>1uVrms or
  projected f1 SNDR<85 => arm no Phase3. Winner = G2-pass arm with
  higher projected f1 SNDR (tie chop).
- Phase3 winner33: det19 (ba2 DET19 rows, winner topology ron100 fs/2
  or CDS winner), noise f0/f1 x tt/ss/ff (static chop state; residual
  via projection), AC PM L-servo tt/ss/ff, afe3/startup 3 (tt/ss/ff:
  6 follower OTAs shared C05 bias, 3 Int1 winner-topology + 3 Int2
  plain, supply+vcm ramp 1us, final within 50mV of 1.65 reported;
  simplified vs full afe3 bandgap/chV excluded - limitation),
  Int2 residual noise f0/f1 tt (shaped estimate /130 at 500Hz dual).
- Ledger: every ngspice process=1 vs170, behavioural eval=1 vs32,
  contingency <=12 inside cap infra/extraction rerun only, wall 6h
  from freeze. Unspent expires. Independent verify.py recomputes
  SC pair-avg/ripple/legacy + noise shares/ND + MC sigma + ledger
  from raw/logs, 0 ngspice.
"""
import json, math, os, sys, time, hashlib, statistics, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
MISSION=os.path.dirname(ROOT); DECKS=os.path.join(ROOT,'decks'); LOGS=os.path.join(ROOT,'logs')
os.makedirs(DECKS,exist_ok=True); os.makedirs(LOGS,exist_ok=True)
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
NGSPICE=os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
FS=819200.0; T=1.0/FS
LEDGER=os.path.join(ROOT,'ledger.json'); RESULTS=os.path.join(ROOT,'results.json')
CAP_NG=170; CAP_BEH=32; CAP_CONT=12; WALL_S=6*3600
LOCK=threading.Lock()
led=json.load(open(LEDGER)) if os.path.exists(LEDGER) else {
 'caps':{'ngspice':CAP_NG,'behavioural':CAP_BEH,'contingency_ng_inside':CAP_CONT,'wall_h':6},
 'counts':{'ngspice':0,'behavioural':0,'contingency_ng':0},'entries':[],
 'counting_rule':'every ngspice invocation=1 vs170 incl failures/repeats/controls/MC; behavioural parameter-set eval=1 vs32; contingency<=12 inside cap infra/extraction rerun only; unspent expires',
 'approval':'owner 2026-12-22 00:42 IST branch-chop/CDS max170 ngspice+32 behavioural, flicker SNDR f0+f1 acceptance, adoption HOLD'}
R=json.load(open(RESULTS)) if os.path.exists(RESULTS) else {}
def save():
    with LOCK:
        json.dump(led,open(LEDGER,'w'),indent=1); json.dump(R,open(RESULTS,'w'),indent=1)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(65536),b''): h.update(b)
    return h.hexdigest()
def wall_check():
    t0=R.get('freeze',{}).get('t_start')
    if t0 and time.time()-t0>WALL_S: raise SystemExit('STOP wall cap 6h')
def run_deck(name,body,phase,timeout=900,contingency=False,reason=None):
    wall_check()
    with LOCK:
        if led['counts']['ngspice']>=CAP_NG: raise SystemExit(f"STOP ngspice cap {CAP_NG} before {name}")
        if contingency and led['counts']['contingency_ng']>=CAP_CONT:
            raise SystemExit(f"STOP contingency exhausted before {name}")
        led['counts']['ngspice']+=1
        if contingency: led['counts']['contingency_ng']+=1
        entry={'n':led['counts']['ngspice'],'name':name,'phase':phase,'kind':'ngspice',
               'contingency':bool(contingency),'reason':reason,'status':'running','t_start':time.time()}
        led['entries'].append(entry); json.dump(led,open(LEDGER,'w'),indent=1)
    print(f"[ng {led['counts']['ngspice']}/{CAP_NG}] {phase} {name}",flush=True)
    p=os.path.join(DECKS,name+'.spice'); open(p,'w').write(body)
    t0=time.time()
    try:
        r=subprocess.run([NGSPICE,'-b',p],cwd=DECKS,capture_output=True,text=True,timeout=timeout)
        log=r.stdout+r.stderr; rc=r.returncode
    except subprocess.TimeoutExpired as e:
        log=((e.stdout or b'').decode(errors='replace') if isinstance(e.stdout,bytes) else (e.stdout or ''))+'\nTIMEOUT\n'; rc='timeout'
    open(os.path.join(LOGS,name+'.log'),'w').write(log)
    with LOCK:
        entry['status']='done'; entry['rc']=rc; entry['wall_s']=round(time.time()-t0,3)
        json.dump(led,open(LEDGER,'w'),indent=1)
    if rc!=0: print(f"  !! {name} rc={rc}",flush=True)
    return log,time.time()-t0
def beh_eval(name,fn):
    wall_check()
    with LOCK:
        if led['counts']['behavioural']>=CAP_BEH: raise SystemExit(f"STOP behavioural cap before {name}")
        led['counts']['behavioural']+=1
        led['entries'].append({'n':led['counts']['behavioural'],'name':name,'phase':'behavioural',
            'kind':'behavioural','contingency':False,'status':'done','t_start':time.time()})
        json.dump(led,open(LEDGER,'w'),indent=1)
    print(f"[beh {led['counts']['behavioural']}/{CAP_BEH}] {name}",flush=True)
    return fn()

# ---- geometry / subckts ----
def ota_geom(Win,Lin,Wfold,Lfold,Wmsrc,Lmsrc,Wmcasc,Lmcasc):
    return dict(Win=Win,Lin=Lin,Wfold=Wfold,Lfold=Lfold,Wmsrc=Wmsrc,Lmsrc=Lmsrc,
                Wmcasc=Wmcasc,Lmcasc=Lmcasc,Wncasc=40.,Lncasc=4.)
C05_OTA=ota_geom(130,1.8,110,7.9,30,2,120,4)
F5_OTA=C05_OTA
CANDB_OTA=ota_geom(120,2,200,8,30,2,120,4)
C05_BIAS=dict(Wfold=110.,Lfold=7.9,bias_mode='REG',Wmbncs=120.,src_scale=0.5)
F5_BIAS=dict(Wfold=110.,Lfold=7.9,bias_mode='R',Wmbncs=40.,Rnb_k=140.)
CANDB_BIAS=dict(Wfold=200.,Lfold=8.,bias_mode='R',Wmbncs=40.,Rnb_k=111.,Wref_finger=10.)
def dev(name,d,g,s,b,typ,W,L):
    m=int(round(W/10.0)); assert abs(m*10-W)<1e-9 and m>=1,(name,W)
    return f"X{name} {d} {g} {s} {b} {typ} w=10u l={L:g}u m={m} par={m}"
def bias_subckt(d,name='bias_x'):
    Wf,Lf=d['Wfold'],d['Lfold']; Wr=Wf/5.0
    fw=d.get('Wref_finger',Wr/2); fm=int(round(Wr/fw))
    ref=lambda nm,d_,g,ss,b:(f"X{nm} {d_} {g} {ss} {b} nfet_03v3 w={fw:g}u l={Lf:g}u m={fm} par={fm}")
    mode=d.get('bias_mode','R'); scale=d.get('src_scale',1.0)
    L=[f".subckt {name} vdd vss pb_tail pb_fold nb_cascn pb_cascp",
       "Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1",
       ref('mbnr','pb_fold','pb_fold','vss','vss')]
    if mode=='R': L.append(f"Rnb nb_cascn vdd {d['Rnb_k']:g}k")
    elif mode=='REG': L.append(f"Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w={10*scale:g}u l=2u m=1 par=1")
    if mode=='REG':
        mw,mm=10,int(round(d['Wmbncs']/10))
        L.append(f"Xmbncs nb_cascn nb_cascn nx nx nfet_03v3 w={mw:g}u l=4u m={mm} par={mm}")
        L.append(f"Xmbnref nx nx vss vss nfet_03v3 w={fw:g}u l={Lf:g}u m={fm} par={fm}")
        L.append("Xmbpref px px vdd vdd pfet_03v3 w=10u l=2u m=3 par=3")
        L.append("Xmbpcs pb_cascp pb_cascp px px pfet_03v3 w=10u l=4u m=12 par=12")
    else:
        L.append(dev('mbncs','nb_cascn','nb_cascn','nx','vss','nfet_03v3',d['Wmbncs'],4))
        L.append(ref('mbnref','nx','pb_fold','vss','vss'))
        L.append("Xmbpref px pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1")
        L.append("Xmbpcs pb_cascp pb_cascp px vdd pfet_03v3 w=10u l=4u m=4 par=4")
    if mode=='R': L.append("Rpb pb_cascp vss 162k")
    elif mode=='REG': L.append(f"Xsrcp pb_cascp pb_fold vss vss nfet_03v3 w={fw:g}u l={Lf:g}u m={fm} par={fm}")
    L.append(".ends "+name); return "\n".join(L)+"\n"
def ota_core(d,chop=False,ron=100.,cov_ff=0.0):
    if not chop:
        return "\n".join([".subckt ota_x inp inn out vdd vss pb_tail pb_fold nb_cascn",
         dev('mtail','nt','pb_tail','vdd','vdd','pfet_03v3',80,2),
         dev('mp1','nd1','inp','nt','nt','pfet_03v3',d['Win'],d['Lin']),
         dev('mp2','nd2','inn','nt','nt','pfet_03v3',d['Win'],d['Lin']),
         dev('mnf1','nd1','pb_fold','vss','vss','nfet_03v3',d['Wfold'],d['Lfold']),
         dev('mnf2','nd2','pb_fold','vss','vss','nfet_03v3',d['Wfold'],d['Lfold']),
         dev('mnc1','na','nb_cascn','nd1','nd1','nfet_03v3',d['Wncasc'],d['Lncasc']),
         dev('mnc2','out','nb_cascn','nd2','nd2','nfet_03v3',d['Wncasc'],d['Lncasc']),
         dev('mpref','nb','nb','vdd','vdd','pfet_03v3',d['Wmsrc'],d['Lmsrc']),
         dev('mpout','no','nb','vdd','vdd','pfet_03v3',d['Wmsrc'],d['Lmsrc']),
         dev('mpc1','na','na','nb','nb','pfet_03v3',d['Wmcasc'],d['Lmcasc']),
         dev('mpc2','out','na','no','no','pfet_03v3',d['Wmcasc'],d['Lmcasc']),
         ".ends ota_x"])+"\n"
    cov=""
    if cov_ff>0:
        cov=(f"Ccov1 chop nd1c {cov_ff:g}f\nCcov2 chop nd2c {cov_ff:g}f\n"
             f"Ccov3 chop_b nd1c {cov_ff:g}f\nCcov4 chop_b nd2c {cov_ff:g}f\n")
    return "\n".join([".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b",
     dev('mtail','nt','pb_tail','vdd','vdd','pfet_03v3',80,2),
     dev('mp1','nd1a','g1','nt','nt','pfet_03v3',d['Win'],d['Lin']),
     dev('mp2','nd2a','g2','nt','nt','pfet_03v3',d['Win'],d['Lin']),
     dev('mnf1','nd1b','pb_fold','vss','vss','nfet_03v3',d['Wfold'],d['Lfold']),
     dev('mnf2','nd2b','pb_fold','vss','vss','nfet_03v3',d['Wfold'],d['Lfold']),
     dev('mnc1','na','nb_cascn','nd1c','nd1c','nfet_03v3',d['Wncasc'],d['Lncasc']),
     dev('mnc2','out','nb_cascn','nd2c','nd2c','nfet_03v3',d['Wncasc'],d['Lncasc']),
     dev('mpref','nb','nb','vdd','vdd','pfet_03v3',d['Wmsrc'],d['Lmsrc']),
     dev('mpout','no','nb','vdd','vdd','pfet_03v3',d['Wmsrc'],d['Lmsrc']),
     dev('mpc1','na','na','nb','nb','pfet_03v3',d['Wmcasc'],d['Lmcasc']),
     dev('mpc2','out','na','no','no','pfet_03v3',d['Wmcasc'],d['Lmcasc']),
     f".model swchop sw(vt=0.5 vh=0.05 ron={ron:g} roff=1e10)",
     "Swi1 inp g1 chop 0 swchop","Swi2 inn g1 chop_b 0 swchop",
     "Swi3 inn g2 chop 0 swchop","Swi4 inp g2 chop_b 0 swchop",
     "Swa1 nd1a nd1c chop 0 swchop","Swa2 nd1a nd2c chop_b 0 swchop",
     "Swa3 nd2a nd2c chop 0 swchop","Swa4 nd2a nd1c chop_b 0 swchop",
     "Swb1 nd1b nd1c chop 0 swchop","Swb2 nd1b nd2c chop_b 0 swchop",
     "Swb3 nd2b nd2c chop 0 swchop","Swb4 nd2b nd1c chop_b 0 swchop",
     cov.rstrip(),".ends ota_chop"])+"\n"
def hdr(corner,title,fnoicor=None,temp=None,mismatch=False):
    s=f"{title}\n.include {PDK}/design.ngspice\n"
    if fnoicor is not None: s+=f".param fnoicor={fnoicor}\n"
    if mismatch: s+=".param sw_stat_mismatch=1\n"
    s+=f".lib {PDK}/sm141064.ngspice {corner}\n"
    if temp is not None: s+=f".options temp={temp}\n"
    return s
def circuit(ota,bias,vdd=3.3,chop=False,ron=100.,cov_ff=0.0):
    return (bias_subckt(bias)+ota_core(ota,chop=chop,ron=ron,cov_ff=cov_ff)+
        f"Vdd vdd 0 {vdd}\nIpb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
        "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\n")
def read_raw(path):
    txt=open(path).read(); head,vals=txt.split('Values:',1)
    nv=int([l for l in head.splitlines() if l.startswith('No. Variables')][0].split(':')[1])
    names=[]; inv=False
    for l in head.splitlines():
        if l.startswith('Variables:'): inv=True; continue
        if inv:
            p=l.split()
            if len(p)>=2 and p[0].isdigit(): names.append(p[1])
    arr=np.fromstring(vals,sep=' ').reshape(-1,nv+1)[:,1:]
    return names,arr
def prints(log,keys):
    out={}
    for line in log.splitlines():
        st=line.strip()
        for k in keys:
            if st.startswith(k+' ='):
                try: out[k]=float(st.split('=')[1])
                except ValueError: pass
    return out
def stats(vals):
    vals=[v for v in vals if v is not None]
    if not vals: return dict(n=0)
    return dict(n=len(vals),mean=statistics.mean(vals),
        sigma=statistics.stdev(vals) if len(vals)>1 else 0.0,min=min(vals),max=max(vals))
def sndr_db(nd_uv,amp_mv=201): return 20*math.log10(amp_mv/math.sqrt(2)*1000/nd_uv)

CORN5=[('typical','typical',{}),('ss','ss',{}),('ff','ff',{}),
       ('cold','ss',dict(vdd=3.0,temp=-40)),('hot','ff',dict(vdd=3.6,temp=125))]
DET19=CORN5[:1]+[('ss_V3.0_T-40','ss',dict(vdd=3.0,temp=-40)),('ss_V3.0','ss',dict(vdd=3.0)),
       ('ff_V3.6_T125','ff',dict(vdd=3.6,temp=125))]+[
 ('ss','ss',{}),('ff','ff',{}),('ff_V3.6','ff',dict(vdd=3.6)),
 ('typical_V3.0','typical',dict(vdd=3.0)),('typical_V3.6','typical',dict(vdd=3.6)),
 ('typical_T-40','typical',dict(temp=-40)),('typical_T125','typical',dict(temp=125)),
 ('ss_V3.6','ss',dict(vdd=3.6)),('ss_T-40','ss',dict(temp=-40)),('ss_T125','ss',dict(temp=125)),
 ('ff_V3.0','ff',dict(vdd=3.0)),('ff_T-40','ff',dict(temp=-40)),('ff_T125','ff',dict(temp=125)),
 ('ss_V3.0_T125','ss',dict(vdd=3.0,temp=125)),('ff_V3.6_T-40','ff',dict(vdd=3.6,temp=-40))]
# det19 = screen4 + p3 15, order as ba2 (typical in screen last there; set identical)
assert len(DET19)==19 and len(set(k for k,_,_ in DET19))==19

# ---- SC deck ----
def sc_deck(name,phase,corner='typical',temp=None,vdd=3.3,ota=None,bias=None,
            variant='plain',ron=100.,chop_cycles=2,cov_ff=0.0,caz_pf=None,
            mismatch=False,seed_id=None,contingency=False,reason=None):
    ota=ota or C05_OTA; bias=bias or C05_BIAS
    pwl=['0 2.05']
    for k in range(1,12):
        vin=2.05 if k%2==0 else 1.25; prev=1.25 if k%2==0 else 2.05
        pwl.append(f"{k*T*1e9:.3f}n {prev}"); pwl.append(f"{k*T*1e9+1:.3f}n {vin}")
    pwl.append(f"{12*T*1e9:.3f}n 1.25")
    extra=""; ic=".ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65"
    if variant=='chop':
        ota_line="Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop"
        caps="Cs ns nb1 2p\nCd nd nb1 2p\nCf out n1 4p\n"
        sw="S3 nb1 vcm phi1 0 swmod\nS4 nb1 n1 phi2 0 swmod\n"
        per=chop_cycles*T*1e9; wid=per/2; delay=T*1e9-38
        extra=(f"Vchop chop 0 PULSE(3.3 0 {delay:.4f}n 2n 2n {wid:.4f}n {per:.4f}n)\n"
               f"Vchopb chop_b 0 PULSE(0 3.3 {delay:.4f}n 2n 2n {wid:.4f}n {per:.4f}n)\n")
        circ=circuit(ota,bias,vdd,chop=True,ron=ron,cov_ff=cov_ff)
    elif variant=='cds_emb':
        ota_line="Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn ota_x"
        caps="Cs ns n1 2p\nCd nd n1 2p\nCf out n1 4p\n"; sw=""
        circ=circuit(ota,bias,vdd)
    elif variant=='pingpong':
        ota_line=("XotaA vcm innA outA vdd 0 pb_tail pb_fold nb_cascn ota_x\n"
                  "XotaB vcm innB outB vdd 0 pb_tail pb_fold nb_cascn ota_x\n"
                  f"CazA innA azA {caz_pf:g}p\nCazB innB azB {caz_pf:g}p\n"
                  "RinnA innA azA 1e12\nRinnB innB azB 1e12\n"
                  "SoutA outA out ppa 0 swmod\nSoutB outB out ppb 0 swmod\n"
                  "SaznA azA n1 ppa 0 swmod\nSaznB azB n1 ppb 0 swmod\n"
                  "SazvA azA vcm ppb 0 swmod\nSazvB azB vcm ppa 0 swmod\n"
                  "SfbA outA innA ppb 0 swmod\nSfbB outB innB ppa 0 swmod\n")
        caps="Cs ns nb1 2p\nCd nd nb1 2p\nCf out n1 4p\n"
        sw="S3 nb1 vcm phi1 0 swmod\nS4 nb1 n1 phi2 0 swmod\n"
        extra=(f"Vppa ppa 0 PULSE(3.3 0 {T*1e9-38:.4f}n 2n 2n {T*1e9:.4f}n {2*T*1e9:.4f}n)\n"
               f"Vppb ppb 0 PULSE(0 3.3 {T*1e9-38:.4f}n 2n 2n {T*1e9:.4f}n {2*T*1e9:.4f}n)\n")
        ic=(".ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65 "
            "v(innA)=1.65 v(innB)=1.65 v(outA)=1.65 v(outB)=1.65 v(azA)=1.65 v(azB)=1.65")
        circ=circuit(ota,bias,vdd)
    else: # plain / no-chop control
        ota_line="Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn ota_x"
        caps="Cs ns nb1 2p\nCd nd nb1 2p\nCf out n1 4p\n"
        sw="S3 nb1 vcm phi1 0 swmod\nS4 nb1 n1 phi2 0 swmod\n"
        circ=circuit(ota,bias,vdd)
    body=hdr(corner,name,temp=temp,mismatch=mismatch)+circ+extra+f"""
* seed_id={seed_id} mismatch={int(mismatch)} variant={variant} ron={ron} chop_cycles={chop_cycles} cov_ff={cov_ff} caz_pf={caz_pf}
Vcm vcm 0 1.65
{ota_line}
{caps}Cl out 0 1p
.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
S1 ns vin phi1 0 swmod
S2 ns vcm phi2 0 swmod
S1d nd vdac phi1 0 swmod
S2d nd vcm phi2 0 swmod
{sw}Srst out n1 rst 0 swmod
Vin vin 0 PWL({' '.join(pwl)})
Vdac vdac 0 1.65
Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 534n {T*1e9:.4f}n)
Vphi2 phi2 0 PULSE(0 3.3 610n 2n 2n 534n {T*1e9:.4f}n)
Vrst rst 0 PULSE(0 3.3 0 2n 2n 40n 29.2969u)
{ic}
.tran 0.5n {12*T:.6g} 0 0.5n uic
.control
op
print i(vdd) v(out) v(nb_cascn) v(pb_fold) v(pb_tail)
run
set filetype=ascii
write {DECKS}/{name}.raw v(out) v(n1) v(nb_cascn)
.endc
.end
"""
    log,wall=run_deck(name,body,phase,contingency=contingency,reason=reason)
    names,rows=read_raw(os.path.join(DECKS,name+'.raw'))
    tt,outv,n1v=rows[:,0],rows[:,1],rows[:,2]
    ts=np.array([n*T+1140e-9 for n in range(12)])
    vals=np.interp(ts,tt,outv); n1s=np.interp(ts,tt,n1v)
    dx=np.diff(vals)
    dxs=[float((x-0.2*math.copysign(1,x))*1e6) for x in dx[3:]]
    pair=[(dxs[i]+dxs[i+1])/2 for i in range(0,8,2)]
    ripple=max(abs(dxs[i]-pair[i//2]) for i in range(8))/1000.0
    n1pair=[((n1s[i]+n1s[i+1])/2-1.65)*1e3 for i in (4,6,8,10)]
    t=prints(log,['i(vdd)','v(out)','v(nb_cascn)','v(pb_fold)','v(pb_tail)'])
    return dict(corner=corner,temp_c=temp,vdd=vdd,variant=variant,ron=ron,
        chop_cycles=chop_cycles,cov_ff=cov_ff,caz_pf=caz_pf,seed_id=seed_id,mismatch=mismatch,
        dx_err_signed_uv=dxs,dx_err_absmax_uv=float(max(abs(x) for x in dxs)),
        pair_avg_uv=[float(x) for x in pair],pair_avg_absmax_uv=float(max(abs(x) for x in pair)),
        ripple_pk_mv=float(ripple),out_v=[float(x) for x in vals],n1_v=[float(x) for x in n1s],
        n1_err_mv=float((np.mean(n1s[4:])-1.65)*1e3),
        resid_offset_mv=float(np.mean(pair)/2/1000.0),
        resid_offset_n1pair_mv=float(np.mean(n1pair)),
        idd_ua=-t.get('i(vdd)',0)*1e6,power_mw=-t.get('i(vdd)',0)*vdd*1e3,
        nb_cascn_v=t.get('v(nb_cascn)'),wall_s=wall)

# ---- noise deck ----
GROUPS={'input':{'xmp1','xmp2'},'fold':{'xmnf1','xmnf2'},
 'mirror_src':{'xmpref','xmpout'},'mirror_casc':{'xmpc1','xmpc2'},
 'ncasc':{'xmnc1','xmnc2'},'tail':{'xmtail'}}
def group_of(name):
    parts=set(name.lower().split('.'))
    for g,toks in GROUPS.items():
        if parts & toks: return g
    if any(p.startswith('xbg') or p in ('xmbpr','xmbnr','xsrcn','xmbncs','xmbnref','xmbpref','xmbpcs','xsrcp') for p in parts):
        return 'bias'
    return 'other'
def inband_psd(f,en):
    fg=np.logspace(math.log10(25),math.log10(500),2000)
    eg=np.exp(np.interp(np.log(fg),np.log(f),np.log(np.maximum(en,1e-30))))
    return float(np.trapz(eg**2,fg))
def noise_deck(name,phase,corner='typical',fnoicor=1,ota=None,bias=None,temp=None,vdd=3.3,recover=False):
    ota=ota or C05_OTA; bias=bias or C05_BIAS
    body=hdr(corner,name,fnoicor=fnoicor,temp=temp)+circuit(ota,bias,vdd)+f"""
Vin inp 0 DC 1.65 AC 1
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
.control
op
print i(vdd) v(out) v(nb_cascn) v(pb_fold) v(pb_tail)
noise v(out) Vin dec 20 10 100meg 1
print onoise_total inoise_total
setplot noise1
set filetype=ascii
write {DECKS}/{name}_noise.raw all
.endc
.end
"""
    if recover:
        log=open(os.path.join(LOGS,name+'.log')).read(); wall=0.0
    else:
        log,wall=run_deck(name,body,phase)
    names,rows=read_raw(os.path.join(DECKS,name+'_noise.raw'))
    f=rows[:,0]; idx={n:i for i,n in enumerate(names)}
    inn=rows[:,idx['inoise_spectrum']]
    ew=float(np.median(inn[(f>=8e5)&(f<=2e6)]))
    psd_tot=inband_psd(f,inn); inband_en=math.sqrt(psd_tot)
    grp={}; dev_psd={}
    for n in names:
        if n.startswith('onoise.') and n.endswith('.m0'):
            psd=inband_psd(f,rows[:,idx[n]]); dev_psd[n]=psd
            g=group_of(n); grp[g]=grp.get(g,0.0)+psd
    shares={g:(v/psd_tot if psd_tot>0 else None) for g,v in sorted(grp.items())}
    # 50Hz PSD share
    i50=int(np.argmin(abs(f-50))); grp50={}
    for n in names:
        if n.startswith('onoise.') and n.endswith('.m0'):
            g=group_of(n); grp50[g]=grp50.get(g,0.0)+float(rows[i50,idx[n]]**2)
    tot50=float(inn[i50]**2)
    shares50={g:v/tot50 for g,v in sorted(grp50.items())}
    t=prints(log,['i(vdd)','v(out)','v(nb_cascn)','onoise_total','inoise_total'])
    return dict(corner=corner,temp_c=temp,vdd=vdd,fnoicor=fnoicor,ew_nv=ew*1e9,
        inband_en_uv=inband_en*1e6,flicker_nd_uv=2*inband_en*1e6,
        en_50hz_nv=float(inn[i50]*1e9),psd_inband=psd_tot,
        group_psd=grp,group_share=shares,group_share_50hz=shares50,
        device_psd_sum_ratio=(sum(dev_psd.values())/psd_tot if psd_tot>0 else None),
        n_device_vectors=len(dev_psd),
        mirror_share=(shares.get('mirror_src',0)+shares.get('mirror_casc',0)),
        idd_ua=-t.get('i(vdd)',0)*1e6,power_mw=-t.get('i(vdd)',0)*vdd*1e3,
        vout_v=t.get('v(out)'),nb_cascn_v=t.get('v(nb_cascn)'),wall_s=wall)

def ac_deck(name,phase,corner='typical',variant='plain'):
    if variant=='chop':
        circ=circuit(C05_OTA,C05_BIAS,chop=True,ron=100.)
        ota_line="Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop\nVchop chop 0 3.3\nVchopb chop_b 0 0\n"
    else:
        circ=circuit(C05_OTA,C05_BIAS); ota_line="Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_x\n"
    body=hdr(corner,name)+circ+f"""
Va inp 0 DC 1.65 AC 0.5
Vb innsrc 0 DC 0 AC -0.5
Cac innsrc inn 10n
Lservo out inn 100
{ota_line}Cl out 0 1p
.control
op
print i(vdd) v(out)
ac dec 20 1k 10g
setplot ac1
set filetype=ascii
write {DECKS}/{name}_ac.raw v(out)
.endc
.end
"""
    log,wall=run_deck(name,body,phase)
    txt=open(os.path.join(DECKS,name+'_ac.raw')).read(); toks=[]
    for line in txt.split('Values:',1)[1].strip().splitlines():
        p=line.split()
        if len(p)==2 and p[0].isdigit(): toks.append(p[1])
        elif len(p)==1: toks.append(p[0])
    pts,i=[],0
    while i<len(toks):
        fr=float(toks[i].split(',')[0]); i+=1
        a,b=toks[i].split(','); i+=1; pts.append((fr,complex(float(a),float(b))))
    gain0=abs(min(pts,key=lambda r:abs(math.log10(r[0]/1e4)))[1]); gbw=pm=None
    for a,b in zip(pts,pts[1:]):
        if a[0]<1e5: continue
        ga,gb=abs(a[1]),abs(b[1])
        if ga>=1.0>gb:
            tt=math.log10(ga)/(math.log10(ga)-math.log10(gb))
            gbw=10**(math.log10(a[0])+tt*(math.log10(b[0])-math.log10(a[0])))
            ph=math.degrees(math.atan2(a[1].imag,a[1].real)); pm=180+ph if ph<0 else ph-180
            break
    t=prints(log,['i(vdd)','v(out)'])
    return dict(corner=corner,variant=variant,gain_db=20*math.log10(gain0),gbw_hz=gbw,pm_deg=pm,
        idd_ua=-t.get('i(vdd)',0)*1e6,power_mw=-t.get('i(vdd)',0)*3.3*1e3,wall_s=wall)

def afe3_deck(name,phase,corner='typical',variant='chop'):
    # 6 follower OTAs shared bias; Int1 x3 winner topology, Int2 x3 plain
    lines=[hdr(corner,name),bias_subckt(C05_BIAS),ota_core(C05_OTA),
           ota_core(C05_OTA,chop=True,ron=100.) if variant=='chop' else ""]
    lines.append("Vdd vdd 0 PWL(0 0 1u 3.3 5u 3.3)\nVcm vcm 0 PWL(0 0 1u 1.65 5u 1.65)\n"
                 "Ipb pb_tail 0 12u\nInb 0 pb_fold 12u\n"
                 "Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x\n")
    if variant=='chop':
        per=2*T*1e9
        lines.append(f"Vchop chop 0 PULSE(3.3 0 {T*1e9-38:.4f}n 2n 2n {T*1e9:.4f}n {per:.4f}n)\n"
                     f"Vchopb chop_b 0 PULSE(0 3.3 {T*1e9-38:.4f}n 2n 2n {T*1e9:.4f}n {per:.4f}n)\n")
    nodes=[]
    for i in range(1,7):
        if i<=3 and variant=='chop':
            lines.append(f"Xota{i} vcm out{i} out{i} vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop\n")
        elif i<=3 and variant=='pingpong':
            lines.append(f"Xota{i} vcm out{i} out{i} vdd 0 pb_tail pb_fold nb_cascn ota_x\n")
        else:
            lines.append(f"Xota{i} vcm out{i} out{i} vdd 0 pb_tail pb_fold nb_cascn ota_x\n")
        lines.append(f"Cl{i} out{i} 0 1p\n"); nodes.append(f"v(out{i})")
    body="".join(lines)+f"""
.ic {' '.join(f'v(out{i})=0' for i in range(1,7))}
.tran 2n 5u 0 2n uic
.control
run
set filetype=ascii
write {DECKS}/{name}.raw {' '.join(nodes)} v(nb_cascn) v(vdd)
.endc
.end
"""
    log,wall=run_deck(name,body,phase)
    names,rows=read_raw(os.path.join(DECKS,name+'.raw')); tt=rows[:,0]
    fin=[]; mx=[]
    for i in range(6):
        col=rows[:,i+1]; fin.append(float(np.mean(col[tt>=4.5e-6]))); mx.append(float(np.max(col)))
    return dict(corner=corner,variant=variant,out_final_v=fin,out_max_v=mx,
        final_err_mv=[(x-1.65)*1e3 for x in fin],
        overshoot_mv=[(mx[i]-fin[i])*1e3 for i in range(6)],
        nb_final_v=float(np.mean(rows[tt>=4.5e-6,7])),wall_s=wall,
        note='simplified 6-OTA shared-bias startup; full afe3 bandgap/chV excluded')

def batch(jobs,workers=4):
    def one(k,fn):
        try: return k,fn()
        except SystemExit: raise
        except Exception as e: return k,{'error':f'{type(e).__name__}: {e}'}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(lambda j:one(*j),jobs))
def run_jobs(jobs,store,workers=4,chunk=20):
    todo=[(k,f) for k,f in jobs if k not in store]
    print('jobs todo',len(todo),'counts',led['counts'],flush=True)
    for j in range(0,len(todo),chunk):
        store.update(batch(todo[j:j+chunk],workers=workers)); save()
        print(' chunk',j,'counts',led['counts'],flush=True)
    return store

# ---- projection ----
ND_NONFL=3.25; NDHARM_F1=0.337
def project_chop(ndfl,mirror_share,ndfl_f1,intermod=0.0):
    harm=NDHARM_F1*(ndfl/ndfl_f1) if ndfl_f1 else NDHARM_F1
    resid=math.sqrt(mirror_share*ndfl**2+(1-mirror_share)*harm**2)
    tot=math.sqrt(ND_NONFL**2+resid**2+intermod**2+0.8**2)
    return dict(resid_flicker_uv=resid,nd_total_uv=tot,sndr_201_db=sndr_db(tot),
                sndr_20_db=sndr_db(tot,20),intermod_uv=intermod,fold_incr_uv=0.8)
def project_cds(caz_pf,intermod=0.0,dq_fc=1.0):
    ktc=math.sqrt(1.380649e-23*300/(caz_pf*1e-12))*1e6/math.sqrt(819)
    inj=(dq_fc*1e-15/4e-12)*1e6/math.sqrt(819)
    resid=math.sqrt(ktc**2+inj**2+0.5**2)
    tot=math.sqrt(ND_NONFL**2+resid**2+intermod**2+0.5**2)
    return dict(ktc_uv=ktc,inj_sampled_uv=inj,resid_uv=resid,nd_total_uv=tot,
                sndr_201_db=sndr_db(tot),sndr_20_db=sndr_db(tot,20),
                static_inj_offset_mv=dq_fc*1e-15/(caz_pf*1e-12)*1e3)

def freeze():
    R['freeze']=dict(t_start=time.time(),
      approval='owner 2026-12-22 00:42 IST max170 ngspice+32 behavioural, flicker SNDR f0+f1 acceptance, adoption HOLD',
      subject='C05 Int1-only primary; AZ IOS FAIL retained; fnoicor1+20mV FAIL retained dual',
      caps=dict(ngspice=170,behavioural=32,contingency_inside=12,wall_h=6),
      phases='P0 6 attribution; G0 mirror>21.1% chop stops CDS may continue, methods disagree>10pt stop all; '
             'P1a chop det30, P1b CDS screen9; G1 pair-avg>500 ron<=300 / ripple>5mVpk / gain-collapse control passes / CDS dx>500 => arm stops no MC; '
             'P2 MC80 contingent + behavioural32; G2 sigma>0.288/intermod>1uVrms/projected f1 SNDR<85 => no P3; P3 winner33',
      acceptance='SNDR>=85 f0 AND f1, ND<=7.99uVrms, pair-avg<=500uV, sigma<=0.288mV, PM>=28deg, 20mV FAIL retained',
      extraction='see bc.py docstring FREEZE (frozen before first deck)',
      bc_py_sha256=sha(os.path.abspath(__file__)),
      proposal_sha256=sha(os.path.join(MISSION,'continuous-branch-chop','REPORT.md')),
      ba2_py_sha256=sha(os.path.join(MISSION,'continuous-b-a2-exec','scripts','ba2.py')),
      ngspice=NGSPICE)
    save(); print('freeze done',led['counts'])

def phase0():
    assert 'freeze' in R
    P=R.setdefault('phase0',{})
    scaled={
     'input_x4':ota_geom(260,3.6,110,7.9,30,2,120,4),
     'fold_x4':ota_geom(130,1.8,220,15.8,30,2,120,4),
     'mirror_src_x4':ota_geom(130,1.8,110,7.9,60,2,120,4),
     'mirror_casc_x4':ota_geom(130,1.8,110,7.9,30,2,240,8)}
    jobs=[('base_f0',lambda:noise_deck('p0_base_f0','phase0',fnoicor=0)),
          ('base_f1',lambda:noise_deck('p0_base_f1','phase0',fnoicor=1))]
    for k,g in scaled.items():
        jobs.append((k,lambda k=k,g=g:noise_deck(f'p0_{k}_f1','phase0',fnoicor=1,ota=g)))
    run_jobs(jobs,P,workers=3,chunk=6)
    if any('error' in v or not (0.5<v.get('device_psd_sum_ratio',0)<2) for v in P.values()):
        R.setdefault('infra_fixes',[]).append(
          'phase0 extraction np.trapezoid->np.trapz (numpy1.26) + device-total .m0 filter; '
          'recovered from existing raw/logs, 0 extra ngspice, freeze method unchanged, bc.py sha superseded; '
          'also raw column index off-by-one fixed (idx=i, arr stripped of index col), re-recovered 0 ngspice')
        rec={'base_f0':dict(fnoicor=0),'base_f1':dict(fnoicor=1)}
        for k,g in scaled.items(): rec[k]=dict(fnoicor=1,ota=g)
        for k in list(P):
            if 'error' in P[k] or not (0.5<P[k].get('device_psd_sum_ratio',0)<2):
                nm='p0_'+k if k.startswith('base') else f'p0_{k}_f1'
                P[k]=noise_deck(nm,'phase0',recover=True,**rec[k])
        save()
    base=P['base_f1']; shares1=base['group_share']
    share2={}
    for grp,key in (('input','input_x4'),('fold','fold_x4'),
                    ('mirror_src','mirror_src_x4'),('mirror_casc','mirror_casc_x4')):
        ratio=P[key]['psd_inband']/base['psd_inband']
        share2[grp]=dict(psd_ratio=ratio,share=(1-ratio)/0.75,
                         nd_uv=P[key]['flicker_nd_uv'],ew_nv=P[key]['ew_nv'])
    disagree={g:abs(shares1.get(g,0)-share2[g]['share'])*100 for g in share2}
    mirror1=base['mirror_share']
    mirror2=share2['mirror_src']['share']+share2['mirror_casc']['share']
    R['g0']=dict(mirror_share_method1=mirror1,mirror_share_method2=mirror2,
        mirror_ceiling=0.211,chop_stops=bool(mirror1>0.211),
        shares_method1=shares1,shares_method1_50hz=base['group_share_50hz'],
        shares_method2=share2,disagreement_pt=disagree,
        max_disagreement_pt=max(disagree.values()),
        stop_all=bool(max(disagree.values())>10),
        base_f0=dict(nd_uv=P['base_f0']['flicker_nd_uv'],ew_nv=P['base_f0']['ew_nv'],
                     mirror_share=P['base_f0']['mirror_share']),
        base_f1=dict(nd_uv=base['flicker_nd_uv'],ew_nv=base['ew_nv']),
        device_psd_sum_ratio=base['device_psd_sum_ratio'],
        counts=dict(led['counts']))
    save(); print('G0',json.dumps(R['g0'],indent=1))

def phase1():
    g0=R['g0']
    if g0['stop_all']:
        R['phase1']=dict(status='STOPPED G0 methods disagree >10pt'); save()
        print('STOP ALL G0'); return
    # 1a chop det30 unless chop stopped at G0
    if not g0['chop_stops']:
        P=R.setdefault('phase1a_chop',{}); jobs=[]
        for ron in (20.,100.,300.):
            for key,corner,kw in CORN5:
                nm=f'p1a_chop{int(ron)}_{key}'
                jobs.append((nm,lambda nm=nm,ron=ron,corner=corner,kw=kw:
                    sc_deck(nm,'phase1a',corner,variant='chop',ron=ron,**kw)))
        for cyc in (4,8):
            for key,corner,kw in (CORN5[0],CORN5[3],CORN5[4]):
                nm=f'p1a_chop100_fs{cyc}_{key}'
                jobs.append((nm,lambda nm=nm,cyc=cyc,corner=corner,kw=kw:
                    sc_deck(nm,'phase1a',corner,variant='chop',ron=100.,chop_cycles=cyc,**kw)))
        for cov in (2.,5.):
            for key,corner,kw in (CORN5[0],CORN5[3]):
                nm=f'p1a_chop100_cov{int(cov)}_{key}'
                jobs.append((nm,lambda nm=nm,cov=cov,corner=corner,kw=kw:
                    sc_deck(nm,'phase1a',corner,variant='chop',ron=100.,cov_ff=cov,**kw)))
        for key,corner,kw in (CORN5[0],CORN5[3],CORN5[4]):
            nm=f'p1a_nochop_{key}'
            jobs.append((nm,lambda nm=nm,corner=corner,kw=kw:
                sc_deck(nm,'phase1a',corner,variant='plain',**kw)))
        jobs.append(('p1a_gc_candB_hot',lambda:sc_deck('p1a_gc_candB_hot','phase1a','ff',
            vdd=3.6,temp=125,variant='chop',ron=100.,ota=CANDB_OTA,bias=CANDB_BIAS)))
        jobs.append(('p1a_gc_F5_hot',lambda:sc_deck('p1a_gc_F5_hot','phase1a','ff',
            vdd=3.6,temp=125,variant='chop',ron=100.,ota=F5_OTA,bias=F5_BIAS)))
        assert len(jobs)==30,len(jobs)
        run_jobs(jobs,P,workers=4,chunk=10)
    # 1b CDS screen9 (always, unless stop_all)
    P=R.setdefault('phase1b_cds',{}); jobs=[]
    for caz in (1.,2.):
        for key,corner,kw in (CORN5[0],CORN5[3],CORN5[4]):
            nm=f'p1b_pp{int(caz)}_{key}'
            jobs.append((nm,lambda nm=nm,caz=caz,corner=corner,kw=kw:
                sc_deck(nm,'phase1b',corner,variant='pingpong',caz_pf=caz,**kw)))
    for key,corner,kw in (CORN5[0],CORN5[3],CORN5[4]):
        nm=f'p1b_cdsemb_{key}'
        jobs.append((nm,lambda nm=nm,corner=corner,kw=kw:
            sc_deck(nm,'phase1b',corner,variant='cds_emb',**kw)))
    assert len(jobs)==9
    run_jobs(jobs,P,workers=3,chunk=9)
    # G1
    g1={}
    if not g0['chop_stops']:
        C=R['phase1a_chop']
        chop_rows={k:v for k,v in C.items() if k.startswith('p1a_chop')}
        pair_max=max(v['pair_avg_absmax_uv'] for v in chop_rows.values() if 'error' not in v)
        rip_max=max(v['ripple_pk_mv'] for v in chop_rows.values() if 'error' not in v)
        gc=C['p1a_gc_candB_hot']; gc_f5=C['p1a_gc_F5_hot']
        errs=[k for k,v in C.items() if 'error' in v]
        chop_pass=bool(not errs and pair_max<=500 and rip_max<=5 and gc['pair_avg_absmax_uv']>500)
        g1['chop']=dict(pass_=chop_pass,pair_avg_max_uv=pair_max,ripple_max_mv=rip_max,
            gc_candB_hot_pair_avg_uv=gc['pair_avg_absmax_uv'],
            gc_candB_hot_legacy_uv=gc['dx_err_absmax_uv'],
            gc_F5_hot_pair_avg_uv=gc_f5['pair_avg_absmax_uv'],
            gc_F5_hot_legacy_uv=gc_f5['dx_err_absmax_uv'],
            nochop_legacy_uv={k:C[k]['dx_err_absmax_uv'] for k in C if 'nochop' in k},
            errors=errs,
            rows={k:dict(pair=v.get('pair_avg_absmax_uv'),legacy=v.get('dx_err_absmax_uv'),
                         ripple_mv=v.get('ripple_pk_mv')) for k,v in sorted(C.items())})
    else:
        g1['chop']=dict(pass_=False,reason='G0 mirror share >21.1% chop stopped, Phase1a not spent')
    D=R['phase1b_cds']; variants={}
    for var,keys in (('pingpong1',['p1b_pp1_typical','p1b_pp1_cold','p1b_pp1_hot']),
                     ('pingpong2',['p1b_pp2_typical','p1b_pp2_cold','p1b_pp2_hot']),
                     ('cds_emb',['p1b_cdsemb_typical','p1b_cdsemb_cold','p1b_cdsemb_hot'])):
        dxs=[D[k].get('dx_err_absmax_uv',1e18) for k in keys]
        variants[var]=dict(dxmax_uv=dict(zip(keys,dxs)),max_uv=max(dxs),pass_=bool(max(dxs)<=500),
            pair_avg_max_uv=max(D[k].get('pair_avg_absmax_uv',1e18) for k in keys),
            resid_offset_mv={k:D[k].get('resid_offset_mv') for k in keys})
    passing=[v for v in variants if variants[v]['pass_']]
    winner=min(passing,key=lambda v:variants[v]['max_uv']) if passing else None
    g1['cds']=dict(pass_=winner is not None,winner_variant=winner,variants=variants)
    g1['counts']=dict(led['counts']); R['g1']=g1; save()
    print('G1 chop',g1['chop'].get('pass_'),g1['chop'].get('pair_avg_max_uv'),
          g1['chop'].get('ripple_max_mv'),g1['chop'].get('gc_candB_hot_pair_avg_uv'))
    print('G1 cds',g1['cds']['pass_'],winner,{v:variants[v]['max_uv'] for v in variants})

def dsm_eval(vos_mv,fchop_div,signal_mv):
    N=(2048+16)*128; x_amp=signal_mv/400.0
    def run(vos):
        u1=u2=0.0; y=np.empty(N)
        sgn=1.0; half=fchop_div//2
        for n in range(N):
            if n%half==0 and n>0: sgn=-sgn
            x=x_amp*math.sin(2*math.pi*500*n/FS)
            u1+=0.5*(x-y[n-1] if n>0 else x)+0.5*sgn*vos/400.0
            u2+=0.5*(u1-(y[n-1] if n>0 else 0.0))
            y[n]=1.0 if u2>=0 else -1.0
        # sinc3 CIC OSR128
        h=np.convolve(np.convolve(np.ones(128),np.ones(128)),np.ones(128))/128**3
        dec=np.convolve(y,h)[len(h)-1::128][:2064][16:]
        X=np.fft.rfft(dec); nout=len(dec)
        power=2*np.abs(X)**2/nout**2  # per positive bin, approx
        freqs=np.fft.rfftfreq(nout,d=128/FS)
        sig_bin=int(round(500/(FS/128/nout)))
        mask=(freqs>=25)&(freqs<=500); mask[sig_bin]=False
        nd_uv=math.sqrt(float(np.sum(power[mask])))*400e3
        sig_uv=math.sqrt(float(power[sig_bin]))*400e3 if signal_mv>0 else 0.0
        return nd_uv,sig_uv
    nd,sig=run(vos_mv); nd0,_=run(0.0)
    inter=math.sqrt(abs(nd**2-nd0**2))
    return dict(kind='dsm_ripple',vos_mv=vos_mv,fchop_hz=FS/fchop_div,signal_mvpk=signal_mv,
        inband_nd_uv=nd,inband_nd_vos0_uv=nd0,intermod_uv=inter,signal_rms_uv=sig,
        sndr_beh_db=(20*math.log10(sig/nd) if sig>0 and nd>0 else None),
        model='2nd-order 1-bit DSM E, a1=a2=0.5, sinc3 OSR128, paired Vos0 control')

def phase2beh():
    g1=R['g1']
    if not (g1['chop']['pass_'] or g1['cds']['pass_']):
        R['phase2']=dict(status='STOPPED G1 both arms fail, MC+behavioural not spent'); save()
        print('STOP G1 both'); return
    if g1['chop']['pass_']:
        P=R.setdefault('phase2_chop_mc',{}); jobs=[]
        for i in range(32):
            nm=f'p2_chop_mc_tt_{i:02d}'
            jobs.append((nm,lambda nm=nm,i=i:sc_deck(nm,'phase2','typical',variant='chop',
                ron=100.,mismatch=True,seed_id=20261222001+i)))
        for i in range(16):
            nm=f'p2_chop_mc_cold_{i:02d}'
            jobs.append((nm,lambda nm=nm,i=i:sc_deck(nm,'phase2','ss',vdd=3.0,temp=-40,
                variant='chop',ron=100.,mismatch=True,seed_id=20261222101+i)))
            nm=f'p2_chop_mc_hot_{i:02d}'
            jobs.append((nm,lambda nm=nm,i=i:sc_deck(nm,'phase2','ff',vdd=3.6,temp=125,
                variant='chop',ron=100.,mismatch=True,seed_id=20261222201+i)))
        assert len(jobs)==64
        run_jobs(jobs,P,workers=4,chunk=16)
    if g1['cds']['pass_']:
        var=g1['cds']['winner_variant']
        variant='cds_emb' if var=='cds_emb' else 'pingpong'
        caz=None if var=='cds_emb' else float(var[-1])
        P=R.setdefault('phase2_cds_mc',{}); jobs=[]
        for i in range(16):
            nm=f'p2_cds_mc_tt_{i:02d}'
            jobs.append((nm,lambda nm=nm,i=i,variant=variant,caz=caz:
                sc_deck(nm,'phase2','typical',variant=variant,caz_pf=caz,
                        mismatch=True,seed_id=20261222301+i)))
        run_jobs(jobs,P,workers=4,chunk=16)
    # behavioural 32
    B=R.setdefault('behavioural',{})
    mirror=R['g0']['mirror_share_method1']; ndfl_f1=R['phase0']['base_f1']['flicker_nd_uv']
    ndfl_f0=R['phase0']['base_f0']['flicker_nd_uv']
    jobs=[]
    for vos in (0.565,1.7):
        for div in (2,4,8):
            for sig in (201,20,0):
                jobs.append((f'dsm_vos{vos}_fs{div}_sig{sig}',
                    lambda vos=vos,div=div,sig=sig:dsm_eval(vos,div,sig)))
    def inj_eval(dq):
        # periodic injection step dQ/Cf at fchop fs/2, CIC min rejection 163dB analytic
        step_uv=dq*1e-15/4e-12*1e6; leak=step_uv*10**(-163.3/20)
        p=project_chop(ndfl_f1,mirror,ndfl_f1,intermod=leak)
        return dict(kind='injection',dq_fc=dq,step_uv=step_uv,leak_uv=leak,**p)
    def cov_eval(cov):
        spike_mv=cov*1e-15*3.3/1e-12*1e3
        # residual after phi settle: exp(-534ns/50ns) E settling factor, periodic leak via CIC
        resid_step_uv=spike_mv*1000*math.exp(-534/50); leak=resid_step_uv*10**(-163.3/20)
        p=project_chop(ndfl_f1,mirror,ndfl_f1,intermod=leak)
        return dict(kind='feedthrough',cov_ff=cov,spike_mv=spike_mv,
                    resid_step_uv=resid_step_uv,leak_uv=leak,**p)
    def fold_eval(incr):
        resid=math.sqrt(mirror*ndfl_f1**2+(1-mirror)*NDHARM_F1**2)
        tot=math.sqrt(ND_NONFL**2+resid**2+incr**2)
        return dict(kind='white_folding',fold_incr_uv=incr,resid_flicker_uv=resid,
                    nd_total_uv=tot,sndr_201_db=sndr_db(tot),sndr_20_db=sndr_db(tot,20))
    for dq in (1,5,10): jobs.append((f'inj_dq{dq}',lambda dq=dq:inj_eval(dq)))
    for cov in (2,5): jobs.append((f'cov_{cov}f',lambda cov=cov:cov_eval(cov)))
    for incr in (0.3,0.8,1.3): jobs.append((f'fold_{incr}',lambda incr=incr:fold_eval(incr)))
    for caz in (1,2,4):
        for dq in (1,5):
            jobs.append((f'cds_ktc_caz{caz}_dq{dq}',
                lambda caz=caz,dq=dq:dict(kind='cds_ktc_inj',caz_pf=caz,dq_fc=dq,
                                           **project_cds(caz,dq_fc=dq))))
    assert len(jobs)==32,len(jobs)
    for k,fn in jobs:
        if k not in B: B[k]=beh_eval(k,fn); save()
    # G2
    g2={}
    inter_primary=B['dsm_vos0.565_fs2_sig201']['intermod_uv']
    inter_max=max(v['intermod_uv'] for k,v in B.items() if k.startswith('dsm_'))
    if g1['chop']['pass_']:
        P=R['phase2_chop_mc']
        sig_tt=stats([v['resid_offset_mv'] for k,v in P.items() if '_tt_' in k and 'error' not in v])
        sig_cold=stats([v['resid_offset_mv'] for k,v in P.items() if '_cold_' in k and 'error' not in v])
        sig_hot=stats([v['resid_offset_mv'] for k,v in P.items() if '_hot_' in k and 'error' not in v])
        pair=stats([v['pair_avg_absmax_uv'] for v in P.values() if 'error' not in v])
        rip=stats([v['ripple_pk_mv'] for v in P.values() if 'error' not in v])
        proj_f1=project_chop(ndfl_f1,mirror,ndfl_f1,intermod=inter_primary)
        proj_f0=project_chop(ndfl_f0,mirror,ndfl_f1,intermod=inter_primary)
        sigma_max=max(sig_tt['sigma'],sig_cold['sigma'],sig_hot['sigma'])
        g2['chop']=dict(pass_=bool(sigma_max<=0.288 and inter_primary<=1.0 and proj_f1['sndr_201_db']>=85),
            sigma_tt_mv=sig_tt,sigma_cold_mv=sig_cold,sigma_hot_mv=sig_hot,sigma_max_mv=sigma_max,
            pair_avg_absmax_uv=pair,ripple_pk_mv=rip,
            intermod_primary_uv=inter_primary,intermod_max_grid_uv=inter_max,
            proj_f0=proj_f0,proj_f1=proj_f1)
    if g1['cds']['pass_']:
        P=R['phase2_cds_mc']; var=g1['cds']['winner_variant']
        caz=2.0 if var=='cds_emb' else float(var[-1])
        sig=stats([v['resid_offset_mv'] for v in P.values() if 'error' not in v])
        dx=stats([v['dx_err_absmax_uv'] for v in P.values() if 'error' not in v])
        proj=project_cds(caz,intermod=0.0)
        # CDS intermod term = ktc/inj resid already in projection; gate vs 1uV on inj sampled
        g2['cds']=dict(pass_=bool(sig['sigma']<=0.288 and proj['inj_sampled_uv']<=1.0
                                  and proj['sndr_201_db']>=85),
            winner_variant=var,sigma_tt_mv=sig,dxmax_uv=dx,proj_f0=proj,proj_f1=proj,
            note='CDS projection f0=f1 (flicker high-passed, E model)')
    cand=[a for a in ('chop','cds') if g2.get(a,{}).get('pass_')]
    winner=None
    if cand:
        winner=max(cand,key=lambda a:(g2[a]['proj_f1']['sndr_201_db'],a=='chop'))
    g2['winner']=winner; g2['counts']=dict(led['counts']); R['g2']=g2; save()
    print('G2',json.dumps({k:(v.get('pass_') if isinstance(v,dict) else v) for k,v in g2.items()},indent=1))
    if 'chop' in g2: print(' chop sigma_max',g2['chop']['sigma_max_mv'],'inter',inter_primary,
                            'proj f0/f1',g2['chop']['proj_f0']['sndr_201_db'],g2['chop']['proj_f1']['sndr_201_db'])
    if 'cds' in g2: print(' cds sigma',g2['cds']['sigma_tt_mv'],'proj',g2['cds']['proj_f1']['sndr_201_db'])

def phase3():
    g2=R.get('g2',{}); winner=g2.get('winner')
    if not winner:
        R['phase3']=dict(status='STOPPED G2 no winner, Phase3 not spent'); save()
        print('STOP G2'); return
    if winner=='chop': variant,caz='chop',None
    else:
        var=R['g1']['cds']['winner_variant']
        variant='cds_emb' if var=='cds_emb' else 'pingpong'
        caz=None if var=='cds_emb' else float(var[-1])
    P=R.setdefault('phase3_det19',{}); jobs=[]
    for key,corner,kw in DET19:
        nm=f'p3_det_{key}'
        jobs.append((nm,lambda nm=nm,corner=corner,kw=kw:sc_deck(nm,'phase3',corner,
            variant=variant,ron=100.,caz_pf=caz,**kw)))
    run_jobs(jobs,P,workers=4,chunk=19)
    N=R.setdefault('phase3_noise',{}); jobs=[]
    for fno in (0,1):
        for corner in ('typical','ss','ff'):
            nm=f'p3_noise_f{fno}_{corner}'
            jobs.append((nm,lambda nm=nm,fno=fno,corner=corner:
                noise_deck(nm,'phase3',corner=corner,fnoicor=fno)))
    run_jobs(jobs,N,workers=3,chunk=6)
    A=R.setdefault('phase3_ac',{}); jobs=[]
    for corner in ('typical','ss','ff'):
        nm=f'p3_ac_{corner}'
        jobs.append((nm,lambda nm=nm,corner=corner:ac_deck(nm,'phase3',corner=corner,
            variant='chop' if winner=='chop' else 'plain')))
    run_jobs(jobs,A,workers=3,chunk=3)
    F=R.setdefault('phase3_afe3',{}); jobs=[]
    for corner in ('typical','ss','ff'):
        nm=f'p3_afe3_{corner}'
        jobs.append((nm,lambda nm=nm,corner=corner:afe3_deck(nm,'phase3',corner=corner,
            variant='chop' if winner=='chop' else variant)))
    run_jobs(jobs,F,workers=3,chunk=3)
    I=R.setdefault('phase3_int2',{}); jobs=[]
    for fno in (0,1):
        nm=f'p3_int2_noise_f{fno}'
        jobs.append((nm,lambda nm=nm,fno=fno:noise_deck(nm,'phase3',fnoicor=fno)))
    run_jobs(jobs,I,workers=2,chunk=2)
    # acceptance
    mirror=R['g0']['mirror_share_method1']; ndfl_f1=R['phase0']['base_f1']['flicker_nd_uv']
    inter=R['g2']['chop']['intermod_primary_uv'] if winner=='chop' else 0.0
    det_gate_field='pair_avg_absmax_uv' if winner=='chop' else 'dx_err_absmax_uv'
    det_max=max(v[det_gate_field] for v in P.values() if 'error' not in v)
    proj={}
    for fno in (0,1):
        for corner in ('typical','ss','ff'):
            ndfl=N[f'p3_noise_f{fno}_{corner}']['flicker_nd_uv']
            if winner=='chop': proj[f'f{fno}_{corner}']=project_chop(ndfl,mirror,ndfl_f1,intermod=inter)
            else:
                cazp=2.0 if variant=='cds_emb' else caz
                proj[f'f{fno}_{corner}']=project_cds(cazp)
    sndr_min=min(v['sndr_201_db'] for v in proj.values())
    nd_max=max(v['nd_total_uv'] for v in proj.values())
    pm_min=min(v['pm_deg'] for v in A.values() if v.get('pm_deg') is not None)
    sigma=R['g2'][winner]['sigma_max_mv'] if winner=='chop' else R['g2']['cds']['sigma_tt_mv']['sigma']
    afe_ok=all(max(abs(x) for x in v['final_err_mv'])<=50 for v in F.values() if 'error' not in v)
    acc=dict(winner=winner,det_max_uv=det_max,det_field=det_gate_field,
        proj=proj,sndr_min_db=sndr_min,nd_max_uv=nd_max,pm_min_deg=pm_min,
        sigma_mv=sigma,afe3_final_ok=afe_ok,
        int2={k:dict(nd_uv=v['flicker_nd_uv'],shaped_nd_uv=v['flicker_nd_uv']/130.0)
              for k,v in I.items()},
        pass_=bool(det_max<=500 and sndr_min>=85 and nd_max<=7.99 and pm_min>=28 and sigma<=0.288),
        note='20mV FAIL retained dual (proj sndr_20 in proj rows); adoption HOLD regardless')
    R['acceptance']=acc; R['phase3_counts']=dict(led['counts']); save()
    print('ACCEPTANCE',winner,acc['pass_'],'det',det_max,'sndr_min',sndr_min,'nd_max',nd_max,'pm',pm_min,'sigma',sigma)

if __name__=='__main__':
    stage=sys.argv[1] if len(sys.argv)>1 else 'freeze'
    {'freeze':freeze,'phase0':phase0,'phase1':phase1,'phase2beh':phase2beh,'phase3':phase3}[stage]()
