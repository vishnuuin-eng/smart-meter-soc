#!/usr/bin/env python3
"""RTC 32.768 kHz oscillator reusable contract v0.1 (offline,
UNREGISTERED, compact: priority 3, design last, contract early).

Known [M]: 32.768 kHz RTC counter in backlog; temp-sensor pairing
is P1 item 8. Everything else [U]/owner: crystal part/ESR/CL/Cm/C0/
drive limit, backup source, ppm accuracy target (metering spec is
licensed text -- do not invent), temp-compensation scope, always-on
current budget. Equations are candidate forms [E], fenced, abstain
outside regime. Synthetic numbers are arithmetic, not a design.
"""
from __future__ import annotations
import math

LABEL = "UNREGISTERED"
EVIDENCE = "SYNTHETIC_ARITHMETIC_ONLY"
F_NOM_HZ = 32768.0  # [M backlog]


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


def loaded_freq_hz(fs_hz, cm_f, c0_f, cl_f):
    """fL=fs(1+Cm/(2(C0+CL))) [E]. Fence Cm<<C0+CL (pulling form);
    crystal params [U] caller-supplied from chosen part."""
    _num("fs_hz", fs_hz); _num("cm_f", cm_f)
    _num("c0_f", c0_f, allow_zero=True); _num("cl_f", cl_f)
    if cm_f >= 0.1 * (c0_f + cl_f):
        raise Abstain("OUT_OF_FENCE", "Cm not << C0+CL: pulling form invalid")
    return fs_hz * (1.0 + cm_f / (2.0 * (c0_f + cl_f)))


def pulling_ppm_per_pf(fs_hz, cm_f, c0_f, cl_f):
    """df/dCL in ppm/pF (negative): derivative of loaded_freq form,
    -(Cm/(2(C0+CL)^2))*1e12 pF/F *1e6 ppm. Sets trim-cap step size."""
    _num("fs_hz", fs_hz); _num("cm_f", cm_f)
    _num("c0_f", c0_f, allow_zero=True); _num("cl_f", cl_f)
    if cm_f >= 0.1 * (c0_f + cl_f):
        raise Abstain("OUT_OF_FENCE", "Cm not << C0+CL")
    # -Cm/(2(C0+CL)^2) [1/F] * 1e-12 [F/pF] * 1e6 [ppm] = *1e-6
    return -cm_f / (2.0 * (c0_f + cl_f) ** 2) * 1e-6


def tc_ppm(k_ppm_per_c2, t_c, t0_c):
    """Parabola -k(T-T0)^2 [E]; k,T0 from crystal datasheet [U].
    Compensation residual = this minus temp-sensor correction,
    whose accuracy is separately [U] -- never netted silently."""
    _num("k_ppm_per_c2", k_ppm_per_c2)
    _num("t_c", t_c, positive=False); _num("t0_c", t0_c, positive=False)
    return -k_ppm_per_c2 * (t_c - t0_c) ** 2


def ppm_to_seconds_per_day(ppm):
    _num("ppm", ppm, positive=False)
    return ppm * 1e-6 * 86400.0


def neg_resistance_ohm(gm_s, f_hz, c1_f, c2_f):
    """Pierce |Rneg|=gm/((2pi f)^2 C1 C2) [E candidate]. Topology
    must be Pierce-class; other topologies abstain via caller
    declaration in check_startup, not assumed here."""
    _num("gm_s", gm_s); _num("f_hz", f_hz)
    _num("c1_f", c1_f); _num("c2_f", c2_f)
    return gm_s / ((2 * math.pi * f_hz) ** 2 * c1_f * c2_f)


def gm_crit_s(esr_ohm, f_hz, c1_f, c2_f, margin=1.0):
    """gm for |Rneg|=margin*ESR. Margin target (5x class [P] in
    offline2) is caller/owner [P], passed explicitly."""
    _num("esr_ohm", esr_ohm); _num("f_hz", f_hz)
    _num("c1_f", c1_f); _num("c2_f", c2_f); _num("margin", margin)
    return margin * esr_ohm * (2 * math.pi * f_hz) ** 2 * c1_f * c2_f


