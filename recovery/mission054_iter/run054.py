#!/usr/bin/env python3
"""Mission054 overnight local-only: fix Mission051/052 retained.
1 LDO ff/tt ringing comp ESR/damping + dropout (051 winner base)
2 ref hybrid divider+follower PVT/MC (051 k0.25)
3 bandgap casc22+Cvref startup PVT + casc23 chop ripple notch/sync (052)
4 driver ota_drv2_chop SC settling (052 NOT_QUALIFIED)
ngspice-42 GF180MCU sm141064, -40..105C, VDD tt3.3/ss3.0/ff3.6.
No push. Production HOLD. CACHE=1 reuses raw csv."""
import json, math, os, re, statistics, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); REC=os.path.dirname(HERE)
M49=f"{REC}/mission049_adc_bias"; M51=f"{REC}/mission051_iter"; M52=f"{REC}/mission052_iter"
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
NG="/home/hatch/workspace/tools/ngspice/bin/ngspice"
CORN={"tt27":("typical","res_typical","bjt_typical",27,3.3),
"ss105":("ss","res_ss","bjt_ss",105,3.0),"ssm40":("ss","res_ss","bjt_ss",-40,3.0),
"ff105":("ff","res_ff","bjt_ff",105,3.6),"ffm40":("ff","res_ff","bjt_ff",-40,3.6)}
RES={}
for d in ("decks","logs","raw"): os.makedirs(f"{HERE}/{d}",exist_ok=True)
def hdr(corn,mm=0,bg=False):
    lib,res,bjt,temp,vdd=CORN[corn]
    s=(f"m054 {corn}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mm}\n"
       f".param sw_stat_global=0\n.lib {PDK}/sm141064.ngspice {lib}\n"
       f".lib {PDK}/sm141064.ngspice {res}\n")
    if bg: s+=f".lib {PDK}/sm141064.ngspice {bjt}\n"
    s+=f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n"
    s+=f".include {M49}/blocks049.spice\n.include {M51}/blocks051.spice\n.include {HERE}/blocks054.spice\n"
    if bg:
        s+=(f".include {M52}/src/bias_gen_lp.spice\n.include {M52}/src/ota_fc_v3.spice\n"
            f".include {M52}/src/bandgap.spice\n.include {M52}/src/comp_latch.spice\n"
            f".include {M52}/src/variants050.spice\n.include {M52}/src/variants052.spice\n")
    return s
def run(name,deck):
    open(f"{HERE}/decks/{name}.spice","w").write(deck)
    r=subprocess.run([NG,"-b",f"{HERE}/decks/{name}.spice"],capture_output=True,text=True,timeout=600)
    out=r.stdout+r.stderr; open(f"{HERE}/logs/{name}.log","w").write(out); return out
def wr(name,deck,vecs):
    if os.environ.get("CACHE") and os.path.exists(f"{HERE}/raw/{name}.csv") and "_mc" not in name:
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
def par(jobs,fn):
    with ThreadPoolExecutor(max_workers=4) as ex: return list(ex.map(fn,jobs))

# ---------------- 1) LDO ----------------
# base = 051 winner ff10_c10n_cc2_cfb2 (ks.5 cc2 rz1 cff10 cfb2 ibuf100 cout10n esr0)
LDO_BASE=dict(ks=0.5,cc=2,rz=1,cff=10,cfb=2,ibuf=100,cout=10,esr=0,passm=50,bufm=2,rg=0.01,cfo=0.01)
def ldo_var(**kw):
    d=dict(LDO_BASE); d.update(kw); return d
