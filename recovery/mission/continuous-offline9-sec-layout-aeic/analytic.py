"""Offline9 analytic: comparator registry contract inputs, O1/O2 layout
quantification, SEC comms-auth policy proof, DFT/POR decision-sheet calcs.
Offline arithmetic only. 0 live/ngspice/MC/builds. NO FIT / NO ADOPTION claim.
Labels: [M] file-verified anchor, [E] estimate, [P] proposal, [S] synthetic
scenario arithmetic, [U] unknown -> None, never filled.
Anchors: C3 comparator contract; AFE_AREA_REDUCTION O1/O2; offline8 gap
66.89/99.89 kum2, routing 25%; offline2 DLMS suite0/HLS-GMAC verified,
key-change SET not wired, imem reserve 1666 B; offline7/8 DFT/POR forms.
"""
import math
from itertools import product

# ---------- 1. Comparator: two-point tau fit [M points, S extrapolation] ----
DELAY = {"tt": (86.5, 80.7), "ss": (253.3, 237.1), "ff": (40.3, 36.3)}  # ns @5/20mV [M]
EN_BUDGET_NS = 381.0  # [M]

def tau_ns(corner):
    d5, d20 = DELAY[corner]
    return (d5 - d20) / math.log(20.0 / 5.0)  # t_d = c - tau*ln(Vid)

def delay_ns(corner, vid_mv):
    if vid_mv <= 0:
        raise ValueError("Vid>0 required; Vid=0 is metastable, delay unbounded")
    d5, _ = DELAY[corner]
    return d5 + tau_ns(corner) * math.log(5.0 / vid_mv)

def comparator_table():
    out = {}
    for c in DELAY:
        out[c] = {"tau_ns_2pt_fit_S": round(tau_ns(c), 3),
                  "delay_ns_extrapolated_S": {str(v): round(delay_ns(c, v), 1)
                      for v in (0.1, 0.5, 1, 2, 5, 20, 50)},
                  "margin_to_381ns_at_5mV_M": round(EN_BUDGET_NS - DELAY[c][0], 1),
                  "vid_floor_mv_for_381ns_S": round(
                      5.0 * math.exp(-(EN_BUDGET_NS - DELAY[c][0]) / tau_ns(c)), 6)}
    ss_tau = tau_ns("ss"); margin = EN_BUDGET_NS - DELAY["ss"][0]
    out["metastability"] = {
        "ss_margin_ns_M": margin,
        "exp(-margin/tau_ss)_S": math.exp(-margin / ss_tau),
        "note": "P(err)~P(|Vid|<Vmeta)*factor; Vid distribution + Vmeta [U]; "
                "factor alone is NOT an error rate. 2-pt fit has 0 dof: "
                "tau/A_pre/t_pre not separable until log sweep (C3 S5.1)."}
    out["kickback_budget"] = {
        "dV_allow_uV_P": 100, "Cf2_pF_M": 1.0,
        "Qkick_max_fC_S": 100e-6 * 1e-12 / 1e-15,
        "note": "0.1 fC ceiling at [P] 100uV; measured Qkick [U]."}
    out["energy"] = {"pJ_per_decision_tt_M": 22,
        "power_uW_3ch_at_fs_S": {str(fs): round(22e-12 * fs * 3 * 1e6, 2)
                                  for fs in (4000, 8000, 16000, 64000)},
        "fs_U": None}
    out["offset_noise"] = {"sigma_offset_mV_M": 0.72, "sigma_noise_mV_U": None,
        "sigma_total_mV_if_noise_S": {str(s): round(math.hypot(0.72, s), 3)
                                      for s in (0.1, 0.25, 0.5, 1.0)},
        "note": "offset-class 0.72 must not be relabelled noise (C3)."}
    return out

# Registry priority: criteria scores [P] 0..5, weights swept for robustness.
PRIORITY = {  # crit, gap, readiness, product_blocker, evidence_cost_inverse
 "comparator": (5, 5, 4, 5, 3), "switch_D27": (5, 5, 3, 5, 2),
 "bandgap_bias": (4, 4, 3, 4, 2), "chop_az_cds": (3, 5, 2, 3, 1),
 "por": (4, 5, 2, 4, 2), "two_stage_miller": (3, 4, 4, 2, 4)}

