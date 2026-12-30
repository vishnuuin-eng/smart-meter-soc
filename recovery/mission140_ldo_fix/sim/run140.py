#!/usr/bin/env python3
"""Mission140 LDO140 verify: M136 anchor (old params, sch), new sch,
new PEX140 9-corner PVT PSRR/vout/Iq/peaking, startup as-drawn
(=intent, no short; PEX caps), load-step ringing, il spot checks."""
import json,math,pathlib,re,subprocess
from concurrent.futures import ThreadPoolExecutor
HERE=pathlib.Path(__file__).resolve().parent; M=HERE.parent; REC=M.parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
CONDS={"tt-40":("typical",-40),"tt27":("typical",27),"tt105":("typical",105),
 "ss-40":("ss",-40),"ss27":("ss",27),"ss105":("ss",105),
 "ff-40":("ff",-40),"ff27":("ff",27),"ff105":("ff",105)}
def params(cc,rz,cfb):
    return (f"cc={cc} rz={rz} cff=1e-11 cfb={cfb} cfo=1e-14 rg=1000 ibuf=0.0002 "
 "bufm=32 passm=200 prem=100 cgpre=5e-12 rgpd=3.3e+06 revm=8 revl=5e-07 cmpa=1 cmpb=1 "
 "pullm=32 divl=15.78e-06 tailm=2 cmpw=2e-06 cmpl=2e-06 loadm=1 invpm=1 invpl=2e-06 "
 "invnm=1 invnl=2e-06 pdm=1 pdw=1e-06 pdl=5e-06 pdnbm=0.0001 pdbm=0.0001 pddm=0.0001 "
 "pdgrm=0.0001 pdgcm=0.0001 hysm=0.0001 alnm=0.0001")
OLD=params("6e-12",100000,"6e-12"); NEW=params("7.5e-12",50006,"8e-12")
def deck(name,cond,variant,iload=0.005,kind="ac"):
    lib,temp=CONDS[cond]; prm=OLD if variant=="anchor" else NEW
    pex=f".include {M}/pex_ldo140.spice\n" if variant=="pex" else ""
    if kind=="start":
        vsrc="Vdd vdd 0 PWL(0 0 1e-5 3.3 0.00061 3.3)\nVref vref 0 PWL(0 0 1e-5 1.216 0.00061 1.216)\n"
        extra=".ic v(oc)=0 v(out)=0 v(vpre)=0 v(vsw)=0 v(gpre)=0 v(fb)=0 v(fbx)=0\n"
        ctrl=f".tran 1e-07 0.00061 0 5e-07 uic\n.control\nrun\nset filetype=ascii\nwrdata {M}/raw/{name}.csv v(out) v(vdd) i(vdd) v(vpre) v(gpre)\n.endc\n.end\n"
        il=f"Iload out 0 {iload}\n"
    elif kind=="step":
        vsrc="Vdd vdd 0 DC 3.3 AC 0\nVref vref 0 DC 1.216 AC 0\n"; extra=""
        il="Iload out 0 PWL(0 0.0001 100u 0.0001 101u 0.005 300u 0.005 301u 0.0001 500u 0.0001)\n"
        ctrl=f".tran 0.5u 500u 0 1u\n.control\nrun\nset filetype=ascii\nwrdata {M}/raw/{name}.csv v(out) v(vdd) i(vdd)\n.endc\n.end\n"
    else:
        vsrc="Vdd vdd 0 DC 3.3 AC 1\nVref vref 0 DC 1.216 AC 0\n"; extra=""; il=f"Iload out 0 {iload}\n"
        ctrl=(f".control\nop\nprint v(out) i(vdd) v(gpre) v(xldo.na) v(xldo.xerr.na) v(fb)\n"
              f"ac dec 20 10 100meg\nset filetype=ascii\nwrdata {M}/raw/{name}.csv vm(out)\n.endc\n.end\n")
    return f"""{name}
.include /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice
.param fnoicor=0
.param sw_stat_mismatch=0
.param sw_stat_global=0
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice {lib}
.lib /home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice res_{lib}
.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6
.include {REC}/mission049_adc_bias/blocks049.spice
.include {REC}/mission051_iter/blocks051.spice
.include {REC}/mission054_iter/blocks054.spice
.include {HERE}/ldo140.spice
{vsrc}Rpre vdd vsw 5
Cpre vpre 0 1e-07
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=2
Xldo vref out vdd 0 pb_tail pb_fold nb_cascn vdd vsw vpre fb fbx ns gc gpre ldo140 {prm}
Rfb fb fbx 0.01
{il}Cout oc 0 1.5e-07
Resr out oc 0.05
Rbleed out 0 24930
Dclamp 0 out dmod
.model dmod d(is=1e-14)
.nodeset v(out)=2.493 v(vpre)=3.3 v(vsw)=3.3 v(gpre)=0 v(fb)=1.216 v(fbx)=1.216
{extra}{pex}{ctrl}"""
JOBS=[]
def add(name,cond,variant,**kw): JOBS.append((name,cond,variant,kw))
for c in ("tt27","ss105","ff-40"): add(f"anchor_{c}",c,"anchor")
for c in CONDS: add(f"pex140_{c}_il5m",c,"pex")
for c in ("tt27","ss-40","ss105"): add(f"sch140_{c}_il5m",c,"sch")
for c in ("tt27","ss105","ff-40"):
    add(f"start140_{c}_il0p1m",c,"pex",iload=0.0001,kind="start")
    add(f"start140_{c}_il5m",c,"pex",kind="start")
