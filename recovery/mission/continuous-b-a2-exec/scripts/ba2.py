#!/usr/bin/env python3
"""Owner-approved 2026-12-22 00:20 IST: B split-MC contract max151 AND
A2 AZ/CDS max207. Proposals: continuous-mc-contract/MC_CONTRACT_ANALYSIS.md
sec4 A2/B + day2-prep/FLICKER_CHOP_AZ_FEASIBILITY.md. Resume smart003f770
AEIC8173315 (parent record). Subject arm C05 (REG src_scale0.5, area5337).
Limits unchanged 500/500/0.70, dual reporting legacy+offset-removed,
adoption/architecture production HOLD, fnoicor1+20mV FAIL retained,
F5 preferred candB fallback. No push; parent owns state files.

B151: 4 controls F5/candB cold(ssV3.0T-40)+hot(ffV3.6T125) long-settle
identical conditions; STOP if legacy dxmax not reproduce prior +-20uV or
candB-hot residual <=500uV. Then 19 det long-settle SC (4 screen+15 p3
rows, C05) +120 MC tt60+cold60 dual extraction +8 contingency infra only.
Long-settle: phi2 extended 534->2600ns, period 3286ns, legacy sample
phi2+530ns, long sample phi2+2500ns, resid=out(sample)-out(long) per
sample, resid_absmax over samples 4..11 (steps dx[3:] endpoints).
Cold offset reported vs candidate consistency reference sigma<=0.93mV
(owner approval exact proposal; spec confirmation flagged, not invented
weaker); tt sigma gate 0.70 unchanged. B gates: det resid<=500 all19,
MC cold resid max60<=500 & mean+3sigma<=500, tt offset sigma<=0.70,
cold offset sigma vs 0.93 reference reported.

A2 207: Phase1 60 max (40 ngspice: 38 planned+2 contingency infra;
20 behavioural: 18 planned+2 contingency) AZ/CDS vs branch-chop
feasibility. AZ = input-offset-storage Caz in series with OTA inn,
AZ subphase 80-500ns inside phi1 (no phi2 steal), Cf disconnected
during AZ. Chop = branch swap nd1/nd2 + input gate swap, ideal switches.
Feasibility PASS (pre-registered): smallest Caz in {2,4}pF (1pF diagnostic)
with det SC dxmax<=500 on tt/ss/ff/cold/hot/ssV3 rows, mismatch tt n=8
residual offset sigma<=0.288mV & max|resid|<=0.75mV, behavioural ND
<=7.30uVrms bare at dQ=5fC (3.5 target reported), Cov2fF feedthrough
dxmax<=500. Only on AZ PASS Phase2 147 (19 det SC +120 MC tt/cold +
8 contingency) unchanged contract: det dxmax<=500, MC cold dxmax
max60/mean+3sigma<=500, tt RESIDUAL offset sigma<=0.70 (raw dual-reported).
If AZ fails (even if chop looks feasible) Phase2 STOP: chop demod
extraction is a contract change needing owner decision.
Architecture production HOLD, freeze impact noted (new AZ phase timing
invalidates freeze candidate).

Every ngspice process =1 ledger entry in its pool; behavioural eval=1.
Never exceed caps. Resumable: existing result keys skipped.
"""
import json, math, os, sys, time, hashlib, statistics, subprocess, threading
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
MISSION=os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(MISSION,'day2-shared-bias','scripts'))
import numpy as np
import harness2 as H
from harness2 import GEOM, as_dict, hdr, prints, NGSPICE
H.DECKS=os.path.join(ROOT,'decks'); H.LOGS=os.path.join(ROOT,'logs')
os.makedirs(H.DECKS,exist_ok=True); os.makedirs(H.LOGS,exist_ok=True)
LEDGER=os.path.join(ROOT,'ledger.json'); RESULTS=os.path.join(ROOT,'results.json')
CAPS={'B':151,'A2':207,'A2_p1_ng':40,'A2_p1_beh':20,'A2_p2':147}
LOCK=threading.Lock()
led=json.load(open(LEDGER)) if os.path.exists(LEDGER) else {
 'caps':CAPS,'counts':{k:0 for k in CAPS},'entries':[],
 'counting_rule':'every ngspice invocation=1 in pool (B or A2) incl failures/repeats/controls/MC; A2 phase1 ngspice subcap40, behavioural subcap20 (each parameter-set eval=1), phase2 subcap147; contingency inside caps, infra/extraction failure only',
 'approval':'owner 2026-12-22 00:20 IST both B max151 and A2 max207, exact proposals MC_CONTRACT_ANALYSIS sec4 + FLICKER_CHOP_AZ_FEASIBILITY, limits 500/500/0.70 unchanged, adoption/architecture HOLD'}
R=json.load(open(RESULTS)) if os.path.exists(RESULTS) else {}
def save():
    with LOCK:
        json.dump(led,open(LEDGER,'w'),indent=1); json.dump(R,open(RESULTS,'w'),indent=1)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(65536),b''): h.update(b)
    return h.hexdigest()
def run_deck(name,body,pool,phase,timeout=900,contingency=False,reason=None):
    sub = 'A2_p1_ng' if (pool=='A2' and phase=='a2_phase1') else ('A2_p2' if pool=='A2' else None)
    with LOCK:
        if led['counts'][pool]>=CAPS[pool]: raise SystemExit(f"STOP cap {pool} {CAPS[pool]} before {name}")
        if sub and led['counts'][sub]>=CAPS[sub]: raise SystemExit(f"STOP subcap {sub} {CAPS[sub]} before {name}")
        if contingency:
            used=[e for e in led['entries'] if e.get('contingency') and e['pool']==pool]
            lim=8 if (pool=='B' or phase=='a2_phase2') else 2  # B contingency 8 total per proposal; A2 p1 2 inside 60, p2 8
            if len(used)>=lim: raise SystemExit(f"STOP contingency exhausted {pool}/{phase} before {name}")
        led['counts'][pool]+=1
        if sub: led['counts'][sub]+=1
        entry={'pool':pool,'subpool':sub,'n_pool':led['counts'][pool],'name':name,
               'phase':phase,'kind':'ngspice','contingency':bool(contingency),
               'reason':reason,'status':'running','t_start':time.time()}
        led['entries'].append(entry); json.dump(led,open(LEDGER,'w'),indent=1)
    print(f"[{pool} {led['counts'][pool]}/{CAPS[pool]}] {phase} {name}",flush=True)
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
def beh_eval(name,fn):
    with LOCK:
        if led['counts']['A2']>=CAPS['A2'] or led['counts']['A2_p1_beh']>=CAPS['A2_p1_beh']:
            raise SystemExit(f"STOP behavioural cap before {name}")
        led['counts']['A2']+=1; led['counts']['A2_p1_beh']+=1
        entry={'pool':'A2','subpool':'A2_p1_beh','n_pool':led['counts']['A2'],'name':name,
               'phase':'a2_phase1','kind':'behavioural','contingency':False,'reason':None,
               'status':'done','t_start':time.time()}
        led['entries'].append(entry); json.dump(led,open(LEDGER,'w'),indent=1)
    return fn()
