#!/usr/bin/env python3
"""D-27 analytic TG sampling-switch sizing model. OFFLINE / ANALYTIC ONLY.

No simulator is invoked, no PDK data is read. Every process parameter below
is an ASSUMED range labelled [E] (estimate) / [U] (unknown, not PDK-measured)
per C3_SWITCHES_CONTRACT.md. Outputs are sensitivity numbers for planning a
future, separately-approved characterisation; they are NOT a switch design,
NOT measured, and carry NO design-adoption claim.

Labels: [M] measured/stated in contract, [E] estimate/assumed, [U] unknown,
[P] proposal. Proposals REG248 / AZ60 / blind18 are NOT approved and are not
executed here; this module contains no live/ngspice path at all.

Model abstains (raises ValueError) on NaN/inf/non-physical inputs rather than
returning a plausible-looking number.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass

K_B = 1.380649e-23  # J/K, exact SI


def _check(name: str, x: float, *, positive: bool = False,
           nonnegative: bool = False) -> float:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"ABSTAIN: {name} not a real number: {x!r}")
    x = float(x)
    if not math.isfinite(x):
        raise ValueError(f"ABSTAIN: {name} not finite: {x!r}")
    if positive and x <= 0:
        raise ValueError(f"ABSTAIN: {name} must be > 0, got {x}")
    if nonnegative and x < 0:
        raise ValueError(f"ABSTAIN: {name} must be >= 0, got {x}")
    return x


@dataclass(frozen=True)
class ProcessAssumptions:
    """Assumed thick-oxide (3.3 V) device parameters. ALL [E/U], not PDK.

    kn_prime/kp_prime = mu*Cox in A/V^2. Ranges span plausible 180 nm-class
    3.3 V devices; GF180MCU values must come from the PDK / measurement
    under a separately approved budget before any sizing is believed.
    """
    kn_prime: float      # A/V^2 [E/U]
    kp_prime: float      # A/V^2 [E/U]
    vthn: float          # V [E/U]
    vthp_abs: float      # V [E/U]
    cox_f_per_um2: float # F/um^2 [E/U]
    cov_f_per_um: float  # gate overlap cap per um width, F/um [E/U]
    length_um: float     # switch channel length [E/U]
    label: str = ""

    def __post_init__(self):
        for f in ("kn_prime", "kp_prime", "cox_f_per_um2",
                  "cov_f_per_um", "length_um"):
            _check(f, getattr(self, f), positive=True)
        for f in ("vthn", "vthp_abs"):
            _check(f, getattr(self, f), nonnegative=True)


# Assumed corners [E/U]. ss = low k' + high |Vth|; ff = opposite.
# Hot: mobility ~ T^-1.5 derate and Vth ~ -1.5 mV/K [E] applied in hot().
CORNERS = {
    "ss": ProcessAssumptions(80e-6, 30e-6, 0.85, 0.85, 4.9e-15, 0.30e-15, 0.35, "ss [E/U]"),
    "tt": ProcessAssumptions(130e-6, 50e-6, 0.70, 0.70, 4.9e-15, 0.30e-15, 0.35, "tt [E/U]"),
    "ff": ProcessAssumptions(180e-6, 70e-6, 0.55, 0.55, 4.9e-15, 0.30e-15, 0.35, "ff [E/U]"),
}


def hot(p: ProcessAssumptions, temp_c: float, ref_c: float = 27.0) -> ProcessAssumptions:
    """Temperature derate [E]: k' ~ (Tref/T)^1.5, dVth/dT = -1.5 mV/K."""
    _check("temp_c", temp_c)
    if temp_c <= -273.15:
        raise ValueError("ABSTAIN: temp_c below absolute zero")
    t_k, ref_k = temp_c + 273.15, ref_c + 273.15
    k_scale = (ref_k / t_k) ** 1.5
    dvth = -1.5e-3 * (temp_c - ref_c)
    return ProcessAssumptions(
        p.kn_prime * k_scale, p.kp_prime * k_scale,
        max(p.vthn + dvth, 0.0), max(p.vthp_abs + dvth, 0.0),
        p.cox_f_per_um2, p.cov_f_per_um, p.length_um,
        f"{p.label} @{temp_c:g}C [E]")