LDO_VAR=[
 ("w051",ldo_var()),("esr02",ldo_var(esr=0.2)),("esr05",ldo_var(esr=0.5)),
 ("esr1",ldo_var(esr=1)),("esr2",ldo_var(esr=2)),
 ("cc3_esr05",ldo_var(cc=3,esr=0.5)),("cc5_esr05",ldo_var(cc=5,esr=0.5)),
 ("cc5cfb1_esr05",ldo_var(cc=5,cfb=1,esr=0.5)),("cc3cfb1_esr05",ldo_var(cc=3,cfb=1,esr=0.5)),
 ("rz02_esr05",ldo_var(rz=0.2,esr=0.5)),("rz3_esr05",ldo_var(rz=3,esr=0.5)),
 ("rz10_esr05",ldo_var(rz=10,esr=0.5)),
 ("rg100_esr05",ldo_var(rg=100,esr=0.5)),("rg1k_esr05",ldo_var(rg=1000,esr=0.5)),
 ("rg1k",ldo_var(rg=1000)),("cfo5_esr05",ldo_var(cfo=5,esr=0.5)),
 ("cfo20_esr05",ldo_var(cfo=20,esr=0.5)),("cff5_esr05",ldo_var(cff=5,esr=0.5)),
 ("cff20_esr05",ldo_var(cff=20,esr=0.5)),("cfb0_esr05",ldo_var(cfb=0.01,esr=0.5)),
 ("cfb5_esr05",ldo_var(cfb=5,esr=0.5)),
 ("ib50_esr05",ldo_var(ibuf=50,bufm=1,esr=0.5)),("ib200_esr05",ldo_var(ibuf=200,bufm=4,esr=0.5)),
 ("ib400_esr05",ldo_var(ibuf=400,bufm=8,esr=0.5)),
 ("ks025_esr05",ldo_var(ks=0.25,esr=0.5)),("ks1_esr05",ldo_var(ks=1.0,esr=0.5)),
 ("cout47_esr05",ldo_var(cout=4.7,esr=0.5)),("cout22_esr05",ldo_var(cout=22,esr=0.5)),
 ("cout47n_esr05",ldo_var(cout=47,esr=0.5)),
 ("pass100_esr05",ldo_var(passm=100,esr=0.5)),("pass25_esr05",ldo_var(passm=25,esr=0.5)),
 ("cc4cfb1_esr05",ldo_var(cc=4,cfb=1,esr=0.5)),("cc35cfb15_esr05",ldo_var(cc=3.5,cfb=1.5,esr=0.5)),
 ("cc5cfb1_cff20",ldo_var(cc=5,cfb=1,esr=0.5,cff=20)),("cc5cfb1_cff40",ldo_var(cc=5,cfb=1,esr=0.5,cff=40)),
 ("cc5cfb1_esr2",ldo_var(cc=5,cfb=1,esr=2)),("cc5cfb1_rz5",ldo_var(cc=5,cfb=1,esr=0.5,rz=5)),
 ("cc5cfb1_ks1",ldo_var(cc=5,cfb=1,esr=0.5,ks=1.0)),("cc5cfb1_cout22",ldo_var(cc=5,cfb=1,esr=0.5,cout=22)),
 ("cc5cfb1_ib200",ldo_var(cc=5,cfb=1,esr=0.5,ibuf=200,bufm=4)),
 ("cc4cfb2_cff20",ldo_var(cc=4,cfb=2,esr=0.5,cff=20)),("cc3cfb1_cff20",ldo_var(cc=3,cfb=1,esr=0.5,cff=20)),
 ("cc5cfb1_cfo5",ldo_var(cc=5,cfb=1,esr=0.5,cfo=5)),
]
def ldo_deck(corn,p,kind):
    vdd=CORN[corn][4]
    params=(f"cc={p['cc']}p rz={p['rz']}k cff={p['cff']}p cfb={p['cfb']}p ibuf={p['ibuf']}u "
            f"passm={p['passm']} bufm={p['bufm']} rg={p['rg']} cfo={p['cfo']}p")
    if kind=="psrr":
        src=f"Vdd vdd 0 DC {vdd} AC 1\n"; load="Iload out 0 1m\n"; ana=".ac dec 10 10 100meg\n"
    elif kind=="step":
        src=f"Vdd vdd 0 {vdd}\n"; load="Iload out 0 PULSE(0.1m 5m 5u 100n 100n 20u 50u)\n"; ana=".tran 20n 40u\n"
    elif kind=="stepdn":
        src=f"Vdd vdd 0 {vdd}\n"; load="Iload out 0 PULSE(5m 0.1m 5u 100n 100n 20u 50u)\n"; ana=".tran 20n 40u\n"
    else:
        src=f"Vdd vdd 0 {p.get('vdd',vdd)}\n"; load=f"Iload out 0 {p.get('iload',1)}m\n"; ana=""
    return hdr(corn)+f"""{src}Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={p['ks']}
Vref vref 0 1.216
Xldo vref out vdd 0 pb_tail pb_fold nb_cascn ldo054 {params}
{load}Cout oc 0 {p['cout']}n
Resr out oc {max(p['esr'],0.001)}
Dclamp 0 out dmod
.model dmod d(is=1e-14)
{ana}"""
def ldo_one(job):
    corn,tag,p=job; res={}
    rows=wr(f"ldo_{tag}_psrr_{corn}",ldo_deck(corn,p,"psrr"),["vm(out)"])
    def psrr(f):
        r=min(rows,key=lambda x:abs(x[0]-f)); return -20*math.log10(r[1]) if r[1]>0 else None
    res["psrr819_dB"]=psrr(819200); res["psrr100_dB"]=psrr(100)
    res["psrr_min_dB"]=min(-20*math.log10(r[1]) for r in rows if r[1]>0)
    for kind in ("step","stepdn"):
        rows=wr(f"ldo_{tag}_{kind}_{corn}",ldo_deck(corn,p,kind),["v(out)","i(vdd)"])
        seg=[r for r in rows if 5e-6<=r[0]<25e-6]
        final=statistics.mean([r[1] for r in rows if 20e-6<r[0]<24e-6])
        pre=at(rows,4.9e-6)
        bad=[r[0] for r in seg if abs(r[1]-pre)>0.010]
        res[kind]={"final":final,"min":min(r[1] for r in seg),"max":max(r[1] for r in seg),
          "pre":pre,"err_2us_mV":(at(rows,7e-6)-pre)*1e3,"err_10us_mV":(at(rows,15e-6)-pre)*1e3,
          "settle10mV_us":(max(bad)-5e-6)*1e6 if bad else 0.0,
          "idd_pre_uA":-statistics.mean([r[2] for r in rows if r[0]<4.9e-6])*1e6}
    print("ldo",tag,corn,json.dumps(res),flush=True); return f"{tag}_{corn}",res