def priority_ranking():
    base_w = (1, 1, 1, 1, 1)
    def score(v, w): return sum(a * b for a, b in zip(v, w))
    ranks = {}
    # sweep each weight 0.5..2x one-at-a-time [S robustness, not a decision]
    for i in range(5):
        for f in (0.5, 1.0, 2.0):
            w = list(base_w); w[i] *= f
            order = sorted(PRIORITY, key=lambda k: -score(PRIORITY[k], w))
            for r, k in enumerate(order):
                ranks.setdefault(k, []).append(r + 1)
    return {"base_score_P": {k: score(v, base_w) for k, v in PRIORITY.items()},
            "rank_range_weight_sweep_S": {k: [min(v), max(v)] for k, v in ranks.items()},
            "offline8_score_cited": {"comparator": 12, "switch": 11, "bandgap_bias": 10}}

# ---------- 2. Layout O1/O2 [E anchors, S combos; NO FIT] -------------------
GAP, GAP_RESERVE, ROUTING = 66.89, 99.89, 1.25   # kum2 [M arithmetic offline8]
NEED_SUB = GAP / ROUTING                          # 53.512 subtotal cut needed
REG_GATE_DELTA_UM2 = 633                          # [M] once, shared bias_gen
BIAS_ROW = (2.0, 11.0, 20.0)                     # low/nom/high kum2 [E roll-up]

def o1_net(pair_kum2, mult):
    """Net subtotal saving = deleted resistor pair - REG gate delta x mult."""
    return pair_kum2 - REG_GATE_DELTA_UM2 * mult / 1000.0

def o1_table():
    rows = {}
    for name, pair in (("1k_lo", 4), ("1k_hi", 8), ("350_lo", 25), ("350_hi", 50)):
        nets = [o1_net(pair, m) for m in (2.5, 4.0)]
        rows[name] = {"pair_kum2_E": pair,
            "net_subtotal_kum2_E": [round(min(nets), 2), round(max(nets), 2)],
            "total_relief_x1.25routing_S": [round(1.25 * min(nets), 2),
                                            round(1.25 * max(nets), 2)],
            "pct_of_gap66.89_S": [round(100 * 1.25 * min(nets) / GAP, 1),
                                  round(100 * 1.25 * max(nets) / GAP, 1)],
            "pair_exceeds_bias_row_high20": pair > BIAS_ROW[2]}
    return {"cases": rows,
        "breakeven_pair_kum2_E": [round(REG_GATE_DELTA_UM2 * m / 1000, 2)
                                  for m in (2.5, 4.0)],
        "double_count_flag": "350 pair 25-50 > entire bias_gen row high 20: "
            "roll-up cannot contain the full pair, so booking 22.5-48.4 "
            "against R0 double-counts unless baseline restated (D1). "
            "1k pair 4-8 fits inside row range.",
        "bookable": False, "gate": "signed baseline D1 + REG adoption (HOLD, MC FAIL retained)"}

def o2_geometry():
    # Int1 array 154x156/ch [M]; dummy overhead 50.8/3 ch [E]
    area, dummy_ch = 154 * 156, 50800 / 3
    func = area - dummy_ch
    # solve uniform dummy-ring width w: (154-2w)(156-2w)=func
    # 4w^2 -620w + (area-func)=0
    w = (620 - math.sqrt(620**2 - 16 * dummy_ch)) / 8
    side_save = w * 156 / 1000  # one shared vertical dummy side, kum2 [S geom]
    return {"array_kum2_ch_M": round(area / 1000, 3),
            "functional_kum2_ch_E": round(func / 1000, 2),
            "dummy_kum2_ch_E": round(dummy_ch / 1000, 2),
            "implied_ring_width_um_S": round(w, 1),
            "one_shared_side_kum2_S": round(side_save, 2),
            "a_3ch_row_2_interfaces_kum2_S": round(2 * side_save, 2),
            "a_pct_of_dummy_pool_S": round(100 * 2 * side_save / 50.8, 1),
            "c_edge_only_2_outer_sides_removed_kum2_S": round(2 * side_save, 2),
            "prior_fraction_cases_kum2_E": {str(f): round(50.8 * f, 1)
                                            for f in (0.25, 0.4, 0.5, 1.0)},
            "full_deletion_total_relief_S": round(50.8 * ROUTING, 2),
            "full_deletion_closes_gap": 50.8 * ROUTING >= GAP,
            "note": "Even 100% dummy deletion (matching basis destroyed, "
                    "rejected) relieves 63.5 < 66.89 gap. Geometry case (a) "
                    "~2 shared sides is far below 40% pool case: 40% needs "
                    "Int1+Int2 combined array (b) or narrower ring redesign, "
                    "not adjacency alone [S]. Ring width uniform assumption."}

