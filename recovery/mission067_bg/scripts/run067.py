#!/usr/bin/env python3
"""Mission067-B: BG ratio-metric curvature generator + mismatch MC.
Variants: base (no curv), fixed (066 fixed Icurv), ratio (behavioral ratio-metric
Icurv = C*h(T)*|I_ibp| sensed core replica), hybrid (transistor 0.1x PMOS mirror
PTAT parent Qp + behavioral const/Vref-R parent Qc, dVbe -> behavioral ratio-metric
V-I). Trim at 27C analytic PTAT (066 method, T0=300.15). Gate 0.15%/25ppm/K.
GF180 ngspice-42, mismatch sw_stat_mismatch=1, .options seed, par=m in src."""
import subprocess, re, json, math, pathlib, concurrent.futures
import numpy as np
M = pathlib.Path(__file__).parent.parent; REC = M.parent
NG = str(pathlib.Path.home() / "workspace/tools/ngspice42/usr/bin/ngspice")
PDK = str(pathlib.Path.home() / "workspace/pdk/gf180mcuD/libs.tech/ngspice")
for d in ("decks", "logs", "results", "src"): (M / d).mkdir(exist_ok=True)
LIB = {"tt": "typical", "ss": "ss", "ff": "ff"}
TEMPS = [-40, 0, 27, 60, 85, 105]
T0 = 300.15; A_UVK = 243.964  # 066 tt TlnT amplitude uV/K
VT0 = 8.617333e-5 * T0  # 25.864 mV
VOFF = 0.0271825  # measured |dvbe(27C,tt)| first pass; Icurv(27)=0 nominal (see SUMMARY)

def hdr(lib, temp, mismatch=0, seed=None):
    s = (f"m067\n.include {PDK}/design.ngspice\n.param sw_stat_mismatch={mismatch}\n"
         f".param sw_stat_global=0\n.param fnoicor=0\n"
         f".lib {PDK}/sm141064.ngspice {lib}\n.lib {PDK}/sm141064.ngspice bjt_{lib}\n"
         f".lib {PDK}/sm141064.ngspice res_{lib}\n.lib {PDK}/sm141064.ngspice mimcap_{lib}\n"
         f".options temp={temp} reltol=0.001 abstol=1e-12 vntol=1e-6 gmin=1e-12\n")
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
BGINC = f".include {REC}/mission061_bg/src/bgcompact.spice\n.include {REC}/mission061_bg/src/bg061.spice\n"

# ---- src: bg067_donly_gen = bg061_donly copy + transistor PTAT parent (0.1x mirror+Qp)
#      + Qc PNP (const bias injected at vc pin). par=m everywhere new. ----
src061 = (REC / "mission061_bg/src/bg061.spice").read_text()
mch = re.search(r'(\.subckt bg061_donly.*?\.ends bg061_donly)', src061, re.S)
gen = mch.group(1).replace("bg061_donly", "bg067_donly_gen")
gen = gen.replace(".subckt bg067_donly_gen vdd vss vref ibp ibn icp1 icn2",
                  ".subckt bg067_donly_gen vdd vss vref ibp ibn icp1 icn2 vp vc")
gen = gen.replace(".ends bg067_donly_gen", """* ---- 067 curvature generator parents (transistor) ----
* PTAT parent: 0.1x core mirror (unit W24 -> W2.4: w1.2 m2 par2) + Qp 1x PNP
Xmp10 x10 pg vdd vdd pfet_03v3 w=1.2u l=2u m=2 par=2
Xmc10 vp vbc x10 x10 pfet_03v3 w=1.2u l=1u m=2 par=2
Xqp vss vss vp pnp_05p00x05p00
* const parent PNP Qc 1x; bias injected externally at vc (behavioral Vref/R_const)
Xqc vss vss vc pnp_05p00x05p00
.ends bg067_donly_gen""")
assert "Xqp" in gen and "vp vc" in gen
(M / "src/bg067.spice").write_text("* mission067 bg067_donly_gen: bg061_donly + 0.1x PTAT parent/Qp + Qc\n" + gen + "\n")

def g_shape(temp):  # TlnT g(T) in K, zero at 27C
    T = temp + 273.15; return T * math.log(T / T0) - (T - T0)
def h_shape(temp):  # g(T)/T dimensionless-ish: ln(T/T0)-1+T0/T
    T = temp + 273.15; return math.log(T / T0) - 1 + T0 / T

