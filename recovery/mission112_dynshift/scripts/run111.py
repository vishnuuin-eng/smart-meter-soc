#!/usr/bin/env python3
"""Mission111: (1) real curvature circuit replacing behavioral Bcurv,
(2) full 128 trim MC at sin14mir15chop+curvature, (3) PGA fold tail
(separate run096-derived stage in fold111.py).
GF180 3.3V schematic only, layout gated, NO push, production HOLD, <=105C.
Curvature idea: resistor-TC ratio. PTAT term ~ Vt*ln8*R2/R1; if
TC(R2)-TC(R1)=a>0, PTAT term gains quadratic a*T*(T-T0) component
(concave-up), replacing Bcurv I=-C*[ln(T/T0)-1+T0/T]*i(Vsibp) [B].
Variants: R2 fraction alpha pplus_u (tc1=+1375ppm) + ppolyf_u
(tc1=-90ppm); R1 fraction beta npolyf_u (tc1=-1400ppm) + ppolyf_u.
Total R1/R2 at tt nominal preserved. Gates unchanged from 110:
max|err|<=1.824mV vs 1.216V, box<=25ppm/K, target 1.2164V,
two-temp 27+85 trim, verify -40/27/85/105, same seeds as 099/110.
Modes: curv | anchor | trim | ffchk
"""
import sys, json, math, pathlib, concurrent.futures, hashlib, os, subprocess
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np
import run104 as R
M = R.M
LIB = {"tt": "typical", "ss": "ss", "ff": "ff"}
TEMPS = [-40, 27, 85, 105]
VREF_GATE = 1.216; VREF_TGT = 1.2164
GATE_ERR = 1.824; GATE_BOX = 25.0
PHASES = "Vph1 ph1 0 0\nVph2 ph2 0 3.3\nVph3 ph3 0 3.3\nVsch sch 0 3.3\nVschb schb 0 0\n"
C_RATIO = 0.059648330550785854

def head(lib, temp, mismatch=0, glob=0, seed=None):
    bjt = "bjt_typical" if lib == "typical" else f"bjt_{lib}"
    res = "res_typical" if lib == "typical" else f"res_{lib}"
    mim = "mimcap_typical" if lib == "typical" else f"mimcap_{lib}"
    s = (f".include {R.PDK}/design.ngspice\n.param sw_stat_mismatch={mismatch}\n"
         f".param sw_stat_global={glob}\n.param fnoicor=1\n"
         f".lib {R.PDK}/sm141064.ngspice {lib}\n.lib {R.PDK}/sm141064.ngspice {bjt}\n"
         f".lib {R.PDK}/sm141064.ngspice {res}\n.lib {R.PDK}/sm141064.ngspice {mim}\n"
         f".options temp={temp} itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n")
    if seed is not None: s += f".options seed={seed}\n"
    return s

# ---- curvature variant subckts derived from bg110_s14m15chop ----
R1_TOT = 350*56.949/1.949      # XR1 W2 L57 ppolyf_u tt [E]
R2_TOT = 350*577.949/1.949     # XR2 W2 L578 ppolyf_u tt [E]
def make_variant(name, kind, frac, scale=1.0):
    v = (M/"src/bg110_s14m15chop.spice").read_text()
    v = v.replace(".subckt bg110_s14m15chop", f".subckt {name}")
    v = v.replace(".ends bg110_s14m15chop", f".ends {name}")
    if kind == "r2pplus" and frac > 0:
        # pplus part alpha*R2: L = alpha*R2/185*(2-0.055); ppoly rest scaled
        lp = frac*R2_TOT*scale/185*1.945; lq = 578*(1-frac)*scale
        old = "XR2 vref e3 vdd ppolyf_u r_length={r2len} r_width=2u"
        new = (f"XR2a vref e3a vdd ppolyf_u r_length={lq:.3f}u r_width=2u\n"
               f"XR2b e3a e3 vdd pplus_u r_length={lp:.3f}u r_width=2u")
        assert old in v; v = v.replace(old, new)
    elif kind == "r1npoly" and frac > 0:
        ln = frac*R1_TOT*scale/310*1.947; lq = 57*(1-frac)*scale
        old = "XR1 nt2 e2 vdd ppolyf_u r_length={r1len} r_width=2u"
        new = (f"XR1a nt2 e2a vdd ppolyf_u r_length={lq:.3f}u r_width=2u\n"
               f"XR1b e2a e2 vdd npolyf_u r_length={ln:.3f}u r_width=2u")
        assert old in v; v = v.replace(old, new)
    (M/f"src/{name}.spice").write_text(
        f"* Mission111 curvature variant {kind} frac={frac} (from bg110_s14m15chop)\n" + v)
    return name

