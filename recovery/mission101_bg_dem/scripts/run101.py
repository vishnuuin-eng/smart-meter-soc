#!/usr/bin/env python3
"""Mission101 BG DEM+WL flicker. Schematic only, no push, HOLD, <=105C.
DEM: 3x3 PMOS switch matrix rotating mirror branches 1/2/3 among
nt1/nt2/vref. Static noise = switches frozen identity (switch penalty).
Tran = real 3-phase clocks, ripple/charge-injection [M deterministic].
DEM flicker suppression [E] from measured PSD shape (ngspice has no
PNoise/tran-noise qualification here [U])."""
import subprocess,re,json,math,pathlib,concurrent.futures,os
import numpy as np
M=pathlib.Path(__file__).resolve().parent.parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
PDK=str(pathlib.Path.home()/"workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in("decks","logs","raw","results"):(M/d).mkdir(exist_ok=True)
def run_deck(name,deck,timeout=900):
    (M/f"decks/{name}.spice").write_text(deck)
    env=dict(os.environ);env["OMP_NUM_THREADS"]="1"
    try:
        r=subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],capture_output=True,text=True,timeout=timeout,env=env)
        out=r.stdout+r.stderr
    except subprocess.TimeoutExpired:out="TIMEOUT"
    (M/f"logs/{name}.log").write_text(out);return out
def prints(out):return{k:float(v)for k,v in re.findall(r'([@\w.()\[\]]+)\s*=\s*([-+.0-9eE]+)',out)}
def integ(csv):
    a=np.loadtxt(csv);f,psd=a[:,0],a[:,1]**2;m=(f>=0.1)&(f<=500)
    at=lambda f0:float(np.sqrt(psd[int(np.argmin(np.abs(f-f0)))])*1e9)
    return dict(integ_uV=float(np.sqrt(np.trapz(psd[m],f[m]))*1e6),psd1=at(1),psd100=at(100),psd25k=at(25600))

def variant(name,groups,dem,demw=10):
    v=(M/"src/bg092_cand.spice").read_text()
    v=v.replace(".subckt bg092_cand vdd vss vref ibp ibn icp1 icn2",
                f".subckt bg101_{name} vdd vss vref ibp ibn icp1 icn2 ph1 ph2 ph3")
    v=v.replace(".ends bg092_cand",f".ends bg101_{name}")
    out=[]
    for ln in v.splitlines():
        if "sin" in groups and ln.startswith(("Xsin1","Xsin2")):ln=ln.replace("w=10u l=4u","w=20u l=8u")
        if "nfet" in groups and ln.startswith(("Xsfd1","Xsfd2")):ln=ln.replace("w=5u l=8u","w=10u l=16u")
        if "nfet" in groups and ln.startswith(("Xsnc1","Xsnc2")):ln=ln.replace("w=7u l=8u","w=14u l=16u")
        if "mir" in groups and re.match(r'Xmp\d',ln):ln=ln.replace("w={mirw} l=2u","w=12u l=4u")
        if "mir" in groups and re.match(r'Xmc\d',ln):ln=ln.replace("w={cascw} l=1u","w=12u l=2u")
        if dem:
            ln=ln.replace("Xmc1 nt1 vbc x1 x1","Xmc1 nt1 vbc cx1 cx1").replace("Xmc2 nt2 vbc x2 x2","Xmc2 nt2 vbc cx2 cx2").replace("Xmc3 vref vbc x3 x3","Xmc3 vref vbc cx3 cx3")
        out.append(ln)
    v="\n".join(out)+"\n"
    if dem:
        sw="* DEM 3x3 PMOS matrix: phase k connects branch i -> dest ((i+k-2)%3)+1\n"
        dests=["cx1","cx2","cx3"]
        for ph in(1,2,3):
            for i in(1,2,3):
                dest=dests[(i+ph-2)%3]
                sw+=f"Xdem{ph}{i} {dest} ph{ph} x{i} x{i} pfet_03v3 w={demw}u l=0.5u m=2 par=2\n"
        v=v.replace(f".ends bg101_{name}",sw+f".ends bg101_{name}")
    (M/f"src/bg101_{name}.spice").write_text(v)

