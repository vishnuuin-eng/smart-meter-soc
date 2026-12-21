#!/usr/bin/env python3
"""P1 regulated/replica bias campaign. Owner-approved max 84 evaluations.
Counting rule (conservative): EVERY ngspice invocation = 1 evaluation,
including Phase0/sizing/verify/afe3/MC decks (MC loop deck = 1 invocation,
trials inside disclosed separately). Ledger persisted; hard stop >84.
Variants identical conditions: REG (F5 OTA + replica bias: Rnb->PMOS mirror
source from pb_tail, Rpb->NMOS mirror sink from pb_fold, diode stacks kept),
F5 (Rnb140k/Rpb162k), candB (B geom, Rnb111k). NOT adoption/signoff."""
import json, math, os, sys, time, statistics, subprocess
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
MISSION=os.path.dirname(ROOT)
sys.path.insert(0, os.path.join(MISSION,'day2-shared-bias','scripts'))
import numpy as np
import harness2 as H
from harness2 import GEOM, as_dict, hdr, prints, NGSPICE, PDK, gate_area
H.DECKS=os.path.join(ROOT,'decks'); H.LOGS=os.path.join(ROOT,'logs')
os.makedirs(H.DECKS,exist_ok=True); os.makedirs(H.LOGS,exist_ok=True)
LEDGER=os.path.join(ROOT,'ledger.json'); RESULTS=os.path.join(ROOT,'results.json')
CAP=84
led=json.load(open(LEDGER)) if os.path.exists(LEDGER) else {'cap':CAP,'count':0,'entries':[]}
R=json.load(open(RESULTS)) if os.path.exists(RESULTS) else {}
def save():
    json.dump(led,open(LEDGER,'w'),indent=1); json.dump(R,open(RESULTS,'w'),indent=1)
def run_deck(name,body,timeout=300):
    if led['count']>=CAP: raise SystemExit(f"BUDGET CAP {CAP} reached before {name}")
    led['count']+=1; led['entries'].append(name); save()
    print(f"[{led['count']}/{CAP}] {name}",flush=True)
    p=os.path.join(H.DECKS,name+'.spice'); open(p,'w').write(body)
    t0=time.time()
    r=subprocess.run([NGSPICE,'-b',p],cwd=H.DECKS,capture_output=True,text=True,timeout=timeout)
    log=r.stdout+r.stderr; open(os.path.join(H.LOGS,name+'.log'),'w').write(log)
    if r.returncode!=0: print(f"  !! rc={r.returncode}",flush=True)
    return log,time.time()-t0
H.run_deck=run_deck  # sc/noise/ac evals in harness2 call global run_deck

