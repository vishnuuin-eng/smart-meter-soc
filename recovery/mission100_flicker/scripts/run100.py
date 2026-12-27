#!/usr/bin/env python3
"""Mission100 flicker-aware agent + design. GF180 3.3V schematic only,
no push, production HOLD, layout gated, <=105C.
BG: bg092+wideDAC+standk3.7 (099 candidate), tt27 noise 0.1-500Hz,
proper W&L scaling s=2 per group (R2), OP-validity gate (R3).
PGA/OTA: 096 static-plateau deck ss105 (no PSS/PNoise in ngspice [U]),
input-referred noise 1-500Hz, W&L scaling groups.
Labels [M] measured [E] model [U] unqualified."""
import subprocess, re, json, math, pathlib, concurrent.futures, hashlib, os, sys
import numpy as np
M = pathlib.Path(__file__).resolve().parent.parent; REC = M.parent
sys.path.insert(0, str(M/"agent")); import flicker_agent as FA
NG = str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home()/"workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in ("decks","logs","raw","results"): (M/d).mkdir(exist_ok=True)

def run_deck(name, deck, timeout=600):
    (M/f"decks/{name}.spice").write_text(deck)
    env = dict(os.environ); env["OMP_NUM_THREADS"]="1"
    try:
        r = subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=timeout, env=env)
        out = r.stdout+r.stderr
    except subprocess.TimeoutExpired: out = "TIMEOUT"
    (M/f"logs/{name}.log").write_text(out); return out

def prints(out):
    return {k: float(v) for k,v in re.findall(r'([@\w.()\[\]]+)\s*=\s*([-+.0-9eE]+)', out)}

def integ(csv, col, f1, f2):
    a = np.loadtxt(csv); f, psd = a[:,0], a[:,col]**2
    m = (f>=f1)&(f<=f2)
    at = lambda f0: float(np.sqrt(psd[int(np.argmin(np.abs(f-f0)))])*1e9)
    return dict(integ_uV=float(np.sqrt(np.trapz(psd[m],f[m]))*1e6),
                psd1=at(1), psd10=at(10), psd100=at(100))

# ---------- BG ----------
def bg_variant(name, groups):
    """groups subset of sin/mir/spc/nfet scaled W&L x2 (WL x4)."""
    v = (M/"src/bg092_cand.spice").read_text()
    v = v.replace(".subckt bg092_cand", f".subckt bg100_{name}")
    v = v.replace(".ends bg092_cand", f".ends bg100_{name}")
    out=[]
    for ln in v.splitlines():
        if "sin" in groups and ln.startswith(("Xsin1","Xsin2")):
            ln = ln.replace("w=10u l=4u","w=20u l=8u")
        if "spc" in groups and ln.startswith(("Xspc1","Xspc2")):
            ln = ln.replace("w=10u l=2u","w=20u l=4u")
        if "nfet" in groups and ln.startswith(("Xsfd1","Xsfd2")):
            ln = ln.replace("w=5u l=8u","w=10u l=16u")
        if "nfet" in groups and ln.startswith(("Xsnc1","Xsnc2")):
            ln = ln.replace("w=7u l=8u","w=14u l=16u")
        if "mir3" in groups and re.match(r'Xmp\d', ln):
            ln = ln.replace("w={mirw} l=2u","w=18u l=6u")
        if "mir" in groups and re.match(r'Xmp\d', ln):
            ln = ln.replace("w={mirw} l=2u","w=12u l=4u")
        if "mir3" in groups and re.match(r'Xmc\d', ln):
            ln = ln.replace("w={cascw} l=1u","w=18u l=3u")
        if "mir" in groups and re.match(r'Xmc\d', ln):
            ln = ln.replace("w={cascw} l=1u","w=12u l=2u")
        out.append(ln)
    (M/f"src/bg100_{name}.spice").write_text("\n".join(out)+"\n")