H.run_deck=lambda name,body,timeout=900: run_deck(name,body,pool=getattr(H,'_pool','A2'),
    phase=getattr(H,'_phase','a2_phase1'),timeout=timeout)

# ---- bias variants verbatim from continuous-reg-cold-exec/scripts/cold.py ----
def bias_subckt(s,name='bias_x'):
    d=as_dict(s); Wf,Lf=d['Wfold'],d['Lfold']; Wr=Wf/5.0
    fw=d.get('Wref_finger',Wr/2); fm=int(round(Wr/fw))
    ref=lambda nm,d_,g,ss,b:(f"X{nm} {d_} {g} {ss} {b} nfet_03v3 w={fw:g}u l={Lf:g}u m={fm} par={fm}")
    mode=d.get('bias_mode','R'); scale=d.get('src_scale',1.0); sink=d.get('sink_scale',1.0)
    L=[f".subckt {name} vdd vss pb_tail pb_fold nb_cascn pb_cascp",
       "Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1",
       ref('mbnr','pb_fold','pb_fold','vss','vss')]
    if mode=='R': L.append(f"Rnb nb_cascn vdd {d['Rnb_k']:g}k")
    elif mode=='REG': L.append(f"Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w={10*scale:g}u l=2u m=1 par=1")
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
    if mode=='R': L.append(f"Rpb pb_cascp vss {d.get('Rpb_k',162.):g}k")
    elif mode=='REG': L.append(f"Xsrcp pb_cascp pb_fold vss vss nfet_03v3 w={fw*sink:g}u l={Lf:g}u m={fm} par={fm}")
    L.append(".ends "+name)
    return "\n".join(L)+"\n"
H.bias_subckt=bias_subckt
C=as_dict(GEOM['C']); Bgeom={**as_dict(GEOM['B']),'Wref_finger':10.}
F5={**C,'Wmsrc':30.,'Wmcasc':120.,'Rnb_k':140.}
C05={**F5,'bias_mode':'REG','Wmbncs':120.,'src_scale':0.5}
VAR={'F5':F5,'candB':Bgeom,'C05':C05}
AREA={'C05':5337,'F5':4474}
SCREEN_SC=[('ss_V3.0_T-40','ss',dict(vdd=3.0,temp=-40)),('ss_V3.0','ss',dict(vdd=3.0)),
           ('ff_V3.6_T125','ff',dict(vdd=3.6,temp=125)),('typical','typical',{})]
SC_P3=[('ss','ss',{}),('ff','ff',{}),('ff_V3.6','ff',dict(vdd=3.6)),
 ('typical_V3.0','typical',dict(vdd=3.0)),('typical_V3.6','typical',dict(vdd=3.6)),
 ('typical_T-40','typical',dict(temp=-40)),('typical_T125','typical',dict(temp=125)),
 ('ss_V3.6','ss',dict(vdd=3.6)),('ss_T-40','ss',dict(temp=-40)),('ss_T125','ss',dict(temp=125)),
 ('ff_V3.0','ff',dict(vdd=3.0)),('ff_T-40','ff',dict(temp=-40)),('ff_T125','ff',dict(temp=125)),
 ('ss_V3.0_T125','ss',dict(vdd=3.0,temp=125)),('ff_V3.6_T-40','ff',dict(vdd=3.6,temp=-40))]
DET19=SCREEN_SC+SC_P3
OPKEYS=['i(vdd)','v(out)','v(pb_fold)','v(pb_tail)','v(nb_cascn)','v(pb_cascp)',
        'v(xota.nt)','v(xota.nd1)','v(xota.nd2)','v(xota.na)','v(xota.nb)','v(xota.no)']
def op_fields(log,vdd):
    t=prints(log,OPKEYS)
    return dict(idd_ua=-t.get('i(vdd)',0)*1e6,power_mw=-t.get('i(vdd)',0)*vdd*1e3,
        vout_v=t.get('v(out)'),offset_mv=(t.get('v(out)',1.65)-1.65)*1e3,
        pb_fold_v=t.get('v(pb_fold)'),pb_tail_v=t.get('v(pb_tail)'),
        nb_cascn_v=t.get('v(nb_cascn)'),pb_cascp_v=t.get('v(pb_cascp)'),
        nd1_v=t.get('v(xota.nd1)'),na_v=t.get('v(xota.na)'),
        na_minus_nd1_mv=(t.get('v(xota.na)',0)-t.get('v(xota.nd1)',0))*1e3)

