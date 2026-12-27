#!/usr/bin/env python3
"""Mission109 DAC flicker lever: chop/enlarge DAC servo + current sources.
GF180 3.3V schematic only, layout gated, NO push, production HOLD, <=105C.
Mission106: DAC group 60.3uV x1 tt27 (33.6% var), largest, unchopped/static;
x4 SNDR20 85.17-85.36dB thin. Here: (1) DAC subgroup decomposition via
quiet clones, (2) WL-enlarge candidates (W&L scale, W/L+currents preserved)
for servo amp / current sources / all, (3) servo-amp chop candidate
(input+drain swap, synchronous sch) tran ripple/mean, (4) trim-code sweep
preservation, (5) x1 tran chain ripple for chosen enlarge candidate.
SNDR in analyze109.py via Mission106 measured retention (DAC static=1,
candidate spectrum replaces base DAC spectrum). Labels [M][E][U].
Modes: anchor | groups | screen | trim | tran | all
"""
import sys,json,math,pathlib,concurrent.futures,re
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import run104 as R
M=R.M;T=R.T
PDK_SPICE=pathlib.Path.home()/"workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.spice"
PHASES="Vph1 ph1 0 0\nVph2 ph2 0 3.3\nVph3 ph3 0 3.3\nVsch sch 0 3.3\nVschb schb 0 0\n"
# DAC subgroups (bg094_dac_wide device names)
SEG=[f"Xpd{i}" for i in range(8)]+[f"Xpdc{i}" for i in range(8)]
SW=[f"Xsw{i}{s}" for i in range(8) for s in("a","b")]
GROUPS={
 "ampin":["Xa1","Xa2"],
 "ampload":["Xalp1","Xalp2"],
 "ampbias":["Xatail","Xabias"],
 "pref":["Xpref","Xprec","Xpgpc1","Xpgpc2","Xngpc"],
 "stand":["Xpstand","Xpstandc"],
 "seg":SEG,
 "segsw":SW,
 "att":["Xna_d","Xna_c","Xnb_d","Xnb_c","Xnout","Xnoutc"],
 "nbc":["Xpnb","Xpbnbc","Xnnbc","Xnnb"],
}
AMP=["Xa1","Xa2","Xalp1","Xalp2"]
SRC=["Xpref","Xprec","Xpstand","Xpstandc"]+SEG+["Xna_d","Xna_c","Xnb_d","Xnb_c","Xnout","Xnoutc"]
def quiet_src(corner):
    suf={"tt27":"t","ss105":"s","ffm40":"f"}[corner]
    lines=PDK_SPICE.read_text().splitlines()
    secs={};cur=None
    for i,ln in enumerate(lines):
        m=re.match(r'\.lib (\S+)',ln)
        if m:cur=m.group(1);secs[cur]=[i,None]
        if ln.startswith('.endl') and cur:secs[cur][1]=i;cur=None
    out=[f"* Mission109 generated quiet wrappers, corner {corner} (regenerable, not in ZIP)"]
    for dev in("pfet_03v3","nfet_03v3"):
        tag="pfet" if dev.startswith("p") else "nfet"
        a,b=secs[f"{dev}_{suf}"];i=a
        while i<b:
            m=re.match(rf'\.model {dev}\.(\d+) ',lines[i])
            if m:
                j=i
                while j+1<b and lines[j+1].startswith('+'):j+=1
                blk=lines[i:j+1]
                blk[0]=blk[0].replace(f'.model {dev}.',f'.model {tag}_qm.')
                blk=[re.sub(r"noia='[^']*'",'noia=1',x) for x in blk]
                out+=blk;i=j+1;continue
            i+=1
        for i,ln in enumerate(lines):
            if ln.startswith(f'.subckt {dev} '):
                j=i
                while not lines[j].startswith('.ends'):j+=1
                wrap=lines[i:j+1];break
        w=list(wrap)
        w[0]=w[0].replace(f'.subckt {dev} ',f'.subckt {tag}_q ')
        w=[re.sub(rf'\b{dev}\b',f"{tag}_qm",x) if x.startswith('m0 ') else x for x in w]
        w[-1]=f'.ends {tag}_q';out+=w
    p=M/f"src/quiet_{corner}.spice";p.write_text("\n".join(out)+"\n");return p
