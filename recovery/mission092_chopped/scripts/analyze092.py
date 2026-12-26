#!/usr/bin/env python3
"""Mission092-C analysis: paired decomposition, sigma CIs (chi2),
paired on/off, ripple variants, behavioural moving-average notch."""
import json, pathlib, math
import numpy as np
from scipy import stats
M = pathlib.Path(__file__).resolve().parent.parent
R = M / "results"

def sig_ci(x, conf=0.95):
    x = np.asarray(x); n = len(x); s = x.std(ddof=1)
    a = 1 - conf
    lo = s * math.sqrt((n - 1) / stats.chi2.ppf(1 - a / 2, n - 1))
    hi = s * math.sqrt((n - 1) / stats.chi2.ppf(a / 2, n - 1))
    return dict(n=n, mean=float(x.mean()), sigma=float(s),
                sigma_ci95=[float(lo), float(hi)],
                min=float(x.min()), max=float(x.max()))

out = {}
op = json.load(open(R / "op092.json"))
for tag, seeds in (("tt27", range(101, 133)), ("ss105", range(101, 117))):
    A = np.array([op[f"opA_{tag}_s{s}"]["v(vref)"] for s in seeds]) * 1e3
    B = np.array([op[f"opB_{tag}_s{s}"]["v(vref)"] for s in seeds]) * 1e3
    nomA = op[f"opA_{tag}_nom"]["v(vref)"] * 1e3
    nomB = op[f"opB_{tag}_nom"]["v(vref)"] * 1e3
    mid = (A + B) / 2 - (nomA + nomB) / 2      # outside-chopper offset
    half = (A - B) / 2 - (nomA - nomB) / 2     # amp offset @vref
    off = A - nomA                              # unchopped (phase A)
    d = dict(nomA_mV=nomA, nomB_mV=nomB,
             outside_mid=sig_ci(mid), amp_half=sig_ci(half),
             unchopped_A=sig_ci(off),
             var_outside=float(mid.var(ddof=1)), var_amp=float(half.var(ddof=1)),
             var_unchopped=float(off.var(ddof=1)),
             corr_mid_half=float(np.corrcoef(mid, half)[0, 1]),
             per_seed=[dict(seed=int(s), A_mV=float(a), B_mV=float(b),
                            mid_off_mV=float(m), half_mV=float(h))
                       for s, a, b, m, h in zip(seeds, A, B, mid, half)])
    d["var_frac_outside"] = d["var_outside"] / (d["var_outside"] + d["var_amp"])
    out[f"op_{tag}"] = d
    print(tag, "nomA/B", nomA, nomB)
    for k in ("outside_mid", "amp_half", "unchopped_A"):
        v = d[k]; print(f"  {k}: n={v['n']} mean={v['mean']:.3f} sigma={v['sigma']:.3f} "
                        f"CI95=[{v['sigma_ci95'][0]:.3f},{v['sigma_ci95'][1]:.3f}] mV")
    print(f"  var frac outside={d['var_frac_outside']:.3f} corr={d['corr_mid_half']:.3f}")

tr = json.load(open(R / "tran092.json"))
seeds = list(range(101, 117))
on = np.array([tr[f"on_tt27_s{s}"]["vref_avg"] for s in seeds]) * 1e3
off = np.array([tr[f"off_tt27_s{s}"]["vref_avg"] for s in seeds]) * 1e3
rip = np.array([tr[f"on_tt27_s{s}"]["ripple_pp_mV"] for s in seeds])
nom_on = tr["on_tt27_nom"]["vref_avg"] * 1e3
nom_off = tr["off_tt27_nom"]["vref_avg"] * 1e3
# OP-A for same 16 seeds (sanity vs tran OFF) and half-diff (ripple predictor)
opA16 = np.array([op[f"opA_tt27_s{s}"]["v(vref)"] for s in seeds]) * 1e3
half16 = np.array([(op[f"opA_tt27_s{s}"]["v(vref)"] - op[f"opB_tt27_s{s}"]["v(vref)"]) / 2
                   for s in seeds]) * 1e3
mid16 = np.array([(op[f"opA_tt27_s{s}"]["v(vref)"] + op[f"opB_tt27_s{s}"]["v(vref)"]) / 2
                  for s in seeds]) * 1e3