# ---- bias variants via monkeypatched bias_subckt ----
def bias_subckt(s,name='bias_x'):
    d=as_dict(s); Wf,Lf=d['Wfold'],d['Lfold']; Wr=Wf/5.0
    fw=d.get('Wref_finger',Wr/2); fm=int(round(Wr/fw))
    ref=lambda nm,d_,g,ss,b:(f"X{nm} {d_} {g} {ss} {b} nfet_03v3 w={fw:g}u l={Lf:g}u m={fm} par={fm}")
    mode=d.get('bias_mode','R'); scale=d.get('src_scale',1.0)
    L=[f".subckt {name} vdd vss pb_tail pb_fold nb_cascn pb_cascp",
       "Xmbpr pb_tail pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1",
       ref('mbnr','pb_fold','pb_fold','vss','vss')]
    if mode=='R':
        L.append(f"Rnb nb_cascn vdd {d['Rnb_k']:g}k")
    elif mode=='REG':  # proper replica v2: mirror source + diode cascode(bulk=src)+diode fold
        L.append(f"Xsrcn nb_cascn pb_tail vdd vdd pfet_03v3 w={10*scale:g}u l=2u m=1 par=1")
    elif mode=='REGC': # cascoded source, cascode gate=pb_cascp
        L.append(f"Xsrcn nsrc pb_tail vdd vdd pfet_03v3 w={10*scale:g}u l=2u m=1 par=1")
        L.append("Xcascn nb_cascn pb_cascp nsrc vdd pfet_03v3 w=10u l=4u m=4 par=4")
    elif mode=='IDEALNB':
        L.append(f"Vnb nb_cascn vss {d['nb_ideal']:g}")
    if mode=='REG':
        L.append(H._dev('mbncs','nb_cascn','nb_cascn','nx','nx','nfet_03v3',d['Wmbncs'],4))
        L.append(ref('mbnref','nx','nx','vss','vss'))
        # pb replica of F5 mirror stack: src 30/2 diode + casc 120/4 diode(bulk=src)
        L.append("Xmbpref px px vdd vdd pfet_03v3 w=10u l=2u m=3 par=3")
        L.append("Xmbpcs pb_cascp pb_cascp px px pfet_03v3 w=10u l=4u m=12 par=12")
    else:
        L.append(H._dev('mbncs','nb_cascn','nb_cascn','nx','vss','nfet_03v3',d['Wmbncs'],4))
        L.append(ref('mbnref','nx','pb_fold','vss','vss'))
        L.append("Xmbpref px pb_tail vdd vdd pfet_03v3 w=10u l=2u m=1 par=1")
        L.append("Xmbpcs pb_cascp pb_cascp px vdd pfet_03v3 w=10u l=4u m=4 par=4")
    if mode=='R' or mode=='IDEALNB':
        L.append(f"Rpb pb_cascp vss {d.get('Rpb_k',162.):g}k")
    elif mode=='REG':  # NMOS sink mirrored from pb_fold diode (22/7.9 for F5), pb=na replica
        L.append(f"Xsrcp pb_cascp pb_fold vss vss nfet_03v3 w={fw*scale:g}u l={Lf:g}u m={fm} par={fm}")
    elif mode=='REGC':
        L.append(f"Xsrcp nsink pb_fold vss vss nfet_03v3 w={fw*scale:g}u l={Lf:g}u m={fm} par={fm}")
        L.append("Xcascp pb_cascp nb_cascn nsink vss nfet_03v3 w=10u l=4u m=4 par=4")
    L.append(".ends "+name)
    return "\n".join(L)+"\n"
H.bias_subckt=bias_subckt

C=as_dict(GEOM['C']); B={**as_dict(GEOM['B']),'Wref_finger':10.}
F5={**C,'Wmsrc':30.,'Wmcasc':120.,'Rnb_k':140.}
VAR={'REG':{**F5,'bias_mode':'REG'},'REGC':{**F5,'bias_mode':'REGC'},
     'F5':F5,'candB':B}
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
def op_eval(name,s,corner='typical',temp=None,vdd=3.3):
    body=hdr(corner,name,temp=temp)+H.circuit(s,vdd)+"""
Vin inp 0 DC 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
.control
op
print i(vdd) v(out) v(pb_fold) v(pb_tail) v(nb_cascn) v(pb_cascp) v(xota.nt) v(xota.nd1) v(xota.nd2) v(xota.na) v(xota.nb) v(xota.no)
show all
.endc
.end
"""
    log,wall=run_deck(name,body)
    keys=['i(vdd)','v(out)','v(pb_fold)','v(pb_tail)','v(nb_cascn)','v(pb_cascp)','v(xota.nt)','v(xota.nd1)','v(xota.nd2)','v(xota.na)','v(xota.nb)','v(xota.no)']
    t=prints(log,keys); devs=parse_show_cols(log); margins={}
    for dn,d in devs.items():
        if 'vds' in d and 'vdsat' in d:
            margins[dn]=dict(id_ua=d.get('id',0)*1e6,vds=d['vds'],vdsat=d['vdsat'],
                sat_margin_mv=(abs(d['vds'])-abs(d['vdsat']))*1e3)
    ota={k:v for k,v in margins.items() if 'xota' in k}
    worst=min(ota.items(),key=lambda kv:kv[1]['sat_margin_mv']) if ota else (None,{})
    return dict(corner=corner,temp_c=temp,vdd=vdd,idd_ua=-t.get('i(vdd)',0)*1e6,
        power_mw=-t.get('i(vdd)',0)*vdd*1e3,vout_v=t.get('v(out)'),
        offset_mv=(t.get('v(out)',1.65)-1.65)*1e3,pb_fold_v=t.get('v(pb_fold)'),
        pb_tail_v=t.get('v(pb_tail)'),nb_cascn_v=t.get('v(nb_cascn)'),pb_cascp_v=t.get('v(pb_cascp)'),
        nd1_v=t.get('v(xota.nd1)'),na_v=t.get('v(xota.na)'),
        na_minus_nd1_mv=(t.get('v(xota.na)',0)-t.get('v(xota.nd1)',0))*1e3,
        worst_device=worst[0],worst_sat_margin_mv=worst[1].get('sat_margin_mv'),
        devices=margins,wall_s=wall)