# Calibration constants (first pass estimates; script recalibrates from nominal tt
# base-vs-target and reruns nominal to verify, constants recorded in results)
# ratio: Icurv = -C_RATIO*h(T)*i(vsibp)  (i(vsibp)<0, Bcurv +I = into vref)
C_RATIO = 0.0594
# hybrid: Icurv = K_HYB*(v(vp)-v(vc)+VT0)*(-i(vsibp))/(T) ; K fitted nominal
K_HYB = 2.83 * T0 / (2.2 * 0.504)  # ~764 /V ; recalibrated below
# const bias Qc: I_C = IC0*(v(vref)/1.216)*(-i(vsibp)/T)/(IBP27_TT/T0), IC0=e*0.55u
IC0 = math.e * 0.55e-6; IBP27_TT = 12.1e-6
# fixed (066): Icurv = a*g(T)/dVdI, dVdI=102k tt
def icurv_fixed(temp): return A_UVK * 1e-6 * g_shape(temp) / 102e3

def deck_op(variant, corner, temp, mismatch=0, seed=None, coef_scale=1.0, bias_err=0.0):
    T = temp + 273.15
    if variant == "hybrid":
        dut = "Xbg vdd 0 vref ibp ibn icp1 icn2 vp vc bg067_donly_gen\n"
        inc = BGINC + f".include {M}/src/bg067.spice\n"
        genlines = (f"Bbiasc vdd vc I={{{IC0*(1+bias_err):.6g}*(v(vref)/1.216)*(-i(vsibp)/{T:.2f})/({IBP27_TT/T0:.6g})}}\n"
                    f"Bcurv vdd vref I={{{K_HYB*coef_scale:.6g}*(v(vp)-v(vc)+{VOFF:.6f})*(-i(vsibp))/{T:.2f}}}\n")
        pr = "print v(vref) i(vdd) i(vsibp) v(vp) v(vc)"
    else:
        dut = "Xbg vdd 0 vref ibp ibn icp1 icn2 bg061_donly\n"; inc = BGINC
        if variant == "base": genlines = "Icurv vdd vref 0\n"
        elif variant == "fixed": genlines = f"Icurv vdd vref {icurv_fixed(temp)*coef_scale:.6g}\n"
        elif variant == "ratio":
            genlines = f"Bcurv vdd vref I={{-{C_RATIO*coef_scale:.6g}*{h_shape(temp):.8g}*i(vsibp)}}\n"
        pr = "print v(vref) i(vdd) i(vsibp)"
    return (hdr(LIB[corner], temp, mismatch, seed) + inc +
            f"Vdd vdd 0 3.3\n{dut}{LOADS}{genlines}"
            f".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36\n"
            f".control\nop\n{pr}\n.endc\n.end\n")

def run_one(job):
    name, deck = job
    (M / f"decks/{name}.spice").write_text(deck)
    r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                       capture_output=True, text=True, timeout=600)
    out = r.stdout + r.stderr
    (M / f"logs/{name}.log").write_text(out)
    d = {}
    for k in ("v(vref)", "i(vdd)", "i(vsibp)", "v(vp)", "v(vc)"):
        mm = re.search(re.escape(k) + r'\s*=\s*([-+.0-9eE]+)', out)
        d[k] = float(mm.group(1)) if mm else None
    return name, d

def run_jobs(jobs):
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        return dict(ex.map(run_one, jobs))

def trim_eval(temps, V):
    temps = np.array(temps, float); V = np.array(V, float)
    v27 = float(np.interp(27, temps, V)); k = (v27 - 1.216) / T0
    Vt = V - k * (temps + 273.15)
    return dict(v27=v27, trim_k_uV_K=float(k * 1e6),
                max_err_mV=float(np.max(np.abs(Vt - 1.216)) * 1e3),
                box_ppmK=float((Vt.max() - Vt.min()) / 1.216 / 145 * 1e6),
                err_mV={str(int(t)): round(float((v - 1.216) * 1e3), 3) for t, v in zip(temps, Vt)})

res = {"calibration": {}, "nominal": {}, "mc": {}, "sensitivity": {}, "ripple": {}}

# ---- 1. nominal base + ratio/hybrid first pass, calibrate C_RATIO/K_HYB/IBP27 ----
jobs = []
for var in ("base", "fixed", "ratio", "hybrid"):
    for c in ("tt", "ss", "ff"):
        for t in TEMPS:
            jobs.append((f"nom_{var}_{c}{t}", deck_op(var, c, t)))