def ldo():
    sel=os.environ.get("LDOSEL","").split(",")
    jobs=[(corn,tag,p) for tag,p in LDO_VAR if not sel[0] or tag in sel for corn in ("tt27","ff105")]
    RES["ldo_screen"]=dict(par(jobs,ldo_one))
def ldo_final():
    tags=os.environ.get("WINNER","esr05").split(",")
    jobs=[(corn,tag,p) for tag,p in LDO_VAR if tag in tags for corn in CORN]
    res=dict(par(jobs,ldo_one))
    # dropout + load reg: winner variants + pass/buf upsizes for dropout
    extra=[("drop_base",dict([p for t,p in LDO_VAR if t==tags[0]][0])),
           ("drop_pass100",ldo_var(esr=0.5,passm=100)),
           ("drop_pass200",ldo_var(esr=0.5,passm=200)),
           ("drop_pass200_buf8ib50",ldo_var(esr=0.5,passm=200,bufm=8,ibuf=50)),
           ("drop_pass100_buf8ib50",ldo_var(esr=0.5,passm=100,bufm=8,ibuf=50))]
    for tag,p in extra:
        for corn in ("tt27","ss105","ff105"):
            for vdd in (2.55,2.6,2.65,2.7,2.8,3.0,3.3):
                pp=dict(p,iload=5,vdd=vdd)
                v=opvals(f"ldo_{tag}_dc_{corn}_{vdd}",ldo_deck(corn,pp,"dc"),["v(out)","i(vdd)"])
                res[f"{tag}_{corn}_vdd{vdd}_5mA"]={"vout":v["v(out)"],
                    "idd_mA":-v["i(vdd)"]*1e3 if v["i(vdd)"] else None}
            for il in (0.1,1,5):
                pp=dict(p,iload=il)
                v=opvals(f"ldo_{tag}_dc_{corn}_{il}m",ldo_deck(corn,pp,"dc"),["v(out)"])
                res[f"{tag}_{corn}_load{il}mA"]={"vout":v["v(out)"]}
    RES["ldo_final"]=res; print(json.dumps(res,indent=1))

