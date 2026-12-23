#!/usr/bin/env python3
"""Mission025 layout checker: geometry overlap/containment/congestion +
ledger arithmetic. Offline arithmetic only, 0 sims. Stdlib only.
Usage: python3 check_layout.py [--json]  (reads JSON beside this file)"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
geo = json.loads((HERE / "placement_geometry.json").read_text())
led = json.loads((HERE / "ledger_inputs.json").read_text())
F = led["frame"]; USABLE, RESERVE = F["usable"], F["reserve90"]
out = {"sims_run": 0, "no_fit_claim": True}

def margins(total):
    return {"total": round(total), "usable_margin": round(USABLE - total),
            "reserve90_margin": round(RESERVE - total),
            "parity_gross_h_um": round(total / F["w"] + F["exclusion_h"], 2),
            "verdict": "FAIL" if total > USABLE else "usable-arithmetic-only"}

# --- ledger reconciliation ---
r = led["headline_rows_M"]
sub = sum(r[k] for k in ["bandgap_U","bias","decap","int1_cap_x3_drawn",
          "int2_cap_x3","ota_x6_gate3766ea_x3p25","comparator_x3_U","switches_x3"])
head = sub + r["routing_guard_25pct"] + r["pga_x1"] + r["chopper_delta_x3"] \
       + r["clamp_x3"] + r["pga_wl_x2"]
out["headline_check"] = {"subtotal_recomputed": sub, "subtotal_booked": r["subtotal"],
    "routing_25pct_recomputed": round(0.25 * sub), "total_recomputed": head,
    "total_booked": r["headline_total"], **margins(head)}
g = led["given_totals_to_reconcile"]; o = led["old_booking_mission024"]
out["given_totals"] = {k: margins(v) for k, v in g.items()}
out["given_totals_bridge"] = {
  "Ax3B_old": f"{head}+3*{o['A_per_ota_layout']}+{o['B_x3_rounded_booked']}="
              f"{head+3*o['A_per_ota_layout']+o['B_x3_rounded_booked']}",
  "Ax3_core125x3_noB": head + 3*o["A_per_ota_layout"] + o["core125_x3"],
  "Ax3_Bold_core125x3": head + 3*o["A_per_ota_layout"] + o["B_x3_rounded_booked"] + o["core125_x3"],
  "Ax6_B_arithmetic": head + 6*o["A_per_ota_layout"] + o["B_x6_basis"],
  "Ax6_B_as_printed": g["plus_Ax6_B_as_printed_mission024"],
  "x6_discrepancy_um2": head + 6*o["A_per_ota_layout"] + o["B_x6_basis"]
                        - g["plus_Ax6_B_as_printed_mission024"],
  "x6_note": "printed 432867 implies B_x6=600, but stated basis 150+6*80=630; "
             "30 um2 unexplained rounding/underbooking, arithmetic value 432897 used hereafter",
  "core125_per_ota_check": f"gate {o['core125_gate_delta_per_ota']}*3.25*1.25="
                           f"{o['core125_gate_delta_per_ota']*3.25*1.25:.1f} ~ {o['core125_layout_routing_per_ota']}"}

# --- Candidate A device-count rebuild ---
devs = led["candidate_A_devices_per_ota"]
for d in devs: d["gate_um2"] = round(d["count"] * d["w"] * d["l"] * d["m"], 1)
gate_table = sum(d["gate_um2"] for d in devs if d["in_mission024_table"])
gate_corr = sum(d["gate_um2"] for d in devs)
m = led["candidate_A_corrected_model_E"]
shared_gate = 0.6 * 6.0 * 16  # Xtr_ref m16
def a_total(n, model="nominal"):
    if model == "nominal":
        per = gate_corr * m["layout_factor_nominal"] + m["register_allowance_per_ota_nominal"]
        shared = shared_gate * m["layout_factor_nominal"] + 200 + 600
        return (n * per + shared) * (1 + m["routing_guard_frac_nominal"])
    if model == "low":
        L = m["low"]; per = gate_corr * L["layout_factor"] + L["register_per_ota"]
        shared = shared_gate * L["layout_factor"] + L["rset"] + L["decoder_shared"]
        return (n * per + shared) * (1 + L["routing_frac"])
    H = m["high"]; per = gate_corr * H["layout_factor"] + H["decoder_plus_register_per_ota"]
    shared = shared_gate * H["layout_factor"] + H["rset_shared"]
    return (n * per + shared) * (1 + H["routing_frac"])
out["candidate_A"] = {"devices": devs, "gate_in_mission024_table_um2": gate_table,
  "gate_corrected_before_decoder_um2": gate_corr,
  "old_claim_gate_approx": o["A_gate_claimed_approx"],
  "gate_at_old_factor_2p75": round(gate_corr * 2.75, 1),
  "gate_at_ota_factor_3p25": round(gate_corr * 3.25, 1),
  "old_booked_per_ota": o["A_per_ota_layout"],
  "trim_zone_gross_per_ota": m["trim_zone_gross_per_ota"],
  "zone_vs_old_booked_ratio": round(m["trim_zone_gross_per_ota"] / o["A_per_ota_layout"], 2),
  "corrected_total": {f"x{n}_{k}": round(a_total(n, k)) for n in (3, 6)
                      for k in ("low", "nominal", "high")},
  "corrected_nominal_amortised_per_ota": {f"x{n}": round(a_total(n) / n) for n in (3, 6)}}

# --- Candidate B ---
b = led["candidate_B_devices"]; bc = b["corrected_nominal_before_routing"]
def b_total(n): return (bc["shared_generator_allowance_incl_ctat_layout"]
                        + n * bc["per_ota_guard_layout_plus_rguard_allowance"]) * 1.25
out["candidate_B"] = {"old_x3": o["B_x3_rounded_booked"], "old_x6_basis": o["B_x6_basis"],
  "guard_gate_per_ota": b["per_ota_guard_gate"],
  "guard_gate_x3p25_alone": round(b["per_ota_guard_gate"] * 3.25),
  "old_booked_per_ota": o["B_per_ota"],
  "corrected_nominal_x3": round(b_total(3)), "corrected_nominal_x6": round(b_total(6))}

# --- corrected case totals ---
cases = {}
for n in (3, 6):
    cases[f"Acorr_x{n}_Bold"] = head + a_total(n) + (o["B_x3_rounded_booked"] if n == 3 else o["B_x6_basis"])
    cases[f"Acorr_Bcorr_x{n}"] = head + a_total(n) + b_total(n)
    cases[f"Acorr_Bcorr_core125_x{n}"] = cases[f"Acorr_Bcorr_x{n}"] + (o["core125_x3"] if n == 3 else o["core125_x6"])
    cases[f"core125_only_x{n}"] = head + (o["core125_x3"] if n == 3 else o["core125_x6"])
out["corrected_cases"] = {k: margins(v) for k, v in cases.items()}

# --- bandgap / routing pricing vs corrected A+B x3 ---
deficit = cases["Acorr_Bcorr_x3"] - USABLE
out["bandgap_routing_pricing"] = {
  "reference_case": "Acorr_Bcorr_x3", "usable_deficit": round(deficit),
  "reserve_deficit": round(cases["Acorr_Bcorr_x3"] - RESERVE),
  "bandgap_booked_U": 75000, "verified_ref_cells_subsumed": 19548,
  "bandgap_breakeven_usable_routing_fixed": round(75000 - deficit),
  "bandgap_breakeven_usable_routing_25pct_linked": round(75000 - deficit / 1.25),
  "routing_booked": 79377, "routing_per_point_um2": round(0.01 * sub),
  "routing_breakeven_usable": round(79377 - deficit),
  "routing_breakeven_frac_of_subtotal": round((79377 - deficit) / sub, 3),
  "keepout_per_plus5um_h": {"usable_gain": 5 * 1650, "reserve_gain": round(0.9 * 5 * 1650)}}

# --- geometry ---
def expand(variant):
    zones = [dict(z, channel="shared") for z in variant["shared_zones"]]
    for i, dx in enumerate(geo["channel_offsets_x"]):
        for z in variant["per_channel_zones"]:
            zones.append(dict(z, x=z["x"] + dx, channel=f"ch{i}"))
    return zones
def check(name, variant):
    zones = expand(variant); W, H = geo["frame"]["w"], geo["frame"]["h_gross"]
    contain = [f"{z['channel']}:{z['name']} x{z['x']}..{z['x']+z['w']} y{z['y']}..{z['y']+z['h']}"
               for z in zones if z["x"] < 0 or z["y"] < 0 or z["x"]+z["w"] > W or z["y"]+z["h"] > H]
    overlaps = []
    for i, a in enumerate(zones):
        for c in zones[i+1:]:
            ox = min(a["x"]+a["w"], c["x"]+c["w"]) - max(a["x"], c["x"])
            oy = min(a["y"]+a["h"], c["y"]+c["h"]) - max(a["y"], c["y"])
            if ox > 0 and oy > 0:
                overlaps.append({"a": f"{a['channel']}:{a['name']}",
                                 "b": f"{c['channel']}:{c['name']}", "overlap_um2": ox * oy})
    placed_ch = sum(z["w"] * z["h"] for z in zones if z["channel"] != "shared")
    spare_usable = USABLE - placed_ch
    demand = sum(geo["unplaced_demand_um2"].values())
    stack = sum(v for k, v in variant["stack_int1_um"].items() if k != "gaps")
    trim = next(z for z in zones if z["name"] == "trim_zone_gross")
    ota = next(z for z in zones if z["name"] == "int1_ota")
    return {"zones": zones, "containment_violations": contain, "overlaps": overlaps,
      "overlap_total_um2": sum(x["overlap_um2"] for x in overlaps),
      "stack_int1_um": stack, "frame_h_gross": H, "stack_excess_um": stack - H,
      "placed_channel_zones_um2": placed_ch, "spare_in_usable_um2": spare_usable,
      "unplaced_demand_um2": demand, "congestion_margin_um2": spare_usable - demand,
      "trim_ota_gap_um": trim["x"] - (ota["x"] + ota["w"]),
      "geometry_verdict": "FAIL" if contain or overlaps or stack > H else "PASS-geometry-only",
      "congestion_verdict": "FAIL" if spare_usable < demand else "PASS-area-only"}
out["geometry_v1"] = check("v1", geo["v1_literal_stack_reconstruction"])
out["geometry_v2"] = check("v2", geo["v2_concrete_change"])
# bridge: checker congestion (gross trim zone, old A/B absent) vs ledger deficit
out["congestion_bridge_note"] = ("placed zones 239202 vs ledger rows for same blocks 231509 "
  "(trim gross 7920 + zone-vs-row net -227); placed+unplaced demand=436660 vs corrected "
  "ledger total ~436631: 29 um2 closeness is arithmetic coincidence (A+B corrected ~7665 "
  "vs zone excess 7693), not independent validation. Both FAIL, neither is a fit.")

if "--json" in sys.argv:
    print(json.dumps(out, indent=1)); sys.exit(0)
print("Mission025 layout checker (0 sims, no fit claim)")
for k, v in out["given_totals"].items():
    print(f"given {k}: total {v['total']} usable {v['usable_margin']:+} "
          f"reserve {v['reserve90_margin']:+} parityH {v['parity_gross_h_um']}")
print("x6 discrepancy:", out["given_totals_bridge"]["x6_discrepancy_um2"], "um2")
A = out["candidate_A"]
print(f"A gate table {A['gate_in_mission024_table_um2']} corrected {A['gate_corrected_before_decoder_um2']} "
      f"(old claim ~{A['old_claim_gate_approx']}, booked {A['old_booked_per_ota']}/OTA, "
      f"zone {A['trim_zone_gross_per_ota']}/OTA x{A['zone_vs_old_booked_ratio']})")
print("A corrected totals:", A["corrected_total"])
for k, v in out["corrected_cases"].items():
    print(f"corrected {k}: total {v['total']} usable {v['usable_margin']:+} reserve {v['reserve90_margin']:+}")
for name in ("geometry_v1", "geometry_v2"):
    g2 = out[name]
    print(f"{name}: {g2['geometry_verdict']} containment={len(g2['containment_violations'])} "
          f"overlaps={len(g2['overlaps'])} ({g2['overlap_total_um2']} um2) stack={g2['stack_int1_um']} "
          f"excess={g2['stack_excess_um']} placed_ch={g2['placed_channel_zones_um2']} "
          f"spare={g2['spare_in_usable_um2']} demand={g2['unplaced_demand_um2']} "
          f"congestion {g2['congestion_margin_um2']:+} {g2['congestion_verdict']}")
print("bandgap/routing:", json.dumps(out["bandgap_routing_pricing"]))
