#!/usr/bin/env python3
"""Mission093-C comparator MC/kick/CMFB + tran-noise/.noise system estimate.
GF180 3.3V schematic only, layout gated, no push, production HOLD, <=105C.
Fresh seeds 930xxx+. Labels [M] deck [E] arithmetic/estimate [U] unqualified.
ngspice-42: device noise is NOT in .tran (only explicit TRNOISE sources);
proven by repeat-deck identity check, then calibrated TRNOISE injection +
.noise PSD folding integration (estimate, not PSS/PNoise)."""
import subprocess, json, math, os, re, random, statistics as st
from concurrent.futures import ThreadPoolExecutor
import numpy as np
BASE=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery")
OUT=f"{BASE}/mission093_comp_noise"; NG=os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice")
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
CORN={"tt27":("typical",27,3.3),"ss105":("ss",105,3.0),"ffm40":("ff",-40,3.6)}
R={"op":[],"loop":[],"mc_dc":[],"mc_rmis":[],"mc_tran":[],"kick_mc":[],"cmfb_tran":[],
   "noise":[],"trnoise":[],"system":{}}
def hdr(corn,mismatch=0,seed=None,fnoi=0,glob=0):
    lib,temp,vdd=CORN[corn]
    s=f"m093 {corn}\n.include {PDK}/design.ngspice\n.param fnoicor={fnoi}\n"
    s+=f".param sw_stat_mismatch={mismatch}\n.param sw_stat_global={glob}\n"
    s+=f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice res_{lib}\n"
    s+=f".options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n"
    if seed is not None: s+=f".options seed={seed}\n"
    return s
def run(name,deck):
    open(f"{OUT}/decks/{name}.spice","w").write(deck)
    if os.path.exists(f"{OUT}/logs/{name}.log"):  # cache: log written only on completion
        return 0,open(f"{OUT}/logs/{name}.log").read()
    r=subprocess.run([NG,"-b",f"{OUT}/decks/{name}.spice"],capture_output=True,text=True,timeout=900)
    open(f"{OUT}/logs/{name}.log","w").write(r.stdout+r.stderr)
    return r.returncode,r.stdout+r.stderr
def csv(name):
    rows=[]
    try:
        for line in open(f"{OUT}/raw/{name}.csv"):
            p=line.split()
            if len(p)>=2:
                try: rows.append([float(x) for x in p])
                except ValueError: pass
    except FileNotFoundError: pass
    return rows
def pp(txt):
    return {m.group(1):float(m.group(2)) for m in re.finditer(r"^([vi]\([a-z0-9_]+\))\s*=\s*([-\d.e+]+)",txt,re.M)}
def pmap(fn,items,w=6):
    with ThreadPoolExecutor(max_workers=w) as ex: return list(ex.map(fn,items))
def stats(vals):
    v=[x for x in vals if x is not None and math.isfinite(x)]
    if not v: return {"n":0}
    sd=st.stdev(v) if len(v)>1 else 0.0
    # 95% CI on sigma (chi-square approx via Wilson-Hilferty-free: use normal approx on log sigma)
    se=sd/math.sqrt(2*(len(v)-1)) if len(v)>1 else 0
    return {"n":len(v),"mean":st.mean(v),"sigma":sd,"sigma_ci95":[sd-1.96*se,sd+1.96*se],
            "min":min(v),"max":max(v),"median":st.median(v),
            "p95_abs":float(np.percentile(np.abs(v),95)),"max_abs":max(abs(x) for x in v)}
PRE={"cmfb":"Xpre inp inn cp cn vdd 0 vrefcm vo vgaux nb preamp091 ccomp=15p {P}\n",
 "cmfb_half":"Xpre inp inn cp cn vdd 0 vrefcm vo vgaux nb preamp091 rbias=600k maintm=6 auxm=2 qm=1 ccomp=15p {P}\n",
 "open":"Xpre inp inn cp cn vdd 0 preamp090 {P}\n"}
# split-load variant generated from copied 091 block (rl1/rl2 for R-mismatch scenario)
_blk=open(f"{OUT}/src/blocks091_copy.spice").read()
_m=re.search(r"(\.subckt preamp091 .*?\.ends preamp091\n)",_blk,re.S)
_var=_m.group(1).replace("preamp091","preamp093r").replace(
 "Rl1 vdd outb {rload}","Rl1 vdd outb {rl1}").replace(
 "Rl2 vdd outp {rload}","Rl2 vdd outp {rl2}").replace(
 ".param rload=165k",".param rload=165k rl1=165k rl2=165k")
open(f"{OUT}/src/blocks093.spice","w").write(
 "*093: 091 copy + preamp093r split R loads (R-mismatch scenario only)\n"+_blk+"\n"+_var)

