#!/usr/bin/env python3
"""Mission102 BG on-chip SC notch + DEM, NO external cap.
Topology: 3-cap charge-averaging SC notch. Cs1..3 sample vref at the
middles of the 3 DEM phases (T/6, T/2, 5T/6; fdem=25.6kHz=Fs/32),
then share charge with on-chip hold cap Ch -> vout, updated 1x/DEM
period. Sum of 3 samples spaced T/3 cancels every ripple harmonic
except multiples of 3 (notch zeros at fdem, 2fdem, 4fdem...).
Real TG switches (charge injection/feedthrough included), ideal
clock PULSE sources (clock gen owed). Flicker (DC-500Hz) passes
with gain ~1: notch fixes DEM ripple, NOT flicker.
Schematic only, no push, production HOLD, <=105C."""
import subprocess,re,json,math,pathlib,concurrent.futures,os,sys
import numpy as np
M=pathlib.Path(__file__).resolve().parent.parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
PDK=str(pathlib.Path.home()/"workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in("decks","logs","raw","results"):(M/d).mkdir(exist_ok=True)
T=1/25600.0
def run_deck(name,deck,timeout=900):
    (M/f"decks/{name}.spice").write_text(deck)
    env=dict(os.environ);env["OMP_NUM_THREADS"]="1"
    try:
        r=subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],capture_output=True,text=True,timeout=timeout,env=env)
        out=r.stdout+r.stderr
    except subprocess.TimeoutExpired:out="TIMEOUT"
    (M/f"logs/{name}.log").write_text(out);return out
def prints(out):return{k:float(v)for k,v in re.findall(r'([@\w.()\[\]]+)\s*=\s*([-+.0-9eE]+)',out)}
LOADS="""Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1 par=1
"""
NODESET=(".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 "
 "v(xdac.vr)=1.216 v(xdac.gp)=2.4 v(xdac.na)=0.67 v(xdac.nb)=0.67 v(xdac.gn)=0.67 "
 "v(xdac.gnb)=0.67 v(xdac.nbc)=1.53 v(xdac.gpc)=1.70 v(xdac.tail)=0.35 v(xdac.dl)=2.5 "
 "v(xptat.na)=0.67 v(xptat.nb)=0.67 v(xptat.gn)=0.67 v(xptat.gnb)=0.67 v(xptat.nbc)=1.53\n")
def dac(code,prefix,nb):
    pins=" ".join(f"{prefix}{i} {prefix}b{i}" for i in range(nb));vs=""
    for i in range(nb):
        b=(code>>i)&1;vs+=f"V{prefix}{i} {prefix}{i} 0 {3.3*b}\nV{prefix}b{i} {prefix}b{i} 0 {3.3*(1-b)}\n"
    return pins,vs
def dem_phases():
    pw=T/3+200e-9
    return (f"Vph1 ph1 0 PULSE(0 3.3 {T/3+200e-9:.6g} 5n 5n {2*T/3-400e-9:.6g} {T:.6g})\n"
            f"Vph2 ph2 0 PULSE(3.3 0 {T/3:.6g} 5n 5n {pw:.6g} {T:.6g})\n"
            f"Vph3 ph3 0 PULSE(3.3 0 {2*T/3:.6g} 5n 5n {pw:.6g} {T:.6g})\n")
def pulse(name,node,start,width,hi=3.3,edge=2e-9):
    # high pulse starting at start (mod T), repeating every T; ngspice
    # PULSE delay>0 holds initial value until delay
    return f"V{name} {node} 0 PULSE(0 {hi} {start:.6g} {edge:.6g} {edge:.6g} {width:.6g} {T:.6g})\n"
def pulseb(name,node,start,width,edge=2e-9):
    return f"V{name} {node} 0 PULSE(3.3 0 {start:.6g} {edge:.6g} {edge:.6g} {width:.6g} {T:.6g})\n"
