#!/usr/bin/env python3
"""Mission058 post-layout subset: REAL schematic blocks (049/054) + lumped
cap-PEX estimate on output nodes. NOT RC extraction. tt27 only subset."""
import subprocess, os, re, json
OUT=os.path.dirname(os.path.abspath(__file__))
PDK=os.path.expanduser("~/workspace/pdk/gf180mcuD/libs.tech/ngspice")
NG=os.path.expanduser("~/workspace/tools/ngspice/bin/ngspice")
HDR=f"""* mission058 post-layout subset tt27
.include {PDK}/design.ngspice
.lib {PDK}/sm141064.ngspice typical
.include {OUT}/src/blocks049.spice
.include {OUT}/src/blocks054.spice
Vdd vdd 0 3.3
Xbias vdd 0 pb_tail pb_fold nb_cascn bias049
"""
DECKS={
"driver_dc":HDR+"""
Vin inp 0 1.81
Vclk clk 0 3.3
Vclkb clkb 0 0
Xdrv inp out out vdd 0 pb_tail pb_fold nb_cascn clk clkb ota_drv2_chop_x2
Cl out 0 22p
Cpex out 0 200f
.op
.control
run
print v(out) v(pb_tail) v(pb_fold) v(nb_cascn) i(Vdd)
.endc
.end
""",
"ldo_dc":HDR+"""
Vref vref 0 1.215
Xldo vref out vdd 0 pb_tail pb_fold nb_cascn ldo054 cc=5p rz=5k cff=10p cfb=1p ibuf=50u passm=200 bufm=8 rg=1k cfo=0.01p
Iload out 0 5m
Resr out cout 0.5
Cout cout 0 33n
Cpex out 0 300f
.op
.control
run
print v(out) i(Vdd)
.endc
.end
""",
"ref_dc":HDR+"""
Vin inp 0 1.215
Xref inp out vdd 0 pb_tail pb_fold nb_cascn refbuf_b
Rdiv1 out vcm 47.2k
Vcm vcm 0 1.65
Cdec out 0 10p
Cpex out 0 100f
.op
.control
run
print v(out) i(Vdd)
.endc
.end
""",
"int_tg_dc":HDR+"""
Vin vin 0 1.85
Vphi phi1 0 3.3
Vphib phi1b 0 0
Xtg ns vin phi1 phi1b vdd 0 tg049
Rload ns vcm 10k
Vcm vcm 0 1.65
Cpex ns 0 50f
.op
.control
run
print v(ns) i(Vdd)
.endc
.end
""",
"pga_follower_ac":HDR+"""
Vin inp 0 1.45 ac 0.5
Vinn inn 0 1.45 ac -0.5
Xota inp inn out vdd 0 pb_tail pb_fold nb_cascn ota_I
Cl out 0 3p
Cpex out 0 150f
.control
op
print v(out) i(Vdd)
ac dec 20 10 100Meg
meas ac gain_db max vdb(out) from=10 to=100Meg
meas ac ugb when vdb(out)=0 from=10 to=100Meg
.endc
.end
""",
"aux_trim_dc":HDR+"""
* trim unit W0.6 L6, pb_trim_p from ref diode stack approx bias 2.6V labelled
Vbt pb_trim_p 0 2.6
Xtr tru pb_trim_p vdd vdd pfet_03v3 w=0.6u l=6u m=1 par=1
Xsw tru sel tr_busL 0 nfet_03v3 w=0.6u l=0.5u m=1 par=1
Vsel sel 0 3.3
Vbus tr_busL 0 1.0
Cpex tru 0 20f
.op
.control
run
print v(tru) i(Vbus) i(Vdd)
.endc
.end
""",
}
res={}
os.makedirs(os.path.join(OUT,"decks"),exist_ok=True)
os.makedirs(os.path.join(OUT,"logs"),exist_ok=True)
for name,deck in DECKS.items():
    p=os.path.join(OUT,"decks",name+".spice"); open(p,"w").write(deck)
    r=subprocess.run([NG,"-b",p],capture_output=True,text=True,timeout=180,cwd=PDK)
    open(os.path.join(OUT,"logs",name+".log"),"w").write(r.stdout+r.stderr)
    keep=[ln.strip() for ln in (r.stdout+r.stderr).splitlines()
          if (re.search(r"v\(|i\(|gain_db|ugb",ln) and "=" in ln)]
    res[name]=dict(returncode=r.returncode,lines=keep[:16])
    print(name,"rc",r.returncode); [print(" ",k) for k in keep[:10]]
json.dump(res,open(os.path.join(OUT,"sim_results.json"),"w"),indent=1)
