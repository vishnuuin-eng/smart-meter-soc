#!/usr/bin/env python3
"""Mission091-B common. bg091 (startup redesign) + bg091_dac
(const recentre -10mV) + bg090 PTAT DAC + Bcurv behavioral.
Baseline option: bg061_donly + bg068_dac (Mission090 config)."""
import subprocess, re, json, math, pathlib, concurrent.futures
M = pathlib.Path(__file__).resolve().parent.parent
REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
LIB = {"tt": "typical", "ss": "ss", "ff": "ff"}
T0 = 300.15; C_RATIO = 0.059648330550785854
TEMPS_MC = [-40, 27, 85, 105]
GATE_ERR_MV = 1.824; GATE_BOX = 25.0

def hdr(lib, temp, mismatch=0, glob=0, seed=None):
    s = (f"m091\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mismatch}\n"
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
BGINC = (f".include {REC}/mission061_bg/src/bgcompact.spice\n"
         f".include {REC}/mission061_bg/src/bg061.spice\n"
         f".include {REC}/mission068_bg/src/bg068_dac.spice\n"
         f".include {REC}/mission090_bg_por/src/bg090_ptat_dac.spice\n"
         f".include {M}/src/bg091.spice\n"
         f".include {M}/src/bg091_chop.spice\n"
         f".include {M}/src/bg091_dac.spice\n"
         f".include {M}/src/por091.spice\n")

def h_shape(temp):
    T = temp + 273.15; return math.log(T / T0) - 1 + T0 / T

def dac_lines(code, prefix, nbits, vdd=3.3):
    pins = " ".join(f"{prefix}{i} {prefix}b{i}" for i in range(nbits))
    vs = ""
    for i in range(nbits):
        b = (code >> i) & 1
        vs += f"V{prefix}{i} {prefix}{i} 0 {vdd*b}\nV{prefix}b{i} {prefix}b{i} 0 {vdd*(1-b)}\n"
    return pins, vs

def deck_op(corner, temp, const_code=128, ptat_code=32, mismatch=0, glob=0,
            seed=None, vdd=3.3, core="bg091", dac="bg091_dac"):
    cpins, cvs = dac_lines(const_code, "s", 8, vdd)
    tpins, tvs = dac_lines(ptat_code, "t", 6, vdd)
    gen = f"Bcurv vdd vref I={{-{C_RATIO:.8g}*{h_shape(temp):.8g}*i(vsibp)}}\n"
    corearg = " r2len=578u" if core == "bg061_donly" else ""
    return (hdr(LIB[corner], temp, mismatch, glob, seed) + BGINC +
            f"Vdd vdd 0 {vdd}\nXbg vdd 0 vref ibp ibn icp1 icn2 {core}{corearg}\n{LOADS}"
            f"Xdac vdd 0 vref {cpins} {dac}\n{cvs}"
            f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat\n{tvs}{gen}"
            f".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 "
            f"v(xdac.vr)=1.216 v(xdac.gp)=2.4 v(xdac.na)=0.67 v(xdac.nb)=0.67 v(xdac.gn)=0.67 "
            f"v(xdac.gnb)=0.67 v(xdac.nbc)=1.53 v(xdac.gpc)=1.70 v(xdac.tail)=0.35 v(xdac.dl)=2.5 "
            f"v(xptat.na)=0.67 v(xptat.nb)=0.67 v(xptat.gn)=0.67 v(xptat.gnb)=0.67 v(xptat.nbc)=1.53\n"
            f".control\nop\nprint v(vref) i(vdd) i(vsibp) v(xbg.pg) v(xbg.vbc) v(xbg.nb) "
            f"v(xbg.nt1) v(xbg.nt2) v(xbg.st)\n.endc\n.end\n")

KEYS = ("v(vref)", "i(vdd)", "i(vsibp)", "v(xbg.pg)", "v(xbg.vbc)",
        "v(xbg.nb)", "v(xbg.nt1)", "v(xbg.nt2)", "v(xbg.st)")

def run_one(job):
    name, deck = job
    (M / f"decks/{name}.spice").write_text(deck)
    logf = M / f"logs/{name}.log"
    if logf.exists() and "v(vref) =" in logf.read_text():
        out = logf.read_text()
    else:
        try:
            r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                               capture_output=True, text=True, timeout=600)
            out = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            out = "TIMEOUT"
        logf.write_text(out)
    d = {}
    for k in KEYS:
        mm = re.search(re.escape(k) + r'\s*=\s*([-+.0-9eE]+)', out)
        d[k] = float(mm.group(1)) if mm else None
    d["converged"] = d["v(vref)"] is not None
    return name, d

def run_jobs(jobs, workers=3):
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(run_one, jobs))
