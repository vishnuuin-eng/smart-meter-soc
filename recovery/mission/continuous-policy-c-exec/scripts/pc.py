#!/usr/bin/env python3
"""Owner-approved 2026-12-22 01:03 IST flicker policy C: cap 50 ngspice
noise decks + 8 behavioural, wall 3h, contingency 6 INSIDE cap
(infra/extraction rerun only), unspent expires. Proposal exact:
continuous-offline7-chop-policy/{REPORT.md,proposal.json}. Policy A
interim design point; adoption/freeze/RTL HOLD; fnoicor=1 (~78.8dB)
and 20mV FAIL retained dual-reported until evidence. Evidence only:
cannot close f1 SNDR or convert fnoicor to yield.

FREEZE (before first deck):
- Template reuse: continuous-branch-chop-exec p0 noise decks / bc.py
  verbatim circuit+extraction (C05 OTA Win130/1.8 Wfold110/7.9
  Wmsrc30/2 Wmcasc120/4 Wncasc40/4 tail80/2; REG bias src_scale0.5
  Wmbncs120; follower Vin DC1.65 AC1, Cl1p, noise dec20 10..100meg
  summary1; in-band 25-500Hz PSD integral log-interp dense2000;
  flicker_ND=2*inband_en; ew median 0.8-2MHz; groups by device token).
  Prior deck/script hashes recorded in results.json:freeze.
- C0: foundry query pack document only, NOT sent (no contact approval).
- C1 18: base C05 f0/f1 x lib{typical,ss,ff} x temp{-40,27,125}C,
  Vdd=3.3 all (proposal varies corner/temp only). Ratio=f1_ND/f0_ND
  per (corner,temp); spread=100*(max-min)/mean of 9 ratios.
  STOP before C2 if spread>10% or tt/27 headline ND deviates >2%
  from prior [M] f0 4.803 / f1 16.206 uV (identical template).
- C2 16: const-W/L area x4 groups {input 260/3.6, fold 220/15.8,
  mirror_src 60/4, mirror_casc 240/8} x f0/f1 x {tt,cold}.
  tt=typical/27C/3.3V; cold=ss/-40C/3.3V DEFINED to match C1 base
  denominator exactly (mission 'cold'=ss/3.0V/-40 would need 2 extra
  base decks outside the 16; Vdd held 3.3 so PSD ratio is clean).
  NOTE prior p0_mirror_src_x4 used 60/2 (area x2, W/L x2) NOT const
  W/L area x4; proposal-exact 60/4 used here, deviation documented.
  share2=(1-PSD_x4/PSD_base_C1)/0.75 per group/condition.
  STOP before C3 if any group share2 range across 4 conditions
  >10pt OR |share2-share1_base|>10pt any condition.
- C3 10: isolated diode-biased (gate via 10Meg to drain, Vin AC via
  10uF, ideal Id source; DUT onoise vector / gain, gain=onoise/
  inoise spectrum) nfet_03v3 fold geom 110/7.9 Id60u and pfet_03v3
  input geom 130/1.8 Id48u (representative branch currents [E]);
  area{x1,x4 const W/L} x bias{0.5x,1x} f1 (8) + f0 ref x1/1x (2),
  typical/27C. Report inband en, area/bias/f1-f0 ratios; no gate.
- C4 8 behavioural [S]: k{1,1.25,1.52,1.75,2,2.5,3,3.37},
  NDtot=sqrt((k*NDf0_tt27_meas)^2+3.25^2) [3.25 nonflicker E],
  SNDR 201mVpk + 20mV dual. Each k = 1 eval.
- Ledger: every ngspice invocation=1/50 incl failures; behavioural
  eval=1/8; contingency<=6 inside cap infra/extraction only.
  Independent verify.py recomputes from raw, 0 decks.
"""
import json, math, os, sys, time, hashlib, subprocess
import numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
MISSION=os.path.dirname(ROOT); DECKS=os.path.join(ROOT,'decks'); LOGS=os.path.join(ROOT,'logs')
os.makedirs(DECKS,exist_ok=True); os.makedirs(LOGS,exist_ok=True)
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
NGSPICE=os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
LEDGER=os.path.join(ROOT,'ledger.json'); RESULTS=os.path.join(ROOT,'results.json')
CAP_NG=50; CAP_BEH=8; CAP_CONT=6; WALL_S=3*3600
led=json.load(open(LEDGER)) if os.path.exists(LEDGER) else {
 'caps':{'ngspice':CAP_NG,'behavioural':CAP_BEH,'contingency_ng_inside':CAP_CONT,'wall_h':3},
 'counts':{'ngspice':0,'behavioural':0,'contingency_ng':0},'entries':[],
 'counting_rule':'every ngspice invocation=1/50 incl failures/repeats; behavioural eval=1/8; contingency<=6 inside cap infra/extraction rerun only; unspent expires, no carry-over',
 'approval':'owner 2026-12-22 01:03 IST flicker policy C cap50 ngspice+8 behavioural, policy A interim, adoption HOLD, f1+20mV FAIL retained'}
