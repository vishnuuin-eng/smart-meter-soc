#!/usr/bin/env python3
"""Mission089-B analytic extension on mission068 measured per-seed MC data.
[M]=068 transistor const-DAC / behavioral-PTAT decks; everything here is
[E] arithmetic on that data, NOT silicon, NOT new transistor evidence for
the PTAT actuator. Gate: max|err|<=1.824mV (0.15%) AND box<=25ppm/K,
temps -40/27/85/105C, Vtarget=1.216V.
"""
import json, math, pathlib
import numpy as np
REC = pathlib.Path(__file__).resolve().parents[2]
M = pathlib.Path(__file__).resolve().parent.parent
r = json.load(open(REC / "mission068_bg/results/results068.json"))
TEMPS = np.array([-40, 27, 85, 105.]); TK = TEMPS + 273.15; T0 = 300.15
DT = TEMPS - 27.0
out = {}

def errs_of(key):
    return {x["seed"]: np.array([x["err_mV"][str(int(t))] for t in TEMPS])
            for x in r["mc"][key]["per_seed"] if "err_mV" in x}

def gate(e):  # e: mV array over TEMPS
    return bool(np.max(np.abs(e)) <= 1.824 and (e.max()-e.min())/1.216/145*1e3 <= 25)

def wilson(k, n, z=1.96):
    if n == 0: return [None, None]
    p = k/n; d = 1 + z*z/n
    c = (p + z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d
    return [round(max(0, c-h), 3), round(min(1, c+h), 3)]

# ---- 1. offset/slope decomposition of untrimmed (code128) seeds ----
data = {}
for c in ("tt", "ss", "ff"):
    E = errs_of(f"untrim_{c}")
    off = np.array([E[s][1] for s in sorted(E)])
    slope, resid = [], []
    for s in sorted(E):
        A = np.vstack([np.ones(4), DT]).T
        coef, *_ = np.linalg.lstsq(A, E[s], rcond=None)
        slope.append(coef[1]*1e3)  # uV/K
        resid.append(E[s] - A @ coef)
    slope = np.array(slope); resid = np.array(resid)
    ibp = np.array([r["mc"][f"untrim_{c}"]["ibp27_uA"][str(s)] for s in sorted(E)])
    idd = np.array([r["mc"][f"untrim_{c}"]["idd27_uA"][str(s)] for s in sorted(E)])
    data[c] = dict(E=E, off=off, slope=slope, resid=resid, ibp=ibp, idd=idd)
    out[f"decomp_{c}"] = dict(
        off_mean_mV=float(off.mean()), off_sigma_mV=float(off.std(ddof=1)),
        off_min_mV=float(off.min()), off_max_mV=float(off.max()),
        slope_mean_uVK=float(slope.mean()), slope_sigma_uVK=float(slope.std(ddof=1)),
        slope_min_uVK=float(slope.min()), slope_max_uVK=float(slope.max()),
        corr_off_slope=float(np.corrcoef(off, slope)[0, 1]),
        corr_ibp_slope=float(np.corrcoef(ibp, slope)[0, 1]),
        corr_idd_slope=float(np.corrcoef(idd, slope)[0, 1]),
        resid_maxabs_mean_mV=float(np.mean(np.max(np.abs(resid), axis=1))),
        resid_maxabs_max_mV=float(np.max(np.abs(resid))))
    print(c, {k: round(v, 3) for k, v in out[f"decomp_{c}"].items()})

# ---- 2. required const range / saturation probability [E Gaussian] ----
# DAC measured range (nominal, code0..255 rel code128): +38.6/-35.8 mV tt
dac_lo, dac_hi = -35.76, 38.62  # correction applied to vref, mV (tt27)
def Phi(x): return 0.5*(1+math.erf(x/math.sqrt(2)))
for c in ("tt", "ss", "ff"):
    mu, sg = out[f"decomp_{c}"]["off_mean_mV"], out[f"decomp_{c}"]["off_sigma_mV"]
    # need correction = -off within [dac_lo, dac_hi]
    p_sat = Phi((-dac_hi-mu)/sg) + 1-Phi((-dac_lo-mu)/sg)
    out[f"range_{c}"] = dict(
        need_corr_3sigma_mV=[round(-mu-3*sg, 1), round(-mu+3*sg, 1)],
        need_corr_4sigma_mV=[round(-mu-4*sg, 1), round(-mu+4*sg, 1)],
        p_saturate_gauss=float(p_sat),
        # same with 063 sigma 11.44 mV (conservative recorded value)
        p_saturate_sigma11p44=float(Phi((-dac_hi-mu)/11.44)+1-Phi((-dac_lo-mu)/11.44)))
    print("range", c, out[f"range_{c}"])
# slope DAC range need: correction slope = -slope
for c in ("tt", "ss", "ff"):
    mu, sg = out[f"decomp_{c}"]["slope_mean_uVK"], out[f"decomp_{c}"]["slope_sigma_uVK"]
    out[f"slope_range_{c}"] = dict(need_3sigma_uVK=[round(-mu-3*sg, 1), round(-mu+3*sg, 1)],
                                   need_4sigma_uVK=[round(-mu-4*sg, 1), round(-mu+4*sg, 1)])
    print("slope_range", c, out[f"slope_range_{c}"])

# ---- 3. ideal-actuator trim variants on measured seeds [E] ----
def apply_trim(e, const_mV, k_uVK):
    return e + const_mV + k_uVK*1e-3*DT

def quant(x, lsb): return round(x/lsb)*lsb

def variant(c, mode, lsb_c=0.2816, lsb_k=1.0, delta=0.0, meas_sigma_mV=0.0,
            rng=None, nrep=1):
    """delta: deliberate trim target offset at 27C (mV). Returns pass count
    over seeds (x nrep measurement-noise trials)."""
    E = data[c]["E"]; npass = 0; tot = 0; maxerrs = []
    for s in sorted(E):
        e = E[s]
        for _ in range(nrep):
            noise = rng.normal(0, meas_sigma_mV, 4) if meas_sigma_mV else np.zeros(4)
            em = e + noise
            if mode == "const27":
                const = quant(-em[1] + delta, lsb_c); k = 0.0
            elif mode == "const85":
                const = quant(-em[2] + delta, lsb_c); k = 0.0
            elif mode == "ptat27":  # PTAT-only: slope set so V27=target (067 style)
                k = quant((-em[1]+delta)*1e3/T0, lsb_k); const = 0.0
                # actuator shape k*T_K, recentered: err += k*(T_K)/1000 mV
                ee = e + k*1e-3*TK
                npass += gate(ee); tot += 1; maxerrs.append(np.max(np.abs(ee))); continue
            elif mode in ("two27_85", "two27_105", "two_m40_105"):
                i, j = {"two27_85": (1, 2), "two27_105": (1, 3), "two_m40_105": (0, 3)}[mode]
                k = quant(-(em[j]-em[i])/(TEMPS[j]-TEMPS[i])*1e3, lsb_k)
                const = quant(-em[1] - k*1e-3*DT[1] + delta, lsb_c)
            ee = apply_trim(e, const, k)
            npass += gate(ee); tot += 1; maxerrs.append(np.max(np.abs(ee)))
    return dict(yield_gate=f"{npass}/{tot}", pct=round(100*npass/tot, 1),
                wilson95=wilson(npass, tot) if nrep == 1 else None,
                maxerr_mean_mV=round(float(np.mean(maxerrs)), 3),
                maxerr_max_mV=round(float(np.max(maxerrs)), 3))

for mode in ("const27", "const85", "ptat27", "two27_85", "two27_105", "two_m40_105"):
    for c in ("tt", "ss", "ff"):
        out[f"ideal_{mode}_{c}"] = variant(c, mode)
    print(mode, {c: out[f"ideal_{mode}_{c}"]["yield_gate"] for c in ("tt", "ss", "ff")})

# const-trim target-offset sweep (global delta, and per-corner best)
for delta in (-1.0, -0.5, 0.0, 0.5, 1.0):
    tot = sum(int(variant(c, "const27", delta=delta)["yield_gate"].split("/")[0])
              for c in ("tt", "ss", "ff"))
    out[f"const27_delta{delta}"] = dict(pooled=f"{tot}/90")
    print("const27 delta", delta, tot, "/90")

# ---- 4. one-temp proxy-slope (leave-one-out, pooled corners) [E] ----
OFF = np.concatenate([data[c]["off"] for c in data])
SLOPE = np.concatenate([data[c]["slope"] for c in data])
IBP = np.concatenate([data[c]["ibp"] for c in data])
IDD = np.concatenate([data[c]["idd"] for c in data])
# corner-normalised ibp (ratio to corner mean): tester knows ibp, not corner
IBPN = np.concatenate([data[c]["ibp"]/data[c]["ibp"].mean() for c in data])
feats = {"ibp": IBP, "ibp_norm": IBPN, "idd": IDD, "off": OFF}
for name, x in feats.items():
    X = np.vstack([np.ones_like(x), x]).T
    pred = np.zeros_like(SLOPE)
    for i in range(len(SLOPE)):  # LOO
        m = np.ones(len(SLOPE), bool); m[i] = False
        coef, *_ = np.linalg.lstsq(X[m], SLOPE[m], rcond=None)
        pred[i] = X[i] @ coef
    out[f"proxy_{name}"] = dict(loo_resid_sigma_uVK=round(float((SLOPE-pred).std(ddof=1)), 2),
                                slope_sigma_uVK=round(float(SLOPE.std(ddof=1)), 2))
    # yield with LOO-predicted slope + const trim
    idx = 0; per = {}
    for c in ("tt", "ss", "ff"):
        npass = 0
        for s in sorted(data[c]["E"]):
            k = quant(-pred[idx], 1.0); idx += 1
            const = quant(-data[c]["E"][s][1], 0.2816)
            npass += gate(apply_trim(data[c]["E"][s], const, k))
        per[c] = f"{npass}/30"
    out[f"proxy_{name}"]["yield_loo"] = per
    print("proxy", name, out[f"proxy_{name}"])

# ---- 5. quantisation / bits sweep (two27_105 and const27) [E] ----
for lsb_c in (0.141, 0.282, 0.563, 1.126):
    for lsb_k in (0.5, 1.0, 2.0, 4.0, 8.0):
        per = {c: variant(c, "two27_105", lsb_c, lsb_k)["yield_gate"] for c in ("tt", "ss", "ff")}
        out[f"quant_two_lsbC{lsb_c}_lsbK{lsb_k}"] = per
    per = {c: variant(c, "const27", lsb_c)["yield_gate"] for c in ("tt", "ss", "ff")}
    out[f"quant_const_lsbC{lsb_c}"] = per
    print("lsbC", lsb_c, "const", per,
          "two lsbK1/2/4", [out[f"quant_two_lsbC{lsb_c}_lsbK{k}"] for k in (1.0, 2.0, 4.0)])

# ---- 6. two-temp measurement-noise sensitivity [E] ----
rng = np.random.default_rng(89)
for msig in (0.05, 0.1, 0.25, 0.5):
    for mode in ("two27_85", "two27_105", "two_m40_105", "const27"):
        per = {c: variant(c, mode, meas_sigma_mV=msig, rng=rng, nrep=200)["pct"]
               for c in ("tt", "ss", "ff")}
        out[f"measnoise_{mode}_sig{msig}"] = per
    print("meas sigma", msig, {m: out[f"measnoise_{m}_sig{msig}"]
                               for m in ("two27_85", "two27_105", "const27")})

# ---- 7. Gaussian yield extrapolation [E, assumptions in report] ----
# Die model per corner: off~N(mu_off,sig_off), slope~N(mu_s,sig_s) corr rho,
# shape residual resampled from 30 measured seeds; ideal actuators with
# quantisation + DAC range saturation; no global/var, no Vdd, unchopped.
rng = np.random.default_rng(89089); N = 200000
for mode in ("const27", "two27_105", "two27_85"):
    for c in ("tt", "ss", "ff"):
        d = data[c]; mu = np.array([d["off"].mean(), d["slope"].mean()])
        cov = np.cov(np.vstack([d["off"], d["slope"]]))
        samp = rng.multivariate_normal(mu, cov, N)
        resid = d["resid"][rng.integers(0, 30, N)]
        # err(T) = off + slope*DT/1000 + resid - mean-resid-at-27 adj:
        # resid already orthogonal-ish; keep as measured shape
        E = samp[:, [0]] + samp[:, [1]]*DT[None, :]/1e3 + resid
        if mode == "const27":
            const = np.clip(np.round(-E[:, 1]/0.2816)*0.2816, dac_lo, dac_hi)
            EE = E + const[:, None]
        else:
            j = 3 if mode == "two27_105" else 2
            k = np.round(-(E[:, j]-E[:, 1])/(TEMPS[j]-27)*1e3/1.0)*1.0
            k = np.clip(k, -40, 40)
            const = np.clip(np.round(-E[:, 1]/0.2816)*0.2816, dac_lo, dac_hi)
            EE = E + const[:, None] + k[:, None]*DT[None, :]/1e3
        ok = (np.max(np.abs(EE), axis=1) <= 1.824) & \
             ((EE.max(axis=1)-EE.min(axis=1))/1.216/145*1e3 <= 25)
        out[f"gauss_{mode}_{c}"] = dict(yield_pct=round(100*float(ok.mean()), 2),
                                        maxerr_p99_mV=round(float(np.percentile(np.max(np.abs(EE), axis=1), 99)), 3))
    print("gauss", mode, {c: out[f"gauss_{mode}_{c}"] for c in ("tt", "ss", "ff")})

json.dump(out, open(M / "results/analysis089.json", "w"), indent=1)
print("ANALYZE089_DONE")