def o1_o2_stacks():
    o2 = o2_geometry()
    combos = {}
    for oname, pair in (("O1_1k_mid", 6), ("O1_350_mid", 37.5)):
        for f in (0.25, 0.4, 0.5):
            for haircut in (0.0, 0.2):
                sub = (o1_net(pair, 3.25) + 50.8 * f) * (1 - haircut)
                combos[f"{oname}+O2_{int(f*100)}%_haircut{int(haircut*100)}%"] = {
                    "total_relief_kum2_S": round(sub * ROUTING, 1),
                    "residual_gap_S": round(GAP - sub * ROUTING, 1),
                    "residual_vs_reserve_S": round(GAP_RESERVE - sub * ROUTING, 1)}
    combos["O2_geometry_a_only"] = {
        "total_relief_kum2_S": round(o2["a_3ch_row_2_interfaces_kum2_S"] * ROUTING, 1),
        "residual_gap_S": round(GAP - o2["a_3ch_row_2_interfaces_kum2_S"] * ROUTING, 1)}
    return {"need_subtotal_cut_kum2": round(NEED_SUB, 2), "combos_S": combos,
            "fit_claimed": False,
            "caveat": "Residual<=0 in a combo is arithmetic on [E] pools, "
                      "NOT fit: [U] rows excluded, baseline unsigned, "
                      "adoption HOLD, matching/PEX/MC unproven."}

# ---------- 3. SEC comms-auth policy proof [P policy, S enumeration] -------
# Roles 0=none/public 1=read 2=operator 3=admin/cal 4=factory [P]
COMMANDS = {  # min role, state-changing?
 "read_energy": (1, False), "read_log": (2, False), "set_time": (2, True),
 "tariff_write": (2, True), "relay_control": (2, True),
 "cal_write": (3, True), "key_change": (3, True), "fw_update": (3, True),
 "factory_provision": (4, True), "trim_write": (4, True)}
LIFECYCLES = ("VIRGIN", "PROVISIONED_UNLOCKED", "LOCKED_FIELD", "DECOMMISSIONED")

def comms_allow(cmd, role, auth_ok, counter_fresh, lifecycle, audit_ready):
    min_role, mutating = COMMANDS[cmd]
    if lifecycle == "DECOMMISSIONED":
        return False
    if cmd in ("factory_provision", "trim_write") and lifecycle == "LOCKED_FIELD":
        return False  # factory path closed in field regardless of role [P]
    if not auth_ok or role < min_role:
        return False
    if mutating and not (counter_fresh and audit_ready):
        return False  # no unaudited / replayable mutation [P]
    return True

def comms_proof():
    total = viol = wired_viol = 0
    for cmd, role, auth, fresh, lc, audit in product(
            COMMANDS, range(5), (0, 1), (0, 1), LIFECYCLES, (0, 1)):
        total += 1
        min_role, mutating = COMMANDS[cmd]
        def invariant(allow):
            if not allow: return True
            if mutating and not auth: return False
            if role < min_role: return False
            if mutating and not fresh: return False
            if mutating and not audit: return False
            if lc == "DECOMMISSIONED": return False
            if cmd in ("factory_provision", "trim_write") and lc == "LOCKED_FIELD":
                return False
            return True
        viol += not invariant(comms_allow(cmd, role, auth, fresh, lc, audit))
        wired_viol += not invariant(True)  # dispatch wired through, no authz
    return {"combos": total, "policy_violations": viol,
            "wired_through_violations": wired_viol,
            "note": "Proves [P] policy logic only. DLMS suite0/HLS-GMAC "
                    "verified [M] is authentication primitive; T-07 stays "
                    "High because role authorization at dispatch, key-change "
                    "SET wiring [M not wired], counter/audit enforcement "
                    "are unscoped [U]. Licensed DLMS profile [U D-06]."}

