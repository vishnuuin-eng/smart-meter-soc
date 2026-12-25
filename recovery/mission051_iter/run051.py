#!/usr/bin/env python3
"""Mission051 fix Mission049 fails. Local only, no push.
Int2 ff offset / LDO PSRR+step / refbuf divider+decap / full-loop SNDR.
ngspice-42 GF180MCU sm141064, -40..105C. Honest labels in CHECKPOINT."""
import json, math, os, re, statistics, subprocess, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__))
M49=os.path.join(os.path.dirname(HERE),"mission049_adc_bias")
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
NG="/home/hatch/workspace/tools/ngspice/bin/ngspice"
T=1.220703125e-6; FS=819200.0
CORN={"tt27":("typical","res_typical",27,3.3),"ss105":("ss","res_ss",105,3.0),
"ssm40":("ss","res_ss",-40,3.0),"ff105":("ff","res_ff",105,3.6),"ffm40":("ff","res_ff",-40,3.6)}
RES={}
def hdr(corn,mm=0):
    lib,res,temp,vdd=CORN[corn]
    return (f"m051 {corn}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mm}\n"
      f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice {res}\n"
      f".options temp={temp}\n.include {M49}/blocks049.spice\n.include {HERE}/blocks051.spice\n")
def run(name,deck):
    open(f"{HERE}/decks/{name}.spice","w").write(deck)
    r=subprocess.run([NG,"-b",f"{HERE}/decks/{name}.spice"],capture_output=True,text=True,timeout=900)
    out=r.stdout+r.stderr
    open(f"{HERE}/logs/{name}.log","w").write(out)
    return out
def wr(name,deck,vecs):
    if os.environ.get("CACHE") and os.path.exists(f"{HERE}/raw/{name}.csv") and not name.startswith("mc_"):
        rows=[]
        for line in open(f"{HERE}/raw/{name}.csv"):
            p=[float(x) for x in line.split()]
            rows.append([p[0]]+[p[2*i+1] for i in range(len(vecs))])
        return rows
    run(name,deck+f".control\nrun\nset filetype=ascii\nwrdata {HERE}/raw/{name}.csv {' '.join(vecs)}\n.endc\n.end\n")
    rows=[]
    for line in open(f"{HERE}/raw/{name}.csv"):
        p=[float(x) for x in line.split()]
        rows.append([p[0]]+[p[2*i+1] for i in range(len(vecs))])
    return rows
def at(rows,t,col=1): return min(rows,key=lambda r:abs(r[0]-t))[col]
def opvals(name,deck,exprs):
    out=run(name,deck+".control\nop\nprint "+" ".join(exprs)+"\n.endc\n.end\n"); vals={}
    for e in exprs:
        m=re.search(re.escape(e)+r"\s*=\s*([-\d.eE+]+)",out)
        vals[e]=float(m.group(1)) if m else None
    return vals
def clocks(vdd):
    return f"""Vphi1 phi1 0 PULSE(0 {vdd} 0 1n 1n 534n {T})
Vphi1b phi1b 0 PULSE({vdd} 0 0 1n 1n 534n {T})
Vphi2 phi2 0 PULSE(0 {vdd} 610.35n 1n 1n 534n {T})
Vphi2b phi2b 0 PULSE({vdd} 0 610.35n 1n 1n 534n {T})
Vrst rst 0 PULSE(0 {vdd} 0 1n 1n 2.44u 100u)
Vrstb rstb 0 PULSE(0 {vdd} 2.44u 1n 1n 97.56u 100u)
Vphi1e phi1e 0 PULSE(0 {vdd} 0 1n 1n 474n {T})
Vphi1eb phi1eb 0 PULSE({vdd} 0 0 1n 1n 474n {T})
Vphi2e phi2e 0 PULSE(0 {vdd} 610.35n 1n 1n 474n {T})
Vphi2eb phi2eb 0 PULSE({vdd} 0 610.35n 1n 1n 474n {T})
"""