# ---------------------------------------------------------------- TG Ron
def tg_conductance(p: ProcessAssumptions, wn_um: float, wp_um: float,
                   vin: float, vdd: float) -> float:
    """Small-signal TG conductance (S), linear-region square law [E model].

    G = kn'(Wn/L)*max(Vdd-Vin-Vthn,0) + kp'(Wp/L)*max(Vin-|Vthp|,0).
    Subthreshold conduction neglected: if both overdrives <= 0 the model
    abstains (returns via ron() raising) instead of inventing a leakage Ron.
    """
    _check("wn_um", wn_um, positive=True)
    _check("wp_um", wp_um, positive=True)
    _check("vin", vin)
    _check("vdd", vdd, positive=True)
    ovn = max(vdd - vin - p.vthn, 0.0)
    ovp = max(vin - p.vthp_abs, 0.0)
    return (p.kn_prime * (wn_um / p.length_um) * ovn
            + p.kp_prime * (wp_um / p.length_um) * ovp)


def ron(p: ProcessAssumptions, wn_um: float, wp_um: float,
        vin: float, vdd: float) -> float:
    g = tg_conductance(p, wn_um, wp_um, vin, vdd)
    if g <= 0:
        raise ValueError(
            f"ABSTAIN: both TG devices off at Vin={vin} Vdd={vdd} "
            "(subthreshold Ron not modelled)")
    return 1.0 / g


def flat_ratio(p: ProcessAssumptions) -> float:
    """Wp/Wn making G(Vin) flat to first order: kp'*Wp = kn'*Wn.

    Then G = kn'(Wn/L)*(Vdd - Vthn - |Vthp|), independent of Vin wherever
    both devices are on. Any other ratio makes Ron worst at a Vin extreme.
    """
    return p.kn_prime / p.kp_prime


def size_for_ron(p: ProcessAssumptions, ron_target: float, vdd: float,
                 vin_lo: float, vin_hi: float,
                 wp_over_wn: float | None = None) -> dict:
    """Widths (um) so max Ron over [vin_lo, vin_hi] <= ron_target.

    G(Vin) is piecewise linear in Vin, so its minimum on the interval is at
    an endpoint or at a device turn-off kink; evaluate all candidate points.
    Default ratio = flat_ratio (minimax width for a given Wn+Wp is near it;
    flatness also minimises signal-dependent settling modulation).
    """
    _check("ron_target", ron_target, positive=True)
    _check("vdd", vdd, positive=True)
    _check("vin_lo", vin_lo); _check("vin_hi", vin_hi)
    if vin_hi < vin_lo:
        raise ValueError("ABSTAIN: vin_hi < vin_lo")
    r = flat_ratio(p) if wp_over_wn is None else _check(
        "wp_over_wn", wp_over_wn, positive=True)
    # conductance per um of Wn at each candidate Vin
    cands = [vin_lo, vin_hi,
             min(max(p.vthp_abs, vin_lo), vin_hi),
             min(max(vdd - p.vthn, vin_lo), vin_hi)]
    g_per_um = min(tg_conductance(p, 1.0, r, v, vdd) for v in cands)
    if g_per_um <= 0:
        raise ValueError("ABSTAIN: no conductance in Vin range (both off)")
    wn = (1.0 / ron_target) / g_per_um
    wp = r * wn
    worst_vin = max(cands, key=lambda v: ron(p, wn, wp, v, vdd))
    return {"wn_um": wn, "wp_um": wp, "wp_over_wn": r,
            "ron_worst_ohm": ron(p, wn, wp, worst_vin, vdd),
            "worst_vin": worst_vin,
            "ron_at_vcm_ohm": ron(p, wn, wp, 0.5 * (vin_lo + vin_hi), vdd)}