d = dict(nom_on_mV=nom_on, nom_off_mV=nom_off,
         nom_on_ripple_mV=tr["on_tt27_nom"]["ripple_pp_mV"],
         nom_off_ripple_mV=tr["off_tt27_nom"].get("ripple_pp_mV"),
         chop_on=sig_ci(on - nom_on), chop_off=sig_ci(off - nom_off),
         paired_on_minus_off=sig_ci(on - off),
         paired_on_minus_midOP=sig_ci(on - mid16),
         tranOff_minus_opA=sig_ci(off - opA16),
         ripple=sig_ci(rip),
         corr_ripple_abs_half=float(np.corrcoef(rip, np.abs(half16))[0, 1]),
         ripple_over_2abs_half=[float(r / (2 * abs(h))) if h else None
                                for r, h in zip(rip, half16)],
         idd_on_uA=float(np.mean([tr[f"on_tt27_s{s}"]["idd_avg"] for s in seeds]) * -1e6),
         idd_off_uA=float(np.mean([tr[f"off_tt27_s{s}"]["idd_avg"] for s in seeds]) * -1e6),
         per_seed=[dict(seed=int(s), on_mV=float(a), off_mV=float(b),
                        ripple_mV=float(r), half_mV=float(h))
                   for s, a, b, r, h in zip(seeds, on, off, rip, half16)])
# variance-ratio F test on vs off (unpaired, indicative; paired diff is primary)
f = on.var(ddof=1) / off.var(ddof=1)
d["var_ratio_on_off"] = float(f)
d["var_ratio_p_two_sided"] = float(2 * min(stats.f.cdf(f, 15, 15), 1 - stats.f.cdf(f, 15, 15)))
out["tran_tt27"] = d
print("tran nom on/off mV", nom_on, nom_off, "nom ripple", d["nom_on_ripple_mV"])
for k in ("chop_on", "chop_off", "paired_on_minus_off", "paired_on_minus_midOP",
          "tranOff_minus_opA", "ripple"):
    v = d[k]; print(f"  {k}: mean={v['mean']:.3f} sigma={v['sigma']:.3f} "
                    f"CI95=[{v['sigma_ci95'][0]:.3f},{v['sigma_ci95'][1]:.3f}]")
print("  var ratio on/off", f, "p", d["var_ratio_p_two_sided"],
      "corr ripple|half|", d["corr_ripple_abs_half"],
      "idd on/off uA", d["idd_on_uA"], d["idd_off_uA"])

var = json.load(open(R / "var092.json"))
base = {"nom": tr["on_tt27_nom"], **{f"s{s}": tr[f"on_tt27_s{s}"] for s in (102, 104)}}
vd = {}
for v in ("w1", "w2", "nonov", "c220", "rc470", "rc1n", "dum", "w2dum", "w1c220"):
    vd[v] = {}
    for c in ("nom", "s102", "s104"):
        r = var[f"var_{v}_{c}"]
        e = dict(avg_mV=r["vref_avg"] * 1e3, ripple_mV=r["ripple_pp_mV"],
                 base_avg_mV=base[c]["vref_avg"] * 1e3,
                 base_ripple_mV=base[c]["ripple_pp_mV"],
                 davg_mV=(r["vref_avg"] - base[c]["vref_avg"]) * 1e3,
                 ripple_ratio=r["ripple_pp_mV"] / base[c]["ripple_pp_mV"])
        if "ripple_filt_pp_mV" in r:
            e["filt_avg_mV"] = r["vreff_avg"] * 1e3
            e["filt_ripple_mV"] = r["ripple_filt_pp_mV"]
            e["filt_davg_mV"] = (r["vreff_avg"] - r["vref_avg"]) * 1e3
        vd[v][c] = e
    print(v, {c: (round(vd[v][c]["ripple_mV"], 3), round(vd[v][c]["davg_mV"], 3),
                  round(vd[v].get(c, {}).get("filt_ripple_mV", -1), 3)) for c in vd[v]})
out["variants"] = vd

# behavioural SC-notch: 1-period (10us) moving average of seed102 wave
wf = M / "raw/wave_s102_base.csv"
if wf.exists():
    data = np.loadtxt(wf)
    t, v = data[:, 0], data[:, 2] if data.shape[1] > 2 else data[:, 1]
    m = (t >= 150e-6) & (t <= 200e-6)
    t, v = t[m], v[m]
    dt = np.median(np.diff(t)); N = int(round(10e-6 / dt))
    ma = np.convolve(v, np.ones(N) / N, mode="valid")
    # half-period MA (5us) for comparison, and RC digital 10k/470p check
    ma5 = np.convolve(v, np.ones(N // 2) / (N // 2), mode="valid")
    out["notch_s102"] = dict(dt_ns=float(dt * 1e9), N=int(N),
        raw_pp_mV=float((v.max() - v.min()) * 1e3),
        ma10us_pp_mV=float((ma.max() - ma.min()) * 1e3),
        ma10us_avg_mV=float(ma.mean() * 1e3),
        ma5us_pp_mV=float((ma5.max() - ma5.min()) * 1e3),
        raw_avg_mV=float(v.mean() * 1e3))
    print("notch s102", out["notch_s102"])

json.dump(out, open(R / "summary092.json", "w"), indent=1)
print("SUMMARY_DONE")