# ---------- 1) Int2 offset variants ----------
# variant: (tag, switch, dummy_switch or None, dummy_scope, cs_pF, cf_pF)
INT2_VAR=[
 ("base","tg049",None,None,0.25,1.0),
 ("half","tg_h",None,None,0.25,1.0),
 ("quarter","tg_q",None,None,0.25,1.0),
 ("base_dumNb","tg049","tg_h","nb",0.25,1.0),
 ("half_dumNb","tg_h","tg_q","nb",0.25,1.0),
 ("half_dumAll","tg_h","tg_q","all",0.25,1.0),
 ("cap2x","tg049",None,None,0.5,2.0),
 ("half_cap2x","tg_h",None,None,0.5,2.0),
 ("half_dumNb_cap2x","tg_h","tg_q","nb",0.5,2.0),
 ("cap4x","tg049",None,None,1.0,4.0),
]
def int2_deck(corn,var,vin,mode,mm=0):
    tag,sw,dsw,scope,cs,cf=var; vdd=CORN[corn][3]
    vd="Vdac vdac 0 PULSE(2.05 1.25 0 1n 1n %r %r)\n"%(T,2*T) if mode=="alt" else "Vdac vdac 0 1.65\n"
    dum=""
    if dsw and scope in ("nb","all"):
        dum+=f"Xd5 nb nb phi1eb phi1e vdd 0 {dsw}\nXd6 nb nb phi2eb phi2e vdd 0 {dsw}\n"
    if dsw and scope=="all":
        dum+=f"Xd1 ns ns phi1b phi1 vdd 0 {dsw}\nXd3 nd nd phi1b phi1 vdd 0 {dsw}\n"
        dum+=f"Xd2 ns ns phi2b phi2 vdd 0 {dsw}\nXd4 nd nd phi2b phi2 vdd 0 {dsw}\n"
    return hdr(corn,mm)+f"""Vdd vdd 0 {vdd}
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
Vcm vcm 0 1.65
Vin vin 0 {vin}
{vd}{clocks(vdd)}Xota vcm n out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cs ns nb {cs}p
Cd nd nb {cs}p
Cf out n {cf}p
Cl out 0 1p
Xs1 ns vin phi1 phi1b vdd 0 {sw}
Xs2 ns vcm phi2 phi2b vdd 0 {sw}
Xs3 nd vdac phi1 phi1b vdd 0 {sw}
Xs4 nd vcm phi2 phi2b vdd 0 {sw}
Xs5 nb vcm phi1e phi1eb vdd 0 {sw}
Xs6 nb n phi2e phi2eb vdd 0 {sw}
Xsrst out n rst rstb vdd 0 {sw}
{dum}.tran 2n 14u
"""
def analyze_int(rows):
    settled=[at(rows,k*T+530e-9) for k in range(3,10)]
    phi2end=[at(rows,k*T+1140e-9) for k in range(3,9)]
    steps=[settled[i+1]-settled[i] for i in range(len(settled)-1)]
    dead=[at(rows,k*T+1210e-9) for k in range(3,9)]
    resid=[phi2end[i]-dead[i] for i in range(len(phi2end))]
    return settled,steps,resid
def int2_one(job):
    corn,var,vin,mode=job; tag=var[0]
    name=f"int2_{tag}_{mode}_{corn}"
    rows=wr(name,int2_deck(corn,var,vin,mode),["v(out)","i(vdd)"])
    settled,steps,resid=analyze_int(rows)
    e={"resid_max_uV":max(abs(x) for x in resid)*1e6,
       "idd_mA":-statistics.mean([r[2] for r in rows if r[0]>5e-6])*1e3,
       "out_range":[min(settled),max(settled)]}
    if mode=="alt":
        sp=statistics.mean(steps[0::2]); sm=statistics.mean(steps[1::2])
        e.update({"step_plus_mV":sp*1e3,"step_minus_mV":sm*1e3,
                  "a_coeff":(sp+sm)/(2*(vin-1.65)),"b_coeff":(sp-sm)/0.8})
    else:
        e["drift_mV_per_cycle"]=statistics.mean(steps)*1e3
        e["steps_mV"]=[round(s*1e3,4) for s in steps]
    print(name,e,flush=True); return name,e
def int2():
    jobs=[(corn,var,1.65,"offset") for var in INT2_VAR for corn in ("ff105","ffm40")]
    res={}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for n,e in ex.map(int2_one,jobs): res[n]=e
    RES["int2_screen"]=res
def int2_winner():
    # filled after screen: env WINNER=tag1,tag2 ; PVT offset+coeff
    tags=os.environ.get("WINNER","half_dumNb_cap2x,half_cap2x").split(",")
    jobs=[]
    for var in INT2_VAR:
        if var[0] in tags:
            for corn in CORN:
                jobs.append((corn,var,1.65,"offset")); jobs.append((corn,var,2.10,"alt"))
    res={}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for n,e in ex.map(int2_one,jobs): res[n]=e
    RES["int2_winner_pvt"]=res

