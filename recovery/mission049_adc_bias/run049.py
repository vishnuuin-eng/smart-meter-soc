#!/usr/bin/env python3
"""Mission049 ADC integrators + bias + refbuf/LDO. Local only.
ngspice-42 GF180MCU. All decks/logs/raw in this dir. Honest labels in CHECKPOINT."""
import json, math, os, re, statistics, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__))
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
T=1.220703125e-6
CORN={"tt27":("typical","res_typical",27,3.3),"ss105":("ss","res_ss",105,3.0),
"ssm40":("ss","res_ss",-40,3.0),"ff105":("ff","res_ff",105,3.6),"ffm40":("ff","res_ff",-40,3.6)}
RES={}
def hdr(corn,mm=0):
    lib,res,temp,vdd=CORN[corn]
    return (f"m049 {corn}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mm}\n"
      f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice {res}\n"
      f".options temp={temp}\n.include {HERE}/blocks049.spice\n")
def run(name,deck):
    open(f"{HERE}/decks/{name}.spice","w").write(deck)
    r=subprocess.run(["/home/hatch/workspace/tools/ngspice/bin/ngspice","-b",f"{HERE}/decks/{name}.spice"],capture_output=True,text=True,timeout=600)
    out=r.stdout+r.stderr
    open(f"{HERE}/logs/{name}.log","w").write(out)
    if "Error" in out or "error" in out.lower().split("no. of data rows")[0][-2000:]:
        pass
    return out
def wr(name,deck,vecs):
    if os.environ.get("CACHE") and os.path.exists(f"{HERE}/raw/{name}.csv") and not name.startswith("mc_"):
        rows=[]
        for line in open(f"{HERE}/raw/{name}.csv"):
            p=[float(x) for x in line.split()]
            rows.append([p[0]]+[p[2*i+1] for i in range(len(vecs))])
        return rows
    d=deck+f".control\nrun\nset filetype=ascii\nwrdata {HERE}/raw/{name}.csv {' '.join(vecs)}\n.endc\n.end\n"
    run(name,d)
    rows=[]
    for line in open(f"{HERE}/raw/{name}.csv"):
        p=[float(x) for x in line.split()]
        rows.append([p[0]]+[p[2*i+1] for i in range(len(vecs))])
    return rows
def at(rows,t,col=1):
    return min(rows,key=lambda r:abs(r[0]-t))[col]
def opvals(name,deck,exprs):
    d=deck+".control\nop\nprint "+" ".join(exprs)+"\n.endc\n.end\n"
    out=run(name,d); vals={}
    for e in exprs:
        m=re.search(re.escape(e)+r"\s*=\s*([-\d.eE+]+)",out)
        vals[e]=float(m.group(1)) if m else None
    return vals