for c in ("tt27","ss105"):
    add(f"pex140_{c}_il0p1m",c,"pex",iload=0.0001)
    add(f"pex140_{c}_il10m",c,"pex",iload=0.010)
    add(f"step140_{c}",c,"pex",kind="step")
add("step140_ss-40","ss-40","pex",kind="step")
def run(job):
    name,cond,variant,kw=job
    (M/f"decks/{name}.spice").write_text(deck(name,cond,variant,**kw))
    try:
        r=subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],capture_output=True,text=True,timeout=300)
        out=r.stdout+r.stderr; rc=r.returncode
    except subprocess.TimeoutExpired: out="TIMEOUT"; rc=-1
    (M/f"logs/{name}.log").write_text(out); rec=dict(name=name,rc=rc)
    for key,pat in [("vout_V",r"v\(out\)\s*=\s*([-0-9.eE+]+)"),("idd_A",r"i\(vdd\)\s*=\s*([-0-9.eE+]+)"),
                    ("na_att_V",r"v\(xldo\.na\)\s*=\s*([-0-9.eE+]+)"),("na_ota_V",r"v\(xldo\.xerr\.na\)\s*=\s*([-0-9.eE+]+)"),
                    ("gpre_V",r"v\(gpre\)\s*=\s*([-0-9.eE+]+)")]:
        m=re.search(pat,out); rec[key]=float(m.group(1)) if m else None
    rows=[]; csv=M/f"raw/{name}.csv"
    if csv.exists():
        for ln in csv.read_text().splitlines():
            q=ln.split()
            try: rows.append([float(x) for x in q])
            except ValueError: pass
    if "start" in name and rows:
        t=[r[0] for r in rows]; vo=[r[1] for r in rows]; idd=[r[5] for r in rows]
        rec.update(vout_final_V=round(vo[-1],6),vout_max_V=round(max(vo),4),
                   idd_peak_mA=round(-min(idd)*1e3,2),idd_final_mA=round(-idd[-1]*1e3,3))
        bad=[tt for tt,v in zip(t,vo) if abs(v-vo[-1])>0.01]
        rec["settle10mV_us"]=round(max(bad)*1e6,1) if bad else 0
    elif "step" in name and rows:
        t=[r[0] for r in rows]; vo=[r[1] for r in rows]
        seg=lambda a,b:[v for tt,v in zip(t,vo) if a<=tt<=b]
        rec.update(v_pre=round(seg(90e-6,100e-6)[-1],5),
                   v_dip_mV=round((min(seg(101e-6,200e-6))-seg(290e-6,300e-6)[-1])*1e3,2),
                   v_5m=round(seg(290e-6,300e-6)[-1],5),
                   v_over_mV=round((max(seg(301e-6,400e-6))-seg(490e-6,500e-6)[-1])*1e3,2),
                   v_post=round(seg(490e-6,500e-6)[-1],5),
                   ring_pp_mV=round((max(seg(350e-6,500e-6))-min(seg(350e-6,500e-6)))*1e3,3))
    elif rows:
        pts=[(r[0],-20*math.log10(max(r[1],1e-12))) for r in rows if r[0]>0]
        band=[q for q in pts if 100<=q[0]<=1e7]
        if band:
            mn=min(band,key=lambda x:x[1])
            rec.update(psrr_min_dB=round(mn[1],2),f_min_Hz=round(mn[0]),
              psrr_819k_dB=round(min(pts,key=lambda x:abs(math.log10(x[0]/819200)))[1],2),
              vm_max_dB=round(-min(q[1] for q in pts),2))
    if rec.get("vout_V") and rec.get("idd_A") and "step" not in name:
        il=kw.get("iload",0.005)
        rec["iq_uA"]=round((-rec["idd_A"]-il-rec["vout_V"]/24930)*1e6,1)
    print(rec,flush=True); return rec
if __name__=="__main__":
    with ThreadPoolExecutor(max_workers=4) as ex: res=list(ex.map(run,JOBS))
    json.dump(res,open(HERE/"results140.json","w"),indent=1); print("done",len(res))