def scale_dev(ln,s):
    # W&L both x s (W/L, current preserved); handles w={param} forms
    ln=re.sub(r'\bw=\{(\w+)\}',lambda m:f"w={{{m.group(1)}*{s:g}}}",ln)
    ln=re.sub(r'\bw=([0-9.]+)u',lambda m:f"w={float(m.group(1))*s:g}u",ln)
    ln=re.sub(r'\bl=([0-9.]+)u',lambda m:f"l={float(m.group(1))*s:g}u",ln)
    return ln
def dac_variant(name,quiet_devs=(),scale=None,chop=False):
    """scale=dict(dev->s). Returns subckt name bg109_dac_<name>."""
    v=(M/"src/bg094_dac_wide.spice").read_text()
    sub=f"bg109_dac_{name}"
    v=v.replace("bg094_dac_wide",sub)
    out=[]
    for ln in v.splitlines():
        dev=ln.split()[0] if ln.startswith("X") else None
        if chop and dev=="Xa1":ln=ln.replace("Xa1 dl vr tail","Xa1 da1 ga1 tail")
        elif chop and dev=="Xa2":ln=ln.replace("Xa2 gp vref tail","Xa2 da2 ga2 tail")
        if dev in quiet_devs:
            ln=ln.replace("pfet_03v3","pfet_q").replace("nfet_03v3","nfet_q")
        if scale and dev in scale:ln=scale_dev(ln,scale[dev])
        out.append(ln)
    v="\n".join(out)+"\n"
    if chop:
        v=v.replace(f".subckt {sub} vdd vss vref s0 sb0 s1 sb1 s2 sb2 s3 sb3 s4 sb4 s5 sb5 s6 sb6 s7 sb7",
                    f".subckt {sub} vdd vss vref s0 sb0 s1 sb1 s2 sb2 s3 sb3 s4 sb4 s5 sb5 s6 sb6 s7 sb7 ch chb")
        sw="""* Mission109 servo-amp chop: input TG swap vr/vref->ga1/ga2 +
* drain NMOS swap da1/da2->dl/gp, ch=hi straight. Modulates Xa pair
* + Xalp load flicker/offset; tail/bias/pref/stand/seg/att NOT chopped.
Xci1n vr ch ga1 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xci1p vr chb ga1 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xci2n vref chb ga1 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xci2p vref ch ga1 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xci3n vref ch ga2 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xci3p vref chb ga2 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xci4n vr chb ga2 vss nfet_03v3 w=1u l=0.5u m=1 par=1
Xci4p vr ch ga2 vdd pfet_03v3 w=2u l=0.5u m=1 par=1
Xcd1n da1 ch dl vss nfet_03v3 w=20u l=0.5u m=1 par=1
Xcd2n da2 chb dl vss nfet_03v3 w=20u l=0.5u m=1 par=1
Xcd3n da2 ch gp vss nfet_03v3 w=20u l=0.5u m=1 par=1
Xcd4n da1 chb gp vss nfet_03v3 w=20u l=0.5u m=1 par=1
Xcid1 ga1 chb ga1 vss nfet_03v3 w=0.5u l=0.5u m=1 par=1
Xcid2 ga2 chb ga2 vss nfet_03v3 w=0.5u l=0.5u m=1 par=1
"""
        v=v.replace(f".ends {sub}",sw+f".ends {sub}")
    (M/f"src/{sub}.spice").write_text(v);return sub
def inc(dacfile,corner):
    files=["bg090_ptat_dac.spice","bg099_hys.spice","bg099_chop.spice",
           dacfile,"por091.spice","ref_buf104.spice",
           "bg104_sin15mir15chop.spice",f"quiet_{corner}.spice"]
    return "".join(f".include {M}/src/{f}\n" for f in files)