def ota_ac():
    res={}
    for corn in CORN:
        vdd=CORN[corn][3]
        deck=hdr(corn)+f"""Vdd vdd 0 {vdd}
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
Vin inp 0 DC 1.65 AC 1
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cl out 0 3p
.ac dec 50 10 500meg
"""
        rows=wr(f"ota_ac_{corn}",deck,["v(out)"])
        # wrdata complex: re,im pairs handled poorly; use mag via separate? redo with vm/vp
        deck2=deck
        rows=wr(f"ota_ac_{corn}",deck2,["vm(out)","vp(out)"])
        # loop gain T=out/inp follower; A=T/(1-T) approx mag only report UGB/PM of T
        ugb=pm=gain=None
        gain=20*math.log10(rows[0][1]/(1-rows[0][1])) if rows[0][1]<1 else None
        for i in range(1,len(rows)):
            if rows[i-1][1]>=0.7071>rows[i][1]: pass
            if rows[i-1][1]>=0.5>rows[i][1] and ugb is None:
                # |T|=0.5 => |A|=1 approx
                ugb=rows[i][0]; pm=180+rows[i][2]*180/math.pi if abs(rows[i][2])<10 else 180+rows[i][2]
        res[corn]={"gain_dB_est":gain,"ugb_MHz_T05":ugb/1e6 if ugb else None,"pm_deg_T":pm}
        print(corn,res[corn])
    RES["ota_ac"]=res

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
def int_deck(corn,which,vin,vdac_mode):
    vdd=CORN[corn][3]
    cs,cf=(2,4) if which==1 else (0.25,1)
    if vdac_mode=="alt":
        vd=f"Vdac vdac 0 PULSE(2.05 1.25 0 1n 1n {T} {2*T})\n"
    elif vdac_mode=="vcm": vd="Vdac vdac 0 1.65\n"
    deck=hdr(corn)+f"""Vdd vdd 0 {vdd}
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
Vcm vcm 0 1.65
Vin vin 0 {vin}
{vd}{clocks(vdd)}Xota vcm n out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cs ns nb {cs}p
Cd nd nb {cs}p
Cf out n {cf}p
Cl out 0 1p
Xs1 ns vin phi1 phi1b vdd 0 tg049
Xs2 ns vcm phi2 phi2b vdd 0 tg049
Xs3 nd vdac phi1 phi1b vdd 0 tg049
Xs4 nd vcm phi2 phi2b vdd 0 tg049
Xs5 nb vcm phi1e phi1eb vdd 0 tg049
Xs6 nb n phi2e phi2eb vdd 0 tg049
Xsrst out n rst rstb vdd 0 tg049
.tran 2n 14u
"""
    return deck
def analyze_int(rows):
    # settled = end of phi1 (held), residual = phi2end - next phi1end
    settled=[at(rows,k*T+530e-9) for k in range(3,10)]
    phi2end=[at(rows,k*T+1140e-9) for k in range(3,9)]
    steps=[settled[i+1]-settled[i] for i in range(len(settled)-1)]
    dead=[at(rows,k*T+1210e-9) for k in range(3,9)]
    resid=[phi2end[i]-dead[i] for i in range(len(phi2end))]
    return settled,steps,resid
def integrators():
    res={}
    cases=[(1,1.851,"alt","int1_201m"),(1,1.810,"alt","int1_pga160m"),(1,1.65,"vcm","int1_offset"),
           (2,2.10,"alt","int2_x450m"),(2,1.65,"vcm","int2_offset")]
    jobs=[(corn,which,vin,mode,tag) for corn in CORN for which,vin,mode,tag in cases]
    def one(job):
        corn,which,vin,mode,tag=job
        if True:
            name=f"{tag}_{corn}"
            rows=wr(name,int_deck(corn,which,vin,mode),["v(out)","i(vdd)"])
            settled,steps,resid=analyze_int(rows)
            idd=statistics.mean([r[2] for r in rows if r[0]>5e-6])
            if mode=="alt":
                # steps alternate +,- : coeff from (s_even - s_odd)/(2*0.8?) solve a,b
                # s+ = a*(vin-1.65)+b*0.4 ; s- = a*(vin-1.65)-b*0.4 (sign per charge conv, verify)
                sp=statistics.mean(steps[0::2]); sm=statistics.mean(steps[1::2])
                a=(sp+sm)/(2*(vin-1.65)); b=(sp-sm)/0.8
                entry={"step_plus_mV":sp*1e3,"step_minus_mV":sm*1e3,"a_coeff":a,"b_coeff":b,
                       "resid_max_uV":max(abs(x) for x in resid)*1e6,"idd_mA":-idd*1e3,
                       "out_range":[min(settled),max(settled)]}
            else:
                entry={"drift_mV_per_cycle":statistics.mean(steps)*1e3,
                       "resid_max_uV":max(abs(x) for x in resid)*1e6,"idd_mA":-idd*1e3}
            print(name,entry); return name,entry
    with ThreadPoolExecutor(max_workers=5) as ex:
        for name,entry in ex.map(one,jobs): res[name]=entry
    RES["integrators"]=res