# ---------- 2) LDO ----------
# variant dict: ks,cc,rz,cff,cfb,ibuf,cout_nF,esr,passm,bufm,subckt
LDO_VAR=[
 ("base049",      dict(sub="ldo049", ks=0.25,cc=5,rz=1,cout=1,esr=0)),
 ("buf049b",      dict(sub="ldo049b",ks=1.0,cc=2,rz=1,ibuf=100,cout=10,esr=0)),
 ("ff5",          dict(ks=0.5,cc=5,rz=1,cff=5,ibuf=100,cout=1,esr=0)),
 ("ff10",         dict(ks=0.5,cc=5,rz=1,cff=10,ibuf=100,cout=1,esr=0)),
 ("ff20",         dict(ks=0.5,cc=5,rz=1,cff=20,ibuf=100,cout=1,esr=0)),
 ("ff10_c10n",    dict(ks=0.5,cc=5,rz=1,cff=10,ibuf=100,cout=10,esr=0)),
 ("ff10_cc2",     dict(ks=0.5,cc=2,rz=1,cff=10,ibuf=100,cout=1,esr=0)),
 ("ff10_cc10",    dict(ks=0.5,cc=10,rz=2,cff=10,ibuf=100,cout=1,esr=0)),
 ("ff10_esr1",    dict(ks=0.5,cc=5,rz=1,cff=10,ibuf=100,cout=1,esr=1)),
 ("ff10_pass100", dict(ks=0.5,cc=5,rz=1,cff=10,ibuf=100,cout=1,esr=0,passm=100)),
 ("ff10_ks1",     dict(ks=1.0,cc=5,rz=1,cff=10,ibuf=200,cout=1,esr=0,bufm=4)),
 ("ff10_cfb2",    dict(ks=0.5,cc=5,rz=1,cff=10,cfb=2,ibuf=100,cout=1,esr=0)),
 ("cas_ff10",     dict(sub="ldo051c",ks=0.5,cc=5,rz=1,cff=10,ibuf=100,cout=1,esr=0)),
 ("cas_ff20_c10n",dict(sub="ldo051c",ks=0.5,cc=5,rz=1,cff=20,ibuf=100,cout=10,esr=0)),
 ("ff10_c10n_cc2", dict(ks=0.5,cc=2,rz=1,cff=10,ibuf=100,cout=10,esr=0)),
 ("ff7_c10n",     dict(ks=0.5,cc=5,rz=1,cff=7,ibuf=100,cout=10,esr=0)),
 ("ff13_c10n",    dict(ks=0.5,cc=5,rz=1,cff=13,ibuf=100,cout=10,esr=0)),
 ("ff10_c10n_ks1",dict(ks=1.0,cc=5,rz=1,cff=10,ibuf=200,cout=10,esr=0,bufm=4)),
 ("ff10_c10n_ib300",dict(ks=0.5,cc=5,rz=1,cff=10,ibuf=300,cout=10,esr=0,bufm=6)),
 ("ff10_c10n_esr05",dict(ks=0.5,cc=5,rz=1,cff=10,ibuf=100,cout=10,esr=0.5)),
 ("ff10_c10n_cfb2",dict(ks=0.5,cc=5,rz=1,cff=10,cfb=2,ibuf=100,cout=10,esr=0)),
 ("ff10_c10n_cc10",dict(ks=0.5,cc=10,rz=2,cff=10,ibuf=100,cout=10,esr=0)),
 ("cas2_vbc13",   dict(sub="ldo051c",ks=0.5,cc=5,rz=1,cff=10,ibuf=100,cout=10,esr=0,passm=100,casm=100,vbc=1.3)),
 ("cas2_vbc15",   dict(sub="ldo051c",ks=0.5,cc=5,rz=1,cff=10,ibuf=100,cout=10,esr=0,passm=100,casm=100,vbc=1.5)),
 ("ff10_c10n_cc2_cfb2",dict(ks=0.5,cc=2,rz=1,cff=10,cfb=2,ibuf=100,cout=10,esr=0)),
 ("ff10_c10n_cc5_cfb1",dict(ks=0.5,cc=5,rz=1,cff=10,cfb=1,ibuf=100,cout=10,esr=0)),
 ("ff10_c10n_cc3_cfb2",dict(ks=0.5,cc=3,rz=1,cff=10,cfb=2,ibuf=100,cout=10,esr=0)),
 ("ff10_c10n_cc2_cfb1",dict(ks=0.5,cc=2,rz=1,cff=10,cfb=1,ibuf=100,cout=10,esr=0)),
 ("ff10_c10n_cc3_cfb1",dict(ks=0.5,cc=3,rz=1,cff=10,cfb=1,ibuf=100,cout=10,esr=0)),
 ("ff10_c10n_cc4_cfb2",dict(ks=0.5,cc=4,rz=1,cff=10,cfb=2,ibuf=100,cout=10,esr=0)),
 ("ff10_c10n_cc2_cfb2_esr05",dict(ks=0.5,cc=2,rz=1,cff=10,cfb=2,ibuf=100,cout=10,esr=0.5)),
 ("ff10_c10n_cc2_cfb2_rz3",dict(ks=0.5,cc=2,rz=3,cff=10,cfb=2,ibuf=100,cout=10,esr=0)),
]
def ldo_deck(corn,p,kind):
    vdd=CORN[corn][3]; sub=p.get("sub","ldo051")
    params=f"cc={p.get('cc',5)}p rz={p.get('rz',1)}k"
    if sub=="ldo051": params+=f" cff={p.get('cff',10)}p cfb={p.get('cfb',0.01)}p ibuf={p.get('ibuf',100)}u passm={p.get('passm',50)} bufm={p.get('bufm',2)}"
    if sub=="ldo051c": params+=f" cff={p.get('cff',10)}p ibuf={p.get('ibuf',100)}u passm={p.get('passm',50)} bufm={p.get('bufm',2)} casm={p.get('casm',50)}"
    if sub=="ldo049b": params+=f" ibuf={p.get('ibuf',100)}u"
    extra=" vbc" if sub=="ldo051c" else ""
    vbc=f"Vbc vbc 0 {p.get('vbc',1.9)}\n" if sub=="ldo051c" else ""
    esr=p.get("esr",0); cout=p.get("cout",1)
    tail=f"Cout oc 0 {cout}n\nResr out oc {max(esr,0.001)}\n"
    if kind=="psrr":
        src=f"Vdd vdd 0 DC {vdd} AC 1\n"; load="Iload out 0 1m\n"; ana=".ac dec 20 10 100meg\n"
    elif kind=="step":
        src=f"Vdd vdd 0 {vdd}\n"; load="Iload out 0 PULSE(0.1m 5m 5u 100n 100n 20u 50u)\n"; ana=".tran 5n 40u\n"
    elif kind=="stepdn":
        src=f"Vdd vdd 0 {vdd}\n"; load="Iload out 0 PULSE(5m 0.1m 5u 100n 100n 20u 50u)\n"; ana=".tran 5n 40u\n"
    else: # dc, p['iload'] mA, p['vdd'] optional
        src=f"Vdd vdd 0 {p.get('vdd',vdd)}\n"; load=f"Iload out 0 {p.get('iload',1)}m\n"; ana=""
    return hdr(corn)+f"""{src}Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={p.get('ks',0.5)}
Vref vref 0 1.216
{vbc}Xldo vref out vdd 0 pb_tail pb_fold nb_cascn{extra} {sub} {params}
{load}{tail}Dclamp 0 out dmod
.model dmod d(is=1e-14)
{ana}"""
def ldo_one(job):
    corn,tag,p=job; res={}
    rows=wr(f"ldo_{tag}_psrr_{corn}",ldo_deck(corn,p,"psrr"),["vm(out)"])
    def psrr(f):
        r=min(rows,key=lambda x:abs(x[0]-f)); return -20*math.log10(r[1]) if r[1]>0 else None
    res["psrr"]={"100Hz":psrr(100),"10k":psrr(1e4),"100k":psrr(1e5),"819k":psrr(819200),
                 "min_dB":min(-20*math.log10(r[1]) for r in rows if r[1]>0)}
    for kind in ("step","stepdn"):
        rows=wr(f"ldo_{tag}_{kind}_{corn}",ldo_deck(corn,p,kind),["v(out)","i(vdd)"])
        pre=at(rows,4.9e-6); seg=[r for r in rows if 5e-6<=r[0]<25e-6]
        final=statistics.mean([r[1] for r in rows if 20e-6<r[0]<24e-6])
        res[kind]={"pre":pre,"final":final,"min":min(r[1] for r in seg),"max":max(r[1] for r in seg),
          "err_1us_mV":(at(rows,6e-6)-final)*1e3,"err_2us_mV":(at(rows,7e-6)-final)*1e3,
          "err_10us_mV":(at(rows,15e-6)-final)*1e3,
          "idd_pre_uA":-statistics.mean([r[2] for r in rows if r[0]<4.9e-6])*1e6}
    print("ldo",tag,corn,res,flush=True); return f"{tag}_{corn}",res