# ---------------------------------------------------------------- settling
def ron_budget(t_phase_s: float, cs_f: float, eps_req: float) -> float:
    """Ron <= t_phase / (Cs * ln(1/eps)) for single-pole settling [E model].

    Series OTA settling consumes part of t_phase in reality [M: F5 SC err
    11 uV tt/ss/ff with ideal switches]; this budget is switch-only and
    therefore optimistic unless t_phase is the switch's share.
    """
    _check("t_phase_s", t_phase_s, positive=True)
    _check("cs_f", cs_f, positive=True)
    _check("eps_req", eps_req, positive=True)
    if eps_req >= 1:
        raise ValueError("ABSTAIN: eps_req must be < 1")
    return t_phase_s / (cs_f * math.log(1.0 / eps_req))


def settling_residual(ron_ohm: float, cs_f: float, t_s: float) -> float:
    _check("ron_ohm", ron_ohm, positive=True)
    _check("cs_f", cs_f, positive=True)
    _check("t_s", t_s, nonnegative=True)
    return math.exp(-t_s / (ron_ohm * cs_f))


# ------------------------------------------------- injection / feedthrough
def channel_charge(p: ProcessAssumptions, w_um: float, vov: float) -> float:
    """Qch = W*L*Cox*Vov (C), Vov = gate overdrive at turn-off [E model]."""
    _check("w_um", w_um, positive=True)
    _check("vov", vov, nonnegative=True)
    return w_um * p.length_um * p.cox_f_per_um2 * vov


def injection_dv(p: ProcessAssumptions, wn_um: float, wp_um: float,
                 vin: float, vdd: float, cs_f: float,
                 alpha: float = 0.5) -> dict:
    """Net TG charge-injection step on Cs (V), signed [E model].

    NMOS channel charge (electrons) pushed onto Cs pulls it down (-);
    PMOS (holes) pushes it up (+). alpha = fraction landing on Cs [E,
    clock-slope/impedance dependent, contract alpha~0.5].
    """
    _check("cs_f", cs_f, positive=True)
    _check("alpha", alpha, nonnegative=True)
    if alpha > 1:
        raise ValueError("ABSTAIN: alpha > 1 non-physical")
    qn = channel_charge(p, wn_um, max(vdd - vin - p.vthn, 0.0))
    qp = channel_charge(p, wp_um, max(vin - p.vthp_abs, 0.0))
    return {"dv_net_v": alpha * (qp - qn) / cs_f,
            "dv_nmos_v": -alpha * qn / cs_f,
            "dv_pmos_v": alpha * qp / cs_f,
            "qch_n_c": qn, "qch_p_c": qp}


def injection_slope(p: ProcessAssumptions, wn_um: float, wp_um: float,
                    cs_f: float, alpha: float = 0.5) -> float:
    """d(dV_net)/dVin (V/V) where both devices on: the distortion term.

    = alpha*L*Cox*(Wn+Wp)/Cs  -- always positive, grows with total width:
    the Ron-vs-injection trade in one line. Bottom-plate sampling removes
    this term to first order (first-opening switch sees fixed Vin); dummy
    switches only scale it by their mismatch fraction.
    """
    _check("wn_um", wn_um, positive=True)
    _check("wp_um", wp_um, positive=True)
    _check("cs_f", cs_f, positive=True)
    _check("alpha", alpha, nonnegative=True)
    return alpha * p.length_um * p.cox_f_per_um2 * (wn_um + wp_um) / cs_f


def feedthrough_dv(p: ProcessAssumptions, wn_um: float, wp_um: float,
                   cs_f: float, vdd: float) -> dict:
    """Clock feedthrough step (V) via overlap caps [E model].

    NMOS gate falls Vdd->0, PMOS gate rises 0->Vdd (complementary clocks):
    dV = [Cov_p*Wp*(+Vdd) + Cov_n*Wn*(-Vdd)] / (Cs + Cov_n*Wn + Cov_p*Wp).
    Single-ended raw value; differential residual = mismatch fraction of it
    (plus clock-skew term, unmodelled [U]).
    """
    _check("wn_um", wn_um, positive=True)
    _check("wp_um", wp_um, positive=True)
    _check("cs_f", cs_f, positive=True)
    _check("vdd", vdd, positive=True)
    cn = p.cov_f_per_um * wn_um
    cp = p.cov_f_per_um * wp_um
    return {"dv_net_v": vdd * (cp - cn) / (cs_f + cn + cp),
            "c_ov_n_f": cn, "c_ov_p_f": cp}


