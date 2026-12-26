#!/usr/bin/env python3
"""Mission092-C chopped BGR MC. GF180 3.3V schematic only, no push.
Base: mission091 bg091_chop chopw=5u 100kHz + bg091_dac128 + ptat32
+ Bcurv, 47pF load (identical deck family to run091_chop_mc.py).

Paired same-seed design (identical instance list => identical agauss
draws; only clock waveform / ideal R/C / chopw value changes):
 A) OP static phase A (clk=3.3,clkb=0) vs phase B (clk=0,clkb=3.3),
    mismatch-only tt27 seeds101-132 (n=32), ss105 seeds101-116 (n=16).
    mean(A,B)=outside-chopper offset (mirrors/resistors/PNP/DAC/PTAT),
    half-diff(A-B)=servo-amp offset referred to vref (chopping removes
    it in the average, turns it into ripple). No model hack needed:
    sw_stat_mismatch is a single global switch in the PDK, so selective
    per-group mismatch-off is not available; phase decomposition is.
 B) Tran 200us chop ON vs OFF (static A) tt27 seeds101-116 (n=16),
    avg/ripple 150-200us. OFF tran must match OP-A (sanity).
 C) Ripple variants, tran, nominal + seeds102/103/104 (091 high-ripple):
    chopw=1u, chopw=2u, nonoverlap 20ns, load 100p, load 220p,
    RC filter 10k+470p and 10k+1n on a separate filtered node
    (DAC still senses core vref; filtered node high-Z + cap only),
    half-dummy switches (bg092_chop_dum; extra instances shift agauss
    draws => nominal is the clean comparison, seeds indicative only).
 D) wrdata seed102 base waveform -> behavioural 1-period moving-average
    (SC notch equivalent) ripple in analysis script.
Mismatch-only (sw_stat_global=0), fnoicor=0: flicker NOT measured.
"""
import sys, json, pathlib, subprocess, concurrent.futures, re, math, time
M = pathlib.Path(__file__).resolve().parent.parent
REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
LIB = {"tt": "typical", "ss": "ss", "ff": "ff"}
T0 = 300.15; C_RATIO = 0.059648330550785854

def hdr(lib, temp, mismatch=0, seed=None):
    s = (f"m092\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mismatch}\n"
         f".param sw_stat_global=0\n.param fnoicor=0\n"
         f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice bjt_{lib}\n"
         f".lib {PDK}/sm141064.ngspice res_{lib}\n.lib {PDK}/sm141064.ngspice mimcap_{lib}\n"
         f".options temp={temp} itl1=500 reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n")
    if seed is not None: s += f".options seed={seed}\n"
    return s

BGINC = (f".include {REC}/mission061_bg/src/bgcompact.spice\n"
         f".include {REC}/mission061_bg/src/bg061.spice\n"
         f".include {REC}/mission068_bg/src/bg068_dac.spice\n"
         f".include {REC}/mission090_bg_por/src/bg090_ptat_dac.spice\n"
         f".include {REC}/mission091_bg_por/src/bg091.spice\n"
         f".include {REC}/mission091_bg_por/src/bg091_chop.spice\n"
         f".include {REC}/mission091_bg_por/src/bg091_dac.spice\n"
         f".include {REC}/mission091_bg_por/src/por091.spice\n"
         f".include {M}/src/bg092_chop_dum.spice\n")

LOADS = """Vsibp ibp ibpx 0
Vsicp icp1 icp1x 0
Vsibn ibnx ibn 0
Vsicn icn2x icn2 0
Xldp1 ibpx ibpx vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldp2 icp1x icp1x vdd vdd pfet_03v3 w=10u l=2u m=1 par=1
Xldn1 ibnx ibnx 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Xldn2 icn2x icn2x 0 0 nfet_03v3 w=10u l=2u m=1 par=1
Rref vref 0 100meg
"""

def h_shape(temp):
    T = temp + 273.15; return math.log(T / T0) - 1 + T0 / T

