#!/usr/bin/env python3
"""AUTONOMY-013 Task D: recompute AFE/FW arithmetic from sourced inputs and
validate METRICS.json consistency. Offline, 0 sims. Labels: inputs are
[M] measured/file or [E] estimate as cited in AFE_AREA_LEDGER.md."""
import json, pathlib
HERE = pathlib.Path(__file__).parent
TOL = 0.002  # k um2 / B rounding

# --- AFE ledger inputs (k um2), smrecovery009 normalized nominal ---
ROWS = {  # low, nominal, high
    "bandgap_ref_shared_U": (75.0, 75.0, 75.0),
    "bias_gen_shared_E": (2.0, 11.0, 20.0),
    "decap_shared_E": (18.0, 24.0, 30.0),
    "int1_cap_x3_M": (72.072, 72.072, 72.072),   # 3 x 154x156 um drawn
    "int2_cap_x3_E": (18.0, 27.0, 36.0),
    "ota_x6_E": (56.490, 73.437, 90.384),        # 6 x 3766 gate x2.5/3.25/4.0
    "comparator_x3_U": (10.0, 15.0, 20.0),
    "switches_ls_x3_E": (10.0, 20.0, 30.0),
}
ROUTING_FRAC = (0.20, 0.25, 0.30)
PGA1_K = 16.0            # [E] MOS-Cl, routing inside estimate (009/010)
CHOP_DELTA_X3_K = 14.316  # [E] mission016 mc_aeic_area headline nominal
CHOP_DELTA_X6_K = 28.257
# Unledgered mission016 adders (sensitivities, NOT in headline):
CLAMP_GATE_UM2_PER_OTA = 20.0     # 4 x w10/l0.5 diode-stack [M sizes]
PGA_WL2_GATE_DELTA_UM2 = 468.0    # input pair 468->936 [M sizes, mission016 pga]
LAYOUT_MULT_NOMINAL = 3.25

def totals():
    out = {}
    for i, name in enumerate(("low", "nominal", "high")):
        sub = sum(v[i] for v in ROWS.values())
        out[name] = {"subtotal_k": round(sub, 3),
                     "routing_k": round(sub * ROUTING_FRAC[i], 3),
                     "total_k": round(sub * (1 + ROUTING_FRAC[i]), 3)}
    return out

def frame(w_um, h_um):
    keep = w_um * h_um / 1000.0
    usable = w_um * (h_um - 20) / 1000.0   # 10+10 um guard/rails [P]
    return {"w_um": w_um, "h_um": h_um, "keepout_k": round(keep, 3),
            "usable_k": round(usable, 3), "reserve90_k": round(0.9 * keep, 3)}

def margins(total_k, fr):
    return {k: round(fr[k] - total_k, 3)
            for k in ("keepout_k", "usable_k", "reserve90_k")}

def parity_height_um(total_k, kind):
    """Gross strip height at 1650 um width for total to exactly fit."""
    if kind == "keepout":  return total_k * 1000 / 1650
    if kind == "usable":   return total_k * 1000 / 1650 + 20
    if kind == "reserve90": return total_k * 1000 / (0.9 * 1650)
    raise ValueError(kind)

