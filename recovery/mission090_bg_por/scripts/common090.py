#!/usr/bin/env python3
"""Mission090-B common deck generation. GF180 ngspice-42.
BG core bg061_donly r2len=578 + bg068 const DAC + bg090 PTAT DAC
(transistor) + 067 ratio-metric curvature Bcurv (behavioral, retained).
pg/vbc tapped hierarchically from xbg (candidate schematic; production
integration must export pg/vbc ports from BG core - noted in REPORT)."""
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
    s = (f"m090\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mismatch}\n"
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
         f".include {M}/src/bg090_ptat_dac.spice\n")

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
            seed=None, vdd=3.3, r2len=578, uw=None):
    cpins, cvs = dac_lines(const_code, "s", 8, vdd)
    tpins, tvs = dac_lines(ptat_code, "t", 6, vdd)
    gen = f"Bcurv vdd vref I={{-{C_RATIO:.8g}*{h_shape(temp):.8g}*i(vsibp)}}\n"
    uwarg = f" uw={uw}u" if uw else ""
    return (hdr(LIB[corner], temp, mismatch, glob, seed) + BGINC +
            f"Vdd vdd 0 {vdd}\nXbg vdd 0 vref ibp ibn icp1 icn2 bg061_donly r2len={r2len}u\n{LOADS}"
            f"Xdac vdd 0 vref {cpins} bg068_dac\n{cvs}"
            f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat{uwarg}\n{tvs}{gen}"
            f".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 "
            f"v(xdac.vr)=1.216 v(xdac.gp)=2.4 v(xdac.na)=0.67 v(xdac.nb)=0.67 v(xdac.gn)=0.67 "
            f"v(xdac.gnb)=0.67 v(xdac.nbc)=1.53 v(xdac.gpc)=1.70 v(xdac.tail)=0.35 v(xdac.dl)=2.5 "
            f"v(xptat.na)=0.67 v(xptat.nb)=0.67 v(xptat.gn)=0.67 v(xptat.gnb)=0.67 v(xptat.nbc)=1.53\n"
            f".control\nop\nprint v(vref) i(vdd) i(vsibp) v(xbg.pg) v(xbg.vbc) v(xbg.nb) "
            f"v(xptat.na) v(xptat.gn) v(xptat.nbc)\n.endc\n.end\n")

def run_one(job):
    name, deck = job
    (M / f"decks/{name}.spice").write_text(deck)
    logf = M / f"logs/{name}.log"
    if logf.exists() and "v(vref) =" in logf.read_text():
        out = logf.read_text()  # cache: completed deck, do not rerun
        d = {}
        for k in ("v(vref)", "i(vdd)", "i(vsibp)", "v(xbg.pg)", "v(xbg.vbc)",
                  "v(xbg.nb)", "v(xptat.na)", "v(xptat.gn)", "v(xptat.nbc)"):
            mm = re.search(re.escape(k) + r'\s*=\s*([-+.0-9eE]+)', out)
            d[k] = float(mm.group(1)) if mm else None
        d["converged"] = d["v(vref)"] is not None
        return name, d
    try:
        r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=600)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "TIMEOUT"
    (M / f"logs/{name}.log").write_text(out)
    d = {}
    for k in ("v(vref)", "i(vdd)", "i(vsibp)", "v(xbg.pg)", "v(xbg.vbc)",
              "v(xbg.nb)", "v(xptat.na)", "v(xptat.gn)", "v(xptat.nbc)"):
        mm = re.search(re.escape(k) + r'\s*=\s*([-+.0-9eE]+)', out)
        d[k] = float(mm.group(1)) if mm else None
    d["converged"] = d["v(vref)"] is not None
    return name, d

def run_jobs(jobs, workers=6):
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(run_one, jobs))
