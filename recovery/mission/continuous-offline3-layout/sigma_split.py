#!/usr/bin/env python3
"""Offline sigma variance-split extraction from EXISTING MC output files.

No simulation / ngspice / MC is run. Inputs (read-only):
  ../continuous-reg-cold-exec/results.json   (per-draw offset_mv, n=60+60)
  ../continuous-reg-cold-exec/logs/p4_C05_mc_{tt,cold}_drawNN.log
      ngspice `show all` OP dump per draw: per-device delvto, mulu0, gm, id.

Method: OLS of offset_mv on grouped differential mismatch features
(pair delvto difference, pair mulu0 difference x1000) for
input / fold / n-cascode / p-mirror-cascode / p-mirror-source.
Variance share_i = beta_i * cov(x_i, y_hat) / var(y)  (sums to R^2,
allocates covariance terms; raw var(beta_i x_i)/var(y) also reported).
Jackknife (leave-one-out) SEs for betas/shares; LOO predictive R^2.
Also: baseline-record swing arithmetic (R0 variants, offline2 numbers).
"""
from __future__ import annotations
import json, math, re, statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "continuous-reg-cold-exec"
PAIRS = [("input", "xmp1", "xmp2"), ("fold", "xmnf1", "xmnf2"),
         ("ncasc", "xmnc1", "xmnc2"), ("pmirr_casc", "xmpc1", "xmpc2"),
         ("pmirr_src", "xmpref", "xmpout")]
FEATURES = [f"{n}_{k}" for n, _, _ in PAIRS for k in ("dV", "dmu")]

def parse_log(path: Path) -> dict:
    devs, cur = {}, None
    for line in path.read_text(errors="ignore").splitlines():
        m = re.match(r"\s*device\s+(.*)", line)
        if m:
            cur = m.group(1).split()
            for d in cur:
                devs.setdefault(d, {})
            continue
        m = re.match(r"\s*(delvto|mulu0|gm|id|w|l|m)\s+(.*)", line)
        if m and cur:
            vals = m.group(2).split()
            if len(vals) == len(cur):
                for d, v in zip(cur, vals):
                    try:
                        devs[d][m.group(1)] = float(v)
                    except ValueError:
                        pass
    return {d: v for d, v in devs.items() if d.startswith("m.")}

def load(cond: str):
    res = json.loads((SRC / "results.json").read_text())
    rows, y = [], []
    for i in range(60):
        rows.append(parse_log(SRC / "logs" / f"p4_C05_mc_{cond}_draw{i:02d}.log"))
        y.append(res["phase4_mc"][cond][f"draw{i:02d}"]["offset_mv"])
    X = []
    for name, a, b in PAIRS:
        X.append([(r[f"m.xota.{a}.m0"]["delvto"] - r[f"m.xota.{b}.m0"]["delvto"]) * 1e3
                  for r in rows])                                   # mV
        X.append([(r[f"m.xota.{a}.m0"]["mulu0"] - r[f"m.xota.{b}.m0"]["mulu0"]) * 1e3
                  for r in rows])                                   # per-mille
    gm = {d: statistics.mean([r[d]["gm"] for r in rows]) * 1e6
          for d in sorted(rows[0])}                                 # uS
    return X, y, gm, rows

def ols(X, y):
    """X: feature columns (no intercept); returns [const, *betas]."""
    cols = [[1.0] * len(y)] + X
    n = len(cols)
    A = [[sum(cols[i][k] * cols[j][k] for k in range(len(y))) for j in range(n)]
         for i in range(n)]
    b = [sum(cols[i][k] * y[k] for k in range(len(y))) for i in range(n)]
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                for cc in range(c, n + 1):
                    M[r][cc] -= f * M[c][cc]
    return [M[i][n] / M[i][i] for i in range(n)]

def cov(x, z):
    mx, mz = statistics.mean(x), statistics.mean(z)
    return sum((a - mx) * (b - mz) for a, b in zip(x, z)) / (len(x) - 1)