def compute():
    t = totals(); nom = t["nominal"]["total_k"]
    scenarios = {
        "baseline_no_pga": nom,
        "baseline_pga1": round(nom + PGA1_K, 3),
        "chop_x3_pga1": round(nom + PGA1_K + CHOP_DELTA_X3_K, 3),
        "chop_x6_pga1": round(nom + PGA1_K + CHOP_DELTA_X6_K, 3),
        "chop_x3_pga3": round(nom + 3 * PGA1_K + CHOP_DELTA_X3_K, 3),
    }
    frames = {"A_1650x200": frame(1650, 200), "B_1650x250": frame(1650, 250),
              "C_1650x275": frame(1650, 275), "Cplus_1650x290": frame(1650, 290),
              "Cplus_1650x300": frame(1650, 300)}
    grid = {s: {f: margins(tot, fr) for f, fr in frames.items()}
            for s, tot in scenarios.items()}
    unledgered = {
        "clamp_x3_layout_k": round(CLAMP_GATE_UM2_PER_OTA * LAYOUT_MULT_NOMINAL * 3 * 1.25 / 1000, 3),
        "pga_wl2_if_gate_x_mult_k": round(PGA_WL2_GATE_DELTA_UM2 * LAYOUT_MULT_NOMINAL / 1000, 3),
        "pga_wl2_if_footprint_k": round(PGA_WL2_GATE_DELTA_UM2 / 1000, 3),
    }
    unledgered["range_total_k"] = [
        round(unledgered["clamp_x3_layout_k"] + unledgered["pga_wl2_if_footprint_k"], 3),
        round(unledgered["clamp_x3_layout_k"] + unledgered["pga_wl2_if_gate_x_mult_k"], 3)]
    fw = {"baseline_B": 14718, "integrated_authz_B": 16016,
          "overlay_isolated_B": 14708, "gate_max_B": 14745, "imem_B": 16384}
    fw["overlay_gate_margin_B"] = fw["gate_max_B"] - fw["overlay_isolated_B"]
    fw["overlay_reserve_B"] = fw["imem_B"] - fw["overlay_isolated_B"]
    fw["overlay_reserve_pct"] = round(100 * fw["overlay_reserve_B"] / fw["imem_B"], 2)
    fw["integrated_gate_margin_B"] = fw["gate_max_B"] - fw["integrated_authz_B"]
    return {"ledger_totals": t, "scenarios_k": scenarios, "frames": frames,
            "margins_k": grid, "unledgered_mission016": unledgered,
            "parity_height_um": {s: {k: round(parity_height_um(tot, k), 1)
                                     for k in ("keepout", "usable", "reserve90")}
                                 for s, tot in scenarios.items()},
            "fw": fw,
            "gate_delta_check_um2": 960.0 + 120.0 + 4.8}  # =1084.8; 016 README table typo 60 for mpref row

def validate_metrics(m, c):
    errs = []
    def chk(cond, msg):
        if not cond: errs.append(msg)
    chk(m["blockers"]["parent_open"] == 12, "parent_open != 12")
    chk(m["blockers"]["parent_retired"] == 0, "parent_retired != 0")
    chk(m["cpa"] == "UNKNOWN", "CPA must stay UNKNOWN")
    chk(m["production_approved"] is False, "production must not be approved")
    chk(abs(m["afe"]["nominal_k"] - c["ledger_totals"]["nominal"]["total_k"]) < TOL, "AFE nominal mismatch")
    chk(abs(m["afe"]["optionC_usable_margin_chop_x3_k"]
            - c["margins_k"]["chop_x3_pga1"]["C_1650x275"]["usable_k"]) < TOL, "OptionC margin mismatch")
    chk(m["afe"]["fit_claim"] is False, "fit claim must be False")
    chk(m["fw"]["overlay_isolated_B"] == c["fw"]["overlay_isolated_B"], "FW size mismatch")
    s = m["sim_success_mission016"]
    chk(s["used"] == s["chopper_used"] + s["pga_used"] + s["mc_used"], "sim used sum")
    chk(s["rc0"] <= s["used"], "rc0 > used")
    for a in m["agents"]:
        chk(a["qualification_level"] in ("L0_seeded", "L1_holdout_analytic",
                                        "L2_prospective", "NOT_QUALIFIED"),
            f"bad agent level {a}")
        chk(a["qualification_level"] != "L2_prospective" or a.get("prospective_evidence"),
            f"L2 without prospective evidence {a['name']}")
    for cand in m["verified_candidates"]:
        chk(cand["production_approved"] is False, f"candidate approved {cand['name']}")
    return errs

if __name__ == "__main__":
    c = compute()
    (HERE / "results.json").write_text(json.dumps(c, indent=1) + "\n")
    m = json.loads((HERE / "METRICS.json").read_text())
    errs = validate_metrics(m, c)
    print(json.dumps(c, indent=1))
    print("VALIDATION:", "PASS" if not errs else f"FAIL {errs}")
    raise SystemExit(1 if errs else 0)
