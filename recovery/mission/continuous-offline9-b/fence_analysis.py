#!/usr/bin/env python3
"""Offline9-B: B fence disposition analysis. Pure stdlib, 0 ngspice/live/MC.

Reads existing evidence only:
  ../continuous-b-v2-exec/results.json   (Phase A FAIL, 27/177)
  ../continuous-mc-contract/analysis.json (REG C05 MC tt/cold offset stats)
Writes results.json beside this file.

Model [D]: per step j, parity s_j=+1 even/-1 odd, injected series offset v:
  e_j(v) = q_j + s_j*K*(Vos+v) + b_j*(Vos+v)^2 + O(cubic)
  midpoint resid m_j = (e(+d)+e(-d))/2 - e(0) = b_j*d^2
  K_meas,j = s_j*(e(+d)-e(-d))/(2d) = K + s_j*2*b_j*Vos
  q_est,j  = e(0) - s_j*K_meas,j*Vos = q_j - b_j*Vos^2
  => midpoint-induced q error = -m_j*(Vos/d)^2.   (exact within quadratic model)
Parity-K error from gating row-mean K: |K_parity-K_row|*|Vos|
  = |K_even-K_odd|/2 * |Vos|.
"""
import json, math, pathlib, statistics as st

HERE = pathlib.Path(__file__).resolve().parent
MISSION = HERE.parent
BUDGET_UV = 50.0          # pre-existing discrepancy/contribution budget [M proposal]
D_MV = 1.0                 # Phase A injection amplitude
NG = 1.5                   # Voff_sc = NG*Vos_fol [M ratio 1.498-1.501]

def rng_pct(xs):
    return (max(xs) - min(xs)) / st.mean(xs) * 100.0

def vos_gate_fol(mu_legacy, sigma_legacy, k=3.0):
    """|mu|+k*sigma on follower scale (legacy/NG)."""
    return (abs(mu_legacy) + k * sigma_legacy) / NG

def midpoint_q_error_uv(m_uv, vos_mv, d_mv=D_MV):
    return abs(m_uv) * (vos_mv / d_mv) ** 2

def midpoint_allowable_uv(vos_gate_mv, budget=BUDGET_UV, d_mv=D_MV):
    return budget / (vos_gate_mv / d_mv) ** 2

def parity_contrib_uv(k_even, k_odd, vos_mv):
    return abs(k_even - k_odd) / 2.0 * abs(vos_mv)

def chi2_cdf_wh(x, nu):
    """Wilson-Hilferty approx to chi-square CDF (analytic only)."""
    z = ((x / nu) ** (1/3) - (1 - 2/(9*nu))) / math.sqrt(2/(9*nu))
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))

def p_sample_sigma_pass(limit, true_sigma, n=60):
    return chi2_cdf_wh((n-1) * (limit/true_sigma) ** 2, n-1)

