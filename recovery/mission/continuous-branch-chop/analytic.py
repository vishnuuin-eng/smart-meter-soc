#!/usr/bin/env python3
"""Offline analytic model: branch-chop/CDS proposal + flicker reconciliation.
No ngspice, no live sim. Inputs are recorded mission numbers [M] cited in
REPORT.md; everything computed here is [D]/[E]. Run: python3 analytic.py
(writes results.json beside this file)."""
import json, math, os

FS = 819.2e3            # [M] modulator fs
PHI_NS = 534.0          # [M] phi width
CF = 4e-12; CS = 2e-12  # [M] Int1 caps
NG = 2.0                # [M] (Cs+Cd+Cf)/Cf
ND_FLICKER_F1 = 15.908  # uVrms [M] C05 fnoicor=1 (continuous-b-a2-exec)
ND_NONFLICKER = 3.25    # uVrms [E derived, day2-prep]
VOS_SIGMA_MV = 0.565    # [M] F5 tt; C05 raw n=8 sigma 0.787 [M] also reported
K_F1 = 2.8723435655811606e-11  # [M] fitted flicker K, C05 f1 (en^2=K/f approx)
OSR = 128               # [M] ADC_SPEC via offline3-smart register

def sndr_db(vpk_mv, nd_uv):
    return 20*math.log10((vpk_mv*1e-3/math.sqrt(2))/(nd_uv*1e-6))

def nd_budget_uv(vpk_mv, sndr=85.0):
    return (vpk_mv*1e-3/math.sqrt(2))/10**(sndr/20)*1e6

def psd_ratio(nd_a, nd_b): return (nd_a/nd_b)**2

def implied_gm_ratio(psd_obs, s_input):
    """Input W x2: own flicker PSD /2 (area), downstream /(r^2), r=gm ratio.
    psd_obs = 0.5*s + (1-s)/r^2  ->  solve r."""
    denom = psd_obs - 0.5*s_input
    if denom <= 0: return None
    return math.sqrt((1-s_input)/denom)

def cic_db(f, R=OSR, fs=FS, N=3):
    """Normalised sinc^N CIC magnitude response, dB (<=0)."""
    if f == 0: return 0.0
    num = abs(math.sin(math.pi*f*R/fs)); den = R*abs(math.sin(math.pi*f/fs))
    if den == 0: return float('-inf')
    if num == 0: return float('-inf')
    return 20*N*math.log10(num/den)

def cic_min_rejection_db(fchop, half_bw=500.0, n=401):
    """Worst (smallest) rejection over fchop+-half_bw, excluding exact null."""
    vals = []
    for i in range(n):
        f = fchop-half_bw + 2*half_bw*i/(n-1)
        if abs(f-fchop) < 1.0: continue
        vals.append(-cic_db(f))
    return min(vals)

def residual_flicker_nd_uv(fchop, K=K_F1, bw=(25.0, 500.0), kmax=99):
    """Chopping folds flicker PSD S=K/f from odd harmonics of fchop to baseband.
    PSD_res = sum_odd 8/(pi^2 k^2) * K/(k fchop)  [D, square-wave demod,
    both sidebands; white-noise check: sum_odd 8/(pi^2 k^2)=1].
    ND = 2 * sqrt(PSD_res * (f2-f1)) per mission ND convention [M method]."""
    coeff = sum(8.0/(math.pi**2*k**3) for k in range(1, kmax+1, 2))
    psd = coeff*K/fchop
    return 2*math.sqrt(psd*(bw[1]-bw[0]))*1e6

def ripple_leakage_uv(ripple_pk_mv, rejection_db):
    return ripple_pk_mv*1e3*10**(-rejection_db/20)  # square wave rms=pk

def duty_residual_uv(vos_mv, eps):
    """Duty imbalance eps (fraction) -> residual offset 2*eps*Vos [D]."""
    return 2*eps*vos_mv*1e3

def charge_inj_uv(dq_fc, cap_pf=4.0):
    return dq_fc*1e-15/(cap_pf*1e-12)*1e6

def feedthrough_mv(cov_ff, vswing=3.3, cnode_pf=1.0):
    return cov_ff*1e-15*vswing/(cnode_pf*1e-12)*1e3