R=json.load(open(RESULTS)) if os.path.exists(RESULTS) else {}
def save():
    json.dump(led,open(LEDGER,'w'),indent=1); json.dump(R,open(RESULTS,'w'),indent=1)
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(65536),b''): h.update(b)
    return h.hexdigest()
def wall_check():
    t0=R.get('freeze',{}).get('t_start')
    if t0 and time.time()-t0>WALL_S: raise SystemExit('STOP wall cap 3h')
def run_deck(name,body,phase,timeout=600,contingency=False,reason=None):
    wall_check()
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
    entry['status']='done'; entry['rc']=rc; entry['wall_s']=round(time.time()-t0,3)
    entry['deck_sha256']=sha(p)
    json.dump(led,open(LEDGER,'w'),indent=1)
    if rc!=0: print(f"  !! {name} rc={rc}",flush=True)
    return log
def beh_eval(name,fn):
    wall_check()
    if led['counts']['behavioural']>=CAP_BEH: raise SystemExit(f"STOP behavioural cap before {name}")
    led['counts']['behavioural']+=1
    led['entries'].append({'n':led['counts']['behavioural'],'name':name,'phase':'C4',
        'kind':'behavioural','contingency':False,'status':'done','t_start':time.time()})
    json.dump(led,open(LEDGER,'w'),indent=1)
    print(f"[beh {led['counts']['behavioural']}/{CAP_BEH}] {name}",flush=True)
    return fn()

# ---- circuit template verbatim from bc.py (see freeze hashes) ----
def dev(name,d,g,s,b,typ,W,L):
    m=int(round(W/10.0)); assert abs(m*10-W)<1e-9 and m>=1,(name,W)
    return f"X{name} {d} {g} {s} {b} {typ} w=10u l={L:g}u m={m} par={m}"
def bias_subckt():
    # C05_BIAS REG: Wfold110 Lfold7.9 src_scale0.5 Wmbncs120
    return "\n".join([".subckt bias_x vdd vss pb_tail pb_fold nb_cascn pb_cascp",
       "Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1",
       "Xmbnr pb_fold pb_fold vss vss nfet_03v3 w=11u l=7.9u m=2 par=2",
       "Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w=5u l=2u m=1 par=1",
       "Xmbncs nb_cascn nb_cascn nx nx nfet_03v3 w=10u l=4u m=12 par=12",
       "Xmbnref nx nx vss vss nfet_03v3 w=11u l=7.9u m=2 par=2",
       "Xmbpref px px vdd vdd pfet_03v3 w=10u l=2u m=3 par=3",
       "Xmbpcs pb_cascp pb_cascp px px pfet_03v3 w=10u l=4u m=12 par=12",
       "Xsrcp pb_cascp pb_fold vss vss nfet_03v3 w=11u l=7.9u m=2 par=2",
       ".ends bias_x"])+"\n"
def ota_core(g):
    return "\n".join([".subckt ota_x inp inn out vdd vss pb_tail pb_fold nb_cascn",
     dev('mtail','nt','pb_tail','vdd','vdd','pfet_03v3',80,2),
     dev('mp1','nd1','inp','nt','nt','pfet_03v3',g['Win'],g['Lin']),
     dev('mp2','nd2','inn','nt','nt','pfet_03v3',g['Win'],g['Lin']),
     dev('mnf1','nd1','pb_fold','vss','vss','nfet_03v3',g['Wfold'],g['Lfold']),
     dev('mnf2','nd2','pb_fold','vss','vss','nfet_03v3',g['Wfold'],g['Lfold']),
     dev('mnc1','na','nb_cascn','nd1','nd1','nfet_03v3',40,4),
     dev('mnc2','out','nb_cascn','nd2','nd2','nfet_03v3',40,4),
     dev('mpref','nb','nb','vdd','vdd','pfet_03v3',g['Wmsrc'],g['Lmsrc']),
     dev('mpout','no','nb','vdd','vdd','pfet_03v3',g['Wmsrc'],g['Lmsrc']),
     dev('mpc1','na','na','nb','nb','pfet_03v3',g['Wmcasc'],g['Lmcasc']),
     dev('mpc2','out','na','no','no','pfet_03v3',g['Wmcasc'],g['Lmcasc']),
     ".ends ota_x"])+"\n"