def sc(name,s,corner='typical',**kw):
    res,_=H.sc_eval(name,s,corner,**kw); return res
def sndr_analytic(nv):
    nd_w=2.72*nv['ew_nv']/15.67
    nd=math.sqrt(nd_w**2+nv['flicker_nd_uv']**2+(64*math.sqrt(1000/819200.))**2+0.566**2)
    return dict(nd_total_uv=nd,sndr_201_db=20*math.log10(201/math.sqrt(2)*1000/nd),
                sndr_20_db=20*math.log10(20/math.sqrt(2)*1000/nd))

stage=sys.argv[1] if len(sys.argv)>1 else 'phase01'
if stage=='phase01':
    # Phase0: ideal-nb window, SC ff+V3.6 (binding) x4 + ss+T-40 x2 =6
    R.setdefault('phase0_ideal_nb',{})
    for nb in (1.40,1.55,1.70,1.85):
        s={**F5,'bias_mode':'IDEALNB','nb_ideal':nb}
        r=sc(f'p0_sc_ffV36_nb{nb:g}',s,'ff',vdd=3.6)
        R['phase0_ideal_nb'][f'ff_V3.6_nb{nb:g}']=r; save()
        print(nb,r['dx_err_absmax_uv'])
    for nb in (1.40,1.85):
        s={**F5,'bias_mode':'IDEALNB','nb_ideal':nb}
        r=sc(f'p0_sc_ssTm40_nb{nb:g}',s,'ss',temp=-40)
        R['phase0_ideal_nb'][f'ss_T-40_nb{nb:g}']=r; save()
        print('ss-40',nb,r['dx_err_absmax_uv'])
    # Phase1 sizing: REG vs REGC OP tt; winner corners ss/ff (REG assumed, both if close handled manually)
    R.setdefault('sizing_op',{})
    for v in ('REG','REGC'):
        r=op_eval(f'size_op_{v}_typical',VAR[v]); R['sizing_op'][v+'_typical']=r; save()
        print(v,'nb',r['nb_cascn_v'],'pb',r['pb_cascp_v'],'idd',r['idd_ua'],'margin',r['worst_sat_margin_mv'],r['worst_device'])
    for v,corner in (('REG','ss'),('REG','ff')):
        r=op_eval(f'size_op_{v}_{corner}',VAR[v],corner); R['sizing_op'][v+'_'+corner]=r; save()
        print(v,corner,'nb',r['nb_cascn_v'],'pb',r['pb_cascp_v'],'margin',r['worst_sat_margin_mv'])
if stage=='sizing2':
    R.setdefault('sizing2_op',{})
    for w in (40.,80.):
        s={**VAR['REG'],'Wmbncs':w}
        r=op_eval(f'size2_op_REG_Wcasc{int(w)}_typical',s); R['sizing2_op'][f'W{int(w)}_typical']=r; save()
        print('W',w,'nb',r['nb_cascn_v'],'pb',r['pb_cascp_v'],'idd',r['idd_ua'],'margin',r['worst_sat_margin_mv'],r['worst_device'],'nd1',r['nd1_v'],'na-nd1',r['na_minus_nd1_mv'])
print('ledger',led['count'],'/',CAP)

# ---------------- verify stage ----------------
VAR['REG']={**VAR['REG'],'Wmbncs':60.}
def done(sec,key): return key in R.get(sec,{})
def put(sec,key,val):
    R.setdefault(sec,{})[key]=val; save()
    print(sec,key,flush=True)