def cascade():
    res={}
    for corn in ["tt27","ss105","ffm40"]:
        vdd=CORN[corn][3]
        deck=hdr(corn)+f"""Vdd vdd 0 {vdd}
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
Vcm vcm 0 1.65
Vin vin 0 1.851
Vdac vdac 0 PULSE(2.05 1.25 0 1n 1n {T} {2*T})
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
Xt1 ns2 out1 phi1 phi1b vdd 0 tg049
Xt2 ns2 vcm phi2 phi2b vdd 0 tg049
Xt3 nd2 vdac phi1 phi1b vdd 0 tg049
Xt4 nd2 vcm phi2 phi2b vdd 0 tg049
Xt5 nb2 vcm phi1e phi1eb vdd 0 tg049
Xt6 nb2 n2 phi2e phi2eb vdd 0 tg049
Xr2 out2 n2 rst rstb vdd 0 tg049
.tran 2n 14u
"""
        rows=wr(f"cascade_{corn}",deck,["v(out1)","v(out2)","i(vdd)"])
        s1=[at(rows,k*T+530e-9,1) for k in range(3,10)]
        s2=[at(rows,k*T+530e-9,2) for k in range(3,10)]
        r2=[at(rows,k*T+1140e-9,2)-s2[i+1] for i,k in enumerate(range(3,9))]
        # out1 droop during phi1 sampling: phi1 start vs end
        droop=[at(rows,k*T+530e-9,1)-at(rows,(k-1)*T+1210e-9,1) for k in range(4,9)]
        e={"out1_range":[min(s1),max(s1)],"out2_range":[min(s2),max(s2)],
           "out2_steps_mV":[round((s2[i+1]-s2[i])*1e3,2) for i in range(6)],
           "out2_resid_max_uV":max(abs(x) for x in r2)*1e6,
           "out1_phi1_droop_mV":[round(x*1e3,3) for x in droop],
           "idd_mA":-statistics.mean([r[3] for r in rows if r[0]>5e-6])*1e3}
        res[corn]=e; print("cascade",corn,e)
    RES["cascade"]=res

def bias_deck(corn,variant="bias049",kscale=1,mm=0):
    vdd=CORN[corn][3]
    return hdr(corn,mm)+f"""Vdd vdd 0 {vdd}
Xbias vdd 0 pb_tail pb_fold nb_cascn {variant} kscale={kscale}
VsenT vdd vt 0
Xtail_d nt pb_tail vt vt pfet_03v3 w=10u l=1.0u m=24 par=24
Vnt nt 0 1.9
VsenF vf vfd 0
Xfold_d vfd pb_fold 0 0 nfet_03v3 w=10u l=6u m=8 par=8
Vvf vf 0 1.0
Xota1 vcm1 out1 out1 vdd 0 pb_tail pb_fold nb_cascn ota_I
Xota2 vcm1 out2 out2 vdd 0 pb_tail pb_fold nb_cascn ota_I
Vcm1 vcm1 0 1.65
Cl1 out1 0 3p
Cl2 out2 0 3p
"""
def bias():
    res={}
    for corn in CORN:
        for var,ks,tag in [("bias049",1,"bg"),("bias049",0.8,"bg_m20"),("bias049",1.2,"bg_p20"),("bias049_r",1,"resfed")]:
            v=opvals(f"bias_{tag}_{corn}",bias_deck(corn,var,ks),
                     ["v(pb_tail)","v(pb_fold)","v(nb_cascn)","i(vsent)","i(vsenf)","i(vdd)","v(out1)"])
            e={"pb_tail":v["v(pb_tail)"],"pb_fold":v["v(pb_fold)"],"nb_cascn":v["v(nb_cascn)"],
               "Itail_uA":-v["i(vsent)"]*1e6 if v["i(vsent)"] else None,
               "Ifold_uA":abs(v["i(vsenf)"])*1e6 if v["i(vsenf)"] else None,
               "Idd_total_uA":-v["i(vdd)"]*1e6 if v["i(vdd)"] else None,"vos1_mV":(v["v(out1)"]-1.65)*1e3 if v["v(out1)"] else None}
            res[f"{tag}_{corn}"]=e; print(f"bias {tag} {corn}",e)
    # startup ramps
    for corn,ramp in [("tt27","20u"),("ss105","20u"),("ssm40","1u"),("ff105","1u")]:
        vdd=CORN[corn][3]
        deck=hdr(corn)+f"""Vdd vdd 0 PWL(0 0 {ramp} {vdd} 200u {vdd})
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
Xota1 vcm1 out1 out1 vdd 0 pb_tail pb_fold nb_cascn ota_I
Vcm1 vcm1 0 PWL(0 0 {ramp} 1.65 200u 1.65)
Cl1 out1 0 3p
.tran 100n 200u
"""
        rows=wr(f"bias_start_{corn}_{ramp}",deck,["v(pb_tail)","v(out1)","i(vdd)"])
        final=rows[-1][1]
        t90=next((r[0] for r in rows if abs(r[1]-final)<0.1*abs(final)),None)
        e={"pb_tail_final":final,"t_settle10pct_us":t90*1e6 if t90 else None,
           "out1_final":rows[-1][2],"idd_final_uA":-rows[-1][3]*1e6,
           "idd_peak_uA":-min(r[3] for r in rows)*1e6}
        res[f"start_{corn}_{ramp}"]=e; print("start",corn,ramp,e)
    RES["bias"]=res