BASE=dict(Win=130.,Lin=1.8,Wfold=110.,Lfold=7.9,Wmsrc=30.,Lmsrc=2.,Wmcasc=120.,Lmcasc=4.)
X4={'input':dict(BASE,Win=260.,Lin=3.6),'fold':dict(BASE,Wfold=220.,Lfold=15.8),
    'mirror_src':dict(BASE,Wmsrc=60.,Lmsrc=4.),'mirror_casc':dict(BASE,Wmcasc=240.,Lmcasc=8.)}
def hdr(corner,title,fnoicor,temp):
    return (f"{title}\n.include {PDK}/design.ngspice\n.param fnoicor={fnoicor}\n"
            f".lib {PDK}/sm141064.ngspice {corner}\n.options temp={temp}\n")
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
def noise_extract(name,log):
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
    i50=int(np.argmin(abs(f-50))); grp50={}
    for n in names:
        if n.startswith('onoise.') and n.endswith('.m0'):
            g=group_of(n); grp50[g]=grp50.get(g,0.0)+float(rows[i50,idx[n]]**2)
    tot50=float(inn[i50]**2)
    shares50={g:v/tot50 for g,v in sorted(grp50.items())}
    t=prints(log,['i(vdd)','v(out)','v(nb_cascn)','onoise_total','inoise_total'])
    return dict(ew_nv=ew*1e9,inband_en_uv=inband_en*1e6,flicker_nd_uv=2*inband_en*1e6,
        en_50hz_nv=float(inn[i50]*1e9),psd_inband=psd_tot,group_psd=grp,
        group_share=shares,group_share_50hz=shares50,
        device_psd_sum_ratio=(sum(dev_psd.values())/psd_tot if psd_tot>0 else None),
        n_device_vectors=len(dev_psd),
        mirror_share=(shares.get('mirror_src',0)+shares.get('mirror_casc',0)),
        idd_ua=-t.get('i(vdd)',0)*1e6,vout_v=t.get('v(out)'),nb_cascn_v=t.get('v(nb_cascn)'))