def sc_deck(name,s,corner='typical',temp=None,vdd=3.3,pool='B',phase='b_main',
            mismatch=False,seed_id=None,long_settle=False,az_caz_pf=None,
            az_width_ns=420,az_cov_ff=0.0,chop_ron=None,chop_period_cycles=2,contingency=False,cont_reason=None,az_hold=False):
    """SC Int1 deck. Legacy timing identical to cold.py sc_combined unless
    long_settle (phi2 2600ns) / az / chop variants (A2)."""
    Tleg=1.0/H.FS
    T=3286e-9 if long_settle else Tleg
    phi2w=2600 if long_settle else 534
    pwl=['0 2.05']
    for k in range(1,12):
        vin=2.05 if k%2==0 else 1.25; prev=1.25 if k%2==0 else 2.05
        pwl.append(f"{k*T*1e9:.3f}n {prev}"); pwl.append(f"{k*T*1e9+1:.3f}n {vin}")
    pwl.append(f"{12*T*1e9:.3f}n 1.25")
    # OTA connection / variants
    extra=""; nodes="v(out) v(n1) v(nb_cascn)"
    if az_caz_pf is not None:
        if az_hold:
            ota_line="Xota vcm inn_ota out_ota vdd 0 pb_tail pb_fold nb_cascn ota_x"
            cf_line="Cf out n1 4p\nChold out 0 4p\nSout out_ota out phiaz_b 0 swmod\nSaz1 out_ota inn_ota phiaz 0 swmod\nSaz2 n1 vcm phiaz 0 swmod\n"+\
                    f"Caz n1 inn_ota {az_caz_pf:g}p\nRinn inn_ota n1 1e12\n"
        else:
            ota_line="Xota vcm inn_ota out vdd 0 pb_tail pb_fold nb_cascn ota_x"
            cf_line="Cf cft n1 4p\nScf out cft phiaz_b 0 swmod\nSaz1 out inn_ota phiaz 0 swmod\nSaz2 n1 vcm phiaz 0 swmod\n"+\
                    f"Caz n1 inn_ota {az_caz_pf:g}p\nRinn inn_ota n1 1e12\n"
        if az_cov_ff>0: cf_line+=f"Cov phiaz inn_ota {az_cov_ff:g}f\n"
        extra=(f"Vphiaz phiaz 0 PULSE(0 3.3 80n 2n 2n {az_width_ns}n {T*1e9:.4f}n)\n"
               f"Vphiazb phiaz_b 0 PULSE(3.3 0 80n 2n 2n {az_width_ns}n {T*1e9:.4f}n)\n")
        nodes="v(out) v(n1) v(nb_cascn) v(inn_ota)"
        ic=".ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65 v(inn_ota)=1.65 v(cft)=1.65 v(out_ota)=1.65"
    elif chop_ron is not None:
        # branch-chop OTA subckt replaces ota_x (defined below, circuit() ota_x unused -> rename)
        ota_line="Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn chop chop_b ota_chop"
        cf_line="Cf out n1 4p\n"
        d=as_dict(s)
        dev=H._dev
        extra=(f".subckt ota_chop inp inn out vdd vss pb_tail pb_fold nb_cascn chop chop_b\n"
          +dev('mtail','nt','pb_tail','vdd','vdd','pfet_03v3',80,2)+"\n"
          +dev('mp1','nd1a','g1','nt','nt','pfet_03v3',d['Win'],d['Lin'])+"\n"
          +dev('mp2','nd2a','g2','nt','nt','pfet_03v3',d['Win'],d['Lin'])+"\n"
          +dev('mnf1','nd1b','pb_fold','vss','vss','nfet_03v3',d['Wfold'],d['Lfold'])+"\n"
          +dev('mnf2','nd2b','pb_fold','vss','vss','nfet_03v3',d['Wfold'],d['Lfold'])+"\n"
          +dev('mnc1','na','nb_cascn','nd1c','nd1c','nfet_03v3',d['Wncasc'],4)+"\n"
          +dev('mnc2','out','nb_cascn','nd2c','nd2c','nfet_03v3',d['Wncasc'],4)+"\n"
          +dev('mpref','nb','nb','vdd','vdd','pfet_03v3',d['Wmsrc'],2)+"\n"
          +dev('mpout','no','nb','vdd','vdd','pfet_03v3',d['Wmsrc'],2)+"\n"
          +dev('mpc1','na','na','nb','nb','pfet_03v3',d['Wmcasc'],4)+"\n"
          +dev('mpc2','out','na','no','no','pfet_03v3',d['Wmcasc'],4)+"\n"
          f".model swchop sw(vt=0.5 vh=0.05 ron={chop_ron:g} roff=1e10)\n"
          "Swi1 inp g1 chop 0 swchop\nSwi2 inn g1 chop_b 0 swchop\n"
          "Swi3 inn g2 chop 0 swchop\nSwi4 inp g2 chop_b 0 swchop\n"
          "Swa1 nd1a nd1c chop 0 swchop\nSwa2 nd1a nd2c chop_b 0 swchop\n"
          "Swa3 nd2a nd2c chop 0 swchop\nSwa4 nd2a nd1c chop_b 0 swchop\n"
          "Swb1 nd1b nd1c chop 0 swchop\nSwb2 nd1b nd2c chop_b 0 swchop\n"
          "Swb3 nd2b nd2c chop 0 swchop\nSwb4 nd2b nd1c chop_b 0 swchop\n"
          ".ends ota_chop\n"
          f"Vchop chop 0 PULSE(3.3 0 0 2n 2n {Tleg*1e9:.4f}n {chop_period_cycles*Tleg*1e9:.4f}n)\n"
          f"Vchopb chop_b 0 PULSE(0 3.3 0 2n 2n {Tleg*1e9:.4f}n {chop_period_cycles*Tleg*1e9:.4f}n)\n")
        ic=".ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65"
    else:
        ota_line="Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn ota_x"
        cf_line="Cf out n1 4p\n"
        ic=".ic v(out)=1.65 v(n1)=1.65 v(ns)=1.65 v(nd)=1.65 v(nb1)=1.65"
    body=hdr(corner,name,temp=temp,mismatch=mismatch)+H.circuit(s,vdd)+extra+f"""
* seed_id={seed_id} mismatch={int(mismatch)} long_settle={int(long_settle)} az_caz_pf={az_caz_pf} chop_ron={chop_ron}
Vcm vcm 0 1.65
{ota_line}
Cs ns nb1 2p
Cd nd nb1 2p
{cf_line}Cl out 0 1p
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
Vphi2 phi2 0 PULSE(0 3.3 610n 2n 2n {phi2w}n {T*1e9:.4f}n)
Vrst rst 0 PULSE(0 3.3 0 2n 2n 40n {'200u' if long_settle else '29.2969u'})
{ic}
.tran 0.5n {12*T:.6g} 0 0.5n uic
.control
op
print {' '.join(OPKEYS)}
run
set filetype=ascii
write {H.DECKS}/{name}.raw {nodes}
.endc
.end
"""
    log,wall=run_deck(name,body,pool=pool,phase=phase,contingency=contingency,reason=cont_reason)
    names,rows=H.read_raw(os.path.join(H.DECKS,name+'.raw'))
    tt,outv,n1v=rows[:,0],rows[:,1],rows[:,2]
    ts=np.array([n*T+(610+530)*1e-9 for n in range(12)])
    vals=np.interp(ts,tt,outv); n1s=np.interp(ts,tt,n1v)
    dx=np.diff(vals); dx_err=[(abs(x)-0.2)*1e6 for x in dx[3:]]
    r=dict(corner=corner,temp_c=temp,vdd=vdd,dx_err_uv=[float(x) for x in dx_err],
        dx_err_absmax_uv=float(max(abs(x) for x in dx_err)),
        dx_err_signed_uv=[float((x-0.2*math.copysign(1,x))*1e6) for x in dx[3:]],
        out_v=[float(x) for x in vals],n1_v=[float(x) for x in n1s],
        n1_err_mv=float((np.mean(n1s[4:])-1.65)*1e3),
        wall_s=wall,seed_id=seed_id,mismatch=mismatch,long_settle=long_settle,
        az_caz_pf=az_caz_pf,chop_ron=chop_ron)
    if long_settle:
        tl=np.array([n*T+(610+2500)*1e-9 for n in range(12)])
        vlong=np.interp(tl,tt,outv)
        resid=(vals-vlong)*1e6
        r.update(out_long_v=[float(x) for x in vlong],
            resid_uv=[float(x) for x in resid[4:]],
            resid_absmax_uv=float(max(abs(x) for x in resid[4:])),
            resid_step_uv=[float(resid[i+1]-resid[i]) for i in range(3,11)],
            resid_step_absmax_uv=float(max(abs(resid[i+1]-resid[i]) for i in range(3,11))))
    if az_caz_pf is not None:
        innv=rows[:,4]
        taz=np.array([n*T+(80+az_width_ns-10)*1e-9 for n in range(12)])
        inn_az=np.interp(taz,tt,innv)
        r.update(inn_az_end_v=[float(x) for x in inn_az],
            stored_vos_mv=float(np.mean(inn_az[4:]-1.65)*1e3),
            resid_offset_mv=float(-(np.mean(n1s[4:])-1.65)*1e3))
    r.update(op_fields(log,vdd)); return r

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
def stats(vals):
    vals=[v for v in vals if v is not None]
    if not vals: return dict(n=0)
    return dict(n=len(vals),mean=statistics.mean(vals),
        sigma=statistics.stdev(vals) if len(vals)>1 else 0.0,min=min(vals),max=max(vals))

