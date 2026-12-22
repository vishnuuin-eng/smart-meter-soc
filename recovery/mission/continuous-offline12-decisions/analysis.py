#!/usr/bin/env python3
"""Offline12 decisions prep. Reads offline11 A/B + diagnostic REPORT numbers
(transcribed below with source tags; no live run). Derives manifests,
couplings and caps only. 0 simulator/MC/build/layout/send/push."""
import json, pathlib
HERE = pathlib.Path(__file__).resolve().parent
MISSION = HERE.parent

# --- sourced inputs [M] from offline11 A/B results.json + diagnostic REPORT ---
k_max_min = 1.319582            # ss/125C, decisions-a
owner_fill_foundry = [          # decisions-a, names only
 "sender identity","recipient org + named contact/ticket route",
 "customer/NDA status + confidentiality marking + NDA reference",
 "reply deadline + escalation contact","volume/timeline disclosure level",
 "PDK revision/model/simulator wording approved for disclosure",
 "attachments approved","who sends + channel",
 "reply handling + disposition owner","signature + date"]
sigma = {  # decisions-a item3
 "tt_limit_mv":0.70,"cold_limit_mv_P_unratified":0.93,
 "c05":{"gate_um2":5337.40,"sigma_tt_mv":0.7202,"sigma_cold_mv":0.9543},
 "balanced":{"gate_um2":5397.67,"spare_um2":2.33,
   "sigma_tt_mv":[0.691968,0.694596],"sigma_cold_mv":[0.9193,0.9206],
   "f1_db":78.95},
 "input_only":{"gate_um2":5385.37,"spare_um2":14.63,
   "sigma_tt_mv":[0.6982,0.7001],"sigma_cold_mv":[0.9267,0.9271]},
 "gate_cap_um2":5400.0,"rounded_L_gate_um2":5400.40,
 "pm_c05_min_deg":28.32,"pm_limit_deg":28.0,"cold_sc_c05_uv":432.5,
 "fresh_n60_pass_prob":"~56-57% tt / ~57% cold if true sigma = estimate [E]"}
screen_conditions = ["tt/27","typ/125 PM-min","ss/125","ff/-40",
                     "cold ss+V3.0+T-40","hot ff+V3.6+T125"]  # decisions-a
chv = {"overshoot_1us_mv":{"typical":332.2,"ss":406.7,"ff":374.6},
 "five_max_1us_mv":{"typical":39.0,"ss":49.1,"ff":13.0},
 "ff_residue_mv":{"100us":36.6,"10ms":29.0},
 "limit_proposed_P_mv":50,"t3_gate_saving_kum2":7.86}  # decisions-a item4
afe = {"r0_kum2":396.89,"keepout_gross_kum2":330.0,"usable_kum2":297.0,
 "expanded_um":[1650,266],"expanded_kum2":438.9,"displaced_kum2":108.9,
 "stacked_um":[1100,432],"stacked_kum2":475.2,
 "favourable_residual_kum2":[45.06,54.38],
 "d1d2_relief_total_max_kum2":8.025,
 "bandgap_upside_kum2":65.0,"bias_deficit_kum2":[12.57,26.72],
 "balanced_layout_growth_kum2":[0.90,1.45]}  # decisions-b item5 / a item3
sec = {"command_paths":17,"fw_bytes":14718,"imem_bytes":16384,
 "reserve_bytes":1666,"scan_area_kum2_E":51.9,"scan_band_kum2":[31,124],
 "pins_by_chains":{"1":4,"4":10,"8":18}}  # decisions-b item6
aeic = {"fixtures":["L1","L2","L3","L4","L5","Q8-corner","combined-error"],
 "kickback_abstain":True,"qmax_fc_at_100uv_1pf":0.100}  # decisions-b item7
diag = {"verdict":"G3 FAIL - numerical/model-region sensitivity declared",
 "spent":"7/8","deck8":"not run, 1 expires, no carry-over",
 "shift_default_uv":124.6,"shift_tight_uv":[0.626,0.503,0.335,0.119],
 "tight_settings":"reltol=1e-5 abstol=1e-12 vntol=1e-7 tran maxstep 0.1n",
 "limits_uv":{"Q":500,"D":500,"extraction":50},
 "phase_b147":"HOLD","f6":"FAIL retained"}  # diagnostic REPORT.md

def r(x,n=4): return round(x,n)

# --- derived [D] ---
mb_tt, mb_cold = 0.95*0.70, 0.95*0.93          # M-B 5% entry margin
bal = sigma["balanced"]
short_tt = [r(bal["sigma_tt_mv"][0]-mb_tt), r(bal["sigma_tt_mv"][1]-mb_tt)]
short_cold = [r(bal["sigma_cold_mv"][0]-mb_cold), r(bal["sigma_cold_mv"][1]-mb_cold)]
screen_manifest = [f"{v}@{c}" for v in ("balanced","input_only")
                   for c in screen_conditions]
