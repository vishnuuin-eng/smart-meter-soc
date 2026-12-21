#!/usr/bin/env python3
"""LDO regulator reusable contract v0.1 (offline, UNREGISTERED).

Priority 2 of POR/LDO/RTC (offline2); POR v0.2 done offline4, RTC
compact contract in rtc_contract.py. No design, no live deck, no
invented spec: Vin range, Vout tolerance, load inventory, Iq/dropout/
PSRR/transient targets, Cout/ESR and on-chip-vs-external are all
[U]/owner-[P]. Known [M] only: AVDD 3.3 V nom with 3.0-3.6 V stress
corners *at the die rail*, DVDD 1.8 V domain exists, AFE 4.77 mW tt
3ch, DAC divider 105 uA, bandgap Vref 1.216 V. The stress corners
must NOT be silently read as LDO Vin range or Vout tolerance --
callers declare which rail every voltage belongs to (rail=...).

Every equation is a candidate form [E], dimensionally checked by
unit-suffixed arguments, fenced, and abstains outside its regime.
Synthetic numbers in tests/results are arithmetic, not sizing/PPA.
"""
from __future__ import annotations
import math

LABEL = "UNREGISTERED"
EVIDENCE = "SYNTHETIC_ARITHMETIC_ONLY"
RAILS = ("vin", "vout_avdd", "vout_dvdd", "vref", "synthetic")


class Abstain(ValueError):
    def __init__(self, code, msg):
        super().__init__(f"ABSTAIN[{code}]: {msg}")
        self.code = code


def _num(name, v, *, positive=True, allow_zero=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v):
        raise Abstain("NONFINITE", f"{name}={v!r}")
    if positive and (v < 0 or (v == 0 and not allow_zero)):
        raise Abstain("OUT_OF_FENCE", f"{name} must be >0, got {v}")
    return float(v)


def _rail(rail):
    if rail not in RAILS:
        raise Abstain("REGIME", f"rail must be declared, one of {RAILS}, "
                                f"got {rail!r} (3.0-3.6V stress corners "
                                "are die-rail [M], not Vin/Vout spec)")
    return rail


# --- DC setpoint / accuracy -----------------------------------------
def vout_setpoint_v(vref_v, r_top_ohm, r_bot_ohm, vos_v=0.0):
    """Vout=(Vref+Vos)(1+Rtop/Rbot) [E]. Same algebra as POR divider;
    shared form is NOT shared registration/qualification."""
    _num("vref_v", vref_v); _num("r_top_ohm", r_top_ohm)
    _num("r_bot_ohm", r_bot_ohm); _num("vos_v", vos_v, positive=False)
    return (vref_v + vos_v) * (1.0 + r_top_ohm / r_bot_ohm)


def divider_current_a(vout_v, r_top_ohm, r_bot_ohm):
    """Divider Iq drawn from Vout; trades Iq vs noise/area/leakage."""
    return _num("vout_v", vout_v) / (_num("r_top_ohm", r_top_ohm)
                                     + _num("r_bot_ohm", r_bot_ohm))


def accuracy_budget(vout_v, terms_rel, *, independence_declared):
    """RSS only if caller declares independence; worst-case always.
    Terms: ref, divider ratio, Vos referred, line, load, temp, trim
    residual -- each caller-supplied, none defaulted."""
    _num("vout_v", vout_v)
    if not terms_rel:
        raise Abstain("MISSING", "no accuracy terms supplied")
    for k, v in terms_rel.items():
        _num(f"term[{k}]", v, allow_zero=True)
    rss = math.sqrt(sum(v * v for v in terms_rel.values())) \
        if independence_declared else None
    return {"vout_v": vout_v, "rss_v": None if rss is None else vout_v * rss,
            "worst_case_v": vout_v * sum(terms_rel.values()),
            "rss_valid": bool(independence_declared),
            "label": LABEL, "evidence": EVIDENCE}


# --- dropout / pass device ------------------------------------------
def dropout_v(iload_a, rds_eff_ohm):
    """Vdo=Iload*Rds,eff [E, triode/dropout regime only]."""
    return _num("iload_a", iload_a, allow_zero=True) \
        * _num("rds_eff_ohm", rds_eff_ohm)


def headroom_margin_v(vin_min_v, vout_v, vdo_v):
    """Negative = in dropout at declared corner; no target invented."""
    for n, v in dict(vin_min_v=vin_min_v, vout_v=vout_v).items():
        _num(n, v)
    _num("vdo_v", vdo_v, allow_zero=True)
    return vin_min_v - vout_v - vdo_v