def ldo():
    jobs=[("ss105",tag,p) for tag,p in LDO_VAR]+[("tt27",tag,p) for tag,p in LDO_VAR[:2]]
    res={}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for n,e in ex.map(ldo_one,jobs): res[n]=e
    RES["ldo_screen"]=res
def ldo_winner():
    tags=os.environ.get("WINNER","ff10,ff10_c10n").split(",")
    res={}
    jobs=[(corn,tag,p) for tag,p in LDO_VAR if tag in tags for corn in CORN]
    with ThreadPoolExecutor(max_workers=6) as ex:
        for n,e in ex.map(ldo_one,jobs): res[n]=e
    # DC load/dropout for winners
    for tag,p in LDO_VAR:
        if tag not in tags: continue
        for corn in CORN:
            for il in (0.1,1,5):
                pp=dict(p,iload=il)
                v=opvals(f"ldo_{tag}_dc_{corn}_{il}m",ldo_deck(corn,pp,"dc"),["v(out)","i(vdd)"])
                res[f"{tag}_dc_{corn}_{il}mA"]={"vout":v["v(out)"],"idd_mA":-v["i(vdd)"]*1e3 if v["i(vdd)"] else None}
        for vdd in (2.6,2.7,2.8,3.0):
            pp=dict(p,iload=5,vdd=vdd)
            v=opvals(f"ldo_{tag}_drop_{vdd}",ldo_deck("tt27",pp,"dc"),["v(out)"])
            res[f"{tag}_dropout_vdd{vdd}"]={"vout":v["v(out)"]}
    RES["ldo_winner_pvt"]=res; print(json.dumps(res,indent=1))

