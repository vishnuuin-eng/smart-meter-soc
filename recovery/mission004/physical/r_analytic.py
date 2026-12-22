#!/usr/bin/env python3
"""Analytic lumped-R estimate (NOT extresist): sheet R from gf180mcuD-extract.tech
(m1/m2/m3 90 mohm/sq, contacts m2c/m3c 4500 mohm) x gen_mirror.py geometry.
Bus ladder: pin x=-1.5, m3 bus w=0.6, units pitch6, stub cx=x+0.7 (drain), x+3.2 (source approx).
Per-unit: Rd = m1 strap 10.1/0.3*.09 + m2 stub (bus_y-10.8)/0.4*.09 + m2c+m3c 9.0
          Rs = m1 strap 10.1/0.3*.09 + m2 stub to VSS bus + 9.0 ; Rg ~ strap+stub+9 (no DC current)
Simulate cap-only baseline vs R-ladder, tt, IREF=100u, Vout=1.65."""
import json, subprocess, re, os
OUT=os.path.dirname(os.path.abspath(__file__)); SEQ="DABBAABBAABBAD"; BUS={"VSS":13.0,"IOUT":14.2,"IREF":15.4}
def stub_r(bus): return 10.1/0.3*0.09 + (BUS[bus]+0.3-10.8)/0.4*0.09 + 9.0
units=[]
for i,k in enumerate(SEQ):
    if k=='D': continue
    x=i*6.0; units.append(dict(i=i,kind=k,x_drain=x+0.7,x_src=x+3.2))
LIB=os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/sm141064.ngspice")
def deck(name, body):
    return f"""* {name}
.include {os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice/design.ngspice")}
.lib {LIB} typical
Iref vdd IREF 100u
Vdd vdd 0 3.3
Vout IOUT 0 1.65
Vss VSS 0 0
{body}
.control
op
echo OP_VIREF $&v(IREF)
echo OP_IIOUT $&i(Vout)
dc Vout 1.55 1.75 0.01
wrdata {name}_dc.txt v(IREF) i(Vout)
.endc
.end
"""
# cap-only: 12 active + caps from mission003 PEX
cap=[]
for u in units:
    d="IREF" if u['kind']=='A' else "IOUT"
    cap.append(f"X{u['kind']}{u['i']} {d} IREF VSS VSS nfet_03v3 w=10u l=2u m=1 par=1")
cap+=["C0 IREF IOUT 11.3046f","C1 IOUT VSS 15.6319f","C2 IREF VSS 37.4368f"]
# R ladder: bus nodes per tap sorted by x for each bus
r=[]; taps={}
for net in BUS:
    pts=sorted(set([round(u['x_drain'],2) for u in units if (net=="IREF" and u['kind']=='A') or (net=="IOUT" and u['kind']=='B')]+
                   [round(u['x_src'],2) for u in units if net=="VSS"]+
                   [round(u['x_drain'],2) for u in units if net=="IREF"]))  # gate taps on IREF too (approx same x)
    taps[net]=pts; prev=-1.5; prevn=net
    for j,px in enumerate(pts):
        node=f"{net}_{j}"; r.append(f"Rbus_{net}_{j} {prevn} {node} {(px-prev)/0.6*0.09:.4f}"); prev,prevn=px,node
def tap(net,x): return f"{net}_{taps[net].index(round(x,2))}"
for u in units:
    dnet="IREF" if u['kind']=='A' else "IOUT"; i=u['i']
    r.append(f"Rd{i} {tap(dnet,u['x_drain'])} d{i} {stub_r(dnet):.3f}")
    r.append(f"Rs{i} s{i} {tap('VSS',u['x_src'])} {stub_r('VSS'):.3f}")
    r.append(f"Rg{i} {tap('IREF',u['x_drain'])} g{i} {stub_r('IREF'):.3f}")
    r.append(f"X{u['kind']}{i} d{i} g{i} s{i} VSS nfet_03v3 w=10u l=2u m=1 par=1")
r+=["C0 IREF IOUT 11.3046f","C1 IOUT VSS 15.6319f","C2 IREF VSS 37.4368f"]
res={"stub_r_ohm":{k:round(stub_r(k),3) for k in BUS},"bus_end_to_end_ohm":round(85/0.6*0.09,2),"units":units}
for name,body in [("caponly",cap),("r_ladder",r)]:
    p=os.path.join(OUT,"work",name+".spice"); open(p,"w").write(deck(name,"\n".join(body)))
    o=subprocess.run([os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice"),"-b",p],cwd=os.path.join(OUT,"work"),capture_output=True,text=True,timeout=120)
    open(os.path.join(OUT,"logs",name+".log"),"w").write(o.stdout+o.stderr)
    g=lambda pat: float(re.search(pat+r"\s*=?\s*([-\d.eE+]+)",o.stdout).group(1))
    pts={}
    for ln in open(os.path.join(OUT,"work",name+"_dc.txt")):
        f=ln.split()
        if len(f)>=4: pts[round(float(f[0]),4)]=abs(float(f[3]))
    res[name]=dict(vgs_V=g("OP_VIREF"),iout_uA=round(abs(g("OP_IIOUT"))*1e6,4),
        err_pct=round((abs(g("OP_IIOUT"))/100e-6-1)*100,4),
        rout_kohm=round(0.02/(pts[1.66]-pts[1.64])/1e3,2))
res["delta_err_pp"]=round(res["r_ladder"]["err_pct"]-res["caponly"]["err_pct"],4)
print(json.dumps(res,indent=1)); json.dump(res,open(os.path.join(OUT,"r_analytic.json"),"w"),indent=1)