def pass_wl_square_law(iload_a, mu_cox_a_per_v2, vov_v, *,
                       regime, vds_v=None, lambda_per_v=0.0):
    """Candidate W/L [E]. regime='saturation': Id=.5 muCox W/L Vov^2
    (1+lambda Vds), fence Vds>=Vov. regime='triode' (dropout):
    Id=muCox W/L[(Vgs-Vth)Vds-Vds^2/2], fence 0<Vds<Vov, vov=Vgs-Vth.
    Undeclared regime abstains: dropout sizing with the saturation
    form is the classic silent error this fence exists to catch.
    muCox/Vth are PDK [U] here -- caller supplies, never defaulted."""
    _num("iload_a", iload_a); _num("mu_cox", mu_cox_a_per_v2)
    _num("vov_v", vov_v); _num("lambda_per_v", lambda_per_v, allow_zero=True)
    if regime == "saturation":
        if vds_v is None:
            raise Abstain("MISSING", "saturation fence needs vds_v")
        _num("vds_v", vds_v)
        if vds_v < vov_v:
            raise Abstain("OUT_OF_FENCE", "Vds<Vov: not saturation")
        return iload_a / (0.5 * mu_cox_a_per_v2 * vov_v ** 2
                          * (1.0 + lambda_per_v * vds_v))
    if regime == "triode":
        if vds_v is None:
            raise Abstain("MISSING", "triode fence needs vds_v (=Vdo)")
        _num("vds_v", vds_v)
        if not 0 < vds_v < vov_v:
            raise Abstain("OUT_OF_FENCE", "triode needs 0<Vds<Vov")
        return iload_a / (mu_cox_a_per_v2
                          * (vov_v * vds_v - 0.5 * vds_v ** 2))
    raise Abstain("REGIME", f"regime must be saturation|triode, got {regime!r}")


def efficiency(vin_v, vout_v, iload_a, iq_a):
    """eta=Vout*Iload/(Vin*(Iload+Iq)); abstains if Vout>=Vin
    (that is not an LDO operating point, it is a spec error)."""
    _num("vin_v", vin_v); _num("vout_v", vout_v)
    _num("iload_a", iload_a, allow_zero=True); _num("iq_a", iq_a, allow_zero=True)
    if vout_v >= vin_v:
        raise Abstain("OUT_OF_FENCE", "Vout>=Vin: no LDO headroom")
    if iload_a + iq_a == 0:
        raise Abstain("OUT_OF_FENCE", "zero total current")
    return vout_v * iload_a / (vin_v * (iload_a + iq_a))


def dissipation_w(vin_v, vout_v, iload_a, iq_a):
    """Pdiss=(Vin-Vout)Iload+Vin*Iq. dT=Pdiss*theta; theta [U]."""
    _num("vin_v", vin_v); _num("vout_v", vout_v)
    _num("iload_a", iload_a, allow_zero=True); _num("iq_a", iq_a, allow_zero=True)
    if vout_v > vin_v:
        raise Abstain("OUT_OF_FENCE", "Vout>Vin")
    return (vin_v - vout_v) * iload_a + vin_v * iq_a


# --- regulation / PSRR cascade (D-31 coupling) ----------------------
def closed_loop_rout_ohm(ro_pass_ohm, loop_gain_t0):
    """Rout~=ro_pass/(1+T0) [E]; T0 dimensionless, caller-declared
    at the load/corner of interest (T0 collapses in dropout)."""
    _num("ro_pass_ohm", ro_pass_ohm); _num("loop_gain_t0", loop_gain_t0,
                                             allow_zero=True)
    return ro_pass_ohm / (1.0 + loop_gain_t0)


def load_regulation_v(rout_ohm, di_load_a):
    return _num("rout_ohm", rout_ohm) * _num("di_load_a", di_load_a,
                                             positive=False)


def psrr_cascade_bound_db(psrr_ldo_db, psrr_afe_db, bypass_transfer_db=None):
    """D-31 registrable quantity is the CASCADE, not LDO alone [P].
    Sequential path: transfers multiply => dB add. BUT a parallel
    bypass path (e.g. DAC divider ~1.0x input-referred [M] if it
    stays on the raw rail) adds as a complex phasor: phase unknown
    => only a bound |a|-|b| .. |a|+|b| is honest. Returns
    (best_db, worst_db); equal with no bypass. PSRR here is
    rejection (positive dB = attenuation), declared by caller."""
    _num("psrr_ldo_db", psrr_ldo_db, positive=False)
    _num("psrr_afe_db", psrr_afe_db, positive=False)
    seq_db = psrr_ldo_db + psrr_afe_db
    if bypass_transfer_db is None:
        return {"best_db": seq_db, "worst_db": seq_db, "bypass": False,
                "label": LABEL}
    _num("bypass_transfer_db", bypass_transfer_db, positive=False)
    a = 10 ** (-seq_db / 20.0)            # sequential residual (lin)
    b = 10 ** (-bypass_transfer_db / 20.0)  # bypass residual (lin)
    worst = -20 * math.log10(a + b)
    best = math.inf if a == b else -20 * math.log10(abs(a - b))
    return {"best_db": best, "worst_db": worst, "bypass": True,
            "note": "phase unknown: bound only; bypass can cap cascade "
                    "regardless of LDO PSRR", "label": LABEL}