# ---------- 3) Refbuf divider+decap ----------
def refbuf_one(job):
    corn,rth,cdec,pol=job; vdd=CORN[corn][3]
    vk=2.45 if pol=="up" else 0.85
    deck=hdr(corn)+f"""Vdd vdd 0 {vdd}
Rth vsrc out {rth}k
Vsrc vsrc 0 1.65
Cdec out 0 {cdec}p
Ck vk 0 1p
.ic v(vk)={vk} v(out)=1.65
Sk vk out kick 0 swmod
.model swmod sw(vt=1.65 vh=0.1 ron=20 roff=1g)
Vkick kick 0 PULSE(0 {vdd} 1u 1n 1n 5u 20u)
.tran 1n 4u
"""
    name=f"ref_rth{rth}k_c{cdec}_{corn}_{pol}"
    rows=wr(name,deck,["v(out)"])
    seg=[r for r in rows if r[0]>=1e-6]
    # implied Vcm-tap divider current: Rth=Vdd/(4*Idiv)
    e={"peak_err_mV":(max(seg,key=lambda r:abs(r[1]-1.65))[1]-1.65)*1e3,
       "err_381ns_mV":(at(rows,1.381e-6)-1.65)*1e3,
       "err_534ns_mV":(at(rows,1.534e-6)-1.65)*1e3,
       "err_1us_mV":(at(rows,2e-6)-1.65)*1e3,
       "idiv_uA_implied_VcmTap":vdd/(4*rth*1e3)*1e6,
       "decap_area_mm2_E_5fFum2":cdec*1e-12/5e-15/1e6}
    print(name,e,flush=True); return name,e
def refbuf():
    jobs=[("tt27",rth,c,"up") for rth in (47,23.6,11.8,5.7) for c in (10,20,30,60,120)]
    jobs+=[("ss105",rth,c,"up") for rth,c in ((23.6,20),(23.6,60),(11.8,30),(5.7,60),(11.8,20))]
    jobs+=[("tt27",rth,c,"dn") for rth,c in ((23.6,20),(11.8,30),(5.7,60))]
    res={}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for n,e in ex.map(refbuf_one,jobs): res[n]=e
    RES["refbuf_divider"]=res
