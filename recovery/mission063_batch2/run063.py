#!/usr/bin/env python3
"""Mission063 Batch2 bounded experiments. No spec relaxation.
OTA RC sensitivity (ss105 primary, tt27 check), BG061 MC mismatch + .noise.
All decks/logs/raw under this dir; results063.json evidence."""
import subprocess, re, json, math, pathlib, statistics
M=pathlib.Path(__file__).parent; REC=M.parent
NG=str(pathlib.Path.home()/"workspace/tools/ngspice42/usr/bin/ngspice")
PDK=str(pathlib.Path.home()/"workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in ("decks","logs","raw","evidence"): (M/d).mkdir(exist_ok=True)
def run(name,deck):
    (M/f"decks/{name}.spice").write_text(deck)
    r=subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],capture_output=True,text=True,timeout=900)
    (M/f"logs/{name}.log").write_text(r.stdout+r.stderr)
    return r
def hdr(lib,temp,mm=0,fnoi=0):
    return (f"m063\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mm}\n"
      f".param sw_stat_global=0\n.param fnoicor={fnoi}\n"
      f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice bjt_{lib}\n"
      f".lib {PDK}/sm141064.ngspice res_{lib}\n.lib {PDK}/sm141064.ngspice mimcap_{lib}\n"
      f".options temp={temp} reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n")

# ---------- OTA RC sensitivity ----------
RC=(REC/"mission062_layout_pex/magic_rc/ota_flat_rc_sub_clean.spice").read_text()
GATE={"G1","G2","PB_TAIL","PB_FOLD","NB","NB_CASCN"}
def scale_rc(mode,factor):
    out=[]
    for l in RC.splitlines():
        m=re.match(r'(R\S+) (\S+) (\S+) ([\d.eE+-]+)\s*$',l)
        if m:
            nets={m.group(2).split('.')[0],m.group(3).split('.')[0]}
            hit = mode=="all" or (mode=="gate" and nets&GATE) or (mode=="nongate" and not nets&GATE) \
                  or (mode=="inputgate" and nets&{"G1","G2"}) or (mode=="biasgate" and nets&{"PB_TAIL","PB_FOLD","NB","NB_CASCN"})
            if hit: l=f"{m.group(1)} {m.group(2)} {m.group(3)} {max(float(m.group(4))*factor,1e-4):.6g}"
        out.append(l)
    return "\n".join(out)+"\n"
def ota(name,lib,temp,variant,kscale=1.0,cl="3p"):
    inc=f".include {REC}/mission055_layout/src/blocks049.spice\n"
    if variant=="base":
        dut="Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_I\n"
    else:
        mode,factor=variant
        (M/f"evidence/rc_{mode}x{factor}.spice").write_text(scale_rc(mode,factor))
        inc+=f".include {M}/evidence/rc_{mode}x{factor}.spice\n"
        dut=("Xota 0 vdd nd1c na nb_cascn nd2c out nd1b pb_fold nd2b nt nd1a inp nd2a out pb_tail nb no OTA_I055_FLAT\n"
             "Rnf1 nd1a nd1b 0.01\nRnf2 nd2a nd2b 0.01\nRnc1 nd1c nd1a 0.01\nRnc2 nd2c nd2a 0.01\n")
    deck=hdr(lib,temp)+inc+(f"Vdd vdd 0 3.3\nXbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale={kscale}\n"
      f"Vin inp 0 DC 1.65 AC 1\n{dut}Cl out 0 {cl}\n.ac dec 50 10 500meg\n.control\nrun\n"
      f"set filetype=ascii\nwrdata {M}/raw/{name}.csv vm(out) vp(out)\nprint i(vdd)\n.endc\n.end\n")
    r=run(name,deck)
    rows=[list(map(float,l.split())) for l in (M/f"raw/{name}.csv").read_text().splitlines() if l.strip()]
    best=None
    for row in rows:
        H=complex(row[1]*math.cos(row[3]),row[1]*math.sin(row[3])); T=H/(1-H)
        if best is None or abs(abs(T)-1)<best[0]: best=(abs(abs(T)-1),row[0],math.degrees(math.atan2(T.imag,T.real)))
    H0=complex(rows[0][1]*math.cos(rows[0][3]),rows[0][1]*math.sin(rows[0][3]))
    idd=re.search(r'i\(vdd\)\s*=\s*([-+\d.eE]+)',r.stdout+r.stderr)
    return dict(gain_dB=round(20*math.log10(abs(H0/(1-H0))),2),ugb_MHz=round(best[1]/1e6,3),
                pm_deg=round(180+best[2],1),idd_uA=round(-float(idd.group(1))*1e6,1) if idd else None)
