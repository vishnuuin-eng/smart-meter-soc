#!/usr/bin/env python3
"""Mission089-B part2: open-loop vs closed-loop code selection, PTAT actuator
slope-error budget, proxy regression coefficients. [E] on 068 [M] data."""
import json, pathlib
import numpy as np
REC = pathlib.Path(__file__).resolve().parents[2]
M = pathlib.Path(__file__).resolve().parent.parent
r = json.load(open(REC / "mission068_bg/results/results068.json"))
a = json.load(open(M / "results/analysis089.json"))
TEMPS = np.array([-40, 27, 85, 105.]); DT = TEMPS - 27.0
out = {}
# V27 residual: open-loop formula code (068 measured) vs quantisation floor
for mode in ("const", "twopoint"):
    for c in ("tt", "ss", "ff"):
        v = r["mc"][f"{mode}_{c}"]["v27_mV"]
        out[f"v27resid_{mode}_{c}"] = dict(mean_mV=round(v["mean"]-1216, 3),
                                           sigma_mV=round(v["sigma"], 3),
                                           min_mV=round(v["min"]-1216, 3),
                                           max_mV=round(v["max"]-1216, 3))
print("v27 resid (quant floor sigma=0.2816/sqrt12=0.081 mV, max 0.141)")
for k, v in out.items(): print(k, v)

# proxy regression coefficients (pooled) + sensitivity
data = {}
for c in ("tt", "ss", "ff"):
    rows = [x for x in r["mc"][f"untrim_{c}"]["per_seed"] if "err_mV" in x]
    slope = []
    for x in rows:
        e = np.array([x["err_mV"][str(int(t))] for t in TEMPS])
        A = np.vstack([np.ones(4), DT]).T
        slope.append(np.linalg.lstsq(A, e, rcond=None)[0][1]*1e3)
    data[c] = dict(slope=np.array(slope),
                   ibp=np.array([r["mc"][f"untrim_{c}"]["ibp27_uA"][str(x["seed"])] for x in rows]),
                   idd=np.array([r["mc"][f"untrim_{c}"]["idd27_uA"][str(x["seed"])] for x in rows]),
                   off=np.array([x["err_mV"]["27"] for x in rows]),
                   resid=np.array([np.array([x["err_mV"][str(int(t))] for t in TEMPS]) -
                                   np.vstack([np.ones(4), DT]).T @
                                   np.linalg.lstsq(np.vstack([np.ones(4), DT]).T,
                                                   np.array([x["err_mV"][str(int(t))] for t in TEMPS]),
                                                   rcond=None)[0] for x in rows]))
SLOPE = np.concatenate([data[c]["slope"] for c in data])
for name in ("ibp", "idd"):
    x = np.concatenate([data[c][name] for c in data])
    X = np.vstack([np.ones_like(x), x]).T
    coef, *_ = np.linalg.lstsq(X, SLOPE, rcond=None)
    out[f"proxy_coef_{name}"] = dict(intercept_uVK=round(float(coef[0]), 2),
                                     per_uA_uVK=round(float(coef[1]), 3),
                                     corner_means_uA={c: round(float(data[c][name].mean()), 2) for c in data},
                                     corner_sigma_uA={c: round(float(data[c][name].std(ddof=1)), 3) for c in data})
    print(name, out[f"proxy_coef_{name}"])

# Gaussian yield with PTAT actuator slope error sigma_act (uV/K) added,
# two27_105 and proxy-idd (resid slope sigma from LOO), closed-loop const.
rng = np.random.default_rng(89090); N = 200000
loo = a["proxy_idd"]["loo_resid_sigma_uVK"]
for sig_act in (0.0, 2.0, 4.0, 6.0, 8.0):
    for mode in ("two27_105", "proxy_idd"):
        per = {}
        for c in ("tt", "ss", "ff"):
            d = data[c]
            off = rng.normal(d["off"].mean(), d["off"].std(ddof=1), N)
            resid = d["resid"][rng.integers(0, 30, N)]
            if mode == "two27_105":
                slope_resid = rng.normal(0, sig_act, N)  # actuator error only
                # + slope quantisation 1uV/K uniform
                slope_resid = slope_resid + rng.uniform(-0.5, 0.5, N)
            else:
                slope_resid = rng.normal(0, np.sqrt(loo**2 + sig_act**2), N)
            const_resid = rng.uniform(-0.1408, 0.1408, N)  # closed-loop quant
            EE = const_resid[:, None] + slope_resid[:, None]*DT[None, :]/1e3 + resid
            ok = (np.max(np.abs(EE), axis=1) <= 1.824) & \
                 ((EE.max(axis=1)-EE.min(axis=1))/1.216/145*1e3 <= 25)
            per[c] = round(100*float(ok.mean()), 2)
        out[f"gauss_act_{mode}_sig{sig_act}"] = per
    print("sig_act", sig_act, out[f"gauss_act_two27_105_sig{sig_act}"],
          out[f"gauss_act_proxy_idd_sig{sig_act}"])

# bits arithmetic
out["bits"] = dict(
    const_range_mV=[-35.76, 38.62], const_lsb_mV=0.2816,
    const_codes_needed_4sigma_ss=round((44.2+33.3)/0.2816),
    slope_range_4sigma_uVK=[-45.6, 51.3],
    slope_codes_lsb1=97, slope_codes_lsb2=49, slope_codes_lsb4=25)
print(out["bits"])
json.dump(out, open(M / "results/analysis089b.json", "w"), indent=1)
print("ANALYZE089B_DONE")