def op(item):
    tag,corn,var,kw=item; vdd=kw.get("vdd",CORN[corn][2] if kw.get("vdd_corner") else 3.3)
    vcm=kw.get("vcm",1.65); vid=kw.get("vid",0.0); vref=kw.get("vrefcm",1.65)
    d=hdr(corn,mismatch=kw.get("mismatch",0),seed=kw.get("seed"),glob=kw.get("glob",0))
    d+=f".include {OUT}/src/blocks093.spice\nVdd vdd 0 {vdd}\n"
    d+=f"Vinp inp 0 {vcm+vid/2:g}\nVinn inn 0 {vcm-vid/2:g}\nVrefcm vrefcm 0 {vref}\n"
    inst=kw.get("inst") or PRE[var].replace("{P}",kw.get("params",""))
    d+=inst
    if kw.get("bucket",True): d+=f"Cbp cp 0 {kw.get('bucket_pF',1)}p\nCbn cn 0 {kw.get('bucket_pF',1)}p\n"
    d+=".op\n.control\nrun\nprint v(cp) v(cn) v(vo) v(vgaux) i(vdd)\n.endc\n.end\n"
    if var=="open": d=d.replace("print v(cp) v(cn) v(vo) v(vgaux) i(vdd)","print v(cp) v(cn) i(vdd)")
    rc,txt=run(tag,d); p=pp(txt)
    rec={"deck":tag,"rc":rc,"corner":corn,"variant":var,"kw":{k:v for k,v in kw.items() if k not in("seed","inst")},"seed":kw.get("seed")}
    if "v(cp)" in p:
        rec.update(cm_V=(p["v(cp)"]+p["v(cn)"])/2,diff_V=p["v(cp)"]-p["v(cn)"],
                   vo_V=p.get("v(vo)"),vgaux_V=p.get("v(vgaux)"),idd_uA=-p["i(vdd)"]*1e6)
    R["op"].append(rec); return rec

# nominal gain per corner/variant (vid=1mV) for Vos referral
GAIN={}
for corn in CORN:
    for var in ("cmfb","cmfb_half"):
        r=op((f"nom_{corn}_{var}",corn,var,{"vid":0.001}))
        GAIN[(corn,var)]=r["diff_V"]/0.001 if r.get("diff_V") else 29.0
print("GAIN",GAIN,flush=True)

# ---- CMFB robustness OP grid ----
items=[]
for corn in CORN:
    for var in ("cmfb","cmfb_half"):
        items.append((f"op_{corn}_{var}",corn,var,{}))
        for rl in ("132k","198k"):
            items.append((f"op_{corn}_{var}_r{rl}",corn,var,{"params":f"rload={rl}"}))
        for vcm in (1.0,1.2,2.1,2.3):
            items.append((f"op_{corn}_{var}_vcm{vcm}",corn,var,{"vcm":vcm}))
        for vdd in (3.0,3.6):
            items.append((f"op_{corn}_{var}_vdd{vdd}",corn,var,{"vdd":vdd}))
        for dv in (-0.05,0.05):
            items.append((f"op_{corn}_{var}_vref{dv:+}",corn,var,{"vrefcm":1.65+dv}))
        items.append((f"op_{corn}_{var}_vid50m",corn,var,{"vid":0.05}))
        items.append((f"op_{corn}_{var}_vidm50m",corn,var,{"vid":-0.05}))
pmap(op,items); print("op grid",len(items),flush=True)

# ---- loop PM, ccomp15, bucket sweep, both variants ----
def loop(item):
    tag,corn,var,bucket=item
    d=hdr(corn)+f".include {OUT}/src/blocks093.spice\nVdd vdd 0 3.3\nVinp inp 0 1.65\nVinn inn 0 1.65\nVrefcm vrefcm 0 1.65\n"
    base="preamp091 ccomp=15p rd1=1g rd2=1g" if var=="cmfb" else \
         "preamp091 rbias=600k maintm=6 auxm=2 qm=1 ccomp=15p rd1=1g rd2=1g"
    d+=f"Xpre inp inn cp cn vdd 0 vrefcm vo vgaux nb {base}\n"
    d+="Rd1 vo vgauxx 800k\nRd2 vgauxx nb 200k\nVinj vgauxx vgaux DC 0 AC 1\n"
    d+=f"Cbp cp 0 {bucket}p\nCbn cn 0 {bucket}p\n.ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv vr(vgauxx) vi(vgauxx) vr(vgaux) vi(vgaux)\n.endc\n.end\n"
    rc,_=run(tag,d); pts=[]
    for r in csv(tag):
        if r[0]<=0: continue
        a,b,c,dd=r[1],r[3],r[5],r[7]; den=c*c+dd*dd
        if den==0: continue
        tr=-(a*c+b*dd)/den; ti=-(b*c-a*dd)/den
        pts.append((r[0],abs(complex(tr,ti)),math.degrees(math.atan2(ti,tr))))
    ugb=pm=None
    for i in range(1,len(pts)):
        if pts[i-1][1]>=1>pts[i][1]:
            f0,m0,p0=pts[i-1]; f1,m1,p1=pts[i]; t=math.log(m0)/math.log(m0/m1)
            ugb=f0*(f1/f0)**t; pm=180+(p0+(p1-p0)*t); break
    rec={"deck":tag,"rc":rc,"corner":corn,"variant":var,"bucket_pF":bucket,
         "T0_dB":20*math.log10(pts[0][1]) if pts else None,"ugb_Hz":ugb,"pm_deg":pm}
    R["loop"].append(rec); print(tag,rec,flush=True); return rec
