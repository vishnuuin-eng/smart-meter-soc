#!/usr/bin/env python3
"""Mission105 x4-core BG flicker sim: PPA + SNDR20 incl BG.
GF180 3.3V schematic only, layout gated, NO push, production HOLD, <=105C.
Budget frozen Mission103: SNDR20>=85dB incl BG multiplicative noise;
BG total <=38.9uVrms (0.1-500Hz, fnoicor=1) w/ PGA fold w1.25 0.5076uV
+ other 0.413uV; target <=34.2, ceiling <=68.4uVrms. No spec relaxation.
Builds on Mission104 (copied run104.py + src/): each core = full duplicate
sin15+mir15+servo-chop BG + own wide trim DAC code128 + own PTAT standk3.7
+ own Cnt20px2 + own diode loads. Shared: vdd, DEM/servo clock nets,
SC-notch hold cap, chop2 buffer + post-notch (104 adopted candidate).
x4 phasing: DEM rotations A=123 B=231 C=312 D=123; servo-chop A/C straight,
B/D opposite (D repeats A rotation, opposite chop, decorrelates chop phase).
Static noise = switches frozen (ngspice no PNoise [U]); dynamic residual
[E] Mission103 formula dyn_frac 0.459-0.559 + PSD(fdem)*sqrt(500).
Labels [M] measured [E] model/arithmetic [U] unqualified.
Modes: anchor | static | tran | corners | mc   (anchor first)
"""
import sys,json,math,pathlib,concurrent.futures,re
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import run104 as R
M=R.M;T=R.T
CORES=[("A","ph1 ph2 ph3","sch schb"),("B","ph2 ph3 ph1","schb sch"),
       ("C","ph3 ph1 ph2","sch schb"),("D","ph1 ph2 ph3","schb sch")]
PHASES="Vph1 ph1 0 0\nVph2 ph2 0 3.3\nVph3 ph3 0 3.3\nVsch sch 0 3.3\nVschb schb 0 0\n"
def cores_body(n):
    return "".join(R.bg_core_block(s,ph,sch) for s,ph,sch in CORES[:n])
