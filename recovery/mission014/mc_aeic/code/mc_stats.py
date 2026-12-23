#!/usr/bin/env python3
"""MISSION014 MC statistics + acceptance for chopper D (gate |D|<=500uV).

Reusable AEIC capability: per-corner (never pooled) mismatch statistics
with pre-registered acceptance. Stdlib only.

Acceptance (ALL must hold, per corner):
  A1 n >= 30 valid draws (failed/aborted decks counted, never dropped;
     any invalid draw => NOT_QUALIFIED until replaced under protocol)
  A2 every draw |D| <= gate
  A3 |mean| + 3*sigma_sample <= gate   (mean+-3sigma inside gate)
  A4 nominal (mismatch-off) anchor at same corner PASSes with
     |D_nom| <= gate - 150uV margin precondition (checked by caller/
     protocol gate, recorded here when supplied)
Reported always: mean, sigma (n-1), median, min, max, max|D|,
mean 95% CI (t), sigma 95% CI (chi-square, Wilson-Hilferty),
yield + Wilson 95% CI. n=30 all-pass gives Wilson lower ~0.89:
this is a qualification SCREEN, not a production-yield proof
(99% yield at 95% conf needs n>=299 all-pass; 3-sigma tail claims
need far larger n or importance sampling). No trimming/winsorizing.
"""
import math
from statistics import NormalDist

GATE_UV = 500.0
MIN_N = 30
NOMINAL_MARGIN_UV = 150.0

# t_{0.975, df} for df in table; normal approx beyond
_T975 = {1:12.706,2:4.303,3:3.182,4:2.776,5:2.571,6:2.447,7:2.365,
         8:2.306,9:2.262,10:2.228,12:2.179,14:2.145,16:2.120,
         18:2.101,20:2.086,24:2.064,29:2.045,30:2.042,40:2.021,
         60:2.000,120:1.980}
def t975(df):
    if df in _T975: return _T975[df]
    ks = sorted(_T975)
    if df > ks[-1]: return 1.960
    lo = max(k for k in ks if k < df); hi = min(k for k in ks if k > df)
    return _T975[lo] + (_T975[hi]-_T975[lo])*(df-lo)/(hi-lo)

_CHI2_SMALL = {1:(0.000982,5.024),2:(0.0506,7.378),3:(0.216,9.348),4:(0.484,11.143)}
def _chi2_ppf(p, df):
    """Chi-square quantile: exact table df<=4, Wilson-Hilferty above."""
    if df in _CHI2_SMALL:
        lo,hi=_CHI2_SMALL[df]; return lo if p<0.5 else hi
    z = NormalDist().inv_cdf(p)
    return df * (1 - 2/(9*df) + z*math.sqrt(2/(9*df)))**3

def _pct(sorted_x, q):
    if not sorted_x: return None
    if len(sorted_x) == 1: return sorted_x[0]
    pos = q*(len(sorted_x)-1); lo = int(math.floor(pos)); hi = min(lo+1, len(sorted_x)-1)
    return sorted_x[lo] + (sorted_x[hi]-sorted_x[lo])*(pos-lo)

def wilson_ci(k, n, conf_z=1.959964):
    if n == 0: return (None, None)
    ph = k/n; d = 1 + conf_z**2/n
    c = (ph + conf_z**2/(2*n))/d
    h = conf_z*math.sqrt(ph*(1-ph)/n + conf_z**2/(4*n*n))/d
    return (max(0.0, c-h), min(1.0, c+h))