pmap(loop,[(f"loop_{c}_{v}_b{b}",c,v,b) for c in CORN for v in ("cmfb","cmfb_half") for b in (0.5,1,2)])

# ---- DC offset MC, fresh seeds, larger n ----
def mc_dc(item):
    seed,corn,var=item
    r=op((f"mcdc_{corn}_{var}_s{seed}",corn,var,{"mismatch":1,"seed":seed}))
    rec={"seed":seed,"corner":corn,"variant":var,"cm_V":r.get("cm_V"),
         "vos_mV":-r["diff_V"]/GAIN[(corn,var)]*1e3 if r.get("diff_V") is not None else None,
         "idd_uA":r.get("idd_uA")}
    R["mc_dc"].append(rec); return rec
pmap(mc_dc,[(930001+i,"tt27","cmfb_half") for i in range(100)]+
           [(930201+i,"ss105","cmfb_half") for i in range(60)]+
           [(930401+i,"ffm40","cmfb_half") for i in range(60)]+
           [(930601+i,"tt27","cmfb") for i in range(60)])
print("mc_dc done",flush=True)
# global-variation scenario (sw_stat_global=1, mismatch on) tt n=40
def mc_glob(seed):
    r=op((f"mcglob_tt27_s{seed}","tt27","cmfb_half",{"mismatch":1,"seed":seed,"glob":1}))
    rec={"seed":seed,"corner":"tt27","variant":"cmfb_half_global","cm_V":r.get("cm_V"),
         "vos_mV":-r["diff_V"]/GAIN[("tt27","cmfb_half")]*1e3 if r.get("diff_V") is not None else None,
         "idd_uA":r.get("idd_uA")}
    R["mc_dc"].append(rec); return rec
pmap(mc_glob,[930801+i for i in range(40)])

# ---- R-load mismatch scenario: sigma_R=0.5% each load [E assumed, no PDK R mismatch in deck] ----
def mc_rmis(item):
    seed,sigr=item; rng=random.Random(seed)
    rl1=165e3*(1+rng.gauss(0,sigr)); rl2=165e3*(1+rng.gauss(0,sigr))
    inst=(f"Xpre inp inn cp cn vdd 0 vrefcm vo vgaux nb preamp093r "
          f"rbias=600k maintm=6 auxm=2 qm=1 ccomp=15p rl1={rl1:.1f} rl2={rl2:.1f}\n")
    r=op((f"mcrmis_s{seed}","tt27","cmfb_half",{"mismatch":1,"seed":seed,"inst":inst}))
    rec={"seed":seed,"sigma_R":sigr,"rl1":rl1,"rl2":rl2,"cm_V":r.get("cm_V"),
         "vos_mV":-r["diff_V"]/GAIN[("tt27","cmfb_half")]*1e3 if r.get("diff_V") is not None else None}
    R["mc_rmis"].append(rec); return rec
pmap(mc_rmis,[(931001+i,0.005) for i in range(80)])
print("mc_rmis done",flush=True)

# ---- tran decks: kick + decision bisection ----
def tran_deck(corn,var,vid=0.005,vcm=1.65,mismatch=0,seed=None,stop="1.7u",step="0.5n",trnoise=None):
    d=hdr(corn,mismatch=mismatch,seed=seed)
    d+=f".include {OUT}/src/blocks093.spice\nVdd vdd 0 3.3\nCinp inp 0 2p\nCinn inn 0 2p\n"
    if trnoise:  # diff trnoise source in series with inp fixture
        na,nt,nalpha,namp=trnoise
        d+=f"Vn nz 0 DC 0 TRNOISE({na:g} {nt:g} {nalpha:g} {namp:g})\n"
        d+=f"Vinp0 inp0 0 {vcm+vid/2:g}\nRinp inp0 inp 0.01\nEadd inpx 0 inp nz 1\n"
        # inp driven via 0.01 ohm from inp0; noise added through Eadd to a second cap node is
        # not used: instead inject via current-free series source below (rewritten by caller flag)
    d+=f".ic v(inp)={vcm+vid/2:g} v(inn)={vcm-vid/2:g}\n"
    d+="Vclk1 clk1n 0 PULSE(3.3 0 0.5u 2n 2n 0.4u 10u)\nVclk2 clk2 0 PULSE(0 3.3 0.52u 2n 2n 0.4u 10u)\n"
    d+="Vpb1 pb_t1 0 2.15\nVpb2 pb_t2 0 0.95\nVrefcm vrefcm 0 1.65\n"
    cp,cn="inp","inn"
    if var!="base":
        v=var.replace("_b1p","")
        d+=PRE[v].replace("{P}","")
        if var.endswith("_b1p"): d+="Cbp cp 0 1p\nCbn cn 0 1p\n"
        cp,cn="cp","cn"
    d+=f"Xcmp {cp} {cn} outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 va vb comp091\n"
    d+=f"Clp outp 0 20f\nClb outb 0 20f\n.ic v(outp)=3.3 v(outb)=3.3\n.tran {step} {stop} 0 {step}\n.control\nrun\nset filetype=ascii\n"
    return d