# ---------------- 2) Ref hybrid ----------------
def ref_deck(corn,ks,cdec,pol="up",mm=0,periodic=False,realdiv=False):
    vdd=CORN[corn][4]; vk=2.45 if pol=="up" else 0.85
    if realdiv:
        div=f"R1 vdd vtap 47.2k\nR2 vtap 0 47.2k\nRassist vtap out 23.6k\n"
        inp="vtap"
    else:
        div="Rth vsrc out 23.6k\nVsrc vsrc 0 1.65\n"; inp="inp"
    kick=(f"Vkick kick 0 PULSE(0 {vdd} 1u 1n 1n 534n 1.220703125u)\n"
          f"Vkick2 kick2 0 PULSE({vdd} 0 1u 1n 1n 534n 1.220703125u)\n"
          f"Srst vk vcm kick2 0 swmod\nVcm vcm 0 {vk}\n.tran 1n 16u\n") if periodic else \
         f"Vkick kick 0 PULSE(0 {vdd} 1u 1n 1n 5u 20u)\n.tran 1n 4u\n"
    return hdr(corn,mm)+f"""Vdd vdd 0 {vdd}
{div}Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={ks}
Vin inp 0 1.65
Xbuf {inp} out out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cdec out 0 {cdec}p
Ck vk 0 1p
.ic v(vk)={vk} v(out)=1.65
Sk vk out kick 0 swmod
.model swmod sw(vt=1.65 vh=0.1 ron=20 roff=1g)
{kick}"""
def ref_one(job):
    corn,ks,cdec,pol,mm,periodic,realdiv,idx=job
    name=f"ref_k{ks}_c{cdec}_{corn}_{pol}"+("_per" if periodic else "")+("_rd" if realdiv else "")+(f"_mc{idx}" if mm else "")
    rows=wr(name,ref_deck(corn,ks,cdec,pol,mm,periodic,realdiv),["v(out)","i(vdd)"])
    pre=statistics.mean([r[1] for r in rows if r[0]<0.9e-6])
    e={"pre_offset_mV":(pre-1.65)*1e3,
       "idd_uA":-statistics.mean([r[2] for r in rows if r[0]<0.9e-6])*1e6}
    if periodic:
        errs=[]
        for k in range(4,12):
            t0=1e-6+k*1.220703125e-6
            errs.append((at(rows,t0+381e-9)-1.65)*1e3)
        e["periodic_err381_mV"]=errs
        seg=[r[1] for r in rows if r[0]>6e-6]
        e["periodic_peak_err_mV"]=(max(seg,key=lambda x:abs(x-1.65))-1.65)*1e3
    else:
        seg=[r for r in rows if r[0]>=1e-6]
        e.update({"peak_err_mV":(max(seg,key=lambda r:abs(r[1]-1.65))[1]-1.65)*1e3,
          "err_381ns_mV":(at(rows,1.381e-6)-1.65)*1e3,
          "err_534ns_mV":(at(rows,1.534e-6)-1.65)*1e3})
    print(name,json.dumps(e),flush=True); return name,e
def ref():
    jobs=[]
    for corn in CORN:
        jobs.append((corn,0.25,10,"up",0,False,False,0))
        jobs.append((corn,0.25,10,"dn",0,False,False,0))
    for ks,cdec in ((0.125,10),(0.5,10),(0.25,30),(0.5,30)):
        for corn in ("tt27","ss105","ff105"):
            jobs.append((corn,ks,cdec,"up",0,False,False,0))
    for corn in ("tt27","ss105","ff105"):
        jobs.append((corn,0.25,10,"up",0,True,False,0))
        jobs.append((corn,0.25,10,"up",0,False,True,0))
        jobs.append((corn,0.25,10,"up",0,True,True,0))
    RES["ref_pvt"]=dict(par(jobs,ref_one))
def ref_mc():
    jobs=[("tt27",0.25,10,"up",1,False,False,i) for i in range(12)]+\
         [("ss105",0.25,10,"up",1,False,False,i) for i in range(8)]
    out=dict(par(jobs,ref_one)); summ={}
    for corn in ("tt27","ss105"):
        vals=[v for k,v in out.items() if f"_{corn}_" in k]
        summ[corn]={key:{"n":len(vals),"mean":statistics.mean([v[key] for v in vals]),
            "sigma":statistics.stdev([v[key] for v in vals]),
            "min":min(v[key] for v in vals),"max":max(v[key] for v in vals)}
            for key in ("pre_offset_mV","peak_err_mV","err_381ns_mV","err_534ns_mV","idd_uA")}
    RES["ref_mc"]={"runs":out,"summary":summ}; print(json.dumps(summ,indent=1))

