#!/usr/bin/env python3
"""POR / brown-out contract arithmetic v0.2 (offline, UNREGISTERED).

Advances ONE contract from continuous-offline2-aeic/IP_CONTRACTS_LDO_POR_RTC.md
(POR first). No design, no live deck, no invented supply spec: every
threshold is parametric in caller-supplied limits, and every numeric
example in tests/results is SYNTHETIC. LDO and RTC are NOT advanced here.
"""
from __future__ import annotations

import math

LABEL = "UNREGISTERED"
EVIDENCE = "SYNTHETIC_ARITHMETIC_ONLY"


class Abstain(ValueError):
    def __init__(self, code, msg):
        super().__init__(f"ABSTAIN[{code}]: {msg}")
        self.code = code


def _pos(name, v, allow_zero=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v):
        raise Abstain("NONFINITE", f"{name}={v!r}")
    if v < 0 or (v == 0 and not allow_zero):
        raise Abstain("OUT_OF_FENCE", f"{name} must be >0, got {v}")
    return float(v)


def threshold_from_divider(vref_v, r_top_ohm, r_bot_ohm, vos_v=0.0):
    """Vth = (Vref+Vos)*(1+Rtop/Rbot). Candidate form [E], unregistered."""
    vref_v = _pos("vref_v", vref_v)
    r_top_ohm = _pos("r_top_ohm", r_top_ohm)
    r_bot_ohm = _pos("r_bot_ohm", r_bot_ohm)
    if isinstance(vos_v, bool) or not math.isfinite(vos_v):
        raise Abstain("NONFINITE", f"vos_v={vos_v!r}")
    return (vref_v + vos_v) * (1.0 + r_top_ohm / r_bot_ohm)


def divider_current_a(vdd_v, r_top_ohm, r_bot_ohm):
    return _pos("vdd_v", vdd_v) / (_pos("r_top_ohm", r_top_ohm)
                                   + _pos("r_bot_ohm", r_bot_ohm))


def threshold_error_budget(vth_v, terms_rel):
    """RSS of relative error terms (dict name->fraction). Systematic
    terms must be listed separately by caller; RSS assumes
    independence, which the caller must declare -- see REPORT."""
    vth_v = _pos("vth_v", vth_v)
    if not terms_rel:
        raise Abstain("MISSING", "no error terms supplied")
    for k, v in terms_rel.items():
        if isinstance(v, bool) or not math.isfinite(v) or v < 0:
            raise Abstain("NONFINITE", f"term {k}={v!r}")
    rss = math.sqrt(sum(v * v for v in terms_rel.values()))
    return {"vth_v": vth_v, "rss_rel": rss, "rss_v": vth_v * rss,
            "worst_case_v": vth_v * sum(terms_rel.values()),
            "label": LABEL, "evidence": EVIDENCE}


def warn_lead_time_s(c_hold_f, dv_warn_v, i_load_a):
    """t_lead ~= C_hold*dV_warn/I_load [E form; inputs caller-owned]."""
    return (_pos("c_hold_f", c_hold_f) * _pos("dv_warn_v", dv_warn_v)
            / _pos("i_load_a", i_load_a))


def holdup_cap_needed_f(i_load_a, t_save_s, dv_allow_v):
    """Inverse: C >= I*t_save/dV_allow for a D-24 save window."""
    return (_pos("i_load_a", i_load_a) * _pos("t_save_s", t_save_s)
            / _pos("dv_allow_v", dv_allow_v))


def check_threshold_window(vth_fall_v, vth_rise_v, vmin_op_v,
                           ripple_pp_v, err_v):
    """Parametric window check; limits are caller/owner-supplied [P],
    never defaulted here. Returns verdicts, invents no spec."""
    for n, v in dict(vth_fall_v=vth_fall_v, vth_rise_v=vth_rise_v,
                     vmin_op_v=vmin_op_v).items():
        _pos(n, v)
    _pos("ripple_pp_v", ripple_pp_v, allow_zero=True)
    _pos("err_v", err_v, allow_zero=True)
    hyst = vth_rise_v - vth_fall_v
    checks = {
        "hysteresis_v": hyst,
        "hysteresis_positive": hyst > 0,
        "hysteresis_exceeds_ripple_plus_err": hyst > ripple_pp_v + 2 * err_v,
        # reset must still be asserted at/below min operating voltage
        # even at +error: fall threshold (worst high) >= ... is NOT
        # required; what is required is release only above vmin_op:
        "release_above_vmin_op_worst_case": (vth_rise_v - err_v) >= vmin_op_v,
        "assert_before_bias_invalid": None,  # [U]: bias-valid voltage
        # not yet contracted; a number here would be invented.
    }
    checks["verdict"] = ("PASS_PARAMETRIC" if all(
        v for k, v in checks.items()
        if isinstance(v, bool)) else "FAIL_PARAMETRIC")
    checks["label"] = LABEL
    return checks


# --- sequencing state machine (contract, not RTL) -------------------
# States: OFF -> ASSERTED (por_n=0) -> WAIT_BIAS (rail ok, Vref/bias
# not yet valid) -> RELEASED. Brown-out from RELEASED/WAIT_BIAS goes
# to ASSERTED (not OFF) so D-24 save state is distinguishable.
TRANSITIONS = {
    ("OFF", "rail_present"): "ASSERTED",
    ("ASSERTED", "rail_above_rise_deglitched"): "WAIT_BIAS",
    ("ASSERTED", "rail_absent"): "OFF",
    ("WAIT_BIAS", "bias_valid"): "RELEASED",
    ("WAIT_BIAS", "rail_below_fall"): "ASSERTED",
    ("RELEASED", "rail_below_warn"): "RELEASED_WARN",  # D-24 trigger
    ("RELEASED_WARN", "rail_recovered"): "RELEASED",
    ("RELEASED_WARN", "rail_below_fall"): "ASSERTED",
    ("RELEASED", "rail_below_fall"): "ASSERTED",
    ("RELEASED", "rail_absent"): "OFF",
}
OUTPUTS = {  # por_n, brownout_warn, gates_default_off
    "OFF": (0, 0, True), "ASSERTED": (0, 1, True),
    "WAIT_BIAS": (0, 0, True), "RELEASED": (1, 0, False),
    "RELEASED_WARN": (1, 1, False),
}


def transition(state, event):
    if state not in OUTPUTS:
        raise Abstain("REGIME", f"unknown state {state!r}")
    key = (state, event)
    if key not in TRANSITIONS:
        # e.g. RELEASED on bias_valid alone, or WAIT_BIAS->RELEASED
        # without bias_valid: illegal, never silently ignored.
        raise Abstain("REGIME", f"illegal transition {state} --{event}-->")
    nxt = TRANSITIONS[key]
    return {"state": nxt, "por_n": OUTPUTS[nxt][0],
            "brownout_warn": OUTPUTS[nxt][1],
            "gates_default_off": OUTPUTS[nxt][2], "label": LABEL}