def ota_noise_deck(name,phase,corner,temp,fnoicor,geom):
    body=hdr(corner,name,fnoicor,temp)+bias_subckt()+ota_core(geom)+f"""Vdd vdd 0 3.3
Ipb pb_tail 0 12u
Inb 0 pb_fold 12u
Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x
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
    log=run_deck(name,body,phase)
    r=noise_extract(name,log)
    r.update(corner=corner,temp_c=temp,vdd=3.3,fnoicor=fnoicor,geom=geom)
    return r

def freeze():
    if 'freeze' in R: print('freeze exists'); return
    prior=[os.path.join(MISSION,'continuous-branch-chop-exec','decks',f'p0_{x}.spice')
           for x in ('base_f0','base_f1','input_x4_f1','fold_x4_f1','mirror_src_x4_f1','mirror_casc_x4_f1')]
    prior+=[os.path.join(MISSION,'continuous-branch-chop-exec','scripts','bc.py'),
            os.path.join(MISSION,'flicker','FLICKER_FNOICOR1_REPORT.md'),
            os.path.join(MISSION,'continuous-offline7-chop-policy','REPORT.md'),
            os.path.join(MISSION,'continuous-offline7-chop-policy','proposal.json'),
            os.path.join(PDK,'design.ngspice'),os.path.join(PDK,'sm141064.ngspice')]
    R['freeze']=dict(t_start=time.time(),approval=led['approval'],
        prior_template_sha256={os.path.relpath(p,MISSION):sha(p) for p in prior},
        script_sha256=sha(os.path.abspath(__file__)),
        note='definitions in pc.py docstring FREEZE; C2 cold=ss/-40/3.3V base-matched; mirror_src x4=60/4 const-W/L (prior 60/2 documented deviation)')
    save(); print('FREEZE',json.dumps(R['freeze'],indent=1))

def c1():
    assert 'freeze' in R
    P=R.setdefault('c1',{})
    for corner in ('typical','ss','ff'):
        for temp in (-40,27,125):
            for fno in (0,1):
                key=f'{corner}_t{temp}_f{fno}'
                if key in P: continue
                P[key]=ota_noise_deck(f'c1_{key}','C1',corner,temp,fno,BASE); save()
                print(key,'ND',round(P[key]['flicker_nd_uv'],3),'ew',round(P[key]['ew_nv'],2),flush=True)
    ratios={}
    for corner in ('typical','ss','ff'):
        for temp in (-40,27,125):
            ratios[f'{corner}_t{temp}']=P[f'{corner}_t{temp}_f1']['flicker_nd_uv']/P[f'{corner}_t{temp}_f0']['flicker_nd_uv']
    vals=list(ratios.values()); mean=sum(vals)/len(vals)
    spread=100*(max(vals)-min(vals))/mean
    head={'f0_dev_pct':100*(P['typical_t27_f0']['flicker_nd_uv']/4.803-1),
          'f1_dev_pct':100*(P['typical_t27_f1']['flicker_nd_uv']/16.206-1)}
    stop=bool(spread>10 or abs(head['f0_dev_pct'])>2 or abs(head['f1_dev_pct'])>2)
    R['c1_summary']=dict(ratios=ratios,ratio_mean=mean,ratio_min=min(vals),ratio_max=max(vals),
        spread_pct=spread,max_over_min=max(vals)/min(vals),headline_dev=head,stop=stop,
        counts=dict(led['counts']))
    save(); print('C1_SUMMARY',json.dumps(R['c1_summary'],indent=1))

def c2():
    assert 'freeze' in R and not R['c1_summary']['stop'], 'C1 stop gate'
    P=R.setdefault('c2',{})
    conds={'tt':('typical',27),'cold':('ss',-40)}
    for grp,geom in X4.items():
        for cond,(corner,temp) in conds.items():
            for fno in (0,1):
                key=f'{grp}_{cond}_f{fno}'
                if key in P: continue
                P[key]=ota_noise_deck(f'c2_{key}','C2',corner,temp,fno,geom); save()
                print(key,'ND',round(P[key]['flicker_nd_uv'],3),flush=True)
    basekey={'tt':('typical_t27'),'cold':('ss_t-40')}
    summ={}
    for grp in X4:
        rows={}
        for cond in conds:
            for fno in (0,1):
                base=R['c1'][f'{basekey[cond]}_f{fno}']; x=P[f'{grp}_{cond}_f{fno}']
                ratio=x['psd_inband']/base['psd_inband']
                rows[f'{cond}_f{fno}']=dict(psd_ratio=ratio,share2=(1-ratio)/0.75,
                    share1_base=base['group_share'].get(grp,0.0),
                    nd_uv=x['flicker_nd_uv'],base_nd_uv=base['flicker_nd_uv'])
        s2=[v['share2'] for v in rows.values()]
        summ[grp]=dict(rows=rows,share2_range_pt=100*(max(s2)-min(s2)),
            max_abs_share2_minus_share1_pt=max(100*abs(v['share2']-v['share1_base']) for v in rows.values()))
    stop=bool(any(v['share2_range_pt']>10 or v['max_abs_share2_minus_share1_pt']>10 for v in summ.values()))
    R['c2_summary']=dict(groups=summ,stop=stop,counts=dict(led['counts']))
    save(); print('C2_SUMMARY',json.dumps(R['c2_summary'],indent=1))

def iso_deck(name,typ,W,L,Id_uA,fnoicor):
    # diode-biased isolated device; DUT onoise vector / gain
    if typ=='nfet_03v3':
        dut=dev('m1','d','g','0','0',typ,W,L)
        bias=f"Vdd vdd 0 3.3\nIbias vdd d {Id_uA:g}u\n"
    else:
        dut=dev('m1','d','g','vdd','vdd',typ,W,L)
        bias=f"Vdd vdd 0 3.3\nIbias d 0 {Id_uA:g}u\n"
    body=hdr('typical',name,fnoicor,27)+bias+f"""{dut}