def ron_tau_ns(ron, cnd_pf=1.0):
    return ron*cnd_pf*1e-12*1e9

def zin_mohm(fchop, cs_pf=2.0):
    return 1.0/(2*fchop*cs_pf*1e-12)/1e6

def clock_power_uw(cgate_pf, fchop, vdd=3.3, nsw=8):
    return nsw*cgate_pf*1e-12*vdd**2*fchop*1e6

def ktc_nd_uv(caz_pf, osr=819.0, T=300.0):
    k = 1.380649e-23
    return math.sqrt(k*T/(caz_pf*1e-12))/math.sqrt(osr)*1e6

def total_nd_uv(*terms): return math.sqrt(sum(t*t for t in terms))

BUDGET = {  # exact deck counts, see REPORT.md section 4
    "p0_attribution_ng": 6,
    "p1a_chop_det_ng": 15+6+4+5,
    "p1b_cds_screen_ng": 6+3,
    "p2_mc_ng": 64+16,
    "p3_qual_ng": 19+6+3+3+2,
    "contingency_ng_inside_cap": 12,
    "behavioural": 18+8+6,
}

def build():
    obs = {"C05": 15.908154793202732, "mirrorx4_Wonly": 15.471278905926601,
           "foldx2_Wonly": 15.252458941238086, "inputx2_Wonly": 10.999354746031237}
    ew = {"C05": 13.69568275773257, "mirrorx4_Wonly": 16.15619566539978,
          "foldx2_Wonly": 14.56360387073798, "inputx2_Wonly": 10.972978810924344}
    r = {}
    r["labels"] = "M=recorded input, D=derived here, E=estimate, P=provisional, U=unknown"
    r["acceptance_unchanged"] = {
        "sndr_db_min_f0_and_f1_201mVpk": 85.0,
        "nd_total_budget_uv": round(nd_budget_uv(201), 3),
        "nd_residual_bare_uv": round(math.sqrt(nd_budget_uv(201)**2-ND_NONFLICKER**2), 3),
        "nd_residual_target_uv_P": 3.5,
        "nd_budget_20mV_uv": round(nd_budget_uv(20), 3),
        "sndr_20mV_if_flicker_removed_db_E": round(sndr_db(20, ND_NONFLICKER), 2),
        "dx_pair_avg_max_uv": 500, "resid_sigma_max_mv": 0.288,
        "note": "20mV FAIL retained, dual-reported, not a pass gate (budget<non-flicker ND)"}
    r["flicker_reconciliation"] = {
        "observed_nd_uv_M": obs, "observed_ew_nv_M": ew,
        "psd_ratio_vs_C05_D": {k: round(psd_ratio(v, obs["C05"]), 4) for k, v in obs.items()},
        "ew_ratio_vs_C05_D": {k: round(ew[k]/ew["C05"], 4) for k in ew},
        "inputx2_implied_gm_ratio_by_input_psd_share_D": {
            str(s): (round(implied_gm_ratio(psd_ratio(obs["inputx2_Wonly"], obs["C05"]), s), 3)
                     if implied_gm_ratio(psd_ratio(obs["inputx2_Wonly"], obs["C05"]), s) else None)
            for s in (0.0, 0.073, 0.25, 0.5, 0.9)},
        "sqrt2_gm_prediction": round(math.sqrt(2), 3),
        "cp006_input_psd_share_D": round((1.77/6.55)**2, 4),
        "wonly_current_source_psd_factor_ideal_D": 1.0,
        "const_WL_area_x4_psd_factor_D": 0.25,
        "mirror_unmodulated_share_ceiling_psd_D": {
            "bare_7p30uv": round((7.30/ND_FLICKER_F1)**2, 4),
            "target_3p5uv": round((3.5/ND_FLICKER_F1)**2, 4)},
        "verdict": "No contradiction: A2 variants are W-only (gm/OP change), CP006 is "
                   "constant-W/L area scaling. W-only fold/mirror scaling is PSD-invariant "
                   "to first order; input Wx2 raises gm_in ~sqrt2 and divides ALL downstream "
                   "noise. Neither A2 row is source attribution. CP006 fold-dominant stands "
                   "for its baseline geometry; C05 shares are U until Phase-0 per-device + "
                   "constant-W/L measurement."}
    r["cic_sinc3_osr128"] = {f"fs/{d}": {
        "fchop_hz": FS/d,
        "rejection_at_tone_db": "null (exact, R=128)" if d in (2, 4, 8) else None,
        "min_rejection_pm500hz_db_D": round(cic_min_rejection_db(FS/d), 1)}
        for d in (2, 4, 8)}
    r["chop_residuals_E"] = {
        f"fs/{d}": {
            "residual_flicker_nd_uv_D": round(residual_flicker_nd_uv(FS/d), 3),
            "ripple_leakage_uv_at_1mVpk_minrej_D": round(
                ripple_leakage_uv(1.0, cic_min_rejection_db(FS/d)), 4),
            "zin_if_sensor_side_Mohm_D": round(zin_mohm(FS/d), 3),
            "clock_power_uw_8sw_0p2pF_E": round(clock_power_uw(0.2, FS/d), 2)}
        for d in (2, 4, 8)}
    r["chop_residuals_E"].update({
        "ripple_pk_mv_1sigma_E": [round(VOS_SIGMA_MV*NG*0.27, 2), round(VOS_SIGMA_MV*NG, 2)],
        "duty_residual_uv_eps_0p1pct_1sigma_D": round(duty_residual_uv(VOS_SIGMA_MV, 0.001), 2),
        "duty_residual_uv_eps_1pct_1sigma_D": round(duty_residual_uv(VOS_SIGMA_MV, 0.01), 2),
        "charge_inj_output_uv_dq_1_5_10fC_D": [round(charge_inj_uv(q), 2) for q in (1, 5, 10)],
        "feedthrough_mv_cov_1_5fF_cnd1pF_D": [round(feedthrough_mv(c), 2) for c in (1, 5)],
        "ron_tau_ns_20_100_300ohm_cnd1pF_D": [round(ron_tau_ns(x), 3) for x in (20, 100, 300)],
        "white_folding_increment_uv_E": [0.3, 1.3],
        "total_nd_scenario_uv_E": {
            "resid3p5_target": round(total_nd_uv(ND_NONFLICKER, 3.5), 2),
            "sndr_resid3p5_db": round(sndr_db(201, total_nd_uv(ND_NONFLICKER, 3.5)), 2),
            "resid7p3_bare": round(total_nd_uv(ND_NONFLICKER, 7.3), 2)}})
    r["cds_residuals_E"] = {
        "ktc_nd_uv_caz_1_2_4pF_D": [round(ktc_nd_uv(c), 2) for c in (1, 2, 4)],
        "static_inj_offset_mv_dq1fC_caz2pF_D": round(charge_inj_uv(1, 2.0)/1000, 3),
        "az_ios_fail_retained_M": "dxmax 415186uV tt Caz2pF; output-hold 863960uV; "
                                  "excluded from this proposal, CDS-embedded/ping-pong only"}
    r["ppa_E"] = {
        "chop_area_kum2_int1_x3": [1, 3], "chop_area_kum2_all6": [2, 6],
        "cds_pingpong_area_mm2_all6": [0.03, 0.05],
        "cds_caz2pf_area_kum2_all6": 9,
        "power_delta_pct_afe": [1, 3],
        "note": "vs 0.33mm2 keepout, AFE roll-up 0.31-0.42mm2: no fit claim"}
    r["budget_exact"] = {**BUDGET,
        "ngspice_cap_total": sum(v for k, v in BUDGET.items() if k.endswith("_ng") or "contingency" in k),
        "behavioural_cap_total": BUDGET["behavioural"],
        "wall_cap_h_P": 6,
        "unspent_expires": True, "carryover": False}
    r["status"] = ("PROPOSAL ONLY, offline, no live sim spent. AZ IOS FAIL retained. "
                   "fnoicor=1 + 20mV FAIL retained. Adoption/architecture HOLD, "
                   "freeze invalidation on any implementation.")
    return r

if __name__ == "__main__":
    out = build()
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(path, "w") as fh: json.dump(out, fh, indent=1)
    print(json.dumps(out, indent=1))