def refbuf():
    res={}
    variants=[]
    for cdec in [60]:
        variants.append((f"divider_c{cdec}","divider",cdec,{}))
    for ks in [1,0.5,0.25]:
        for cdec in [10,30]:
            variants.append((f"follower_k{ks}_c{cdec}","follower",cdec,{"ks":ks}))
    for isink in [30,100]:
        for cc in [1,2,5]:
            for cdec in [10,30]:
                variants.append((f"boost_i{isink}_cc{cc}_c{cdec}","boost",cdec,{"isink":isink,"cc":cc}))
    jobs=[]
    for corn in ["tt27","ss105"]:
        for tag,kind,cdec,kw in variants:
            if corn!="tt27" and tag not in ("divider_c60","follower_k0.5_c30","boost_i30_cc2_c10","boost_i30_cc2_c30","boost_i100_cc2_c10"): continue
            for vk,pol in [(2.45,"up"),(0.85,"dn")]:
                if corn!="tt27" and pol=="dn": continue
                jobs.append((corn,tag,kind,cdec,kw,vk,pol))
    def one(job):
        corn,tag,kind,cdec,kw,vk,pol=job
        vdd=CORN[corn][3]
        if True:
            if True:
                if kind=="divider":
                    core=f"Rth vsrc out 5.7k\nVsrc vsrc 0 1.65\n"
                elif kind=="follower":
                    core=f"""Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={kw['ks']}
Vin inp 0 1.65
Xbuf inp out out vdd 0 pb_tail pb_fold nb_cascn ota_I
"""
                else:
                    core=f"""Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=0.25
Vin inp 0 1.65
Xbuf inp out vdd 0 pb_tail pb_fold nb_cascn refbuf_b cc={kw['cc']}p isink={kw['isink']}u
"""
                deck=hdr(corn)+f"""Vdd vdd 0 {vdd}
{core}Cdec out 0 {cdec}p
Ck vk 0 1p
.ic v(vk)={vk} v(out)=1.65
Sk vk out kick 0 swmod
.model swmod sw(vt=1.65 vh=0.1 ron=20 roff=1g)
Vkick kick 0 PULSE(0 {vdd} 1u 1n 1n 5u 20u)
.tran 1n 4u
"""
                name=f"refbuf_{tag}_{corn}_{pol}"
                rows=wr(name,deck,["v(out)","i(vdd)"])
                seg=[r for r in rows if r[0]>=1e-6]
                e={"peak_err_mV":(max(seg,key=lambda r:abs(r[1]-1.65))[1]-1.65)*1e3,
                   "err_381ns_mV":(at(rows,1.381e-6)-1.65)*1e3,
                   "err_534ns_mV":(at(rows,1.534e-6)-1.65)*1e3,
                   "err_1us_mV":(at(rows,2e-6)-1.65)*1e3,
                   "idd_uA":-statistics.mean([r[2] for r in rows if r[0]<0.9e-6])*1e6}
                print("refbuf",tag,corn,pol,e); return f"{tag}_{corn}_{pol}",e
    with ThreadPoolExecutor(max_workers=5) as ex:
        for k,e in ex.map(one,jobs): res[k]=e
    RES["refbuf"]=res