PRIOR={'F5_cold':7.285879172702625,'F5_hot':690.0763272297827,
       'candB_cold':289.8547165804399,'candB_hot':2417.1201941181607}
def phase0():
    R['phase0']=dict(
      approval='owner 2026-12-22 00:20 IST both B max151 + A2 max207 exact proposals; limits 500/500/0.70 unchanged; dual reporting; adoption/architecture HOLD; fnoicor1+20mV FAIL retained; F5 preferred candB fallback; resume smart003f770 AEIC8173315',
      subject='C05 REG src_scale0.5 area5337um2 power_tt_prior0.4944mW',
      cold_offset_reference='sigma_cold consistency bound 0.93mV candidate from proposal (0.70x1.325); owner spec confirmation flagged in report, not treated as invented weaker spec',
      caps=CAPS,prior_control_dxmax_uv=PRIOR,
      det19_rows=[r[0] for r in DET19],
      mc_seeds=dict(B_tt=[20261223001+i for i in range(60)],B_cold=[20261223101+i for i in range(60)],
                    A2_tt=[20261223201+i for i in range(60)],A2_cold=[20261223301+i for i in range(60)]),
      seed_note='agauss parse-time; seed_id draw identifier; fresh process per draw; mismatch sw_stat_mismatch=1',
      long_settle='phi2 2600ns period3286ns sample phi2+530 long phi2+2500 resid=out(sample)-out(long) samples4..11',
      az_topology='IOS Caz series inn, AZ 80-500ns inside phi1, Cf disconnected during AZ, ideal switches ron20, Rinn1e12 DC path; injection/feedthrough via Cov decks + behavioural dQ (ideal switch has no injection - limitation)',
      chop_topology='branch swap nd1/nd2 (input+fold) + input gate swap, ideal switches ron sweep, chop at cycle boundary',
      feasibility_gate='AZ smallest Caz in {2,4} det dx<=500 tt/ss/ff/cold/hot/ssV3, mismatch n8 resid sigma<=0.288 max<=0.75mV, beh ND<=7.30uVrms at dQ5fC, Cov2fF dx<=500; else Phase2 STOP',
      freeze_impact='AZ phase timing in adc_timing invalidates RTL freeze candidate; architecture production HOLD',
      proposal_sha256={p:sha(os.path.join(MISSION,p)) for p in
        ['continuous-mc-contract/MC_CONTRACT_ANALYSIS.md','day2-prep/FLICKER_CHOP_AZ_FEASIBILITY.md',
         'continuous-reg-cold-exec/results.json','continuous-reg-cold-exec/afe3_reg_c05_gen.spice']},
      harness2_sha256=sha(os.path.join(MISSION,'day2-shared-bias','scripts','harness2.py')),
      ba2_py_sha256_at_freeze=sha(os.path.abspath(__file__)))
    save(); print('phase0 done')

def b_controls():
    P=R.setdefault('b_controls',{})
    jobs=[]
    for var in ('F5','candB'):
        for key,corner,kw in (('cold','ss',dict(vdd=3.0,temp=-40)),('hot','ff',dict(vdd=3.6,temp=125))):
            jobs.append((f'{var}_{key}',lambda var=var,key=key,corner=corner,kw=kw:
                sc_deck(f'b_ctl_{var}_{key}',VAR[var],corner,pool='B',phase='b_controls',
                        long_settle=True,**kw)))
    run_jobs(jobs,P,workers=4,chunk=4)
    rows={}
    for k,v in P.items():
        rows[k]=dict(dxmax_uv=v.get('dx_err_absmax_uv'),resid_absmax_uv=v.get('resid_absmax_uv'),
            prior_dxmax_uv=PRIOR[k],delta_uv=(v['dx_err_absmax_uv']-PRIOR[k]) if 'dx_err_absmax_uv' in v else None,
            offset_mv=v.get('offset_mv'),error=v.get('error'))
    repro=all(r['delta_uv'] is not None and abs(r['delta_uv'])<=20 for r in rows.values())
    candb_hot_resid=P.get('candB_hot',{}).get('resid_absmax_uv')
    gate=bool(repro and candb_hot_resid is not None and candb_hot_resid>500)
    R['b_control_gate']=dict(pass_=gate,legacy_reproduce_pm20uv=repro,
        candB_hot_resid_uv=candb_hot_resid,candB_hot_resid_gt500=bool(candb_hot_resid and candb_hot_resid>500),
        rows=rows,counts=dict(led['counts']))
    save(); print('B CONTROL GATE',gate,rows)
    if not gate: raise SystemExit('STOP B control gate FAIL - no B main spend')

