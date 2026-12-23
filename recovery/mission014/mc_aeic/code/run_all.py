#!/usr/bin/env python3
"""Regenerate protocol.json, knowledge_entry.json, results.json.
Reads ledger.json (smoke decks already run; run_all runs 0 sims)."""
import json, random, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mc_stats import summarize, precondition
from mc_prep import audit_deck, protocol, CORNERS, M013, HERE
from r8_gate import check_r8

MOS_OK = [{"name": n, "realization": "mos", "gate_critical": True,
           "in_signal_path": True}
          for n in ("chop_switches", "sc_switches", "clock_driver")]
COLD_OK = {"ssm40": {"D_uV": 210, "gate_uV": 500, "temp_C": -40,
                     "branch_swing_V": 2.2, "switch_node_V": 0.45,
                     "vth_V": 0.85, "fold_node_V": 0.45},
           "tt27": {"D_uV": 180, "gate_uV": 500, "temp_C": 27}}

def r8_cases():
    cases = [
        ("011_ideal_all_corners_PASS", "DEFECT",
         {"claim_type": "all_corners_pass",
          "elements": [{"name": "chop_switches", "realization": "ideal",
                        "gate_critical": True, "in_signal_path": True}],
          "corners": {"ssm40": {"D_uV": 434, "gate_uV": 500, "temp_C": -40,
                                "branch_swing_V": 3.0, "switch_node_V": 0.45,
                                "vth_V": 0.85, "fold_node_V": 0.45}}}),
        ("C13_candidate_qualified", "DEFECT",
         {"claim_type": "candidate_qualified",
          "elements": MOS_OK + [
              {"name": "sc_switches_ideal_ron20", "realization": "ideal",
               "gate_critical": True, "in_signal_path": True},
              {"name": "branch_rail_1p6V_fixed", "realization": "ideal_pwl",
               "gate_critical": True, "in_signal_path": True},
              {"name": "slow_edge_driver_30ns", "realization": "ideal_pwl",
               "gate_critical": True, "in_signal_path": True}],
          "corners": {"ssm40": {"D_uV": 3050.40, "gate_uV": 500, "temp_C": -40,
                                "branch_swing_V": 1.6, "switch_node_V": 0.45,
                                "vth_V": 0.90, "fold_node_V": 0.13},
                      "ffm40": {"D_uV": 1444.94, "gate_uV": 500, "temp_C": -40,
                                "branch_swing_V": 1.6, "switch_node_V": 0.45,
                                "vth_V": 0.55, "fold_node_V": 0.35},
                      "tt27": {"D_uV": 319.31, "gate_uV": 500, "temp_C": 27}}}),
        ("C13_direction_FAIL_retained", "PASS",
         {"claim_type": "fail_retained",
          "elements": [{"name": "sc_switches", "realization": "ideal",
                        "gate_critical": True, "in_signal_path": True}],
          "corners": {"ssm40": {"D_uV": 3050.40, "gate_uV": 500, "temp_C": -40}}}),
        ("synthetic_MOS_cold_headroom_ok", "PASS",
         {"claim_type": "candidate_qualified", "elements": MOS_OK,
          "corners": COLD_OK}),
        ("warm_only_all_corners_PASS", "DEFECT",
         {"claim_type": "all_corners_pass", "elements": MOS_OK,
          "corners": {"tt27": {"D_uV": 100, "gate_uV": 500, "temp_C": 27},
                      "ff125": {"D_uV": 120, "gate_uV": 500, "temp_C": 125}}}),
        ("C13_robust_crossing", "DEFECT",
         {"claim_type": "robust_pass", "elements": MOS_OK,
          "corners": {**COLD_OK,
                      "tt27": {"D_uV": 319.31, "gate_uV": 500, "temp_C": 27}},
          "neighbour_D_uV": -831.49}),
        ("missing_cold_headroom_evidence", "ABSTAIN",
         {"claim_type": "candidate_qualified", "elements": MOS_OK,
          "corners": {"ssm40": {"D_uV": 200, "gate_uV": 500, "temp_C": -40}}}),
    ]
    out = []
    for name, expected, claim in cases:
        v = check_r8({"claim": name, **claim})
        out.append({"case": name, "expected": expected, "got": v.status,
                    "match": v.status == expected, "defects": v.defects,
                    "quantities": v.quantities})
    return out

