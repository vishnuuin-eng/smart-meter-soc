#!/usr/bin/env python3
"""Mission103 flicker budget freeze + fix candidates.
GF180 3.3V schematic only, no push, production HOLD, layout gated, <=105C.
BG: Mission102 core (DEM+WL2+SC notch buffer) anchor; W&L scaling
candidates; servo-chop candidate (input+branch swap, fchop=fdem=25.6k,
synchronous with DEM so SC notch zeros cancel chop ripple).
Static noise decks = switches frozen (ngspice no PNoise [U]); dynamic
residuals are [E] from measured PSD at fdem + contributor shares.
PGA: static-plateau PSD + fold_residual (Mission096 method).
System: budget freeze arithmetic + SNDR/energy proof [E] on measured PSD.
Labels [M] measured [E] model/arithmetic [U] unqualified.
"""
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
def integ(csv,col,lo,hi):
    a=np.loadtxt(csv);f,psd=a[:,0],a[:,col]**2;m=(f>=lo)&(f<=hi)
    return float(np.sqrt(np.trapz(psd[m],f[m]))*1e6)
def psd_amp(csv,col,f0):
    a=np.loadtxt(csv);f=a[:,0];return float(a[np.argmin(abs(f-f0)),col]*1e6)  # uV/rtHz

# ---------- BG variant generation ----------
MIR=re.compile(r'^X(mp|mc)[1236789]\b')
SERVO=re.compile(r'^X(stail|sin[12]|sfd[12]|snc[12]|spref|spout|spc[12])\b')
BIAS=re.compile(r'^X(mvb[12]|mnb[12]|mn[012]|mnc[12])\b')
def scale_line(ln,s):
    def rep(m):return f"{m.group(1)}={float(m.group(2))*s:g}u"
    return re.sub(r'\b(w|l)=([0-9.]+)u',rep,ln)
def bg_variant(name,s_mir=1.0,s_servo=1.0,s_bias=1.0,chop=False,s_sin=1.0,s_fold=1.0,s_tail=1.0):
    v=(M/"src/bg102_core.spice").read_text()
    v=v.replace(".subckt bg102_core",f".subckt bg103_{name}")
    v=v.replace(".ends bg102_core",f".ends bg103_{name}")
    if chop:
        # servo chop: sin gates via input swap TG; snd branches via branch swap NMOS
        v=v.replace("Xsin1 snd1 nt2 stt stt","Xsin1 snd1 gsin1 stt stt")
        v=v.replace("Xsin2 snd2 nt1 stt stt","Xsin2 snd2 gsin2 stt stt")
        v=v.replace("Xsnc1 sna nb snd1 snd1","Xsnc1 sna nb ssc1 ssc1")
        v=v.replace("Xsnc2 pgd nb snd2 snd2","Xsnc2 pgd nb ssc2 ssc2")
        v=v.replace(".subckt bg103_"+name+" vdd vss vref ibp ibn icp1 icn2 ph1 ph2 ph3",
                    ".subckt bg103_"+name+" vdd vss vref ibp ibn icp1 icn2 ph1 ph2 ph3 ch chb")
        sw="""* servo chop switches: phase ch=hi straight, chb=hi crossed
Xchi1n nt2 ch gsin1 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xchi1p nt2 chb gsin1 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xchi2n nt1 chb gsin1 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xchi2p nt1 ch gsin1 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xchi3n nt1 ch gsin2 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xchi3p nt1 chb gsin2 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xchi4n nt2 chb gsin2 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xchi4p nt2 ch gsin2 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xchb1n snd1 ch ssc1 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xchb2n snd2 chb ssc1 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xchb3n snd2 ch ssc2 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xchb4n snd1 chb ssc2 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xchd1 gsin1 chb gsin1 vss nfet_03v3 w=0.5u l=0.5u m=1 par=1
Xchd2 gsin2 chb gsin2 vss nfet_03v3 w=0.5u l=0.5u m=1 par=1
"""
        v=v.replace(".ends bg103_"+name,sw+f".ends bg103_{name}")
    out=[]
    for ln in v.splitlines():
        if ln.startswith("Xstail") and s_tail!=1:
            ln=ln.replace("w={tailw}",f"w={7*s_tail:g}u")
        elif ln.startswith("Xstail") and s_sin!=1 and s_servo==1:
            ln=ln.replace("w={tailw}",f"w={7*s_sin:g}u")
        elif re.match(r'^Xsin[12]\b',ln) and s_sin!=1:ln=scale_line(ln,s_sin)
        elif re.match(r'^X(sfd|snc)[12]\b',ln) and s_fold!=1:ln=scale_line(ln,s_fold)
        elif MIR.match(ln) and s_mir!=1:ln=scale_line(ln,s_mir)
        elif ln.startswith("Xstail") and s_servo!=1:
            ln=scale_line(ln.replace("w={tailw}",f"w={7*s_servo:g}u"),s_servo)
            ln=ln.replace(f"w={7*s_servo*s_servo:g}u",f"w={7*s_servo:g}u")
        elif SERVO.match(ln) and s_servo!=1:ln=scale_line(ln,s_servo)
        elif BIAS.match(ln) and s_bias!=1:ln=scale_line(ln,s_bias)
        out.append(ln)
    (M/f"src/bg103_{name}.spice").write_text("\n".join(out)+"\n")
    return chop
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
def bg_head(name):
    cp,cvs=dac(128,"s",8);tp,tvs=dac(32,"t",6)
    inc="".join(f".include {M}/src/{f}\n" for f in
        ["bg090_ptat_dac.spice",f"bg103_{name}.spice","bg099_hys.spice",
         "bg099_chop.spice","bg094_dac_wide.spice","por091.spice","ref_buf102.spice"])
    return cp,cvs,tp,tvs,inc
