#!/usr/bin/env python3
"""Mission099 BG common. Candidate stack: bg092_cand (verbatim,
md5 1805120bcc52c6aff24a9054a9d6194e) + bg094_dac_wide standw=10.5u
outw=6u rzlen=33u cgplen=160u (wide x2 trim + lead comp, Mission094)
+ bg090_ptat standk=3.7 (094 recentre recommendation; standk=4.8 is
the 094-simulated fallback, anchor-reproduced here) + Bcurv [B].
GF180 3.3V schematic only, layout gated, NO push, production HOLD,
temp gates <=105C (125 margin only, not run), POR42 NOT executed.
Gates (091-094, provisional internal, not regulatory): trim
max|err|<=1.824mV vs 1.216V and box<=25ppm/K over -40/27/85/105C;
raw nb overshoot <=50mV."""
import subprocess, re, json, math, pathlib, concurrent.futures, hashlib, os
M = pathlib.Path(__file__).resolve().parent.parent
REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
LIB = {"tt": "typical", "ss": "ss", "ff": "ff"}
T0 = 300.15; C_RATIO = 0.059648330550785854
TEMPS_MC = [-40, 27, 85, 105]
GATE_ERR_MV = 1.824; GATE_BOX = 25.0; VREF_TGT = 1.216

def hdr(lib, temp, mismatch=0, glob=0, seed=None, fnoicor=0):
    s = (f"m099\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mismatch}\n"
         f".param sw_stat_global={glob}\n.param fnoicor={fnoicor}\n"
         f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice bjt_{lib}\n"
         f".lib {PDK}/sm141064.ngspice res_{lib}\n.lib {PDK}/sm141064.ngspice mimcap_{lib}\n"
         f".options temp={temp} itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n")
    if seed is not None: s += f".options seed={seed}\n"
    return s

LOADS = """Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 100meg
Cvref vref 0 47p
"""
TRAN_LOADS = """Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xbl1 ibn ibn ybl 0 nfet_03v3 w=1u l=1u m=1 par=1
Xbl2 ybl ybl 0 0 nfet_03v3 w=1u l=2u m=1 par=1
Rref vref 0 100meg
Cvref vref 0 47p
"""
INC = (f".include {M}/src/bg090_ptat_dac.spice\n"
       f".include {M}/src/bg092_cand.spice\n"
       f".include {M}/src/bg099_hys.spice\n"
       f".include {M}/src/bg099_chop.spice\n"
       f".include {M}/src/bg094_dac_wide.spice\n"
       f".include {M}/src/por091.spice\n")
NODESET = (".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 "
           "v(xdac.vr)=1.216 v(xdac.gp)=2.4 v(xdac.na)=0.67 v(xdac.nb)=0.67 v(xdac.gn)=0.67 "
           "v(xdac.gnb)=0.67 v(xdac.nbc)=1.53 v(xdac.gpc)=1.70 v(xdac.tail)=0.35 v(xdac.dl)=2.5 "
           "v(xptat.na)=0.67 v(xptat.nb)=0.67 v(xptat.gn)=0.67 v(xptat.gnb)=0.67 v(xptat.nbc)=1.53\n")
DAC_PARAMS = "standw=10.5u outw=6u rzlen=33u cgplen=160u"
PTAT_PARAMS = "standk=3.7"

def h_shape(temp):
    T = temp + 273.15; return math.log(T / T0) - 1 + T0 / T

def dac_lines(code, prefix, nbits, vdd=3.3):
    pins = " ".join(f"{prefix}{i} {prefix}b{i}" for i in range(nbits))
    vs = ""
    for i in range(nbits):
        b = (code >> i) & 1
        vs += f"V{prefix}{i} {prefix}{i} 0 {vdd*b}\nV{prefix}b{i} {prefix}b{i} 0 {vdd*(1-b)}\n"
    return pins, vs

def body(temp, const_code=128, ptat_code=32, vdd_src="3.3", loads=None,
         core="bg092_cand", core_params="", core_extra_pins="", extra="",
         dac_params=DAC_PARAMS, ptat_params=PTAT_PARAMS, cvref=None):
    cpins, cvs = dac_lines(const_code, "s", 8); tpins, tvs = dac_lines(ptat_code, "t", 6)
    gen = "Bcurv vdd vref I={-%.8g*%.8g*i(vsibp)}\n" % (C_RATIO, h_shape(temp))
    ld = loads or LOADS
    if cvref is not None:
        ld = ld.replace("Cvref vref 0 47p", f"Cvref vref 0 {cvref}")
    return (f"Vdd vdd 0 {vdd_src}\nXbg vdd 0 vref ibp ibn icp1 icn2{core_extra_pins} {core}{core_params}\n{ld}"
            f"Xdac vdd 0 vref {cpins} bg094_dac_wide {dac_params}\n{cvs}"
            f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat {ptat_params}\n{tvs}{gen}{extra}")

def run_deck(name, deck, timeout=900, rawfile=None):
    (M / "decks").mkdir(exist_ok=True); (M / "logs").mkdir(exist_ok=True)
    (M / f"decks/{name}.spice").write_text(deck)
    h = hashlib.sha256(deck.encode()).hexdigest()
    hf = M / f"logs/{name}.deckhash"; logf = M / f"logs/{name}.log"
    if hf.exists() and hf.read_text().strip() == h and logf.exists() \
       and (rawfile is None or pathlib.Path(rawfile).exists()):
        return logf.read_text()
    env = dict(os.environ); env["OMP_NUM_THREADS"] = "1"
    try:
        r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=timeout, env=env)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "TIMEOUT"
    logf.write_text(out); hf.write_text(h + "\n")
    return out

def parallel(jobs, fn, workers=4):
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(fn, jobs))

def sigma_ci(vals):
    import numpy as np
    from scipy import stats
    a = np.array([v for v in vals if v is not None], dtype=float); n = len(a)
    if n < 2: return dict(n=n, mean=float(a[0]) if n else None)
    s = float(np.std(a, ddof=1))
    lo = s * math.sqrt((n - 1) / stats.chi2.ppf(0.975, n - 1))
    hi = s * math.sqrt((n - 1) / stats.chi2.ppf(0.025, n - 1))
    return dict(n=n, mean=float(np.mean(a)), sigma=s, sigma_ci95=[float(lo), float(hi)],
                min=float(a.min()), max=float(a.max()),
                sem=float(s / math.sqrt(n)),
                mean_pm_3sigma=[float(np.mean(a) - 3 * s), float(np.mean(a) + 3 * s)])

def parse_prints(out):
    vals = {}
    for k, v in re.findall(r'([@\w.()\[\]]+)\s*=\s*([-+.0-9eE]+)', out):
        vals[k] = float(v)
    return vals
