#!/usr/bin/env python3
"""MISSION003 slice D offline arithmetic. No live sims. Anchors are recorded
evidence cited in REPORT.md; this file only derives ratios/budgets/ledgers."""
import json, math, pathlib

OUT = pathlib.Path(__file__).with_name("results.json")

# --- retained FAIL anchors [M record] ---
FAIL = dict(fnoicor1_sndr_db=[78.5, 78.7], sndr_gate_db=85.0,
            mv20_ceiling_db=72.77, k_max=1.320, k_max_ss125=1.319582,
            k_f1=3.38, chop_cold_uv=[3872.9, 5411.1], chop_gate_uv=500.0,
            afe_keepout_mm2=0.330, afe_nominal_mm2=0.3962)

# --- chopping cold ---
chop = dict(
    pair_avg_cold_uv={"ron20": 5411.1, "ron100": 4953.6, "ron300": 3872.9},
    nochop_cold_uv=429.6, nochop_tt_uv=7.9,
    fs4_cold_uv=2357.9, fs8_cold_uv=2245.4,
    kick_cold_mv=dict(out=[-46.6, 5.4], n1=[-37.4, 5.3], nb_cascn=[-23.4, 36.7]),
    kick_other_max_mv=dict(out_n1=0.2, nb=0.4),
    nb_op_v=dict(cold=1.791, ss=1.683, tt=1.458, ff=1.233, hot=1.074),
)
chop["cold_over_gate_x"] = {k: round(v/500, 2) for k, v in chop["pair_avg_cold_uv"].items()}
chop["cold_over_nochop_x"] = {k: round(v/chop["nochop_cold_uv"], 2)
                              for k, v in chop["pair_avg_cold_uv"].items()}
chop["ron300_vs_ron20_pct"] = round(100*(3872.9/5411.1-1), 1)   # error FALLS as ron rises
chop["fs_dilution_check_uv"] = {  # per-swap error diluted by swap rate [D]
    "fs4_pred": round(429.6 + (4953.6-429.6)/2, 1), "fs4_meas": 2357.9,
    "fs8_pred": round(429.6 + (4953.6-429.6)/4, 1), "fs8_meas": 2245.4}
chop["nb_cold_minus_tt_mv"] = round(1000*(1.791-1.458))
chop["discriminating_matrix_cap"] = dict(ablation=6, break_before_make=4,
    ideal_nb_decap=5, corner_decomp=6, ron_extension=4, controls=3, contingency=4)
chop["discriminating_matrix_total"] = sum(chop["discriminating_matrix_cap"].values())
chop["early_stop_decks"] = 6+4+5  # ablation+BBM+ideal-nb all fail => intrinsic, stop

# --- Cpg staged proposal (decision-driven, << 408) ---
cpg = dict(
    anchors_mv=dict(base_typ=403.3, cpg5_typ=39.5, cpg5_ss=43.9,
                    cpg20_typ=0.0, cpg20_ss=0.7),
    vref_peak_v=dict(cpg5_typ=1.359, cpg5_ss=1.386, cpg20_ss=1.219, final=1.216),
    settle10_us=dict(cpg5_ss=1.93, cpg20_ss=4.71),
    area_kum2_mim20=dict(pf5=3.458, pf10=6.935, pf15=10.414, pf20=13.896),
    prior_matrix_decks=408,
    stages_max=dict(A_value_topology=12, B_corner_bundles=16, C_ramp_brownout=20,
                    D_ac_psrr_leak_captype=18, E_confirmation_capcorner=12,
                    contingency_inside=12),
)
cpg["cap_total"] = sum(cpg["stages_max"].values())
cpg["expected_if_10pf_passes_A_no_oneup"] = 12+12+10+15+9  # branches not taken
cpg["reduction_vs_408_pct"] = round(100*(1-cpg["cap_total"]/408), 1)
cpg["cpg5_ss_margin_to_50_mv"] = round(50-43.9, 1)
cpg["cpg5_ss_margin_to_40_target_mv"] = round(40-43.9, 1)  # fails 20%-margin target