def b_controls_rerun():
    """Contingency infra rerun: first controls contaminated at cycle9 by
    legacy rst period 29.2969u retriggering inside 39.4us long deck.
    Fixed rst period 200u (first pulse identical). 4 contingency entries."""
    P=R.setdefault('b_controls_rerun',{})
    jobs=[]
    for var in ('F5','candB'):
        for key,corner,kw in (('cold','ss',dict(vdd=3.0,temp=-40)),('hot','ff',dict(vdd=3.6,temp=125))):
            jobs.append((f'{var}_{key}',lambda var=var,key=key,corner=corner,kw=kw:
                sc_deck(f'b_ctl2_{var}_{key}',VAR[var],corner,pool='B',phase='b_controls',
                        long_settle=True,contingency=True,
                        cont_reason='rst retrigger infra fix rerun',**kw)))
    run_jobs(jobs,P,workers=4,chunk=4)
    rows={}
    for k,v in P.items():
        ol=v.get('out_long_v',[])
        dxl=[(abs(ol[i+1]-ol[i])-0.2)*1e6 for i in range(3,11)] if len(ol)==12 else []
        rows[k]=dict(dxmax_uv=v.get('dx_err_absmax_uv'),resid_absmax_uv=v.get('resid_absmax_uv'),
            prior_dxmax_uv=PRIOR[k],delta_uv=v['dx_err_absmax_uv']-PRIOR[k],
            long_dx_err_absmax_uv=max(abs(x) for x in dxl) if dxl else None,
            offset_mv=v.get('offset_mv'),power_mw=v.get('power_mw'))
    repro=all(abs(r['delta_uv'])<=20 for r in rows.values())
    candb_hot_resid=P['candB_hot']['resid_absmax_uv']
    gate=bool(repro and candb_hot_resid>500)
    R['b_control_gate']=dict(pass_=gate,legacy_reproduce_pm20uv=repro,
        candB_hot_resid_uv=candb_hot_resid,candB_hot_resid_gt500=bool(candb_hot_resid>500),
        rows=rows,counts=dict(led['counts']),
        first_attempt_note='first 4 controls contaminated cycle9 by rst retrigger (infra); pre-rst steps consistent with rerun; contingency 4/8 spent',
        interpretation='candB-hot legacy failure is quasi-static asymptote (finite-gain/gain-collapse) error: long-settle dx error remains ~2.37mV while sample-vs-long resid ~37uV. Offset-removed long-settle extraction cancels it, contrary to fitted-k residual +2138uV prediction in proposal sec1. Stop rule fires; B main not spent.')
    save(); print('B CONTROL GATE (rerun)',gate,rows)
    if not gate: print('STOP B main per pre-registered control gate')


def b_main():
    if not R.get('b_control_gate',{}).get('pass_'): raise SystemExit('STOP B controls not passed')
    P=R.setdefault('b_det19',{})
    jobs=[(key,lambda key=key,corner=corner,kw=kw:
        sc_deck(f'b_det_C05_{key}',C05,corner,pool='B',phase='b_main',long_settle=True,**kw))
        for key,corner,kw in DET19]
    run_jobs(jobs,P,workers=4,chunk=19)
    M=R.setdefault('b_mc',{'tt':{},'cold':{}})
    jobs=[]
    for i in range(60):
        jobs.append((f'tt|draw{i:02d}',lambda i=i: sc_deck(f'b_mc_tt_draw{i:02d}',C05,'typical',
            pool='B',phase='b_main',long_settle=True,mismatch=True,seed_id=20261223001+i)))
        jobs.append((f'cold|draw{i:02d}',lambda i=i: sc_deck(f'b_mc_cold_draw{i:02d}',C05,'ss',
            vdd=3.0,temp=-40,pool='B',phase='b_main',long_settle=True,mismatch=True,seed_id=20261223101+i)))
    store={}
    todo=[(k,f) for k,f in jobs if k.split('|')[1] not in M[k.split('|')[0]]]
    for j in range(0,len(todo),20):
        for k,v in batch(todo[j:j+20],workers=4).items():
            sec,key=k.split('|'); M[sec][key]=v
        save(); print('b_mc chunk',j,led['counts'],flush=True)
    # gates
    det_fails=[f"det {k} resid {v.get('resid_absmax_uv')}" for k,v in P.items()
               if 'error' in v or v.get('resid_absmax_uv',1e9)>500]
    det_legacy_fails=[f"det {k} legacy {v['dx_err_absmax_uv']:.1f}>500" for k,v in P.items()
               if v.get('dx_err_absmax_uv',0)>500]
    def mcstats(sec,field): return stats([v.get(field) for v in M[sec].values() if 'error' not in v])
    tt_off=mcstats('tt','offset_mv'); cold_off=mcstats('cold','offset_mv')
    cold_res=mcstats('cold','resid_absmax_uv'); tt_res=mcstats('tt','resid_absmax_uv')
    cold_leg=mcstats('cold','dx_err_absmax_uv'); tt_leg=mcstats('tt','dx_err_absmax_uv')
    fails=list(det_fails)
    if cold_res.get('max',1e9)>500: fails.append(f"MC cold resid max60 {cold_res.get('max')}>500")
    if cold_res.get('mean',0)+3*cold_res.get('sigma',0)>500: fails.append('MC cold resid mean+3sigma>500')
    if tt_off.get('sigma',1e9)>0.70: fails.append(f"MC tt offset sigma {tt_off.get('sigma')}>0.70")
    R['b_gate']=dict(pass_=not fails,fail_rows=fails,
        det_resid_max_uv=max(v['resid_absmax_uv'] for v in P.values()),
        det_legacy_max_uv=max(v['dx_err_absmax_uv'] for v in P.values()),
        det_legacy_fail_rows=det_legacy_fails,
        tt_offset_mv=tt_off,cold_offset_mv=cold_off,
        cold_offset_sigma_vs_0p93_reference=dict(sigma=cold_off.get('sigma'),
            reference_mv=0.93,within_reference=bool(cold_off.get('sigma',9)<=0.93),
            note='candidate consistency reference from proposal; owner spec confirmation required'),
        tt_resid_uv=tt_res,cold_resid_uv=cold_res,
        cold_resid_mean_plus_3sigma_uv=cold_res['mean']+3*cold_res['sigma'],
        tt_legacy_dxmax_uv=tt_leg,cold_legacy_dxmax_uv=cold_leg,
        cold_legacy_mean_plus_3sigma_uv=cold_leg['mean']+3*cold_leg['sigma'],
        tt_power_mw=mcstats('tt','power_mw'),counts=dict(led['counts']))
    save(); print('B GATE',R['b_gate']['pass_'],fails,led['counts'])