def kick(item):
    seed,corn,vid=item; var="cmfb_half_b1p"
    tag=f"kickmc_{corn}_vid{vid*1e3:g}m_s{seed}"
    d=tran_deck(corn,var,vid=vid,mismatch=1,seed=seed)
    d+=f"wrdata {OUT}/raw/{tag}.csv v(inp) v(inn) v(outp) v(outb) i(vdd) v(cp) v(cn)\n.endc\n.end\n"
    rc,_=run(tag,d); rows=csv(tag); ev=[r for r in rows if r[0]>=0.5e-6]
    if not ev:
        rec={"seed":seed,"corner":corn,"vid_mV":vid*1e3,"rc":rc,"error":"no rows"}; R["kick_mc"].append(rec); return rec
    vcm=1.65; cm=[(r[1]+r[3])/2-vcm for r in ev]; diff=[(r[1]-r[3])-vid for r in ev]
    delay=None
    for r in ev:
        if r[0]>=0.52e-6 and abs(r[5]-r[7])>1.0: delay=(r[0]-0.52e-6)*1e9; break
    at=lambda tus,arr: min(zip([r[0] for r in ev],arr),key=lambda x:abs(x[0]-tus*1e-6))[1]
    pre=[-r[9] for r in rows if 0.40e-6<=r[0]<=0.49e-6]
    en=sum(-r[9]*3.3*0.5e-9 for r in rows if 0.5e-6<=r[0]<=1.1e-6)
    rec={"seed":seed,"corner":corn,"vid_mV":vid*1e3,"rc":rc,
         "cm_peak_mV":max(cm)*1e3,"cm_pp_mV":(max(cm)-min(cm))*1e3,
         "diff_peak_abs_mV":max(abs(x) for x in diff)*1e3,"delay_ns":delay,
         "idd_static_uA":sum(pre)/len(pre)*1e6 if pre else None,"energy_pJ_0.5_1.1us":en*1e12,
         "correct":bool((at(0.90,[r[5]-r[7] for r in ev])>0)==(vid>0))}
    R["kick_mc"].append(rec); return rec
pmap(kick,[(932001+i,"tt27",0.005) for i in range(32)]+
          [(932101+i,"ss105",0.005) for i in range(16)]+
          [(932201+i,"tt27",0.001) for i in range(16)])
print("kick_mc done",flush=True)

def mc_tran(item):
    seed,corn,var=item; lo,hi=-4e-3,4e-3
    for it in range(6):
        vid=(lo+hi)/2; tag=f"mct_{corn}_{var}_s{seed}_i{it}"
        d=tran_deck(corn,var,vid=vid,mismatch=1,seed=seed,stop="0.95u",step="2n")
        d+=f"wrdata {OUT}/raw/{tag}.csv v(outp) v(outb)\n.endc\n.end\n"
        rc,_=run(tag,d); rows=csv(tag)
        od=0
        if rows:
            r=min(rows,key=lambda x:abs(x[0]-0.90e-6)); od=r[1]-r[3]
        if od>0: hi=vid
        else: lo=vid
    rec={"seed":seed,"corner":corn,"variant":var,"vos_mV":-(lo+hi)/2*1e3,
         "bracket_mV":[lo*1e3,hi*1e3],"saturated":bool(lo<=-3.9e-3 or hi>=3.9e-3)}
    R["mc_tran"].append(rec); print("mct",rec,flush=True); return rec
pmap(mc_tran,[(933001+i,"tt27","cmfb_half_b1p") for i in range(16)]+
             [(933101+i,"ss105","cmfb_half_b1p") for i in range(8)]+
             [(933201+i,"tt27","base") for i in range(8)])
print("mc_tran done",flush=True)