def sc_single(name,s,corner='typical',temp=None,vdd=3.3,cs_pf=0.25,cf_pf=1.0,vin_v=2.05):
    body=hdr(corner,name,temp=temp)+H.circuit(s,vdd)+f"""
Vcm vcm 0 1.65
Xota vcm n1 out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cs ns nb1 {cs_pf:g}p
Cd nd nb1 {cs_pf:g}p
Cf out n1 {cf_pf:g}p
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
Vin vin 0 {vin_v}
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
    log,wall=run_deck(name,body)
    names,rows=H.read_raw(os.path.join(H.DECKS,name+'.raw'))
    t,outv=rows[:,0],rows[:,1]
    at=lambda ns: float(np.interp(ns*1e-9,t,outv))
    o530,o2120=at(1220+530),at(1220+2120)
    return dict(corner=corner,vdd=vdd,out_530ns_v=o530,out_long_v=o2120,
        settle_resid_uv=(o530-o2120)*1e6,dx_long_mv=(o2120-1.65)*1e3,wall_s=wall)
def startup(name,s,ramp_s):
    dur=ramp_s*3+20e-6; step=max(ramp_s/200,10e-9)
    body=hdr('typical',name)+bias_subckt(s)+H.ota_subckt(s)+f"""
Vdd vdd 0 PWL(0 0 {ramp_s:g} 3.3 {dur:g} 3.3)
Bpb pb_tail 0 I={{12u*min(max(v(vdd),0)/3.3,1)}}
Bnb 0 pb_fold I={{12u*min(max(v(vdd),0)/3.3,1)}}
Xbg vdd 0 pb_tail pb_fold nb_cascn pb_cascp bias_x
Vin inp 0 DC 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
Cnb nb_cascn 0 2p
Cpb pb_cascp 0 2p
.tran {step:g} {dur:g} 0 {step:g} uic
.ic v(out)=0 v(nb_cascn)=0 v(pb_cascp)=0
.control
run
set filetype=ascii
write {H.DECKS}/{name}.raw v(vdd) v(nb_cascn) v(pb_cascp) v(out) v(pb_tail) v(pb_fold)
.endc
.end
"""
    log,wall=run_deck(name,body)
    names,rows=H.read_raw(os.path.join(H.DECKS,name+'.raw'))
    t=rows[:,0]; nb,pb,out=rows[:,2],rows[:,3],rows[:,4]
    # settle time: last time nb outside final+-50mV
    fin=float(np.mean(nb[-10:])); bad=np.where(np.abs(nb-fin)>0.05)[0]
    return dict(ramp_s=ramp_s,nb_final_v=fin,pb_final_v=float(np.mean(pb[-10:])),
        out_final_v=float(np.mean(out[-10:])),nb_max_v=float(nb.max()),nb_min_v=float(nb.min()),
        pb_max_v=float(pb.max()),settle_to_50mv_s=float(t[bad[-1]]) if len(bad) else 0.0,wall_s=wall)
def psrr(name,s):
    body=hdr('typical',name)+H.circuit(s).replace('Vdd vdd 0 3.3','Vdd vdd 0 DC 3.3 AC 1')+"""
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
write {D}/{N}_ac.raw v(out) v(nb_cascn) v(pb_cascp)
.endc
.end
""".replace('{D}',H.DECKS).replace('{N}',name)
    log,wall=run_deck(name,body)
    # parse complex raw
    txt=open(os.path.join(H.DECKS,name+'_ac.raw')).read()
    toks=[]
    for line in txt.split('Values:',1)[1].strip().splitlines():
        p=line.split()
        if len(p)==2 and p[0].isdigit(): toks.append(p[1])
        elif len(p)==1: toks.append(p[0])
    pts=[];i=0
    while i<len(toks):
        fr=float(toks[i].split(',')[0]);i+=1; vals=[]
        for _ in range(3):
            a,b=toks[i].split(',');i+=1;vals.append(complex(float(a),float(b)))
        pts.append((fr,vals))
    def at(f0,idx):
        fr,v=min(pts,key=lambda r:abs(math.log10(r[0]/f0))); return abs(v[idx])
    return dict(psrr_out_db={str(f):-20*math.log10(at(f,0)) for f in (100,10000,1000000)},
        nb_per_vdd={str(f):at(f,1) for f in (100,10000,1000000)},
        pb_per_vdd={str(f):at(f,2) for f in (100,10000,1000000)},wall_s=wall)
def nbnoise(name,s):
    body=hdr('typical',name,fnoicor=0)+H.circuit(s)+"""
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
write {D}/{N}_nbn.raw all
noise v(pb_cascp) Vin dec 20 10 10meg
print onoise_total
setplot noise2
write {D}/{N}_pbn.raw all
.endc
.end
""".replace('{D}',H.DECKS).replace('{N}',name)
    log,wall=run_deck(name,body)
    out={}
    for tag in ('nbn','pbn'):
        names,rows=H.read_raw(os.path.join(H.DECKS,f'{name}_{tag}.raw'))
        f,ono=rows[:,0],rows[:,1]  # onoise spectral density? verify via total below
        out[tag]=dict(en_nv={str(v):float(ono[np.argmin(abs(f-v))]*1e9) for v in (100,1000,100000)},
            integ_uv_10_10meg=float(np.sqrt(np.trapz(ono**2,f))*1e6))
    out['onoise_totals_uv']=[float(x.split('=')[1])*1e6 for x in log.splitlines() if 'onoise_total =' in x]
    out['wall_s']=wall; return out
def mc(name,s,n=60):
    body=hdr('typical',name,mismatch=True)+H.circuit(s)+f"""
