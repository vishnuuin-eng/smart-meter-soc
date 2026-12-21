#!/usr/bin/env python3
"""Offline analytic contracts: bandgap (C3-3) + comparator (C3-2).

No ngspice, no live data, no adoption. Measured [M] inputs are copied from
continuous-prep/C3_BANDGAP_CONTRACT.md and C3_COMPARATOR_CONTRACT.md only.
Everything derived is [E] arithmetic/model and labelled as such; unknowns
abstain (AbstainError) instead of being invented.
"""
import json
import math
import os
from statistics import NormalDist

K_OVER_Q = 8.617333262e-5  # V/K, exact SI k/q
_NORM = NormalDist()

# --- measured [M] inputs from contracts ---
VREF_TT = 1.2162           # V [M]
TC_MEASURED_PPM = 29.0     # +/- ppm/K -40..85C all corners [M]
LINE_MV_PER_V = 17.0       # mV/V [M]
R1_LEN_UM, R2_LEN_UM = 114.0, 1072.0   # ppolyf_u lengths, W=4 [M]
PNP_RATIO = 8.0            # Q1x1 vs Q2x8 [M]
DELAY_NS = {"ss": (253.3, 237.1), "tt": (86.5, 80.7), "ff": (40.3, 36.3)}  # @5mV,@20mV [M Day-2]
EN_BUDGET_NS = 381.0       # [M]
SIGMA_OFFSET_MV = 0.72     # probit sigma, offset-class [M] -- NOT noise
CF2_F = 1e-12              # Int2 feedback cap [M]
RESIDUAL_BUDGET_UV = 500.0 # Int2 residual acceptance [M]
RESIDUAL_F5_MAX_UV = 84.0  # Day-2 F5 max [M]
ENERGY_PJ = 22.0           # per decision tt [M]


class AbstainError(ValueError):
    """Raised when an input is missing/NaN/non-physical: abstain, don't invent."""


def _check(x, name, positive=False, nonnegative=False):
    if x is None or isinstance(x, bool) or not isinstance(x, (int, float)):
        raise AbstainError(f"ABSTAIN: {name} missing/not numeric")
    if math.isnan(x) or math.isinf(x):
        raise AbstainError(f"ABSTAIN: {name} is NaN/inf")
    if positive and x <= 0:
        raise AbstainError(f"ABSTAIN: {name} must be > 0, got {x}")
    if nonnegative and x < 0:
        raise AbstainError(f"ABSTAIN: {name} must be >= 0, got {x}")
    return float(x)


# ============================ BANDGAP ============================

def delta_veb(t_k, ratio=PNP_RATIO):
    """DeltaVeb = (kT/q) ln(ratio) for 1:8 PNP [M geometry, E arithmetic]."""
    t_k = _check(t_k, "T", positive=True)
    ratio = _check(ratio, "ratio", positive=True)
    return K_OVER_Q * t_k * math.log(ratio)


def brokaw_decomposition(t_k=300.0, coeff=1.0, vref=VREF_TT):
    """Vref = Veb + coeff*(R2/R1)*DeltaVeb. Contract: exact coeff from deck
    at execution [U here], so coeff=1 is an ASSUMPTION and Veb is implied,
    not measured."""
    t_k = _check(t_k, "T", positive=True)
    coeff = _check(coeff, "coeff", positive=True)
    vref = _check(vref, "vref", positive=True)
    ratio = R2_LEN_UM / R1_LEN_UM
    ptat = coeff * ratio * delta_veb(t_k)
    return {
        "t_k": t_k, "r2_over_r1": ratio, "delta_veb_v": delta_veb(t_k),
        "coeff": coeff, "ptat_term_v": ptat, "implied_veb_v": vref - ptat,
        "vref_v": vref,
        "coefficient_status": "coeff=1 assumed [E]; exact Brokaw coefficient "
                              "from deck at execution [U]; implied Veb is derived, not measured",
    }


def noise_gain():
    """1 + R2/R1 [E form per contract servo-offset/noise-gain class]."""
    return 1.0 + R2_LEN_UM / R1_LEN_UM


def servo_offset_vref(vos_v):
    """DeltaVref ~= Vos_servo * (1+R2/R1) [E form, contract section 3].
    Sigma_Vref needs MC Vos sigma, currently [U] -- this maps any given Vos."""
    vos_v = _check(vos_v, "vos")
    return vos_v * noise_gain()


def psrr_dc_db(line_v_per_v):
    """DC PSRR from line regulation: 17 mV/V [M] -> -35.39 dB (contract: -35)."""
    x = _check(line_v_per_v, "line_v_per_v", positive=True)
    return 20.0 * math.log10(x)