def residual_after_cancellation(raw_v: float, mismatch_frac: float) -> float:
    """Residual after dummy/differential cancellation [E]: raw * fraction.

    mismatch_frac is an ASSUMED residual fraction (1 = no cancellation);
    it must be measured (contract Sec.5.3/5.7), never assumed zero.
    """
    _check("raw_v", raw_v)
    _check("mismatch_frac", mismatch_frac, nonnegative=True)
    if mismatch_frac > 1:
        raise ValueError("ABSTAIN: mismatch_frac > 1")
    return raw_v * mismatch_frac


# ---------------------------------------------------------------- noise/leak
def ktc_noise_vrms(cs_f: float, temp_k: float = 300.0,
                   differential: bool = False) -> float:
    """sqrt(kT/Cs) per sample [E arithmetic]; x sqrt(2) if differential pair."""
    _check("cs_f", cs_f, positive=True)
    _check("temp_k", temp_k, positive=True)
    v = math.sqrt(K_B * temp_k / cs_f)
    return v * math.sqrt(2.0) if differential else v


def leakage_droop_v(i_leak_a: float, t_hold_s: float, cs_f: float) -> float:
    _check("i_leak_a", i_leak_a, nonnegative=True)
    _check("t_hold_s", t_hold_s, nonnegative=True)
    _check("cs_f", cs_f, positive=True)
    return i_leak_a * t_hold_s / cs_f


def leakage_budget_a(dv_max_v: float, t_hold_s: float, cs_f: float) -> float:
    _check("dv_max_v", dv_max_v, positive=True)
    _check("t_hold_s", t_hold_s, positive=True)
    _check("cs_f", cs_f, positive=True)
    return dv_max_v * cs_f / t_hold_s


# ------------------------------------------------------- driver / level shift
def gate_load_f(p: ProcessAssumptions, wn_um: float, wp_um: float,
                routing_f: float = 0.0) -> float:
    """Gate cap driven per TG switch: Cox*L*(Wn+Wp) + Cov*(Wn+Wp) + routing."""
    _check("wn_um", wn_um, positive=True)
    _check("wp_um", wp_um, positive=True)
    _check("routing_f", routing_f, nonnegative=True)
    w = wn_um + wp_um
    return p.cox_f_per_um2 * p.length_um * w + p.cov_f_per_um * w + routing_f


def driver_delay_s(p: ProcessAssumptions, w_drive_um: float, c_load_f: float,
                   vdd: float, device: str = "n") -> float:
    """First-order inverter drive delay [E]: t ~ C*Vdd / Iavg,
    Iavg ~ (1/2) k'(W/L)(Vdd-|Vth|)^2 (saturation-average approximation)."""
    _check("w_drive_um", w_drive_um, positive=True)
    _check("c_load_f", c_load_f, positive=True)
    _check("vdd", vdd, positive=True)
    if device == "n":
        kp, vth = p.kn_prime, p.vthn
    elif device == "p":
        kp, vth = p.kp_prime, p.vthp_abs
    else:
        raise ValueError("ABSTAIN: device must be 'n' or 'p'")
    vov = vdd - vth
    if vov <= 0:
        raise ValueError("ABSTAIN: driver device never on (Vdd <= |Vth|)")
    i_avg = 0.5 * kp * (w_drive_um / p.length_um) * vov ** 2
    return c_load_f * vdd / i_avg


