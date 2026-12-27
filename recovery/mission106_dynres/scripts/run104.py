#!/usr/bin/env python3
"""Mission104 flicker slice: (1) chopped buffer102 + 2-cap SC averaging
post-notch, (2) dual-core BG averaging circuit sim, (3) PGA w1.75 tran.
GF180 3.3V schematic only, layout gated, NO push, production HOLD, <=105C.
Reuse: Mission103 bg_variant/SC-notch/buffer decks, Mission102 buffer/
notch, Mission096 PGA transform/clockgen/driver/analysis (copied, adapted
to this dir so prior missions are not polluted; src/ holds copies).
Static noise = switches frozen (ngspice no PNoise [U]); dynamic flicker
residuals are [E] from measured PSD at fchop + contributor shares, as 103.
Labels [M] measured [E] model/arithmetic [U] unqualified.
Modes: anchor | buffer | dual | pga   (anchor first, verify vs 096/102/103)
"""
import subprocess,re,json,math,pathlib,concurrent.futures,os,sys,hashlib
import numpy as np
M=pathlib.Path(__file__).resolve().parent.parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
PDK=str(pathlib.Path.home()/"workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in("decks","logs","raw","results","src"):(M/d).mkdir(exist_ok=True)
T=1/25600.0
def run_deck(name,deck,timeout=1200):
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
    a=np.loadtxt(csv);f=a[:,0];return float(a[np.argmin(abs(f-f0)),col]*1e6)
def head(corner="typical",temp=27,extra=""):
    bjt="bjt_typical" if corner=="typical" else f"bjt_{corner}"
    res="res_typical" if corner=="typical" else f"res_{corner}"
    mim="mimcap_typical" if corner=="typical" else f"mimcap_{corner}"
    return (f".include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n"
      f".param sw_stat_global=0\n.param fnoicor=1\n"
      f".lib {PDK}/sm141064.ngspice {corner}\n.lib {PDK}/sm141064.ngspice {bjt}\n"
      f".lib {PDK}/sm141064.ngspice {res}\n.lib {PDK}/sm141064.ngspice {mim}\n"
      f".options temp={temp} itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n{extra}")

# ---------- BG variant (Mission103 bg_variant, sin15+mir15+chop chosen) ----------
MIR=re.compile(r'^X(mp|mc)[1236789]\b')
def scale_line(ln,s):
    return re.sub(r'\b(w|l)=([0-9.]+)u',lambda m:f"{m.group(1)}={float(m.group(2))*s:g}u",ln)
def bg_variant(name,s_mir=1.5,s_sin=1.5,chop=True):
    v=(M/"src/bg102_core.spice").read_text()
    v=v.replace(".subckt bg102_core",f".subckt bg104_{name}")
    v=v.replace(".ends bg102_core",f".ends bg104_{name}")
    if chop:
        v=v.replace("Xsin1 snd1 nt2 stt stt","Xsin1 snd1 gsin1 stt stt")
        v=v.replace("Xsin2 snd2 nt1 stt stt","Xsin2 snd2 gsin2 stt stt")
        v=v.replace("Xsnc1 sna nb snd1 snd1","Xsnc1 sna nb ssc1 ssc1")
        v=v.replace("Xsnc2 pgd nb snd2 snd2","Xsnc2 pgd nb ssc2 ssc2")
        v=v.replace(f".subckt bg104_{name} vdd vss vref ibp ibn icp1 icn2 ph1 ph2 ph3",
                    f".subckt bg104_{name} vdd vss vref ibp ibn icp1 icn2 ph1 ph2 ph3 ch chb")
        sw="""* servo chop switches (103): ch=hi straight, chb=hi crossed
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
        v=v.replace(f".ends bg104_{name}",sw+f".ends bg104_{name}")
    out=[]
    for ln in v.splitlines():
        if ln.startswith("Xstail") and s_sin!=1:
            ln=ln.replace("w={tailw}",f"w={7*s_sin:g}u")
        elif re.match(r'^Xsin[12]\b',ln) and s_sin!=1:ln=scale_line(ln,s_sin)
        elif MIR.match(ln) and s_mir!=1:ln=scale_line(ln,s_mir)
        out.append(ln)
    (M/f"src/bg104_{name}.spice").write_text("\n".join(out)+"\n")
    return chop
def dac(code,prefix,nb):
    pins=" ".join(f"{prefix}{i} {prefix}b{i}" for i in range(nb));vs=""
    for i in range(nb):
        b=(code>>i)&1;vs+=f"V{prefix}{i} {prefix}{i} 0 {3.3*b}\nV{prefix}b{i} {prefix}b{i} 0 {3.3*(1-b)}\n"
    return pins,vs
def loads(sfx):
    return (f"Vsibp{sfx} ibp{sfx} ibpx{sfx} 0\nVsicp{sfx} icp1{sfx} icp1x{sfx} 0\n"
      f"Vsibn{sfx} ibnx{sfx} ibn{sfx} 0\nVsicn{sfx} icn2x{sfx} icn2{sfx} 0\n"
      f"Xldp1{sfx} ibpx{sfx} ibpx{sfx} vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
      f"Xldp2{sfx} icp1x{sfx} icp1x{sfx} vdd vdd pfet_03v3 w=10u l=2u m=1 par=1\n"
      f"Xldn1{sfx} ibnx{sfx} ibnx{sfx} 0 0 nfet_03v3 w=10u l=2u m=1 par=1\n"
      f"Xldn2{sfx} icn2x{sfx} icn2x{sfx} 0 0 nfet_03v3 w=10u l=2u m=1 par=1\n")
def nodeset(sfx,vref):
    return (f".nodeset v({vref})=1.216 v(xbg{sfx}.nt1)=0.71 v(xbg{sfx}.nt2)=0.71 v(xbg{sfx}.pg)=2.36 "
      f"v(xdac{sfx}.vr)=1.216 v(xdac{sfx}.gp)=2.4 v(xdac{sfx}.na)=0.67 v(xdac{sfx}.nb)=0.67 "
      f"v(xdac{sfx}.gn)=0.67 v(xdac{sfx}.gnb)=0.67 v(xdac{sfx}.nbc)=1.53 v(xdac{sfx}.gpc)=1.70 "
      f"v(xdac{sfx}.tail)=0.35 v(xdac{sfx}.dl)=2.5 v(xptat{sfx}.na)=0.67 v(xptat{sfx}.nb)=0.67 "
      f"v(xptat{sfx}.gn)=0.67 v(xptat{sfx}.gnb)=0.67 v(xptat{sfx}.nbc)=1.53\n")
def bg_core_block(sfx,ph_pins,sch_pins):
    """One full core: bg104_sin15mir15chop + own wide DAC + own PTAT (duplicated)."""
    cp,cvs=dac(128,f"s{sfx}",8);tp,tvs=dac(32,f"t{sfx}",6)
    return (f"Xbg{sfx} vdd 0 vref{sfx} ibp{sfx} ibn{sfx} icp1{sfx} icn2{sfx} {ph_pins} {sch_pins} bg104_sin15mir15chop\n"
      f"Cnt1{sfx} xbg{sfx}.nt1 0 20p\nCnt2{sfx} xbg{sfx}.nt2 0 20p\n"+loads(sfx)+
      f"Rref{sfx} vref{sfx} 0 100meg\n"
      f"Xdac{sfx} vdd 0 vref{sfx} {cp} bg094_dac_wide standw=10.5u outw=6u rzlen=33u cgplen=160u\n{cvs}"
      f"Xptat{sfx} vdd 0 vref{sfx} xbg{sfx}.pg xbg{sfx}.vbc {tp} bg090_ptat standk=3.7\n{tvs}"
      +nodeset(sfx,f"vref{sfx}"))
BG_INC=lambda:"".join(f".include {M}/src/{f}\n" for f in
    ["bg090_ptat_dac.spice","bg104_sin15mir15chop.spice","bg099_hys.spice",
     "bg099_chop.spice","bg094_dac_wide.spice","por091.spice","ref_buf104.spice"])

# ---------- chopped buffer102 ----------
def buf104_src():
    v=(M/"src/ref_buf102.spice").read_text()
    head,rest=v.split(".ends buf_ota",1)
    h=head.replace(".subckt buf_ota102 inp inn out vdd vss pb_tail pb_fold nb_cascn",
                   ".subckt buf104_chop inp inn out vdd vss pb_tail pb_fold nb_cascn ch chb")
    h=h.replace("Xmp1 nd1 inp nt nt","Xmp1 d1 g1 nt nt")
    h=h.replace("Xmp2 nd2 inn nt nt","Xmp2 d2 g2 nt nt")
    assert "Xmp1 d1 g1" in h and "buf104_chop" in h
    sw="""* Mission104 chop: input TG swap (inp/inn->g1/g2) + fold NMOS swap
* (d1/d2->nd1/nd2), ch=hi straight. Chops input-pair offset/flicker;
* fold sinks, cascodes, mirror load are downstream of swap (not chopped).
Xbi1n inp ch g1 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xbi1p inp chb g1 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xbi2n inn chb g1 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xbi2p inn ch g1 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xbi3n inn ch g2 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xbi3p inn chb g2 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xbi4n inp chb g2 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xbi4p inp ch g2 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xbf1n d1 ch nd1 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xbf2n d2 chb nd1 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xbf3n d2 ch nd2 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xbf4n d1 chb nd2 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xbd1 g1 chb g1 vss nfet_03v3 w=0.5u l=0.5u m=1 par=1
Xbd2 g2 chb g2 vss nfet_03v3 w=0.5u l=0.5u m=1 par=1
.ends buf104_chop
"""
    # rest holds bias_gen_buf + ref_buf (ref_buf uses buf_ota: keep anchor too)
    anchor=head+"\n.ends buf_ota102\n"
    az="""* Mission104 AZ buffer: buf_ota102 + input offset-storage cap Caz20p.
* AZ phase (az=hi): inn=vnotch, g1 shorted to out -> Caz stores Vos.
* Drive phase (azb=hi): inn=out (follower), g1 floating on Caz.
* Cancels ALL OTA offset/flicker (input, fold, cascode, mirror).
.subckt buf104_az vnotch out outb vdd vss pb_tail pb_fold nb_cascn az azb
Caz vnotch g1 20p
Xota g1 inn outb vdd vss pb_tail pb_fold nb_cascn buf_ota102
Xazg1n g1 az out vss nfet_03v3 w=2u l=0.5u m=1 par=1
Xazg1p g1 azb out vdd pfet_03v3 w=4u l=0.5u m=1 par=1
Xazg1dn g1 azb g1 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xazg1dp g1 az g1 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xazin1n inn az vnotch vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xazin1p inn azb vnotch vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xazin2n inn azb out vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xazin2p inn az out vdd pfet_03v3 w=2u l=0.5u m=1 par=1
.ends buf104_az
"""
    # v2: symmetric branch + branch swap + output swap (chops input pair,
    # fold sinks, cascodes; mirror load/tail/bias-gen not chopped)
    h2=head
    for a,b in [("Xmnf2 nd2 pb_fold vss vss nfet_03v3 w=20u l=4u m=9",
                 "Xmnf2 d2 pb_fold vss vss nfet_03v3 w=20u l=4u m=5"),
                ("Xmnf1 nd1 pb_fold","Xmnf1 d1 pb_fold"),
                ("Xmnc2 out nb_cascn nd2 nd2 nfet_03v3 w=20u l=8u m=4",
                 "Xmnc2 e2 nb_cascn nd2 nd2 nfet_03v3 w=20u l=8u m=1"),
                ("Xmnc1 na nb_cascn nd1 nd1","Xmnc1 e1 nb_cascn nd1 nd1"),
                ("Xmpout no nb vdd vdd pfet_03v3 w=20u l=4u m=4",
                 "Xmpout no nb vdd vdd pfet_03v3 w=20u l=4u m=1"),
                ("Xmpc2 out na no no pfet_03v3 w=20u l=8u m=12",
                 "Xmpc2 out na no no pfet_03v3 w=20u l=8u m=3"),
                ("Xmp1 nd1 inp","Xmp1 d1 inp"),("Xmp2 nd2 inn","Xmp2 d2 inn")]:
        assert a in h2,a;h2=h2.replace(a,b)
    h2=h2.replace(".subckt buf_ota102 inp inn out vdd vss pb_tail pb_fold nb_cascn",
                  ".subckt buf104_chop2 inp inn out vdd vss pb_tail pb_fold nb_cascn ch chb")
    h2+="""* branch swap d1/d2->nd1/nd2 + output swap e1/e2->na/out, ch=hi straight
Xcb1n d1 ch nd1 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xcb2n d2 chb nd1 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xcb3n d2 ch nd2 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xcb4n d1 chb nd2 vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xco1n e1 ch na vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xco2n e2 chb na vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xco3n e2 ch out vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xco4n e1 chb out vss nfet_03v3 w=10u l=0.5u m=1 par=1
Xcbd1 d1 chb d1 vss nfet_03v3 w=5u l=0.5u m=1 par=1
Xcbd2 d2 chb d2 vss nfet_03v3 w=5u l=0.5u m=1 par=1
.ends buf104_chop2
"""
    (M/"src/ref_buf104.spice").write_text(
        "* Mission104: buf104_chop (chopped buf_ota102) + anchor buf_ota102 + bias_gen_buf\n"
        +h+sw+anchor+az+h2+rest)
def pulse(name,node,start,width,hi=3.3,per=None):
    return f"V{name} {node} 0 PULSE(0 {hi} {start:.6g} 2n 2n {width:.6g} {per or T:.6g})\n"
def pulseb(name,node,start,width,per=None):
    return f"V{name} {node} 0 PULSE(3.3 0 {start:.6g} 2n 2n {width:.6g} {per or T:.6g})\n"
def tg(name,a,b,clk,clkb,wn=2,wp=4):
    return (f"X{name}n {a} {clk} {b} 0 nfet_03v3 w={wn}u l=0.5u m=1 par=1\n"
            f"X{name}p {a} {clkb} {b} vdd pfet_03v3 w={wp}u l=0.5u m=1 par=1\n")
def dem_phases():
    pw=T/3+200e-9
    return (f"Vph1 ph1 0 PULSE(0 3.3 {T/3+200e-9:.6g} 5n 5n {2*T/3-400e-9:.6g} {T:.6g})\n"
            f"Vph2 ph2 0 PULSE(3.3 0 {T/3:.6g} 5n 5n {pw:.6g} {T:.6g})\n"
            f"Vph3 ph3 0 PULSE(3.3 0 {2*T/3:.6g} 5n 5n {pw:.6g} {T:.6g})\n")
def sc_notch(cores):
    """cores=[(vrefnode,tag)]; 3xCs5 per core sample DEM middles, share Ch20 vnotch."""
    s=""
    for vref,tag in cores:
        for i in(1,2,3):
            s+=f"Cs{tag}{i} cs{tag}{i} 0 5p\n"
            s+=tg(f"smp{tag}{i}",vref,f"cs{tag}{i}",f"cks{i}",f"cksb{i}")
            s+=tg(f"shr{tag}{i}",f"cs{tag}{i}","vnotch","cksh","ckshb")
            s+=tg(f"dsmp{tag}{i}",f"cs{tag}{i}",f"cs{tag}{i}",f"cksb{i}",f"cks{i}",1,2)
            s+=tg(f"dshr{tag}{i}","vnotch","vnotch","ckshb","cksh",1,2)
    for i in(1,2,3):
        mid=(2*i-1)*T/6
        s+=pulse(f"cks{i}",f"cks{i}",mid-3e-6,6e-6)+pulseb(f"cksb{i}",f"cksb{i}",mid-3e-6,6e-6)
    s+="Chold vnotch 0 20p\n"+pulse("cksh","cksh",T-3.5e-6,3e-6)+pulseb("ckshb","ckshb",T-3.5e-6,3e-6)
    s+=".ic v(vnotch)=1.207 "+" ".join(f"v(cs{tag}{i})=1.207" for _,tag in cores for i in(1,2,3))+"\n"
    return s
def chopped_buffer_chain(load="",cq_p=5,post_wn=2,post_wp=4):
    """vnotch -> chopped buffer (bch transitions 3T/8,7T/8) -> vbuf ->
    2-cap SC averaging post-notch (sample chop half middles T/8,5T/8,
    share 8.5-11.5us) -> vout passive Ch20. Cancels chopped offset ripple."""
    s=("Xbgen vdd 0 pb_tail pb_fold nb_cascn bias_gen_buf\n"
       "Rpb pb_tail 0 2.55meg\nRnb2 vdd pb_fold 2.55meg\n"
       "Xbuf vnotch vbuf vbuf_b vdd 0 pb_tail pb_fold nb_cascn bch bchb buf104_chop\n"
       "Riso vbuf_b vbuf 3k\nCdec vbuf 0 20p\n")
    s+=pulse("bch","bch",3*T/8,T/2)+pulseb("bchb","bchb",3*T/8,T/2)
    for i,mid in((1,T/8),(2,5*T/8)):
        s+=f"Cq{i} cq{i} 0 {cq_p}p\n"+tg(f"qsmp{i}","vbuf",f"cq{i}",f"ckq{i}",f"ckqb{i}",post_wn,post_wp)
        s+=tg(f"qshr{i}",f"cq{i}","vout","ckqh","ckqhb",post_wn,post_wp)
        s+=tg(f"dqsmp{i}",f"cq{i}",f"cq{i}",f"ckqb{i}",f"ckq{i}",max(post_wn/2,0.5),max(post_wp/2,1))
        s+=tg(f"dqshr{i}","vout","vout","ckqhb","ckqh",max(post_wn/2,0.5),max(post_wp/2,1))
        s+=pulse(f"ckq{i}",f"ckq{i}",mid-3e-6,6e-6)+pulseb(f"ckqb{i}",f"ckqb{i}",mid-3e-6,6e-6)
    s+="Chold2 vout 0 20p\n"+pulse("ckqh","ckqh",8.5e-6,3e-6)+pulseb("ckqhb","ckqhb",8.5e-6,3e-6)
    s+=".ic v(vbuf)=1.207 v(vout)=1.207 v(cq1)=1.207 v(cq2)=1.207\n"+load
    return s
def az_buffer_chain(load="Rload vout 0 100meg\n"):
    """vnotch -> AZ buffer (faz=51.2kHz, drive windows contain post-notch
    sample middles T/8,5T/8; DEM share falls in AZ phase) -> vbuf ->
    2-cap SC averaging post-notch -> vout passive Ch20."""
    s=("Xbgen vdd 0 pb_tail pb_fold nb_cascn bias_gen_buf\n"
       "Rpb pb_tail 0 2.55meg\nRnb2 vdd pb_fold 2.55meg\n"
       "Xbuf vnotch vbuf vbuf_b vdd 0 pb_tail pb_fold nb_cascn az azb buf104_az\n"
       "Riso vbuf_b vbuf 3k\nCdec vbuf 0 20p\n")
    s+=pulseb("az","az",1.8828e-6,T/4,per=T/2)+pulse("azb","azb",1.8828e-6,T/4,per=T/2)
    for i,mid in((1,T/8),(2,5*T/8)):
        s+=f"Cq{i} cq{i} 0 {cq_p}p\n"+tg(f"qsmp{i}","vbuf",f"cq{i}",f"ckq{i}",f"ckqb{i}",post_wn,post_wp)
        s+=tg(f"qshr{i}",f"cq{i}","vout","ckqh","ckqhb",post_wn,post_wp)
        s+=tg(f"dqsmp{i}",f"cq{i}",f"cq{i}",f"ckqb{i}",f"ckq{i}",max(post_wn/2,0.5),max(post_wp/2,1))
        s+=tg(f"dqshr{i}","vout","vout","ckqhb","ckqh",max(post_wn/2,0.5),max(post_wp/2,1))
        s+=pulse(f"ckq{i}",f"ckq{i}",mid-3e-6,6e-6)+pulseb(f"ckqb{i}",f"ckqb{i}",mid-3e-6,6e-6)
    s+="Chold2 vout 0 20p\n"+pulse("ckqh","ckqh",8.5e-6,3e-6)+pulseb("ckqhb","ckqhb",8.5e-6,3e-6)
    s+=".ic v(vbuf)=1.207 v(vout)=1.207 v(cq1)=1.207 v(cq2)=1.207 v(xbuf.g1)=1.207\n"+load
    return s
def chop2_buffer_chain(load="",cq_p=5,post_wn=2,post_wp=4):
    s=chopped_buffer_chain(load=load,cq_p=cq_p,post_wn=post_wn,post_wp=post_wp)
    return s.replace("buf104_chop","buf104_chop2")
def anchor_buffer_chain():
    return ("Xbgen vdd 0 pb_tail pb_fold nb_cascn bias_gen_buf\n"
       "Rpb pb_tail 0 2.55meg\nRnb2 vdd pb_fold 2.55meg\n"
       "Xbuf vnotch vbuf vbuf_b vdd 0 pb_tail pb_fold nb_cascn buf_ota102\n"
       "Riso vbuf_b vbuf 3k\nCdec vbuf 0 20p\nRvout vbuf vout 1\nRload vout 0 100meg\n")

# ---------- buffer jobs ----------
CORN={"tt27":("typical",27),"ss105":("ss",105),"ffm40":("ff",-40)}
def buf_scale_src():
    v=(M/"src/ref_buf102.spice").read_text();head,rest=v.split(".ends buf_ota",1)
    groups=dict(in2=("Xmp1","Xmp2"),mir2=("Xmpref","Xmpout","Xmpc1","Xmpc2"),
                fold2=("Xmnf1","Xmnf2"),casc2=("Xmnc1","Xmnc2"),tail2=("Xmtail",))
    out=[]
    for name,devs in groups.items():
        lines=[]
        for ln in head.splitlines():
            if any(ln.startswith(d+" ") for d in devs):ln=scale_line(ln,2.0)
            lines.append(ln)
        h="\n".join(lines).replace(".subckt buf_ota102",f".subckt buf104_{name}")
        out.append(h+f"\n.ends buf104_{name}\n")
    # symmetric output branch variant (mnf/mnc/mpout/mpc x1 both sides)
    h=head.replace("Xmnf2 nd2 pb_fold vss vss nfet_03v3 w=20u l=4u m=9",
                   "Xmnf2 nd2 pb_fold vss vss nfet_03v3 w=20u l=4u m=5")
    h=h.replace("Xmnc2 out nb_cascn nd2 nd2 nfet_03v3 w=20u l=8u m=4",
                "Xmnc2 out nb_cascn nd2 nd2 nfet_03v3 w=20u l=8u m=1")
    h=h.replace("Xmpout no nb vdd vdd pfet_03v3 w=20u l=4u m=4",
                "Xmpout no nb vdd vdd pfet_03v3 w=20u l=4u m=1")
    h=h.replace("Xmpc2 out na no no pfet_03v3 w=20u l=8u m=12",
                "Xmpc2 out na no no pfet_03v3 w=20u l=8u m=3")
    assert "Xmnf2 nd2 pb_fold vss vss nfet_03v3 w=20u l=4u m=5" in h
    out.append(h.replace(".subckt buf_ota102",".subckt buf104_sym")+"\n.ends buf104_sym\n")
    for nm,devs in dict(sym_mir2=("Xmpref","Xmpout","Xmpc1","Xmpc2"),
                        sym_tail2=("Xmtail",),sym_in2=("Xmp1","Xmp2")).items():
        lines=[scale_line(ln,2.0) if any(ln.startswith(d+" ") for d in devs) else ln
               for ln in h.splitlines()]
        out.append("\n".join(lines).replace(".subckt buf_ota102",f".subckt buf104_{nm}")
                   +f"\n.ends buf104_{nm}\n")
    # bias-gen W&Lx2 variant
    bgen=rest.split(".subckt bias_gen_buf")[1].split(".ends bias_gen_buf")[0]
    blines=[scale_line(ln,2.0) if ln.startswith("X") else ln for ln in bgen.splitlines()]
    out.append(".subckt bias_gen_buf2"+"\n".join(blines)+"\n.ends bias_gen_buf2\n")
    (M/"src/ref_buf104_scale.spice").write_text("\n".join(out)+rest)
def buf_noise_job(spec):
    name,kind,corner=spec;lib,temp=CORN[corner];extra=""
    if kind.endswith("pfetoff"):extra=".param pfet_03v3_noia=1\n"
    if kind.endswith("nfetoff"):extra=".param nfet_03v3_noia=1\n"
    if kind.endswith("mosoff"):extra=".param pfet_03v3_noia=1\n.param nfet_03v3_noia=1\n"
    if kind.startswith("sym_") and kind.split("_",1)[1] in("mir2","tail2","in2"):
        inst=f"Xbuf vnotch vout vbuf_b vdd 0 pb_tail pb_fold nb_cascn buf104_{kind}\n"
    elif kind=="sym_bias2":
        inst="Xbuf vnotch vout vbuf_b vdd 0 pb_tail pb_fold nb_cascn buf104_sym\n"
    elif kind.startswith("sym"):
        inst="Xbuf vnotch vout vbuf_b vdd 0 pb_tail pb_fold nb_cascn buf104_sym\n"
    elif kind in("in2","mir2","fold2","casc2","tail2"):
        inst=f"Xbuf vnotch vout vbuf_b vdd 0 pb_tail pb_fold nb_cascn buf104_{kind}\n"
    elif kind.startswith("chop2"):
        inst=("Xbuf vnotch vout vbuf_b vdd 0 pb_tail pb_fold nb_cascn ch chb buf104_chop2\n"
              "Vch ch 0 3.3\nVchb chb 0 0\n")
    elif kind.startswith("az"):
        inst=("Xbuf vnotch vout vbuf_b vdd 0 pb_tail pb_fold nb_cascn az azb buf104_az\n"
              "Vaz az 0 0\nVazb azb 0 3.3\n")
    elif kind.startswith("chop"):
        inst="Xbuf vnotch vout vbuf_b vdd 0 pb_tail pb_fold nb_cascn ch chb buf104_chop\nVch ch 0 3.3\nVchb chb 0 0\n"
    else:
        inst="Xbuf vnotch vout vbuf_b vdd 0 pb_tail pb_fold nb_cascn buf_ota102\n"
    deck=(f"m104_{name}\n"+head(lib,temp,extra)+f".include {M}/src/ref_buf104.spice\n.include {M}/src/ref_buf104_scale.spice\n"
      f"Vdd vdd 0 3.3 AC 1\nVin vnotch 0 1.2074 AC 0\n"
      f"Xbgen vdd 0 pb_tail pb_fold nb_cascn {'bias_gen_buf2' if kind=='sym_bias2' else 'bias_gen_buf'}\nRpb pb_tail 0 2.55meg\n"
      f"Rnb2 vdd pb_fold 2.55meg\n{inst}Riso vbuf_b vout 3k\nCdec vout 0 20p\nRload vout 0 100meg\n"
      f".control\nop\nprint v(vout) i(vdd) v(pb_tail) v(pb_fold) v(nb_cascn)\nnoise v(vout) Vdd dec 25 0.1 10meg\n"
      f"setplot noise1\nwrdata {M}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=run_deck(name,deck);vals=prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists():return name,dict(fail=out[-300:])
    return name,dict(kind=kind,corner=corner,integ_0p1_500_uV=integ(csv,1,0.1,500),
        psd_amp_25k6_uVrtHz=psd_amp(csv,1,25600),psd_amp_1_uVrtHz=psd_amp(csv,1,1),
        vout=vals.get("v(vout)"),offset_uV=(vals.get("v(vout)",0)-1.2074)*1e6,
        idd_uA=abs(vals.get("i(vdd)",0))*1e6)
def buf_tran_job(spec):
    name,kind,corner=spec;lib,temp=CORN[corner];ncyc=16
    chain=(chop2_buffer_chain(load="Rload vout 0 100meg\n") if kind=="chop2_load100m"
        else chop2_buffer_chain(load="Iload vout 0 1u\n") if kind=="chop2_load1u"
        else chop2_buffer_chain(post_wn=1,post_wp=2) if kind=="chop2_smallpost"
        else chop2_buffer_chain(cq_p=10,post_wn=1,post_wp=2) if kind=="chop2_cq10small"
        else chop2_buffer_chain() if kind=="chop2"
        else az_buffer_chain(load="Rload vout 0 100meg\nIload vout 0 1u\n") if kind=="az_load1u"
        else az_buffer_chain() if kind=="az"
        else chopped_buffer_chain() if kind=="chop" else anchor_buffer_chain())
    deck=(f"m104_{name}\n"+head(lib,temp)+f".include {M}/src/ref_buf104.spice\n"
      f"Vdd vdd 0 3.3\nVin vnotch 0 1.2074\n{chain}"
      f".control\nop\nprint v(vbuf) i(vdd)\ntran 50n {ncyc*T:.6g} 0 50n\n"
      f"wrdata {M}/raw/{name}.csv v(vbuf) v(vout) i(vdd)\n.endc\n.end\n")
    out=run_deck(name,deck);vals=prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:return name,dict(fail=out[-300:])
    a=np.loadtxt(csv);t=a[:,0];m=t>(ncyc-8)*T;r=dict(kind=kind,corner=corner,
        vbuf_op=vals.get("v(vbuf)"),idd_op_uA=abs(vals.get("i(vdd)",0))*1e6,
        idd_tran_uA=float(-np.mean(a[m,5])*1e6))
    for i,node in enumerate(("vbuf","vout")):
        x=a[m,1+2*i];r[node+"_mean"]=float(np.mean(x))
        r[node+"_pp_uV"]=float((np.max(x)-np.min(x))*1e6)
        r[node+"_rmsdev_uV"]=float(np.std(x)*1e6)
        r[node+"_offset_uV"]=float((np.mean(x)-1.2074)*1e6)
    ph=(t[m]%T)*1e6;hold=(ph<8)|(ph>12)
    x=a[m,3][hold];r["vout_hold_pp_uV"]=float((np.max(x)-np.min(x))*1e6)
    r["vout_hold_mean_offset_uV"]=float((np.mean(x)-1.2074)*1e6)
    return name,r

# ---------- BG single/dual jobs ----------
def bg_noise_job(spec):
    name,ncore=spec;bg_variant("sin15mir15chop")
    if ncore==1:
        body=bg_core_block("A","ph1 ph2 ph3","sch schb")+"CvrefA vrefA 0 47p\n"
        phases="Vph1 ph1 0 0\nVph2 ph2 0 3.3\nVph3 ph3 0 3.3\nVsch sch 0 3.3\nVschb schb 0 0\n"
        outnode="vrefA";pr="print v(vrefA) i(vdd) v(xbgA.nt1) v(xbgA.nt2) v(xbgA.pg)\n"
    else:
        # duplicated cores/DAC/PTAT; B DEM rotation offset (ph permuted),
        # B servo-chop opposite; static frozen identity-equivalent phases.
        body=(bg_core_block("A","ph1 ph2 ph3","sch schb")
              +bg_core_block("B","ph2 ph3 ph1","schb sch")
              +"CvrefA vrefA 0 47p\nCvrefB vrefB 0 47p\n"
              +"RavgA vrefA vavg 100k\nRavgB vrefB vavg 100k\nCvavg vavg 0 47p\nRavgload vavg 0 100meg\n")
        phases="Vph1 ph1 0 0\nVph2 ph2 0 3.3\nVph3 ph3 0 3.3\nVsch sch 0 3.3\nVschb schb 0 0\n"
        outnode="vavg";pr="print v(vrefA) v(vrefB) v(vavg) i(vdd)\n"
    deck=(f"m104_{name}\n"+head()+BG_INC()+f"Vdd vdd 0 3.3 AC 1\n{phases}{body}"
      f".control\nop\n{pr}noise v({outnode}) Vdd dec 25 0.1 1meg\nsetplot noise1\n"
      f"wrdata {M}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=run_deck(name,deck);vals=prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists():return name,dict(fail=out[-300:])
    r=dict(ncore=ncore,integ_0p1_500_uV=integ(csv,1,0.1,500),
        integ_1_500_uV=integ(csv,1,1,500),psd_amp_25k6_uVrtHz=psd_amp(csv,1,25600),
        psd_amp_1_uVrtHz=psd_amp(csv,1,1),idd_uA=abs(vals.get("i(vdd)",0))*1e6,
        vrefA=vals.get("v(vrefa)"),vrefB=vals.get("v(vrefb)"),vavg=vals.get("v(vavg)"))
    return name,r
def bg_tran_job(spec):
    name,ncore=spec;bg_variant("sin15mir15chop");ncyc=24
    clocks=dem_phases()+pulse("sch","sch",T/4,T/2)+pulseb("schb","schb",T/4,T/2)
    if ncore==1:
        body=bg_core_block("A","ph1 ph2 ph3","sch schb")+"CvrefA vrefA 0 0.001p\n"
        body+=sc_notch([("vrefA","A")]);nodes=["vrefA","vnotch","vbuf","vout"]
    else:
        body=(bg_core_block("A","ph1 ph2 ph3","sch schb")
              +bg_core_block("B","ph2 ph3 ph1","schb sch")
              +"CvrefA vrefA 0 0.001p\nCvrefB vrefB 0 0.001p\n")
        body+=sc_notch([("vrefA","A"),("vrefB","B")]);nodes=["vrefA","vrefB","vnotch","vbuf","vout"]
    body+=chop2_buffer_chain(cq_p=10,post_wn=1,post_wp=2)
    wr=" ".join(f"v({n})" for n in nodes)+" i(vdd)"
    deck=(f"m104_{name}\n"+head()+BG_INC()+f"Vdd vdd 0 3.3\n{clocks}{body}"
      f".control\nop\nprint v(vrefA) i(vdd)\ntran 100n {ncyc*T:.6g} 0 100n\n"
      f"wrdata {M}/raw/{name}.csv {wr}\n.endc\n.end\n")
    out=run_deck(name,deck);vals=prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:return name,dict(fail=out[-300:])
    a=np.loadtxt(csv);t=a[:,0];m=t>(ncyc-12)*T
    r=dict(ncore=ncore,vrefA_op=vals.get("v(vrefa)"),idd_op_uA=abs(vals.get("i(vdd)",0))*1e6,
           idd_tran_uA=float(-np.mean(a[m,1+2*len(nodes)])*1e6))
    for i,node in enumerate(nodes):
        x=a[m,1+2*i];r[node+"_mean"]=float(np.mean(x))
        r[node+"_pp_uV"]=float((np.max(x)-np.min(x))*1e6)
        r[node+"_rmsdev_uV"]=float(np.std(x)*1e6)
    r["vout_minus_vrefAmean_uV"]=float((r["vout_mean"]-r["vrefA_mean"])*1e6)
    if ncore==2:
        r["vout_minus_avgABmean_uV"]=float((r["vout_mean"]-(r["vrefA_mean"]+r["vrefB_mean"])/2)*1e6)
        r["vrefB_minus_A_mean_uV"]=float((r["vrefB_mean"]-r["vrefA_mean"])*1e6)
    return name,r

# ---------- PGA (Mission096 copied/adapted) ----------
PGA_CORNERS={"ss105":("ss",105,3.0),"ssm40":("ss",-40,3.0),
             "tt27":("typical",27,3.3),"ffm40":("ff",-40,3.6)}
RF,R1V,RW=16186.0,2000.0,4.0
def res_len(R):return (R-30.0)/350.0*(RW-0.051)
L_R1,L_RF=res_len(R1V),res_len(RF)
pga_tmpl=(M/"src/pga069_template.spice").read_text()
assert hashlib.sha256(pga_tmpl.encode()).hexdigest()==\
 "995afd38dd3dc504dfc3de7ddd1d935b958a825419ec29ba91515bc9e63968bd","069 tmpl drift"
def pga_transform(wsw):
    t=pga_tmpl
    assert t.count("w=10u l=2u m=24 par=24")==2
    t=t.replace("w=10u l=2u m=24 par=24","w=10u l=2u m=48 par=48")
    assert t.count("w=0.3u l=0.5u")==16
    t=t.replace("w=0.3u l=0.5u",f"w={wsw}u l=0.5u")
    t=t.replace("chop chop_b chbr chbr_b","chn chn_b chp chp_b chbr chbr_b")
    out=[]
    for ln in t.splitlines():
        if re.match(r'Xswi\d+n ',ln):
            ln=ln.replace(" chop_b "," chn_b ").replace(" chop "," chn ")
        elif re.match(r'Xswi\d+p ',ln):
            ln=ln.replace(" chop_b "," chp_b ").replace(" chop "," chp ")
        out.append(ln)
    t="\n".join(out)+"\n"
    assert "Rf out inn 16k" in t and "R1 vin inn 2k" in t
    return t.replace("Rf out inn 16k",f"Rf out inn {RF:.1f}")
def pga_cornerize(t,corner):
    lib,temp,vdd=PGA_CORNERS[corner]
    t=t.replace("sm141064.ngspice ss\n",f"sm141064.ngspice {lib}\n")
    t=t.replace("sm141064.ngspice res_ss",f"sm141064.ngspice res_{lib}")
    t=t.replace(".options temp=105",f".options temp={temp}")
    t=t.replace("Vdd vdd 0 3.0",f"Vdd vdd 0 {vdd}")
    return t.replace("PULSE(3.0 0",f"PULSE({vdd} 0").replace("PULSE(0 3.0",f"PULSE(0 {vdd}")
DRV090=dict(wlink=6,wpre=8,wcl=2,cbn="600f",cdn1="300f",cdn2="200f",
            cbp="800f",cdp1="400f",cdp2="100f",cpg="1500f")
def drv_subckts(p=DRV090):
    return f"""
.subckt drv_n gn vdd cmd cmd_b div
XpreA xpre pg vdd vdd pfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
XpreB xpre cmd t t pfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
Xpgcl pg cmd_b 0 0 nfet_05v0 w={p['wcl']*2}u l=0.7u m=1 par=1
Cpg cmd pg {p['cpg']}
Xlink gn cmd_b t t pfet_05v0 w={p['wlink']}u l=0.7u m=1 par=1
Xpd gn cmd_b 0 0 nfet_05v0 w={p['wlink']}u l=0.7u m=1 par=1
Xbcl b cmd_b 0 0 nfet_05v0 w={p['wcl']}u l=1u m=1 par=1
Cb t b {p['cbn']}
Cdiv1 div b {p['cdn1']}
Cdiv2 b 0 {p['cdn2']}
.ends drv_n
.subckt drv_p gp vdd cmd cmd_b divb
Xpu gp cmd vdd vdd pfet_05v0 w={p['wlink']}u l=0.7u m=1 par=1
Xlink gp cmd u u nfet_05v0 w={p['wlink']}u l=0.7u m=1 par=1
XupdB u cmd_b xupd u nfet_05v0 w={p['wpre']}u l=1u m=1 par=1
XupdA xupd pg2 0 u nfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
Xpg2cl pg2 cmd vdd vdd pfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
Cpg2 cmd_b pg2 {p['cpg']}
XcpreA xcpre pg vdd vdd pfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
XcpreB xcpre cmd c vdd pfet_05v0 w={p['wpre']}u l=0.7u m=1 par=1
Xpgcl pg cmd_b 0 0 nfet_05v0 w={p['wcl']*2}u l=0.7u m=1 par=1
Cpg cmd pg {p['cpg']}
Cb u c {p['cbp']}
Cdiv1 divb c {p['cdp1']}
Cdiv2 c vdd {p['cdp2']}
.ends drv_p
"""
def pga_realres(t):
    t=t.replace("R1 vin inn 2k",f"XR1 vin inn 0 ppolyf_u r_length={L_R1:.3f}u r_width={RW}u mis_r=0.000000")
    t=re.sub(r'Rf out inn [\d.]+',f"XRf out inn 0 ppolyf_u r_length={L_RF:.3f}u r_width={RW}u mis_r=0.000000",t)
    assert "XRf out inn 0 ppolyf_u" in t;return t
def pga_tran_deck(name,corner,dv,wsw,iref=15.0,sine=None):
    lib,temp,vdd=PGA_CORNERS[corner]
    t=pga_realres(pga_cornerize(pga_transform(wsw),corner))
    logic=(f".include {M}/src/clockgen093.spice\n"
           f"Vm m 0 PULSE({vdd} 0 1.170703u 2n 2n 1.188703u 2.441406u)\n"
           f"Ven en 0 {vdd}\nV16 v16 0 1.6\n"
           f"Xclk m en vdd v16 cmdA cmdA_b cmdB cmdB_b divA divA_b divB divB_b chbr chbr_b "
           f"clockgen093 iref={iref}u cunit=180.0f\n")
    drv=(drv_subckts()+logic+
         "XdrvnA chn vdd cmdA cmdA_b divA drv_n\nXdrvnB chn_b vdd cmdB cmdB_b divB drv_n\n"
         "XdrvpB chp vdd cmdB cmdB_b divB_b drv_p\nXdrvpA chp_b vdd cmdA cmdA_b divA_b drv_p")
    t=re.sub(r'Vchop chop 0 PULSE\(.*\)',drv,t)
    for pat in(r'Vchopb chop_b 0 PULSE\(.*\)\n',r'Vchbr chbr 0 PULSE\(.*\)\n',r'Vchbrb chbr_b 0 PULSE\(.*\)\n'):
        t=re.sub(pat,'',t)
    assert "drv_n" in t and "clockgen093" in t and "Vchop" not in t
    t=t.replace(t.splitlines()[0],name,1)
    if sine:
        amp,freq,tstop,tstep=sine
        t=t.replace("Vin vin 0 1.45",f"Vin vin 0 SIN(1.45 {amp} {freq})")
        t=t.replace(".tran 1n 48.82812u 0 2n uic",f".tran {tstep} {tstop} 0 {tstep} uic")
    else:
        t=t.replace("Vin vin 0 1.45",f"Vin vin 0 {1.45+dv/1000:.4f}")
        t=t.replace(".tran 1n 48.82812u 0 2n uic",".tran 2n 14.64844u 0 2n uic")
    t=re.sub(r'write \S+raw.*',
        f'write {M}/raw/{name}.raw i(vdd) v(out) v(vin) v(mid) v(inp) v(inn) '
        f'v(xpga.g1) v(xpga.g2) v(xbuf.g1) v(xbuf.g2) '
        f'v(chn) v(chn_b) v(chp) v(chp_b) v(chbr) v(chbr_b) '
        f'v(cmdA) v(cmdB) v(cmdA_b) v(cmdB_b) v(divA) v(divB) v(divA_b) v(divB_b) v(vdd)',t)
    return t
def pga_noise_deck(name,corner,wsw):
    lib,temp,vdd=PGA_CORNERS[corner]
    t=pga_realres(pga_cornerize(pga_transform(wsw),corner))
    t=t.replace(t.splitlines()[0],name,1)
    t=t.replace(".lib",".param fnoicor=1\n.lib",1)
    hi,lo=vdd+0.6,-0.6
    t=re.sub(r'Vchop chop 0 PULSE\(.*\)',f'Vchn chn 0 {hi}\nVchp chp 0 {vdd}',t)
    t=re.sub(r'Vchopb chop_b 0 PULSE\(.*\)',f'Vchnb chn_b 0 0\nVchpb chp_b 0 {lo}',t)
    t=re.sub(r'Vchbr chbr 0 PULSE\(.*\)','Vchbr chbr 0 1.6',t)
    t=re.sub(r'Vchbrb chbr_b 0 PULSE\(.*\)','Vchbrb chbr_b 0 0',t)
    t=t.replace("Vin vin 0 1.45","Vin vin 0 1.45 ac 1")
    t=re.sub(r'\.ic .*\n','',t)
    t=re.sub(r'\.tran .*\n\.control\nrun\nset filetype=ascii\nwrite .*?\n\.endc',
        f".control\nop\nprint v(out) i(vdd)\nac dec 20 1 100meg\n"
        f"wrdata {M}/raw/{name}_ac.txt frequency vm(out) vp(out)\n"
        f"noise v(out) Vin dec 20 1 3meg\nsetplot noise1\n"
        f"wrdata {M}/raw/{name}.txt frequency onoise_spectrum inoise_spectrum\n.endc",t,flags=re.S)
    assert "noise v(out)" in t;return t
def parse_raw(path):
    txt=path.read_text(errors="ignore");head,_,body=txt.partition("Values:")
    vars_=[ln.split()[1] for ln in head.splitlines() if len(ln.split())>=3 and ln.split()[0].isdigit()]
    a=np.fromstring(body,sep=" ").reshape(-1,len(vars_)+1)[:,1:]
    return{v:a[:,j] for j,v in enumerate(vars_)}
def pga_tran_stats(name):
    dd=parse_raw(M/f"raw/{name}.raw");t,vv=dd["time"],dd["v(out)"]
    P=2.44140625e-6;t0w=t.max()-2*P;m=t>=t0w
    clocks=np.vstack([dd[k] for k in("v(chn)","v(chn_b)","v(chp)","v(chp_b)")])
    terms=np.vstack([dd[k] for k in("v(inp)","v(inn)","v(xpga.g1)","v(xpga.g2)","v(xbuf.g1)","v(xbuf.g2)")])
    hi=clocks[:,m].max(axis=0);lo=clocks[:,m].min(axis=0)
    oxide=float(max(np.max(hi-terms[:,m].min(axis=0)),np.max(terms[:,m].max(axis=0)-lo)))
    return dict(mean=float(np.mean(vv[m])),ripple_mV=float((vv[m].max()-vv[m].min())*1e3),
        idd_mA=float(-np.mean(dd["i(vdd)"][m])*1e3),oxide_bound_settled_V=round(oxide,3))
def pga_gain(st):
    gp=(st[20]["mean"]-st[0]["mean"])/.02;gm=(st[-20]["mean"]-st[0]["mean"])/-.02
    return dict(gain_err_pct=round(((gp+gm)/2/-8-1)*100,3),asym_pct=round(abs(gp-gm)/8*100,3),
        offset_inref_uV=round((st[0]["mean"]-1.45)*1e6/8,1),
        ripple_pp_mV=round(st[20]["ripple_mV"],2),ripple0_pp_mV=round(st[0]["ripple_mV"],2),
        idd_mA=round(st[0]["idd_mA"],4),
        oxide_bound_settled_V=max(st[dv]["oxide_bound_settled_V"] for dv in st))
def fold_residual(f,psd,fc=409600.0):
    fb=np.linspace(1,500,200);sb=np.zeros_like(fb)
    for k in(1,3,5,7):
        sb+=(8/(math.pi**2*k**2))*(np.interp(k*fc+fb,f,psd)+np.interp(k*fc-fb,f,psd))/2
    return float(np.sqrt(np.trapz(sb,fb))*1e6)
def pga_noise_stats(name):
    a=np.loadtxt(M/f"raw/{name}.txt");f=a[:,0];ino=a[:,5]**2
    m=(f>=1)&(f<=500)
    return dict(inref_unchopped_1_500_uV=round(float(np.sqrt(np.trapz(ino[m],f[m]))*1e6),3),
        fold_resid_uV=round(fold_residual(f,ino),4),
        psd_fc_nVrtHz=round(float(np.interp(409600,f,np.sqrt(ino)))*1e9,2))
def pga_thd_stats(name,fin=25600):
    dd=parse_raw(M/f"raw/{name}.raw");t,vv=dd["time"],dd["v(out)"]
    Tchop=2.44140625e-6;nper=32;k1=2
    t_start=math.floor((t.max()-nper*Tchop)/Tchop)*Tchop;seq=[]
    for i in range(nper):
        mm=(t>=t_start+i*Tchop)&(t<t_start+(i+1)*Tchop);seq.append(np.mean(vv[mm]))
    seq=np.array(seq);seqc=seq-seq.mean()
    X=np.fft.rfft(seqc);fund=abs(X[k1])
    thd=math.sqrt(sum((abs(X[k*k1])/fund)**2 for k in range(2,8) if k*k1<len(X)))
    return dict(thd_pct=round(float(thd*100),4),fund_gain=round(float(2*fund/nper/0.020),4),
        harm_dBc={f"H{k}":round(float(20*math.log10(abs(X[k*k1])/fund)),1) for k in range(2,8) if k*k1<len(X)})
def dvtag(dv):return "dc0" if dv==0 else(f"dcp{dv}" if dv>0 else f"dcm{-dv}")
def pga_job(spec):
    kind=spec[0]
    if kind=="tran":
        _,wsw,corner,dv=spec;name=f"pga_w{str(wsw).replace('.','p')}_{corner}_{dvtag(dv)}"
        out=run_deck(name,pga_tran_deck(name,corner,dv,wsw))
        if not (M/f"raw/{name}.raw").exists():return name,dict(fail=out[-300:])
        return name,dict(kind=kind,wsw=wsw,corner=corner,dv=dv,**pga_tran_stats(name))
    if kind=="noise":
        _,wsw,corner=spec;name=f"pganoise_w{str(wsw).replace('.','p')}_{corner}"
        out=run_deck(name,pga_noise_deck(name,corner,wsw))
        if not (M/f"raw/{name}.txt").exists():return name,dict(fail=out[-300:])
        return name,dict(kind=kind,wsw=wsw,corner=corner,**pga_noise_stats(name))
    _,wsw,corner=spec;name=f"thd_w{str(wsw).replace('.','p')}_{corner}"
    out=run_deck(name,pga_tran_deck(name,corner,0,wsw,sine=(0.020,25600,"117.1875u","5n")))
    if not (M/f"raw/{name}.raw").exists():return name,dict(fail=out[-300:])
    return name,dict(kind=kind,wsw=wsw,corner=corner,**pga_thd_stats(name))

def main():
    buf104_src();buf_scale_src();bg_variant("sin15mir15chop")
    mode=sys.argv[1] if len(sys.argv)>1 else "anchor"
    res={}
    if mode=="anchor":
        specs=[("buf_anchor_tt27","anchor","tt27"),("buf_anchor_pfetoff_tt27","anchor_pfetoff","tt27"),
               ("buf_anchor_nfetoff_tt27","anchor_nfetoff","tt27"),("buf_anchor_mosoff_tt27","anchor_mosoff","tt27")]
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res["buf_noise"]=dict(ex.map(buf_noise_job,specs))
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res["bg_noise"]=dict(ex.map(bg_noise_job,[("bg_single_static",1)]))
            res["pga"]=dict(ex.map(pga_job,[("tran",1.25,"ss105",dv) for dv in(-20,0,20)]
                                            +[("noise",1.25,"ss105")]))
    elif mode=="bufscale":
        specs=[(f"buf_{k}_tt27",k,"tt27") for k in("in2","mir2","fold2","casc2","tail2","sym")]
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res["buf_noise"]=dict(ex.map(buf_noise_job,specs))
    elif mode=="buffer":
        specs=[(f"buf_chop2_{c}","chop2",c) for c in CORN]
        specs+=[(f"buf_sym_{k}_tt27",f"sym_{k}","tt27") for k in("pfetoff","nfetoff","mosoff")]
        specs+=[(f"buf_anchor_{c}","anchor",c) for c in("ss105","ffm40")]
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res["buf_noise"]=dict(ex.map(buf_noise_job,specs))
        tspecs=[(f"buftran_chop2_{c}","chop2",c) for c in CORN]
        tspecs+=[("buftran_chop2_load100m_tt27","chop2_load100m","tt27"),
                 ("buftran_chop2_load1u_tt27","chop2_load1u","tt27")]
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res["buf_tran"]=dict(ex.map(buf_tran_job,tspecs))
    elif mode=="buffer2":
        specs=[(f"buf_sym_{k}_tt27",f"sym_{k}","tt27") for k in("mir2","tail2","in2","bias2")]
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res["buf_noise"]=dict(ex.map(buf_noise_job,specs))
        tspecs=[("buftran_chop2_smallpost_tt27","chop2_smallpost","tt27")]
        tspecs+=[(f"buftran_chop2_cq10small_{c}","chop2_cq10small",c) for c in CORN]
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res["buf_tran"]=dict(ex.map(buf_tran_job,tspecs))
    elif mode=="dual":
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res["bg_noise"]=dict(ex.map(bg_noise_job,[("bg_dual_static",2)]))
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res["bg_tran"]=dict(ex.map(bg_tran_job,[("bgtran_single_chain",1),("bgtran_dual_chain",2)]))
    elif mode=="pga":
        specs=[("tran",1.75,c,dv) for c in PGA_CORNERS for dv in(-20,0,20)]
        specs+=[("noise",1.75,c) for c in PGA_CORNERS]
        specs+=[("thd",1.75,c) for c in("tt27","ss105","ssm40")]
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res["pga"]=dict(ex.map(pga_job,specs))
    else:raise SystemExit(f"unknown mode {mode}")
    # PGA gain grouping for any complete w/corner set present in raw/
    pga_gain_out={}
    for wsw in(1.25,1.75):
        for c in PGA_CORNERS:
            names={dv:f"pga_w{str(wsw).replace('.','p')}_{c}_{dvtag(dv)}" for dv in(-20,0,20)}
            if all((M/f"raw/{n}.raw").exists() for n in names.values()):
                pga_gain_out[f"w{wsw}_{c}"]=dict(wsw=wsw,corner=c,
                    **pga_gain({dv:pga_tran_stats(n) for dv,n in names.items()}))
    if pga_gain_out:res["pga_gain"]=pga_gain_out
    path=M/"results/results104.json"
    if path.exists():
        prev=json.load(open(path))
        for k,v in res.items():
            if isinstance(v,dict) and isinstance(prev.get(k),dict):prev[k].update(v)
            else:prev[k]=v
        res=prev
    json.dump(res,open(path,"w"),indent=1)
    print(json.dumps(res,indent=1));print("MISSION104_DONE",mode)
if __name__=="__main__":main()