def dac_lines(code, prefix, nbits, vdd=3.3):
    pins = " ".join(f"{prefix}{i} {prefix}b{i}" for i in range(nbits))
    vs = ""
    for i in range(nbits):
        b = (code >> i) & 1
        vs += f"V{prefix}{i} {prefix}{i} 0 {vdd*b}\nV{prefix}b{i} {prefix}b{i} 0 {vdd*(1-b)}\n"
    return pins, vs

def deck(corner="tt", temp=27, mismatch=0, seed=None, mode="tran_on",
         chopw="5u", cload="47p", rc=None, dummy=False, wrdata=False):
    """mode: opA opB tran_on tran_off tran_nonov"""
    cpins, cvs = dac_lines(128, "s", 8); tpins, tvs = dac_lines(32, "t", 6)
    gen = f"Bcurv vdd vref I={{-{C_RATIO:.8g}*{h_shape(temp):.8g}*i(vsibp)}}\n"
    if mode == "opA": clk = "Vclk clk 0 3.3\nVclkb clkb 0 0\n"
    elif mode == "opB": clk = "Vclk clk 0 0\nVclkb clkb 0 3.3\n"
    elif mode == "tran_off": clk = "Vclk clk 0 3.3\nVclkb clkb 0 0\n"
    elif mode == "tran_nonov":
        # 100kHz, 20ns dead time both edges: clk high 5.02-9.98u of 10u
        clk = ("Vclk clk 0 PULSE(0 3.3 5.02u 2n 2n 4.96u 10u)\n"
               "Vclkb clkb 0 PULSE(3.3 0 5u 2n 2n 4.96u 10u)\n")
    else:
        clk = ("Vclk clk 0 PULSE(0 3.3 5u 2n 2n 5u 10u)\n"
               "Vclkb clkb 0 PULSE(3.3 0 5u 2n 2n 5u 10u)\n")
    core = "bg092_chop_dum" if dummy else "bg091_chop"
    extra = f" dummyw={float(chopw[:-1])/2}u" if dummy else ""
    filt = ""
    if rc:
        r, c = rc
        filt = f"Rfilt vref vreff {r}\nCfilt vreff 0 {c}\nRreff vreff 0 100meg\n"
    s = (hdr(LIB[corner], temp, mismatch, seed) + BGINC +
         "Vdd vdd 0 3.3\n" + clk +
         f"Xbg vdd 0 vref ibp ibn icp1 icn2 clk clkb {core} chopw={chopw}{extra}\n"
         f"{LOADS}Cvref vref 0 {cload}\n{filt}"
         f"Xdac vdd 0 vref {cpins} bg091_dac\n{cvs}"
         f"Xptat vdd 0 vref xbg.pg xbg.vbc {tpins} bg090_ptat\n{tvs}{gen}"
         ".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36\n")
    if mode.startswith("op"):
        s += (".control\nop\nprint v(vref) i(vdd) v(xbg.nt1) v(xbg.nt2) v(xbg.pg)\n.endc\n.end\n")
    else:
        s += (".tran 0.1u 200u 0 0.1u\n"
              ".meas tran vref_avg avg v(vref) from=150u to=200u\n"
              ".meas tran vref_max max v(vref) from=150u to=200u\n"
              ".meas tran vref_min min v(vref) from=150u to=200u\n"
              ".meas tran idd_avg avg i(vdd) from=150u to=200u\n")
        if rc:
            s += (".meas tran vreff_avg avg v(vreff) from=150u to=200u\n"
                  ".meas tran vreff_max max v(vreff) from=150u to=200u\n"
                  ".meas tran vreff_min min v(vreff) from=150u to=200u\n")
        if wrdata:
            s += (f".control\nrun\nwrdata {M}/raw/wave_s102_base.csv v(vref)\n.endc\n")
        s += ".end\n"
    return s