def driver_width_for_delay(p: ProcessAssumptions, t_target_s: float,
                           c_load_f: float, vdd: float,
                           device: str = "n") -> float:
    """Invert driver_delay_s: W = 2*L*C*Vdd / (t*k'*(Vdd-|Vth|)^2)."""
    _check("t_target_s", t_target_s, positive=True)
    _check("c_load_f", c_load_f, positive=True)
    _check("vdd", vdd, positive=True)
    if device == "n":
        kp, vth = p.kn_prime, p.vthn
    elif device == "p":
        kp, vth = p.kp_prime, p.vthp_abs
    else:
        raise ValueError("ABSTAIN: device must be 'n' or 'p'")
    vov = vdd - vth
    if vov <= 0:
        raise ValueError("ABSTAIN: driver device never on (Vdd <= |Vth|)")
    return 2.0 * p.length_um * c_load_f * vdd / (t_target_s * kp * vov ** 2)


def ls_flip_ratio(p: ProcessAssumptions, vdd_lo: float = 1.8,
                  vdd_hi: float = 3.3) -> float:
    """Cross-coupled-PMOS level shifter flip condition [E equations].

    The 1.8 V-gated NMOS pull-down must overpower the 3.3 V PMOS keeper:
        kn'(W/L)n (Vdd_lo - Vthn)^2  >  kp'(W/L)p (Vdd_hi - |Vthp|)^2
    Returns required minimum (Wn/L)/(Wp/L) ratio (square-law, saturation).
    Crowbar energy per flip ~ Vdd_hi * I_keeper * t_flip [E]; sequencing:
    gates must default OFF with either rail absent [P contract] -- pull-down
    defaults required, not modelled numerically here.
    """
    _check("vdd_lo", vdd_lo, positive=True)
    _check("vdd_hi", vdd_hi, positive=True)
    ovn, ovp = vdd_lo - p.vthn, vdd_hi - p.vthp_abs
    if ovn <= 0 or ovp <= 0:
        raise ValueError("ABSTAIN: level shifter device never on")
    return (p.kp_prime * ovp ** 2) / (p.kn_prime * ovn ** 2)


def dynamic_power_w(c_f: float, vdd: float, fs_hz: float) -> float:
    """P = C*Vdd^2*fs [E]. fs is [U] here (contract: take from adc_timing
    deck at execution); callers must label any fs they pass as assumed."""
    _check("c_f", c_f, nonnegative=True)
    _check("vdd", vdd, positive=True)
    _check("fs_hz", fs_hz, positive=True)
    return c_f * vdd ** 2 * fs_hz