chv_manifest = [f"{cfg}@{corner}@{ramp}" for cfg in "abcd"
                for corner in ("typ","ss","ff") for ramp in ("1us","100us")]
afe_slack = r(afe["expanded_kum2"]-afe["r0_kum2"],2)          # 42.01
upside_min = r(afe["bias_deficit_kum2"][0]+afe["balanced_layout_growth_kum2"][0],2)
upside_max = r(afe["bandgap_upside_kum2"]+afe["bias_deficit_kum2"][1]
               +afe["balanced_layout_growth_kum2"][1],2)
over_max = r(upside_max-afe_slack,2)
over_max_d1d2 = r(over_max-afe["d1d2_relief_total_max_kum2"],3)
tol_delta = r(diag["shift_default_uv"]-max(diag["shift_tight_uv"]),3)
caps_recommended = {"op_decks":1,"balanced_screen_decks":14,"chv_phase1_decks":26,
                    "host_builds":1,"mc":0,"layout_pilot_decks_now":0,
                    "foundry_send_decks":0,"aeic_live_decks":0}
caps_recommended["total_decks_excl_pilot"] = (caps_recommended["op_decks"]
  +caps_recommended["balanced_screen_decks"]+caps_recommended["chv_phase1_decks"])

results = {
 "schema":"continuous-offline12-decisions/1.0",
 "offline_only":True,
 "live_spend":{"sim":0,"mc":0,"build":0,"layout":0,"install":0,"send":0,
               "push":0,"commit":0,"registry":0,"freeze":0,"route":0},
 "sources":["continuous-next-mission/DECISION_SHEET.md",
   "continuous-offline11/SUMMARY.md + decisions-a + decisions-b",
   "continuous-r-diagnostic-cap8-exec/REPORT.md"],
 "state_retained":{"F5":"preferred research","candB":"fallback",
   "REG_C05":"subject, MC FAIL retained","adoption":"HOLD","freeze":"HOLD/unsigned",
   "f6":"FAIL retained","phase_b147":"HOLD","fnoicor1":"~78.7dB FAIL retained",
   "amp_20mv":"FAIL retained","cpa":"unknown","master_plan":"v1.1/18 sprints/SMIC180 MVP"},
 "diagnostic_integration":{
   **diag,"shift_delta_default_minus_tight_max_uv":tol_delta,
   "delta_vs_extraction_budget_uv":f"{tol_delta} > 50 => numerical sensitivity (pre-registered G3 rule)",
   "rule_for_all_future_extraction_P":"every deck manifest declares tolerance settings; "
     "comparison vs an anchor taken at different/undeclared tolerance = ABSTAIN, not PASS/FAIL; "
     "no verdict flips from diagnostic: F5_hot MUST-FAIL, C05 gated evidence as measured"},
 "foundry_s1_op":{
   "recommended":"S1 private/NDA + OP-1 cap1, OP before send",
   "default_if_silence":"S4 do not send; OP cap0; nothing sent",
   "owner_fill_fields":owner_fill_foundry,"owner_fill_count":len(owner_fill_foundry),
   "send_gate":"send iff OWNER_FILL remaining == 0 AND signed; else STOP (S4)",
   "op_options":{"OP-0":0,"OP-1_tt27_3p3V_19devices":1,
                 "OP-2_OP1_plus_ss125_3p3V":2},
   "op_manifest_must_declare":["per-device Id/Vgs/Vds all 19 nominal devices",
     "corner/temp/VDD","tolerance settings actually used (no silent default)",
     "PDK revision/model/simulator wording as owner-approved for disclosure"],
   "reply_disposition":[
     "k per condition <= k_max(condition) on every required condition (min 1.319582 ss/125): eligibility only, owner disposition separate",
     "single multiplier / uncovered corner: ABSTAIN for uncovered conditions, f1 FAIL stays visible",
     "k > k_max on any required condition: not eligible; fallback ladder (guardband/chop fresh approval/spec disposition/test structures) unpriced, separate approval",
     "no reply by owner-set deadline: escalate per OWNER_FILL or S4; Policy-A interim (fnoicor=0) unchanged"],
   "private_draft":"not opened/copied here; excluded from any push always"},
 "sigma_balanced_screen":{
   "policy_options":{"M-A":"bare-limit entry sigma_est<=0.70/0.93, ~57% fresh n60 pass odds [E]",
     "M-B_recommended":"5% entry margin sigma_est<=0.665 tt / <=0.8835 cold",
     "M-C":"robust target sigma<=0.628/0.835; gate-cap raise >=5612um2 class or calibration/topology, price cap0 first",
     "M-D":"stop growth cap0, C05 MC FAIL retained"},
   "mb_entry_mv":{"tt":mb_tt,"cold":mb_cold},
   "balanced_shortfall_vs_mb_mv":{"tt":short_tt,"cold":short_cold},
   "balanced_meets_mb":False,"balanced_meets_ma_arithmetic_only":True,
   "screen_purpose":"realizability/PM/SC only; a deterministic screen PASS does NOT grant MC entry under M-B",
   "stage0_cap0_checklist":["rounded-grid geometry declared; gate recomputed on rounded geometry",
     "STOP before any deck if rounded gate >5400um2 (L 1.90um case = 5400.40)",
     "unit-finger template check (W 10->10.5 breaks 10um template)",
     "mirror vs bias_gen replica tracking (31.5/2.1 vs 30/2) disposition",
     "input vs bandgap servo OTA divergence disposition",
     "C05 anchors for every screen condition extracted from existing files; missing anchor => that gate ABSTAIN",
     "cold sigma limit 0.93mV ratified or replaced by owner",
     "tolerance settings per deck declared; SC/offset compared only vs same-tolerance anchor"],
   "screen_manifest_12":screen_manifest,"infra_contingency":2,"screen_cap":14,
   "screen_gates_P":["PM>=28deg (C05 min 28.32)","SC<=500uV class",
     "no systematic-offset regression vs C05 anchors","rounded gate<=5400um2"],
   "mc_now":0,"mc_later":"60tt+60cold separate approval, only if chosen margin policy met after screen",
   "default_if_silence":"no screen, no MC, C05 MC FAIL retained"},
 "chv":{
   "evidence_mv":chv,"verdict":"406.7mV testbench-asymmetric; production overshoot [U]",
   "topology_options":["T1 single bandgap real mirror to all 6 bias_gens",
     "T2 per-channel bias_gen each real-fed",
     "T3 one shared bias_gen nb/pb to all 6 (gate saving ~7.86kum2 [D], layout saving [U] - do not book)",
     "T4 supply-derived feed like other channels (loses bandgap tracking [U])"],
   "t3_saving_frac_of_favourable_afe_residual_D":[
     r(chv["t3_gate_saving_kum2"]/afe["favourable_residual_kum2"][1],3),
     r(chv["t3_gate_saving_kum2"]/afe["favourable_residual_kum2"][0],3)],
   "por_P1_recommended":"overshoot<=50mV all six all ramps; bias_valid = all six nb within +/-50mV of final AND vref in owner band for owner dwell; first valid conversion only after por_released AND bias_valid; earlier flagged invalid, never billed",
   "por_P2":"time blanking only - rejected as sole criterion (ff residue 29-36.6mV)",
   "por_P3":"report-only cap0, startup signoff stays blocked",
   "phase0_cap0":["feed topology audit","node loading/decap inventory all six",
     "define reproduction anchor BEFORE decks: production-faithful baseline != asymmetric 406.7mV deck; if anchor undefined STOP cap0",
     "extraction tolerance declared per deck (124.6uV-class numerical shift is 0.25% of 50mV limit [D], record anyway)"],
   "phase1_manifest_24":chv_manifest,"infra_contingency":2,"phase1_cap":26,
   "phase1_configs":{"a":"confirmed topology, all six real loads+comparator+divider/decap+POR model",
     "b":"ideal feed substitution","c":"bandgap alone, full production-equivalent load",
     "d":"ideal nb clamp/decap probe"},
   "stop":"baseline anchor not reproduced => measurement chain first; both probes remove <50% => hypotheses exhausted, report negative, no fishing decks",
   "phase2_phase3":"18+18 HOLD separate; fix/adoption HOLD",
   "default_if_silence":"no diagnosis decks; startup signoff blocked"},
 "afe_boundary":{
   **afe,"recommended":"5A expanded 1650x266 as planning frame only, no fit claim",
   "alternatives":{"5B_stacked":"1100x432, net +145.2 vs keepout, +36.3 worse than 5A",
     "5C_strip_cut":"1650x200, must cut 66.89 gross/99.89 usable; no identified cut"},
   "expanded_slack_vs_r0_kum2_D":afe_slack,
   "unbooked_upside_kum2_D":{"min_bias_plus_balanced":upside_min,
     "max_bandgap_plus_bias_plus_balanced":upside_max},
   "scenario_D":{"min_upside_within_slack":upside_min<=afe_slack,
     "max_upside_over_expanded_kum2":over_max,
     "max_upside_extra_height_at_1650_um":r(over_max*1000/1650,1),
     "max_upside_over_after_d1d2_max_relief_kum2":over_max_d1d2,
     "note":"scenario arithmetic only; [U] rows can only grow it; not a fit claim"},
   "d1d2":"sign narrow 1k pair-IN/reg-OUT scope only (<=8.025kum2); unsigned => ABSTAIN book 0; cannot close gap alone",
   "couplings":["sigma balanced layout +0.90-1.45kum2 [E] inside upside above",
     "CHV T3 gate saving 7.86kum2, layout saving [U] not booked",
     "DFT scan 51.9 [31-124]kum2 [E] competes with 108.9kum2 displaced north area [U placement]"],
   "pilot_P":"1 slice + bandgap O6 parallel, <=3 DRC/LVS/PEX rounds, <=12 extracted decks; gated behind KLayout install approval + Item-3 geometry choice; default no pilot",
   "default_if_silence":"keepout unchanged, book 0 relief, no pilot, no fit claim"},
 "sec_dft_por":{
   **sec,
   "picks":{"6A_channels":"declare explicitly; non-DLMS mutation channel gets IC+authz or hardware-disabled in field; default counter-reuse ABSTAIN",
     "6B_mmio":"T-07 FW-only no MMIO recommended; widen [11:8] only after alias grep (0x4000_0800) before freeze",
     "6C_save":"HW commit sequencer recommended; cpu_run_save exception must be signed (contradicts FIELD_RUN-only)",
     "6D_dft":"P1 hard-lock unless field-return debug is product requirement; chain count gated on pad budget [U]; default fail-closed ABSTAIN",
     "6E_por":"owner thresholds+safe-state required; until then por_window ABSTAIN, no holdup claim (save write 0.032-25.6ms, 800x spread)",
     "6F_sram_test":"MBIST existence [U]; CPU-March destructive virgin/P2-zeroized only; decide with 6D"},
   "unified_owner_fill_por_chv":["POR rise/fall thresholds + hysteresis + dwell",
     "brownout behaviour + relay safe state (hold-last vs disconnect)",
     "vref valid band","bias_valid dwell","max startup-time budget",
     "save medium + recharge dwell","holdup derating"],
   "host_build_6G_P":{"cap_builds":1,"objects":["authz","audit","key-change"],
     "sequence":"after 6A/6B/6C picks, else build measures wrong scope",
     "outputs":["per-object .text/.rodata","linker map","worst-case stack","table bytes"],
     "gate":"sum vs 1666B reserve with explicit headroom; >1666 => owner picks imem/ROM/cut, no silent overlay (CRC-only barred), no 2nd build without re-approval"},
   "default_if_silence":"all ABSTAIN/fail-closed, no build, footprint ABSTAIN"},
 "aeic_fixtures":{
   **aeic,
   "adoption_P":"adopt L1-L5+Q8+combined as regression gate in a future RD slice; 0 registry mutation now; RD-012 HOLD; Python-3.13/OP-47/G0 separate",
   "reason_code":"asserted - wrong-reason mutant still fails (task5-6 22/22)",
   "new_fixture_proposal_TOL1_P":{
     "name":"TOL1 extraction tolerance fence (from diagnostic G3)",
     "inputs_M":{"shift_default_uv":diag["shift_default_uv"],
       "shift_tight_uv":diag["shift_tight_uv"],"tight_settings":diag["tight_settings"]},
     "rule":"tolerance undeclared or != anchor tolerance => ABSTAIN; "
            "shift delta >50uV extraction budget => declare numerical/model-region sensitivity, STOP extraction-dependent path pending redesign",
     "delta_uv_D":tol_delta,"cap_now":0,"registry_mutation_now":0,
     "status":"proposal for future RD slice only, not adopted, not registered"},
   "kickback_7B":"freeze on paper cap0: dV_allow (100uV is [P] not spec), Cf2 tolerance (1pF nominal [M]), single-ended-into-Cf2 definition only (differential ABSTAIN); Qmax=0.100fC at 100uV/1pF; measured Q [U] => headline ABSTAIN; live decks 0 now (C3<=30 separate)",
   "default_if_silence":"fixtures local only unregistered; kickback unfrozen ABSTAIN"},
 "caps_if_all_recommended_approved_separately":caps_recommended,
 "counting_rule":"every invocation counts 1 pre-incremented incl failures/probes; contingency infra/extraction only, never result retry; unspent expires no carry-over; stop first gate failure; no retrospective threshold edits; each item separate approval",
 "defaults_if_silence":"ALL HOLD/ABSTAIN/NO SEND/NO PUSH, 0 spend, FAILs retained, private foundry excluded from any push",
}
(HERE/"results.json").write_text(json.dumps(results,indent=1)+"\n")
print(json.dumps({"mb":[mb_tt,mb_cold],"short_tt":short_tt,"short_cold":short_cold,
 "screen":len(screen_manifest),"chv":len(chv_manifest),"afe_slack":afe_slack,
 "upside":[upside_min,upside_max],"over_max":over_max,
 "over_d1d2":over_max_d1d2,"tol_delta":tol_delta,
 "caps":caps_recommended},indent=1))