# ---------------- 3) Bandgap ----------------
LOADS="""Xldp1 ibp ibp vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1 icp1 vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibn ibn 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2 icn2 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 10meg
"""
def bg_deck(corn,sub,cvref,ramp=None,fchop=None,extra="",tstop="300u",step="0.2u"):
    vdd=CORN[corn][4]
    vsrc=f"PULSE(0 {vdd} 1u {ramp} {ramp} 10m 20m)" if ramp else f"{vdd}"
    clk=""
    if fchop:
        per=1.0/fchop
        clk=(f"Vclk clk 0 PULSE(0 {vdd} 5u 2n 2n {per/2:.6g} {per:.6g})\n"
             f"Vclkb clkb 0 PULSE({vdd} 0 5u 2n 2n {per/2:.6g} {per:.6g})\n")
    ports=" clk clkb" if fchop else ""
    return hdr(corn,bg=True)+f""".param r2len=1269
.param r1len=114
Vdd vdd 0 {vsrc}
{clk}Xbg vdd 0 vref ibp ibn icp1 icn2{ports} {sub}
{LOADS}Cpg xbg.pg vdd 50p
Cvref vref 0 {cvref}p
{extra}.nodeset v(vref)=1.216 v(xbg.nt1)=0.75 v(xbg.nt2)=0.75 v(xbg.pg)=2.2
.tran {step} {tstop} 0 {step}
"""
def bg_start_one(job):
    corn,cvref,ramp=job
    tstop="400u" if ramp=="200u" else "200u"
    name=f"bgstart_casc22_cv{cvref}_{corn}_r{ramp}"
    rows=wr(name,bg_deck(corn,"bandgap_casc22",cvref,ramp=ramp,tstop=tstop,step="0.5u"),
            ["v(vref)","v(vdd)","i(vdd)"])
    final=statistics.mean([r[1] for r in rows if r[0]>float(tstop[:-1])*1e-6*0.9])
    bad=[r[0] for r in rows if r[0]>1e-6 and abs(r[1]-final)>0.01*abs(final)]
    e={"vref_final":final,"peak":max(r[1] for r in rows),
       "settle1pct_us":max(bad)*1e6 if bad else 0.0,
       "idd_uA":-rows[-1][3]*1e6}
    print(name,json.dumps(e),flush=True); return name,e
def bg_start():
    jobs=[(corn,100,ramp) for corn in CORN for ramp in ("1u","20u","200u")]
    jobs+=[(corn,470,ramp) for corn in ("tt27","ss105") for ramp in ("20u","200u")]
    jobs+=[(corn,0.01,ramp) for corn in ("tt27","ss105") for ramp in ("20u","200u")]
    RES["bg_startup"]=dict(par(jobs,bg_start_one))
def bg_ripple_one(job):
    corn,cvref,fchop,tag,extra=job
    name=f"bgrip_{tag}_{corn}_cv{cvref}_f{int(fchop/1000)}k"
    rows=wr(name,bg_deck(corn,"bandgap_casc23",cvref,fchop=fchop,extra=extra,
            tstop="400u",step="0.1u"),["v(vref)","v(vfilt)","i(vdd)"])
    seg=[r for r in rows if r[0]>300e-6]
    for col,key in ((1,"vref"),(2,"vfilt")):
        vals=[r[col] for r in seg]
        pass
    e={}
    for col,key in ((1,"vref"),(2,"vfilt")):
        vals=[r[col] for r in seg]
        e[key]={"mean":statistics.mean(vals),"ripple_pp_mV":(max(vals)-min(vals))*1e3}
    # sync sampling: fs=819.2k, sweep sample phase over one fs period,
    # sampled deviation from vref mean (steady seg), best/worst phase
    mean=e["vref"]["mean"]; devs=[]
    for ph in range(16):
        off=ph/16/819200.0; s=[]
        t=300e-6+off
        while t<395e-6:
            s.append(at(rows,t,1)-mean); t+=1/819200.0
        devs.append({"phase_frac":ph/16,"sampled_mean_dev_uV":statistics.mean(s)*1e6,
                     "sampled_pp_uV":(max(s)-min(s))*1e6})
    e["sync_sampling_fs819k"]=devs
    e["idd_uA"]=-statistics.mean([r[3] for r in seg])*1e6
    print(name,json.dumps(e),flush=True); return name,e