def tg(name,a,b,clk,clkb,wn=2,wp=4):
    return (f"X{name}n {a} {clk} {b} 0 nfet_03v3 w={wn}u l=0.5u m=1 par=1\n"
            f"X{name}p {a} {clkb} {b} vdd pfet_03v3 w={wp}u l=0.5u m=1 par=1\n")
def sc_notch(cs_p,ch_p,skew_s=0.0,cs_mismatch=(0,0,0),wn=2,wp=4,sample_w=6e-6,edge=2e-9,dummy=False):
    """cs/ch in pF. Sample windows centred T/6,T/2,5T/6 (+skew on s2),
    share window [T-3.5us, T-0.5us]."""
    s=""
    for i in(1,2,3):
        c=cs_p*(1+cs_mismatch[i-1])
        s+=f"Cs{i} cs{i} 0 {c}p\n"
        s+=tg(f"smp{i}","vref",f"cs{i}",f"cks{i}",f"cksb{i}",wn,wp)
        s+=tg(f"shr{i}",f"cs{i}","vnotch","cksh","ckshb",wn,wp)
        if dummy:
            s+=tg(f"dsmp{i}",f"cs{i}",f"cs{i}",f"cksb{i}",f"cks{i}",max(wn/2,0.5),max(wp/2,1))
            s+=tg(f"dshr{i}","vnotch","vnotch","ckshb","cksh",max(wn/2,0.5),max(wp/2,1))
        mid=(2*i-1)*T/6+(skew_s if i==2 else 0)
        s+=pulse(f"cks{i}",f"cks{i}",mid-sample_w/2,sample_w,edge=edge)
        s+=pulseb(f"cksb{i}",f"cksb{i}",mid-sample_w/2,sample_w,edge=edge)
    s+=f"Chold vnotch 0 {ch_p}p\n"
    s+=pulse("cksh","cksh",T-3.5e-6,3e-6,edge=edge)
    s+=pulseb("ckshb","ckshb",T-3.5e-6,3e-6,edge=edge)
    s+=".ic v(vnotch)=1.207 v(cs1)=1.207 v(cs2)=1.207 v(cs3)=1.207\n"
    return s
def buffer(inp="vnotch",cdec_p=20,load="",riso="3k"):
    """Existing buf_ota102 follower (ref_buf102.spice: ref_buf buf_ota WLx4 + mnf2 m8->9 offset trim) + Riso
    3k, feedback at load node, on-chip decap. ~13uA + bias overhead."""
    return (f"Xbgen vdd 0 pb_tail pb_fold nb_cascn bias_gen_buf\n"
      f"Rpb pb_tail 0 2.55meg\nRnb2 vdd pb_fold 2.55meg\n"
      f"Xbuf {inp} vout vbuf_b vdd 0 pb_tail pb_fold nb_cascn buf_ota102\n"
      f"Riso vbuf_b vout {riso}\nCdec vout 0 {cdec_p}p\nRload vout 0 100meg\n"+load)
def adc_load():
    # 1.5p cap switched vout<->0.77V at 819.2kHz: ~0.65pC/cycle dump
    Ta=1/819200.0
    return ("Cadc adcn 0 1.5p\n"
      +tg("adca","vout","adcn","ckadc","ckadcb",2,4)
      +tg("adcb","vcm77","adcn","ckadcb","ckadc",2,4)
      +"Vcm77 vcm77 0 0.77\n"
      +f"Vckadc ckadc 0 PULSE(0 3.3 0 1n 1n {Ta/2:.6g} {Ta:.6g})\n"
      +f"Vckadcb ckadcb 0 PULSE(3.3 0 0 1n 1n {Ta/2:.6g} {Ta:.6g})\n")
