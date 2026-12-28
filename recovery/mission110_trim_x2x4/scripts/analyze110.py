#!/usr/bin/env python3
"""Mission110 x2 vs x4 decision arithmetic [E] on [M] inputs.
Inputs: Mission109 SNDR20 worst-case (buf-hi+folding) x1/x2/x3/x4,
Mission105/109 PPA, Mission110 trim MC + startup results.
Noise-MC yield: BG total noise assumed lognormal-ish CV=10% (Mission107
assumption, unmeasured [U]); SNDR20 = 10log10(S/(Nother + (k*BG)^2))
recomputed from 109 margins: derive BG-equivalent noise per xN from
SNDR difference vs x1... simpler: use 103 formula constants:
signal 20mVpk, PGA fold 0.5076uV, other 0.413uV, BG multiplicative
noise referred: err_uV = BG_uV/1.2164*20mV... check vs 109 table in
code by calibrating BG_x1 from x1 SNDR, then scale 1/sqrt(N).
Trim residual averaging: per-core trimmed err sigma from MC rows;
xN averaged sigma = sigma/sqrt(N) if independent cores (own DACs).
"""
import json, math, pathlib
import numpy as np
from scipy import stats
M = pathlib.Path(__file__).resolve().parent.parent
# Mission109 worst-case SNDR20 dB [M+E]
SNDR109 = {1: (85.06, 85.32), 2: (85.76, 85.91), 3: (86.02, 86.12), 4: (86.15, 86.23)}
# PPA [M105/M109]: x4 499uA ~273k+16k DAC-WL3 delta; x2 ~250uA est, area ~half
PPA = {1: (135, 103), 2: (250, 145), 4: (499, 289)}  # uA, k um2 [E]

def sndr_yield(margin_db, cv=0.10):
    """P(SNDR>=85) if BG noise (dominant term) varies CV; dB sigma approx
    20*log10(1+cv) scaled by BG share of noise power ~0.9 [E]."""
    sig_db = 20 * math.log10(1 + cv) * 0.9
    return float(stats.norm.cdf(margin_db / sig_db)), sig_db

def main():
    out = {}
    trim = json.load(open(M / "results/trim_mc110_bcurv.json"))  # fix subset s14+Bcurv
    rows = [r for s in trim.values() for r in s["rows"]]
    err27 = np.array([r["err_mV"]["27"] for r in rows])
    errm40 = np.array([r["err_mV"]["-40"] for r in rows])
    maxerr = np.array([r["max_err_mV"] for r in rows])
    out["trim_pooled"] = dict(n=len(rows),
        gate_pass=f"{sum(r['gate_pass'] for r in rows)}/{len(rows)}",
        err27_mean_mV=float(err27.mean()), err27_sigma_mV=float(err27.std(ddof=1)),
        errm40_mean_mV=float(errm40.mean()), errm40_sigma_mV=float(errm40.std(ddof=1)),
        maxerr_max_mV=float(maxerr.max()),
        dyn_shift_note="static trim; dynamic vout mean +0.43mV vs OP [M109] not in gate")
    for n in (1, 2, 4):
        m_tt, m_ss = SNDR109[n][0] - 85, SNDR109[n][1] - 85
        y_tt, sig = sndr_yield(m_tt); y_ss, _ = sndr_yield(m_ss)
        out[f"x{n}"] = dict(sndr109_worst_dB=SNDR109[n], margin_dB=(round(m_tt,2), round(m_ss,2)),
            sndr_yield_cv10=(round(y_tt,4), round(y_ss,4)), sig_db_assumed=round(sig,3),
            trim_err27_sigma_avg_mV=float(err27.std(ddof=1)/math.sqrt(n)),
            trim_errm40_sigma_avg_mV=float(errm40.std(ddof=1)/math.sqrt(n)),
            idd_uA=PPA[n][0], area_k_um2=PPA[n][1])
    # s14m15 noise penalty [M static + E retention 1/9 var, Mission106]
    import math as _m
    for n, sndr in ((2, 85.76), (4, 86.15)):
        sig_uV = 14142.0; tot_var = (sig_uV / 10**(sndr/20))**2
        dvar_ref = (1145.0/9/n) * (14.142/1216.4*1000/1000)**2 * 1e6 / 1e6
        # eff var delta at vref =1145/9/n uV^2; referred factor (14.142mV/1.2164V)^2
        dvar_ref = (1145.0/9/n) * (0.014142/1.2164)**2
        out[f"s14_sndr_x{n}_tt_est_dB"] = round(20*_m.log10(sig_uV/_m.sqrt(tot_var+dvar_ref)),2)
    try:
        st = json.load(open(M / "results/startup110.json"))
        summ = {}
        for k, v in st.items():
            if "fail" in v: summ[k] = v; continue
            cores = [c for c in "ABCD" if c in v]
            summ[k] = dict(started=all(v[c]["started"] for c in cores),
                nb_peak_max_mV=max(v[c]["nb_peak_over_mV"] for c in cores),
                vref_final=[round(v[c]["vref_final"],4) for c in cores],
                st_episodes=[v[c]["st_episodes"] for c in cores],
                vout_final=round(v["vout_final"],4), vout_pp_mV=round(v["vout_pp_mV"],3),
                settle_us=round(v["vout_settle_1mV_us"]), idd_uA=round(v["idd_final_uA"]),
                idd_peak_uA=round(v["idd_peak_uA"]))
        out["startup"] = summ
    except FileNotFoundError:
        out["startup"] = "not run yet"
    json.dump(out, open(M / "results/decision110.json", "w"), indent=1)
    print(json.dumps(out, indent=1))

if __name__ == "__main__":
    main()