Vin inp 0 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
.control
set i = 0
while i lt {n}
op
print v(out) v(nb_cascn) v(pb_cascp)
set i = i + 1
end
.endc
.end
"""
    log,wall=run_deck(name,body)
    vals={'v(out)':[],'v(nb_cascn)':[],'v(pb_cascp)':[]}
    for line in log.splitlines():
        st=line.strip()
        for k in vals:
            if st.startswith(k+' ='):
                try: vals[k].append(float(st.split('=')[1]))
                except ValueError: pass
    def stats(a,scale=1e3,off=0.0):
        a=[(x-off)*scale for x in a]
        return dict(n=len(a),mean=float(statistics.mean(a)) if a else None,
            sigma=float(statistics.stdev(a)) if len(a)>1 else 0.0,
            min=min(a) if a else None,max=max(a) if a else None)
    return dict(trials_requested=n,offset_mv=stats(vals['v(out)'],1e3,1.65),
        nb_mv=stats(vals['v(nb_cascn)'],1e3),pb_mv=stats(vals['v(pb_cascp)'],1e3),wall_s=wall)

if stage=='verify':
    # noise+OP f0 tt/ss/ff, f1 tt : 12
    for v in ('REG','F5','candB'):
        for corner in ('typical','ss','ff'):
            k=f'{v}_{corner}_f0'
            if not done('noise',k):
                r=H.noise_eval(f'noise_{k}',VAR[v],corner,fnoicor=0); r.update(sndr_analytic(r)); put('noise',k,r)
                print(k,'ND',round(r['flicker_nd_uv'],3),'SNDR201',round(r['sndr_201_db'],2),'nb',r['nb_cascn_v'],'P',round(r['power_mw'],4))
        k=f'{v}_typical_f1'
        if not done('noise',k):
            r=H.noise_eval(f'noise_{k}',VAR[v],'typical',fnoicor=1); r.update(sndr_analytic(r)); put('noise',k,r)
            print(k,'NDf1',round(r['flicker_nd_uv'],3),'SNDR201f1',round(r['sndr_201_db'],2))
    # AC PM tt/ss/ff + ffV3.6 REG/F5 : 11
    for v in ('REG','F5','candB'):
        for corner in ('typical','ss','ff'):
            k=f'{v}_{corner}'
            if not done('ac',k):
                r=H.ac_eval(f'ac_{k}',VAR[v],corner); put('ac',k,r)
                print(k,'gain',round(r['gain_db'],2),'GBW',round(r['gbw_hz']/1e6,2),'PM',round(r['pm_deg'],2))
    for v in ('REG','F5'):
        k=f'{v}_ff_V3.6'
        if not done('ac',k):
            r=H.ac_eval(f'ac_{k}',VAR[v],'ff',vdd=3.6); put('ac',k,r); print(k,'PM',round(r['pm_deg'],2),'gain',round(r['gain_db'],2))
    # SC Int1 tt/ss/ff + ffT125 + ffV3.6 (x3) + REG ssT-40/ssV3.0 : 17
    for v in ('REG','F5','candB'):
        for corner,kw,tag in (('typical',{},'typical'),('ss',{},'ss'),('ff',{},'ff'),
                              ('ff',dict(temp=125),'ff_T125'),('ff',dict(vdd=3.6),'ff_V3.6')):
            k=f'{v}_{tag}'
            if not done('sc',k):
                r=sc(f'sc_{k}',VAR[v],corner,**kw); put('sc',k,r); print(k,'SCuV',round(r['dx_err_absmax_uv'],1))
    for tag,kw in (('ss_T-40',dict(temp=-40)),('ss_V3.0',dict(vdd=3.0))):
        k=f'REG_{tag}'
        if not done('sc',k):
            r=sc(f'sc_{k}',VAR['REG'],'ss',**kw); put('sc',k,r); print(k,'SCuV',round(r['dx_err_absmax_uv'],1))
    # tolerance: resistor +-20% F5, -20% candB, mirror ratio +-10% REG, all SC ff+V3.6 : 5
    tol=[('F5_R112k_m20',{**F5,'Rnb_k':112.}),('F5_R168k_p20',{**F5,'Rnb_k':168.}),
         ('candB_R88p8k_m20',{**B,'Rnb_k':88.8}),
         ('REG_src0p9',{**VAR['REG'],'src_scale':0.9}),('REG_src1p1',{**VAR['REG'],'src_scale':1.1})]
    for k,s in tol:
        if not done('tolerance_sc_ffV36',k):
            r=sc(f'tol_{k}_ffV36',s,'ff',vdd=3.6); put('tolerance_sc_ffV36',k,r); print(k,'SCuV',round(r['dx_err_absmax_uv'],1))
    # startup : 5
    for k,s,ramp in (('REG_1us',VAR['REG'],1e-6),('REG_100us',VAR['REG'],100e-6),('REG_10ms',VAR['REG'],10e-3),
                     ('F5_100us',F5,100e-6),('candB_100us',B,100e-6)):
        if not done('startup',k):
            r=startup(f'start_{k}',s,ramp); put('startup',k,r); print(k,r)
    # PSRR tt x3 ; nb/pb noise REG/F5 : 5
    for v in ('REG','F5','candB'):
        if not done('psrr',v):
            r=psrr(f'psrr_{v}_typical',VAR[v]); put('psrr',v,r); print(v,r['psrr_out_db'],r['nb_per_vdd'])
    for v in ('REG','F5'):
        if not done('bias_noise',v):
            r=nbnoise(f'biasnoise_{v}_typical',VAR[v]); put('bias_noise',v,r); print(v,r)
    # Int2 single-transfer tt x3 + REG ff : 4
    for v,corner in (('REG','typical'),('F5','typical'),('candB','typical'),('REG','ff')):
        k=f'{v}_{corner}'
        if not done('sc_int2_single',k):
            r=sc_single(f'int2_{k}',VAR[v],corner); put('sc_int2_single',k,r); print(k,'resid uV',round(r['settle_resid_uv'],1))
    # mismatch MC loop tt x3 : 3
    for v in ('REG','F5','candB'):
        if not done('mismatch_mc',v):
            r=mc(f'mc_{v}_typical',VAR[v],60); put('mismatch_mc',v,r); print(v,r)
    print('ledger',led['count'],'/',CAP)

def mc2(name,s,n=60):
    body=hdr('typical',name,mismatch=True)+H.circuit(s)+"""