def startup_tau_s(cm_f, f_hz, rneg_ohm, esr_ohm):
    """Envelope tau~=2Lm/(|Rneg|-ESR), Lm=1/((2pi f)^2 Cm) [E].
    Abstains if |Rneg|<=ESR: that is no-start, not slow-start.
    Amplitude limiting/AGC makes real startup longer [U]."""
    _num("cm_f", cm_f); _num("f_hz", f_hz)
    _num("rneg_ohm", rneg_ohm); _num("esr_ohm", esr_ohm)
    if rneg_ohm <= esr_ohm:
        raise Abstain("OUT_OF_FENCE", "|Rneg|<=ESR: will not start")
    lm_h = 1.0 / ((2 * math.pi * f_hz) ** 2 * cm_f)
    return 2.0 * lm_h / (rneg_ohm - esr_ohm)


def drive_power_w(i_rms_a, esr_ohm):
    """P=I_rms^2*ESR vs crystal max drive [U from part]."""
    return _num("i_rms_a", i_rms_a, allow_zero=True) ** 2 \
        * _num("esr_ohm", esr_ohm)


def backup_life_s(charge_c, i_avg_a):
    """t=Q/Iavg; Q (battery/supercap/none) and Iavg budget [U/owner].
    Self-discharge/leakage excluded -- stated, not hidden."""
    return _num("charge_c", charge_c) / _num("i_avg_a", i_avg_a)


def check_startup(gm_s, esr_max_ohm, c1_f, c2_f, *, topology,
                  margin_target=None, f_hz=F_NOM_HZ):
    """Parametric; margin target owner-[P] (None -> row is None,
    verdict reports margin only). ss/cold + max-ESR corner is the
    acceptance corner [P]; corner values themselves [U]."""
    if topology != "pierce":
        raise Abstain("REGIME", f"equations fenced to pierce, got {topology!r}")
    rneg = neg_resistance_ohm(gm_s, f_hz, c1_f, c2_f)
    _num("esr_max_ohm", esr_max_ohm)
    margin = rneg / esr_max_ohm
    checks = {"rneg_ohm": rneg, "margin_vs_esr_max": margin,
              "starts_at_all": margin > 1.0,
              "meets_margin_target": None if margin_target is None
              else margin >= _num("margin_target", margin_target)
              * (1 - 1e-9),  # float-equality tolerance only
              "ppm_meets_metering_spec": None,   # [U] licensed spec
              "current_within_always_on_budget": None,  # [U]
              "switchover_glitch_safe": None,    # [U] backup + POR
              "label": LABEL}
    checks["verdict"] = ("FAIL_NO_START" if margin <= 1.0 else
                         "PASS_PARAMETRIC_START_ONLY"
                         if checks["meets_margin_target"] in (True, None)
                         else "FAIL_PARAMETRIC_MARGIN")
    return checks


# Backup-domain state contract (not RTL): switchover must not corrupt
# RTC count nor assert POR spuriously (offline2 coupling).
TRANSITIONS = {
    ("MAIN", "main_lost"): "SWITCHOVER",
    ("SWITCHOVER", "backup_stable"): "BACKUP",
    ("BACKUP", "main_restored"): "SWITCHOVER",
    ("SWITCHOVER", "main_stable"): "MAIN",
    ("BACKUP", "backup_exhausted"): "STOPPED",  # time invalid flag req.
    ("STOPPED", "main_restored"): "MAIN",       # + time_invalid set
}
OUTPUTS = {  # counting, time_valid, por_assert_allowed
    "MAIN": (True, True, True), "SWITCHOVER": (True, True, False),
    "BACKUP": (True, True, False), "STOPPED": (False, False, True),
}


def transition(state, event):
    if state not in OUTPUTS:
        raise Abstain("REGIME", f"unknown state {state!r}")
    if (state, event) not in TRANSITIONS:
        raise Abstain("REGIME", f"illegal transition {state} --{event}-->")
    nxt = TRANSITIONS[(state, event)]
    counting, valid, por = OUTPUTS[nxt]
    return {"state": nxt, "counting": counting, "time_valid": valid,
            "por_assert_allowed": por, "label": LABEL}
