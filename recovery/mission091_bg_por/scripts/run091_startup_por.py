#!/usr/bin/env python3
"""Mission091 startup + Pandey-style POR/bias_valid diagnostic decks.
POR42 NOT executed (owner-reserved). Candidate: bg091 (masked
supply-proportional arm seeds) + bg091_dac + ptat32 + por091_cmp
(transistor vref-vs-nt1 comparator, supply-prop tail bias,
hysteresis leg) + dwell 300us [B counter equivalent] + vdd>3.0
[B] + soft-start ibn gating (090 candidate). Baseline:
bg061_donly+bg068_dac direct ibn load, no POR.
Corners/ramps incl 5ms very-slow ramp and brownout dip decks."""
import sys, json, math, pathlib, subprocess, concurrent.futures
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from common091 import M, NG, LIB, hdr, BGINC, h_shape, C_RATIO, dac_lines

def deck(corner,temp,ramp_us,candidate,tstop_us,brownout=False):
    cpins,cvs=dac_lines(128,"s",8); tpins,tvs=dac_lines(32,"t",6)
    gen=f"Bcurv vdd vref I={{-{C_RATIO:.8g}*{h_shape(temp):.8g}*i(vsibp)}}\n"
    loads="""Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 100meg
Cvref vref 0 47p
"""
    if candidate:
        core,dac="bg091","bg091_dac"
        feed="""Xbl1 ibn ibn ybl 0 nfet_03v3 w=1u l=1u m=1 par=1
Xbl2 ybl ybl 0 0 nfet_03v3 w=1u l=2u m=1 par=1
Xsw ibn gss nb_gated 0 nfet_03v3 w=100u l=1u m=1 par=1
Rss valid gss 200k
Css gss 0 100p
Xnb1 nb_gated nb_gated yb1 0 nfet_03v3 w=6u l=1u m=2 par=2
Xnb2 yb1 yb1 0 0 nfet_03v3 w=6u l=2u m=2 par=2
Rpd nb_gated 0 1meg
Xpor vdd 0 vref xbg.nt1 por_out por091_cmp
Binwin inwin 0 V={ (v(por_out)>1.65 && v(vdd)>3.0) ? 3.3 : 0 }
Bdwell dwell 0 I={ v(inwin)>1.65 ? -1u : 10u }
Cdwell dwell 0 182p ic=0
Bdclamp dwell 0 I={ v(dwell)>3.3 ? (v(dwell)-3.3)*1m : (v(dwell)<0 ? v(dwell)*1m : 0) }
Bvalid valid 0 V={1.65*(1+tanh((v(dwell)-1.65)/0.05))}
"""
        nbnode="nb_gated"
    else:
        core,dac="bg061_donly","bg068_dac"
        feed="""Xnb1 ibn ibn yb1 0 nfet_03v3 w=6u l=1u m=2 par=2
Xnb2 yb1 yb1 0 0 nfet_03v3 w=6u l=2u m=2 par=2
Vvalid valid 0 0
Vpor por_out 0 0
"""
        nbnode="ibn"
    if brownout:
        # ramp 200us, settle, dip to 1.8V 600-700us (10us edges), recover
        pwl="PWL(0 0 200u 3.3 600u 3.3 610u 1.8 700u 1.8 710u 3.3 1400u 3.3)"
    else:
        pwl=f"PWL(0 0 {ramp_us}u 3.3 {tstop_us}u 3.3)"
    corearg=" r2len=578u" if core=="bg061_donly" else ""
    step=1.0 if tstop_us>2000 else 0.5
    return (hdr(LIB[corner],temp)+BGINC+
        f"Vdd vdd 0 {pwl}\nXbg vdd 0 vref ibp ibn icp1 icn2 {core}{corearg}\n{loads}{feed}"
        f"Xdac vdd 0 vref {cpins} {dac}\n{cvs}"
        f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat\n{tvs}{gen}"
        f".ic v(vref)=0 v(xbg.pg)=0\n"
        f".tran {step}u {tstop_us}u 0 {2*step}u uic\n"
        f".control\nrun\nwrdata {{CSV}} v(vdd) v(vref) v(xbg.nt1) v(xbg.nt2) v(xbg.st) v(xbg.nb) v({nbnode}) v(por_out) v(valid) i(vdd)\n.endc\n.end\n")