LOADS = """Vsibp ibp ibpx 0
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
NODESET = (".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 "
           "v(xdac.vr)=1.216 v(xdac.gp)=2.4 v(xdac.na)=0.67 v(xdac.nb)=0.67 v(xdac.gn)=0.67 "
           "v(xdac.gnb)=0.67 v(xdac.nbc)=1.53 v(xdac.gpc)=1.70 v(xdac.tail)=0.35 v(xdac.dl)=2.5 "
           "v(xptat.na)=0.67 v(xptat.nb)=0.67 v(xptat.gn)=0.67 v(xptat.gnb)=0.67 v(xptat.nbc)=1.53\n")
def dac(code,prefix,nb):
    pins=" ".join(f"{prefix}{i} {prefix}b{i}" for i in range(nb)); vs=""
    for i in range(nb):
        b=(code>>i)&1; vs+=f"V{prefix}{i} {prefix}{i} 0 {3.3*b}\nV{prefix}b{i} {prefix}b{i} 0 {3.3*(1-b)}\n"
    return pins,vs

def bg_job(spec):
    name, groups, fnoicor, extra, cvref = spec
    bg_variant(name, groups)
    cp,cvs = dac(128,"s",8); tp,tvs = dac(32,"t",6)
    T=300.15; h=math.log(T/300.15)-1+300.15/T
    inc = "".join(f".include {M}/src/{f}\n" for f in
        ["bg090_ptat_dac.spice",f"bg100_{name}.spice","bg099_hys.spice",
         "bg099_chop.spice","bg094_dac_wide.spice","por091.spice"])
    deck = (f"m100_{name}\n.include {PDK}/design.ngspice\n"
      f".param sw_stat_mismatch=0\n.param sw_stat_global=0\n.param fnoicor={fnoicor}\n"
      f".lib {PDK}/sm141064.ngspice typical\n.lib {PDK}/sm141064.ngspice bjt_typical\n"
      f".lib {PDK}/sm141064.ngspice res_typical\n.lib {PDK}/sm141064.ngspice mimcap_typical\n"
      f".options temp=27 itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n{extra}{inc}"
      f"Vdd vdd 0 3.3 AC 1\nXbg vdd 0 vref ibp ibn icp1 icn2 bg100_{name}\n"
      + LOADS.format(cvref=cvref)
      + f"Xdac vdd 0 vref {cp} bg094_dac_wide standw=10.5u outw=6u rzlen=33u cgplen=160u\n{cvs}"
      + f"Xptat vdd 0 vref xbg.pg xbg.vbc {tp} bg090_ptat standk=3.7\n{tvs}"
      + NODESET
      + f".control\nop\nprint v(vref) i(vdd)\nnoise v(vref) Vdd dec 25 0.1 1meg\n"
      + f"setplot noise1\nwrdata {M}/raw/bg_{name}.csv onoise_spectrum\n.endc\n.end\n")
    out = run_deck(f"bg_{name}", deck); vals = prints(out)
    csv = M/f"raw/bg_{name}.csv"
    if not csv.exists(): return name, dict(fail=out[-300:])
    r = integ(csv,1,0.1,500); r.update(integ_1_500=integ(csv,1,1,500)["integ_uV"],
        vref=vals.get("v(vref)"), idd_uA=abs(vals.get("i(vdd)",0))*1e6, fnoicor=fnoicor)
    return name, r

# ---------- PGA / OTA ----------
def pga_job(spec):
    name, groups, fnoicor, extra = spec
    t = (M/"src/pga_template.spice").read_text()
    # 096 transform: input m24->48, switches w1.25
    t = t.replace("w=10u l=2u m=24 par=24","w=10u l=2u m=48 par=48")
    t = t.replace("w=0.3u l=0.5u","w=1.25u l=0.5u")
    t = t.replace("Rf out inn 16k","Rf out inn 16186")
    out=[]
    for ln in t.splitlines():
        # only pga_core section devices (before .ends pga_core handled by name+first occurrence)
        out.append(ln)
    t = "\n".join(out)+"\n"
    # group scaling in BOTH cores (OTA family) W&L x2
    if "input" in groups:
        t = t.replace("w=10u l=2u m=48 par=48","w=20u l=4u m=48 par=48")
        t = t.replace("Xmp1 nd1a g1 nt nt pfet_03v3 w=10u l=2u m=8 par=8",
                      "Xmp1 nd1a g1 nt nt pfet_03v3 w=20u l=4u m=8 par=8")
        t = t.replace("Xmp2 nd2a g2 nt nt pfet_03v3 w=10u l=2u m=8 par=8",
                      "Xmp2 nd2a g2 nt nt pfet_03v3 w=20u l=4u m=8 par=8")
    if "fold" in groups:
        t = re.sub(r'(Xmnf[12] \S+ pb_fold vss vss nfet_03v3 )w=10u l=6u', r'\1w=20u l=12u', t)
    if "mir" in groups:
        t = re.sub(r'(Xmp(ref|out|c1|c2) .*?pfet_03v3 )w=10u l=2u', r'\1w=20u l=4u', t)
    if "tail" in groups:
        t = re.sub(r'(Xmtail .*?pfet_03v3 )w=10u l=1u', r'\1w=20u l=2u', t)
    t = t.replace(t.splitlines()[0], f"m100_{name}", 1)
    t = t.replace(".options", f".param fnoicor={fnoicor}\n{extra}.options", 1)
    vdd, lift = 3.0, 0.6
    t = re.sub(r'Vchop chop 0 PULSE\(.*\)', f'Vchop chop 0 {vdd+lift}', t)
    t = re.sub(r'Vchopb chop_b 0 PULSE\(.*\)', 'Vchopb chop_b 0 0', t)
    t = re.sub(r'Vchbr chbr 0 PULSE\(.*\)', 'Vchbr chbr 0 1.6', t)
    t = re.sub(r'Vchbrb chbr_b 0 PULSE\(.*\)', 'Vchbrb chbr_b 0 0', t)
    t = t.replace("Vin vin 0 1.45","Vin vin 0 1.45 ac 1")
    t = re.sub(r'\.ic .*\n','',t)
    t = re.sub(r'\.tran .*?\n\.control\nrun\nset filetype=ascii\nwrite .*?\n\.endc',
        f".control\nop\nprint v(out) i(vdd)\nnoise v(out) Vin dec 20 0.1 3meg\n"
        f"setplot noise1\nwrdata {M}/raw/pga_{name}.txt frequency onoise_spectrum inoise_spectrum\n.endc",
        t, flags=re.S)
    out_s = run_deck(f"pga_{name}", t); vals = prints(out_s)
    csv = M/f"raw/pga_{name}.txt"
    if not csv.exists(): return name, dict(fail=out_s[-300:])
    # wrdata with frequency: cols f, f, onoise, f, inoise (ngspice repeats x)
    a = np.loadtxt(csv)
    # detect inoise column: last column
    r = integ(csv, a.shape[1]-1, 0.1, 500)
    r.update(integ_1_500=integ(csv,a.shape[1]-1,1,500)["integ_uV"],
             vout=vals.get("v(out)"), idd_mA=abs(vals.get("i(vdd)",0))*1e3, fnoicor=fnoicor)
    return name, r

if __name__ == "__main__":
    bg_specs = [
        ("base",(),1,"","47p"), ("base_f0",(),0,"","47p"),
        ("pfetoff",(),1,".param pfet_03v3_noia=1\n","47p"),
        ("nfetoff",(),1,".param nfet_03v3_noia=1\n","47p"),
        ("sin_s2",("sin",),1,"","47p"), ("mir_s2",("mir",),1,"","47p"),
        ("spc_s2",("spc",),1,"","47p"), ("nfet_s2",("nfet",),1,"","47p"),
        ("all_s2",("sin","mir","spc","nfet"),1,"","47p"),
        ("cv470p",(),1,"","470p"), ("cv4n7",(),1,"","4.7n"),
        ("all_s2_cv4n7",("sin","mir","spc","nfet"),1,"","4.7n"),
        ("mir_s3",("mir3",),1,"","47p"), ("mir_nfet_s2",("mir","nfet"),1,"","47p"),
    ]
    pga_specs = [
        ("base",(),1,""), ("base_f0",(),0,""),
        ("pfetoff",(),1,".param pfet_03v3_noia=1\n"),
        ("nfetoff",(),1,".param nfet_03v3_noia=1\n"),
        ("input_s2",("input",),1,""), ("fold_s2",("fold",),1,""),
        ("mir_s2",("mir",),1,""), ("all_s2",("input","fold","mir","tail"),1,""),
        ("input_mir_s2",("input","mir"),1,""), ("tail_s2",("tail",),1,""),
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        bg = dict(ex.map(bg_job, bg_specs))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        pga = dict(ex.map(pga_job, pga_specs))
    for tag,res in (("BG",bg),("PGA",pga)):
        b = res["base"]
        for n,r in res.items():
            if "fail" in r: print(tag,n,"FAIL",r["fail"][-200:]); continue
            op = r.get("vref",r.get("vout")); idd=r.get("idd_uA",r.get("idd_mA"))
            bop = b.get("vref",b.get("vout")); bidd=b.get("idd_uA",b.get("idd_mA"))
            valid = FA.valid_variant(op,bop,idd,bidd)
            print(f"{tag} {n}: integ0.1-500={r['integ_uV']:.2f}uV 1-500={r['integ_1_500']:.2f} "
                  f"PSD1={r['psd1']:.0f} PSD100={r['psd100']:.0f} nV/rtHz OP={op:.4f} Idd={idd:.3f} valid={valid}",flush=True)
    json.dump(dict(bg=bg,pga=pga), open(M/"results/noise100.json","w"), indent=1)
    print("MISSION100_NOISE_DONE")