# ---- CMFB tran robustness: startup / steps / overdrive recovery ----
def cmfb_tran(item):
    tag,corn,kind=item
    d=hdr(corn)+f".include {OUT}/src/blocks093.spice\n"
    if kind.startswith("start"):
        ramp=float(kind[5:])  # us
        d+=f"Vdd vdd 0 PWL(0 0 {ramp}u 3.3 200u 3.3)\nVrefcm vrefcm 0 PWL(0 0 {ramp}u 1.65 200u 1.65)\n"
        d+="Vinp inp 0 1.65\nVinn inn 0 1.65\n"; stop=f"{ramp+30}u"; step="20n"
    elif kind=="vddstep":
        d+="Vdd vdd 0 PWL(0 3.0 2u 3.0 2.1u 3.6 12u 3.6)\nVrefcm vrefcm 0 1.65\nVinp inp 0 1.65\nVinn inn 0 1.65\n"
        stop="12u"; step="5n"
    elif kind=="vcmstep":
        d+="Vdd vdd 0 3.3\nVrefcm vrefcm 0 1.65\nVinp inp 0 PWL(0 1.2 2u 1.2 2.05u 2.1 12u 2.1)\nVinn inn 0 PWL(0 1.2 2u 1.2 2.05u 2.1 12u 2.1)\n"
        stop="12u"; step="5n"
    elif kind=="overdrive":
        d+="Vdd vdd 0 3.3\nVrefcm vrefcm 0 1.65\n"
        d+="Vinp inp 0 PWL(0 1.675 2u 1.675 2.05u 1.65 14u 1.65)\nVinn inn 0 PWL(0 1.625 2u 1.625 2.05u 1.65 14u 1.65)\n"
        stop="14u"; step="5n"
    elif kind=="vrefstep":
        d+="Vdd vdd 0 3.3\nVrefcm vrefcm 0 PWL(0 1.60 2u 1.60 2.05u 1.70 14u 1.70)\nVinp inp 0 1.65\nVinn inn 0 1.65\n"
        stop="14u"; step="5n"
    d+=PRE["cmfb_half"].replace("{P}","")+"Cbp cp 0 1p\nCbn cn 0 1p\n"
    d+=f".tran {step} {stop}\n.control\nrun\nset filetype=ascii\nwrdata {OUT}/raw/{tag}.csv v(cp) v(cn) v(vo) i(vdd)\n.endc\n.end\n"
    rc,_=run(tag,d); rows=csv(tag)
    cm=[(r[0],(r[1]+r[3])/2,r[1]-r[3]) for r in rows]
    rec={"deck":tag,"rc":rc,"corner":corn,"kind":kind}
    if cm:
        rec.update(cm_final_V=cm[-1][1],cm_min_V=min(c[1] for c in cm),cm_max_V=max(c[1] for c in cm),
                   diff_final_mV=cm[-1][2]*1e3)
        # settle: last time |cm-target|>5mV after event (target=final for steps, 1.65 else)
        tgt=cm[-1][1] if kind in("vrefstep",) else 1.65
        ev_t={"vddstep":2e-6,"vcmstep":2e-6,"overdrive":2.05e-6,"vrefstep":2.05e-6}.get(kind,0)
        bad=[c[0] for c in cm if c[0]>=ev_t and abs(c[1]-tgt)>0.005]
        rec["settle_5mV_us_after_event"]=((max(bad)-ev_t)*1e6 if bad else 0.0)
        if kind=="overdrive":
            rec["cm_at_overdrive_V"]=min(cm,key=lambda c:abs(c[0]-1.9e-6))[1]
    R["cmfb_tran"].append(rec); print(tag,rec,flush=True); return rec
pmap(cmfb_tran,[(f"cmfb_{c}_{k}",c,k) for c in ("tt27","ss105") for k in
                ("start1","start10","start100","vddstep","vcmstep","overdrive","vrefstep")]+
               [("cmfb_ffm40_start10","ffm40","start10"),("cmfb_ffm40_overdrive","ffm40","overdrive")])

# ---- .noise: comparator preamp f0/f1 all corners ----
def comp_noise(item):
    corn,fnoi=item; tag=f"compnoise_{corn}_f{fnoi}"
    d=hdr(corn,fnoi=fnoi)+f".include {OUT}/src/blocks093.spice\nVdd vdd 0 3.3\n"
    d+="Vinp inp 0 DC 1.65 AC 0.5\nVinn inn 0 DC 1.65 AC -0.5\nVrefcm vrefcm 0 1.65\n"
    d+=PRE["cmfb_half"].replace("{P}","")+"Cbp cp 0 1p\nCbn cn 0 1p\nEout out 0 cp cn 1\n"
    d+=".control\nop\nprint v(cp) v(cn) i(vdd)\nnoise v(out) Vinp dec 20 1 30meg\nsetplot noise1\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv frequency onoise_spectrum inoise_spectrum\n.endc\n.end\n"
    rc,txt=run(tag,d); rows=csv(tag)
    f=np.array([r[0] for r in rows]); ino=np.array([r[5] for r in rows])  # V/rtHz in-ref
    def integ(f1,f2):
        m=(f>=f1)&(f<=f2); return float(np.sqrt(np.trapz(ino[m]**2,f[m]))*1e6)
    rec={"deck":tag,"rc":rc,"corner":corn,"fnoicor":fnoi,
         "spot_nVrtHz":{str(fr):float(np.interp(fr,f,ino)*1e9) for fr in (10,100,1000,10000,100000,1000000)},
         "integ_uV_1_500Hz":integ(1,500),"integ_uV_10Hz_1MHz":integ(10,1e6),
         "integ_uV_10Hz_10MHz":integ(10,1e7),"integ_uV_1Hz_30MHz":integ(1,3e7)}
    R["noise"].append(rec); print(tag,rec,flush=True); return rec