nom = run_jobs(jobs)
# ibp at tt27 base
ibp27 = abs(nom["nom_base_tt27"]["i(vsibp)"])
# measured dV at tt105 ratio vs base; target a*g(105)
dV_ratio = nom["nom_ratio_tt105"]["v(vref)"] - nom["nom_base_tt105"]["v(vref)"]
dV_hyb = nom["nom_hybrid_tt105"]["v(vref)"] - nom["nom_base_tt105"]["v(vref)"]
target105 = A_UVK * 1e-6 * g_shape(105)
res["calibration"] = dict(ibp27_tt_uA=ibp27 * 1e6, target_dV105_mV=target105 * 1e3,
    dV_ratio_105_mV=dV_ratio * 1e3, dV_hybrid_105_mV=dV_hyb * 1e3,
    C_RATIO_first=C_RATIO, K_HYB_first=K_HYB, IC0_uA=IC0 * 1e6)
print("calib pass1", res["calibration"], flush=True)
# recalibrate (only if sane sign/magnitude)
if dV_ratio > 0: C_RATIO *= target105 / dV_ratio
if dV_hyb > 0: K_HYB *= target105 / dV_hyb
IBP27_TT = ibp27
res["calibration"].update(C_RATIO=C_RATIO, K_HYB=K_HYB, IBP27_TT_uA=IBP27_TT * 1e6)
jobs = []
for var in ("ratio", "hybrid"):
    for c in ("tt", "ss", "ff"):
        for t in TEMPS:
            jobs.append((f"nom_{var}_{c}{t}", deck_op(var, c, t)))
nom.update(run_jobs(jobs))
for var in ("base", "fixed", "ratio", "hybrid"):
    res["nominal"][var] = {}
    for c in ("tt", "ss", "ff"):
        V = [nom[f"nom_{var}_{c}{t}"]["v(vref)"] for t in TEMPS]
        e = trim_eval(TEMPS, V); e["vref"] = {str(t): nom[f"nom_{var}_{c}{t}"]["v(vref)"] for t in TEMPS}
        e["idd_uA_27"] = -nom[f"nom_{var}_{c}27"]["i(vdd)"] * 1e6
        if var == "hybrid":
            e["dvbe_mV"] = {str(t): (nom[f"nom_hybrid_{c}{t}"]["v(vp)"] - nom[f"nom_hybrid_{c}{t}"]["v(vc)"]) * 1e3 for t in TEMPS}
        res["nominal"][var][c] = e
    print("nominal", var, {c: (round(res["nominal"][var][c]["max_err_mV"], 3),
          round(res["nominal"][var][c]["box_ppmK"], 2)) for c in ("tt", "ss", "ff")}, flush=True)

# ---- 2. sensitivity: coef +-10/20% ratio+hybrid tt/ss/ff nominal; hybrid bias err ----
jobs = []
for var in ("ratio", "hybrid"):
    for sc in (0.8, 0.9, 1.1, 1.2):
        for c in ("tt", "ss", "ff"):
            for t in TEMPS:
                jobs.append((f"sens_{var}_x{sc}_{c}{t}", deck_op(var, c, t, coef_scale=sc)))
for be in (-0.01, -0.005, 0.005, 0.01):
    for t in TEMPS:
        jobs.append((f"sens_hybrid_bias{be}_tt{t}", deck_op("hybrid", "tt", t, bias_err=be)))
sens = run_jobs(jobs)
for var in ("ratio", "hybrid"):
    for sc in (0.8, 0.9, 1.1, 1.2):
        res["sensitivity"][f"{var}_coef_x{sc}"] = {
            c: trim_eval(TEMPS, [sens[f"sens_{var}_x{sc}_{c}{t}"]["v(vref)"] for t in TEMPS])
            for c in ("tt", "ss", "ff")}
for be in (-0.01, -0.005, 0.005, 0.01):
    res["sensitivity"][f"hybrid_bias_err_{be}"] = trim_eval(
        TEMPS, [sens[f"sens_hybrid_bias{be}_tt{t}"]["v(vref)"] for t in TEMPS])
print("sensitivity done", flush=True)

# ---- 3. MC mismatch: tt 30 seeds all variants; ss/ff 30 seeds ratio+hybrid ----
SEEDS = list(range(101, 131))
plan = [("base", "tt"), ("fixed", "tt"), ("ratio", "tt"), ("hybrid", "tt"),
        ("ratio", "ss"), ("hybrid", "ss"), ("ratio", "ff"), ("hybrid", "ff")]
jobs = []
for var, c in plan:
    for s in SEEDS:
        for t in TEMPS:
            jobs.append((f"mc_{var}_{c}_s{s}_{t}", deck_op(var, c, t, mismatch=1, seed=s)))