def body_for(sub=None,code=128):
    b=R.bg_core_block("A","ph1 ph2 ph3","sch schb")
    if code!=128:
        # rewrite const-DAC code sources sA0..7 (core block default 128)
        for i in range(8):
            bit=(code>>i)&1
            b=re.sub(rf"VsA{i} sA{i} 0 [0-9.]+",f"VsA{i} sA{i} 0 {3.3*bit:g}",b)
            b=re.sub(rf"VsAb{i} sAb{i} 0 [0-9.]+",f"VsAb{i} sAb{i} 0 {3.3*(1-bit):g}",b)
    if sub:
        b=b.replace("bg094_dac_wide",sub)
        if "_chop" in sub:
            b=b.replace(f" {sub} standw",f" sch schb {sub} standw")
    return b
def noise_job(spec):
    name,sub,corner=spec;lib,temp=R.CORN[corner]
    dacfile=f"{sub}.spice" if sub else "bg094_dac_wide.spice"
    body=body_for(sub)+"CvrefA vrefA 0 47p\n"
    deck=(f"m109_{name}\n"+R.head(lib,temp)+inc(dacfile,corner)
      +f"Vdd vdd 0 3.3 AC 1\n{PHASES}{body}"
      f".control\nop\nprint v(vrefA) i(vdd) v(xdacA.gp) v(xdacA.vr)\n"
      f"noise v(vrefA) Vdd dec 25 0.1 1meg\n"
      f"setplot noise1\nwrdata {M}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:return name,dict(fail=out[-400:])
    return name,dict(sub=sub,corner=corner,
        integ_0p1_500_uV=R.integ(csv,1,0.1,500),
        psd_amp_25k6_uVrtHz=R.psd_amp(csv,1,25600),
        vref=vals.get("v(vrefa)"),idd_uA=abs(vals.get("i(vdd)",0))*1e6,
        gp=vals.get("v(xdaca.gp)"),vr=vals.get("v(xdaca.vr)"))
def op_job(spec):
    name,sub,corner,code=spec;lib,temp=R.CORN[corner]
    dacfile=f"{sub}.spice" if sub else "bg094_dac_wide.spice"
    body=body_for(sub,code)+"CvrefA vrefA 0 47p\n"
    deck=(f"m109_{name}\n"+R.head(lib,temp)+inc(dacfile,corner)
      +f"Vdd vdd 0 3.3\n{PHASES}{body}"
      f".control\nop\nprint v(vrefA) i(vdd) v(xdacA.gp) v(xdacA.vr)\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out)
    return name,dict(sub=sub,corner=corner,code=code,vref=vals.get("v(vrefa)"),
        idd_uA=abs(vals.get("i(vdd)",0))*1e6,gp=vals.get("v(xdaca.gp)"),
        vr=vals.get("v(xdaca.vr)"))
def tran_job(spec):
    name,sub,corner=spec;lib,temp=R.CORN[corner];ncyc=24
    dacfile=f"{sub}.spice" if sub else "bg094_dac_wide.spice"
    clocks=R.dem_phases()+R.pulse("sch","sch",T/4,T/2)+R.pulseb("schb","schb",T/4,T/2)
    body=body_for(sub)+"CvrefA vrefA 0 0.001p\n"
    body+=R.sc_notch([("vrefA","A")])
    body+=R.chop2_buffer_chain(cq_p=10,post_wn=1,post_wp=2)
    nodes=["vrefA","vnotch","vbuf","vout"]
    wr=" ".join(f"v({x})" for x in nodes)+" i(vdd) v(xdacA.gp)"
    deck=(f"m109_{name}\n"+R.head(lib,temp)+inc(dacfile,corner)
      +f"Vdd vdd 0 3.3\n{clocks}{body}"
      f".control\nop\nprint v(vrefA) i(vdd)\ntran 100n {ncyc*T:.6g} 0 100n\n"
      f"wrdata {M}/raw/{name}.csv {wr}\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:return name,dict(fail=out[-400:])
    a=np.loadtxt(csv);t=a[:,0];m=t>(ncyc-12)*T
    r=dict(sub=sub,corner=corner,vref_op=vals.get("v(vrefa)"),
           idd_tran_uA=float(-np.mean(a[m,1+2*len(nodes)])*1e6))
    for i,node in enumerate(nodes):
        x=a[m,1+2*i];r[node+"_mean"]=float(np.mean(x))
        r[node+"_pp_uV"]=float((np.max(x)-np.min(x))*1e6)
    gp=a[m,1+2*len(nodes)+2]
    r["gp_mean"]=float(np.mean(gp));r["gp_pp_mV"]=float((gp.max()-gp.min())*1e3)
    ph=(t[m]%T)*1e6;hm=(ph<8)|(ph>12);x=a[m,1+2*(len(nodes)-1)][hm]
    r["vout_hold_mean"]=float(np.mean(x));r["vout_hold_pp_uV"]=float((x.max()-x.min())*1e6)
    return name,r

ATTSTAND=["Xna_d","Xna_c","Xnb_d","Xnb_c","Xnout","Xnoutc","Xpstand","Xpstandc"]
def ptat_variant(name,scale):
    v=(M/"src/bg090_ptat_dac.spice").read_text()
    sub=f"bg109_ptat_{name}";v=v.replace("bg090_ptat",sub)
    out=[]
    for ln in v.splitlines():
        dev=ln.split()[0] if ln.startswith("X") else None
        if scale and dev in scale:ln=scale_dev(ln,scale[dev])
        out.append(ln)
    (M/f"src/{sub}.spice").write_text("\n".join(out)+"\n");return sub
def noise_job2(spec):
    name,sub,corner,psub=spec;lib,temp=R.CORN[corner]
    dacfile=f"{sub}.spice" if sub else "bg094_dac_wide.spice"
    body=body_for(sub)
    files=["bg099_hys.spice","bg099_chop.spice",dacfile,"por091.spice",
           "ref_buf104.spice","bg104_sin15mir15chop.spice",f"quiet_{corner}.spice"]
    if psub:
        body=body.replace("bg090_ptat",psub);files.append(f"{psub}.spice")
    else:files.append("bg090_ptat_dac.spice")
    incs="".join(f".include {M}/src/{f}\n" for f in files)
    body+="CvrefA vrefA 0 47p\n"
    deck=(f"m109_{name}\n"+R.head(lib,temp)+incs
      +f"Vdd vdd 0 3.3 AC 1\n{PHASES}{body}"
      f".control\nop\nprint v(vrefA) i(vdd) v(xdacA.gp) v(xdacA.vr)\n"
      f"noise v(vrefA) Vdd dec 25 0.1 1meg\n"
      f"setplot noise1\nwrdata {M}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:return name,dict(fail=out[-400:])
    return name,dict(sub=sub,ptat=psub,corner=corner,
        integ_0p1_500_uV=R.integ(csv,1,0.1,500),
        psd_amp_25k6_uVrtHz=R.psd_amp(csv,1,25600),
        vref=vals.get("v(vrefa)"),idd_uA=abs(vals.get("i(vdd)",0))*1e6,
        gp=vals.get("v(xdaca.gp)"),vr=vals.get("v(xdaca.vr)"))

def body_custom(sub,psub,standw=None,standk=None,code=128):
    b=body_for(sub,code)
    if psub:b=b.replace("bg090_ptat",psub)
    if standw is not None:b=b.replace("standw=10.5u",f"standw={standw:g}u")
    if standk is not None:b=b.replace("standk=3.7",f"standk={standk:g}")
    return b
def inc2(sub,psub,corner):
    dacfile=f"{sub}.spice" if sub else "bg094_dac_wide.spice"
    files=["bg099_hys.spice","bg099_chop.spice",dacfile,"por091.spice",
           "ref_buf104.spice","bg104_sin15mir15chop.spice",f"quiet_{corner}.spice",
           f"{psub}.spice" if psub else "bg090_ptat_dac.spice"]
    return "".join(f".include {M}/src/{f}\n" for f in files)
def op_job2(spec):
    name,sub,psub,corner,temp,standw,standk,code=spec
    lib=R.CORN[corner][0]
    body=body_custom(sub,psub,standw,standk,code)+"CvrefA vrefA 0 47p\n"
    deck=(f"m109_{name}\n"+R.head(lib,temp)+inc2(sub,psub,corner)
      +f"Vdd vdd 0 3.3\n{PHASES}{body}"
      f".control\nop\nprint v(vrefA) i(vdd) v(xdacA.gp)\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out)
    return name,dict(sub=sub,ptat=psub,corner=corner,temp=temp,standw=standw,
        standk=standk,code=code,vref=vals.get("v(vrefa)"),
        idd_uA=abs(vals.get("i(vdd)",0))*1e6)
def noise_job3(spec):
    name,sub,psub,corner,standw,standk=spec;lib,temp=R.CORN[corner]
    body=body_custom(sub,psub,standw,standk)+"CvrefA vrefA 0 47p\n"
    deck=(f"m109_{name}\n"+R.head(lib,temp)+inc2(sub,psub,corner)
      +f"Vdd vdd 0 3.3 AC 1\n{PHASES}{body}"
      f".control\nop\nprint v(vrefA) i(vdd) v(xdacA.gp) v(xdacA.vr)\n"
      f"noise v(vrefA) Vdd dec 25 0.1 1meg\n"
      f"setplot noise1\nwrdata {M}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:return name,dict(fail=out[-400:])
    return name,dict(sub=sub,ptat=psub,corner=corner,standw=standw,standk=standk,
        integ_0p1_500_uV=R.integ(csv,1,0.1,500),
        psd_amp_25k6_uVrtHz=R.psd_amp(csv,1,25600),
        vref=vals.get("v(vrefa)"),idd_uA=abs(vals.get("i(vdd)",0))*1e6,
        gp=vals.get("v(xdaca.gp)"),vr=vals.get("v(xdaca.vr)"))
def tran_job2(spec):
    name,sub,psub,corner,standw,standk=spec;lib,temp=R.CORN[corner];ncyc=24
    clocks=R.dem_phases()+R.pulse("sch","sch",T/4,T/2)+R.pulseb("schb","schb",T/4,T/2)
    body=body_custom(sub,psub,standw,standk)+"CvrefA vrefA 0 0.001p\n"
    body+=R.sc_notch([("vrefA","A")]);body+=R.chop2_buffer_chain(cq_p=10,post_wn=1,post_wp=2)
    nodes=["vrefA","vnotch","vbuf","vout"]
    wr=" ".join(f"v({x})" for x in nodes)+" i(vdd) v(xdacA.gp)"
    deck=(f"m109_{name}\n"+R.head(lib,temp)+inc2(sub,psub,corner)
      +f"Vdd vdd 0 3.3\n{clocks}{body}"
      f".control\nop\nprint v(vrefA) i(vdd)\ntran 100n {ncyc*T:.6g} 0 100n\n"
      f"wrdata {M}/raw/{name}.csv {wr}\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:return name,dict(fail=out[-400:])
    a=np.loadtxt(csv);t=a[:,0];m=t>(ncyc-12)*T
    r=dict(sub=sub,ptat=psub,corner=corner,standw=standw,standk=standk,
        vref_op=vals.get("v(vrefa)"),idd_tran_uA=float(-np.mean(a[m,1+2*len(nodes)])*1e6))
    for i,node in enumerate(nodes):
        x=a[m,1+2*i];r[node+"_mean"]=float(np.mean(x));r[node+"_pp_uV"]=float((x.max()-x.min())*1e6)
    gp=a[m,1+2*len(nodes)+2];r["gp_mean"]=float(np.mean(gp));r["gp_pp_mV"]=float((gp.max()-gp.min())*1e3)
    ph=(t[m]%T)*1e6;hm=(ph<8)|(ph>12);x=a[m,1+2*(len(nodes)-1)][hm]
    r["vout_hold_mean"]=float(np.mean(x));r["vout_hold_pp_uV"]=float((x.max()-x.min())*1e6)
    return name,r
CANDS={
 "ampwl2":dict(scale={d:2 for d in AMP}),
 "ampwl3":dict(scale={d:3 for d in AMP}),
 "srcwl2":dict(scale={d:2 for d in SRC}),
 "srcwl3":dict(scale={d:3 for d in SRC}),
 "allwl2":dict(scale={d:2 for d in AMP+SRC}),
 "allwl3":dict(scale={d:3 for d in AMP+SRC}),
 "chop":dict(chop=True),
 "chop_srcwl2":dict(chop=True,scale={d:2 for d in SRC}),
}
def save(res):
    path=M/"results/results109.json"
    if path.exists():
        prev=json.load(open(path))
        for k,v in res.items():
            if isinstance(v,dict) and isinstance(prev.get(k),dict):prev[k].update(v)
            else:prev[k]=v
        res=prev
    json.dump(res,open(path,"w"),indent=1);print(json.dumps(res,indent=1))
def main():
    R.buf104_src();R.bg_variant("sin15mir15chop")
    for c in("tt27","ss105"):quiet_src(c)
    mode=sys.argv[1] if len(sys.argv)>1 else "anchor";res={}
    if mode in("anchor","all"):
        specs=[("bg_x1_base_tt27",None,"tt27"),("bg_x1_base_ss105",None,"ss105")]
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res.setdefault("noise",{}).update(dict(ex.map(noise_job,specs)))
    if mode in("groups","all"):
        specs=[]
        for g,devs in GROUPS.items():
            sub=dac_variant(f"q_{g}",quiet_devs=devs)
            specs.append((f"bg_x1_dacq_{g}_tt27",sub,"tt27"))
        sub=dac_variant("q_all",quiet_devs=[d for v in GROUPS.values() for d in v])
        specs.append(("bg_x1_dacq_all_tt27",sub,"tt27"))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res.setdefault("noise",{}).update(dict(ex.map(noise_job,specs)))
    if mode in("screen","all"):
        specs=[]
        for name,kw in CANDS.items():
            sub=dac_variant(name,**kw)
            for corner in("tt27","ss105"):
                specs.append((f"bg_x1_{name}_{corner}",sub,corner))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res.setdefault("noise",{}).update(dict(ex.map(noise_job,specs)))

    if mode in("screen2",):
        specs=[]
        # att sub-decomposition tt27
        for g,devs in {"attdiode":["Xna_d","Xna_c"],"attdump":["Xnb_d","Xnb_c"],
                       "attout":["Xnout","Xnoutc"]}.items():
            sub=dac_variant(f"q_{g}",quiet_devs=devs)
            specs.append((f"bg_x1_dacq_{g}_tt27",sub,"tt27",None))
        for g in("att","stand"):
            sub=dac_variant(f"q_{g}",quiet_devs=GROUPS[g])
            specs.append((f"bg_x1_dacq_{g}_ss105",sub,"ss105",None))
        # att+stand only WL scaling (cheap) + PTAT att+stand
        for nm,sc,psc in [("attstandwl2",2,None),("attstandwl3",3,None),
                          ("attstandwl4",4,None),
                          ("attstandwl3_ptatwl3",3,3),("attstandwl2_ptatwl2",2,2),
                          ("srcwl2_ptatwl3",None,3)]:
            if nm.startswith("srcwl2"):
                sub=dac_variant("srcwl2",**CANDS["srcwl2"])
            else:
                sub=dac_variant(nm.split("_ptat")[0],scale={d:sc for d in ATTSTAND})
            psub=ptat_variant(f"attstandwl{psc}",{d:psc for d in ATTSTAND}) if psc else None
            for corner in("tt27","ss105"):
                specs.append((f"bg_x1_{nm}_{corner}",sub,corner,psub))
        # chop+srcwl2 retry (pin fix)
        sub=dac_variant("chop_srcwl2",**CANDS["chop_srcwl2"])
        for corner in("tt27","ss105"):
            specs.append((f"bg_x1_chop_srcwl2_{corner}",sub,corner,None))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res.setdefault("noise",{}).update(dict(ex.map(noise_job2,specs)))

    if mode in("retune",):
        dac3=dac_variant("attstandwl3",scale={d:3 for d in ATTSTAND})
        ptat32=ptat_variant("att3stand2",{**{d:3 for d in ATTSTAND[:6]},
                                          **{d:2 for d in ATTSTAND[6:]}})
        specs=[]
        for sw in(10.5,10.22,10.0):
            specs.append((f"op_dac3_sw{sw}_tt27",dac3,None,"tt27",27,sw,None,128))
        for sk in(3.7,4.5,5.4):
            specs.append((f"op_dac3ptat32_sk{sk}_tt27",dac3,ptat32,"tt27",27,10.22,sk,128))
        # temp sweep base vs dac3 (standw10.22) tt lib
        for temp in(-40,27,85,105):
            specs.append((f"op_base_tt{temp}",None,None,"tt27",temp,None,None,128))
            specs.append((f"op_dac3_tt{temp}",dac3,None,"tt27",temp,10.22,None,128))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res.setdefault("op",{}).update(dict(ex.map(op_job2,specs)))
    if mode in("chosen",):
        # standw/standk filled from retune results via env-like constants below
        SW=float(sys.argv[2]);SK=float(sys.argv[3])
        dac3=dac_variant("attstandwl3",scale={d:3 for d in ATTSTAND})
        ptat32=ptat_variant("att3stand2",{**{d:3 for d in ATTSTAND[:6]},
                                          **{d:2 for d in ATTSTAND[6:]}})
        nspecs=[(f"bg_x1_chosen_{c}",dac3,ptat32,c,SW,SK) for c in("tt27","ss105")]
        nspecs+=[(f"bg_x1_dac3only_{c}",dac3,None,c,SW,None) for c in("tt27","ss105")]
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res.setdefault("noise",{}).update(dict(ex.map(noise_job3,nspecs)))
        ospecs=[]
        for temp in(-40,27,85,105):
            ospecs.append((f"op_chosen_tt{temp}",dac3,ptat32,"tt27",temp,SW,SK,128))
        for code in(0,64,128,192,255):
            ospecs.append((f"op_chosen_tt27_c{code}",dac3,ptat32,"tt27",27,SW,SK,code))
            ospecs.append((f"op_base2_tt27_c{code}",None,None,"tt27",27,None,None,code))
        ospecs.append(("op_chosen_ss105_c128",dac3,ptat32,"ss105",105,SW,SK,128))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res.setdefault("op",{}).update(dict(ex.map(op_job2,ospecs)))
        tspecs=[("tran_chosen_tt27",dac3,ptat32,"tt27",SW,SK),
                ("tran_chosen_ss105",dac3,ptat32,"ss105",SW,SK)]
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res.setdefault("tran",{}).update(dict(ex.map(tran_job2,tspecs)))
    if mode in("trim","all"):
        specs=[]
        for name in(None,"allwl2","allwl3","srcwl2","chop"):
            sub=dac_variant(name,**CANDS[name]) if name else None
            tag=name or "base"
            for code in(0,64,128,192,255):
                specs.append((f"op_{tag}_tt27_c{code}",sub,"tt27",code))
            specs.append((f"op_{tag}_ss105_c128",sub,"ss105",128))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res.setdefault("op",{}).update(dict(ex.map(op_job,specs)))
    if mode in("tran","all"):
        specs=[("tran_base_tt27",None,"tt27")]
        for name in("allwl2","allwl3","srcwl2","chop","chop_srcwl2"):
            sub=dac_variant(name,**CANDS[name])
            specs.append((f"tran_{name}_tt27",sub,"tt27"))
        sub=dac_variant("allwl2",**CANDS["allwl2"])
        specs.append(("tran_allwl2_ss105",sub,"ss105"))
        sub=dac_variant("chop",**CANDS["chop"])
        specs.append(("tran_chop_ss105",sub,"ss105"))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res.setdefault("tran",{}).update(dict(ex.map(tran_job,specs)))
    if not res:raise SystemExit(f"unknown mode {mode}")
    save(res);print("MISSION109_DONE",mode)
if __name__=="__main__":main()