def bg_ripple():
    # twin-T notch f0=102.4k: C=10p R=155.4k ; LPF control R155k C10p
    tt=("Rtt1 vref ttm 155.4k\nRtt2 ttm vfilt 155.4k\nCtt3 ttm 0 20p\n"
        "Ctt1 vref ttm2 10p\nCtt2 ttm2 vfilt 10p\nRtt3 ttm2 0 77.7k\n"
        "Rload vfilt 0 10meg\nCload vfilt 0 10p\n")
    lpf="Rlpf vref vfilt 155.4k\nClpf vfilt 0 10p\nRload vfilt 0 10meg\n"
    pas="Rpas vref vfilt 0.01\nRload vfilt 0 10meg\nCload vfilt 0 10p\n"
    jobs=[]
    for corn in ("tt27","ss105"):
        jobs.append((corn,100,102400,"plain",pas))
        jobs.append((corn,470,102400,"plain",pas))
        jobs.append((corn,1000,102400,"plain",pas))
        jobs.append((corn,470,102400,"twint",tt))
        jobs.append((corn,470,102400,"lpf",lpf))
        jobs.append((corn,470,100000,"plain",pas))  # unsync control
    RES["bg_ripple"]=dict(par(jobs,bg_ripple_one))

# ---------------- 4) Driver chopped SC settling ----------------
def drv_bias(ibias_uA):
    return (f"Rpb pb_tail 0 {2.15/(ibias_uA*1e-6):.0f}\n"
            f"Rnb vdd pb_fold {2.45/(ibias_uA*1e-6):.0f}\n"
            f"Xgen vdd 0 pb_tail pb_fold nb_cascn bias_gen_lp\n")
def drv_one(job):
    corn,ota,ibias,cl,ck,pol,phase_us=job
    vdd=CORN[corn][4]; vin=1.81; vk=2.61 if pol=="up" else 1.01
    fchop=102400.0; per=1/fchop
    clk=""
    if "chop" in ota:
        clk=(f"Vclk clk 0 PULSE(0 {vdd} {phase_us}u 2n 2n {per/2:.6g} {per:.6g})\n"
             f"Vclkb clkb 0 PULSE({vdd} 0 {phase_us}u 2n 2n {per/2:.6g} {per:.6g})\n")
    ports=" clk clkb" if "chop" in ota else ""
    deck=hdr(corn,bg=True)+f"""Vdd vdd 0 {vdd}
{drv_bias(ibias)}Vin inp 0 {vin}
{clk}Xdrv inp out out vdd 0 pb_tail pb_fold nb_cascn{ports} {ota}
Cl out 0 {cl}p
Ck vk 0 {ck}p
.ic v(vk)={vk} v(out)={vin}
Sk vk out kick 0 swmod
.model swmod sw(vt=1.65 vh=0.1 ron=20 roff=1g)
Vkick kick 0 PULSE(0 {vdd} 60u 1n 1n 5u 20u)
.tran 1n 64u 59u 1n
"""
    name=f"drv_{ota}_ib{ibias}_cl{cl}_ck{ck}_{corn}_{pol}_ph{phase_us}"
    rows=wr(name,deck,["v(out)","i(vdd)"])
    pre=statistics.mean([r[1] for r in rows if r[0]<59.9e-6])
    seg=[r for r in rows if r[0]>=60e-6]
    e={"pre_offset_mV":(pre-vin)*1e3,
       "peak_err_mV":(max(seg,key=lambda r:abs(r[1]-pre))[1]-pre)*1e3,
       "err_100ns_mV":(at(rows,60.1e-6)-pre)*1e3,
       "err_381ns_mV":(at(rows,60.381e-6)-pre)*1e3,
       "err_534ns_mV":(at(rows,60.534e-6)-pre)*1e3,
       "err_1us_mV":(at(rows,61e-6)-pre)*1e3,
       "err_2us_mV":(at(rows,62e-6)-pre)*1e3,
       "idd_uA":-statistics.mean([r[2] for r in rows if r[0]<59.9e-6])*1e6}
    print(name,json.dumps(e),flush=True); return name,e
def drv():
    jobs=[]
    # kick at 60us; chop phase: edge at kick (ph60) vs mid-phase (ph62.44 = +2.44u)
    for corn in ("tt27","ss105","ssm40","ff105"):
        jobs.append((corn,"ota_drv2_chop",3,22,2,"up",60.0))
        jobs.append((corn,"ota_drv2_chop",3,22,2,"up",62.44))
        jobs.append((corn,"ota_drv2",3,22,2,"up",60.0))
    for ib in (6,12,24):
        for corn in ("tt27","ss105"):
            jobs.append((corn,"ota_drv2_chop",ib,22,2,"up",62.44))
    for cl,ck in ((5,2),(22,0.5),(5,0.5)):
        jobs.append(("tt27","ota_drv2_chop",3,cl,ck,"up",62.44))
        jobs.append(("ss105","ota_drv2_chop",3,cl,ck,"up",62.44))
    jobs.append(("tt27","ota_drv2_chop",3,22,2,"dn",62.44))
    jobs.append(("ss105","ota_drv2_chop",3,22,2,"dn",62.44))
    RES["drv_sc"]=dict(par(jobs,drv_one))


