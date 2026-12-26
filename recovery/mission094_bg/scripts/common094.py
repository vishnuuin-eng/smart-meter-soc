#!/usr/bin/env python3
"""Mission094 BG common. Adopted candidate bg092_cand (verbatim copy of
mission092_headroom_startup/src/bg092_cand.spice, md5 checked in REPORT)
+ bg091_dac (standw param: 4.5u=W9, 4.25u=W8.5) + bg090 PTAT32 + Bcurv [B].
GF180 3.3V, schematic only, layout gated, no push, production HOLD, <=105C.
POR42 NOT executed."""
import subprocess, re, json, math, pathlib, concurrent.futures, hashlib, os
M = pathlib.Path(__file__).resolve().parent.parent
REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
LIB = {"tt": "typical", "ss": "ss", "ff": "ff"}
T0 = 300.15; C_RATIO = 0.059648330550785854
TEMPS_MC = [-40, 27, 85, 105]
GATE_ERR_MV = 1.824; GATE_BOX = 25.0

def hdr(lib, temp, mismatch=0, glob=0, seed=None):
    s = (f"m094\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mismatch}\n"
         f".param sw_stat_global={glob}\n.param fnoicor=0\n"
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
BGINC = (f".include {M}/src/bg090_ptat_dac.spice\n"
         f".include {M}/src/bg092_cand.spice\n"
         f".include {M}/src/bg091_dac.spice\n")
NODESET = (".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 "
           "v(xdac.vr)=1.216 v(xdac.gp)=2.4 v(xdac.na)=0.67 v(xdac.nb)=0.67 v(xdac.gn)=0.67 "
           "v(xdac.gnb)=0.67 v(xdac.nbc)=1.53 v(xdac.gpc)=1.70 v(xdac.tail)=0.35 v(xdac.dl)=2.5 "
           "v(xptat.na)=0.67 v(xptat.nb)=0.67 v(xptat.gn)=0.67 v(xptat.gnb)=0.67 v(xptat.nbc)=1.53\n")

def h_shape(temp):
    T = temp + 273.15; return math.log(T / T0) - 1 + T0 / T

def dac_lines(code, prefix, nbits, vdd=3.3):
    pins = " ".join(f"{prefix}{i} {prefix}b{i}" for i in range(nbits))
    vs = ""
    for i in range(nbits):
        b = (code >> i) & 1
        vs += f"V{prefix}{i} {prefix}{i} 0 {vdd*b}\nV{prefix}b{i} {prefix}b{i} 0 {vdd*(1-b)}\n"
    return pins, vs

def body(temp, const_code=128, ptat_code=32, standw="4.5u", vdd_src="3.3",
         loads=None, core="bg092_cand", core_params="", extra="",
         dac_sub="bg091_dac", dac_params=None, dac_bits=8, dac_on=True, ptat_on=True, ptat_params=""):
    cpins, cvs = dac_lines(const_code, "s", dac_bits); tpins, tvs = dac_lines(ptat_code, "t", 6)
    gen = "Bcurv vdd vref I={-%.8g*%.8g*i(vsibp)}\n" % (C_RATIO, h_shape(temp))
    dp = dac_params if dac_params is not None else f"standw={standw}"
    dac = f"Xdac vdd 0 vref {cpins} {dac_sub} {dp}\n{cvs}" if dac_on else ""
    ptat = f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat {ptat_params}\n{tvs}" if ptat_on else ""
    return (f"Vdd vdd 0 {vdd_src}\nXbg vdd 0 vref ibp ibn icp1 icn2 {core}{core_params}\n{loads or LOADS}"
            f"{dac}{ptat}{gen}{extra}")

def run_deck(name, deck, timeout=900, rawfile=None):
    """Write deck, run ngspice unless identical deck already produced log
    (and rawfile if given). Cache key = sha256 of deck text."""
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
    """mean, sample sigma, chi2 95% CI for sigma, min, max, n."""
    import numpy as np
    from scipy import stats
    a = np.array(vals, dtype=float); n = len(a)
    if n < 2: return dict(n=n, mean=float(a[0]) if n else None)
    s = float(np.std(a, ddof=1))
    lo = s * math.sqrt((n - 1) / stats.chi2.ppf(0.975, n - 1))
    hi = s * math.sqrt((n - 1) / stats.chi2.ppf(0.025, n - 1))
    return dict(n=n, mean=float(np.mean(a)), sigma=s, sigma_ci95=[float(lo), float(hi)],
                min=float(a.min()), max=float(a.max()),
                sem=float(s / math.sqrt(n)))