res={}
jobs=[("ota_ss105_base","ss",105,"base",1.0),("ota_ss105_rc","ss",105,("all",1.0),1.0),
 ("ota_ss105_rc_allx025","ss",105,("all",0.25),1.0),("ota_ss105_rc_allx0","ss",105,("all",0.0),1.0),
 ("ota_ss105_rc_gatex025","ss",105,("gate",0.25),1.0),("ota_ss105_rc_gatex0","ss",105,("gate",0.0),1.0),
 ("ota_ss105_rc_nongatex025","ss",105,("nongate",0.25),1.0),
 ("ota_ss105_rc_inputgatex025","ss",105,("inputgate",0.25),1.0),
 ("ota_ss105_rc_biasgatex025","ss",105,("biasgate",0.25),1.0),
 ("ota_ss105_rc_ks110","ss",105,("all",1.0),1.10),("ota_ss105_rc_ks120","ss",105,("all",1.0),1.20),
 ("ota_ss105_rc_gatex025_ks110","ss",105,("gate",0.25),1.10),
 ("ota_tt27_rc_gatex025","typical",27,("gate",0.25),1.0),
 ("ota_ssm40_rc","ss",-40,("all",1.0),1.0),("ota_ssm40_rc_gatex025","ss",-40,("gate",0.25),1.0)]
for name,lib,temp,var,ks in jobs:
    res[name]=ota(name,lib,temp,var,ks); print(name,res[name],flush=True)

# ---------- BG061 MC mismatch (fresh process/trial, agauss parse-time) ----------
LOADS="""Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1
Rref vref 0 100meg
"""
BGINC=f".include {REC}/mission061_bg/src/bgcompact.spice\n.include {REC}/mission061_bg/src/bg061.spice\n"
def bg_op(name,sub,lib,temp,mm=0,extra=""):
    clk="Vclk clk 0 3.3\nVclkb clkb 0 0\n" if "chop" in sub else ""
    ports=" clk clkb" if "chop" in sub else ""
    deck=hdr(lib,temp,mm=mm)+BGINC+(f"Vdd vdd 0 3.3\n{clk}Xbg vdd 0 vref ibp ibn icp1 icn2{ports} {sub}\n{LOADS}{extra}"
      ".ic v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 v(xbg.nn)=0.85 v(xbg.nb)=1.6 v(xbg.vbc)=1.51 v(xbg.st)=0\n"
      ".op\n.control\nrun\nprint v(vref) i(vdd) i(vsibp) i(vsibn)\n.endc\n.end\n")
    r=run(name,deck); out=r.stdout+r.stderr
    d={}
    for k,pat in [("vref",r'v\(vref\)\s*=\s*([-+\d.eE]+)'),("idd",r'i\(vdd\)\s*=\s*([-+\d.eE]+)'),
                  ("ibp",r'i\(vsibp\)\s*=\s*([-+\d.eE]+)'),("ibn",r'i\(vsibn\)\s*=\s*([-+\d.eE]+)')]:
        m=re.search(pat,out); d[k]=float(m.group(1)) if m else None
    return d
for sub,tag in [("bg061_donly","donly"),("bg061_chop","chop")]:
    nom=bg_op(f"bg_{tag}_nom_tt25",sub,"typical",25,mm=0)
    trials=[bg_op(f"bgmc_{tag}_{i}",sub,"typical",25,mm=1) for i in range(31)]
    vs=[t["vref"] for t in trials if t["vref"]]
    res[f"bgmc_{tag}"]=dict(n=len(vs),nominal=nom,mean_V=round(statistics.mean(vs),6),
        sigma_mV=round(statistics.stdev(vs)*1e3,3),min_V=round(min(vs),6),max_V=round(max(vs),6),
        mean_shift_mV=round((statistics.mean(vs)-nom["vref"])*1e3,3),
        sigma_pct=round(statistics.stdev(vs)/statistics.mean(vs)*100,3),
        trials_V=[round(v,6) for v in vs])
    print(f"bgmc_{tag}",{k:v for k,v in res[f"bgmc_{tag}"].items() if k!='trials_V'},flush=True)
# corner MC screen n=15 ss105 donly (temperature transfer of sigma)
trials=[bg_op(f"bgmc_donly_ss105_{i}","bg061_donly","ss",105,mm=1) for i in range(15)]
vs=[t["vref"] for t in trials if t["vref"]]
res["bgmc_donly_ss105"]=dict(n=len(vs),mean_V=round(statistics.mean(vs),6),
  sigma_mV=round(statistics.stdev(vs)*1e3,3),min_V=round(min(vs),6),max_V=round(max(vs),6),
  trials_V=[round(v,6) for v in vs]); print("bgmc_donly_ss105",res["bgmc_donly_ss105"],flush=True)

# noise moved to run063b (band onoise_total); section below disabled
if False:
 pass
json.dump(res,open(M/"results063.json","w"),indent=1)
print("RUN063_DONE")
