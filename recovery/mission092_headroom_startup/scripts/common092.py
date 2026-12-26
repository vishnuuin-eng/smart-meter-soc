#!/usr/bin/env python3
"""Mission092-A common: bg092 (=bg091 defaults, extra params) +
bg091_dac const128 + bg090 ptat32 + Bcurv [B], same loads as 091."""
import subprocess, re, json, math, pathlib, concurrent.futures
M = pathlib.Path(__file__).resolve().parent.parent
REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
LIB = {"tt": "typical", "ss": "ss", "ff": "ff"}
T0 = 300.15; C_RATIO = 0.059648330550785854

def hdr(lib, temp):
    return (f"m092\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch=0\n"
            f".param sw_stat_global=0\n.param fnoicor=0\n"
            f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice bjt_{lib}\n"
            f".lib {PDK}/sm141064.ngspice res_{lib}\n.lib {PDK}/sm141064.ngspice mimcap_{lib}\n"
            f".options temp={temp} itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n")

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
BGINC = (f".include {REC}/mission090_bg_por/src/bg090_ptat_dac.spice\n"
         f".include {M}/src/bg092.spice\n"
         f".include {M}/src/bg091_dac.spice\n")

def h_shape(temp):
    T = temp + 273.15; return math.log(T / T0) - 1 + T0 / T

def dac_lines(code, prefix, nbits, vdd=3.3):
    pins = " ".join(f"{prefix}{i} {prefix}b{i}" for i in range(nbits))
    vs = ""
    for i in range(nbits):
        b = (code >> i) & 1
        vs += f"V{prefix}{i} {prefix}{i} 0 {vdd*b}\nV{prefix}b{i} {prefix}b{i} 0 {vdd*(1-b)}\n"
    return pins, vs

def body(temp, params="", vdd_src="3.3", loads=None):
    cpins, cvs = dac_lines(128, "s", 8); tpins, tvs = dac_lines(32, "t", 6)
    gen = "Bcurv vdd vref I={-%.8g*%.8g*i(vsibp)}" % (C_RATIO, h_shape(temp)) + chr(10)
    return (f"Vdd vdd 0 {vdd_src}\nXbg vdd 0 vref ibp ibn icp1 icn2 bg092 {params}\n{loads or LOADS}"
            f"Xdac vdd 0 vref {cpins} bg091_dac\n{cvs}"
            f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat\n{tvs}{gen}")

NODESET = (".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36 "
           "v(xdac.vr)=1.216 v(xdac.gp)=2.4 v(xdac.na)=0.67 v(xdac.nb)=0.67 v(xdac.gn)=0.67 "
           "v(xdac.gnb)=0.67 v(xdac.nbc)=1.53 v(xdac.gpc)=1.70 v(xdac.tail)=0.35 v(xdac.dl)=2.5 "
           "v(xptat.na)=0.67 v(xptat.nb)=0.67 v(xptat.gn)=0.67 v(xptat.gnb)=0.67 v(xptat.nbc)=1.53\n")

def run_deck(name, deck, timeout=900):
    (M / f"decks/{name}.spice").write_text(deck)
    try:
        r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                           capture_output=True, text=True, timeout=timeout)
        out = r.stdout + r.stderr
    except subprocess.TimeoutExpired:
        out = "TIMEOUT"
    (M / f"logs/{name}.log").write_text(out)
    return out

def parallel(jobs, fn, workers=4):
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(fn, jobs))