# ---------------------------------------------------------------- report run
def build_results() -> dict:
    """Sensitivity tables. Contract inputs [M]: Cs Int1 2 pF / Int2 0.25 pF,
    Vcm 1.650 V, excursions |x1|<=680 mV, eps_req 2.5e-4 [E in contract],
    t_phase ~500 ns [E in contract], Ron acceptance <=30 ohm Int1 [P]."""
    vcm, vin_lo, vin_hi = 1.650, 1.650 - 0.680, 1.650 + 0.680
    cs1, cs2 = 2e-12, 0.25e-12
    eps = 2.5e-4
    out: dict = {
        "status": "ANALYTIC_ONLY_NO_SIMULATOR_NO_PDK_NO_ADOPTION",
        "labels": "process params [E/U] assumed ranges, NOT PDK-measured",
        "contract_inputs_M": {"cs_int1_f": cs1, "cs_int2_f": cs2,
                              "vcm_v": vcm, "vin_lo_v": vin_lo, "vin_hi_v": vin_hi,
                              "eps_req_E": eps},
        "ron_budget_ohm": {},
        "sizing_for_30ohm_int1": {},
        "ron_vs_vin_tt_sized_ss_hot": {},
        "injection_feedthrough": {},
        "ktc": {},
        "leakage": {},
        "driver_level_shifter": {},
    }
    for t_ns in (250, 500, 1000, 1700):
        out["ron_budget_ohm"][f"t{t_ns}ns"] = {
            "int1": ron_budget(t_ns * 1e-9, cs1, eps),
            "int2": ron_budget(t_ns * 1e-9, cs2, eps)}
    # Sizing corners: (corner, temp, vdd). Worst expected ss/hot/Vdd low.
    sized = {}
    for name, p0, temp, vdd in [
            ("tt_27C_3.3V", CORNERS["tt"], 27, 3.3),
            ("ss_27C_3.0V", CORNERS["ss"], 27, 3.0),
            ("ss_125C_3.0V", CORNERS["ss"], 125, 3.0),
            ("ss_125C_3.3V", CORNERS["ss"], 125, 3.3),
            ("ff_125C_3.6V", CORNERS["ff"], 125, 3.6)]:
        p = hot(p0, temp)
        s = size_for_ron(p, 30.0, vdd, vin_lo, vin_hi)
        sized[name] = (p, vdd, s)
        out["sizing_for_30ohm_int1"][name] = {
            **s, "kn_prime_eff": p.kn_prime, "kp_prime_eff": p.kp_prime,
            "vthn_eff": p.vthn, "vthp_eff": p.vthp_abs,
            "gate_load_f": gate_load_f(p, s["wn_um"], s["wp_um"])}
    # Ron(Vin) of the ss/hot-sized switch evaluated at tt (flatness check)
    p_ss_hot, vdd_ss, s_ss = sized["ss_125C_3.0V"]
    out["ron_vs_vin_tt_sized_ss_hot"] = {
        f"vin_{v:.3f}": ron(CORNERS["tt"], s_ss["wn_um"], s_ss["wp_um"], v, 3.3)
        for v in (0.5, vin_lo, 1.251, vcm, 2.049, vin_hi, 2.8)}
    out["ron_vs_vin_ss_hot_sized_ss_hot"] = {
        f"vin_{v:.3f}": ron(p_ss_hot, s_ss["wn_um"], s_ss["wp_um"], v, vdd_ss)
        for v in (vin_lo, 1.251, vcm, 2.049, vin_hi)}
    # Injection / feedthrough for ss/hot-sized Int1 switch, and Int2 (/8 width)
    for tag, cs, scale in (("int1", cs1, 1.0), ("int2", cs2, 0.125)):
        wn, wp = s_ss["wn_um"] * scale, s_ss["wp_um"] * scale
        inj = injection_dv(p_ss_hot, wn, wp, vcm, vdd_ss, cs)
        ft = feedthrough_dv(p_ss_hot, wn, wp, cs, vdd_ss)
        slope = injection_slope(p_ss_hot, wn, wp, cs)
        out["injection_feedthrough"][tag] = {
            "wn_um": wn, "wp_um": wp,
            "inj_dv_net_at_vcm_v": inj["dv_net_v"],
            "inj_dv_nmos_v": inj["dv_nmos_v"], "inj_dv_pmos_v": inj["dv_pmos_v"],
            "inj_slope_v_per_v": slope,
            "inj_slope_equiv_uvrms_at_201mvpk": slope * 0.201 / math.sqrt(2) * 1e6,
            "feedthrough_dv_net_v": ft["dv_net_v"],
            "residual_slope_equiv_uvrms_by_mismatch_frac": {
                f"{f:g}": slope * f * 0.201 / math.sqrt(2) * 1e6
                for f in (1.0, 0.05, 0.01, 0.001, 0.0001)},
            "feedthrough_residual_uv_by_mismatch_frac": {
                f"{f:g}": abs(ft["dv_net_v"]) * f * 1e6
                for f in (1.0, 0.05, 0.01, 0.001)},
        }
    for tag, cs in (("int1", cs1), ("int2", cs2)):
        out["ktc"][tag] = {
            "single_uvrms_per_sample_300K": ktc_noise_vrms(cs) * 1e6,
            "diff_uvrms_per_sample_300K": ktc_noise_vrms(cs, differential=True) * 1e6,
            "diff_inband_uvrms_by_osr_E": {
                str(osr): ktc_noise_vrms(cs, differential=True) / math.sqrt(osr) * 1e6
                for osr in (64, 128, 256)}}
    for tag, cs in (("int1", cs1), ("int2", cs2)):
        out["leakage"][tag] = {
            "budget_a_for_100uv": {f"t{t}ns": leakage_budget_a(100e-6, t * 1e-9, cs)
                                   for t in (500, 2000, 10000)},
            "droop_uv_at_500ns_by_ileak": {
                f"{i:g}A": leakage_droop_v(i, 500e-9, cs) * 1e6
                for i in (1e-9, 1e-8, 1e-7, 5e-7)}}
    # Corrected-arithmetic sizing + practical-width sensitivity.
    # NOTE: contract Sec.3/4 "Ron <= ~30 ohm" is 1000x off its own formula
    # (500ns/(2pF*ln(4000)) = 30.1 kohm). Both are reported; correcting the
    # [P] acceptance number is an owner decision, NOT made here.
    out["contract_ron_discrepancy"] = {
        "contract_stated_ohm_P": 30.0,
        "contract_formula_result_ohm": ron_budget(500e-9, cs1, eps),
        "ratio": ron_budget(500e-9, cs1, eps) / 30.0,
        "status": "BLOCKED_OWNER_CORRECTION_OF_ACCEPTANCE_NUMBER"}
    out["sizing_for_corrected_budget_ss_hot"] = size_for_ron(
        p_ss_hot, ron_budget(500e-9, cs1, eps), vdd_ss, vin_lo, vin_hi)
    out["practical_width_sensitivity_ss_hot_int1"] = {}
    for wn in (1.0, 2.0, 5.0, 10.0, 20.0):
        wp = wn * flat_ratio(p_ss_hot)
        r_ = ron(p_ss_hot, wn, wp, vcm, vdd_ss)
        inj = injection_dv(p_ss_hot, wn, wp, vcm, vdd_ss, cs1)
        ft = feedthrough_dv(p_ss_hot, wn, wp, cs1, vdd_ss)
        slope = injection_slope(p_ss_hot, wn, wp, cs1)
        out["practical_width_sensitivity_ss_hot_int1"][f"wn_{wn:g}um"] = {
            "wp_um": wp, "ron_ohm": r_, "tau_ns": r_ * cs1 * 1e9,
            "settling_residual_500ns": settling_residual(r_, cs1, 500e-9),
            "inj_dv_net_at_vcm_mv": inj["dv_net_v"] * 1e3,
            "inj_slope_v_per_v": slope,
            "inj_slope_equiv_uvrms_201mvpk_raw": slope * 0.201 / math.sqrt(2) * 1e6,
            "inj_slope_equiv_uvrms_1pct_residual": slope * 0.01 * 0.201 / math.sqrt(2) * 1e6,
            "feedthrough_dv_net_mv": ft["dv_net_v"] * 1e3,
            "gate_load_ff": gate_load_f(p_ss_hot, wn, wp) * 1e15}
    # Driver: one ss/hot-sized Int1 switch gate load; N switches/phase [U]
    cg = gate_load_f(p_ss_hot, s_ss["wn_um"], s_ss["wp_um"])
    out["driver_level_shifter"] = {
        "gate_load_one_int1_switch_f": cg,
        "driver_width_um_for_50ns_ss_hot": {
            "n": driver_width_for_delay(p_ss_hot, 50e-9, cg, 3.3, "n"),
            "p": driver_width_for_delay(p_ss_hot, 50e-9, cg, 3.3, "p")},
        "driver_width_um_for_50ns_x12_switches_ss_hot": {
            "n": driver_width_for_delay(p_ss_hot, 50e-9, 12 * cg, 3.3, "n"),
            "p": driver_width_for_delay(p_ss_hot, 50e-9, 12 * cg, 3.3, "p")},
        "ls_min_wn_over_wp_ratio": {k: ls_flip_ratio(v) for k, v in CORNERS.items()},
        "dynamic_power_uw_per_switch_by_fs_assumed_E": {
            f"{fs:g}Hz": dynamic_power_w(cg, 3.3, fs) * 1e6
            for fs in (128e3, 256e3, 1e6)},
        "note": "fs [U] assumed for sensitivity only; switch count/phase [U]",
    }
    return out


if __name__ == "__main__":
    print(json.dumps(build_results(), indent=2))