Vin inp 0 1.65
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_x
Cl out 0 1p
.control
"""+"op\nprint v(out) v(nb_cascn) v(pb_cascp)\n"*n+""".endc
.end
"""
    log,wall=run_deck(name,body)
    vals={'v(out)':[],'v(nb_cascn)':[],'v(pb_cascp)':[]}
    for line in log.splitlines():
        st=line.strip()
        for k in vals:
            if st.startswith(k+' ='):
                try: vals[k].append(float(st.split('=')[1]))
                except ValueError: pass
    def stats(a,off=0.0):
        a=[(x-off)*1e3 for x in a]
        return dict(n=len(a),mean_mv=float(statistics.mean(a)) if a else None,
            sigma_mv=float(statistics.stdev(a)) if len(a)>1 else 0.0,
            min_mv=min(a) if a else None,max_mv=max(a) if a else None)
    return dict(trials_requested=n,method='unrolled op x60 in one deck, agauss mismatch',
        offset=stats(vals['v(out)'],1.65),nb=stats(vals['v(nb_cascn)']),pb=stats(vals['v(pb_cascp)']),wall_s=wall)
def afe3(name,variant,corner):
    ADC=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/adc")
    day1=os.path.join(MISSION,'candidate-c-settling')
    if variant=='REG':
        # write REG bias subckt file + afe3 gen (generated, not evaluations)
        open(os.path.join(ROOT,'bias_gen_reg_p1_exp.spice'),'w').write(
            "* P1 replica bias, EXPERIMENTAL NOT ADOPTED. Wmbncs60/4 diode replica, pb=na replica 30/2+120/4.\n"
            +bias_subckt(VAR['REG'],'bias_gen_reg_p1_exp'))
        gen=open(os.path.join(MISSION,'day2-shared-bias','decks','afe3_f5_gen.spice')).read()
        gen=gen.replace('bias_gen_aeic_cfix_f5_exp','bias_gen_reg_p1_exp').replace('sd_channel_f5','sd_channel_reg').replace('afe3_f5','afe3_reg')
        open(os.path.join(ROOT,'afe3_reg_gen.spice'),'w').write(gen)
        inc=f".include {ROOT}/bias_gen_reg_p1_exp.spice\n.include {ROOT}/afe3_reg_gen.spice\n"
        top='afe3_reg'
    else:
        inc=(f".include {day1}/bias_gen_aeic_cfix_f5_exp.spice\n"
             f".include {MISSION}/day2-shared-bias/decks/afe3_f5_gen.spice\n")
        top='afe3_f5'
    nodes=['v(xafe.pb_t1)','v(xafe.pb_t2)','v(xafe.vcm)','v(xafe.vdacp)','v(xafe.vdacn)','v(xafe.vref)']
    for ch in ('v','i','n'):
        for i in (1,2):
            nodes += [f'v(xafe.nbc{ch}{i})',f'v(xafe.pbc{ch}{i})',f'v(xafe.pbf{ch}{i})']
    for ch in ('xchv','xchi','xchn'):
        for i in (1,2):
            o='out1' if i==1 else 'out'
            nodes += [f'v(xafe.{ch}.{o})',f'v(xafe.{ch}.xota{i}.nd1)',f'v(xafe.{ch}.xota{i}.na)',f'v(xafe.{ch}.xota{i}.nt)']
    body=f"""{name}
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {corner}
.lib {PDK}/sm141064.ngspice bjt_typical
.lib {PDK}/sm141064.ngspice res_typical
.include {ADC}/bias_gen_lp.spice
.include {ADC}/bandgap.spice
.include {ADC}/bias_gen.spice
.include {ADC}/ota_fc_v2.spice
.include {ADC}/ota_fc_v3.spice
.include {day1}/ota_fc_v3_aeic_cfix_f5_exp.spice
.include {ADC}/comp_latch.spice
.include {ADC}/clkgen_no.spice
.include {ADC}/sd_mod2.spice
.include {ADC}/afe3.spice
{inc}.model swmod sw(vt=0.5 vh=0.05 ron=20 roff=1e10)
Vdd vdd 0 3.3
Vphi1 phi1 0 0
Vphi2 phi2 0 0
Vclk2 clk2 0 0
Ven en 0 0
Vrst rst 0 3.3
Vdit0 dit0 0 PULSE(0 3.3 0.0u 2n 2n 0.61u 1.220703125u)
Vdit1 dit1 0 PULSE(0 3.3 0.37u 2n 2n 0.61u 1.220703125u)
Vdit2 dit2 0 PULSE(0 3.3 0.74u 2n 2n 0.61u 1.220703125u)
Vdit3 dit3 0 PULSE(0 3.3 1.11u 2n 2n 0.61u 1.220703125u)
Vdit4 dit4 0 PULSE(0 3.3 1.48u 2n 2n 0.61u 1.220703125u)
Vdit5 dit5 0 PULSE(0 3.3 1.85u 2n 2n 0.61u 1.220703125u)
Xafe vinv vini vinn rst phi1 phi2 clk2 en bitv biti bitn vdd 0 dit0 dit1 dit2 dit3 dit4 dit5 {top} params: rdout=11.9k rdinn=3.8k cdvcm=180p cdvdac=90p
Vinv vinv 0 1.85
Vini vini 0 1.45
Vinn vinn 0 1.75
.control
op
print {' '.join(nodes)}
show all
.endc
.end
"""
    log,wall=run_deck(name,body)
    t=prints(log,nodes); devs=parse_show_cols(log)
    otas={}
    for ch in ('xchv','xchi','xchn'):
        for i in (1,2):
            ms={dn:(abs(d['vds'])-abs(d['vdsat']))*1e3 for dn,d in devs.items()
                if f'xafe.{ch}.xota{i}.' in dn and 'vds' in d and 'vdsat' in d}
            if ms:
                w=min(ms.items(),key=lambda kv:kv[1])
                otas[f'{ch}_ota{i}']=dict(worst_sat_margin_mv=w[1],worst_device=w[0],
                    nd1_v=t.get(f'v(xafe.{ch}.xota{i}.nd1)'),na_v=t.get(f'v(xafe.{ch}.xota{i}.na)'))
    return dict(variant=variant,corner=corner,nodes=t,otas=otas,
        worst_margin_all6_mv=min((o['worst_sat_margin_mv'] for o in otas.values()),default=None),wall_s=wall)
if stage=='final':
    if not done('sc','F5_ss_V3.0'):
        r=sc('sc_F5_ss_V3.0',F5,'ss',vdd=3.0); put('sc','F5_ss_V3.0',r); print('F5_ss_V3.0 SCuV',round(r['dx_err_absmax_uv'],1))
    R['mismatch_mc_failed_loop']=R.get('mismatch_mc',{})
    R['mismatch_mc']={}
    r=mc2('mc2_REG_typical',VAR['REG'],60); put('mismatch_mc','REG',r); print('MC REG',r)
    if r['offset']['sigma_mv']>0.01:
        for v in ('F5','candB'):
            r=mc2(f'mc2_{v}_typical',VAR[v],60); put('mismatch_mc',v,r); print('MC',v,r)
    else:
        print('MC agauss does not resample per op; F5/candB MC skipped to save budget')
    for variant,corner in (('REG','typical'),('REG','ss'),('REG','ff'),('F5','typical')):
        k=f'{variant}_{corner}'
        if not done('afe3_op',k):
            r=afe3(f'afe3_{k}',variant,corner); put('afe3_op',k,r)
            print(k,'worst6 margin mV',r['worst_margin_all6_mv'],
                  'nb',[round(r['nodes'].get(f'v(xafe.nbc{c}{i})',0),3) for c in 'vin' for i in (1,2)],
                  'pb_t',r['nodes'].get('v(xafe.pb_t1)'),r['nodes'].get('v(xafe.pb_t2)'))
    print('ledger',led['count'],'/',CAP)
if stage=='probe':
    # recentring probe only (NOT verified matrix): Wmbncs120 lowers nb all corners
    s={**VAR['REG'],'Wmbncs':120.}
    r=op_eval('probe_op_REG_W120_ss',s,'ss'); put('probe_recentring','W120_ss_op',r)
    print('W120 ss nb',r['nb_cascn_v'],'na-nd1',r['na_minus_nd1_mv'],'margin',r['worst_sat_margin_mv'])
    r=sc('probe_sc_REG_W120_ss_V3.0',s,'ss',vdd=3.0); put('probe_recentring','W120_ss_V3.0_sc',r)
    print('W120 ssV3.0 SCuV',round(r['dx_err_absmax_uv'],1))
    r=op_eval('probe_op_REG_typical_T125',VAR['REG'],'typical',temp=125); put('probe_recentring','REG_typical_T125_op',r)
    print('REG T125 nb',r['nb_cascn_v'],'pb',r['pb_cascp_v'],'margin',r['worst_sat_margin_mv'])
    print('ledger',led['count'],'/',CAP)
