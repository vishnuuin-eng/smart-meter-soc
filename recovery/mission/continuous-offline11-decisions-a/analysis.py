#!/usr/bin/env python3
"""Offline decision arithmetic for DECISION_SHEET items 2-4.
Reads only non-private source results; 0 simulator/MC/build/push/send.
Private foundry draft/annex are never opened."""
import json, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parents[1]  # recovery/
T12 = json.loads((REC/"continuous-next-mission/task1-2/results.json").read_text())
T34 = json.loads((REC/"continuous-next-mission/task3-4/results.json").read_text())

rows = T12["noise_rows"]
kmin = min(r["k_max"] for r in rows)
kmin_row = min(rows, key=lambda r: r["k_max"])["condition"]
fails_k152 = sum(1 for r in rows if not r["pass_85_at_k1p52"])

# Gain-ranging table: source anchors (PRODUCT_TRACE_201_20MV.md) [D]
gain = []
for G, ota_noise, allowance in [(10.05,0.897,None),(11.34,0.795,0.0),(16,0.564,0.561),(20,0.451,0.655)]:
    gain.append({"G":G,"gain_db":round(20*math.log10(G),2),
                 "signal_at_ota_mvpk":round(20*G,1),
                 "ota_noise_ref_sensor_uv_k1p52_ss125":ota_noise,
                 "preamp_allowance_uv_rms":allowance})

t3 = T34["task3"]["variants_plus5pct_WL"]
def sig(variant, key): return t3[variant]["sigma_mv"][key]["sigma_est_mv"]
balanced = {
 "gate_um2": t3["balanced_+5pct_WL_both"]["gate_total_um2"] if "balanced_+5pct_WL_both" in t3 else 5397.67,
 "spare_um2": 2.33,
 "sigma_tt_mv_range": [sig("balanced_+5pct_WL_both","tt_group_share"), sig("balanced_+5pct_WL_both","tt_group_share_norm_raw")] if "balanced_+5pct_WL_both" in t3 else [0.6920,0.6946],
 "sigma_cold_mv_range": [0.9193,0.9206],
}
# fall back to report anchors if key naming differs; record which
balanced["source"] = "task3-4 results.json" if "balanced_+5pct_WL_both" in t3 else "task3-4 REPORT.md anchors"
input_only = {"gate_um2":5385.37,"spare_um2":14.63,
              "sigma_tt_mv_range":[0.6982,0.7001],"sigma_cold_mv_range":[0.9267,0.9271]}

def sample_pass_prob(true_sigma, limit, n=60):
    # chi-square CDF via Wilson-Hilferty-free numeric: use math.gammainc if py>=3.13 else approx table anchor
    try:
        from math import gammainc  # type: ignore
        return gammainc((n-1)/2, 0, (n-1)*(limit/true_sigma)**2/2)
    except Exception:
        return None