# ---------------- fix round ----------------
LDO_VAR += [
 ("cc5cfb1_cout22_rz5",ldo_var(cc=5,cfb=1,esr=0.5,cout=22,rz=5)),
 ("cc5cfb1_cout22_esr1",ldo_var(cc=5,cfb=1,esr=1,cout=22)),
 ("cc5cfb1_cout22_ib200",ldo_var(cc=5,cfb=1,esr=0.5,cout=22,ibuf=200,bufm=4)),
 ("cc5cfb1_cout15",ldo_var(cc=5,cfb=1,esr=0.5,cout=15)),
 ("cc5cfb1_cout33",ldo_var(cc=5,cfb=1,esr=0.5,cout=33)),
 ("cc5cfb1_cout22_ks1",ldo_var(cc=5,cfb=1,esr=0.5,cout=22,ks=1.0)),
 ("final_pick",ldo_var(cc=5,cfb=1,esr=0.5,cout=22,rz=5,ks=1.0,passm=200,bufm=8,ibuf=50)),
 ("final_pick2",ldo_var(cc=5,cfb=1,esr=0.5,cout=22,rz=5,passm=200,bufm=8,ibuf=50)),
]
def bg_fix_one(job):
    corn,cvref,tag,extra=job
    name=f"bgfix_{tag}_{corn}_cv{cvref}"
    rows=wr(name,bg_deck(corn,"bandgap_casc22",cvref,ramp="20u",extra=extra,
            tstop="300u",step="0.5u"),["v(vref)","v(vdd)","i(vdd)"])
    final=statistics.mean([r[1] for r in rows if r[0]>270e-6])
    bad=[r[0] for r in rows if r[0]>1e-6 and abs(r[1]-final)>0.01*abs(final)]
    e={"vref_final":final,"peak":max(r[1] for r in rows),
       "settle1pct_us":max(bad)*1e6 if bad else 0.0,"idd_uA":-rows[-1][3]*1e6}
    print(name,json.dumps(e),flush=True); return name,e
def ref_fix_one(job):
    corn,ctap=job; vdd=CORN[corn][4]
    deck=hdr(corn)+f"""Vdd vdd 0 {vdd}
R1 vdd vtap 47.2k
R2 vtap 0 47.2k
Rassist vtap out 23.6k
Ctap vtap 0 {ctap}p
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=0.25
Xbuf vtap out out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cdec out 0 10p
Ck vk 0 1p
.ic v(vk)=2.45 v(out)={vdd/2}
Sk vk out kick 0 swmod
.model swmod sw(vt=1.65 vh=0.1 ron=20 roff=1g)
Vkick kick 0 PULSE(0 {vdd} 1u 1n 1n 5u 20u)
.tran 1n 4u
"""
    name=f"ref_rd_ctap{ctap}_{corn}"
    rows=wr(name,deck,["v(out)","i(vdd)"]); tgt=vdd/2
    pre=statistics.mean([r[1] for r in rows if r[0]<0.9e-6])
    seg=[r for r in rows if r[0]>=1e-6]
    e={"target_Vcm":tgt,"pre_offset_mV":(pre-tgt)*1e3,
       "peak_err_mV":(max(seg,key=lambda r:abs(r[1]-tgt))[1]-tgt)*1e3,
       "err_381ns_mV":(at(rows,1.381e-6)-tgt)*1e3,
       "err_534ns_mV":(at(rows,1.534e-6)-tgt)*1e3,
       "idd_uA":-statistics.mean([r[2] for r in rows if r[0]<0.9e-6])*1e6}
    print(name,json.dumps(e),flush=True); return name,e