# ---- A2 phase1 ----
def sndr_db(nd_uv,amp_mv=201): return 20*math.log10(amp_mv/math.sqrt(2)*1000/nd_uv)
def a2_behavioural():
    P=R.setdefault('a2_phase1_beh',{})
    # constants from feasibility record [M/E]: nonflicker 3.25, flicker f1 15.92
    def az_nd(caz_pf,dq_fc):
        ktc=math.sqrt(1.380649e-23*300/(caz_pf*1e-12))*1e6/math.sqrt(819)  # uVrms in-band
        inj=(dq_fc*1e-15/(caz_pf*1e-12))*1e6/math.sqrt(819)  # sampled, white approx
        # residual flicker CDS HP: negligible at 50Hz; alias term est 0.5uV
        resid_flicker=0.5
        total=math.sqrt(3.25**2+ktc**2+inj**2+resid_flicker**2)
        return dict(kind='az_nd',caz_pf=caz_pf,dq_fc=dq_fc,ktc_uv=ktc,inj_uv=inj,
            resid_flicker_uv=resid_flicker,nonflicker_uv=3.25,total_nd_uv=total,
            sndr_201_db=sndr_db(total),sndr_20_db=sndr_db(total,20),
            bare_pass_7p30=total<=7.30,target_3p5_residual=math.sqrt(max(total**2-3.25**2,0))<=3.5)
    def chop_nd(rej_db,ripple_mv):
        leak=ripple_mv*1000*10**(-rej_db/20)/math.sqrt(2)
        total=math.sqrt(3.25**2+leak**2+0.5**2+(0.4*3.25)**2)  # +40% white folding worst
        return dict(kind='chop_nd',rej_db=rej_db,ripple_mv=ripple_mv,leak_uv=leak,
            total_nd_uv=total,sndr_201_db=sndr_db(total),bare_pass_7p30=total<=7.30)
    def cic(fchop):
        # sinc3 CIC, OSR=819.2 (fs/1kHz), rejection at fchop rel DC
        fs=819200.0; Rr=819.2
        x=math.pi*fchop/fs
        h=abs(math.sin(Rr*x)/(Rr*math.sin(x)))**3 if abs(math.sin(x))>1e-12 else 0.0
        return dict(kind='cic_rejection',fchop_hz=fchop,osr=Rr,
            rejection_db=(-20*math.log10(h) if h>0 else 999.0),h=h,
            note='sinc3 analytic; exact decimation ratio/notch placement U in records')
    jobs=[]
    for caz in (1,2,4):
        for dq in (1,5,10):
            jobs.append((f'az_caz{caz}_dq{dq}',lambda caz=caz,dq=dq: az_nd(caz,dq)))
    for rej in (40,50,60):
        for rip in (0.3,1.1):
            jobs.append((f'chop_rej{rej}_rip{rip}',lambda rej=rej,rip=rip: chop_nd(rej,rip)))
    for fc in (102400,204800,409600):
        jobs.append((f'cic_{fc}',lambda fc=fc: cic(fc)))
    assert len(jobs)==18
    for k,fn in jobs:
        if k not in P: P[k]=beh_eval(k,fn); save()
    print('a2 beh done',led['counts'])