# --- transient / stability arithmetic -------------------------------
def load_step_dv_v(di_a, esr_ohm, cout_f, t_resp_s):
    """dV~=dI*ESR + dI*t_resp/Cout [E form]. t_resp (loop response
    time) is caller/[U]; SC-phase coupling: step must not land in
    phi2+530ns residual window [M harness] -- system contract."""
    _num("di_a", di_a, positive=False); _num("esr_ohm", esr_ohm, allow_zero=True)
    _num("cout_f", cout_f); _num("t_resp_s", t_resp_s, allow_zero=True)
    return di_a * esr_ohm + di_a * t_resp_s / cout_f


def cout_needed_f(di_a, t_resp_s, dv_allow_v):
    """Inverse: Cout>=dI*t_resp/dV_allow (ESR term excluded, stated)."""
    return abs(_num("di_a", di_a, positive=False)) \
        * _num("t_resp_s", t_resp_s) / _num("dv_allow_v", dv_allow_v)


def pole_zero_hz(r_ohm, c_f):
    """f=1/(2pi R C): output pole (Rout,Cout), gate pole
    (Rdrive,Cgate), ESR zero (ESR,Cout) -- arithmetic only.
    NO phase-margin claim: PM needs declared topology/compensation
    and loop model, both [U]; see REPORT verification contract."""
    return 1.0 / (2 * math.pi * _num("r_ohm", r_ohm) * _num("c_f", c_f))


def slew_v_per_s(ipass_max_a, cout_f):
    return _num("ipass_max_a", ipass_max_a) / _num("cout_f", cout_f)


def check_operating_window(vin_min_v, vin_max_v, vout_v, iload_max_a,
                           rds_eff_ohm, *, rail_vin="vin",
                           rail_vout="synthetic"):
    """Parametric window; every limit caller/owner-supplied [P].
    Rows whose spec is [U] return None, never a faked verdict."""
    _rail(rail_vin); _rail(rail_vout)
    _num("vin_min_v", vin_min_v); _num("vin_max_v", vin_max_v)
    _num("vout_v", vout_v); _num("iload_max_a", iload_max_a, allow_zero=True)
    _num("rds_eff_ohm", rds_eff_ohm)
    if vin_max_v < vin_min_v:
        raise Abstain("OUT_OF_FENCE", "vin_max<vin_min")
    vdo = dropout_v(iload_max_a, rds_eff_ohm)
    checks = {
        "vdo_at_max_load_v": vdo,
        "headroom_margin_v": headroom_margin_v(vin_min_v, vout_v, vdo),
        "regulated_at_vin_min": vin_min_v - vdo >= vout_v,
        "psrr_meets_d31": None,        # [U] spectrum + system limit
        "iq_within_budget": None,      # [U] always-on budget
        "transient_within_sc_window": None,  # [U] load-step inventory
        "stable_all_cout_esr_load": None,    # [U] Cout/ESR contract
        "label": LABEL,
    }
    checks["verdict"] = ("PASS_PARAMETRIC_HEADROOM_ONLY"
                         if checks["regulated_at_vin_min"]
                         else "FAIL_PARAMETRIC_HEADROOM")
    return checks


# --- sequencing state contract (not RTL) ----------------------------
# Couples POR v0.2: LDO enable after POR rail-present, por_n release
# only after LDO power-good AND bias_valid (WAIT_BIAS). Current-limit/
# thermal shutdown must assert por_n path, never silently droop.
TRANSITIONS = {
    ("OFF", "enable"): "STARTUP",
    ("STARTUP", "power_good"): "REGULATED",
    ("STARTUP", "timeout_or_fault"): "FAULT",
    ("REGULATED", "dropout_entered"): "DROPOUT",   # warn, not silent
    ("DROPOUT", "headroom_recovered"): "REGULATED",
    ("REGULATED", "current_limit"): "LIMIT",
    ("LIMIT", "load_recovered"): "REGULATED",
    ("LIMIT", "thermal_shutdown"): "FAULT",
    ("REGULATED", "disable"): "OFF",
    ("DROPOUT", "disable"): "OFF",
    ("FAULT", "enable"): "STARTUP",  # retry policy [U/owner]
}
OUTPUTS = {  # power_good, dropout_warn, por_release_allowed
    "OFF": (0, 0, False), "STARTUP": (0, 0, False),
    "REGULATED": (1, 0, True), "DROPOUT": (0, 1, False),
    "LIMIT": (0, 1, False), "FAULT": (0, 1, False),
}


def transition(state, event):
    if state not in OUTPUTS:
        raise Abstain("REGIME", f"unknown state {state!r}")
    if (state, event) not in TRANSITIONS:
        raise Abstain("REGIME", f"illegal transition {state} --{event}-->")
    nxt = TRANSITIONS[(state, event)]
    pg, warn, rel = OUTPUTS[nxt]
    return {"state": nxt, "power_good": pg, "dropout_warn": warn,
            "por_release_allowed": rel, "label": LABEL}