def deck(name,extra,cvref_p,temp=27,corner="typical",ncyc=28):
    cp,cvs=dac(128,"s",8);tp,tvs=dac(32,"t",6)
    bjt="bjt_typical" if corner=="typical" else f"bjt_{corner}"
    res="res_typical" if corner=="typical" else f"res_{corner}"
    mim="mimcap_typical" if corner=="typical" else f"mimcap_{corner}"
    inc="".join(f".include {M}/src/{f}\n" for f in
        ["bg090_ptat_dac.spice","bg102_core.spice","bg099_hys.spice",
         "bg099_chop.spice","bg094_dac_wide.spice","por091.spice","ref_buf102.spice"])
    tstop=ncyc*T;step=100e-9
    ctl=(f".control\nop\nprint v(vref) i(vdd)\ntran {step:.6g} {tstop:.6g} 0 {step:.6g}\n"
         f"wrdata {M}/raw/tran_{name}.csv v(vref) v(vout) v(xbg.nt1) v(xbg.nt2) v(vnotch)\n.endc\n.end\n")
    return(f"m102_{name}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n"
     f".param sw_stat_global=0\n.param fnoicor=1\n"
     f".lib {PDK}/sm141064.ngspice {corner}\n.lib {PDK}/sm141064.ngspice {bjt}\n"
     f".lib {PDK}/sm141064.ngspice {res}\n.lib {PDK}/sm141064.ngspice {mim}\n"
     f".options temp={temp} itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n{inc}"
     f"Vdd vdd 0 3.3 AC 1\nXbg vdd 0 vref ibp ibn icp1 icn2 ph1 ph2 ph3 bg102_core\n"
     +dem_phases()+f"Cnt1 xbg.nt1 0 20p\nCnt2 xbg.nt2 0 20p\n"+LOADS
     +f"Rref vref 0 100meg\nCvref vref 0 {cvref_p}p\n"
     +f"Xdac vdd 0 vref {cp} bg094_dac_wide standw=10.5u outw=6u rzlen=33u cgplen=160u\n{cvs}"
     +f"Xptat vdd 0 vref xbg.pg xbg.vbc {tp} bg090_ptat standk=3.7\n{tvs}"
     +NODESET+extra+ctl)
def analyse(name,out,ncyc=28):
    vals=prints(out);csv=M/f"raw/tran_{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:return dict(fail=out[-300:])
    a=np.loadtxt(csv);t=a[:,0];m=t>(ncyc-14)*T
    r=dict(vref_op=vals.get("v(vref)"),idd_uA=abs(vals.get("i(vdd)",0))*1e6)
    for i,node in enumerate(("vref","vout","nt1","nt2","vnotch")):
        x=a[m,1+2*i];r[node+"_mean"]=float(np.mean(x))
        r[node+"_pp_uV"]=float((np.max(x)-np.min(x))*1e6)
        r[node+"_rmsdev_uV"]=float(np.std(x)*1e6)
    # per-cycle vout mean over last 10 cycles: update step / cycle spread
    cm=[]
    for k in range(ncyc-10,ncyc):
        mm=(t>=k*T)&(t<(k+1)*T);cm.append(float(np.mean(a[mm,3])))
    r["vout_cycle_mean_spread_uV"]=float((max(cm)-min(cm))*1e6)
    r["vout_mean_shift_uV"]=float((r["vout_mean"]-r["vref_op"])*1e6)
    r["vnotch_minus_vrefmean_uV"]=float((r["vnotch_mean"]-r["vref_mean"])*1e6)
    r["vout_minus_vnotch_uV"]=float((r["vout_mean"]-r["vnotch_mean"])*1e6)
    ph=(t[m]%T)*1e6;hold=ph<34
    for i,node in enumerate(("vref","vout","nt1","nt2","vnotch")):
        x=a[m,1+2*i][hold];r[node+"_hold_pp_uV"]=float((np.max(x)-np.min(x))*1e6)
        r[node+"_hold_rmsdev_uV"]=float(np.std(x)*1e6)
    return r
def job(spec):
    name,extra,cv=spec[0],spec[1],spec[2]
    kw=spec[3] if len(spec)>3 else {}
    out=run_deck(name,deck(name,extra,cv,**kw))
    return name,analyse(name,out,kw.get("ncyc",28))