pmap(comp_noise,[(c,f) for c in CORN for f in (0,1)])

# ---- .noise: PGA (091 template deck, ss105 lift0.6) f0/f1; tt27 variant by lib/temp/vdd/clocks ----
tmpl=open(f"{BASE}/mission091_pga/decks/pganoise_v2lift_ss105_f1.spice").read()
def pga_noise(item):
    corn,fnoi=item; tag=f"pganoise_{corn}_f{fnoi}"; t=tmpl
    t=t.replace(t.splitlines()[0],tag,1)
    t=t.replace(".param fnoicor=1",f".param fnoicor={fnoi}")
    if corn=="tt27":
        t=t.replace("sm141064.ngspice ss\n","sm141064.ngspice typical\n")
        t=t.replace("sm141064.ngspice res_ss","sm141064.ngspice res_typical")
        t=t.replace(".options temp=105",".options temp=27")
        t=t.replace("Vdd vdd 0 3.0","Vdd vdd 0 3.3")
        t=t.replace("Vchn chn 0 3.6","Vchn chn 0 3.9").replace("Vchp chp 0 3.0","Vchp chp 0 3.3")
    t=re.sub(r"wrdata \S+_ac\.txt",f"wrdata {OUT}/raw/{tag}_ac.csv",t)
    t=re.sub(r"wrdata \S+\.txt frequency",f"wrdata {OUT}/raw/{tag}.csv frequency",t)
    rc,txt=run(tag,t); rows=csv(tag)
    f=np.array([r[0] for r in rows]); ino=np.array([r[5] for r in rows])
    fc=409600.0
    def fold(kmax):
        fb=np.linspace(1,500,400); sb=np.zeros_like(fb)
        for k in range(1,kmax+1,2):
            w=8/(math.pi**2*k**2)
            sb+=w*(np.interp(k*fc+fb,f,ino**2)+np.interp(k*fc-fb,f,ino**2))/2
        return float(np.sqrt(np.trapz(sb,fb))*1e6)
    def integ(f1,f2):
        m=(f>=f1)&(f<=f2); return float(np.sqrt(np.trapz(ino[m]**2,f[m]))*1e6)
    rec={"deck":tag,"rc":rc,"corner":corn,"fnoicor":fnoi,"fc_Hz":fc,
         "psd_fc_nVrtHz":float(np.interp(fc,f,ino)*1e9),
         "spot_nVrtHz":{str(fr):float(np.interp(fr,f,ino)*1e9) for fr in (10,100,1000,10000,100000,409600,1000000)},
         "unchopped_integ_uV_1_500Hz":integ(1,500),
         "fold_uV_k1":fold(1),"fold_uV_k1_3":fold(3),"fold_uV_k1_7":fold(7),
         "fold_uV_k1_15":fold(15) if 15*fc<3e6 else None}
    R["noise"].append(rec); print(tag,rec,flush=True); return rec
pmap(pga_noise,[("ss105",0),("ss105",1),("tt27",0),("tt27",1)])

# ---- tran-noise attempt 1: device-only repeat identity (no TRNOISE source) ----
def trn_identity(seed):
    tag=f"trn_devonly_s{seed}"
    d=tran_deck("tt27","cmfb_half_b1p",vid=0.001,seed=seed,stop="0.95u",step="1n")
    d+=f"wrdata {OUT}/raw/{tag}.csv v(outp) v(outb) v(inp)\n.endc\n.end\n"
    rc,_=run(tag,d); rows=csv(tag)
    return {"seed":seed,"rc":rc,"n":len(rows),
            "outdiff_0.9us":(min(rows,key=lambda r:abs(r[0]-0.9e-6))[1]-min(rows,key=lambda r:abs(r[0]-0.9e-6))[3]) if rows else None,
            "hash":hash(tuple(round(r[1],9) for r in rows))}
idn=[trn_identity(s) for s in (1,2,3)]
R["trnoise"].append({"test":"device_only_tran_repeat_seeds","results":idn,
  "identical":len(set(x["hash"] for x in idn))==1,
  "note":"[M] seed changes nothing without TRNOISE source: no device noise in .tran"})
print("trn identity",R["trnoise"][-1],flush=True)

