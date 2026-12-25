#!/usr/bin/env python3
"""Mission065: apply Danesh ISSCC19, Wang ISSCC17, Ge JSSC11 to GF180 meter.
Transistor ngspice (CGA mux CMS/PQ, OTA CM sweep, SC notch) + python (CbM, trim).
No paper text/figures reproduced; techniques re-implemented from descriptions.
"""
import subprocess, json, math, os, itertools
BASE=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission065_papers")
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
BLOCKS=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission060_pga_vcm/blocks060.spice")
os.makedirs(f"{BASE}/decks",exist_ok=True); os.makedirs(f"{BASE}/results",exist_ok=True)

def run_deck(name,deck):
    p=f"{BASE}/decks/{name}.spice"; open(p,"w").write(deck)
    r=subprocess.run(["ngspice","-b",p],capture_output=True,text=True,timeout=300)
    open(f"{BASE}/results/{name}.log","w").write(r.stdout+r.stderr)
    return r.stdout+r.stderr

def head(corner,temp):
    corner={"tt":"typical"}.get(corner,corner)
    return f""".include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice {corner}
.lib {PDK}/sm141064.ngspice bjt_{corner}
.lib {PDK}/sm141064.ngspice res_{corner}
.lib {PDK}/sm141064.ngspice mimcap_{corner}
.options temp={temp} reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12
.include {BLOCKS}
Vdd vdd 0 3.3
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
"""

def pwl(points): # list (t_ns,v)
    return "PWL("+" ".join(f"{t}n {v}" for t,v in points)+")"

def clock_pwl(slots,slot_ns,phase): # phase (start,end) within slot, high 3.3
    pts=[(0,0)]
    for s in range(slots):
        a=s*slot_ns+phase[0]; b=s*slot_ns+phase[1]
        pts+=[(a,0),(a+2,3.3),(b,3.3),(b+2,0)]
    pts.append((slots*slot_ns,0)); return pwl(pts)
def clockb_pwl(slots,slot_ns,phase):
    pts=[(0,3.3)]
    for s in range(slots):
        a=s*slot_ns+phase[0]; b=s*slot_ns+phase[1]
        pts+=[(a,3.3),(a+2,0),(b,0),(b+2,3.3)]
    pts.append((slots*slot_ns,3.3)); return pwl(pts)

# ---- 1. Wang CGA (Cin16p/Cf2p gain-8) in muxed chain, CMS/PQ ablation ----
# Slot 407ns (~2.4576MHz total, 3ch mux). AZ 0-100, amp 100-300, ADC sample 300-400.
# Channels vin (diff equiv, left plate=vcm+vin): V +100mV, I +10mV, N +1mV, repeat x2
# CMS: inn shorted to vcm + Cin left to vcm during AZ (split-cap CM sampling simplified)
# noCMS: Cin left to vcm during AZ only, inn floating (Cf shorted? no: Cf always connected)
# PQ: ADC cap 20p precharged to out during AZ+amp via TG, connected... simplified:
#     pq switch out->adc during 0-290 (precharge), sample switch adc held, measure v(adc) at 390
# noPQ: adc cap connected to out only 300-400, initial charge = previous channel (memory)
# DF: 2p cap out->vcm during amp only (dynamic filtering) in pq+cms variant? keep separate flag df
def cga_deck(corner,temp,cms,pq,df=False,cm=1.65,cadc=20,vscale=1.0):
    vins=[0]*12+[v*vscale for v in [0.100,0.010,0.001,0.100,0.010,0.001]]; slots=len(vins); slot=407
    vin_pts=[(0,cm+vins[0])]
    for s,v in enumerate(vins):
        vin_pts+=[(s*slot,cm+v),(s*slot+slot-2,cm+v)]
    # input mux switch: vin -> cinL during amp+sample; vcm -> cinL during AZ
    deck=f"""m065 cga {corner}{temp} cms={cms} pq={pq} df={df} cm={cm}
{head(corner,temp)}
Vcm vcm 0 {cm}
Vin vin 0 {pwl(vin_pts)}
Vaz az 0 {clock_pwl(slots,slot,(0,100))}
Vazb azb 0 {clockb_pwl(slots,slot,(0,100))}
Vamp amp 0 {clock_pwl(slots,slot,(100,400))}
Vampb ampb 0 {clockb_pwl(slots,slot,(100,400))}
Vsmp smp 0 {clock_pwl(slots,slot,(300,400))}
Vsmpb smpb 0 {clockb_pwl(slots,slot,(300,400))}
Vpq pq 0 {clock_pwl(slots,slot,(0,290))}
Vpqb pqb 0 {clockb_pwl(slots,slot,(0,290))}
Xota vcm inn out vdd 0 pb_tail pb_fold nb_cascn ota_I
.subckt tg_big a b phi phib vdd vss
Xn a phi b vss nfet_03v3 w=16u l=0.5u m=1 par=1
Xp a phib b vdd pfet_03v3 w=32u l=0.5u m=1 par=1
.ends tg_big
Cin cinL inn 16p
Cf out inn 2p
Cl out 0 1p
Xsw_az_in vcm cinL az azb vdd 0 tg_big
"""
    # tg049 signature a b phi phib vdd vss -> fix lines: replace Xsw_az_in
    deck+="Xsw_amp_in vin cinL amp ampb vdd 0 tg_big\nXsw_az_unity out inn az azb vdd 0 tg_big\n"
    if cms: deck+="Xsw_cms inn vcm az azb vdd 0 tg_big\n"
    # ADC cap 20p bucket to vcm
    deck+=f"Cadc adc vcm {cadc}p\n"
    if pq: deck+="Xsw_pq out adc pq pqb vdd 0 tg_big\n"
    deck+="Xsw_smp out adc smp smpb vdd 0 tg_big\n"
    if df:
        deck+="Xsw_df out dfn amp ampb vdd 0 tg_big\nCdf dfn vcm 4p\nRdf dfn vcm 1G\n"
    deck+=f".ic v(adc)={cm} v(out)={cm} v(inn)={cm} v(cinL)={cm}\n"
    deck+=f".tran 1n {slots*slot}n uic\n.control\nrun\n"
    for s in range(12,slots):
        t=s*slot+395
        deck+=f"meas tran out{s-12} find v(out) at={t}n\nmeas tran adc{s-12} find v(adc) at={t}n\nmeas tran inn{s-12} find v(inn) at={t}n\n"
    deck+=".endc\n.end\n"
    return deck,vins