def ldo():
    res={}
    for corn in CORN:
        vdd=CORN[corn][3]
        for iload in [0.1,1,5]:
            deck=hdr(corn)+f"""Vdd vdd 0 {vdd}
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=0.25
Vref vref 0 1.216
Xldo vref out vdd 0 pb_tail pb_fold nb_cascn ldo049
Iload out 0 {iload}m
Cout out 0 1n
"""
            v=opvals(f"ldo_{corn}_{iload}m",deck,["v(out)","i(vdd)"])
            e={"vout":v["v(out)"],"idd_mA":-v["i(vdd)"]*1e3 if v["i(vdd)"] else None}
            res[f"{corn}_{iload}mA"]=e; print("ldo",corn,iload,e)
    # dropout tt load5m
    for vdd in [2.6,2.7,2.8,3.0]:
        deck=hdr("tt27")+f"""Vdd vdd 0 {vdd}
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=0.25
Vref vref 0 1.216
Xldo vref out vdd 0 pb_tail pb_fold nb_cascn ldo049
Iload out 0 5m
Cout out 0 1n
"""
        v=opvals(f"ldo_dropout_{vdd}",deck,["v(out)"])
        res[f"dropout_vdd{vdd}"]={"vout":v["v(out)"]}; print("dropout",vdd,v)
    # PSRR AC + load step stability variants
    for corn in ["tt27","ss105"]:
        vdd=CORN[corn][3]
        deck=hdr(corn)+f"""Vdd vdd 0 DC {vdd} AC 1
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=0.25
Vref vref 0 1.216
Xldo vref out vdd 0 pb_tail pb_fold nb_cascn ldo049
Iload out 0 1m
Cout out 0 1n
.ac dec 20 10 100meg
"""
        rows=wr(f"ldo_psrr_{corn}",deck,["vm(out)"])
        def psrr(f):
            r=min(rows,key=lambda x:abs(x[0]-f)); return -20*math.log10(r[1]) if r[1]>0 else None
        e={"psrr_100Hz_dB":psrr(100),"psrr_10k_dB":psrr(1e4),"psrr_819k_dB":psrr(819200),
           "psrr_peak_min_dB":min(-20*math.log10(r[1]) for r in rows if r[1]>0)}
        res[f"psrr_{corn}"]=e; print("psrr",corn,e)
    for cout in [0.1,1,10]:
        for cc in [2,5,10]:
            deck=hdr("ss105")+f"""Vdd vdd 0 3.0
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=0.25
Vref vref 0 1.216
Xldo vref out vdd 0 pb_tail pb_fold nb_cascn ldo049 cc={cc}p
Iload out 0 PULSE(0.1m 5m 5u 100n 100n 20u 50u)
Cout out 0 {cout}n
Dclamp 0 out dmod
.model dmod d(is=1e-14)
.tran 10n 40u
"""
            rows=wr(f"ldo_step_cout{cout}n_cc{cc}p",deck,["v(out)"])
            pre=at(rows,4.9e-6); seg=[r for r in rows if r[0]>=5e-6]
            final=statistics.mean([r[1] for r in rows if r[0]>35e-6])
            e={"pre":pre,"final":final,"min":min(r[1] for r in seg),"max":max(r[1] for r in seg),
               "err_2us_mV":(at(rows,7e-6)-final)*1e3,"err_10us_mV":(at(rows,15e-6)-final)*1e3}
            res[f"step_cout{cout}n_cc{cc}p_ss105"]=e; print("ldostep",cout,cc,e)
    RES["ldo"]=res