LOADS="""Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 100meg
Cvref vref 0 {cvref}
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
def deck(name,phases,cvref,control,temp=27,corner="typical"):
    cp,cvs=dac(128,"s",8);tp,tvs=dac(32,"t",6)
    inc="".join(f".include {M}/src/{f}\n" for f in["bg090_ptat_dac.spice",f"bg101_{name}.spice","bg099_hys.spice","bg099_chop.spice","bg094_dac_wide.spice","por091.spice"])
    return(f"m101_{name}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n.param sw_stat_global=0\n.param fnoicor=1\n"
     f".lib {PDK}/sm141064.ngspice {corner}\n.lib {PDK}/sm141064.ngspice bjt_typical\n"
     f".lib {PDK}/sm141064.ngspice res_typical\n.lib {PDK}/sm141064.ngspice mimcap_typical\n"
     f".options temp={temp} itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n{inc}"
     f"Vdd vdd 0 3.3 AC 1\nXbg vdd 0 vref ibp ibn icp1 icn2 ph1 ph2 ph3 bg101_{name}\n{phases}"
     +LOADS.format(cvref=cvref)
     +f"Xdac vdd 0 vref {cp} bg094_dac_wide standw=10.5u outw=6u rzlen=33u cgplen=160u\n{cvs}"
     +f"Xptat vdd 0 vref xbg.pg xbg.vbc {tp} bg090_ptat standk=3.7\n{tvs}"+NODESET+control)
STATIC="Vph1 ph1 0 0\nVph2 ph2 0 3.3\nVph3 ph3 0 3.3\n"
def noise_job(spec):
    name,groups,dem,cvref=spec;variant(name,groups,dem)
    ctl=(f".control\nop\nprint v(vref) i(vdd)\nnoise v(vref) Vdd dec 25 0.1 1meg\n"
         f"setplot noise1\nwrdata {M}/raw/bg_{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=run_deck(f"bg_{name}",deck(name,STATIC,cvref,ctl));vals=prints(out)
    csv=M/f"raw/bg_{name}.csv"
    if not csv.exists():return name,dict(fail=out[-300:])
    r=integ(csv);r.update(vref=vals.get("v(vref)"),idd_uA=abs(vals.get("i(vdd)",0))*1e6)
    return name,r
def tran_job(spec):
    name,groups,fhz,cvref,demw,cnt=spec;variant(name,groups,True,demw=demw)
    T=1.0/fhz;pw=T/3+200e-9
    phases=""
    # ph1 low at t=0 (identity OP), each low 1/3 period, 200ns dead
    phases+=f"Vph1 ph1 0 PULSE(0 3.3 {T/3+200e-9:.6g} 5n 5n {2*T/3-400e-9:.6g} {T:.6g})\n"
    phases+=f"Vph2 ph2 0 PULSE(3.3 0 {T/3:.6g} 5n 5n {pw:.6g} {T:.6g})\n"
    phases+=f"Vph3 ph3 0 PULSE(3.3 0 {2*T/3:.6g} 5n 5n {pw:.6g} {T:.6g})\n"
    tstop=40*T;step=T/200
    ctl=(f".control\nop\nprint v(vref) i(vdd)\ntran {step:.6g} {tstop:.6g}\n"
         f"wrdata {M}/raw/tran_{name}.csv v(vref) v(xbg.nt1) v(xbg.nt2)\n.endc\n.end\n")
    phases+=f"Cnt1 xbg.nt1 0 {cnt}\nCnt2 xbg.nt2 0 {cnt}\n" if cnt!="0" else ""
    out=run_deck(f"tran_{name}",deck(name,phases,cvref,ctl));vals=prints(out)
    csv=M/f"raw/tran_{name}.csv"
    if not csv.exists():return name,dict(fail=out[-300:])
    a=np.loadtxt(csv);t=a[:,0];m=t>tstop-20*T
    r=dict(f_hz=fhz,cvref=cvref,vref_op=vals.get("v(vref)"))
    for i,node in enumerate(("vref","nt1","nt2")):
        x=a[m,1+2*i];r[node+"_mean"]=float(np.mean(x));r[node+"_pp_mV"]=float((np.max(x)-np.min(x))*1e3)
        r[node+"_rmsdev_uV"]=float(np.std(x)*1e6)
    return name,r
if __name__=="__main__":
    noise_specs=[("base",(),False,"47p"),
        ("dem",(),True,"47p"),("dem_mir_nfet",("mir","nfet"),True,"47p"),
        ("dem_mir_nfet_sin",("mir","nfet","sin"),True,"47p"),
        ("dem_mir_nfet_cv470p",("mir","nfet"),True,"470p")]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        noise=dict(ex.map(noise_job,noise_specs))
    tran_specs=[("dem25k_w5_cv470p_cnt20p",("mir","nfet"),25600,"470p",5,"20p"),
        ("dem25k_w5_cv470p_cnt100p",("mir","nfet"),25600,"470p",5,"100p"),
        ("dem25k_w2_cv470p_cnt20p",("mir","nfet"),25600,"470p",2,"20p")]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        tran=dict(ex.map(tran_job,tran_specs))
    # DEM residual model [E]: mirror var share from 100 decomposition,
    # mirror PSD shape ~ pfet PSD shape; residual = PSD_mir(fdem)*500Hz
    base=noise["base"]["integ_uV"]**2;mirvar=0.53*base
    # pfet PSD at f from base psd25k scaled by pfet var share 0.71 (approx shape)
    for fhz in(6400,25600,102400):
        a=np.loadtxt(M/"raw/bg_base.csv");f,psd=a[:,0],a[:,1]**2
        psd_f=float(psd[int(np.argmin(np.abs(f-fhz)))])
        mir_psd=psd_f*0.53/0.71
        resid_uV=math.sqrt(mir_psd*500)*1e6
        print(f"DEM_MODEL f={fhz} mirror_resid_inband={resid_uV:.2f}uV [E]")
    for n,r in noise.items():print("NOISE",n,r,flush=True)
    for n,r in tran.items():print("TRAN",n,r,flush=True)
    json.dump(dict(noise=noise,tran=tran),open(M/"results/results101.json","w"),indent=1)
    print("MISSION101_DONE")