def supply_sensitivity(dvdd_v, line_v_per_v=LINE_MV_PER_V / 1000.0, vref=VREF_TT):
    """Check R-EN supply row 0.28%/100mV [M derived]: Vref moves 0.14%,
    energy (~Vref^2 for DAC-referenced metering) moves 2x = 0.28% [E]."""
    dvdd_v = _check(dvdd_v, "dvdd")
    line = _check(line_v_per_v, "line", positive=True)
    vref = _check(vref, "vref", positive=True)
    dv = line * dvdd_v
    pct = 100.0 * dv / vref
    return {"dvdd_v": dvdd_v, "dvref_v": dv, "dvref_pct": pct,
            "energy_pct_if_vref_squared": 2.0 * pct,
            "status": "reconciles contract R-EN 0.28%/100mV only under "
                      "energy~Vref^2 [E]; confirm exponent in C6 roll-up"}


def tc_curvature(t0_k=300.0, eta=3.0, vg_v=1.17, t_lo_c=-40.0, t_hi_c=85.0):
    """Analytic curvature [E]: Veb(T)=Vg-(Vg-Veb0)T/T0-eta(kT/q)ln(T/T0),
    PTAT slope K solved for dVref/dT=0 at T0. eta/Vg are assumed textbook
    values [U for this PNP]; result is a curvature floor estimate to compare
    against measured +/-29 ppm/K [M], NOT a regression pass. Box TC defined
    as (Vmax-Vmin)/(Vref*(Thi-Tlo)); contract's +/-29 definition unstated [U]."""
    t0_k = _check(t0_k, "t0", positive=True)
    eta = _check(eta, "eta", positive=True)
    vg_v = _check(vg_v, "vg", positive=True)
    veb0 = brokaw_decomposition(t_k=t0_k)["implied_veb_v"]
    # dVeb/dT at T0 = -(Vg-Veb0)/T0 - eta*k/q ; K cancels it
    k_ptat = (vg_v - veb0) / t0_k + eta * K_OVER_Q

    def vref(t):
        veb = vg_v - (vg_v - veb0) * t / t0_k - eta * K_OVER_Q * t * math.log(t / t0_k)
        return veb + k_ptat * t

    ts = [t_lo_c + 273.15 + i * 0.25 for i in range(int((t_hi_c - t_lo_c) / 0.25) + 1)]
    vs = [vref(t) for t in ts]
    span_k = t_hi_c - t_lo_c
    box = (max(vs) - min(vs)) / (VREF_TT * span_k) * 1e6
    slope0 = (vref(t0_k + 0.01) - vref(t0_k - 0.01)) / 0.02
    actual_ptat_slope = (R2_LEN_UM / R1_LEN_UM) * K_OVER_Q * math.log(PNP_RATIO)
    return {
        "eta_assumed": eta, "vg_assumed_v": vg_v, "t0_k": t0_k,
        "veb0_implied_v": veb0, "k_ptat_solved_v_per_k": k_ptat,
        "actual_ratio_ptat_slope_v_per_k": actual_ptat_slope,
        "slope_at_t0_v_per_k": slope0,
        "vref_span_v": max(vs) - min(vs),
        "box_tc_ppm_per_k": box,
        "measured_box_tc_ppm_per_k": TC_MEASURED_PPM,
        "status": "curvature-only analytic floor [E] below measured 29 ppm/K; "
                  "gap = resistor-TC mismatch, coeff/Veb error, servo drift etc [U]; "
                  "not a regression pass, regress vs CP004 numbers at execution.",
    }


def ratio_tc_ppm(tc1_ppm, tc2_ppm):
    """Ratio R2/R1 TC = TC2-TC1; common ppolyf_u TC1 -90 ppm/K [M model] cancels."""
    return _check(tc2_ppm, "tc2") - _check(tc1_ppm, "tc1")