def run_one(job):
    name, d = job
    (M / f"decks/{name}.spice").write_text(d)
    logf = M / f"logs/{name}.log"
    if logf.exists() and ("vref_avg" in logf.read_text() or "v(vref) =" in logf.read_text()):
        out = logf.read_text(); cached = True
    else:
        t0 = time.time()
        try:
            r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                               capture_output=True, text=True, timeout=1200)
            out = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            out = "TIMEOUT"
        logf.write_text(out); cached = False
        print(f"{name} {time.time()-t0:.1f}s", flush=True)
    res = {"cached": cached}
    for k in ("vref_avg", "vref_max", "vref_min", "idd_avg",
              "vreff_avg", "vreff_max", "vreff_min"):
        mm = re.search(k + r"\s*=\s*([-+.0-9eE]+)", out)
        if mm: res[k] = float(mm.group(1))
    for k in ("v(vref)", "i(vdd)", "v(xbg.nt1)", "v(xbg.nt2)", "v(xbg.pg)"):
        mm = re.search(re.escape(k) + r"\s*=\s*([-+.0-9eE]+)", out)
        if mm: res[k] = float(mm.group(1))
    if "vref_max" in res: res["ripple_pp_mV"] = (res["vref_max"] - res["vref_min"]) * 1e3
    if "vreff_max" in res: res["ripple_filt_pp_mV"] = (res["vreff_max"] - res["vreff_min"]) * 1e3
    return name, res

def run_jobs(jobs, workers=3):
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(ex.map(run_one, jobs))

if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"
    out = {}
    if stage in ("op", "all"):
        jobs = [("opA_tt27_nom", deck(mode="opA")), ("opB_tt27_nom", deck(mode="opB")),
                ("opA_ss105_nom", deck("ss", 105, mode="opA")),
                ("opB_ss105_nom", deck("ss", 105, mode="opB"))]
        for s in range(101, 133):
            jobs += [(f"opA_tt27_s{s}", deck(mismatch=1, seed=s, mode="opA")),
                     (f"opB_tt27_s{s}", deck(mismatch=1, seed=s, mode="opB"))]
        for s in range(101, 117):
            jobs += [(f"opA_ss105_s{s}", deck("ss", 105, 1, s, "opA")),
                     (f"opB_ss105_s{s}", deck("ss", 105, 1, s, "opB"))]
        out.update(run_jobs(jobs))
        json.dump(out, open(M / "results/op092.json", "w"), indent=1)
        print("OP_DONE", len(out))
    if stage in ("tran", "all"):
        jobs = [("on_tt27_nom", deck()), ("off_tt27_nom", deck(mode="tran_off"))]
        for s in range(101, 117):
            jobs += [(f"on_tt27_s{s}", deck(mismatch=1, seed=s)),
                     (f"off_tt27_s{s}", deck(mismatch=1, seed=s, mode="tran_off"))]
        r = run_jobs(jobs)
        json.dump(r, open(M / "results/tran092.json", "w"), indent=1)
        print("TRAN_DONE", len(r))
    if stage in ("var", "all"):
        # trimmed for CPU contention: s103/c100 dropped (c100 interpolates
        # 47p..220p); cases = nominal + two high-ripple seeds
        cases = [("nom", dict()), ("s102", dict(mismatch=1, seed=102)),
                 ("s104", dict(mismatch=1, seed=104))]
        variants = [("w1", dict(chopw="1u")), ("w2", dict(chopw="2u")),
                    ("nonov", dict(mode="tran_nonov")),
                    ("c220", dict(cload="220p")),
                    ("rc470", dict(rc=("10k", "470p"))), ("rc1n", dict(rc=("10k", "1n"))),
                    ("dum", dict(dummy=True)), ("w2dum", dict(chopw="2u", dummy=True))]
        jobs = [(f"var_{v}_{c}", deck(**{**kw, **vk})) for v, vk in variants for c, kw in cases]
        jobs += [("wave_s102", deck(mismatch=1, seed=102, wrdata=True))]
        r = run_jobs(jobs)
        json.dump(r, open(M / "results/var092.json", "w"), indent=1)
        print("VAR_DONE", len(r))