def analyse(cond: str) -> dict:
    X, y, gm, _ = load(cond)
    beta = ols(X, y)
    yhat = [beta[0] + sum(beta[j + 1] * X[j][k] for j in range(len(X)))
            for k in range(len(y))]
    resid = [y[k] - yhat[k] for k in range(len(y))]
    vy = statistics.variance(y)
    shares = {FEATURES[j]: beta[j + 1] * cov(X[j], yhat) / vy
              for j in range(len(X))}
    raw = {FEATURES[j]: statistics.variance([beta[j + 1] * v for v in X[j]]) / vy
           for j in range(len(X))}
    groups = {}
    for name, _, _ in PAIRS:
        groups[name] = shares[f"{name}_dV"] + shares[f"{name}_dmu"]
    # Population estimate: mismatch draws are independent across devices,
    # so E[alloc share] = raw var share; normalise raw group vars to 1.
    raw_group = {name: raw[f"{name}_dV"] + raw[f"{name}_dmu"]
                 for name, _, _ in PAIRS}
    tot = sum(raw_group.values())
    norm_group = {k: v / tot for k, v in raw_group.items()}
    # jackknife SEs + LOO predictive R2
    jk_beta, jk_group, loo_resid = [], [], []
    for k in range(len(y)):
        Xk = [[v for i, v in enumerate(col) if i != k] for col in X]
        yk = [v for i, v in enumerate(y) if i != k]
        bk = ols(Xk, yk)
        jk_beta.append(bk)
        yhk = [bk[0] + sum(bk[j + 1] * Xk[j][i] for j in range(len(X)))
               for i in range(len(yk))]
        vyk = statistics.variance(yk)
        jk_group.append({name: sum(bk[FEATURES.index(f"{name}_{t}") + 1] *
                                   cov(Xk[FEATURES.index(f"{name}_{t}")], yhk) / vyk
                                   for t in ("dV", "dmu"))
                         for name, _, _ in PAIRS})
        loo_resid.append(y[k] - (bk[0] + sum(bk[j + 1] * X[j][k]
                                             for j in range(len(X)))))
    def jk_se(vals):
        m = statistics.mean(vals)
        return math.sqrt((len(vals) - 1) / len(vals) *
                         sum((v - m) ** 2 for v in vals))
    return dict(
        cond=cond, n=len(y), offset_mean_mv=statistics.mean(y),
        offset_sigma_mv=statistics.stdev(y), const_mv=beta[0],
        beta=dict(zip(FEATURES, beta[1:])),
        beta_jk_se={FEATURES[j]: jk_se([b[j + 1] for b in jk_beta])
                    for j in range(len(X))},
        feature_sd={FEATURES[j]: statistics.stdev(X[j]) for j in range(len(X))},
        share=shares, share_raw_var=raw, group_share=groups,
        group_share_norm_raw=norm_group, raw_var_sum=tot,
        group_share_jk_se={name: jk_se([g[name] for g in jk_group])
                           for name, _, _ in PAIRS},
        resid_sigma_mv=statistics.stdev(resid),
        r2=1 - statistics.variance(resid) / vy,
        loo_r2=1 - statistics.variance(loo_resid) / vy,
        gm_us=gm)

def wl_factor_input_only(f_var: float, sig_now: float, sig_target: float):
    """WL multiplier scaling ONLY a contributor with variance fraction f."""
    den = (sig_target / sig_now) ** 2 - (1.0 - f_var)
    return None if den <= 0 else f_var / den

def wl_factor_group(f_var: float, sig_now: float, sig_target: float):
    """Same, scaling a set of contributors jointly (fraction f_var)."""
    return wl_factor_input_only(f_var, sig_now, sig_target)

# --- baseline-record swing arithmetic (offline2 R0, k um2) ---
R0_NOMINAL, KEEPOUT, USABLE = 396.89, 330.0, 297.0
def baseline_variants():
    """(label, delta_lo, delta_hi) vs R0 nominal; totals/gaps derived."""
    rows = [
        ("A overlap 46.5% of routing (stated-mid reading)", -36.89, -36.89),
        ("B routing 13.4% of subtotal (stated-mid reading)", -36.89, -36.89),
        ("C subtotal 288.0 correlated-low (stated-mid reading)", -36.89, -36.89),
        ("OVL-25", -19.84, -19.84), ("OVL-45", -35.72, -35.72),
        ("OVL-50 (ceiling-strained)", -39.69, -39.69),
        ("F5 pair ppolyf_u_1k EXCLUDED from bias row", 4.0, 8.0),
        ("F5 pair 350ohm/sq EXCLUDED from bias row", 25.0, 50.0),
        ("REG replica incr EXCLUDED (+633um2 gate)", 1.6, 2.5),
        ("C05 delta vs F5 if not in bias row (+863um2 gate)", 2.2, 3.5),
    ]
    return [dict(label=l, delta=(lo, hi),
                 total=(R0_NOMINAL + lo, R0_NOMINAL + hi),
                 gap_keepout=(R0_NOMINAL + lo - KEEPOUT,
                              R0_NOMINAL + hi - KEEPOUT))
            for l, lo, hi in rows]

if __name__ == "__main__":
    out = {c: analyse(c) for c in ("tt", "cold")}
    out["baseline_variants"] = baseline_variants()
    (HERE / "results.json").write_text(json.dumps(out, indent=1) + "\n")
    for c in ("tt", "cold"):
        a = out[c]
        print(c, f"sigma={a['offset_sigma_mv']:.4f} const={a['const_mv']:.4f} "
              f"R2={a['r2']:.5f} LOO_R2={a['loo_r2']:.5f} "
              f"resid={a['resid_sigma_mv']*1000:.1f}uV")
        for name, _, _ in PAIRS:
            print(f"  {name:12s} share={a['group_share'][name]*100:6.2f}% "
                  f"+/-{a['group_share_jk_se'][name]*100:.2f}pt  "
                  f"beta_dV={a['beta'][name+'_dV']:+.3f} "
                  f"beta_dmu={a['beta'][name+'_dmu']:+.3f} "
                  f"sd_dV={a['feature_sd'][name+'_dV']:.3f}mV")