# ---- tran-noise attempt 2: calibrated TRNOISE into preamp, sampled output ----
# Latch+TRNOISE deck aborts in ngspice-42 (timestep too small at clock edge,
# t=0.5u, all variants tried: E-source, series source, PWL clocks, gear) [M];
# recorded below. Working form: preamp+bucket only, series TRNOISE+Rser,
# sample diff output at nominal latch time 0.52u, refer by DC gain [E].
comp_f1=[r for r in R["noise"] if r["deck"]=="compnoise_tt27_f1"][0]
S_white=(comp_f1["spot_nVrtHz"]["100000"]*1e-9)**2
NT=5e-9; NA=math.sqrt(S_white/(2*NT))
def trn_latch_attempt():
    tag="trn_latch_attempt"
    d=hdr("tt27",seed=934001)+f".include {OUT}/src/blocks093.spice\nVdd vdd 0 3.3\n"
    d+=f"Vinp0 inp0 0 1.65005\nVn inpx inp0 DC 0 TRNOISE({NA:g} {NT:g} 0 0)\nRser inpx inp 1k\nVinn inn 0 1.64995\nCinp inp 0 2p\nCinn inn 0 2p\n"
    d+="Vclk1 clk1n 0 PULSE(3.3 0 0.5u 2n 2n 0.4u 10u)\nVclk2 clk2 0 PULSE(0 3.3 0.52u 2n 2n 0.4u 10u)\n"
    d+="Vpb1 pb_t1 0 2.15\nVpb2 pb_t2 0 0.95\nVrefcm vrefcm 0 1.65\n"
    d+=PRE["cmfb_half"].replace("{P}","")+"Cbp cp 0 1p\nCbn cn 0 1p\n"
    d+="Xcmp cp cn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 va vb comp091\nClp outp 0 20f\nClb outb 0 20f\n"
    d+=".ic v(outp)=3.3 v(outb)=3.3\n.tran 1n 0.93u 0 1n\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv v(outp) v(outb)\n.endc\n.end\n"
    rc,txt=run(tag,d)
    abort=[l for l in txt.splitlines() if "Timestep too small" in l]
    return {"test":"trnoise_plus_latch_attempt","rc":rc,"abort":abort[:1],
            "note":"[M] ngspice-42 timestep abort at clock edge; latch decision tran-noise NOT obtained"}
R["trnoise"].append(trn_latch_attempt()); print(R["trnoise"][-1],flush=True)
def trn_comp(item):
    seed,vid=item; tag=f"trnpre_s{seed}_vid{vid*1e6:g}u"
    d=hdr("tt27",seed=seed)+f".include {OUT}/src/blocks093.spice\nVdd vdd 0 3.3\n"
    d+=f"Vinp0 inp0 0 {1.65+vid/2:g}\nVn inpx inp0 DC 0 TRNOISE({NA:g} {NT:g} 0 0)\nRser inpx inp 1k\n"
    d+=f"Vinn inn 0 {1.65-vid/2:g}\nCinp inp 0 2p\nCinn inn 0 2p\nVrefcm vrefcm 0 1.65\n"
    d+=PRE["cmfb_half"].replace("{P}","")+"Cbp cp 0 1p\nCbn cn 0 1p\n"
    d+=".tran 1n 0.93u 0 1n\n.control\nrun\nset filetype=ascii\n"
    d+=f"wrdata {OUT}/raw/{tag}.csv v(cp) v(cn) v(inp)\n.endc\n.end\n"
    rc,txt=run(tag,d); rows=csv(tag); gain=GAIN[("tt27","cmfb_half")]
    if not rows: return {"seed":seed,"vid_uV":vid*1e6,"rc":rc,"error":"no rows"}
    t=np.array([r[0] for r in rows]); diff=np.array([r[1]-r[3] for r in rows])
    i=np.argmin(np.abs(t-0.52e-6)); m=(t>0.05e-6)&(t<0.5e-6)
    return {"seed":seed,"vid_uV":vid*1e6,"rc":rc,
            "diff_out_0.52us_mV":float(diff[i]*1e3),
            "equiv_input_noise_uV":float((diff[i]-gain*vid)/gain*1e6),
            "diff_out_std_pre_mV":float(np.std(diff[m])*1e3),
            "abort":bool("Timestep too small" in txt)}
for vid in (0.0,100e-6,200e-6):
    res=pmap(trn_comp,[(934001+i,vid) for i in range(16)])
    eq=[r["equiv_input_noise_uV"] for r in res if "equiv_input_noise_uV" in r]
    R["trnoise"].append({"test":"trnoise_preamp_sampled","vid_uV":vid*1e6,"NA_V":NA,"NT_s":NT,
        "S_white_V2Hz":S_white,"n":len(res),"equiv_input_noise_uV":stats(eq),
        "diff_out_std_pre_mV_mean":st.mean([r["diff_out_std_pre_mV"] for r in res if "diff_out_std_pre_mV" in r]),
        "aborts":sum(r.get("abort",False) for r in res),"per_seed":res})
    print("trnpre",vid,R["trnoise"][-1]["equiv_input_noise_uV"],flush=True)