print(f"MC jobs {len(jobs)}", flush=True)
mc = run_jobs(jobs)
GATE_ERR = 0.0015 * 1.216 * 1e3  # mV
for var, c in plan:
    rows = []
    for s in SEEDS:
        V = [mc[f"mc_{var}_{c}_s{s}_{t}"]["v(vref)"] for t in TEMPS]
        if any(v is None for v in V):
            rows.append(dict(seed=s, fail="no_op")); continue
        e = trim_eval(TEMPS, V); e["seed"] = s; rows.append(e)
    ok = [r for r in rows if "max_err_mV" in r]
    def stats(key):
        a = np.array([r[key] for r in ok])
        return dict(mean=float(a.mean()), sigma=float(a.std(ddof=1)),
                    min=float(a.min()), max=float(a.max()))
    npass = sum(1 for r in ok if r["max_err_mV"] <= GATE_ERR and r["box_ppmK"] <= 25)
    res["mc"][f"{var}_{c}"] = dict(n=len(ok), n_no_op=len(rows) - len(ok),
        v27_V=stats("v27"), trim_k_uV_K=stats("trim_k_uV_K"),
        max_err_mV=stats("max_err_mV"), box_ppmK=stats("box_ppmK"),
        yield_gate=f"{npass}/{len(ok)}", yield_pct=100.0 * npass / len(ok) if ok else None,
        worst_seed=max(ok, key=lambda r: r["max_err_mV"])["seed"] if ok else None,
        per_seed=rows)
    print("MC", var, c, res["mc"][f"{var}_{c}"]["yield_gate"],
          "v27sig_mV", round(res["mc"][f"{var}_{c}"]["v27_V"]["sigma"] * 1e3, 3),
          "maxerr mean/max", round(res["mc"][f"{var}_{c}"]["max_err_mV"]["mean"], 3),
          round(res["mc"][f"{var}_{c}"]["max_err_mV"]["max"], 3),
          "box mean/max", round(res["mc"][f"{var}_{c}"]["box_ppmK"]["mean"], 2),
          round(res["mc"][f"{var}_{c}"]["box_ppmK"]["max"], 2), flush=True)

# ---- 4. ripple: chopped BG base vs +ratio generator (DC injection) ----
def deck_chop(corner, temp, with_ratio):
    genlines = (f"Bcurv vdd vref I={{-{C_RATIO:.6g}*{h_shape(temp):.8g}*i(vsibp)}}\n"
                if with_ratio else "Icurv vdd vref 0\n")
    return (hdr(LIB[corner], temp) + BGINC +
        f"Vdd vdd 0 3.3\nVclk clk 0 PULSE(0 3.3 5u 2n 2n 5u 10u)\n"
        f"Vclkb clkb 0 PULSE(3.3 0 5u 2n 2n 5u 10u)\n"
        f"Xbg vdd 0 vref ibp ibn icp1 icn2 clk clkb bg061_chop chopw=1u\n{LOADS}{genlines}"
        f".nodeset v(vref)=1.216 v(xbg.nt1)=0.71 v(xbg.nt2)=0.71 v(xbg.pg)=2.36\n"
        f".tran 50n 300u 0 50n\n.meas tran vavg avg v(vref) from=200u to=300u\n"
        f".meas tran vmax max v(vref) from=200u to=300u\n"
        f".meas tran vmin min v(vref) from=200u to=300u\n"
        f".meas tran idd avg i(vdd) from=200u to=300u\n.end\n")
def run_tran(job):
    name, deck = job
    (M / f"decks/{name}.spice").write_text(deck)
    r = subprocess.run([NG, "-b", str(M / f"decks/{name}.spice")],
                       capture_output=True, text=True, timeout=900)
    out = r.stdout + r.stderr; (M / f"logs/{name}.log").write_text(out)
    d = {}
    for k in ("vavg", "vmax", "vmin", "idd"):
        mm = re.search(rf'^{k}\s*=\s*([-+.0-9eE]+)', out, re.M)
        d[k] = float(mm.group(1)) if mm else None
    if d["vmax"] is not None: d["ripple_uVpp"] = round((d["vmax"] - d["vmin"]) * 1e6, 1)
    return name, d
jobs = []
for c, t in (("tt", 27), ("ss", 105), ("ff", -40)):
    jobs.append((f"chop_base_{c}{t}", deck_chop(c, t, False)))
    jobs.append((f"chop_ratio_{c}{t}", deck_chop(c, t, True)))
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    res["ripple"] = dict(ex.map(run_tran, jobs))
print("ripple", {k: v.get("ripple_uVpp") for k, v in res["ripple"].items()}, flush=True)

json.dump(res, open(M / "results/results067.json", "w"), indent=1)
print("RUN067_DONE")
