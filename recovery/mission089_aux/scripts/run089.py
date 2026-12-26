#!/usr/bin/env python3
"""Mission089 workstream C: comparator held-node kickback + LDO PSRR gaps.
No POR42 decks (owner-reserved). POR handled analytically in report.
Decks derived from mission050 comp_kick_pick (t2x2) and mission054 fp2_cout33.
"""
import subprocess, json, math, os
BASE=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery")
OUT=f"{BASE}/mission089_aux"; NG=os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice")
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
CORN={"tt27":("typical","bjt_typical","res_typical",27,3.3),
      "ss105":("ss","bjt_ss","res_ss",105,3.3),
      "ffm40":("ff","bjt_ff","res_ff",-40,3.3),
      "ssm40":("ss","bjt_ss","res_ss",-40,3.3)}
def hdr(corn,bjt=True):
    lib,bj,res,temp,vdd=CORN[corn]
    s=f"m089 {corn}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n.param sw_stat_global=0\n"
    s+=f".lib {PDK}/sm141064.ngspice {lib}\n"
    if bjt: s+=f".lib {PDK}/sm141064.ngspice {bj}\n"
    s+=f".lib {PDK}/sm141064.ngspice {res}\n.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n"
    return s,vdd
def run(name,deck):
    open(f"{OUT}/decks/{name}.spice","w").write(deck)
    r=subprocess.run([NG,"-b",f"{OUT}/decks/{name}.spice"],capture_output=True,text=True,timeout=300)
    open(f"{OUT}/logs/{name}.log","w").write(r.stdout+r.stderr)
    return r.returncode
def readcsv(name):
    rows=[]
    for line in open(f"{OUT}/raw/{name}.csv"):
        p=line.split()
        if len(p)>=2:
            try: rows.append([float(x) for x in p])
            except ValueError: pass
    return rows

results={"comp":[],"ldo":[]}
# ---- Comparator: t2x2, Vid=5mV, Cnode to gnd, optional Rhold to ideal Vcm+-Vid/2
# Rhold is a Thevenin proxy for OTA-held Int2 node (NOT the real OTA) [E proxy, M deck]
for corn in ["tt27","ss105","ffm40"]:
    for rhold in [None,100e3,10e3,1e3,200]:
        for cnode in ([2e-12] if rhold is not None else [2e-12,5e-12,10e-12]):
            tag=f"comp_{corn}_c{cnode*1e12:g}p_r{'float' if rhold is None else f'{rhold/1e3:g}k'}"
            h,vdd=hdr(corn)
            d=h+f".include {BASE}/mission050_iter/src/variants050.spice\n.param t1m=1 t2m=2 lpm=3 lnm=4 ldm=1\n"
            d+=f"Vdd vdd 0 {vdd}\nCinp inp 0 {cnode:g}\nCinn inn 0 {cnode:g}\n.ic v(inp)=1.6525 v(inn)=1.6475\n"
            if rhold is not None:
                d+=f"Vp vhp 0 1.6525\nVn vhn 0 1.6475\nRp inp vhp {rhold:g}\nRn inn vhn {rhold:g}\n"
            d+="Vclk1 clk1n 0 PULSE(3.3 0 0.5u 2n 2n 0.4u 10u)\nVclk2 clk2 0 PULSE(0 3.3 0.52u 2n 2n 0.4u 10u)\n"
            d+="Vpb1 pb_t1 0 2.15\nVpb2 pb_t2 0 0.95\nXcmp inp inn outp outb clk1n clk2 pb_t1 pb_t2 vdd 0 comp_v2\n"
            d+="Clp outp 0 20f\nClb outb 0 20f\n.ic v(outp)=3.3 v(outb)=3.3\n.tran 0.5n 1.7u\n.control\nrun\nset filetype=ascii\n"
            d+=f"wrdata {OUT}/raw/{tag}.csv v(inp) v(inn) v(outp) v(outb)\n.endc\n.end\n"
            rc=run(tag,d); rows=readcsv(tag)
            # wrdata columns: t inp t inn t outp t outb
            ev=[r for r in rows if r[0]>=0.5e-6]
            cm=[(r[1]+r[3])/2-1.65 for r in ev]; diff=[(r[1]-r[3])-0.005 for r in ev]
            def at(tus,arr):
                return min(zip([r[0] for r in ev],arr),key=lambda x:abs(x[0]-tus*1e-6))[1]
            rec={"deck":tag,"rc":rc,"corner":corn,"cnode_pF":cnode*1e12,"rhold_ohm":rhold,
                 "cm_peak_mV":max(cm)*1e3,"cm_min_mV":min(cm)*1e3,
                 "diff_peak_abs_mV":max(abs(x) for x in diff)*1e3,
                 "cm_at_0.9us_mV":at(0.9,cm)*1e3,"cm_at_1.3us_mV":at(1.3,cm)*1e3,
                 "diff_at_0.9us_mV":at(0.9,diff)*1e3,
                 "outp_final_V":ev[-1][5],"outb_final_V":ev[-1][7],
                 "correct":bool(ev[-1][5]>ev[-1][7])}
            results["comp"].append(rec); print(tag,rec)