def refbuf_hybrid():
    # divider (true 35uA Thevenin) + small follower assist k=0.125/0.25, Vcm node only
    res={}
    for ks in (0.125,0.25):
        for cdec in (10,30):
            for corn in ("tt27","ss105"):
                vdd=CORN[corn][3]
                deck=hdr(corn)+f"""Vdd vdd 0 {vdd}
Rth vsrc out 23.6k
Vsrc vsrc 0 1.65
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={ks}
Vin inp 0 1.65
Xbuf inp out out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cdec out 0 {cdec}p
Ck vk 0 1p
.ic v(vk)=2.45 v(out)=1.65
Sk vk out kick 0 swmod
.model swmod sw(vt=1.65 vh=0.1 ron=20 roff=1g)
Vkick kick 0 PULSE(0 {vdd} 1u 1n 1n 5u 20u)
.tran 1n 4u
"""
                name=f"ref_hybrid_k{ks}_c{cdec}_{corn}"
                rows=wr(name,deck,["v(out)","i(vdd)"])
                seg=[r for r in rows if r[0]>=1e-6]
                e={"peak_err_mV":(max(seg,key=lambda r:abs(r[1]-1.65))[1]-1.65)*1e3,
                   "err_381ns_mV":(at(rows,1.381e-6)-1.65)*1e3,
                   "err_534ns_mV":(at(rows,1.534e-6)-1.65)*1e3,
                   "idd_uA":-statistics.mean([r[2] for r in rows if r[0]<0.9e-6])*1e6}
                res[name]=e; print(name,e,flush=True)
    RES["refbuf_hybrid"]=res

# ---------- 4a) Behavioral full loop ----------
def loop_beh_one(u_pk,label,a1=0.5,b1=0.5,a2=0.25,b2=0.25,drift2=0.0,vos1=0.0,
                 ktc1=0.0,ktc2=0.0,seed=1,N=262144,fin_bin=16):
    rng=np.random.default_rng(seed)
    n=np.arange(N); u=u_pk*np.sin(2*np.pi*fin_bin*n/N)
    x1=x2=0.0; y=np.empty(N); x1s=np.empty(N); x2s=np.empty(N)
    n1=rng.normal(0,ktc1,N) if ktc1 else np.zeros(N)
    n2=rng.normal(0,ktc2,N) if ktc2 else np.zeros(N)
    for i in range(N):
        yy=1.0 if x2>=0 else -1.0; y[i]=yy
        x1=x1+a1*(u[i]+vos1+n1[i])-b1*0.4*yy
        x2=x2+a2*x1-b2*0.4*yy+drift2+n2[i]
        x1s[i]=x1; x2s[i]=x2
    Y=np.fft.rfft((y-y.mean())*np.hanning(N)); P=np.abs(Y)**2
    df=FS/N; fb=int(round(500/df))
    sig=P[max(1,fin_bin-2):fin_bin+3].sum()
    noise=P[1:fb+1].sum()-sig
    sndr=10*math.log10(sig/noise) if noise>0 else float('inf')
    # in-band noise referred to input (DAC FS 0.4V): rms via Parseval approx on y
    e={"label":label,"u_pk_mV":u_pk*1e3,"fin_Hz":fin_bin*df,"N":N,
       "SNDR_0_500Hz_dB":sndr,"x1_pk_V":float(np.max(np.abs(x1s))),
       "x2_pk_V":float(np.max(np.abs(x2s))),"y_mean":float(y.mean())}
    print(e,flush=True); return e