def comms_sizing():
    return {"counter_wrap_years_S": {f"{b}bit@{r}/day": round(2**b / r / 365.25, 2)
                for b, r in ((16, 100), (32, 100), (32, 10000))},
            "audit_log_KB_S": {f"{n}entries_x{sz}B": round(n * sz / 1024, 1)
                for n, sz in ((256, 32), (1024, 32), (1024, 64), (4096, 64))},
            "audit_retention_days_S": {f"{n}entries@{r}/day": round(n / r, 1)
                for n, r in ((1024, 10), (1024, 100), (4096, 100))},
            "imem_reserve_B_M": 1666, "authz_code_size_B_U": None,
            "note": "NOR capacity / log medium / event rate [U]; sizes are "
                    "scenario arithmetic for owner picks, not a design."}

# ---------- 4. DFT/POR decision-sheet calcs [S on offline7 anchors] --------
def dft_sheet_calc():
    # scan-5% 51.9 kum2 [E], 5000 patterns/10MHz [S] offline7: 1.85/0.46/0.23 s
    return {"shift_time_s_die_S": {"1chain": 1.85, "4chain": 0.46, "8chain": 0.23},
            "pins_P": {"1chain": 4, "4chain": 10, "8chain": 18},
            "hours_per_1000_dies_S": {k: round(v * 1000 / 3600, 2) for k, v in
                                      (("1chain", 1.85), ("4chain", 0.46), ("8chain", 0.23))},
            "scan_area_kum2_E": 51.9, "coverage_U": None,
            "cpu_march_s_die_S": [0.82, 3.28], "mbist_ms_die_S": 164,
            "sram_pct_die_M": 28.6}

def por_window(vnom=3.3, vmin_op=None, ripple_pp=None, hyst=None,
               warn_sep=None, tol=None):
    """Window inequality [P form offline7]: slack = (Vnom-Vmin) - ripple
    - hysteresis - warn_separation - tolerance. Any [U] input -> abstain."""
    vals = dict(vmin_op=vmin_op, ripple_pp=ripple_pp, hyst=hyst,
                warn_sep=warn_sep, tol=tol)
    if any(v is None for v in vals.values()):
        return {"verdict": "ABSTAIN", "missing_U": [k for k, v in vals.items() if v is None],
                "slack_V": None}
    slack = (vnom - vmin_op) - ripple_pp - hyst - warn_sep - tol
    return {"verdict": "PASS" if slack >= 0 else "FAIL", "slack_V": round(slack, 3)}

def por_scenarios():
    return {"illustrative_S": {
        "roomy": por_window(vmin_op=2.7, ripple_pp=0.05, hyst=0.05, warn_sep=0.3, tol=0.05),
        "tight": por_window(vmin_op=3.0, ripple_pp=0.1, hyst=0.1, warn_sep=0.1, tol=0.05),
        "owner_inputs_absent": por_window()},
        "holdup_uF_effective_M_anchor": 833,
        "derated_nominal_uF_S": {str(f): round(833 / f) for f in (0.7, 0.5)},
        "note": "Scenario volts are [S] illustrations of the inequality, "
                "not thresholds; POR-1..7 values remain owner [U]."}

def run_all():
    return {"comparator": comparator_table(), "priority": priority_ranking(),
            "o1": o1_table(), "o2": o2_geometry(), "stacks": o1_o2_stacks(),
            "comms_proof": comms_proof(), "comms_sizing": comms_sizing(),
            "dft": dft_sheet_calc(), "por": por_scenarios(),
            "fit_claimed": False, "adoption_claimed": False,
            "live_spend": {"ngspice": 0, "mc": 0, "builds": 0}}

if __name__ == "__main__":
    import json; print(json.dumps(run_all(), indent=1))
