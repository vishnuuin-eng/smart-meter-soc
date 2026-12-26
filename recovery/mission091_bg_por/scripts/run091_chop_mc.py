#!/usr/bin/env python3
"""Mission091 chopped MC bounded: bg091_chop (startup fix ported,
r2poly=578u) chopw=5u 100kHz + bg091_dac128 + ptat32 + Bcurv,
tran 200us, avg/ripple 150-200us, Cvref47p load.
tt27 mismatch seeds101-106 n=6, ss105 mismatch seeds101-103 n=3,
nominal tt27/ss105. Kim&Jang ACCESS2025: reference flicker
determines DSM SNDR; chopping moves offset/flicker to chop freq
at cost of ripple - here offset-sigma + ripple quantified bounded.
n=6/3 is NOT qualification; per-seed trim + ripple filter owed."""
import sys, json, pathlib, subprocess, concurrent.futures, re
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common091 import M, NG, LIB, hdr, BGINC, h_shape, C_RATIO, dac_lines, LOADS
def deck(corner,temp,mismatch=0,seed=None):
    cpins,cvs=dac_lines(128,"s",8); tpins,tvs=dac_lines(32,"t",6)
    gen=f"Bcurv vdd vref I={{-{C_RATIO:.8g}*{h_shape(temp):.8g}*i(vsibp)}}\n"
    return (hdr(LIB[corner],temp,mismatch,0,seed)+BGINC+
        "Vdd vdd 0 3.3\n"
        "Vclk clk 0 PULSE(0 3.3 5u 2n 2n 5u 10u)\n"
        "Vclkb clkb 0 PULSE(3.3 0 5u 2n 2n 5u 10u)\n"
        f"Xbg vdd 0 vref ibp ibn icp1 icn2 clk clkb bg091_chop chopw=5u\n{LOADS}"
        f"Xdac vdd 0 vref {cpins} bg091_dac\n{cvs}"
        f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat\n{tvs}{gen}"
        ".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36\n"
        ".tran 0.1u 200u 0 0.1u\n"
        ".meas tran vref_avg avg v(vref) from=150u to=200u\n"
        ".meas tran vref_max max v(vref) from=150u to=200u\n"
        ".meas tran vref_min min v(vref) from=150u to=200u\n"
        ".meas tran idd_avg avg i(vdd) from=150u to=200u\n.end\n")
def run_one(job):
    name,d=job
    (M/f"decks/{name}.spice").write_text(d)
    logf=M/f"logs/{name}.log"
    if logf.exists() and "vref_avg" in logf.read_text():
        out=logf.read_text()
    else:
        try:
            r=subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],capture_output=True,text=True,timeout=1200)
            out=r.stdout+r.stderr
        except subprocess.TimeoutExpired: out="TIMEOUT"
        logf.write_text(out)
    res={}
    for k in("vref_avg","vref_max","vref_min","idd_avg"):
        mm=re.search(k+r"\s*=\s*([-+.0-9eE]+)",out)
        res[k]=float(mm.group(1)) if mm else None
    if res["vref_max"] is not None:
        res["ripple_pp_mV"]=(res["vref_max"]-res["vref_min"])*1e3
    return name,res
if __name__=="__main__":
    import numpy as np
    jobs=[("chop091_tt27_nom",deck("tt",27)),("chop091_ss105_nom",deck("ss",105))]
    jobs+=[(f"chop091_tt27_s{s}",deck("tt",27,1,s)) for s in range(101,107)]
    jobs+=[(f"chop091_ss105_s{s}",deck("ss",105,1,s)) for s in range(101,104)]
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        res=dict(ex.map(run_one,jobs))
    for k,v in res.items(): print(k,v)
    for tag,nom,seeds in (("tt27","chop091_tt27_nom",range(101,107)),
                          ("ss105","chop091_ss105_nom",range(101,104))):
        avg=np.array([res[f"chop091_{tag}_s{s}"]["vref_avg"] for s in seeds])
        rip=np.array([res[f"chop091_{tag}_s{s}"]["ripple_pp_mV"] for s in seeds])
        res[f"summary_{tag}"]=dict(n=len(avg),nom_avg=res[nom]["vref_avg"],
            nom_ripple_mV=res[nom]["ripple_pp_mV"],
            offset_mean_mV=float((avg.mean()-res[nom]["vref_avg"])*1e3),
            offset_sigma_mV=float(avg.std(ddof=1)*1e3),
            offset_range_mV=[float((avg.min()-res[nom]["vref_avg"])*1e3),
                             float((avg.max()-res[nom]["vref_avg"])*1e3)],
            ripple_mean_mV=float(rip.mean()),ripple_max_mV=float(rip.max()))
        print(tag,res[f"summary_{tag}"])
    json.dump(res,open(M/"results/chop091.json","w"),indent=1)
    print("CHOP091_DONE")