def loop_beh():
    res=[]
    ktc1=math.sqrt(1.38e-23*300/2e-12)   # 45uV on 2pF, per-sample [E]
    ktc2=math.sqrt(1.38e-23*300/0.25e-12)
    res.append(loop_beh_one(0.201,"201mV ideal coeff"))
    res.append(loop_beh_one(0.201,"201mV +kT/C Cs1=2p Cs2=0.25p",ktc1=ktc1,ktc2=ktc2))
    res.append(loop_beh_one(0.201,"201mV +kT/C cap2x Cs2=0.5p",ktc1=ktc1,ktc2=ktc2/math.sqrt(2)))
    res.append(loop_beh_one(0.201,"201mV coeff err a1/b1/a2/b2 -0.1/+0.05/-0.2/+0.1%",
                            a1=0.4995,b1=0.50025,a2=0.2495,b2=0.25025,ktc1=ktc1,ktc2=ktc2))
    res.append(loop_beh_one(0.201,"201mV Int2 drift base ff 0.237mV/cyc",drift2=0.237e-3,ktc1=ktc1,ktc2=ktc2))
    d=float(os.environ.get("DRIFT2_MV","0.05"))*1e-3
    res.append(loop_beh_one(0.201,f"201mV Int2 drift winner {d*1e3}mV/cyc",drift2=d,ktc1=ktc1,ktc2=ktc2))
    res.append(loop_beh_one(0.160,"PGAx8 20mV->160mV ideal PGA +kT/C",ktc1=ktc1,ktc2=ktc2))
    # PGA input-referred noise 0.603uVrms in 500Hz [Mission011 est, labelled]:
    # per-sample white equiv sigma = nd*sqrt(FS/(2*500)) referred x8 at ADC input
    pga_ktc=0.603e-6*8*math.sqrt(FS/1000)
    res.append(loop_beh_one(0.160,"PGAx8 +PGA nd0.603uV[est] +kT/C",ktc1=math.hypot(ktc1,pga_ktc),ktc2=ktc2))
    res.append(loop_beh_one(0.020,"20mV direct no PGA +kT/C",ktc1=ktc1,ktc2=ktc2))
    res.append(loop_beh_one(0.201,"201mV Vos1 1.5mV +kT/C",vos1=1.5e-3,ktc1=ktc1,ktc2=ktc2))
    RES["loop_behavioral"]=res

# ---------- 4b) Transistor loop subset ----------
def loop_tran_one(job):
    tag,vin_expr,corn,ncyc,fin=job; vdd=CORN[corn][3]
    # quantizer: sample out2 onto hold cap during phi2 (switch), B-source DAC
    # vdac = 1.25 if held>1.65 (y=+1, subtract) else 2.05. Behavioural quantizer
    # + ideal DAC levels labelled; integrators/switches/bias transistor-level.
    deck=hdr(corn)+f"""Vdd vdd 0 {vdd}
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
Vcm vcm 0 1.65
Vin vin 0 {vin_expr}
Bvdac vdac 0 V={{v(qh)>1.65 ? 1.25 : 2.05}}
{clocks(vdd)}Xota1 vcm n1 out1 vdd 0 pb_tail pb_fold nb_cascn ota_I
Cs1 ns1 nb1 2p
Cd1 nd1 nb1 2p
Cf1 out1 n1 4p
Xs1 ns1 vin phi1 phi1b vdd 0 tg049
Xs2 ns1 vcm phi2 phi2b vdd 0 tg049
Xs3 nd1 vdac phi1 phi1b vdd 0 tg049
Xs4 nd1 vcm phi2 phi2b vdd 0 tg049
Xs5 nb1 vcm phi1e phi1eb vdd 0 tg049
Xs6 nb1 n1 phi2e phi2eb vdd 0 tg049
Xr1 out1 n1 rst rstb vdd 0 tg049
Xota2 vcm n2 out2 vdd 0 pb_tail pb_fold nb_cascn ota_I
Cs2 ns2 nb2 0.25p
Cd2 nd2 nb2 0.25p
Cf2 out2 n2 1p
Cl2 out2 0 1p
Xt1 ns2 out1 phi1 phi1b vdd 0 tg_q
Xt2 ns2 vcm phi2 phi2b vdd 0 tg_q
Xt3 nd2 vdac phi1 phi1b vdd 0 tg_q
Xt4 nd2 vcm phi2 phi2b vdd 0 tg_q
Xt5 nb2 vcm phi1e phi1eb vdd 0 tg_q
Xt6 nb2 n2 phi2e phi2eb vdd 0 tg_h
Xr2 out2 n2 rst rstb vdd 0 tg_q
Sq out2 qh phi2 0 swmod
.model swmod sw(vt=1.65 vh=0.05 ron=50 roff=1g)
Cqh qh 0 1p
.ic v(qh)=1.65 v(out1)=1.65 v(out2)=1.65
.tran 4n {ncyc*T}
"""
    name=f"loop_{tag}_{corn}"
    rows=wr(name,deck,["v(out1)","v(out2)","v(vdac)","i(vdd)"])
    # bit per cycle: vdac at phi1 middle (sample phase)
    bits=[]; o1=[]; o2=[]
    for k in range(4,ncyc):
        vd=at(rows,k*T+270e-9,3); bits.append(1.0 if vd<1.65 else -1.0)
        o1.append(at(rows,k*T+530e-9,1)); o2.append(at(rows,k*T+530e-9,2))
    y=np.array(bits); N=len(y)
    e={"ncyc":ncyc,"nbits":N,"y_mean":float(y.mean()),
       "out1_range":[min(o1),max(o1)],"out2_range":[min(o2),max(o2)],
       "idd_mA":-statistics.mean([r[4] for r in rows if r[0]>5e-6])*1e3}
    if fin:
        # coherent-ish: fin=FS/64, N multiple of 64; SNDR in 0..FS/128 labelled subset
        Y=np.fft.rfft(y*np.hanning(N)); P=np.abs(Y)**2
        fb=int(round(fin/(FS/N)))
        sig=P[fb-2:fb+3].sum(); band=int(N/128)
        noise=P[1:band+1].sum()-sig
        e.update({"fin_Hz":fin,"SNDR_subset_0_FS128_dB":10*math.log10(sig/noise) if noise>0 else None,
                  "note":"subset FFT df=FS/N, band FS/128=6.4kHz NOT 500Hz metrology band"})
    print(name,e,flush=True); return name,e
