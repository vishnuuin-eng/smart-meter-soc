#!/usr/bin/env python3
import subprocess,json,math,os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
# reuse helpers by exec of run089 definitions would rerun; duplicate minimal
BASE=os.path.expanduser("~/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery")
OUT=f"{BASE}/mission089_aux"; NG=os.path.expanduser("~/workspace/tools/ngspice42/usr/bin/ngspice")
PDK="/home/hatch/workspace/pdk/gf180mcuD/libs.tech/ngspice"
CORN={"tt27":("typical","res_typical",27),"ss105":("ss","res_ss",105),"ffm40":("ff","res_ff",-40)}
def deck(corn,cout,mode):
    lib,res,temp=CORN[corn]
    d=f"m089b {corn}\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n.param sw_stat_global=0\n.lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice {res}\n.options temp={temp} reltol=1e-4 abstol=1e-12 vntol=1e-6\n"
    for f in ["mission049_adc_bias/blocks049.spice","mission051_iter/blocks051.spice","mission054_iter/blocks054.spice"]:
        d+=f".include {BASE}/{f}\n"
    d+=f"Vdd vdd 0 DC 3.3{' AC 1' if mode=='psrr' else ''}\nXbias vdd 0 pb_tail pb_fold nb_cascn bias049 kscale=0.5\nVref vref 0 1.216\n"
    d+="Xldo vref out vdd 0 pb_tail pb_fold nb_cascn ldo054 cc=5p rz=5k cff=10p cfb=1p ibuf=50u passm=200 bufm=8 rg=0.01 cfo=0.01p\n"
    d+=("Iload out 0 5m\n" if mode=="psrr" else "Iload out 0 PULSE(0.1m 5m 5u 100n 100n 20u 50u)\n")
    d+=f"Cout oc 0 {cout}\nResr out oc 0.5\nDclamp 0 out dmod\n.model dmod d(is=1e-14)\n"
    d+=(".ac dec 20 10 100meg\n" if mode=="psrr" else ".tran 20n 40u\n")
    return d
def run(tag,d,wr):
    d+=f".control\nrun\nset filetype=ascii\nwrdata {OUT}/raw/{tag}.csv {wr}\n.endc\n.end\n"
    open(f"{OUT}/decks/{tag}.spice","w").write(d)
    r=subprocess.run([NG,"-b",f"{OUT}/decks/{tag}.spice"],capture_output=True,text=True,timeout=300)
    open(f"{OUT}/logs/{tag}.log","w").write(r.stdout+r.stderr)
    rows=[[float(x) for x in l.split()] for l in open(f"{OUT}/raw/{tag}.csv") if l.split()]
    return r.returncode,rows
res=[]
for corn in CORN:
    tag=f"ldo_{corn}_il5m_cout100n"; rc,rows=run(tag,deck(corn,"100n","psrr"),"vm(out)")
    pts=[(r[0],-20*math.log10(max(r[1],1e-12))) for r in rows if r[0]>0]
    at=lambda f:min(pts,key=lambda x:abs(math.log10(x[0]/f)))[1]
    mn=min(pts,key=lambda x:x[1])
    rec={"deck":tag,"rc":rc,"psrr_819k_dB":at(819200),"psrr_100k_dB":at(1e5),"psrr_min_dB":mn[1],"f_min_Hz":mn[0]}
    res.append(rec); print(rec)
for corn in ["tt27","ss105"]:
    for cout in ["33n","100n"]:
        tag=f"ldo_{corn}_step_cout{cout}"; rc,rows=run(tag,deck(corn,cout,"step"),"v(out) i(vdd)")
        # cols t out t i ; step at 5u, err vs 2.5 nominal approx: use pre-step mean
        pre=[r[1] for r in rows if 4e-6<r[0]<5e-6]; v0=sum(pre)/len(pre)
        post=[r for r in rows if r[0]>=5e-6]
        settle=None
        for i,r in enumerate(post):
            if all(abs(x[1]-v0)<=0.010 for x in post[i:i+50]) and len(post[i:i+50])>=50:
                settle=(r[0]-5e-6)*1e6; break
        rec={"deck":tag,"rc":rc,"v_pre":v0,"v_min":min(r[1] for r in post),"v_max":max(r[1] for r in post),
             "err_at_15us_mV":(min(post,key=lambda r:abs(r[0]-15e-6))[1]-v0)*1e3,"settle10mV_us":settle}
        res.append(rec); print(rec)
json.dump(res,open(f"{OUT}/results/results089b.json","w"),indent=1)