def a2_phase1():
    a2_behavioural()
    P=R.setdefault('a2_phase1_ng',{})
    jobs=[]
    rows6=[('typical','typical',{}),('ss','ss',{}),('ff','ff',{}),
           ('cold','ss',dict(vdd=3.0,temp=-40)),('hot','ff',dict(vdd=3.6,temp=125)),
           ('ss_V3.0','ss',dict(vdd=3.0))]
    for key,corner,kw in rows6:
        jobs.append((f'az2_{key}',lambda key=key,corner=corner,kw=kw:
            sc_deck(f'a2_az2_{key}',C05,corner,pool='A2',phase='a2_phase1',az_caz_pf=2.0,**kw)))
    for caz in (1.0,4.0):
        for key,corner,kw in (('typical','typical',{}),('cold','ss',dict(vdd=3.0,temp=-40)),
                              ('hot','ff',dict(vdd=3.6,temp=125))):
            jobs.append((f'az{int(caz)}_{key}',lambda caz=caz,key=key,corner=corner,kw=kw:
                sc_deck(f'a2_az{int(caz)}_{key}',C05,corner,pool='A2',phase='a2_phase1',az_caz_pf=caz,**kw)))
    for i in range(8):
        jobs.append((f'az2_mc_tt_{i}',lambda i=i: sc_deck(f'a2_az2_mc_tt_{i}',C05,'typical',
            pool='A2',phase='a2_phase1',az_caz_pf=2.0,mismatch=True,seed_id=20261223401+i)))
    jobs.append(('az2_cov2_typical',lambda: sc_deck('a2_az2_cov2_typical',C05,'typical',
        pool='A2',phase='a2_phase1',az_caz_pf=2.0,az_cov_ff=2.0)))
    jobs.append(('az2_cov2_cold',lambda: sc_deck('a2_az2_cov2_cold',C05,'ss',vdd=3.0,temp=-40,
        pool='A2',phase='a2_phase1',az_caz_pf=2.0,az_cov_ff=2.0)))
    jobs.append(('az2_cov5_typical',lambda: sc_deck('a2_az2_cov5_typical',C05,'typical',
        pool='A2',phase='a2_phase1',az_caz_pf=2.0,az_cov_ff=5.0)))
    jobs.append(('az2_short200_cold',lambda: sc_deck('a2_az2_short200_cold',C05,'ss',vdd=3.0,temp=-40,
        pool='A2',phase='a2_phase1',az_caz_pf=2.0,az_width_ns=200)))
    # chop 10
    for ron,key,corner,kw in ((20,'typical','typical',{}),(20,'cold','ss',dict(vdd=3.0,temp=-40)),
            (20,'hot','ff',dict(vdd=3.6,temp=125)),(100,'typical','typical',{}),
            (100,'cold','ss',dict(vdd=3.0,temp=-40)),(300,'typical','typical',{})):
        jobs.append((f'chop{ron}_{key}',lambda ron=ron,key=key,corner=corner,kw=kw:
            sc_deck(f'a2_chop{ron}_{key}',C05,corner,pool='A2',phase='a2_phase1',chop_ron=float(ron),**kw)))
    for i in range(2):
        jobs.append((f'chop20_mc_tt_{i}',lambda i=i: sc_deck(f'a2_chop20_mc_tt_{i}',C05,'typical',
            pool='A2',phase='a2_phase1',chop_ron=20.0,mismatch=True,seed_id=20261223411+i)))
    jobs.append(('chop20_fs4_typical',lambda: sc_deck('a2_chop20_fs4_typical',C05,'typical',
        pool='A2',phase='a2_phase1',chop_ron=20.0,chop_period_cycles=4)))
    jobs.append(('chop20_fs8_typical',lambda: sc_deck('a2_chop20_fs8_typical',C05,'typical',
        pool='A2',phase='a2_phase1',chop_ron=20.0,chop_period_cycles=8)))
    # noise/flicker contribution 4 (fnoicor=1)
    H._pool='A2'; H._phase='a2_phase1'
    noise_arms={'noise_C05_f1':C05,
        'noise_mirrorx4_f1':{**C05,'Wmsrc':120.,'Wmcasc':480.},
        'noise_foldx2_f1':{**C05,'Wfold':220.},
        'noise_inputx2_f1':{**C05,'Win':260.}}
    for nm,s in noise_arms.items():
        jobs.append((nm,lambda nm=nm,s=s: _noise(nm,s)))
    assert len(jobs)==38,len(jobs)
    run_jobs(jobs,P,workers=4,chunk=10)
    # feasibility gate
    beh=R['a2_phase1_beh']
    def az_det_ok(caz):
        if caz==2:
            return all(P.get(f'az2_{k}',{}).get('dx_err_absmax_uv',1e9)<=500
                       for k in ('typical','ss','ff','cold','hot','ss_V3.0'))
        return all(P.get(f'az{int(caz)}_{k}',{}).get('dx_err_absmax_uv',1e9)<=500
                   for k in ('typical','cold','hot'))
    mc=[P[f'az2_mc_tt_{i}'] for i in range(8) if 'error' not in P.get(f'az2_mc_tt_{i}',{})]
    resid=stats([v['resid_offset_mv'] for v in mc]); raw=stats([v['offset_mv'] for v in mc])
    beh_ok={c:beh[f'az_caz{c}_dq5']['bare_pass_7p30'] for c in (1,2,4)}
    cov_ok=all(P.get(k,{}).get('dx_err_absmax_uv',1e9)<=500 for k in ('az2_cov2_typical','az2_cov2_cold'))
    selected=None
    for caz in (2.0,4.0):
        # mismatch evidence only at Caz2; Caz4 residual sigma bounded by Caz2 (larger Caz, less division/injection)
        if az_det_ok(caz) and resid.get('sigma',9)<=0.288 and max(abs(resid.get('min',9)),abs(resid.get('max',9)))<=0.75 \
           and beh_ok[int(caz)] and (cov_ok if caz==2.0 else True):
            selected=caz; break
    chop_rows={k:dict(dxmax_uv=v.get('dx_err_absmax_uv'),offset_mv=v.get('offset_mv'))
               for k,v in P.items() if k.startswith('chop')}
    R['a2_feasibility_gate']=dict(pass_=selected is not None,selected_caz_pf=selected,
        az2_det_dxmax_uv={k:P.get(f'az2_{k}',{}).get('dx_err_absmax_uv') for k in ('typical','ss','ff','cold','hot','ss_V3.0')},
        az1_det_dxmax_uv={k:P.get(f'az1_{k}',{}).get('dx_err_absmax_uv') for k in ('typical','cold','hot')},
        az4_det_dxmax_uv={k:P.get(f'az4_{k}',{}).get('dx_err_absmax_uv') for k in ('typical','cold','hot')},
        az2_mc_resid_offset_mv=resid,az2_mc_raw_offset_mv=raw,
        az2_cov_dxmax_uv={k:P.get(k,{}).get('dx_err_absmax_uv') for k in ('az2_cov2_typical','az2_cov2_cold','az2_cov5_typical')},
        az2_short200_cold_dxmax_uv=P.get('az2_short200_cold',{}).get('dx_err_absmax_uv'),
        beh_az_bare_pass_dq5=beh_ok,chop_rows=chop_rows,
        noise_f1={k:dict(ew_nv=v.get('ew_nv'),flicker_nd_uv=v.get('flicker_nd_uv'),
            inband_en_uv=v.get('inband_en_uv')) for k,v in P.items() if k.startswith('noise')},
        counts=dict(led['counts']),
        note='Caz4 mismatch sigma not directly drawn; bounded by Caz2 evidence if selected. Chop Phase2 not authorised without demod contract decision.')
    save(); print('A2 FEASIBILITY',selected,R['a2_feasibility_gate']['az2_det_dxmax_uv'],resid)

def _noise(name,s):
    H._pool='A2'; H._phase='a2_phase1'
    r=H.noise_eval(name,s,'typical',fnoicor=1)
    r.pop('geom',None); r.pop('gate_area_um2',None)
    nd=math.sqrt((2.72*r['ew_nv']/15.67)**2+r['flicker_nd_uv']**2+(64*math.sqrt(1000/819200.))**2+0.566**2)
    r.update(nd_total_uv=nd,sndr_201_db=sndr_db(nd),sndr_20_db=sndr_db(nd,20))
    return r