def run_one(job):
    name,d=job; csv=M/f"raw/{name}.csv"
    (M/f"decks/{name}.spice").write_text(d.replace("{CSV}",str(csv)))
    if csv.exists() and csv.stat().st_size>1000:
        return name,True
    try:
        r=subprocess.run([NG,"-b",str(M/f"decks/{name}.spice")],capture_output=True,text=True,timeout=1200)
        out=r.stdout+r.stderr
    except subprocess.TimeoutExpired:
        out="TIMEOUT"
    (M/f"logs/{name}.log").write_text(out)
    return name,csv.exists()

def analyze(name):
    import numpy as np
    d=np.loadtxt(M/f"raw/{name}.csv"); t=d[:,0]*1e6
    vdd,vref,nt1,nt2,st,nbraw,nbload,por,valid,idd=[d[:,i] for i in range(1,21,2)]
    fin=lambda x: float(np.median(x[t>t[-1]-20]))
    vf,nbf,nlf=fin(vref),fin(nbraw),fin(nbload)
    def first(cond):
        return float(t[np.argmax(cond)]) if cond.any() else None
    tv=first(valid>1.65); tp=first(por>1.65)
    # last valid assertion (brownout re-assert)
    idx=np.where(valid>1.65)[0]
    tv_last=None
    if len(idx):
        breaks=np.where(np.diff(idx)>5)[0]
        tv_last=float(t[idx[breaks[-1]+1]]) if len(breaks) else float(t[idx[0]])
    iv=int(np.argmax(valid>1.65)) if tv is not None else None
    return dict(vref_final=vf,vref_peak=float(vref.max()),
        vref_peak_over_final_mV=float((vref.max()-vf)*1e3),
        started=bool(vf>1.1), nt1_final=fin(nt1), st_final=fin(st),
        nb_raw_peak_over_final_mV=float((nbraw.max()-nbf)*1e3),
        nb_load_peak_over_final_mV=float((nbload.max()-nlf)*1e3),
        nb_load_peak_after_valid_mV=(float((nbload[iv:].max()-nlf)*1e3) if iv is not None else None),
        t_por_us=tp,t_valid_us=tv,t_valid_last_assert_us=tv_last,
        vref_err_at_valid_mV=(float((vref[iv]-vf)*1e3) if iv is not None else None),
        por_final=fin(por),valid_final=fin(valid),idd_final_uA=float(-fin(idd)*1e6))

if __name__=="__main__":
    jobs=[]
    for corner,temp in (("tt",27),("ss",-40),("ff",-40)):
        for ramp in ((1,200,1000) if corner!="ff" else (1,50,200,1000)):
            jobs.append((f"por091_cand_{corner}{temp}_r{ramp}",deck(corner,temp,ramp,1,ramp+700)))
    for corner,temp,ramp in (("ff",105,200),("ss",105,200),("ff",-40,5000),("tt",27,5000)):
        jobs.append((f"por091_cand_{corner}{temp}_r{ramp}",deck(corner,temp,ramp,1,ramp+700)))
    for corner,temp in (("tt",27),("ff",-40)):
        jobs.append((f"por091_cand_{corner}{temp}_brownout",deck(corner,temp,200,1,1400,brownout=True)))
    for ramp in (50,200,1000,5000):
        jobs.append((f"por091_base_ff-40_r{ramp}",deck("ff",-40,ramp,0,ramp+400)))
    jobs.append(("por091_base_tt27_r200",deck("tt",27,200,0,600)))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
        done=dict(ex.map(run_one,jobs))
    res={}
    for name,ok in done.items():
        res[name]=analyze(name) if ok else {"fail":"no_csv"}
        print(name,json.dumps(res[name]))
    json.dump(res,open(M/"results/startup_por091.json","w"),indent=1)
    print("STARTUP_POR091_DONE",len(res))