def mc_one(args):
    kind,corn,idx=args
    if kind=="int1":
        deck=int_deck(corn,1,1.851,"alt").replace("sw_stat_mismatch=0","sw_stat_mismatch=1")
        # offset needs separate deck; encode both: alt gives coeff, drift via mean step
        rows=wr(f"mc_int1_{corn}_{idx}",deck,["v(out)"])
        settled,steps,resid=analyze_int(rows)
        sp=statistics.mean(steps[0::2]); sm=statistics.mean(steps[1::2])
        return (kind,corn,{"a":(sp+sm)/(2*0.201),"b":(sp-sm)/0.8,
                "vos_eff_mV":((sp+sm)/2-0.5*0.201)*1e3/0.5,
                "resid_uV":max(abs(x) for x in resid)*1e6})
    else:
        deck=bias_deck(corn,mm=1)
        v=opvals(f"mc_bias_{corn}_{idx}",deck,["i(vsent)","i(vsenf)","v(out1)","i(vdd)"])
        return (kind,corn,{"Itail_uA":-v["i(vsent)"]*1e6,"Ifold_uA":abs(v["i(vsenf)"])*1e6,
                "vos_mV":(v["v(out1)"]-1.65)*1e3,"idd_uA":-v["i(vdd)"]*1e6})
def mc():
    jobs=[("int1","tt27",i) for i in range(15)]+[("int1","ss105",i) for i in range(11)]+\
         [("bias","tt27",i) for i in range(15)]+[("bias","ss105",i) for i in range(11)]
    with ThreadPoolExecutor(max_workers=6) as ex: out=list(ex.map(mc_one,jobs))
    res={}
    for kind,corn in [("int1","tt27"),("int1","ss105"),("bias","tt27"),("bias","ss105")]:
        vals=[v for k,c,v in out if k==kind and c==corn]
        summ={}
        for key in vals[0]:
            xs=[v[key] for v in vals]
            summ[key]={"n":len(xs),"mean":statistics.mean(xs),
                       "sigma":statistics.stdev(xs) if len(xs)>1 else 0,"min":min(xs),"max":max(xs)}
        res[f"{kind}_{corn}"]=summ; print("mc",kind,corn,summ)
    RES["mc"]=res

def ldo2():
    res={}
    for ks,cc,rz,cg in [(0.5,2,1,50),(0.5,5,1,50),(1,2,1,100),(0.25,2,1,50)]:
        for cout in [1,10]:
            deck=hdr("ss105")+f"""Vdd vdd 0 3.0
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={ks}
Vref vref 0 1.216
Xldo vref out vdd 0 pb_tail pb_fold nb_cascn ldo049b cc={cc}p rz={rz}k ibuf={cg}u
Iload out 0 PULSE(0.1m 5m 5u 100n 100n 20u 50u)
Cout out 0 {cout}n
Dclamp 0 out dmod
.model dmod d(is=1e-14)
.tran 10n 40u
"""
            # cg variant: gate cap needs internal node access - skip cg>0 via cc approx (labelled)
            rows=wr(f"ldo2_k{ks}_cc{cc}_rz{rz}_cg{cg}_cout{cout}n",deck,["v(out)"])
            pre=at(rows,4.9e-6); seg=[r for r in rows if r[0]>=5e-6]
            final=statistics.mean([r[1] for r in rows if r[0]>35e-6])
            e={"pre":pre,"final":final,"min":min(r[1] for r in seg),"max":max(r[1] for r in seg),
               "err_2us_mV":(at(rows,7e-6)-final)*1e3,"err_10us_mV":(at(rows,15e-6)-final)*1e3}
            res[f"k{ks}_cc{cc}_rz{rz}_cg{cg}_cout{cout}n"]=e; print("ldo2",ks,cc,rz,cout,e,flush=True)
    RES["ldo2"]=res

if __name__=="__main__":
    stages=sys.argv[1:] or ["ota_ac","integrators","cascade","bias","refbuf","ldo","mc"]
    for s in stages: globals()[s]()
    # merge with existing results
    path=f"{HERE}/results.json"; old={}
    if os.path.exists(path): old=json.load(open(path))
    old.update(RES); json.dump(old,open(path,"w"),indent=1)
    print("wrote",path)