VARIANT = "bg111_s14m15chop"   # chosen, set by mode
BCURV = False
STANDK=7.46; STANDW=10.22
def inc():
    return "".join(f".include {M}/src/{f}\n" for f in
        ["bg099_hys.spice", "bg099_chop.spice", "bg109_dac_attstandwl3.spice",
         "por091.spice", "ref_buf104.spice", VARIANT + ".spice",
         "bg109_ptat_att3stand2.spice"])

def core_block(cc=128, pc=32, temp=27):
    cp, cvs = R.dac(cc, "sA", 8); tp, tvs = R.dac(pc, "tA", 6)
    bcurv = ""
    if BCURV:
        T = temp + 273.15
        f = math.log(T/300.15) - 1 + 300.15/T
        bcurv = f"BcurvA vdd vrefA I={{{-C_RATIO:.8g}*{f:.8g}*i(VsibpA)}}\n"
    return (f"XbgA vdd 0 vrefA ibpA ibnA icp1A icn2A ph1 ph2 ph3 sch schb {VARIANT}\n"
      f"Cnt1A xbgA.nt1 0 20p\nCnt2A xbgA.nt2 0 20p\n" + R.loads("A") +
      f"RrefA vrefA 0 100meg\n"
      f"XdacA vdd 0 vrefA {cp} bg109_dac_attstandwl3 standw={STANDW}u outw=6u rzlen=33u cgplen=160u\n{cvs}"
      f"XptatA vdd 0 vrefA xbgA.pg xbgA.vbc {tp} bg109_ptat_att3stand2 standk={STANDK}\n{tvs}"
      + R.nodeset("A", "vrefA") + bcurv)