def bg_noise_job(spec):
    name=spec[0];kw=dict(spec[1]);extra=kw.pop("extra","");chop=bg_variant(name,**kw)
    cp,cvs,tp,tvs,inc=bg_head(name)
    pins="ph1 ph2 ph3 ch chb" if chop else "ph1 ph2 ph3"
    phases="Vph1 ph1 0 0\nVph2 ph2 0 3.3\nVph3 ph3 0 3.3\n"
    if chop:phases+="Vch ch 0 3.3\nVchb chb 0 0\n"
    deck=(f"m103_bg_{name}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n"
      f".param sw_stat_global=0\n.param fnoicor=1\n.lib {PDK}/sm141064.ngspice typical\n"
      f".lib {PDK}/sm141064.ngspice bjt_typical\n.lib {PDK}/sm141064.ngspice res_typical\n"
      f".lib {PDK}/sm141064.ngspice mimcap_typical\n"
      f".options temp=27 itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n{extra}{inc}"
      f"Vdd vdd 0 3.3 AC 1\nXbg vdd 0 vref ibp ibn icp1 icn2 {pins} bg103_{name}\n{phases}"
      f"Cnt1 xbg.nt1 0 20p\nCnt2 xbg.nt2 0 20p\n"+LOADS+
      f"Rref vref 0 100meg\nCvref vref 0 47p\n"
      f"Xdac vdd 0 vref {cp} bg094_dac_wide standw=10.5u outw=6u rzlen=33u cgplen=160u\n{cvs}"
      f"Xptat vdd 0 vref xbg.pg xbg.vbc {tp} bg090_ptat standk=3.7\n{tvs}"+NODESET+
      f".control\nop\nprint v(vref) i(vdd) v(xbg.nt1) v(xbg.nt2) v(xbg.pg)\n"
      f"noise v(vref) Vdd dec 25 0.1 1meg\nsetplot noise1\n"
      f"wrdata {M}/raw/bg_{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=run_deck(f"bg_{name}",deck);vals=prints(out);csv=M/f"raw/bg_{name}.csv"
    if not csv.exists():return name,dict(fail=out[-300:])
    return name,dict(integ_0p1_500_uV=integ(csv,1,0.1,500),integ_1_500_uV=integ(csv,1,1,500),
        integ_10_500_uV=integ(csv,1,10,500),psd_amp_25k6_uVrtHz=psd_amp(csv,1,25600),
        psd_amp_102k_uVrtHz=psd_amp(csv,1,102400),psd_amp_1_uVrtHz=psd_amp(csv,1,1),
        vref=vals.get("v(vref)"),idd_uA=abs(vals.get("i(vdd)",0))*1e6,
        nt1=vals.get("v(xbg.nt1)"),nt2=vals.get("v(xbg.nt2)"),pg=vals.get("v(xbg.pg)"))

# ---------- buffer noise variants ----------
def buf_variant(s):
    v=(M/"src/ref_buf102.spice").read_text()
    # scale only buf_ota102 devices (first subckt)
    head,rest=v.split(".ends buf_ota",1);out=[]
    for ln in head.splitlines():
        if ln.startswith("X") and "w=" in ln:ln=scale_line(ln,s)
        out.append(ln)
    name=f"buf_s{s:g}".replace(".","p")
    txt="\n".join(out)+f"\n.ends buf103_{name}"+rest
    txt=txt.replace(".subckt buf_ota102",f".subckt buf103_{name}")
    (M/f"src/ref_{name}.spice").write_text(txt);return name
def buf_job(s):
    name=buf_variant(s)
    deck=(f"m103_{name}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n"
     f".param sw_stat_global=0\n.param fnoicor=1\n.lib {PDK}/sm141064.ngspice typical\n"
     f".lib {PDK}/sm141064.ngspice bjt_typical\n.lib {PDK}/sm141064.ngspice res_typical\n"
     f".lib {PDK}/sm141064.ngspice mimcap_typical\n.options temp=27 itl1=500\n"
     f".include {M}/src/ref_{name}.spice\nVdd vdd 0 3.3 AC 1\nVin vnotch 0 1.2074 AC 0\n"
     f"Xbgen vdd 0 pb_tail pb_fold nb_cascn bias_gen_buf\nRpb pb_tail 0 2.55meg\n"
     f"Rnb2 vdd pb_fold 2.55meg\nXbuf vnotch vout vbuf_b vdd 0 pb_tail pb_fold nb_cascn buf103_{name}\n"
     f"Riso vbuf_b vout 3k\nCdec vout 0 20p\nRload vout 0 100meg\n"
     f".control\nop\nprint v(vout) i(vdd)\nnoise v(vout) Vdd dec 25 0.1 10meg\n"
     f"setplot noise1\nwrdata {M}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=run_deck(name,deck);vals=prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists():return name,dict(fail=out[-300:])
    return name,dict(integ_0p1_500_uV=integ(csv,1,0.1,500),vout=vals.get("v(vout)"),
        offset_uV=(vals.get("v(vout)",0)-1.2074)*1e6,idd_uA=abs(vals.get("i(vdd)",0))*1e6)

# ---------- PGA static noise + fold ----------
def fold_residual(f,psd,fc=409600.0):
    fb=np.linspace(1,500,200);sb=np.zeros_like(fb)
    for k in(1,3,5,7):
        w=8/(math.pi**2*k**2)
        sb+=w*(np.interp(k*fc+fb,f,psd)+np.interp(k*fc-fb,f,psd))/2
    return float(np.sqrt(np.trapz(sb,fb))*1e6)
def pga_job(spec):
    name,groups,wsw=spec
    t=(M/"src/pga_template.spice").read_text()
    t=t.replace("w=10u l=2u m=24 par=24","w=10u l=2u m=48 par=48")  # 096 input m48
    t=t.replace("w=0.3u l=0.5u",f"w={wsw}u l=0.5u")
    t=t.replace("Rf out inn 16k","Rf out inn 16186")
    if "input" in groups:
        t=t.replace("w=10u l=2u m=48 par=48","w=20u l=4u m=48 par=48")
        t=t.replace("Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=2u m=8 par=8",
                    "Xmp1 nd1a g1 nt nt pfet_03v3 w=20u l=4u m=8 par=8")
        t=t.replace("Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=2u m=8 par=8",
                    "Xmp2 nd2a g2 nt nt pfet_03v3 w=20u l=4u m=8 par=8")
    if "mir" in groups:
        t=re.sub(r'(Xmp(ref|out|c1|c2) .*?pfet_03v3 )w=10u l=2u',r'\1w=20u l=4u',t)
    t=t.replace(t.splitlines()[0],f"m103_pga_{name}",1)
    t=t.replace(".options",".param fnoicor=1\n.options",1)
    # ss105 corner as Mission100 (template default ss? keep template, set temp via options replace)
    t=re.sub(r'Vchop chop 0 PULSE\(.*\)','Vchop chop 0 3.6',t)
    t=re.sub(r'Vchopb chop_b 0 PULSE\(.*\)','Vchopb chop_b 0 0',t)
    t=re.sub(r'Vchbr chbr 0 PULSE\(.*\)','Vchbr chbr 0 1.6',t)
    t=re.sub(r'Vchbrb chbr_b 0 PULSE\(.*\)','Vchbrb chbr_b 0 0',t)
    t=t.replace("Vin vin 0 1.45","Vin vin 0 1.45 ac 1")
    t=re.sub(r'\.ic .*\n','',t)
    t=re.sub(r'\.tran .*?\n\.control\nrun\nset filetype=ascii\nwrite .*?\n\.endc',
        f".control\nop\nprint v(out) i(vdd)\nnoise v(out) Vin dec 20 0.1 3meg\n"
        f"setplot noise1\nwrdata {M}/raw/pga_{name}.txt frequency onoise_spectrum inoise_spectrum\n.endc",
        t,flags=re.S)
    out=run_deck(f"pga_{name}",t);vals=prints(out);csv=M/f"raw/pga_{name}.txt"
    if not csv.exists():return name,dict(fail=out[-300:])
    a=np.loadtxt(csv);f=a[:,0];ino=a[:,-1]**2
    return name,dict(integ_0p1_500_uV=float(np.sqrt(np.trapz(ino[(f>=0.1)&(f<=500)],f[(f>=0.1)&(f<=500)]))*1e6),
        fold_409k_uV=fold_residual(f,ino,409600),fold_819k_uV=fold_residual(f,ino,819200),
        vout=vals.get("v(out)"),idd_mA=abs(vals.get("i(vdd)",0))*1e3)

# ---------- BG tran: DEM+notch+buffer, anchor vs chop vs wl4 ----------
def dem_phases():
    pw=T/3+200e-9
    return(f"Vph1 ph1 0 PULSE(0 3.3 {T/3+200e-9:.6g} 5n 5n {2*T/3-400e-9:.6g} {T:.6g})\n"
           f"Vph2 ph2 0 PULSE(3.3 0 {T/3:.6g} 5n 5n {pw:.6g} {T:.6g})\n"
           f"Vph3 ph3 0 PULSE(3.3 0 {2*T/3:.6g} 5n 5n {pw:.6g} {T:.6g})\n")
def pulse(name,node,start,width,hi=3.3):
    return f"V{name} {node} 0 PULSE(0 {hi} {start:.6g} 2n 2n {width:.6g} {T:.6g})\n"
def pulseb(name,node,start,width):
    return f"V{name} {node} 0 PULSE(3.3 0 {start:.6g} 2n 2n {width:.6g} {T:.6g})\n"
def tg(name,a,b,clk,clkb,wn=2,wp=4):
    return(f"X{name}n {a} {clk} {b} 0 nfet_03v3 w={wn}u l=0.5u m=1 par=1\n"
           f"X{name}p {a} {clkb} {b} vdd pfet_03v3 w={wp}u l=0.5u m=1 par=1\n")
def sc_notch():
    s=""
    for i in(1,2,3):
        s+=f"Cs{i} cs{i} 0 5p\n"+tg(f"smp{i}","vref",f"cs{i}",f"cks{i}",f"cksb{i}")
        s+=tg(f"shr{i}",f"cs{i}","vnotch","cksh","ckshb")
        s+=tg(f"dsmp{i}",f"cs{i}",f"cs{i}",f"cksb{i}",f"cks{i}",1,2)
        s+=tg(f"dshr{i}","vnotch","vnotch","ckshb","cksh",1,2)
        mid=(2*i-1)*T/6
        s+=pulse(f"cks{i}",f"cks{i}",mid-3e-6,6e-6)+pulseb(f"cksb{i}",f"cksb{i}",mid-3e-6,6e-6)
    s+="Chold vnotch 0 20p\n"+pulse("cksh","cksh",T-3.5e-6,3e-6)+pulseb("ckshb","ckshb",T-3.5e-6,3e-6)
    s+=".ic v(vnotch)=1.207 v(cs1)=1.207 v(cs2)=1.207 v(cs3)=1.207\n"
    return s
def tran_job(spec):
    name,kw,buf_s=spec;chop=bg_variant(name,**kw);bname=buf_variant(buf_s)
    cp,cvs,tp,tvs,inc=bg_head(name)
    inc=inc.replace("ref_buf102.spice",f"ref_{bname}.spice")
    pins="ph1 ph2 ph3 ch chb" if chop else "ph1 ph2 ph3"
    clocks=dem_phases()
    if chop:  # transitions T/4,3T/4: >3us from notch sample middles
        clocks+=pulse("ch","ch",T/4,T/2)+pulseb("chb","chb",T/4,T/2)
    extra=sc_notch()+(f"Xbgen vdd 0 pb_tail pb_fold nb_cascn bias_gen_buf\n"
      f"Rpb pb_tail 0 2.55meg\nRnb2 vdd pb_fold 2.55meg\n"
      f"Xbuf vnotch vout vbuf_b vdd 0 pb_tail pb_fold nb_cascn buf103_{bname}\n"
      f"Riso vbuf_b vout 3k\nCdec vout 0 20p\nRload vout 0 100meg\n")
    ncyc=28
    deck=(f"m103_tran_{name}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n"
      f".param sw_stat_global=0\n.param fnoicor=1\n.lib {PDK}/sm141064.ngspice typical\n"
      f".lib {PDK}/sm141064.ngspice bjt_typical\n.lib {PDK}/sm141064.ngspice res_typical\n"
      f".lib {PDK}/sm141064.ngspice mimcap_typical\n"
      f".options temp=27 itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n{inc}"
      f"Vdd vdd 0 3.3 AC 1\nXbg vdd 0 vref ibp ibn icp1 icn2 {pins} bg103_{name}\n{clocks}"
      f"Cnt1 xbg.nt1 0 20p\nCnt2 xbg.nt2 0 20p\n"+LOADS+
      f"Rref vref 0 100meg\nCvref vref 0 0.001p\n"
      f"Xdac vdd 0 vref {cp} bg094_dac_wide standw=10.5u outw=6u rzlen=33u cgplen=160u\n{cvs}"
      f"Xptat vdd 0 vref xbg.pg xbg.vbc {tp} bg090_ptat standk=3.7\n{tvs}"+NODESET+extra+
      f".control\nop\nprint v(vref) i(vdd)\ntran 100n {ncyc*T:.6g} 0 100n\n"
      f"wrdata {M}/raw/tran_{name}.csv v(vref) v(vout) v(xbg.nt1) v(xbg.nt2) v(vnotch)\n.endc\n.end\n")
    out=run_deck(f"tran_{name}",deck);vals=prints(out);csv=M/f"raw/tran_{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:return name,dict(fail=out[-300:])
    a=np.loadtxt(csv);t=a[:,0];m=t>(ncyc-14)*T;r=dict(vref_op=vals.get("v(vref)"),
        idd_uA=abs(vals.get("i(vdd)",0))*1e6)
    for i,node in enumerate(("vref","vout","nt1","nt2","vnotch")):
        x=a[m,1+2*i];r[node+"_mean"]=float(np.mean(x))
        r[node+"_pp_uV"]=float((np.max(x)-np.min(x))*1e6)
        r[node+"_rmsdev_uV"]=float(np.std(x)*1e6)
    r["vout_mean_shift_uV"]=float((r["vout_mean"]-r["vref_op"])*1e6)
    return name,r

def main():
    mode=sys.argv[1] if len(sys.argv)>1 else "all"
    res={}
    if mode in("all","noise"):
        bg_specs=[("anchor",dict()),("wl3",dict(s_mir=1.5,s_servo=1.5)),
          ("wl4",dict(s_mir=2.0,s_servo=2.0)),("wl6",dict(s_mir=3.0,s_servo=3.0)),
          ("wl4all",dict(s_mir=2.0,s_servo=2.0,s_bias=2.0)),
          ("chop",dict(chop=True)),("wl3chop",dict(s_mir=1.5,s_servo=1.5,chop=True)),
          ("mir15",dict(s_mir=1.5)),("mir2",dict(s_mir=2.0)),
          ("servo15",dict(s_servo=1.5)),("sin15",dict(s_sin=1.5)),
          ("fold15",dict(s_fold=1.5)),("mir15chop",dict(s_mir=1.5,chop=True)),
          ("anchor_pfetoff",dict(extra=".param pfet_03v3_noia=1\n")),
          ("anchor_nfetoff",dict(extra=".param nfet_03v3_noia=1\n")),
          ("anchor_mosoff",dict(extra=".param pfet_03v3_noia=1\n.param nfet_03v3_noia=1\n")),
          ("mir15_pfetoff",dict(s_mir=1.5,extra=".param pfet_03v3_noia=1\n")),
          ("mir15_nfetoff",dict(s_mir=1.5,extra=".param nfet_03v3_noia=1\n")),
          ("tail15",dict(s_tail=1.5)),("tail2",dict(s_tail=2.0)),
          ("sin15mir15",dict(s_sin=1.5,s_mir=1.5)),
          ("sin15mir15chop",dict(s_sin=1.5,s_mir=1.5,chop=True)),
          ("wl4chop",dict(s_mir=2.0,s_servo=2.0,chop=True)),
          ("wl6chop",dict(s_mir=3.0,s_servo=3.0,chop=True)),
          ("anchor_f0",dict(extra=".param fnoicor=0\n"))]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            res["bg_noise"]=dict(ex.map(bg_noise_job,bg_specs))
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
            res["buf_noise"]=dict(ex.map(buf_job,[1.0,2.0,4.0]))
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            res["pga_noise"]=dict(ex.map(pga_job,[("base",(),1.25),
                ("inmir_s2",("input","mir"),1.25),("inmir_s2_w15",("input","mir"),1.5),
                ("base_w10",(),1.0),("base_w15",(),1.5),("base_w175",(),1.75),("base_w20",(),2.0)]))
    if mode in("all","tran"):
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            res["tran"]=dict(ex.map(tran_job,[("anchor",dict(),1.0),
                ("wl4",dict(s_mir=2.0,s_servo=2.0),1.0),
                ("chop",dict(chop=True),1.0),
                ("mir15chop",dict(s_mir=1.5,chop=True),1.0),
                ("sin15mir15chop",dict(s_sin=1.5,s_mir=1.5,chop=True),1.0),
                ("wl6chop",dict(s_mir=3.0,s_servo=3.0,chop=True),1.0)]))
    if (M/"results/results103.json").exists() and mode!="all":
        prev=json.load(open(M/"results/results103.json"));prev.update(res);res=prev
    json.dump(res,open(M/"results/results103.json","w"),indent=1)
    for k,v in res.items():
        for n,r in v.items():print(k,n,json.dumps(r),flush=True)
    print("MISSION103_DONE")
if __name__=="__main__":main()