def fix():
    res={}
    # BG startup: smaller Cvref, assist current (behavioural pulse, labelled),
    # delayed-connect Cvref (behavioural switch, labelled)
    jobs=[]
    for corn in ("tt27","ssm40","ffm40"):
        jobs.append((corn,22,"plain","")); jobs.append((corn,47,"plain",""))
    for corn in ("tt27","ssm40"):
        jobs.append((corn,100,"assist20u30u","Iassist vdd vref PULSE(20u 0 1u 100n 100n 30u 1m)\n"))
        jobs.append((corn,470,"assist20u60u","Iassist vdd vref PULSE(20u 0 1u 100n 100n 60u 1m)\n"))
        jobs.append((corn,0.01,"delaycv470",
          "Cvd cvn 0 470p\n.ic v(cvn)=0\nScv vref cvn cvsw 0 swmod2\n"
          ".model swmod2 sw(vt=1.65 vh=0.1 ron=20 roff=1g)\n"
          f"Vcvsw cvsw 0 PULSE(0 {CORN[corn][4]} 40u 10n 10n 1m 2m)\n"))
    res["bg_startup_fix"]=dict(par(jobs,bg_fix_one))
    res["ref_realdiv_ctap"]=dict(par([(c,ct) for c in ("tt27","ss105","ff105") for ct in (10,30)],ref_fix_one))
    res["ref_k05_periodic_ff"]=dict(par([("ff105",0.5,10,"up",0,True,False,0),
                                         ("tt27",0.5,10,"up",0,True,False,0)],ref_one))
    res["drv_scaled"]=dict(par([
        ("tt27","ota_drv2_chop_x2",3,22,2,"up",62.44),
        ("ss105","ota_drv2_chop_x2",3,22,2,"up",62.44),
        ("tt27","ota_drv2_chop",3,10,2,"up",62.44),
        ("ss105","ota_drv2_chop",3,10,2,"up",62.44),
        ("tt27","ota_drv2_chop_x2",3,10,2,"up",62.44),
        ("ss105","ota_drv2_chop_x2",3,10,2,"up",62.44)],drv_one))
    RES["fix"]=res


def fix2():
    res={}
    jobs=[]
    for corn in ("tt27","ssm40"):
        jobs.append((corn,100,"assist5u10u","Iassist vdd vref PULSE(5u 0 1u 100n 100n 10u 1m)\n"))
        jobs.append((corn,100,"assist2u20u","Iassist vdd vref PULSE(2u 0 1u 100n 100n 20u 1m)\n"))
        jobs.append((corn,470,"assist5u40u","Iassist vdd vref PULSE(5u 0 1u 100n 100n 40u 1m)\n"))
    res["bg_assist_sized"]=dict(par(jobs,bg_fix_one))
    # ref real divider, NO assist resistor (pure follower), .ic at vdd/2
    def ref_noassist(job):
        corn,ks=job; vdd=CORN[corn][4]
        deck=hdr(corn)+f"""Vdd vdd 0 {vdd}
R1 vdd vtap 47.2k
R2 vtap 0 47.2k
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={ks}
Xbuf vtap out out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cdec out 0 10p
Ck vk 0 1p
.ic v(vk)=2.45 v(out)={vdd/2} v(vtap)={vdd/2}
Sk vk out kick 0 swmod
.model swmod sw(vt=1.65 vh=0.1 ron=20 roff=1g)
Vkick kick 0 PULSE(0 {vdd} 1u 1n 1n 5u 20u)
.tran 1n 4u
"""
        name=f"ref_rd_noassist_k{ks}_{corn}"
        rows=wr(name,deck,["v(out)","i(vdd)"]); tgt=vdd/2
        pre=statistics.mean([r[1] for r in rows if r[0]<0.9e-6])
        seg=[r for r in rows if r[0]>=1e-6]
        e={"target_Vcm":tgt,"pre_offset_mV":(pre-tgt)*1e3,
           "peak_err_mV":(max(seg,key=lambda r:abs(r[1]-tgt))[1]-tgt)*1e3,
           "err_381ns_mV":(at(rows,1.381e-6)-tgt)*1e3,
           "err_534ns_mV":(at(rows,1.534e-6)-tgt)*1e3,
           "idd_uA":-statistics.mean([r[2] for r in rows if r[0]<0.9e-6])*1e6}
        print(name,json.dumps(e),flush=True); return name,e
    res["ref_realdiv_noassist"]=dict(par([(c,k) for c in ("tt27","ss105","ff105") for k in (0.25,0.5)],ref_noassist))
    RES["fix2"]=res

if __name__=="__main__":
    stages=sys.argv[1:] or ["ldo","ref","bg_start","bg_ripple","drv"]
    for s in stages: globals()[s]()
    path=f"{HERE}/results.json"; old={}
    if os.path.exists(path): old=json.load(open(path))
    old.update(RES); json.dump(old,open(path,"w"),indent=1)
    print("wrote",path)