def run_deck(name, deck, timeout=900, rawfile=None):
    (M/f"decks/{name}.spice").write_text(deck)
    h = hashlib.sha256(deck.encode()).hexdigest()
    hf = M/f"logs/{name}.deckhash"; logf = M/f"logs/{name}.log"
    if hf.exists() and hf.read_text().strip() == h and logf.exists() \
       and (rawfile is None or pathlib.Path(rawfile).exists()):
        return logf.read_text()
    env = dict(os.environ); env["OMP_NUM_THREADS"] = "1"
    try:
        r = subprocess.run([R.NG, "-b", str(M/f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=timeout, env=env)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "TIMEOUT"
    logf.write_text(out); hf.write_text(h + "\n")
    return out

def op_job(spec):
    name, corner, temp, cc, pc, mis, glob, seed = spec
    body = core_block(cc, pc, temp) + "CvrefA vrefA 0 47p\n"
    deck = (f"m111_{name}\n" + head(LIB[corner], temp, mis, glob, seed) + inc() +
            f"Vdd vdd 0 3.3\n{PHASES}{body}"
            f".control\nop\nprint v(vrefA) i(vdd) v(xbgA.st) v(xbgA.nb) v(xbgA.pg)\n.endc\n.end\n")
    out = run_deck(name, deck); vals = R.prints(out)
    v = vals.get("v(vrefa)"); repaired = False
    if v is None or not (1.18 < v < 1.27):
        csv = M/f"raw/{name}_dcs.csv"
        deck2 = (f"m111_{name}_dcs\n" + head(LIB[corner], temp, mis, glob, seed) + inc() +
                 f"Vdd vdd 0 3.3\n{PHASES}{body}"
                 f".control\ndc vdd 0 3.3 0.05\nwrdata {csv} v(vrefA) v(xbgA.st)\n.endc\n.end\n")
        run_deck(name + "_dcs", deck2, rawfile=csv)
        if csv.exists():
            a = np.loadtxt(csv); v = float(a[-1, 1]); repaired = True
    return name, dict(vref=v, repaired=repaired,
                      idd_uA=abs(vals["i(vdd)"])*1e6 if "i(vdd)" in vals and not repaired else None)

def parallel(jobs, fn, workers=4):
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(fn, jobs))

def sigma_ci(vals):
    from scipy import stats
    a = np.array([v for v in vals if v is not None], dtype=float); n = len(a)
    if n < 2: return dict(n=n, mean=float(a[0]) if n else None)
    s = float(np.std(a, ddof=1))
    return dict(n=n, mean=float(np.mean(a)), sigma=s,
                sigma_ci95=[float(s*math.sqrt((n-1)/stats.chi2.ppf(0.975, n-1))),
                            float(s*math.sqrt((n-1)/stats.chi2.ppf(0.025, n-1)))],
                min=float(a.min()), max=float(a.max()))

# gains from Mission110 anchor (chosen stack; curvature variant re-measured in anchor mode)
def load_gains():
    p = M/"results/anchor111.json"
    if p.exists(): return json.load(open(p))["gains"]
    return {"tt": dict(gc27_mV=-0.585, gc85_mV=-0.571, gp27_mV=-0.594, gp85_mV=-0.705),
            "ss": dict(gc27_mV=-0.583, gc85_mV=-0.571, gp27_mV=-0.595, gp85_mV=-0.707),
            "ff": dict(gc27_mV=-0.586, gc85_mV=-0.571, gp27_mV=-0.592, gp85_mV=-0.703)}

def solve_codes(v27, v85, corner, gains, cc0=128, pc0=32):
    g = gains[corner]
    A = np.array([[g["gc27_mV"]/1e3, g["gp27_mV"]/1e3],
                  [g["gc85_mV"]/1e3, g["gp85_mV"]/1e3]])
    dcc, dpc = np.linalg.solve(A, np.array([VREF_TGT-v27, VREF_TGT-v85]))
    ccr, pcr = cc0+dcc, pc0+dpc
    sat = not (0 <= ccr <= 255 and 0 <= pcr <= 63)
    return int(min(255, max(0, round(ccr)))), int(min(63, max(0, round(pcr)))), sat, float(ccr), float(pcr)

# ---------- curvature sweep (nominal, trim-shape) ----------
def curv():
    global VARIANT, BCURV
    gains = load_gains(); out = {}
    variants = [("base", "none", 0.0), ("bcurv", "none", 0.0)]
    for a in (0.10, 0.15, 0.20, 0.25, 0.30):
        variants.append((f"r2p{int(a*100)}", "r2pplus", a))
    for b in (0.10, 0.15, 0.20, 0.25, 0.30):
        variants.append((f"r1n{int(b*100)}", "r1npoly", b))
    for tag, kind, frac in variants:
        VARIANT = make_variant(f"bg111_{tag}", kind, frac)
        BCURV = (tag == "bcurv")
        # untrim nominal tt all temps + ss/ff -40/105
        jobs = [(f"curv111_{tag}_tt{t}", "tt", t, 128, 32, 0, 0, None) for t in TEMPS]
        jobs += [(f"curv111_{tag}_{c}{t}", c, t, 128, 32, 0, 0, None)
                 for c in ("ss", "ff") for t in (-40, 27, 85, 105)]
        r = parallel(jobs, op_job)
        # nominal two-temp trim per corner, then verify at codes
        rows = {}
        for c in ("tt", "ss", "ff"):
            v27 = r[f"curv111_{tag}_{c}27"]["vref"]; v85 = r[f"curv111_{tag}_{c}85"]["vref"]
            cc, pc, sat, _, _ = solve_codes(v27, v85, c, gains)
            jobs2 = [(f"curv111_{tag}_{c}{t}_trim", c, t, cc, pc, 0, 0, None) for t in TEMPS]
            r2 = parallel(jobs2, op_job)
            V = np.array([r2[f"curv111_{tag}_{c}{t}_trim"]["vref"] for t in TEMPS])
            err = (V - VREF_GATE)*1e3
            rows[c] = dict(cc=cc, pc=pc, sat=sat, err_mV={str(t): float(e) for t, e in zip(TEMPS, err)},
                           max_err_mV=float(np.max(np.abs(err))),
                           box_ppmK=float((V.max()-V.min())/VREF_GATE/145*1e6),
                           untrim={str(t): r[f"curv111_{tag}_{c}{t}"]["vref"] for t in TEMPS},
                           idd27_uA=r[f"curv111_{tag}_{c}27"]["idd_uA"])
        out[tag] = dict(kind=kind, frac=frac, rows=rows)
        print(tag, {c: (round(rows[c]["err_mV"]["-40"], 2), round(rows[c]["err_mV"]["105"], 2),
                        round(rows[c]["max_err_mV"], 2), round(rows[c]["box_ppmK"], 1))
                    for c in rows}, flush=True)
        json.dump(out, open(M/"results/curv111.json", "w"), indent=1)
    print("CURV111_DONE")


def curv2():
    """Curvature variants with standk/standw recentering to cc128/pc32 tt."""
    global VARIANT, BCURV, STANDK, STANDW
    gains = load_gains(); out = {}
    variants = [("r2p05","r2pplus",0.05),("r2p08","r2pplus",0.08),
                ("r2p10","r2pplus",0.10),("r2p12","r2pplus",0.12),
                ("r1n08","r1npoly",0.08),("r1n10","r1npoly",0.10),
                ("r1n12","r1npoly",0.12)]
    for tag, kind, frac in variants:
        VARIANT = make_variant(f"bg111_{tag}", kind, frac); BCURV=False
        STANDK, STANDW = 7.46, 10.22; hist=[]
        for it in range(4):
            jobs=[(f"curv2_{tag}_rc{it}_tt{t}","tt",t,128,32,0,0,None) for t in (27,85)]
            r=parallel(jobs,op_job)
            v27=r[f"curv2_{tag}_rc{it}_tt27"]["vref"]; v85=r[f"curv2_{tag}_rc{it}_tt85"]["vref"]
            cc,pc,sat,ccr,pcr=solve_codes(v27,v85,"tt",gains)
            hist.append(dict(it=it,standk=STANDK,standw=STANDW,v27=v27,v85=v85,cc=cc,pc=pc))
            print(tag,"rc",it,"standk",round(STANDK,3),"standw",round(STANDW,3),"cc",cc,"pc",pc,flush=True)
            if abs(cc-128)<=2 and abs(pc-32)<=2: break
            STANDK=max(0.5,STANDK-(pcr-32)/8.0)
            STANDW=max(2.0,STANDW-(ccr-128)*0.06)
        rows={}
        for c in ("tt","ss","ff"):
            jobs=[(f"curv2_{tag}_{c}{t}","tt" if False else c,t,128,32,0,0,None) for t in TEMPS]
            r=parallel(jobs,op_job)
            cc,pc,sat,_,_=solve_codes(r[f"curv2_{tag}_{c}27"]["vref"],r[f"curv2_{tag}_{c}85"]["vref"],c,gains)
            jobs2=[(f"curv2_{tag}_{c}{t}_trim",c,t,cc,pc,0,0,None) for t in TEMPS]
            r2=parallel(jobs2,op_job)
            V=np.array([r2[f"curv2_{tag}_{c}{t}_trim"]["vref"] for t in TEMPS]); err=(V-VREF_GATE)*1e3
            rows[c]=dict(cc=cc,pc=pc,sat=sat,err_mV={str(t):float(e) for t,e in zip(TEMPS,err)},
                max_err_mV=float(np.max(np.abs(err))),box_ppmK=float((V.max()-V.min())/VREF_GATE/145*1e6),
                untrim={str(t):r[f"curv2_{tag}_{c}{t}"]["vref"] for t in TEMPS},
                idd27_uA=r[f"curv2_{tag}_{c}27"]["idd_uA"])
        out[tag]=dict(kind=kind,frac=frac,standk=STANDK,standw=STANDW,hist=hist,rows=rows)
        print(tag,"FINAL standk",round(STANDK,3),"standw",round(STANDW,3),
              {c:(rows[c]["cc"],rows[c]["pc"],round(rows[c]["err_mV"]["-40"],2),
                  round(rows[c]["err_mV"]["105"],2),round(rows[c]["max_err_mV"],2),
                  round(rows[c]["box_ppmK"],1)) for c in rows},flush=True)
        json.dump(out,open(M/"results/curv2_111.json","w"),indent=1)
    print("CURV2_111_DONE")


def curv3():
    """Alpha + R2-scale recentering: s2=1/(1+a*T0), a=1465ppm*alpha.
    Auto-recentre standk/standw to tt cc115/pc24 (ss pc margin)."""
    global VARIANT, BCURV, STANDK, STANDW
    gains=load_gains(); out={}
    for alpha in (0.12,0.15,0.18,0.21,0.25):
        a=1465e-6*alpha; s2=1.0/(1+a*300.15)
        tag=f"r2s{int(alpha*100)}"
        VARIANT=make_variant(f"bg111_{tag}","r2pplus",alpha,scale=s2); BCURV=False
        STANDK,STANDW=7.46,10.22; hist=[]
        for it in range(5):
            jobs=[(f"curv3_{tag}_rc{it}_tt{t}","tt",t,128,32,0,0,None) for t in (27,85)]
            r=parallel(jobs,op_job)
            v27=r[f"curv3_{tag}_rc{it}_tt27"]["vref"]; v85=r[f"curv3_{tag}_rc{it}_tt85"]["vref"]
            cc,pc,sat,ccr,pcr=solve_codes(v27,v85,"tt",gains)
            hist.append(dict(it=it,standk=STANDK,standw=STANDW,v27=v27,v85=v85,cc=cc,pc=pc))
            print(tag,"s2",round(s2,4),"rc",it,"standk",round(STANDK,3),"standw",round(STANDW,3),"cc",cc,"pc",pc,flush=True)
            if abs(cc-115)<=3 and abs(pc-24)<=3: break
            STANDK=max(0.5,STANDK-(pcr-24)/8.0)
            STANDW=max(2.0,STANDW-(ccr-115)*0.06)
        rows={}
        for c in ("tt","ss","ff"):
            jobs=[(f"curv3_{tag}_{c}{t}",c,t,128,32,0,0,None) for t in TEMPS]
            r=parallel(jobs,op_job)
            cc,pc,sat,_,_=solve_codes(r[f"curv3_{tag}_{c}27"]["vref"],r[f"curv3_{tag}_{c}85"]["vref"],c,gains)
            jobs2=[(f"curv3_{tag}_{c}{t}_trim",c,t,cc,pc,0,0,None) for t in TEMPS]
            r2=parallel(jobs2,op_job)
            V=np.array([r2[f"curv3_{tag}_{c}{t}_trim"]["vref"] for t in TEMPS]); err=(V-VREF_GATE)*1e3
            rows[c]=dict(cc=cc,pc=pc,sat=sat,err_mV={str(t):float(e) for t,e in zip(TEMPS,err)},
                max_err_mV=float(np.max(np.abs(err))),box_ppmK=float((V.max()-V.min())/VREF_GATE/145*1e6),
                untrim={str(t):r[f"curv3_{tag}_{c}{t}"]["vref"] for t in TEMPS},
                idd27_uA=r[f"curv3_{tag}_{c}27"]["idd_uA"])
        out[tag]=dict(kind="r2pplus",frac=alpha,r2scale=s2,standk=STANDK,standw=STANDW,hist=hist,rows=rows)
        print(tag,"FINAL standk",round(STANDK,3),"standw",round(STANDW,3),
              {c:(rows[c]["cc"],rows[c]["pc"],{t:round(e,2) for t,e in rows[c]["err_mV"].items()},
                  round(rows[c]["box_ppmK"],1)) for c in rows},flush=True)
        json.dump(out,open(M/"results/curv3_111.json","w"),indent=1)
    print("CURV3_111_DONE")


def noise():
    """Static frozen-phase vref noise 0.1-500Hz fnoicor=1, tt27/ss105.
    Compare 110 s14m15 chosen 91.34/99.25uV, 109 chosen 84.84/93.89uV."""
    out={}
    for corner,temp in (("tt",27),("ss",105)):
        name=f"noise111_{corner}{temp}"
        body=core_block(128,32,temp)+"CvrefA vrefA 0 47p\n"
        deck=(f"m111_{name}\n"+head(LIB[corner],temp)+inc()+
              f"Vdd vdd 0 3.3 AC 1\n{PHASES}{body}"
              f".control\nop\nprint v(vrefA) i(vdd)\n"
              f"noise v(vrefA) Vdd dec 25 0.1 1meg\nsetplot noise1\n"
              f"wrdata {M}/raw/{name}.csv onoise_spectrum\n.endc\n.end\n")
        outd=run_deck(name,deck,timeout=1200,rawfile=M/f"raw/{name}.csv")
        vals=R.prints(outd); csv=M/f"raw/{name}.csv"
        out[name]=dict(corner=corner,temp=temp,variant=VARIANT,standk=STANDK,standw=STANDW,
            integ_0p1_500_uV=R.integ(csv,1,0.1,500) if csv.exists() else None,
            vref=vals.get("v(vrefa)"),idd_uA=abs(vals.get("i(vdd)",0))*1e6)
        print(name,out[name],flush=True)
    json.dump(out,open(M/"results/noise111.json","w"),indent=1)

# ---------- anchor gains for chosen variant ----------
def anchor():
    jobs = []
    for corner in ("tt", "ss", "ff"):
        for temp in TEMPS:
            jobs.append((f"anc111_nom_{corner}{temp}", corner, temp, 128, 32, 0, 0, None))
        jobs.append((f"anc111_gain_{corner}_gc27", corner, 27, 144, 32, 0, 0, None))
        jobs.append((f"anc111_gain_{corner}_gc85", corner, 85, 144, 32, 0, 0, None))
        jobs.append((f"anc111_gain_{corner}_gp27", corner, 27, 128, 48, 0, 0, None))
        jobs.append((f"anc111_gain_{corner}_gp85", corner, 85, 128, 48, 0, 0, None))
    r = parallel(jobs, op_job); gains = {}
    for corner in ("tt", "ss", "ff"):
        gains[corner] = dict(
            gc27_mV=(r[f"anc111_gain_{corner}_gc27"]["vref"]-r[f"anc111_nom_{corner}27"]["vref"])/16*1e3,
            gc85_mV=(r[f"anc111_gain_{corner}_gc85"]["vref"]-r[f"anc111_nom_{corner}85"]["vref"])/16*1e3,
            gp27_mV=(r[f"anc111_gain_{corner}_gp27"]["vref"]-r[f"anc111_nom_{corner}27"]["vref"])/16*1e3,
            gp85_mV=(r[f"anc111_gain_{corner}_gp85"]["vref"]-r[f"anc111_nom_{corner}85"]["vref"])/16*1e3)
        print(corner, "nom", {t: round(r[f"anc111_nom_{corner}{t}"]["vref"], 5) for t in TEMPS},
              "idd27", round(r[f"anc111_nom_{corner}27"]["idd_uA"], 1),
              "gains", {k: round(v, 3) for k, v in gains[corner].items()}, flush=True)
    json.dump(dict(op=r, gains=gains, variant=VARIANT), open(M/"results/anchor111.json", "w"), indent=1)
    return gains

# ---------- full trim MC ----------
SETS = [("glob_tt", "tt", 1, 1, range(501, 565)),
        ("mis_ss", "ss", 1, 0, range(601, 633)),
        ("mis_ff", "ff", 1, 0, range(701, 733))]
def trim_mc(gains):
    out = {}
    for sname, corner, mis, glob, seeds in SETS:
        seeds = list(seeds)
        jobs = [(f"trim111_{sname}_s{s}_untrim{t}", corner, t, 128, 32, mis, glob, s)
                for s in seeds for t in (27, 85)]
        r = parallel(jobs, op_job); st = {}
        for s in seeds:
            v = {t: r[f"trim111_{sname}_s{s}_untrim{t}"]["vref"] for t in (27, 85)}
            cc, pc, sat, ccr, pcr = solve_codes(v[27], v[85], corner, gains)
            st[s] = dict(seed=s, const=cc, ptat=pc, sat=sat, cc_raw=ccr, pc_raw=pcr,
                         untrim={str(t): v[t] for t in v}, n_meas=2, stage="solve",
                         repairs=sum(r[f"trim111_{sname}_s{s}_untrim{t}"]["repaired"] for t in (27, 85)))
        print(sname, "untrim done", flush=True)
        for it in (1, 2):
            todo = [s for s in seeds if st[s]["stage"] in ("solve", "newton")]
            if not todo: break
            jobs = [(f"trim111_{sname}_s{s}_trim{it}_{t}", corner, t, st[s]["const"],
                     st[s]["ptat"], mis, glob, s) for s in todo for t in (27, 85)]
            r = parallel(jobs, op_job)
            for s in todo:
                v = {t: r[f"trim111_{sname}_s{s}_trim{it}_{t}"]["vref"] for t in (27, 85)}
                st[s]["n_meas"] += 2
                st[s]["repairs"] += sum(r[f"trim111_{sname}_s{s}_trim{it}_{t}"]["repaired"] for t in (27, 85))
                st[s][f"trim{it}"] = {str(t): v[t] for t in v}
                st[s]["idd_trim27_uA"] = r[f"trim111_{sname}_s{s}_trim{it}_27"]["idd_uA"]
                e27, e85 = (v[27]-VREF_TGT)*1e3, (v[85]-VREF_TGT)*1e3
                if it == 1 and (abs(e27) > 0.35 or abs(e85) > 0.35) and not st[s]["sat"]:
                    cc, pc, sat, _, _ = solve_codes(v[27], v[85], corner, gains, st[s]["const"], st[s]["ptat"])
                    st[s]["const"], st[s]["ptat"] = cc, pc; st[s]["stage"] = "newton"
                else:
                    st[s]["stage"] = "verify"
            print(sname, f"trim{it} done", flush=True)
        jobs = [(f"trim111_{sname}_s{s}_ver{t}", corner, t, st[s]["const"], st[s]["ptat"],
                 mis, glob, s) for s in seeds for t in (-40, 105)]
        r = parallel(jobs, op_job)
        for s in seeds:
            last = "trim2" if "trim2" in st[s] else "trim1"
            v = {int(t): x for t, x in st[s][last].items()}
            for t in (-40, 105):
                v[t] = r[f"trim111_{sname}_s{s}_ver{t}"]["vref"]
                st[s]["repairs"] += r[f"trim111_{sname}_s{s}_ver{t}"]["repaired"]
            st[s]["n_meas"] += 2; st[s]["ver"] = {str(t): v[t] for t in TEMPS}
        def errs(s):
            V = np.array([st[s]["ver"][str(t)] for t in TEMPS])
            return (V-VREF_GATE)*1e3, float((V.max()-V.min())/VREF_GATE/145*1e6)
        bad = [s for s in seeds if np.max(np.abs(errs(s)[0])) > 1.0 and not st[s]["sat"]]
        print(sname, "const-search seeds", len(bad), bad, flush=True)
        if bad:
            def dcs(s):
                e, _ = errs(s)
                return (-3, -2, -1) if e[1]+e[2] < 0.8 else (1, 2, 3)
            jobs = [(f"trim111_{sname}_s{s}_srch{dc:+d}_{t}", corner, t,
                     min(255, max(0, st[s]["const"]+dc)), st[s]["ptat"], mis, glob, s)
                    for s in bad for dc in dcs(s) for t in (27, 85)]
            r = parallel(jobs, op_job)
            for s in bad:
                e, _ = errs(s)
                cands = [(0, abs(e[1]-0.4)+abs(e[2]-0.4))]
                for dc in dcs(s):
                    ee = {t: (r[f"trim111_{sname}_s{s}_srch{dc:+d}_{t}"]["vref"]-VREF_TGT)*1e3 for t in (27, 85)}
                    cands.append((dc, abs(ee[27])+abs(ee[85])))
                    st[s]["repairs"] += sum(r[f"trim111_{sname}_s{s}_srch{dc:+d}_{t}"]["repaired"] for t in (27, 85))
                dc_best = min(cands, key=lambda x: x[1])[0]
                st[s]["search_dc"] = dc_best; st[s]["n_meas"] += 6
                if dc_best != 0:
                    st[s]["const"] = min(255, max(0, st[s]["const"]+dc_best))
                    for t in (27, 85):
                        st[s]["ver"][str(t)] = r[f"trim111_{sname}_s{s}_srch{dc_best:+d}_{t}"]["vref"]
                    jobs2 = [(f"trim111_{sname}_s{s}_srchver{t}", corner, t, st[s]["const"],
                              st[s]["ptat"], mis, glob, s) for t in (-40, 105)]
                    r2 = parallel(jobs2, op_job)
                    for t in (-40, 105):
                        st[s]["ver"][str(t)] = r2[f"trim111_{sname}_s{s}_srchver{t}"]["vref"]
                        st[s]["repairs"] += r2[f"trim111_{sname}_s{s}_srchver{t}"]["repaired"]
                    st[s]["n_meas"] += 2
        rows = []
        for s in seeds:
            e, box = errs(s)
            rows.append(dict(seed=s, const=st[s]["const"], ptat=st[s]["ptat"], sat=st[s]["sat"],
                cc_raw=st[s]["cc_raw"], pc_raw=st[s]["pc_raw"], n_meas=st[s]["n_meas"],
                repairs=st[s]["repairs"], search_dc=st[s].get("search_dc"),
                untrim_err27_mV=(st[s]["untrim"]["27"]-VREF_GATE)*1e3,
                err_mV={str(t): float(x) for t, x in zip(TEMPS, e)},
                max_err_mV=float(np.max(np.abs(e))), box_ppmK=box,
                gate_pass=bool(np.max(np.abs(e)) <= GATE_ERR and box <= GATE_BOX),
                idd_trim27_uA=st[s].get("idd_trim27_uA")))
        from scipy import stats
        def tail(mu, sig, lo, hi):
            return float(stats.norm.cdf((lo-mu)/sig) + 1 - stats.norm.cdf((hi-mu)/sig))
        cc = sigma_ci([x["cc_raw"] for x in rows]); pc = sigma_ci([x["pc_raw"] for x in rows])
        summ = dict(n=len(rows), untrim27_mV=sigma_ci([x["untrim_err27_mV"] for x in rows]),
            cc_raw=cc, pc_raw=pc,
            gauss_tail_const=tail(cc["mean"], cc["sigma"], 0, 255),
            gauss_tail_ptat=tail(pc["mean"], pc["sigma"], 0, 63),
            n_sat=sum(x["sat"] for x in rows),
            gate_pass=f"{sum(x['gate_pass'] for x in rows)}/{len(rows)}",
            max_err_mV=sigma_ci([x["max_err_mV"] for x in rows]),
            box_ppmK=sigma_ci([x["box_ppmK"] for x in rows]),
            err_m40_mV=sigma_ci([x["err_mV"]["-40"] for x in rows]),
            err_27_mV=sigma_ci([x["err_mV"]["27"] for x in rows]),
            err_105_mV=sigma_ci([x["err_mV"]["105"] for x in rows]),
            const_range=[min(x["const"] for x in rows), max(x["const"] for x in rows)],
            ptat_range=[min(x["ptat"] for x in rows), max(x["ptat"] for x in rows)],
            total_repairs=sum(x["repairs"] for x in rows),
            idd_trim27_uA=sigma_ci([x["idd_trim27_uA"] for x in rows if x["idd_trim27_uA"]]))
        print(sname, json.dumps(summ), flush=True)
        out[sname] = dict(rows=rows, summary=summ)
        json.dump(out, open(M/"results/trim_mc111.json", "w"), indent=1)
    print("TRIM_MC111_DONE")
    return out

def ffchk():
    """ff105 collapse check, all 32 ff seeds at nominal codes (110 method)."""
    jobs = [(f"ff111_s{s}", "ff", 105, 128, 32, 1, 0, s) for s in range(701, 733)]
    r = parallel(jobs, op_job)
    vals = {s: r[f"ff111_s{s}"]["vref"] for s in range(701, 733)}
    coll = [s for s, v in vals.items() if v is None or v < 1.18]
    print("ff105 vref range", min(vals.values()), max(vals.values()), "collapse", coll, flush=True)
    json.dump(dict(vals={str(k): v for k, v in vals.items()}, collapse=coll, variant=VARIANT),
              open(M/"results/ff105_111.json", "w"), indent=1)

if __name__ == "__main__":
    R.buf104_src()
    mode = sys.argv[1] if len(sys.argv) > 1 else "curv"
    # chosen variant via env BG111_VARIANT=tag:kind:frac
    env = os.environ.get("BG111_VARIANT")
    if env:
        parts = env.split(":"); tag, kind, frac = parts[:3]
        VARIANT = make_variant(f"bg111_{tag}", kind, float(frac))
        if len(parts) > 4: STANDK, STANDW = float(parts[3]), float(parts[4])
        if len(parts) > 5:
            VARIANT = make_variant(f"bg111_{tag}", kind, float(frac), scale=float(parts[5]))
    if mode == "curv": curv()
    elif mode == "curv2": curv2()
    elif mode == "curv3": curv3()
    elif mode == "anchor": anchor()
    elif mode == "trim": trim_mc(load_gains())
    elif mode == "ffchk": ffchk()
    elif mode == "noise": noise()
    print("MISSION111_DONE", mode, VARIANT)
