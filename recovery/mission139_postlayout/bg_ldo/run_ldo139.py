#!/usr/bin/env python3
"""Mission139 LDO136 post-layout: schematic (Mission136 deck) vs +Magic136
PEX caps (intent) vs as-drawn (PEX + na short). PVT/supply/load AC+OP,
noise, startup, brownout, mismatch MC."""
import json, math, pathlib, re, statistics as st, subprocess
from concurrent.futures import ThreadPoolExecutor
HERE=pathlib.Path(__file__).resolve().parent; REC=HERE.parents[1]
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
CONDS={"tt-40":("typical",-40),"tt27":("typical",27),"tt105":("typical",105),
 "ss-40":("ss",-40),"ss27":("ss",27),"ss105":("ss",105),
 "ff-40":("ff",-40),"ff27":("ff",27),"ff105":("ff",105)}
PARAMS=("cc=6e-12 rz=100000 cff=1e-11 cfb=6e-12 cfo=1e-14 rg=1000 ibuf=0.0002 "
 "bufm=32 passm=200 prem=100 cgpre=5e-12 rgpd=3.3e+06 revm=8 revl=5e-07 cmpa=1 cmpb=1 "
 "pullm=32 divl=15.78e-06 tailm=2 cmpw=2e-06 cmpl=2e-06 loadm=1 invpm=1 invpl=2e-06 "
 "invnm=1 invnl=2e-06 pdm=1 pdw=1e-06 pdl=5e-06 pdnbm=0.0001 pdbm=0.0001 pddm=0.0001 "
 "pdgrm=0.0001 pdgcm=0.0001 hysm=0.0001 alnm=0.0001")