def main():
    bv2 = json.loads((MISSION / "continuous-b-v2-exec/results.json").read_text())
    mc = json.loads((MISSION / "continuous-mc-contract/analysis.json").read_text())
    rows = bv2["phaseA_K_rows"]
    tt, cold = mc["rows"]["tt"]["offset_mv"], mc["rows"]["cold"]["offset_mv"]
    gate = {"tt": vos_gate_fol(tt["mean"], tt["sigma_sample"]),
            "cold": vos_gate_fol(cold["mean"], cold["sigma_sample"])}
    gate["hot_assumed_tt_like_P"] = gate["tt"]  # [P] hot MC sigma unmeasured [U]
    corner_of = lambda n: n.rsplit("_", 1)[1]

    out_rows = {}
    for name, r in rows.items():
        kj, mid = r["K_j_uv_per_mv"], r["midpoint_resid_uv"]
        corner = corner_of(name)
        vg = gate[corner] if corner in gate else gate["hot_assumed_tt_like_P"]
        m_max = max(abs(x) for x in mid)
        out_rows[name] = dict(
            K_row=r["K_row_uv_per_mv"], parity_range_pct=r["parity_range_pct"],
            parity_mean_diff_pct=r["parity_mean_diff_pct"],
            within_even_range_pct=rng_pct(kj[0::2]),
            within_odd_range_pct=rng_pct(kj[1::2]),
            midpoint_absmax_uv=m_max, Q_uv=r["Q_direct_Kmeas_uv"],
            vos_fol_mv=r["vos_fol_mv"], vos_gate_mv=vg,
            parity_contrib_at_gate_uv=parity_contrib_uv(r["K_even_mean"], r["K_odd_mean"], vg),
            midpoint_err_at_gate_uv=midpoint_q_error_uv(m_max, vg),
            midpoint_err_at_det_vos_uv=midpoint_q_error_uv(m_max, r["vos_fol_mv"]),
            kdev_contrib_at_gate_uv=abs(r["K_row_uv_per_mv"] - 1000.05) * vg,
            midpoint_allowable_uv=midpoint_allowable_uv(vg),
        )
        o = out_rows[name]
        o["worst_sum_err_at_gate_uv"] = (o["parity_contrib_at_gate_uv"]
            + o["midpoint_err_at_gate_uv"] + o["kdev_contrib_at_gate_uv"] + 5.04)
        o["rss_err_at_gate_uv"] = math.sqrt(o["parity_contrib_at_gate_uv"]**2
            + o["midpoint_err_at_gate_uv"]**2 + o["kdev_contrib_at_gate_uv"]**2 + 5.04**2)

    relax = dict(
        parity_fence_needed_pct=max(r["parity_range_pct"] for r in rows.values()),
        midpoint_fence_needed_uv=max(max(abs(x) for x in r["midpoint_resid_uv"])
                                     for r in rows.values()),
        # what a relaxed dimensionless fence would still allow in gated cold regime:
        parity_7p5pct_contrib_bound_cold_uv=0.075 * 1000.05 / 2 * gate["cold"],
        midpoint_65uv_err_bound_cold_uv=midpoint_q_error_uv(65.0, gate["cold"]),
        midpoint_50uv_err_bound_cold_uv=midpoint_q_error_uv(50.0, gate["cold"]),
    )
    scaling = dict(
        f5_hot_midpoint_pred_d0p5_uv=out_rows["F5_hot"]["midpoint_absmax_uv"] / 4.0,
        f5_hot_midpoint_pred_d0p25_uv=out_rows["F5_hot"]["midpoint_absmax_uv"] / 16.0,
        scaled_fence_d0p5_uv=BUDGET_UV / 4.0,
        k_resolution_tail5uv_d1_pct=2*5.04/2.0/1000.05*100,
        k_resolution_tail5uv_d0p5_pct=2*5.04/1.0/1000.05*100,
        k_resolution_tail5uv_d0p25_pct=2*5.04/0.5/1000.05*100,
    )
    sigma_odds = dict(
        p_tt_sigma_pass_if_true_0p720=p_sample_sigma_pass(0.70, 0.720),
        p_cold_sigma_pass_0p93_if_true_0p954=p_sample_sigma_pass(0.93, 0.954),
        note="[E] Wilson-Hilferty chi2 approx, n=60; tt/cold draws independent [P]",
    )
    sigma_odds["p_both_sigma_pass_E"] = (sigma_odds["p_tt_sigma_pass_if_true_0p720"]
                                         * sigma_odds["p_cold_sigma_pass_0p93_if_true_0p954"])
    caps = dict(
        accept_refuse=0,
        relax_fence_then_phaseB=147,
        redesign_phaseA_prime=10 + 2,          # 10 decks + 2 contingency
        redesign_total_Aprime_plus_B=12 + 147,
        null_primary_total=12 + 19 + 240 + 8,  # A' + det19 + MC 120x2 + contingency8
    )
    result = dict(
        provenance="existing results.json/analysis.json only; 0 ngspice/live/MC/push",
        budget_uv=BUDGET_UV, vos_gate_fol_mv=gate,
        midpoint_allowable_uv={c: midpoint_allowable_uv(gate[c]) for c in ("tt", "cold")},
        rows=out_rows, relax_quantified=relax, vinj_scaling=scaling,
        sigma_odds=sigma_odds, caps=caps,
        phaseA_fail_retained=bv2["phaseA_gate"]["acceptance_failures"],
    )
    (HERE / "results.json").write_text(json.dumps(result, indent=1) + "\n")
    for n, o in out_rows.items():
        print(f"{n:12s} parityRange={o['parity_range_pct']:5.2f}% withinEv/Od="
              f"{o['within_even_range_pct']:.2f}/{o['within_odd_range_pct']:.2f}% "
              f"mid={o['midpoint_absmax_uv']:6.2f}uV Q={o['Q_uv']:8.1f} "
              f"err@VosGate worst={o['worst_sum_err_at_gate_uv']:6.1f} rss={o['rss_err_at_gate_uv']:5.1f}uV")
    print("Vos_gate fol tt/cold mV", round(gate["tt"], 3), round(gate["cold"], 3),
          "| midpoint allowable tt/cold uV",
          round(result["midpoint_allowable_uv"]["tt"], 1),
          round(result["midpoint_allowable_uv"]["cold"], 1))
    print("relax bounds cold: parity7.5% contrib", round(relax["parity_7p5pct_contrib_bound_cold_uv"], 1),
          "uV; midpoint65 err", round(relax["midpoint_65uv_err_bound_cold_uv"], 1), "uV")
    print("sigma odds [E]", {k: round(v, 3) for k, v in sigma_odds.items() if isinstance(v, float)})
    print("caps", caps)
    return result

if __name__ == "__main__":
    main()