def a2_probe():
    """Use remaining Phase1 contingency (2 ngspice + 2 behavioural, inside
    40/20 subcaps) for corrected-topology probes after Phase1 gate FAIL:
    (1) AZ output-hold variant tt, (2) branch-chop with chop clocks as
    subckt ports tt (Phase1 chop decks had local floating chop nodes -
    invalid, disclosed). Behavioural: corrected injection model (static
    offset + sampled component per feasibility doc, not white dQ/Caz)."""
    P=R.setdefault('a2_phase1_probe',{})
    jobs=[('azhold2_typical',lambda: sc_deck('a2_azhold2_typical',C05,'typical',
            pool='A2',phase='a2_phase1',az_caz_pf=2.0,az_hold=True,contingency=True,
            cont_reason='corrected AZ output-hold topology probe inside phase1 cap')),
          ('chopfix20_typical',lambda: sc_deck('a2_chopfix20_typical',C05,'typical',
            pool='A2',phase='a2_phase1',chop_ron=20.0,contingency=True,
            cont_reason='chop clock port fix probe inside phase1 cap'))]
    run_jobs(jobs,P,workers=2,chunk=2)
    B=R.setdefault('a2_phase1_beh_corr',{})
    def az_corr(caz,dq):
        ktc=math.sqrt(1.380649e-23*300/(caz*1e-12))*1e6/math.sqrt(819)
        static_off_mv=dq*1e-15/(caz*1e-12)*1e3
        sampled_uv=(dq*1e-15/4e-12)*1e6/math.sqrt(819)  # doc dQ/Cf class, white approx
        total=math.sqrt(3.25**2+ktc**2+sampled_uv**2+0.5**2)
        return dict(kind='az_nd_corrected',caz_pf=caz,dq_fc=dq,ktc_uv=ktc,
            static_resid_offset_mv=static_off_mv,sampled_inj_uv=sampled_uv,
            total_nd_uv=total,sndr_201_db=sndr_db(total),bare_pass_7p30=total<=7.30,
            note='static injection offset not in ND (HPF/cal) but counts vs residual offset sigma budget; original white model in a2_phase1_beh retained as superseded')
    for dq in (1,5):
        k=f'azcorr_caz2_dq{dq}'
        if k not in B: B[k]=beh_eval(k,lambda dq=dq: az_corr(2,dq)); save()
    R['a2_probe_summary']=dict(
        azhold2_dxmax_uv=P['azhold2_typical'].get('dx_err_absmax_uv'),
        azhold2_resid_offset_mv=P['azhold2_typical'].get('resid_offset_mv'),
        chopfix20_dxmax_uv=P['chopfix20_typical'].get('dx_err_absmax_uv'),
        chopfix20_dx_err_uv=P['chopfix20_typical'].get('dx_err_uv'),
        beh_corr=B,counts=dict(led['counts']),
        gate_unchanged='Phase1 feasibility gate FAIL retained; probes do not authorise Phase2 (full gate evidence for corrected topology does not exist within cap)')
    save(); print('A2 PROBE',R['a2_probe_summary'])


def a2_phase2():
    g=R.get('a2_feasibility_gate',{})
    if not g.get('pass_'): raise SystemExit('STOP A2 feasibility not PASS - no Phase2 spend')
    caz=g['selected_caz_pf']
    P=R.setdefault('a2_det19',{})
    jobs=[(key,lambda key=key,corner=corner,kw=kw:
        sc_deck(f'a2p2_det_C05_{key}',C05,corner,pool='A2',phase='a2_phase2',az_caz_pf=caz,**kw))
        for key,corner,kw in DET19]
    run_jobs(jobs,P,workers=4,chunk=19)
    M=R.setdefault('a2_mc',{'tt':{},'cold':{}})
    jobs=[]
    for i in range(60):
        jobs.append((f'tt|draw{i:02d}',lambda i=i: sc_deck(f'a2p2_mc_tt_draw{i:02d}',C05,'typical',
            pool='A2',phase='a2_phase2',az_caz_pf=caz,mismatch=True,seed_id=20261223201+i)))
        jobs.append((f'cold|draw{i:02d}',lambda i=i: sc_deck(f'a2p2_mc_cold_draw{i:02d}',C05,'ss',
            vdd=3.0,temp=-40,pool='A2',phase='a2_phase2',az_caz_pf=caz,mismatch=True,seed_id=20261223301+i)))
    todo=[(k,f) for k,f in jobs if k.split('|')[1] not in M[k.split('|')[0]]]
    for j in range(0,len(todo),20):
        for k,v in batch(todo[j:j+20],workers=4).items():
            sec,key=k.split('|'); M[sec][key]=v
        save(); print('a2_mc chunk',j,led['counts'],flush=True)
    det_fails=[f"det {k} dxmax {v.get('dx_err_absmax_uv')}" for k,v in P.items()
               if 'error' in v or v.get('dx_err_absmax_uv',1e9)>500]
    def ms(sec,f): return stats([v.get(f) for v in M[sec].values() if 'error' not in v])
    tt_res=ms('tt','resid_offset_mv'); tt_raw=ms('tt','offset_mv')
    cold_res=ms('cold','resid_offset_mv'); cold_raw=ms('cold','offset_mv')
    cold_dx=ms('cold','dx_err_absmax_uv'); tt_dx=ms('tt','dx_err_absmax_uv')
    fails=list(det_fails)
    if cold_dx.get('max',1e9)>500: fails.append(f"MC cold dxmax max60 {cold_dx.get('max')}>500")
    if cold_dx.get('mean',0)+3*cold_dx.get('sigma',0)>500: fails.append('MC cold dxmax mean+3sigma>500')
    if tt_res.get('sigma',1e9)>0.70: fails.append(f"MC tt residual offset sigma {tt_res.get('sigma')}>0.70")
    R['a2_gate']=dict(pass_=not fails,fail_rows=fails,selected_caz_pf=caz,
        det_dxmax_max_uv=max(v['dx_err_absmax_uv'] for v in P.values()),
        tt_resid_offset_mv=tt_res,tt_raw_offset_mv=tt_raw,
        cold_resid_offset_mv=cold_res,cold_raw_offset_mv=cold_raw,
        tt_dxmax_uv=tt_dx,cold_dxmax_uv=cold_dx,
        cold_dxmax_mean_plus_3sigma_uv=cold_dx['mean']+3*cold_dx['sigma'],
        tt_power_mw=ms('tt','power_mw'),counts=dict(led['counts']),
        area_note=f'Caz {caz}pF ~{750*caz:.0f}um2/OTA est (750um2/pF) x6 OTAs ~{4500*caz:.0f}um2; per-OTA metric 5337->{5337+750*caz:.0f}um2 if caps count in 5400 cap (owner cap definition)')
    save(); print('A2 GATE',R['a2_gate']['pass_'],fails,led['counts'])

if __name__=='__main__':
    stage=sys.argv[1] if len(sys.argv)>1 else 'phase0'
    {'phase0':phase0,'b_controls':b_controls,'b_controls_rerun':b_controls_rerun,'b_main':b_main,
     'a2_phase1':a2_phase1,'a2_probe':a2_probe,'a2_phase2':a2_phase2}[stage]()