results={}
for corner,temp in [("tt",27),("ss",105),("ff",-40)]:
    for cms,pq,df,label in [(0,0,0,"base"),(1,0,0,"cms"),(0,1,0,"pq"),(1,1,0,"cms_pq"),(1,1,1,"cms_pq_df")]:
        name=f"cga_{corner}{temp}_{label}"
        deck,vins_all=cga_deck(corner,temp,cms,pq,df); vins=vins_all[12:]
        log=run_deck(name,deck)
        vals={}
        for line in log.splitlines():
            parts=line.split("=")
            if len(parts)==2 and parts[0].strip()[:3] in ("out","adc","inn"):
                try: vals[parts[0].strip()]=float(parts[1].split()[0])
                except: pass
        rows=[]
        for s,v in enumerate(vins):
            ideal=1.65-8*v
            rows.append(dict(slot=s,vin=v,ideal=ideal,out=vals.get(f"out{s}"),adc=vals.get(f"adc{s}"),
                err_out_uV=None if vals.get(f"out{s}") is None else (vals[f"out{s}"]-ideal)*1e6,
                err_adc_uV=None if vals.get(f"adc{s}") is None else (vals[f"adc{s}"]-ideal)*1e6,
                inn=vals.get(f"inn{s}")))
        results[name]=rows
        print(name, [None if r['err_adc_uV'] is None else round(r['err_adc_uV']) for r in rows])

for corner,temp in [("tt",27),("ss",105)]:
    for label,kw in [("cms_pq_cadc2",dict(cadc=2)),("cms_pq_df_cadc2",dict(cadc=2,df=True)),
                     ("cms_pq_cadc2_v01",dict(cadc=2,vscale=0.1)),("base_cadc2_v01",dict(cadc=2,vscale=0.1))]:
        cms=0 if label.startswith("base") else 1; pq=0 if label.startswith("base") else 1
        df=kw.pop("df",False)
        name=f"cga_{corner}{temp}_{label}"
        deck,vins_all=cga_deck(corner,temp,cms,pq,df,**kw); vins=vins_all[12:]
        log=run_deck(name,deck); vals={}
        for line in log.splitlines():
            pp=line.split("=")
            if len(pp)==2 and pp[0].strip()[:3] in ("out","adc","inn"):
                try: vals[pp[0].strip()]=float(pp[1].split()[0])
                except: pass
        rows=[]
        for si,v in enumerate(vins):
            ideal=1.65-8*v
            rows.append(dict(slot=si,vin=v,ideal=ideal,out=vals.get(f"out{si}"),adc=vals.get(f"adc{si}"),
                err_adc_uV=None if vals.get(f"adc{si}") is None else (vals[f"adc{si}"]-ideal)*1e6))
        results[name]=rows
        print(name,[None if r['err_adc_uV'] is None else round(r['err_adc_uV']) for r in rows])