# ---- system SNDR20 estimate [E]: PGA fold (f0/f1) RSS 086 ADC behavioural ----
adc=json.load(open(f"{BASE}/mission086_analog/results/results086_adc.json"))
sel=adc["sndr500_behavioural"]["amp20mV_g8_select_ktc2_inW4_fold_ref30"]["median"]
sel8=adc["sndr500_behavioural"]["amp20mV_g8_select_ktc8_inW4_fold_ref30"]["median"]
def noise_from_sndr(amp,sndr): return amp/math.sqrt(2)/10**(sndr/20)*1e6
def sndr(amp,tot_uV): return 20*math.log10(amp/math.sqrt(2)*1e6/tot_uV)
adc_uV=noise_from_sndr(0.020,sel); adc8_uV=noise_from_sndr(0.020,sel8)
sysd={"adc086_select_ktc2_median_dB_at20mV_g8":sel,"adc_side_uV":adc_uV,
      "adc086_select_ktc8_median_dB":sel8,"adc_side_ktc8_uV":adc8_uV,"per_pga":{}}
for r in R["noise"]:
    if not r["deck"].startswith("pganoise"): continue
    fold=r["fold_uV_k1_7"]
    for nm,au in (("ktc2",adc_uV),("ktc8",adc8_uV)):
        tot=math.sqrt(fold**2+au**2)
        sysd["per_pga"][f"{r['deck']}_{nm}"]={"pga_fold_uV":fold,"adc_uV":au,"total_uV":tot,
            "sndr20_dB":sndr(0.020,tot),"gate85_pass":bool(sndr(0.020,tot)>=85)}
    # unchopped (chop-off) referral for flicker-policy contrast
    tot=math.sqrt(r["unchopped_integ_uV_1_500Hz"]**2+adc_uV**2)
    sysd["per_pga"][f"{r['deck']}_unchopped_ktc2"]={"pga_unchopped_uV":r["unchopped_integ_uV_1_500Hz"],
        "total_uV":tot,"sndr20_dB":sndr(0.020,tot),"gate85_pass":bool(sndr(0.020,tot)>=85)}
# comparator decision-noise referral scenarios [E]: sigma_comp in-ref integrated
# 10Hz-1MHz divided by assumed PGA(8)x integrator swing gain to comp input Gint.
for r in R["noise"]:
    if r["deck"].startswith("compnoise"):
        sysd.setdefault("comp_referral",{})[r["deck"]]={}
        for gint in (1,4,16,64):
            ref=r["integ_uV_10Hz_1MHz"]/(8*gint)
            sysd["comp_referral"][r["deck"]][f"Gint{gint}"]={"comp_sigma_uV":r["integ_uV_10Hz_1MHz"],
                "referred_to_meter_input_uV":ref}
R["system"]=sysd

# ---- summaries ----
summ={}
for corn in CORN:
    for var in ("cmfb_half","cmfb","cmfb_half_global"):
        v=[r["vos_mV"] for r in R["mc_dc"] if r["corner"]==corn and r["variant"]==var]
        cm=[r["cm_V"] for r in R["mc_dc"] if r["corner"]==corn and r["variant"]==var]
        if v: summ[f"mcdc_{corn}_{var}"]={"vos_mV":stats(v),"cm_V":stats(cm)}
summ["mc_rmis_tt27_sigR0.5pct"]={"vos_mV":stats([r["vos_mV"] for r in R["mc_rmis"]]),
                                 "cm_V":stats([r["cm_V"] for r in R["mc_rmis"]])}
for corn in CORN:
    for var in ("cmfb_half_b1p","base"):
        v=[r["vos_mV"] for r in R["mc_tran"] if r["corner"]==corn and r["variant"]==var]
        if v: summ[f"mctran_{corn}_{var}"]={"vos_mV":stats(v)}
for corn in CORN:
    for vid in (5.0,1.0):
        sel=[r for r in R["kick_mc"] if r["corner"]==corn and r["vid_mV"]==vid]
        if sel: summ[f"kick_{corn}_vid{vid:g}m"]={
            "cm_peak_mV":stats([r["cm_peak_mV"] for r in sel]),
            "cm_pp_mV":stats([r["cm_pp_mV"] for r in sel]),
            "diff_peak_abs_mV":stats([r["diff_peak_abs_mV"] for r in sel]),
            "delay_ns":stats([r["delay_ns"] for r in sel]),
            "idd_static_uA":stats([r["idd_static_uA"] for r in sel]),
            "energy_pJ":stats([r["energy_pJ_0.5_1.1us"] for r in sel]),
            "correct":f"{sum(r['correct'] for r in sel)}/{len(sel)}"}
R["summary"]=summ
json.dump(R,open(f"{OUT}/results/results093.json","w"),indent=1)
print(json.dumps(summ,indent=1))
print("SYSTEM",json.dumps(sysd,indent=1))
print("DONE decks op",len(R["op"]),"mc_tran",len(R["mc_tran"]),"kick",len(R["kick_mc"]))