Rbias g d 10meg
Vin vin 0 DC 0 AC 1
Cac vin g 10u
.control
op
print i(vdd) v(d) v(g)
noise v(d) Vin dec 20 10 100meg 1
print onoise_total inoise_total
setplot noise1
set filetype=ascii
write {DECKS}/{name}_noise.raw all
.endc
.end
"""
    log=run_deck(name,body,'C3')
    names,rows=read_raw(os.path.join(DECKS,name+'_noise.raw'))
    f=rows[:,0]; idx={n:i for i,n in enumerate(names)}
    inn=rows[:,idx['inoise_spectrum']]; ono=rows[:,idx['onoise_spectrum']]
    gain=np.maximum(ono,1e-30)/np.maximum(inn,1e-30)
    dut_names=[n for n in names if n.startswith('onoise.') and n.endswith('.m0')]
    # DUT is xm1; rbias vector separate
    dut_vec=[n for n in dut_names if 'xm1' in n.lower()]
    assert len(dut_vec)==1,(name,dut_names)
    en_dut=rows[:,idx[dut_vec[0]]]/gain
    psd=inband_psd(f,en_dut); psd_tot=inband_psd(f,inn)
    t=prints(log,['v(d)','v(g)','onoise_total','inoise_total'])
    i50=int(np.argmin(abs(f-50)))
    return dict(typ=typ,W=W,L=L,Id_uA=Id_uA,fnoicor=fnoicor,
        inband_en_uv=math.sqrt(psd)*1e6,inband_en_total_uv=math.sqrt(psd_tot)*1e6,
        en_50hz_nv=float(en_dut[i50]*1e9),ew_nv=float(np.median(en_dut[(f>=8e5)&(f<=2e6)]))*1e9,
        gain_50hz=float(gain[i50]),vd_v=t.get('v(d)'),vg_v=t.get('v(g)'),dut_vector=dut_vec[0])

def c3():
    assert 'freeze' in R and not R['c2_summary']['stop'], 'C2 stop gate'
    P=R.setdefault('c3',{})
    specs={'n':('nfet_03v3',110.,7.9,60.),'p':('pfet_03v3',130.,1.8,48.)}
    for tag,(typ,W,L,Id) in specs.items():
        for area,(w,l) in {'x1':(W,L),'x4':(2*W,2*L)}.items():
            for bf in (0.5,1.0):
                key=f'{tag}_{area}_b{bf}_f1'
                if key not in P:
                    P[key]=iso_deck(f'c3_{key}',typ,w,l,Id*bf,1); save()
                    print(key,'en_uV',round(P[key]['inband_en_uv'],3),flush=True)
        key=f'{tag}_x1_b1.0_f0'
        if key not in P:
            P[key]=iso_deck(f'c3_{key}',typ,W,L,Id,0); save()
            print(key,'en_uV',round(P[key]['inband_en_uv'],3),flush=True)
    summ={}
    for tag in specs:
        e=lambda k:P[k]['inband_en_uv']
        summ[tag]=dict(
          area_x4_over_x1_b1=e(f'{tag}_x4_b1.0_f1')/e(f'{tag}_x1_b1.0_f1'),
          area_x4_over_x1_b05=e(f'{tag}_x4_b0.5_f1')/e(f'{tag}_x1_b0.5_f1'),
          bias05_over_1_x1=e(f'{tag}_x1_b0.5_f1')/e(f'{tag}_x1_b1.0_f1'),
          bias05_over_1_x4=e(f'{tag}_x4_b0.5_f1')/e(f'{tag}_x4_b1.0_f1'),
          f1_over_f0_x1_b1=e(f'{tag}_x1_b1.0_f1')/e(f'{tag}_x1_b1.0_f0'))
    R['c3_summary']=dict(ratios=summ,counts=dict(led['counts']),
        expectation='area x4 const W/L same Id: en ratio 0.5 if PSD~1/(WL); f1/f0 sqrt(NOIA ratio)=3.30 n / 3.54 p if pure flicker')
    save(); print('C3_SUMMARY',json.dumps(R['c3_summary'],indent=1))

def c4():
    ndf0=R['c1']['typical_t27_f0']['flicker_nd_uv']
    P=R.setdefault('c4',{})
    for k in (1.0,1.25,1.52,1.75,2.0,2.5,3.0,3.37):
        key=f'k{k}'
        if key in P: continue
        def fn(k=k):
            nd=math.sqrt((k*ndf0)**2+3.25**2)
            return dict(k=k,label='SYNTHETIC',nd_flicker_uv=k*ndf0,nd_total_uv=nd,
                sndr_201_db=20*math.log10(201/math.sqrt(2)*1000/nd),
                sndr_20_db=20*math.log10(20/math.sqrt(2)*1000/nd),
                pass_85_201=bool(20*math.log10(201/math.sqrt(2)*1000/nd)>=85))
        P[key]=beh_eval(f'c4_{key}',fn); save(); print(key,P[key],flush=True)
    R['c4_summary']=dict(ndf0_tt27_meas_uv=ndf0,nonflicker_uv_E=3.25,
        breakeven_k=math.sqrt(7.99**2-3.25**2)/ndf0,counts=dict(led['counts']))
    save(); print('C4_SUMMARY',json.dumps(R['c4_summary'],indent=1))

if __name__=='__main__':
    stage=sys.argv[1]
    {'freeze':freeze,'c1':c1,'c2':c2,'c3':c3,'c4':c4}[stage]()