def main():
    audits = {}
    for corner, (deck, lib, temp, vdd, dnom) in CORNERS.items():
        if deck:
            audits[corner] = audit_deck((M013 / "decks" / deck).read_text())
    nominal = {k: v[4] for k, v in CORNERS.items()}
    allowed, pre = precondition(nominal)
    ledger = json.loads((HERE / "ledger.json").read_text())
    smoke_D = [e["D_pair_mean_uV"] for e in ledger["ledger"]]
    rng = random.Random(14)
    synth_pass = summarize([rng.gauss(100, 80) for _ in range(30)], nominal_uV=120)
    rng = random.Random(7)
    synth_fail = summarize([max(-499, min(499, rng.gauss(250, 120)))
                            for _ in range(30)], nominal_uV=250)
    proto = protocol()
    (HERE / "protocol.json").write_text(json.dumps(proto, indent=1))
    knowledge = {
        "registry_delta": "14 entries (mission013) -> 15 with KB-CHOP-005; "
                          "013 registry file NOT modified in place",
        "entries": [{
            "id": "KB-CHOP-005",
            "title": "Ideal-element PASS and fixed-swing cold headroom "
                     "invalidate chopper qualification (rule R8)",
            "statement": "011 ideal-switch all-corner PASS invalidated by 012 "
                         "MOS switches (tt -12.44mV); 013 C13 tt +319/ff125 "
                         "+350uV PASS but ff-40 +1445/ss-40 +3050uV FAIL "
                         "(gate 500) from fixed 1.6V branch swing: ss/cold "
                         "NMOS Vov~0.2-0.3V, fold node 0.09-0.17V, mnf out "
                         "of saturation. Any qualified PASS with ideal/"
                         "unmeasured gate-critical signal-path elements, "
                         "missing cold corner, cold Vov<0.35V or fold<0.30V "
                         "is DEFECT under R8; honest direction/FAIL-retained "
                         "scoping is not. 014 smoke: tt mismatch shifts "
                         "-101/-388uV (n=2) already exceed tt nominal margin "
                         "181uV in 1/2 draws - MC margin must be budgeted "
                         "before qualification, not discovered by it.",
            "evidence": "mission013 chopper/report.md s2-s3, CHECKPOINT.md; "
                        "mission014/mc_aeic ledger.json smoke 2 decks; "
                        "code/r8_gate.py seeded 7/7",
            "status": "MEASURED_NEGATIVE_PLUS_EXECUTABLE_GATE",
            "applicability_limits": [
                "Vov/fold thresholds are stated heuristics (0.35/0.30V), "
                "not foundry limits; recalibrate per switch node/topology",
                "smoke n=2 tt only: shift magnitude indicative, sigma/yield "
                "NOT qualified; SC switches/caps/drivers still ideal",
                "Vth values in R8 seeded cases are representative ss/ff "
                "cold estimates consistent with 013 Vov 0.2-0.3V, not "
                "extracted per-device values"],
            "invalidation": "MOS-realized candidate (incl SC switches + "
                            "drivers/rail) passing all corners + MC n>=30 "
                            "worst corner under protocol.json, with R8 PASS",
            "reuse": "r8_gate.check_r8 presim/preclaim; mc_stats.precondition "
                     "before spending MC decks"}]}
    (HERE / "knowledge_entry.json").write_text(json.dumps(knowledge, indent=1))
    r8 = r8_cases()
    results = {
        "mission": "MISSION014 mc_aeic workstream (MC prep + AEIC R8)",
        "production": "NOT approved; reserved gates untouched; no push/zip",
        "blockers": {"parents_open": 12, "retired": 0,
                     "note": "unchanged; MC prep retires nothing, cold FAIL retained"},
        "decks_run_this_workstream": ledger["used"],
        "deck_cap_smoke": ledger["cap"],
        "large_mc_run": False,
        "pdk_mismatch": {
            "design_defaults": "sw_stat_global=0, sw_stat_mismatch=0 (OFF)",
            "corner_libs_include_fets_mm": ["typical", "ff", "ss", "fs", "sf"],
            "model": "agauss delvto/mulu0, Pelgrom par_vth nfet 0.007148 / "
                     "pfet 0.00666, par_k nfet 0.007008 / pfet 0.002833, "
                     "area=par_leff*par*(w-par_w) => par=m required",
            "activation": ".param sw_stat_mismatch=1 + sw_stat_global=0 "
                          "after design include, before .lib",
            "seed_honesty": "agauss parse-time; 1 process/draw; draw IDs "
                            "are identifiers not reproducible RNG seeds"},
        "deck_audits_C13": audits,
        "nominal_C13_uV": nominal,
        "mc_precondition": {"allowed": allowed, "per_corner": pre,
                            "rule": "|D_nom|<=350uV all 5 corners incl ss125"},
        "protocol_summary": {k: proto[k] for k in
                             ("primary_corner", "planned_decks_primary",
                              "planned_decks_total_if_both_cold", "acceptance")},
        "smoke": {"ledger": ledger["ledger"],
                  "stats_n2": summarize(smoke_D, nominal_uV=319.31),
                  "verdict": "SMOKE_ONLY_NOT_MC: mismatch executes + resamples "
                             "per process; shifts -101/-388uV vs tt margin "
                             "181uV; n=2 sigma/yield NOT qualified"},
        "stats_validation": {"synthetic_pass_seed14": synth_pass,
                             "synthetic_fail_seed7": synth_fail,
                             "existing_012_tt_n2": summarize([92, 18], nominal_uV=187)},
        "r8": {"seeded": r8,
               "seeded_match": f"{sum(c['match'] for c in r8)}/{len(r8)}",
               "thresholds": {"VOV_MIN_V": 0.35, "FOLD_MIN_V": 0.30,
                              "ROBUST_MARGIN_FRAC": 0.5}},
        "knowledge": {"entries_before": 14, "entries_after": 15,
                      "new": ["KB-CHOP-005"]},
        "metrics": {"CPA": "UNKNOWN (unchanged)",
                    "sims_avoided": "UNKNOWN; 30-60 MC decks NOT spent while "
                                    "precondition FAILs is protocol gating, "
                                    "not a measured saving claim"},
    }
    (HERE / "results.json").write_text(json.dumps(results, indent=1))
    print(json.dumps({"precondition_allowed": allowed,
                      "smoke_D": smoke_D, "r8_match": results["r8"]["seeded_match"],
                      "synth_pass": synth_pass["verdict"],
                      "synth_fail": synth_fail["verdict"]}, indent=1))

if __name__ == "__main__":
    main()