def summarize(draws_uV, gate_uV=GATE_UV, nominal_uV=None, n_invalid=0):
    """draws_uV: signed D per draw (valid extractions only).
    n_invalid: decks that aborted/failed extraction (counted, blocking)."""
    x = [float(v) for v in draws_uV]; n = len(x); sx = sorted(x)
    out = {"n": n, "n_invalid": n_invalid, "gate_uV": gate_uV,
           "nominal_uV": nominal_uV}
    if n == 0:
        out.update(verdict="NOT_QUALIFIED_NO_DRAWS", reasons=["n=0"])
        return out
    mean = sum(x)/n
    sigma = math.sqrt(sum((v-mean)**2 for v in x)/(n-1)) if n > 1 else 0.0
    max_abs = max(abs(v) for v in x)
    k_pass = sum(1 for v in x if abs(v) <= gate_uV)
    ylo, yhi = wilson_ci(k_pass, n)
    if n > 1 and sigma > 0:
        half = t975(n-1)*sigma/math.sqrt(n)
        mean_ci = [mean-half, mean+half]
        df = n-1
        sig_ci = [sigma*math.sqrt(df/_chi2_ppf(0.975, df)),
                  sigma*math.sqrt(df/_chi2_ppf(0.025, df))]
    else:
        mean_ci = [mean, mean]; sig_ci = [sigma, sigma]
    out.update(
        mean_uV=round(mean, 2), sigma_uV=round(sigma, 2),
        median_uV=round(_pct(sx, 0.5), 2), p5_uV=round(_pct(sx, 0.05), 2),
        p95_uV=round(_pct(sx, 0.95), 2),
        min_uV=round(sx[0], 2), max_uV=round(sx[-1], 2),
        max_abs_uV=round(max_abs, 2),
        mean_plus_3sigma_uV=round(mean+3*sigma, 2),
        mean_minus_3sigma_uV=round(mean-3*sigma, 2),
        absmean_plus_3sigma_uV=round(abs(mean)+3*sigma, 2),
        mean_ci95_uV=[round(v, 2) for v in mean_ci],
        sigma_ci95_uV=[round(v, 2) for v in sig_ci],
        yield_pass=k_pass, yield_frac=round(k_pass/n, 4),
        yield_wilson_ci95=[round(ylo, 4), round(yhi, 4)],
        margin_to_gate_uV=round(gate_uV-max_abs, 2),
        margin_3sigma_uV=round(gate_uV-(abs(mean)+3*sigma), 2))
    reasons = []
    if n_invalid: reasons.append(f"{n_invalid} invalid/aborted deck(s) counted, not dropped")
    if n < MIN_N: reasons.append(f"n={n} < {MIN_N}")
    if max_abs > gate_uV: reasons.append(f"max|D|={max_abs:.1f} > gate {gate_uV:g}")
    if abs(mean)+3*sigma > gate_uV:
        reasons.append(f"|mean|+3sigma={abs(mean)+3*sigma:.1f} > gate {gate_uV:g}")
    if nominal_uV is not None and abs(nominal_uV) > gate_uV-NOMINAL_MARGIN_UV:
        reasons.append(f"nominal |D|={abs(nominal_uV):.1f} lacks {NOMINAL_MARGIN_UV:g}uV "
                       f"precondition margin (limit {gate_uV-NOMINAL_MARGIN_UV:g})")
    out["reasons"] = reasons
    out["verdict"] = "MC_SCREEN_PASS" if not reasons else "NOT_QUALIFIED"
    out["note"] = ("screen only: n=30 all-pass Wilson95 lower bound ~0.89, "
                   "not production yield / not 3-sigma tail proof")
    return out

def precondition(nominal_by_corner, gate_uV=GATE_UV):
    """Gate BEFORE spending MC decks: every required corner nominal PASS
    with margin. Returns (allowed, per-corner detail)."""
    detail, allowed = {}, True
    for corner, d in nominal_by_corner.items():
        ok = d is not None and abs(d) <= gate_uV-NOMINAL_MARGIN_UV
        detail[corner] = {"D_nominal_uV": d, "margin_uV":
                          (round(gate_uV-abs(d), 1) if d is not None else None),
                          "precondition_pass": bool(ok)}
        allowed = allowed and ok
    return allowed, detail
