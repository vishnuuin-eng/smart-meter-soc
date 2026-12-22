#!/usr/bin/env python3
"""Offline11 decisions B (items 5-8): recompute quantified options from
continuous-next-mission task3-4/task5-6 anchors. 0 live actions."""
import json, pathlib
HERE = pathlib.Path(__file__).parent
r = {
 "schema": "continuous-offline11-decisions-b/1.0",
 "offline_only": True, "live_spend": {"sim":0,"mc":0,"build":0,"layout":0,"install":0,"push":0,"send":0},
 "fit_claim": False, "adoption_claim": False, "freeze_signed": False,
 "item5_afe": {
  "keepout_gross_kum2": 330.0, "usable_reserve_kum2": 297.0, "r0_kum2": 396.89,
  "cut_needed_gross_kum2": round(396.89-330.0,2),          # 66.89
  "cut_needed_usable_kum2": round(396.89-297.0,2),         # 99.89
  "favourable_o1o2_residual_gross_kum2": [45.06,54.38],
  "strip": {"boundary_um":[1650,200],"footprint_kum2":330.0,"overflow_east_um":175.5,
            "overflow_east_routing_instrip_um":616.5,"geometry_clean":False},
  "expanded": {"boundary_um":[1650,266],"footprint_kum2":438.9,"north_growth_um":66,
               "displaced_kum2":108.9,"pct_die_3p3x3p3":round(108.9/10890*100,2),
               "pct_sram_3109":round(108.9/3109*100,2),"pct_logic_1037":round(108.9/1037*100,2),
               "geometry_clean_in_own_boundary":True},
  "stacked": {"boundary_um":[1100,432],"footprint_kum2":475.2,"north_growth_um":232,
              "north_displaced_kum2":255.2,"east_freed_um":550,"east_freed_kum2":110.0,
              "net_vs_keepout_kum2":145.2,"extra_vs_expanded_kum2":round(475.2-438.9,1),
              "geometry_clean_in_own_boundary":True},
  "d1d2": {"only_bookable":"1k pair-IN/reg-OUT","relief_subtotal_kum2":[1.47,6.42],
           "relief_total_max_kum2":round(6.42*1.25,3),
           "max_frac_of_favourable_residual_low":round(6.42*1.25/45.06,3),
           "closes_gap_alone":False,"unsigned_default":"ABSTAIN, book 0"},
  "bandgap": {"allowance_kum2":75.0,"poly_lower_bound_kum2":61.26,"planning_range_kum2":[75,140],
              "upside_kum2":65.0,"upside_extra_height_at_1650_um":round(65000/1650,1)},
  "bias_row_reg": {"gate_x6_kum2":9.43,"allowance_kum2":11.0,"max_multiplier":1.17,
                   "layout_at_mult_kum2":{str(m):round(9.43*m,2) for m in (2.5,3.25,4.0)},
                   "deficit_at_mult_kum2":{str(m):round(9.43*m-11.0,2) for m in (2.5,3.25,4.0)}},
  "pilot_cap_proposed_P": {"slices":1,"bandgap_o6_parallel":1,"drc_lvs_pex_rounds_max":3,
    "extracted_decks_max":12,"klayout_install":"separate approval, still blocked",
    "stop":"any round needs new geometry/topology/adoption => stop, re-approve"},
 },
 "item6_sec_dft_por": {
  "command_paths":17,"fw_bytes":14718,"imem_bytes":16384,"reserve_bytes":1666,
  "reserve_pct":round(1666/16384*100,1),
  "host_build_cap_proposed_P":{"builds_max":1,"objects":["authz","audit","key-change"],
    "outputs":["per-object .text/.rodata","linker map","worst-case stack","table bytes"],
    "overlay_escape":"BARRED (CRC-only)","stop":"sum>1666B => owner picks imem/ROM/cut; no silent overlay"},
  "audit_scenario":{"record_B":32,"records":1024,"log_kB":32,"days_at_10_per_day":102.4,"days_at_100_per_day":10.24},
  "mmio":{"windows_occupied":"8/8","alias":"0x4000_0800->metrology",
          "options":["widen [11:8]=16 windows","squat unused words","T-07 FW-only, no MMIO (rec.)"]},
  "dft":{"pins_by_chains":{"1":4,"4":10,"8":18},"shift_s_per_die":{"1":1.85,"4":0.46,"8":0.23},
         "scan_area_kum2_E":51.9,"scan_area_band_kum2":[31,124],"pad_budget":None,
         "policy_options":["P1 hard-lock","P2 auth+zeroize"],"default":"ABSTAIN/fail-closed"},
  "por":{"holdup_anchor_uF":833,"nominal_uF_derate_0p5":1666,"nominal_uF_derate_0p7":1190,
         "save_write_ms":[0.032,25.6],"save_write_ratio":800.0,"recharge_ms":[0.7,50],
         "thresholds":None,"relay_safe_state":None,
         "save_engine_options":["HW commit sequencer (rec.)","cpu_run_save exception + watchdog"]},
 },
 "item7_aeic": {
  "fixtures":["L1","L2","L3","L4","L5","Q8-corner","combined-error","comparator-kickback"],
  "tests_task5_6":"22/22","q8_kmax":{"typical_27C":1.52,"slow_27C":1.421,"typical_125C":1.408,"slow_125C":1.319},
  "combined_example_uV":{"each":[30,30],"budget":50,"sum":60,"verdict":"FAIL, no RSS credit"},
  "kickback":{"dv_allow_uV_P":100,"cf2_pF_M":1.0,"qmax_fC":0.1,"measured_q":None,
    "qmax_table_fC":{f"{dv}uV_{cf}pF":round(dv*cf/1000,4) for dv in (50,100,200) for cf in (0.9,1.0,1.1)},
    "definition_default":"single_ended_into_cf2 only; differential ABSTAIN",
    "live_cap_proposed_P":"0 now; C3 <=30 decks cited earlier, separate approval only"},
  "adoption_cap_proposed_P":{"registry_mutation_now":0,"rd012":"HOLD unchanged",
    "gate_scope":"future RD slice regression gate only"},
 },
 "item8_push": {
  "prior_separate_push_M":{"smart_meter":"5144ccb","aeic":"f3a0025","files_each_verified":161},
  "default":"NO PUSH",
  "exclude_always":["FOUNDRY_ANNEX_PRIVATE.md","FOUNDRY_DRAFT_PRIVATE.md","any private foundry material"],
  "cap_proposed_P":{"pushes_max":1,"repos_max":2,"preconditions":[
    "owner names repos+commit range","manifest sha256 verified","private-file exclusion grep = 0 hits",
    "file count + HEAD recorded before/after"],"stop":"any mismatch/private hit => abort, 0 retry without re-approval"},
 },
}
(HERE/"results.json").write_text(json.dumps(r,indent=1)+"\n")
print(json.dumps(r,indent=1))