# --- AFE area ledger (nominal, totals over 3ch + shared) [M record] ---
blocks = [  # name, nominal kum2, label
    ("bandgap+reference (shared)", 75.0, "U"), ("bias_gen+REG incr (shared)", 11.0, "E"),
    ("decap supply+bias (shared)", 24.0, "E"), ("Int1 cap arrays x3", 72.0, "M"),
    ("Int2 cap arrays x3", 27.0, "E"), ("OTA x6 (Int1+Int2)", 73.0, "E"),
    ("comparators x3", 15.0, "U"), ("switches+level-shift D-27 x3", 20.0, "E"),
]
subtotal = sum(b[1] for b in blocks); routing = round(0.25*subtotal, 2)
afe = dict(blocks=[dict(name=n, nominal_kum2=a, label=l) for n, a, l in blocks],
           subtotal_kum2=subtotal, routing_guard_kum2=routing,
           nominal_total_kum2=subtotal+routing, keepout_kum2=330.0,
           reserve_target_kum2=297.0)
afe["gap_keepout_kum2"] = round(afe["nominal_total_kum2"]-330, 2)
afe["gap_reserve_kum2"] = round(afe["nominal_total_kum2"]-297, 2)
afe["routing_overlap50_total_kum2"] = round(subtotal+routing/2, 2)
adders = dict(cpg10_mim=6.935, cpg15_mim=10.414, cpg20_mim=13.896,
              chop_switches_int1x3=[1.0, 3.0], pga8_plus_chop=21.0, pga8_alone=18.0)
afe["adders_kum2"] = adders
for name, add in [("nominal+cpg10", 6.935), ("nominal+cpg15", 10.414),
                  ("nominal+cpg10+pga8chop", 6.935+21.0)]:
    tot = afe["nominal_total_kum2"]+add
    afe[name] = dict(total_kum2=round(tot, 2), gap_keepout=round(tot-330, 2),
                     gap_reserve=round(tot-297, 2),
                     strip_height_needed_um_at_1650w=round(tot*1000/1650))
afe["saving_stacks_kum2"] = dict(conservative=[22, 31], moderate=[35, 48],
                                 aggressive=[60, 95])
afe["required_saving_pct_of_nominal_cpg10"] = round(
    100*afe["nominal+cpg10"]["gap_keepout"]/afe["nominal+cpg10"]["total_kum2"], 1)

# --- C05 hot evidence [M record] ---
hot = dict(sc_uv=dict(ff_v36_t125=10.1, tt_t125=9.9, ss_t125=11.6, ff_t125=8.4,
                      ss_v30_t125=6.6, typical_v36=103.5),
           pm_deg=dict(tt_t125=28.32, ff_t125=28.44, ff=28.43, tt=30.65),
           chop_hot_pair_avg_uv=dict(ron20=58.6, ron100=4.4, ron300=90.8),
           flicker_nd_f1_ss125_uv=18.52, flicker_nd_f0_ss125_uv=5.53,
           afe3_worst_sat_ff_t125_mv=237, nb_hot_v=1.074, nb_tt125_v=1.512)
hot["sc_margin_x_vs_500"] = {k: round(500/v, 1) for k, v in hot["sc_uv"].items()
                             if k != "typical_v36"}
hot["pm_margin_deg_vs_28"] = {k: round(v-28, 2) for k, v in hot["pm_deg"].items()}

res = dict(status="offline only; 0 live decks; C35/POR42 reserved not executed",
           retained_fails=FAIL, chop_cold=chop, cpg_proposal=cpg, afe=afe, c05_hot=hot)
if __name__ == "__main__":
    OUT.write_text(json.dumps(res, indent=1)+"\n")
    print(json.dumps({k: res[k] for k in ("cpg_proposal",)}, indent=1))
    print("AFE nominal", afe["nominal_total_kum2"], "gap", afe["gap_keepout_kum2"],
          "| +Cpg10", afe["nominal+cpg10"], "| chop cap", chop["discriminating_matrix_total"])