def buf_noise_job(spec):
    name,corner,temp=spec
    bjt="bjt_typical" if corner=="typical" else f"bjt_{corner}"
    deck=(f"m102_{name}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n"
     f".param sw_stat_global=0\n.param fnoicor=1\n.lib {PDK}/sm141064.ngspice {corner}\n"
     f".lib {PDK}/sm141064.ngspice {bjt}\n.lib {PDK}/sm141064.ngspice res_typical\n"
     f".lib {PDK}/sm141064.ngspice mimcap_typical\n.options temp={temp} itl1=500\n"
     f".include {M}/src/ref_buf102.spice\nVdd vdd 0 3.3 AC 1\nVin vnotch 0 1.2074 AC 0\n"
     +buffer()+f".control\nop\nprint v(vout) i(vdd)\nnoise v(vout) Vdd dec 25 0.1 10meg\n"
     f"setplot noise1\nwrdata {M}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=run_deck(name,deck);vals=prints(out)
    a=np.loadtxt(M/f"raw/{name}.csv");f,psd=a[:,0],a[:,1]**2
    integ=lambda lo,hi:float(np.sqrt(np.trapz(psd[(f>=lo)&(f<=hi)],f[(f>=lo)&(f<=hi)]))*1e6)
    return name,dict(vout=vals.get("v(vout)"),offset_uV=(vals.get("v(vout)",0)-1.2074)*1e6,
      idd_uA=abs(vals.get("i(vdd)",0))*1e6,noise_0p1_500_uV=integ(0.1,500),
      noise_0p1_10k_uV=integ(0.1,10000),
      psd1_nV=float(np.sqrt(psd[np.argmin(np.abs(f-1))])*1e9))
def main():
    plain_vout="Rvout vref vout 1\nRvnotch vref vnotch 1\nCload vout 0 2p\nRload vout 0 100meg\n"
    specs=[
      ("anchor_ext470",plain_vout,470),
      ("noext_cv0",plain_vout,0.001),
      ("noext_cv20p",plain_vout,20),
      ("rc_r5k_c20p_passive","Riso vref vout 5k\nRvnotch vref vnotch 1\nChold vout 0 20p\nCload vout 0 2p\nRload vout 0 100meg\n.ic v(vout)=1.207\n",0.001),
      ("sc_passive_cs2_ch20",sc_notch(2,20)+"Rvout vnotch vout 1\nCload vout 0 2p\nRload vout 0 100meg\n",0.001),
      ("buf_only",buffer("vref")+"Rvnotch vref vnotch 1\n",0.001),
      ("sc_buf_cs2_ch20",sc_notch(2,20)+buffer(),0.001),
      ("sc_buf_cs1_ch10",sc_notch(1,10)+buffer(),0.001),
      ("sc_buf_cs5_ch20",sc_notch(5,20)+buffer(),0.001),
      ("sc_buf_cs2_ch10",sc_notch(2,10)+buffer(),0.001),
      ("sc_buf_cs2_ch20_cv20",sc_notch(2,20)+buffer(),20),
      ("sc_buf_cs2_ch20_bigsw",sc_notch(2,20,wn=5,wp=10)+buffer(),0.001),
      ("sc_buf_cs2_ch20_smallsw",sc_notch(2,20,wn=1,wp=2)+buffer(),0.001),
      ("sc_buf_cs2_ch20_narrow",sc_notch(2,20,sample_w=1e-6)+buffer(),0.001),
      ("sc_buf_cs2_ch20_mis1pc",sc_notch(2,20,cs_mismatch=(0.01,-0.01,0.005))+buffer(),0.001),
      ("sc_buf_cs2_ch20_skew500n",sc_notch(2,20,skew_s=500e-9)+buffer(),0.001),
      ("sc_buf_cs2_ch20_skew2u",sc_notch(2,20,skew_s=2e-6)+buffer(),0.001),
      ("sc_buf_cs2_ch20_load1u",sc_notch(2,20)+buffer(load="Iload vout 0 1u\n"),0.001),
      ("sc_buf_cs2_ch20_load5u",sc_notch(2,20)+buffer(load="Iload vout 0 5u\n"),0.001),
      ("sc_buf_cs2_ch20_adc",sc_notch(2,20)+buffer(load=adc_load()),0.001),
      ("sc_buf_cs2_ch47",sc_notch(2,47)+buffer(),0.001),
      ("sc_buf_cs2_ch20_slowedge",sc_notch(2,20,edge=50e-9)+buffer(),0.001),
      ("sc_buf_cs2_ch20_dummy",sc_notch(2,20,dummy=True)+buffer(),0.001),
      ("sc_buf_cs2_ch20_cdec47_riso10k",sc_notch(2,20)+buffer(cdec_p=47,riso="10k"),0.001),
      ("sc_buf_cs2_ch20_ss105",sc_notch(2,20)+buffer(),0.001,dict(temp=105,corner="ss")),
      ("sc_buf_cs2_ch20_ffm40",sc_notch(2,20)+buffer(),0.001,dict(temp=-40,corner="ff")),
    ]
    if len(sys.argv)>1 and sys.argv[1]=="final":
        specs=[
          ("sc_buf_cs2_ch20_dummy_smallsw",sc_notch(2,20,dummy=True,wn=1,wp=2)+buffer(),0.001),
          ("sc_buf_cs5_ch20_dummy",sc_notch(5,20,dummy=True)+buffer(),0.001),
          ("sc_buf_cs2_ch20_dummy_cdec47",sc_notch(2,20,dummy=True)+buffer(cdec_p=47,riso="10k"),0.001),
          ("sc_buf_cs2_ch20_dummy_ss105",sc_notch(2,20,dummy=True)+buffer(),0.001,dict(temp=105,corner="ss")),
          ("sc_buf_cs2_ch20_dummy_ffm40",sc_notch(2,20,dummy=True)+buffer(),0.001,dict(temp=-40,corner="ff")),
          ("sc_buf_cs2_ch20_dummy_load1u",sc_notch(2,20,dummy=True)+buffer(load="Iload vout 0 1u\n"),0.001),
          ("sc_buf_cs2_ch20_dummy_mis1pc",sc_notch(2,20,dummy=True,cs_mismatch=(0.01,-0.01,0.005))+buffer(),0.001),
        ]
    if len(sys.argv)>1 and sys.argv[1]=="corners":
        specs=[
          ("sc_buf_cs5_ch20_dummy_ss105",sc_notch(5,20,dummy=True)+buffer(),0.001,dict(temp=105,corner="ss",ncyc=80)),
          ("sc_buf_cs5_ch20_dummy_ffm40",sc_notch(5,20,dummy=True)+buffer(),0.001,dict(temp=-40,corner="ff",ncyc=80)),
          ("sc_buf_cs2_ch20_dummy_ffm40_long",sc_notch(2,20,dummy=True)+buffer(),0.001,dict(temp=-40,corner="ff",ncyc=80)),
        ]
    if len(sys.argv)>1 and sys.argv[1]=="probe":
        specs=[s for s in specs if s[0] in("noext_cv0","sc_buf_cs2_ch20","buf_only")]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        res=dict(ex.map(job,specs))
    for n,r in res.items():print("TRAN",n,json.dumps(r),flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        noise=dict(ex.map(buf_noise_job,[("buf102_noise_tt27","typical",27),
            ("buf102_noise_ss105","ss",105),("buf102_noise_ffm40","ff",-40)]))
    for n,r in noise.items():print("BUFNOISE",n,json.dumps(r),flush=True)
    if len(sys.argv)>1 and sys.argv[1] in("final","corners") and (M/"results/results102.json").exists():
        prev=json.load(open(M/"results/results102.json"));prev["tran"].update(res);res=prev["tran"]
    json.dump(dict(tran=res,buf_noise=noise),open(M/"results/results102.json","w"),indent=1)
    print("MISSION102_DONE")
if __name__=="__main__":main()