# ---- LDO fp2_cout33 pick: PSRR vs load/corner (ff-40 was NOT_RUN in 054) + fix screens
def ldo_deck(corn,iload,cff="10p",cout="33n",esr=0.5,cc="5p"):
    h,vdd=hdr(corn,bjt=False)
    d=h
    for f in ["mission049_adc_bias/blocks049.spice","mission051_iter/blocks051.spice","mission054_iter/blocks054.spice"]:
        d+=f".include {BASE}/{f}\n"
    d+=f"Vdd vdd 0 DC {vdd} AC 1\nXbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=0.5\nVref vref 0 1.216\n"
    d+=f"Xldo vref out vdd 0 pb_tail pb_fold nb_cascn ldo054 cc={cc} rz=5k cff={cff} cfb=1p ibuf=50u passm=200 bufm=8 rg=0.01 cfo=0.01p\n"
    d+=f"Iload out 0 {iload}\nCout oc 0 {cout}\nResr out oc {esr}\nDclamp 0 out dmod\n.model dmod d(is=1e-14)\n"
    d+=".ac dec 20 10 100meg\n.control\nrun\nset filetype=ascii\n"
    return d
cases=[]
for corn in ["tt27","ss105","ffm40"]:
    for il in ["0.1m","1m","5m"]: cases.append((f"ldo_{corn}_il{il}",corn,il,{}))
for tag,kw in [("cff22",{"cff":"22p"}),("cff47",{"cff":"47p"}),("cout100n",{"cout":"100n"}),
               ("esr01",{"esr":0.1}),("cc3",{"cc":"3p"}),("cff47_cout100n",{"cff":"47p","cout":"100n"})]:
    cases.append((f"ldo_tt27_il1m_{tag}","tt27","1m",kw))
for tag,corn,il,kw in cases:
    d=ldo_deck(corn,il,**kw)+f"wrdata {OUT}/raw/{tag}.csv vm(out)\nprint v(out)\n.endc\n.end\n"
    rc=run(tag,d); rows=readcsv(tag)  # f, vm(out)  (wrdata: x y)
    pts=[(r[0],-20*math.log10(max(r[1],1e-12))) for r in rows if r[0]>0]
    def psrr_at(f): return min(pts,key=lambda x:abs(math.log10(x[0]/f)))[1]
    mn=min(pts,key=lambda x:x[1]); mn819=min([p for p in pts if p[0]>=819200],key=lambda x:x[1])
    rec={"deck":tag,"rc":rc,"corner":corn,"iload":il,"fix":kw,
         "psrr_100Hz_dB":psrr_at(100),"psrr_10k_dB":psrr_at(1e4),"psrr_100k_dB":psrr_at(1e5),
         "psrr_819k_dB":psrr_at(819200),"psrr_min_dB":mn[1],"f_min_Hz":mn[0],
         "psrr_min_ge819k_dB":mn819[1],"f_min_ge819k_Hz":mn819[0]}
    results["ldo"].append(rec); print(tag,rec)
json.dump(results,open(f"{OUT}/results/results089.json","w"),indent=1)
print("DONE",len(results["comp"]),len(results["ldo"]))