def trim_segmentation(t_k=300.0):
    """R2=1072 = 9x114 + 46 um [M CP004 segmented option]; per-um trim steps [E]."""
    t_k = _check(t_k, "T", positive=True)
    full = int(R2_LEN_UM // R1_LEN_UM)
    rem = R2_LEN_UM - full * R1_LEN_UM
    dv_per_um = delta_veb(t_k) / R1_LEN_UM
    dtc_per_um = (K_OVER_Q * math.log(PNP_RATIO) / R1_LEN_UM) / VREF_TT * 1e6
    return {"full_units": full, "unit_um": R1_LEN_UM, "remainder_um": rem,
            "dvref_per_um_v": dv_per_um, "dtc_ppm_per_k_per_um": dtc_per_um,
            "status": "exact unit CC impossible at 9.4035 ratio [M]; segmented "
                      "9x114+46 centroid option preserves trim [M]; trim range/LSB [U]"}


def poly_corner_trim(r_frac, t_k=300.0):
    """Poly Rsh corner: R1,R2 scale together -> ratio/PTAT term unchanged,
    bias current scales 1/(1+r), Veb shifts (kT/q)ln(1/(1+r)) [E].
    Trim um of R2 to compensate that Veb shift."""
    r_frac = _check(r_frac, "r_frac")
    if r_frac <= -1:
        raise AbstainError("ABSTAIN: r_frac <= -1 non-physical")
    t_k = _check(t_k, "T", positive=True)
    dveb = K_OVER_Q * t_k * math.log(1.0 / (1.0 + r_frac))
    return {"r_frac": r_frac, "current_scale": 1.0 / (1.0 + r_frac),
            "dveb_v": dveb,
            "trim_um_to_compensate": -dveb / (delta_veb(t_k) / R1_LEN_UM),
            "status": "+/-20% poly corners [M PDK]; whether trim range covers "
                      "this plus mismatch is execution item 2 [U]"}


def output_noise_psd(en_v_per_sqrt_hz, r1_ohm, r2_ohm, t_k=300.0):
    """Output PSD [E form]: servo en x noise gain + resistor thermal
    (R2 direct + R1 amplified by (R2/R1)^2). PNP shot + servo current noise
    omitted => lower bound. R values are NOT in contract (lengths only)
    => caller must supply; None abstains."""
    en = _check(en_v_per_sqrt_hz, "en", nonnegative=True)
    r1 = _check(r1_ohm, "r1_ohm", positive=True)
    r2 = _check(r2_ohm, "r2_ohm", positive=True)
    t_k = _check(t_k, "T", positive=True)
    k_b = 1.380649e-23
    servo = en * noise_gain()
    r_term = 4 * k_b * t_k * (r2 + r1 * (R2_LEN_UM / R1_LEN_UM) ** 2)
    total = servo ** 2 + r_term
    return {"servo_term_v_per_sqrt_hz": servo,
            "resistor_term_v_per_sqrt_hz": math.sqrt(r_term),
            "total_v2_per_hz": total,
            "total_v_per_sqrt_hz": math.sqrt(total),
            "status": "lower bound [E]: PNP shot, servo in-noise, aliasing at fs [U] omitted"}


def mirror_di_over_i(gm_over_i, dvth_v, lam_per_v, dvds_v):
    """Replica mismatch dI/I = (gm/I)dVth + lambda*dVds [E form, contract].
    6 replicas, sigma [U] until mirror MC."""
    return (_check(gm_over_i, "gm/i") * _check(dvth_v, "dvth")
            + _check(lam_per_v, "lambda") * _check(dvds_v, "dvds"))


# ============================ COMPARATOR ============================

def fit_regen_tau(t_5mv_ns, t_20mv_ns, v1_mv=5.0, v2_mv=20.0):
    """t_d = C - tau*ln(Vid) where C = t_pre + tau*ln(Vlogic/A_pre) lumps
    unknowns. Two measured points, two params => residuals 0 BY CONSTRUCTION,
    DOF=0: no goodness-of-fit evidence. Execution sweep (0.1-50mV log) is
    what tests the model [contract regression 1]."""
    t1 = _check(t_5mv_ns, "t1", positive=True)
    t2 = _check(t_20mv_ns, "t2", positive=True)
    v1 = _check(v1_mv, "v1", positive=True)
    v2 = _check(v2_mv, "v2", positive=True)
    if v1 == v2:
        raise AbstainError("ABSTAIN: identical Vid points, tau unidentifiable")
    tau = (t1 - t2) / math.log(v2 / v1)
    if tau <= 0:
        raise AbstainError("ABSTAIN: non-positive tau (delay must fall with Vid)")
    c = t1 + tau * math.log(v1)
    return {"tau_ns": tau, "intercept_c_ns": c,
            "residual_5mv_ns": t1 - (c - tau * math.log(v1)),
            "residual_20mv_ns": t2 - (c - tau * math.log(v2)),
            "dof": 0, "measured_vid_range_mv": [v1, v2],
            "status": "exact 2-point fit; residuals zero by construction, "
                      "no goodness-of-fit; A_pre/t_pre not separable from 2 points"}


def _label(vid_mv, fit):
    lo, hi = fit["measured_vid_range_mv"]
    return "INTERPOLATED" if lo <= vid_mv <= hi else "EXTRAPOLATED"


def delay_at_vid(fit, vid_mv):
    vid_mv = _check(vid_mv, "vid", positive=True)
    return {"vid_mv": vid_mv,
            "delay_ns": fit["intercept_c_ns"] - fit["tau_ns"] * math.log(vid_mv),
            "label": _label(vid_mv, fit)}


def vid_at_delay(fit, delay_ns):
    delay_ns = _check(delay_ns, "delay", positive=True)
    vid = math.exp((fit["intercept_c_ns"] - delay_ns) / fit["tau_ns"])
    return {"delay_ns": delay_ns, "vid_mv": vid, "label": _label(vid, fit)}


def metastability_conditional(fit, t_resolve_ns):
    """exp(-t_resolve/tau) conditional factor ONLY. Errors/decision also
    needs P(|Vid| small) i.e. the Int2 output distribution [U]; without it
    this is not errors/decision and must never be quoted as measured."""
    t = _check(t_resolve_ns, "t_resolve", nonnegative=True)
    return {"t_resolve_ns": t, "tau_ns": fit["tau_ns"],
            "exp_factor": math.exp(-t / fit["tau_ns"]),
            "label": "EXTRAPOLATED",
            "status": "conditional regeneration factor only; not errors/decision "
                      "without Vid distribution [U]; never measured at low rates"}


def probit_p(vid_v, vos_v, sigma_v):
    """P(out=1) = Phi((Vid-Vos)/sigma) [contract equation]."""
    vid = _check(vid_v, "vid"); vos = _check(vos_v, "vos")
    sigma = _check(sigma_v, "sigma", positive=True)
    return _NORM.cdf((vid - vos) / sigma)


def probit_fit(vids_v, ps):
    """Estimator: regress Phi^-1(p) on Vid; slope=1/sigma, x-intercept=Vos.
    p in {0,1} abstains (infinite probit) -- execution must use counts with
    finite p or a binomial MLE, stated in advance."""
    if len(vids_v) != len(ps) or len(vids_v) < 3:
        raise AbstainError("ABSTAIN: need >=3 paired (Vid,p) points")
    xs = [_check(v, "vid") for v in vids_v]
    zs = []
    for p in ps:
        p = _check(p, "p")
        if not 0.0 < p < 1.0:
            raise AbstainError("ABSTAIN: p=0/1 has no finite probit; use counts/MLE")
        zs.append(_NORM.inv_cdf(p))
    n = len(xs); mx = sum(xs) / n; mz = sum(zs) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        raise AbstainError("ABSTAIN: Vid grid degenerate")
    slope = sum((x - mx) * (z - mz) for x, z in zip(xs, zs)) / sxx
    if slope <= 0:
        raise AbstainError("ABSTAIN: non-positive probit slope")
    intercept = mz - slope * mx
    resid = [abs(_NORM.cdf(slope * x + intercept) - p) for x, p in zip(xs, ps)]
    return {"vos_v": -intercept / slope, "sigma_v": 1.0 / slope,
            "max_abs_residual_p": max(resid), "n_points": n,
            "status": "estimator only; validated on exact probit in tests, "
                      "no measured probit data in this slice"}


def separate_sigma(sigma_total, sigma_offset):
    """sigma_noise^2 = sigma_total^2 - sigma_offset^2. Existing 0.72mV [M]
    is offset-class; do not relabel as noise. Negative variance abstains
    (inconsistent inputs / different conditions), never sqrt of negative."""
    st = _check(sigma_total, "sigma_total", positive=True)
    so = _check(sigma_offset, "sigma_offset", nonnegative=True)
    var = st * st - so * so
    if var < 0:
        return {"status": "ABSTAIN_NEGATIVE_VARIANCE", "sigma_total": st,
                "sigma_offset": so,
                "note": "total < offset: conditions/instances differ or "
                        "estimator bias; re-measure per-instance, do not clamp to 0"}
    return {"status": "OK", "sigma_total": st, "sigma_offset": so,
            "sigma_noise": math.sqrt(var)}


def probit_plan(n_per_point=1000, sigma_mv=SIGMA_OFFSET_MV):
    """Separation plan [P]: per MC instance repeat probit (offset = instance
    Vos spread); per instance repeated decisions at fixed Vid (noise =
    within-instance sigma). Grid in sigma units around expected Vos."""
    n = _check(n_per_point, "n", positive=True)
    sigma = _check(sigma_mv, "sigma_mv", positive=True)
    grid = [-2.0, -1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0]
    return {"n_per_point": int(n), "se_p_at_half": math.sqrt(0.25 / n),
            "vid_grid_in_sigma": grid,
            "vid_grid_mv_at_sigma_0p72": [g * sigma for g in grid],
            "separation": "between-instance Vos spread = sigma_offset; "
                          "within-instance repeated-decision sigma = sigma_noise; "
                          "sigma_total^2 = sum of squares (independence assumed [E])",
            "status": "plan only [P]; >=1000 decisions/point per contract; "
                      "seeds/instance count frozen before execution"}


def kickback_dv(q_c, c_f):
    """DeltaV_Int2 = Qkick/Cf2 [contract equation]."""
    q = _check(q_c, "qkick")
    c = _check(c_f, "cf2", positive=True)
    return q / c


def kickback_budget(cf2_f=CF2_F):
    """Charge budgets [E arithmetic on M/P limits]: 100uV provisional [P],
    500uV residual budget [M], 84uV F5 residual max [M]."""
    c = _check(cf2_f, "cf2", positive=True)
    return {"cf2_f": c,
            "q_max_100uv_c": 100e-6 * c,
            "q_max_500uv_c": RESIDUAL_BUDGET_UV * 1e-6 * c,
            "headroom_after_84uv_c": (RESIDUAL_BUDGET_UV - RESIDUAL_F5_MAX_UV) * 1e-6 * c,
            "dv_per_fc_v": kickback_dv(1e-15, c),
            "status": "100uV limit provisional [P owner freezes]; headroom assumes "
                      "worst-case additive residual+kickback [E]; Qkick itself [U] unmeasured"}


def energy_power(energy_pj=ENERGY_PJ, channels=3):
    """22 pJ/decision tt [M]; fs from adc_timing deck [U here] => per-MHz form."""
    e = _check(energy_pj, "energy", positive=True)
    ch = _check(channels, "channels", positive=True)
    return {"energy_pj_tt": e, "uw_per_mhz_per_ch": e,  # pJ * MHz = uW
            "uw_per_mhz_3ch": e * ch,
            "status": "fs unknown [U]; multiply by fs[MHz]; ss/ff energy [U]"}


def build_results():
    fits = {c: fit_regen_tau(*DELAY_NS[c]) for c in DELAY_NS}
    return {
        "meta": {"slice": "continuous-bg-comp analytic contracts (C3-2/C3-3)",
                 "live_or_ngspice": "none - offline analytic only",
                 "adoption": "none", "push": "none",
                 "context": "smart a0eaeda AEIC 6daca23; REG248/AZ60/blind18 NOT approved (per task)",
                 "labels": "[M] measured in contracts, [E] analytic, [P] provisional, [U] unknown/abstain"},
        "bandgap": {
            "brokaw": brokaw_decomposition(),
            "noise_gain": noise_gain(),
            "servo_offset_per_mv_vos_v": servo_offset_vref(1e-3),
            "psrr_dc_db_from_17mv_per_v": psrr_dc_db(0.017),
            "psrr_contract_rounded_db": -35,
            "supply_sensitivity_100mv": supply_sensitivity(0.100),
            "tc_curvature": tc_curvature(),
            "ratio_tc_common_minus90_ppm": ratio_tc_ppm(-90.0, -90.0),
            "trim": trim_segmentation(),
            "poly_corner_plus20pct": poly_corner_trim(0.20),
            "poly_corner_minus20pct": poly_corner_trim(-0.20),
            "noise_psd": "ABSTAIN: R1/R2 ohms + servo en not in contract (lengths only); "
                         "output_noise_psd() ready for execution inputs",
            "servo_mc_sigma_vref": "ABSTAIN [U]: MC Vos sigma not run; map = Vos x 10.4035",
            "ac_psrr": "ABSTAIN [U]: unmeasured; DC -35.39 dB only",
        },
        "comparator": {
            "tau_fit": fits,
            "delay_extrapolation_ss": [delay_at_vid(fits["ss"], v)
                                       for v in (0.1, 0.5, 1.0, 5.0, 10.0, 20.0)],
            "vid_at_381ns": {c: vid_at_delay(fits[c], EN_BUDGET_NS) for c in fits},
            "margin_ss_ns": EN_BUDGET_NS - DELAY_NS["ss"][0],
            "metastability_ss_at_margin": metastability_conditional(
                fits["ss"], EN_BUDGET_NS - DELAY_NS["ss"][0]),
            "probit_plan": probit_plan(),
            "sigma_offset_mv_measured_offset_class": SIGMA_OFFSET_MV,
            "sigma_noise": "ABSTAIN [U]: not separated; 0.72 mV is offset-class, not noise",
            "kickback_budget": kickback_budget(),
            "energy": energy_power(),
        },
    }


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")
    with open(out, "w") as f:
        json.dump(build_results(), f, indent=2)
    print(f"wrote {out}")