# CM step: shunt near GND cm=0.2 (Danesh inputs ~150mV below GND; our CM freeze 1.65)
for cms in (0,1):
    name=f"cga_cm02_cms{cms}"
    deck,vins_all=cga_deck("tt",27,cms,1,False,cm=0.2); vins=vins_all[12:]
    # ideal recompute in analysis below (out target 0.2-8vin, ota inp=vcm=0.2)
    log=run_deck(name,deck); vals={}
    for line in log.splitlines():
        p=line.split("=")
        if len(p)==2:
            try: vals[p[0].strip()]=float(p[1].split()[0])
            except: pass
    results[name]=[dict(slot=s,vin=v,ideal=0.2-8*v,out=vals.get(f"out{s}"),adc=vals.get(f"adc{s}"),
        err_adc_uV=None if vals.get(f"adc{s}") is None else (vals[f"adc{s}"]-(0.2-8*v))*1e6) for s,v in enumerate(vins)]
    print(name,results[name])

# ---- 2. OTA follower CM sweep (Danesh below-GND check) ----
for corner,temp in [("tt",27),("ss",105)]:
    name=f"ota_cm_{corner}{temp}"
    deck=f"""m065 ota cm {corner}{temp}
{head(corner,temp)}
Vin inp 0 0
Xota inp out out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cl out 0 3p
.dc Vin -0.15 1.8 0.05
.control
run
print v(inp) v(out)
.endc
.end
"""
    log=run_deck(name,deck); rows=[]
    for line in log.splitlines():
        f=line.split()
        if len(f)>=4:
            try:
                idx=int(f[0]); vin=float(f[2]); vout=float(f[3]); rows.append((vin,vout))
            except: pass
    results[name]=[dict(vin=a,vout=b,err_mV=(b-a)*1e3) for a,b in rows]
    print(name,[(round(a,2),round(b,3)) for a,b in rows[::4]])

# ---- 3. Ge SC notch: chopped BG ripple 100kHz, sample fs=50k? Ge fs=fchop/2 synchronous
# Two-cap synchronous integrator notch (ideal switches TG, caps 1p, hold 10p):
# input 1.216+1mVpp square-ish sine 100k; sample opposite phases, average -> notch at fchop
for label,notch in [("direct",0),("notch",1)]:
    name=f"bg_{label}"
    deck=f"""m065 bg {label}
{head("tt",27)}
Vbg bg 0 SIN(1.216 0.5m 100k)
Vphi1 phi1 0 PULSE(0 3.3 0 2n 2n 4.9u 10u)
Vphi1b phi1b 0 PULSE(3.3 0 0 2n 2n 4.9u 10u)
Vphi2 phi2 0 PULSE(0 3.3 5u 2n 2n 4.9u 10u)
Vphi2b phi2b 0 PULSE(3.3 0 5u 2n 2n 4.9u 10u)
"""
    if notch:
        deck+="""Vphi3 phi3 0 PULSE(0 3.3 8u 2n 2n 1.9u 10u)
Vphi3b phi3b 0 PULSE(3.3 0 8u 2n 2n 1.9u 10u)
Xsw1 bg n1 phi1 phi1b vdd 0 tg049
C1 n1 0 2p
Xsw2 bg n2 phi2 phi2b vdd 0 tg049
C2 n2 0 2p
Xsw3 n1 out phi3 phi3b vdd 0 tg049
Xsw4 n2 out phi3 phi3b vdd 0 tg049
Cout out 0 2p
Rload out 0 1G
"""
    else:
        deck+="Rout bg out 1\nCout out 0 10p\n"
    deck+=".ic v(out)=1.216\n.tran 50n 200u uic\n.control\nrun\nmeas tran vmax max v(out) from=150u to=200u\nmeas tran vmin min v(out) from=150u to=200u\nmeas tran vavg avg v(out) from=150u to=200u\n.endc\n.end\n"
    log=run_deck(name,deck); vals={}
    for line in log.splitlines():
        p=line.split("=")
        if len(p)>=2 and p[0].strip() in ("vmax","vmin","vavg"):
            try: vals[p[0].strip()]=float(p[1].split()[0])
            except: pass
    if vals: vals["ripple_uVpp"]=(vals["vmax"]-vals["vmin"])*1e6
    results[name]=vals; print(name,vals)

json.dump(results,open(f"{BASE}/results/ngspice065.json","w"),indent=1)
print("done ngspice")