def loop_tran():
    jobs=[("dc201m","1.851","tt27",128,None),
          ("sine201m","SIN(1.65 0.201 12800)","tt27",128,12800),
          ("sinePGA160m","SIN(1.65 0.160 12800)","tt27",128,12800)]
    res={}
    with ThreadPoolExecutor(max_workers=4) as ex:
        for n,e in ex.map(loop_tran_one,jobs): res[n]=e
    RES["loop_transistor_subset"]=res

# ---------- MC Int2 winner vs base ----------
def mc_one(job):
    var,corn,idx=job
    deck=int2_deck(corn,var,1.65,"offset",mm=1)
    name=f"mc_int2_{var[0]}_{corn}_{idx}"
    rows=wr(name,deck,["v(out)"])
    settled,steps,resid=analyze_int(rows)
    return var[0],corn,{"drift_mV_per_cycle":statistics.mean(steps)*1e3,
                        "resid_max_uV":max(abs(x) for x in resid)*1e6}
def mc():
    tags=os.environ.get("WINNER","half_cap2x").split(",")
    vars_=[v for v in INT2_VAR if v[0] in tags+["base"]]
    jobs=[(v,"ff105",i) for v in vars_ for i in range(6)]+[(vars_[-1],"tt27",i) for i in range(6)]
    with ThreadPoolExecutor(max_workers=6) as ex: out=list(ex.map(mc_one,jobs))
    res={}
    for v in vars_:
        for corn in ("ff105","tt27"):
            vals=[x for t,c,x in out if t==v[0] and c==corn]
            if not vals: continue
            summ={}
            for key in vals[0]:
                xs=[x[key] for x in vals]
                summ[key]={"n":len(xs),"mean":statistics.mean(xs),
                  "sigma":statistics.stdev(xs),"min":min(xs),"max":max(xs)}
            res[f"{v[0]}_{corn}"]=summ; print("mc",v[0],corn,summ,flush=True)
    RES["mc_int2"]=res


def ldo_compromise():
    tags=["ff10_c10n_cc3_cfb1","ff10_c10n_cc4_cfb2","ff10_c10n_cc2_cfb2_esr05","ff10_c10n_cc2_cfb2_rz3"]
    jobs=[(corn,tag,p) for tag,p in LDO_VAR if tag in tags for corn in ("tt27","ff105","ss105")]
    res={}
    with ThreadPoolExecutor(max_workers=6) as ex:
        for n,e in ex.map(ldo_one,jobs): res[n]=e
    RES["ldo_compromise"]=res
if __name__=="__main__":
    stages=sys.argv[1:] or ["int2","ldo","refbuf","loop_beh"]
    for s in stages: globals()[s]()
    path=f"{HERE}/results.json"; old={}
    if os.path.exists(path): old=json.load(open(path))
    old.update(RES); json.dump(old,open(path,"w"),indent=1)
    print("wrote",path)