def deck(name,cond,variant,vdd=3.3,iload=0.005,kind="ac",seed=None,fnoicor=0):
    lib,temp=CONDS[cond]
    pex=f".include {HERE}/pex_ldo136.spice\n" if variant in("pex","asdrawn") else ""
    short="Rshort139 xldo.xerr.na xldo.na 0.01\n" if variant=="asdrawn" else ""
    mm=1 if seed else 0
    head=f"""{name}
.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice
.param fnoicor={fnoicor}
.param sw_stat_mismatch={mm}
.param sw_stat_global=0
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {lib}
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice res_{lib}
.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6
{'.options seed='+str(seed) if seed else ''}
.include {REC}/mission049_adc_bias/blocks049.spice
.include {REC}/mission051_iter/blocks051.spice
.include {REC}/mission054_iter/blocks054.spice
.include {REC}/mission136_ldo_shrink/sim/ldo136.spice
"""
    if kind=="start":
        ramp=1e-6 if "r1u" in name else 1e-5
        vsrc=f"Vdd vdd 0 PWL(0 0 {ramp} {vdd} 0.00061 {vdd})\nVref vref 0 PWL(0 0 {ramp} 1.216 0.00061 1.216)\n"
        extra=".ic v(oc)=0 v(out)=0 v(vpre)=0 v(vsw)=0 v(gpre)=0 v(fb)=0 v(fbx)=0\n"
        ctrl=f".tran 1e-07 0.00061 0 5e-07 uic\n.control\nrun\nset filetype=ascii\nwrdata {HERE}/raw/{name}.csv v(out) v(vdd) i(vdd) v(vpre) v(gpre)\n.endc\n.end\n"
    elif kind.startswith("brown"):
        drop,dur=(0.7,10e-6) if kind=="brown07" else (2.3,50e-6)
        vsrc=(f"Vdd vdd 0 PWL(0 {vdd} 20u {vdd} 21u {vdd-drop} {21e-6+dur} {vdd-drop} "
              f"{22e-6+dur} {vdd} 200u {vdd})\nVref vref 0 DC 1.216 AC 0\n")
        extra=""; ctrl=(f".tran 100n 200u 0 500n\n.control\nrun\nset filetype=ascii\n"
          f"wrdata {HERE}/raw/{name}.csv v(out) v(vdd) i(vdd) v(vpre) v(gpre) v(xldo.cout2) v(vsw)\n.endc\n.end\n")
    else:
        vsrc=f"Vdd vdd 0 DC {vdd} AC 1\nVref vref 0 DC 1.216 AC 0\n"; extra=""
        if kind=="ac":
            ctrl=(f".control\nop\nprint v(out) i(vdd) v(vpre) v(gpre) v(xldo.na) v(xldo.nb) v(xldo.xerr.na) v(fb)\n"
                  f"ac dec 20 10 100meg\nset filetype=ascii\nwrdata {HERE}/raw/{name}.csv vm(out)\n.endc\n.end\n")
        elif kind=="noise":
            ctrl=(f".control\nop\nprint v(out) i(vdd)\nnoise v(out) Vdd dec 25 0.1 1meg\nsetplot noise1\n"
                  f"wrdata {HERE}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
        else: # op only (MC)
            ctrl=".control\nop\nprint v(out) i(vdd) v(gpre) v(xldo.na) v(xldo.xerr.na)\n.endc\n.end\n"
    body=f"""{vsrc}Rpre vdd vsw 5
Cpre vpre 0 1e-07
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=2
Xldo vref out vdd 0 pb_tail pb_fold nb_cascn vdd vsw vpre fb fbx ns gc gpre ldo136 {PARAMS}
Rfb fb fbx 0.01
Iload out 0 {iload}
Cout oc 0 1.5e-07
Resr out oc 0.05
Rbleed out 0 24930
Dclamp 0 out dmod
.model dmod d(is=1e-14)
.nodeset v(out)=2.493 v(vpre)={vdd} v(vsw)={vdd} v(gpre)=0 v(fb)=1.216 v(fbx)=1.216
{extra}{pex}{short}{ctrl}"""
    return head+body

JOBS=[]
def add(name,cond,variant,**kw): JOBS.append((name,deck(name,cond,variant,**kw),kw))
for c in CONDS: add(f"ldo_pex_{c}_v3p3_il5m",c,"pex")
for c in ("tt27","ss105","ff-40"):
    add(f"ldo_sch_{c}_v3p3_il5m",c,"sch"); add(f"ldo_asdrawn_{c}_v3p3_il5m",c,"asdrawn")
add("ldo_pex_tt27_v3p0_il5m","tt27","pex",vdd=3.0); add("ldo_pex_tt27_v3p6_il5m","tt27","pex",vdd=3.6)
add("ldo_pex_ss105_v3p0_il5m","ss105","pex",vdd=3.0); add("ldo_pex_ff-40_v3p6_il5m","ff-40","pex",vdd=3.6)
for c in ("tt27","ss105"):
    add(f"ldo_pex_{c}_v3p3_il0p1m",c,"pex",iload=0.0001)
    add(f"ldo_pex_{c}_v3p3_il10m",c,"pex",iload=0.010)
    add(f"ldo_pex_{c}_noise",c,"pex",kind="noise",fnoicor=1)
    add(f"ldo_sch_{c}_noise",c,"sch",kind="noise",fnoicor=1)
add("ldo_pex_tt27_start_il0p1m_r10u","tt27","pex",iload=0.0001,kind="start")
add("ldo_sch_tt27_start_il0p1m_r10u","tt27","sch",iload=0.0001,kind="start")
add("ldo_asdrawn_tt27_start_il0p1m_r10u","tt27","asdrawn",iload=0.0001,kind="start")
add("ldo_pex_ss105_start_il5m_r10u","ss105","pex",kind="start")
add("ldo_pex_ff-40_start_il0p1m_r1u","ff-40","pex",iload=0.0001,kind="start")
add("ldo_pex_tt27_brown07_il5m","tt27","pex",kind="brown07")
add("ldo_pex_tt27_brown23_il5m","tt27","pex",kind="brown23")
add("ldo_pex_ss105_brown07_il0p1m","ss105","pex",iload=0.0001,kind="brown07")
add("ldo_asdrawn_tt27_brown07_il5m","tt27","asdrawn",kind="brown07")
for s in range(139001,139025):
    add(f"ldo_pex_mc_tt27_s{s}","tt27","pex",kind="op",seed=s)
    add(f"ldo_sch_mc_tt27_s{s}","tt27","sch",kind="op",seed=s)

def run(job):
    name,dk,kw=job
    (HERE/f"decks/{name}.spice").write_text(dk)
    try:
        r=subprocess.run([NG,"-b",str(HERE/f"decks/{name}.spice")],capture_output=True,text=True,timeout=300)
        out=r.stdout+r.stderr; rc=r.returncode
    except subprocess.TimeoutExpired:
        out="TIMEOUT"; rc=-1
    (HERE/f"logs/{name}.log").write_text(out)
    rec=dict(name=name,rc=rc)
    for key,pat in [("vout_V",r"v\(out\)\s*=\s*([-0-9.eE+]+)"),("idd_A",r"i\(vdd\)\s*=\s*([-0-9.eE+]+)"),
                    ("na_V",r"v\(xldo\.na\)\s*=\s*([-0-9.eE+]+)"),("xerr_na_V",r"v\(xldo\.xerr\.na\)\s*=\s*([-0-9.eE+]+)"),
                    ("gpre_V",r"v\(gpre\)\s*=\s*([-0-9.eE+]+)")]:
        m=re.search(pat,out); rec[key]=float(m.group(1)) if m else None
    csv=HERE/f"raw/{name}.csv"
    rows=[]
    if csv.exists():
        for ln in csv.read_text().splitlines():
            q=ln.split()
            try: rows.append([float(x) for x in q])
            except ValueError: pass
    if "noise" in name and rows:
        f=[r[0] for r in rows]; psd=[r[1]**2 for r in rows]
        for lo,hi,tag in [(0.1,500,"0p1_500"),(10,1e5,"10_100k"),(0.1,1e5,"0p1_100k")]:
            tot=0.0
            for i in range(len(f)-1):
                if f[i]>=lo and f[i+1]<=hi*1.001:
                    tot+=0.5*(psd[i]+psd[i+1])*(f[i+1]-f[i])
            rec[f"noise_{tag}_uV"]=round(math.sqrt(tot)*1e6,2)
    elif "start" in name and rows:
        t=[r[0] for r in rows]; vo=[r[1] for r in rows]; idd=[r[5] for r in rows]
        rec.update(vout_final_V=vo[-1],vout_max_V=max(vo),idd_peak_mA=round(-min(idd)*1e3,2),
                   idd_final_mA=round(-idd[-1]*1e3,3))
        bad=[tt for tt,v in zip(t,vo) if abs(v-vo[-1])>0.01]
        rec["settle10mV_us"]=round(max(bad)*1e6,1) if bad else 0
    elif "brown" in name and rows:
        t=[r[0] for r in rows]; vo=[r[1] for r in rows]; idd=[r[5] for r in rows]
        rec.update(vout_min_V=min(vo),vout_final_V=vo[-1],
                   backfeed_peak_mA=round(max(idd)*1e3,2),
                   backfeed_charge_uC=round(sum(max(i,0)*(t[k+1]-t[k]) for k,i in enumerate(idd[:-1]))*1e6,4))
    elif rows:
        pts=[(r[0],-20*math.log10(max(r[1],1e-12))) for r in rows if r[0]>0]
        band=[q for q in pts if 100<=q[0]<=1e7]
        if band:
            mn=min(band,key=lambda x:x[1])
            rec.update(psrr_min_dB=round(mn[1],2),f_min_Hz=round(mn[0]),
              psrr_819k_dB=round(min(pts,key=lambda x:abs(math.log10(x[0]/819200)))[1],2),
              psrr_100k_dB=round(min(pts,key=lambda x:abs(math.log10(x[0]/1e5)))[1],2),
              vm_max_dB=round(-min(q[1] for q in pts),2))
    if rec.get("vout_V") and rec.get("idd_A"):
        il=kw.get("iload",0.005)
        rec["iq_uA"]=round((-rec["idd_A"]-il-rec["vout_V"]/24930)*1e6,1)
    print(rec,flush=True)
    return rec

with ThreadPoolExecutor(max_workers=2) as ex:
    res=list(ex.map(run,JOBS))
for var in ("pex","sch"):
    v=[r["vout_V"] for r in res if f"ldo_{var}_mc" in r["name"] and r.get("vout_V")]
    if v: res.append(dict(name=f"mc_summary_{var}",n=len(v),mean_V=st.mean(v),
                           sigma_mV=round(st.stdev(v)*1e3,3),min_V=min(v),max_V=max(v)))
json.dump(res,open(HERE/"results_ldo139.json","w"),indent=1)
print("done",len(res))
