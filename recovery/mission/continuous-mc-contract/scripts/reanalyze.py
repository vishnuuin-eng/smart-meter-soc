#!/usr/bin/env python3
"""Offline reanalysis of continuous-reg-cold-exec/results.json ONLY.
0 ngspice invocations. No live/MC runs. Writes ../analysis.json.
Extraction under study (cold.py sc_combined):
  dx_err_uv = [(|dx|-0.2)*1e6 for dx in dx[3:]]  (8 alternating steps)
  dx_err_absmax_uv = max |dx_err_uv|
  offset_mv = (vout_follower - 1.65)*1e3
"""
import json, math, os, statistics as st
import numpy as np
from scipy import stats, optimize

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
SRC = os.path.join(os.path.dirname(OUT), "continuous-reg-cold-exec", "results.json")
R = json.load(open(SRC))

def summ(x):
    x = list(x); n = len(x)
    return dict(n=n, mean=float(np.mean(x)), sigma_sample=float(st.stdev(x)) if n > 1 else 0.0,
                sigma_pop=float(np.std(x)), min=float(np.min(x)), max=float(np.max(x)),
                median=float(np.median(x)),
                p90=float(np.percentile(x, 90)), p95=float(np.percentile(x, 95)))

def regress(x, y):
    """y = a + k x ; also through-origin y = k0 x. Residual stats for both."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    k, a = np.polyfit(x, y, 1)
    resid = y - (a + k * x)
    k0 = float(x @ y / (x @ x)); resid0 = y - k0 * x
    ss_res = float(resid @ resid); ss_tot = float(((y - y.mean()) ** 2).sum())
    return dict(slope_uv_per_mv=float(k), intercept_uv=float(a),
                r=float(np.corrcoef(x, y)[0, 1]), r2=1 - ss_res / ss_tot,
                resid=summ(resid), resid_abs=summ(np.abs(resid)),
                resid_rms_uv=float(np.sqrt(np.mean(resid ** 2))),
                through_origin_k_uv_per_mv=k0,
                resid0=summ(resid0), resid0_abs=summ(np.abs(resid0)),
                resid0_rms_uv=float(np.sqrt(np.mean(resid0 ** 2))),
                # offset-removed dxmax estimate using fitted model: resid + intercept-free baseline
                dxmax_minus_k_abs_offset=summ(y - k * x))

def folded(mu, sigma):
    """E|V|, sd|V| for V~N(mu,sigma) (folded normal)."""
    if sigma <= 0:
        return abs(mu), 0.0
    a = mu / sigma
    e = sigma * math.sqrt(2 / math.pi) * math.exp(-a * a / 2) + mu * (2 * stats.norm.cdf(a) - 1)
    var = mu * mu + sigma * sigma - e * e
    return e, math.sqrt(max(var, 0.0))

def dx_moments(mu, sigma, k, a):
    e, s = folded(mu, sigma)
    mean = a + k * e; sd = k * s
    return dict(mu_mv=mu, sigma_mv=sigma, e_abs_offset_mv=e, sd_abs_offset_mv=s,
                dx_mean_uv=mean, dx_sigma_uv=sd, dx_mean_plus_3sigma_uv=mean + 3 * sd,
                p_dx_gt_500=float(1 - (stats.norm.cdf((500 - a) / k, mu, sigma)
                                        - stats.norm.cdf(-(500 - a) / k, mu, sigma))),
                expected_count_gt_500_of_60=60 * float(
                    1 - (stats.norm.cdf((500 - a) / k, mu, sigma)
                         - stats.norm.cdf(-(500 - a) / k, mu, sigma))))

def sigma_needed_mean3s(mu, k, a, limit=500.0):
    f = lambda s: dx_moments(mu, s, k, a)["dx_mean_plus_3sigma_uv"] - limit
    if f(1e-9) > 0:
        return None  # even sigma->0 fails (systematic |mu| alone)
    return float(optimize.brentq(f, 1e-9, 5.0))

def sigma_needed_max60(mu, k, a, limit=500.0, p_all_pass=0.5, n=60):
    """sigma s.t. P(all n draws dx<=limit)=p_all_pass, dx=a+k|Vos|."""
    t = (limit - a) / k
    def p(s):
        q = stats.norm.cdf(t, mu, s) - stats.norm.cdf(-t, mu, s)
        return q ** n - p_all_pass
    if p(1e-9) < 0:
        return None
    return float(optimize.brentq(p, 1e-9, 5.0))

def expected_max_dx(mu, sigma, k, a, n=60, draws=400000, seed=20261222):
    """Analytic (statistical) simulation only -- not a circuit simulation."""
    rng = np.random.default_rng(seed)
    v = rng.normal(mu, sigma, size=(draws // n, n))
    dx = a + k * np.abs(v)
    mx = dx.max(axis=1)
    return dict(expected_max60_uv=float(mx.mean()), median_max60_uv=float(np.median(mx)),
                p10_max60_uv=float(np.percentile(mx, 10)), p90_max60_uv=float(np.percentile(mx, 90)),
                p_max60_le_500=float(np.mean(mx <= 500)),
                p_mean_plus_3s_le_500=float(np.mean(dx.mean(axis=1) + 3 * dx.std(axis=1, ddof=1) <= 500)))

def sigma_ci(s, n, conf=0.95):
    df = n - 1; alpha = 1 - conf
    lo = s * math.sqrt(df / stats.chi2.ppf(1 - alpha / 2, df))
    hi = s * math.sqrt(df / stats.chi2.ppf(alpha / 2, df))
    return [float(lo), float(hi)]

rows = {}
for row in ("tt", "cold"):
    d = R["phase4_mc"][row]
    draws = [d[f"draw{i:02d}"] for i in range(60)]
    off = np.array([x["offset_mv"] for x in draws])
    dxmax = np.array([x["dx_err_absmax_uv"] for x in draws])
    nb = np.array([x["nb_cascn_v"] for x in draws]) * 1e3
    # signed dx_err structure: 8 alternating steps per draw
    dxerr = np.array([x["dx_err_uv"] for x in draws])          # 60x8, signs alternate
    # step parity: even-index steps are one direction, odd the other (signs in data)
    even = dxerr[:, 0::2]; odd = dxerr[:, 1::2]
    # per-draw asymmetry (even+odd)/2 cancels offset term if it flips with step sign
    asym = (even.mean(axis=1) + odd.mean(axis=1)) / 2
    # per-draw mean |dx_err| and spread across the 8 steps (settling drift within deck)
    step_spread = dxerr.max(axis=1) - dxerr.min(axis=1)  # ~2*k|off| dominated, reported for completeness
    reg = regress(np.abs(off), dxmax)
    # signed fit: dx_err_j vs sign_j*offset ; sign_j = sign of ideal step (+1 even? use data sign pattern of draw with large offset)
    signs = np.sign(dxerr[np.argmax(np.abs(off))])
    xs = (signs[None, :] * off[:, None]).ravel(); ys = dxerr.ravel()
    ks, a_s = np.polyfit(xs, ys, 1); resid_s = ys - (a_s + ks * xs)
    rows[row] = dict(
        offset_mv=summ(off), abs_offset_mv=summ(np.abs(off)),
        dxmax_uv=summ(dxmax), dxmax_mean_plus_3sigma_uv=float(dxmax.mean() + 3 * st.stdev(dxmax)),
        count_dxmax_gt_500=int((dxmax > 500).sum()),
        nb_mv=summ(nb),
        corr_abs_offset_dxmax=float(np.corrcoef(np.abs(off), dxmax)[0, 1]),
        corr_nb_dxmax=float(np.corrcoef(nb, dxmax)[0, 1]),
        corr_offset_dxmax_signed=float(np.corrcoef(off, dxmax)[0, 1]),
        regression_dxmax_on_abs_offset=reg,
        signed_dxerr_fit=dict(slope_uv_per_mv=float(ks), intercept_uv=float(a_s),
                              resid_rms_uv=float(np.sqrt(np.mean(resid_s ** 2))),
                              resid_abs=summ(np.abs(resid_s)), step_signs=[float(s) for s in signs]),
        per_draw_asymmetry_uv=summ(asym),
        dxerr_all_steps=summ(dxerr.ravel()),
        offset_sigma_ci95_mv=sigma_ci(st.stdev(off), 60, 0.95),
        offset_sigma_ci90_mv=sigma_ci(st.stdev(off), 60, 0.90),
        dxmax_sigma_ci95_uv=sigma_ci(st.stdev(dxmax), 60, 0.95),
    )

cold, tt = rows["cold"], rows["tt"]
kc, ac = cold["regression_dxmax_on_abs_offset"]["slope_uv_per_mv"], cold["regression_dxmax_on_abs_offset"]["intercept_uv"]
kt, at = tt["regression_dxmax_on_abs_offset"]["slope_uv_per_mv"], tt["regression_dxmax_on_abs_offset"]["intercept_uv"]
mu_c, s_c = cold["offset_mv"]["mean"], cold["offset_mv"]["sigma_sample"]
mu_t, s_t = tt["offset_mv"]["mean"], tt["offset_mv"]["sigma_sample"]

analytic = dict(
    cold_model=dict(k_uv_per_mv=kc, a_uv=ac, mu_mv=mu_c, sigma_mv=s_c),
    tt_model=dict(k_uv_per_mv=kt, a_uv=at, mu_mv=mu_t, sigma_mv=s_t),
    folded_prediction_cold_observed=dx_moments(mu_c, s_c, kc, ac),
    folded_prediction_tt_observed=dx_moments(mu_t, s_t, kt, at),
    expected_max_cold_observed=expected_max_dx(mu_c, s_c, kc, ac),
    expected_max_tt_observed=expected_max_dx(mu_t, s_t, kt, at),
    # what sigma would be needed, cold row (the gated SC row)
    sigma_needed_cold=dict(
        mean_plus_3sigma_le_500_mu_as_observed=sigma_needed_mean3s(mu_c, kc, ac),
        mean_plus_3sigma_le_500_mu_zero=sigma_needed_mean3s(0.0, kc, ac),
        mean_plus_3sigma_le_450_mu_as_observed=sigma_needed_mean3s(mu_c, kc, ac, 450.0),
        mean_plus_3sigma_le_450_mu_zero=sigma_needed_mean3s(0.0, kc, ac, 450.0),
        max60_p_all_pass_50_mu_as_observed=sigma_needed_max60(mu_c, kc, ac, p_all_pass=0.5),
        max60_p_all_pass_90_mu_as_observed=sigma_needed_max60(mu_c, kc, ac, p_all_pass=0.9),
        max60_p_all_pass_50_mu_zero=sigma_needed_max60(0.0, kc, ac, p_all_pass=0.5),
        max60_p_all_pass_90_mu_zero=sigma_needed_max60(0.0, kc, ac, p_all_pass=0.9),
        dx_at_sigma_zero_mu_as_observed_uv=ac + kc * abs(mu_c),
        headroom_at_sigma_zero_uv=500 - (ac + kc * abs(mu_c)),
    ),
    sigma_needed_tt_row_for_reference=dict(
        mean_plus_3sigma_le_500_mu_as_observed=sigma_needed_mean3s(mu_t, kt, at),
        max60_p_all_pass_50_mu_as_observed=sigma_needed_max60(mu_t, kt, at, p_all_pass=0.5),
    ),
    # if tt sigma exactly met spec 0.70 and cold/tt sigma ratio stayed as observed
    at_tt_sigma_spec_0p70=dict(
        cold_sigma_scaled_mv=0.70 * s_c / s_t,
        cold_prediction=dx_moments(mu_c, 0.70 * s_c / s_t, kc, ac),
        tt_prediction=dx_moments(mu_t, 0.70, kt, at),
        expected_max_cold=expected_max_dx(mu_c, 0.70 * s_c / s_t, kc, ac),
    ),
    # tt sigma implied by cold sigma_needed under observed cold/tt ratio
    tt_sigma_implied_by_cold_need=dict(
        ratio_cold_over_tt=s_c / s_t,
        for_mean3s_mu_as_observed=sigma_needed_mean3s(mu_c, kc, ac) / (s_c / s_t),
        for_mean3s_mu_zero=sigma_needed_mean3s(0.0, kc, ac) / (s_c / s_t),
    ),
    # sample-sigma uncertainty, tt 0.720 vs 0.70
    tt_sigma_test=dict(
        s_mv=s_t, n=60, limit_mv=0.70,
        chi2_stat=float(59 * s_t ** 2 / 0.70 ** 2),
        p_value_sigma_gt_limit=float(1 - stats.chi2.cdf(59 * s_t ** 2 / 0.70 ** 2, 59)),
        ci95_mv=sigma_ci(s_t, 60, 0.95), ci90_mv=sigma_ci(s_t, 60, 0.90),
        rel_halfwidth_ci95=float((sigma_ci(s_t, 60)[1] - sigma_ci(s_t, 60)[0]) / 2 / s_t),
        # n needed for 95% CI half-width < |s-0.70|/s (resolve the observed margin)
        n_to_resolve_observed_margin=int(math.ceil(1.96 ** 2 / (2 * ((s_t - 0.70) / s_t) ** 2))),
        ci95_halfwidth_rel_by_n={str(n): float(1.96 / math.sqrt(2 * (n - 1))) for n in (60, 120, 200, 240, 500, 1000)},
        p_sample_sigma_le_0p70_if_true_sigma_0p70_n60=float(stats.chi2.cdf(59, 59)),
        p_sample_sigma_le_0p70_if_true_sigma_0p72_n60=float(stats.chi2.cdf(59 * 0.70 ** 2 / 0.72 ** 2, 59)),
        p_sample_sigma_le_0p70_if_true_sigma_0p72_n240=float(stats.chi2.cdf(239 * 0.70 ** 2 / 0.72 ** 2, 239)),
        p_sample_sigma_le_0p70_if_true_sigma_0p65_n60=float(stats.chi2.cdf(59 * 0.70 ** 2 / 0.65 ** 2, 59)),
    ),
    # contract inconsistency: 500uV in offset units
    contract_in_offset_units=dict(
        cold_500uv_as_abs_offset_mv=(500 - ac) / kc,
        tt_500uv_as_abs_offset_mv=(500 - at) / kt,
        cold_500uv_in_cold_sigma=((500 - ac) / kc) / s_c,
        mean_plus_3sigma_limit_as_sigma_multiple_mu_zero=500 / (kc * (math.sqrt(2 / math.pi)
            + 3 * math.sqrt(1 - 2 / math.pi))),
    ),
    # larger-n behaviour under observed cold distribution
    larger_n_cold={str(n): expected_max_dx(mu_c, s_c, kc, ac, n=n) for n in (60, 120, 200, 500)},
    # relaxation arithmetic (option C)
    relaxation_needed=dict(
        cold_sc_limit_for_mean_plus_3sigma_observed_uv=cold["dxmax_mean_plus_3sigma_uv"],
        cold_sc_limit_for_max60_observed_uv=cold["dxmax_uv"]["max"],
        factor_vs_500_mean3s=cold["dxmax_mean_plus_3sigma_uv"] / 500,
        factor_vs_500_max60=cold["dxmax_uv"]["max"] / 500,
        tt_sigma_limit_to_pass_observed_mv=s_t,
        tt_sigma_relaxation_pct=(s_t / 0.70 - 1) * 100,
    ),
    # Pelgrom area scaling (option A): sigma ~ 1/sqrt(area) for dominant matched devices
    pelgrom=dict(
        input_pair_gate_area_um2_per_ota=2 * 130 * 1.8,
        c05_area_um2=5337, area_cap_um2=5400, headroom_um2=5400 - 5337,
        sigma_reduction_factor_needed_cold_mu_as_obs=s_c / sigma_needed_mean3s(mu_c, kc, ac),
        area_factor_needed_cold_mu_as_obs=(s_c / sigma_needed_mean3s(mu_c, kc, ac)) ** 2,
        sigma_reduction_factor_needed_cold_mu_zero=s_c / sigma_needed_mean3s(0.0, kc, ac),
        area_factor_needed_cold_mu_zero=(s_c / sigma_needed_mean3s(0.0, kc, ac)) ** 2,
        sigma_after_input_pair_x2_cold_mv=s_c / math.sqrt(2),
        sigma_after_input_pair_x4_cold_mv=s_c / 2,
        area_after_input_pair_x2_um2=5337 + 2 * 130 * 1.8,
        area_after_input_pair_x4_um2=5337 + 3 * 2 * 130 * 1.8,
        cold_prediction_input_x2=dx_moments(mu_c, s_c / math.sqrt(2), kc, ac),
        cold_prediction_input_x4_mu_zero=dx_moments(0.0, s_c / 2, kc, ac),
    ),
)

analytic["trim_and_az_targets"] = dict(
    cold_offset_mu_pm_3sigma_mv=[mu_c - 3 * s_c, mu_c + 3 * s_c],
    tt_to_cold_mean_shift_mv=mu_c - mu_t,
    sigma_needed_if_trimmed_at_tt_then_cold_mu_shift_only=sigma_needed_mean3s(mu_c - mu_t, kc, ac),
    dx_at_sigma_zero_if_cold_mu_shift_only_uv=ac + kc * abs(mu_c - mu_t),
    # uniform residual after ideal trim: sigma = step/sqrt(12)
    trim_step_for_residual_sigma_0p076_mv=0.0761 * math.sqrt(12),
    trim_step_for_residual_sigma_0p288_mv=0.2879 * math.sqrt(12),
    trim_codes_range_5p72mv_step_0p264mv=math.ceil(6 * s_c / (0.0761 * math.sqrt(12))),
    az_residual_sigma_target_mu_removed_mv=sigma_needed_mean3s(0.0, kc, ac),
    az_residual_sigma_target_mu_as_observed_mv=sigma_needed_mean3s(mu_c, kc, ac),
)
analytic["adc_offset_impact"] = dict(
    tt_sigma_mv=s_t, tt_3sigma_mv=3 * s_t, cold_mean_mv=mu_c, cold_sigma_mv=s_c,
    sigma_as_pct_of_201mv_pk=s_t / 201 * 100, three_sigma_as_pct_of_201mv_pk=3 * s_t / 201 * 100,
    sigma_dbfs_201mv=20 * math.log10(s_t / 201),
    cold_mean_shift_as_pct_of_201mv_pk=abs(mu_c - mu_t) / 201 * 100,
)

# deterministic anchors: dxmax vs |offset| across variants/rows in existing data
anchors = []
for arm in ("C05", "W135", "W150", "W180", "T1", "CLAMP"):
    for key, v in R["phase1_screen"][arm]["sc"].items():
        anchors.append(dict(source=f"phase1 {arm} {key}", offset_mv=v["offset_mv"],
                            dxmax_uv=v["dx_err_absmax_uv"]))
for key, v in R["phase2_controls"].items():
    if "dx_err_absmax_uv" in v:
        anchors.append(dict(source=f"phase2 {key}", offset_mv=v["offset_mv"],
                            dxmax_uv=v["dx_err_absmax_uv"]))
for a_ in anchors:
    a_["dxmax_per_abs_offset_uv_per_mv"] = (a_["dxmax_uv"] / abs(a_["offset_mv"])
                                            if abs(a_["offset_mv"]) > 0.05 else None)
    a_["predicted_cold_model_uv"] = ac + kc * abs(a_["offset_mv"])
    a_["resid_vs_cold_model_uv"] = a_["dxmax_uv"] - a_["predicted_cold_model_uv"]

out = dict(
    provenance=dict(source="continuous-reg-cold-exec/results.json (existing data only)",
                    ngspice_invocations=0, live_runs=0, mc_runs=0, adoption="HOLD",
                    extraction="dx_err=(|dx|-0.2)*1e6 over dx[3:]; dxmax=max|dx_err|; "
                               "offset=(vout_follower-1.65)*1e3 mV",
                    gate_g3=R["gate_g3"]["fail_rows"], ledger=R["ledger_count"],
                    c05=dict(cold_sc_uv=432.50820836454596, power_tt_mw=0.4943631, area_um2=5337)),
    rows=rows, analytic=analytic, deterministic_anchors=anchors,
)
json.dump(out, open(os.path.join(OUT, "analysis.json"), "w"), indent=1)
print(json.dumps(dict(
    tt={k: rows["tt"][k] for k in ("offset_mv", "dxmax_uv", "count_dxmax_gt_500",
                                   "corr_abs_offset_dxmax", "corr_nb_dxmax")},
    cold={k: rows["cold"][k] for k in ("offset_mv", "dxmax_uv", "count_dxmax_gt_500",
                                       "corr_abs_offset_dxmax", "corr_nb_dxmax")},
    reg_tt=rows["tt"]["regression_dxmax_on_abs_offset"],
    reg_cold=rows["cold"]["regression_dxmax_on_abs_offset"],
    signed_tt=rows["tt"]["signed_dxerr_fit"], signed_cold=rows["cold"]["signed_dxerr_fit"],
    asym_tt=rows["tt"]["per_draw_asymmetry_uv"], asym_cold=rows["cold"]["per_draw_asymmetry_uv"],
    analytic=analytic), indent=1))