def static_job(spec):
    name,n,corner=spec
    lib,temp=R.CORN[corner]
    if n==1:
        body=cores_body(1)+"CvrefA vrefA 0 47p\n";outnode="vrefA"
        pr="print v(vrefA) i(vdd) v(xbgA.nt1) v(xbgA.nt2) v(xbgA.pg)\n"
    else:
        body=cores_body(n)+"".join(f"Cvref{s} vref{s} 0 47p\nRavg{s} vref{s} vavg 100k\n"
                                   for s,_,_ in CORES[:n])
        body+="Cvavg vavg 0 47p\nRavgload vavg 0 100meg\n";outnode="vavg"
        pr="print "+" ".join(f"v(vref{s})" for s,_,_ in CORES[:n])+" v(vavg) i(vdd)\n"
    deck=(f"m105_{name}\n"+R.head(lib,temp)+R.BG_INC()+f"Vdd vdd 0 3.3 AC 1\n{PHASES}{body}"
      f".control\nop\n{pr}noise v({outnode}) Vdd dec 25 0.1 1meg\nsetplot noise1\n"
      f"wrdata {M}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists():return name,dict(fail=out[-500:])
    r=dict(ncore=n,corner=corner,integ_0p1_500_uV=R.integ(csv,1,0.1,500),
        integ_1_500_uV=R.integ(csv,1,1,500),psd_amp_25k6_uVrtHz=R.psd_amp(csv,1,25600),
        psd_amp_1_uVrtHz=R.psd_amp(csv,1,1),idd_uA=abs(vals.get("i(vdd)",0))*1e6,
        vavg=vals.get("v(vavg)"))
    for s,_,_ in CORES[:n]:r[f"vref{s}"]=vals.get(f"v(vref{s.lower()})")
    return name,r
def tran_job(spec):
    name,n,corner,chold_p=spec
    lib,temp=R.CORN[corner];ncyc=24
    clocks=R.dem_phases()+R.pulse("sch","sch",T/4,T/2)+R.pulseb("schb","schb",T/4,T/2)
    body=cores_body(n)+"".join(f"Cvref{s} vref{s} 0 0.001p\n" for s,_,_ in CORES[:n])
    notch=R.sc_notch([(f"vref{s}",s) for s,_,_ in CORES[:n]])
    if chold_p!=20:notch=notch.replace("Chold vnotch 0 20p",f"Chold vnotch 0 {chold_p}p")
    body+=notch
    body+=R.chop2_buffer_chain(cq_p=10,post_wn=1,post_wp=2)
    nodes=[f"vref{s}" for s,_,_ in CORES[:n]]+["vnotch","vbuf","vout"]
    wr=" ".join(f"v({x})" for x in nodes)+" i(vdd)"
    deck=(f"m105_{name}\n"+R.head(lib,temp)+R.BG_INC()+f"Vdd vdd 0 3.3\n{clocks}{body}"
      f".control\nop\nprint v(vrefA) i(vdd)\ntran 100n {ncyc*T:.6g} 0 100n\n"
      f"wrdata {M}/raw/{name}.csv {wr}\n.endc\n.end\n")
    out=R.run_deck(name,deck);vals=R.prints(out);csv=M/f"raw/{name}.csv"
    if not csv.exists() or "TIMEOUT" in out:return name,dict(fail=out[-500:])
    a=np.loadtxt(csv);t=a[:,0];m=t>(ncyc-12)*T
    r=dict(ncore=n,corner=corner,chold_pF=chold_p,vrefA_op=vals.get("v(vrefa)"),
           idd_op_uA=abs(vals.get("i(vdd)",0))*1e6,
           idd_tran_uA=float(-np.mean(a[m,1+2*len(nodes)])*1e6))
    for i,node in enumerate(nodes):
        x=a[m,1+2*i];r[node+"_mean"]=float(np.mean(x))
        r[node+"_pp_uV"]=float((np.max(x)-np.min(x))*1e6)
        r[node+"_rmsdev_uV"]=float(np.std(x)*1e6)
    avg=float(np.mean([r[f"vref{s}_mean"] for s,_,_ in CORES[:n]]))
    r["vout_minus_avgcore_mean_uV"]=float((r["vout_mean"]-avg)*1e6)
    r["core_mean_spread_uV"]=float((max(r[f"vref{s}_mean"] for s,_,_ in CORES[:n])
                                   -min(r[f"vref{s}_mean"] for s,_,_ in CORES[:n]))*1e6)
    ph=(t[m]%T)*1e6;hm=(ph<8)|(ph>12);x=a[m,1+2*(len(nodes)-1)][hm]
    r["vout_hold_pp_uV"]=float((x.max()-x.min())*1e6)
    r["vout_hold_rmsdev_uV"]=float(np.std(x)*1e6)
    r["vout_hold_mean"]=float(np.mean(x))
    return name,r
def mc_job(seed):
    """x4 OP mismatch only (sw_stat_mismatch=1 global=0): per-core vref
    spread vs resistor-averaged vavg spread. Fixed DAC code128, no re-trim:
    measures raw offset averaging, NOT trimmed yield."""
    name=f"bg_x4_mc_s{seed}"
    body=cores_body(4)+"".join(f"Cvref{s} vref{s} 0 47p\nRavg{s} vref{s} vavg 100k\n"
                               for s,_,_ in CORES)
    body+="Cvavg vavg 0 47p\nRavgload vavg 0 100meg\n"
    # OP solver degenerates on x4 mismatch decks (12/16 collapsed, seed10501
    # tran settles 1.2073V): use tran settle 400u uic, final values.
    deck=(f"m105_{name}\n"+R.head()+R.BG_INC()+f"Vdd vdd 0 3.3\n{PHASES}{body}"
      f".control\ntran 200n 400u 0 200n uic\n"
      f"wrdata {M}/raw/{name}.csv v(vrefA) v(vrefB) v(vrefC) v(vrefD) v(vavg) i(vdd)\n.endc\n.end\n")
    deck=deck.replace(".param sw_stat_mismatch=0",
                      f".param sw_stat_mismatch=1\n.options seed={seed}")
    out=R.run_deck(name,deck);csv=M/f"raw/{name}.csv"
    if not csv.exists():return name,dict(seed=seed,fail=out[-500:])
    a=np.loadtxt(csv);last=a[-1]
    r=dict(seed=seed,method="tran_settle_400u",
           vavg=float(last[9]),idd_uA=float(abs(last[11])*1e6))
    for i,(s,_,_) in enumerate(CORES):r[f"vref{s}"]=float(last[1+2*i])
    return name,r
def save(res):
    path=M/"results/results105.json"
    if path.exists():
        prev=json.load(open(path))
        for k,v in res.items():
            if isinstance(v,dict) and isinstance(prev.get(k),dict):prev[k].update(v)
            else:prev[k]=v
        res=prev
    json.dump(res,open(path,"w"),indent=1)
    print(json.dumps(res,indent=1))
def main():
    R.buf104_src();R.bg_variant("sin15mir15chop")
    mode=sys.argv[1] if len(sys.argv)>1 else "anchor";res={}
    if mode=="anchor":
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res["bg_static"]=dict(ex.map(static_job,
                [("bg_x1_static_tt27",1,"tt27"),("bg_x2_static_tt27",2,"tt27")]))
    elif mode=="static":
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res["bg_static"]=dict(ex.map(static_job,
                [("bg_x3_static_tt27",3,"tt27"),("bg_x4_static_tt27",4,"tt27")]))
    elif mode=="corners":
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res["bg_static"]=dict(ex.map(static_job,
                [("bg_x4_static_ss105",4,"ss105"),("bg_x4_static_ffm40",4,"ffm40"),
                 ("bg_x1_static_ss105",1,"ss105"),("bg_x1_static_ffm40",1,"ffm40")]))
    elif mode=="tran":
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res["bg_tran"]=dict(ex.map(tran_job,
                [("bgtran_x4_chain_tt27",4,"tt27",20),
                 ("bgtran_x2_chain_tt27",2,"tt27",20)]))
    elif mode=="tranch40":
        with concurrent.futures.ThreadPoolExecutor(1) as ex:
            res["bg_tran"]=dict(ex.map(tran_job,
                [("bgtran_x4_chain_ch40_tt27",4,"tt27",40)]))
    elif mode=="tranff":
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            res["bg_tran"]=dict(ex.map(tran_job,
                [("bgtran_x4_chain_ffm40",4,"ffm40",20),
                 ("bgtran_x4_chain_ss105",4,"ss105",20)]))
    elif mode=="mc":
        seeds=list(range(10501,10517))
        with concurrent.futures.ThreadPoolExecutor(4) as ex:
            res["bg_mc"]=dict(ex.map(mc_job,seeds))
    else:raise SystemExit(f"unknown mode {mode}")
    save(res);print("MISSION105_DONE",mode)
if __name__=="__main__":main()