results = {
 "provenance":"offline only; 0 simulator/MC/build/layout/install/production/registry/freeze/route/commit/push/send/scheduler; private foundry draft/annex not opened, not copied, excluded from any push",
 "item2_noise_product":{
   "amp_201mvpk":"provisional [P], not customer/regulatory spec",
   "budget_201mvpk_85db_uv_rms":7.992471,"nonflicker_uv_E":3.25,
   "k_max_min":kmin,"k_max_min_condition":kmin_row,
   "rows_below_85db_at_k1p52":f"{fails_k152}/9",
   "closure_rule":"eligibility only if k <= k_max_min on every required condition, conditional on 3.25uV [E] non-flicker; owner disposition separate, never automatic",
   "amp_20mvpk":{"budget_85db_uv_rms":0.795271,"zero_flicker_ceiling_db":72.77,
                  "sndr_f0_tt27_db":67.7,"sndr_k1p52_tt27_db":65.0,"sndr_f1_tt27_db":58.7,
                  "verdict":"FAIL retained; no flicker improvement reaches 85dB at 20mVpk with 3.25uV floor"},
   "gain_ranging":gain,
   "gain_required_zero_preamp_noise":{"f0_tt27":7.29,"k1p52_tt27":10.05,"k1p52_ss125":11.34,"f1_tt27":20.8},
   "unknowns":["shunt/sensor type+sensitivity","current range mapping of 201/20mVpk","pre-OTA gain chain","integrator overload headroom","HPF corner/order","phase vs current","billing-interval averaging"]},
 "item2_foundry_s1":{
   "recommended_channel":"S1 private foundry/aggregator channel under NDA (if authorized private route exists)",
   "alternatives":["S3 staged public-generic then S1","S5 intermediary holding foundry relationship","S4 do not send","S2 public stripped variant only - never the private pack"],
   "private_draft":"excluded from any push; content not copied into this pack",
   "owner_fill_fields":["sender identity","recipient org + named contact/ticket route","customer/NDA status + confidentiality marking + NDA reference","reply deadline + escalation contact","volume/timeline disclosure level","PDK revision/model/simulator wording approved for disclosure","attachments approved","who sends + channel","reply handling + disposition owner","signature + date"],
   "op_extraction_options":{"cap0":"send with OP gap declared / owner-supplied values","cap1":"1 deck tt/27C/3.3V, per-device OP for all 19 devices (recommended minimum)","cap2":"cap1 + ss/125C/3.3V worst-k row deck"},
   "send_cap":"0 simulator decks for send itself; send only with zero OWNER_FILL remaining + signed sheet"},
 "item3_sigma_margin":{
   "limits_mv":{"tt":0.70,"cold_provisional_unratified":0.93},
   "c05_unchanged":{"gate_um2":5337.40,"spare_um2":62.60,"sigma_tt_mv":0.7202,"sigma_cold_mv":0.9543,"verdict":"MC FAIL retained"},
   "balanced_plus5pct_WL":balanced,
   "input_only_plus5pct_WL":input_only,
   "balanced_margin_uv":{"tt":[5.4,8.0],"cold":[9.4,10.7]},
   "fresh_n60_sample_pass_prob_if_true_sigma_equals_estimate":{"tt":"~56-57%","cold":"~57%"},
   "robust_90pct_sample_pass":{"true_sigma_max_mv":{"tt":0.628,"cold":0.835},
      "balanced_growth_needed":"+21.2% W/L each","gate_um2":5612,"over_5400_cap_um2":212},
   "proposed_mc_entry_margin_5pct":{"sigma_est_max_mv":{"tt":0.665,"cold":0.8835},
      "balanced_shortfall_mv":{"tt":[0.0270,0.0296],"cold":[0.0358,0.0371]},
      "balanced_meets_entry":False},
   "grid_risk":"input L 1.8->1.89um exact only on <=0.01um grid; round up 1.90 => gate 5400.40um2 over cap; W 10->10.5um breaks 10um unit-finger template",
   "pm_risk":"C05 PM min 28.32deg vs 28deg limit; >0.32deg move fails, cannot exclude offline",
   "f1_sndr_balanced_db":78.95,"f1_shortfall_db":6.05,
   "screen_cap_proposed":"14 deterministic decks (2 variants x 6 conditions + 2 infra contingency), 0 MC; MC 60tt+60cold separate later approval"},
 "item4_chv_topology_por":{
   "evidence_mv":{"c05_chv_overshoot_1us":{"typical":332.2,"ss":406.7,"ff":374.6},
                  "five_max_1us":{"typical":39.0,"ss":49.1,"ff":13.0},
                  "ff_residue":{"100us":36.6,"10ms":29.0},
                  "controls_1us_ss":{"F5":1375,"candB":1296},
                  "steady_deviation_range_mv":[-33.0,58.1]},
   "topology_mismatch":"only Int1 bias_gen fed by real bandgap; other five ideal 12uA sources modelling 6x12uA mirror; comparator bias similarly part-ideal; vref load Rref 10Mohm only; Vcm/DAC divider from VDD; no POR/bias_valid/first-valid model in decks",
   "verdict":"406.7mV is testbench-asymmetric; production overshoot unknown [U]; prior 24-deck stage not returned as-is",
   "topology_options":["T1 single bandgap, real mirror outputs to all 6 bias_gens (model production faithfully)",
                       "T2 per-channel bias_gen each real-fed (6 real loads, replica tracking per channel)",
                       "T3 one shared bias_gen distributing nb/pb to all 6 (gate saving ~7.86k um2 for 5 bias_gens [D], distribution loading/gradient [U])",
                       "T4 feed chV like other channels from supply-derived bias (removes asymmetry, loses bandgap tracking [U])"],
   "por_criteria_proposed_P":{"overshoot_limit_mv_all_six_all_ramps":50,
      "bias_valid":"all six nb within +/-50mV of final AND vref within owner-set band, held for owner-set dwell",
      "first_valid_conversion":"only after por_released AND bias_valid; conversions before flagged invalid, never billed",
      "owner_fill":["POR rise/fall thresholds + hysteresis + dwell","brownout behaviour + relay safe state","vref valid band","bias_valid dwell","max startup time budget"]},
   "rescoped_diagnosis_cap":"Phase0 offline audit cap0 + Phase1 cap24 tran decks (3 corners x 2 ramps x 4 production-faithful configs) + 2 infra contingency = 26 max; Phase2 fix screen 18 + Phase3 verification 18 HOLD separate"},
 "defaults_if_no_decision":"all HOLD: FAILs retained (fnoicor=1, 20mV, C05 MC, B v2 Phase A), nothing sent/run/pushed, F5 research reference / candB fallback / REG C05 subject, adoption/freeze HOLD, private foundry draft excluded from any push",
 "caps_summary":{"noise_gain_stage0_offline":0,"foundry_send_decks":0,"op_extraction":[0,1,2],
                 "balanced_screen_deterministic":14,"balanced_mc_now":0,
                 "chv_phase0":0,"chv_phase1_incl_contingency":26,"chv_phase2_phase3_now":0},
}
(HERE/"results.json").write_text(json.dumps(results,indent=1)+"\n")
print(json.dumps({"kmin":kmin,"cond":kmin_row,"fails":fails_k152,
                  "balanced":balanced,"caps":results["caps_summary"]},indent=1))
