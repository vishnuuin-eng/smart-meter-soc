#!/usr/bin/env python3
"""Regenerate protocol.json / results.json / knowledge_entry.json /
ledger.json for MISSION015 mc_aeic. Runs ZERO simulations.
Cross-checks 015 precondition against Mission014 mc_stats.precondition
on both C13 and 014-best nominal sets (gate logic verification)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mc_gate015 import (CORNERS, M014_CHOP, HERE, audit_deck, precondition,
                        protocol)
from r9_gate import check_r9

sys.path.insert(0, str(HERE.parents[1] / "mission014" / "mc_aeic" / "code"))
try:
    from mc_stats import precondition as precondition_014
except Exception as e:  # pragma: no cover
    precondition_014 = None
    IMPORT_ERR = str(e)
else:
    IMPORT_ERR = None

CHOP_CORNERS = {  # 014 best point, D + fold plateau measured
    "tt27":  {"temp_C": 27,   "D_uV": -53.23,  "gate_uV": 500, "fold_node_V": 0.303},
    "ff125": {"temp_C": 125,  "D_uV": -265.01, "gate_uV": 500, "fold_node_V": 0.364},
    "ss125": {"temp_C": 125,  "D_uV": -75.55,  "gate_uV": 500, "fold_node_V": 0.191},
    "ssm40": {"temp_C": -40,  "D_uV": 241.14,  "gate_uV": 500, "fold_node_V": 0.121},
    "ffm40": {"temp_C": -40,  "D_uV": 793.24,  "gate_uV": 500, "fold_node_V": 0.328},
}
# required_comp proxy for chopper = signed D to cancel (sign flip cold+/warm-)
CHOP_REQ = {k: {**v, "required_comp": v["D_uV"]} for k, v in CHOP_CORNERS.items()}
PGA_CORNERS = {  # 014 PGA: Q_req fC/cyc measured; residual fixed-tt pkt
    "tt27":  {"temp_C": 27,  "required_comp": 5.11,  "residual": 0.4},
    "ss125": {"temp_C": 125, "required_comp": 1.46,  "residual": -372.3},
    "ffm40": {"temp_C": -40, "required_comp": 4.41,  "residual": -72.3},
    "ssm40": {"temp_C": -40, "required_comp": -1.27, "residual": -653.5},
}


def r9_cases():
    synth_track = {k: {"temp_C": v["temp_C"], "D_uV": d, "gate_uV": 500,
                       "fold_node_V": f, "required_comp": r}
                   for k, v, d, f, r in [
                       ("tt27", CHOP_CORNERS["tt27"], -40, 0.42, -40),
                       ("ff125", CHOP_CORNERS["ff125"], -90, 0.45, -90),
                       ("ss125", CHOP_CORNERS["ss125"], -60, 0.38, -60),
                       ("ssm40", CHOP_CORNERS["ssm40"], 80, 0.36, 80),
                       ("ffm40", CHOP_CORNERS["ffm40"], 110, 0.40, 110)]}
    cases = [
        ("014_shrink_w06_qualified", "DEFECT",
         {"claim_type": "candidate_qualified", "corners": CHOP_REQ,
          "compensation": {"kind": "fixed_rail"}}),
        ("014_shrink_fail_retained", "PASS",   # negative control
         {"claim_type": "fail_retained", "corners": CHOP_REQ,
          "compensation": {"kind": "fixed_rail"}}),
        ("014_pga_fixed_tt_packet_trim_qualified", "DEFECT",
         {"claim_type": "trim_qualified", "corners": PGA_CORNERS,
          "compensation": {"kind": "unipolar_trim",
                           "range_min": 0.0, "range_max": 5.11}}),
        ("014_pga_fixed_trim_screen_only", "PASS",  # negative control
         {"claim_type": "screen_only", "corners": PGA_CORNERS,
          "compensation": {"kind": "unipolar_trim",
                           "range_min": 0.0, "range_max": 5.11}}),
        ("synthetic_tracking_rail_fold_restored", "PASS",
         {"claim_type": "candidate_qualified", "corners": synth_track,
          "compensation": {"kind": "tracking_rail+fold_restoration",
                           "range_min": -200, "range_max": 200,
                           "fold_restored": True,
                           "measured_corners": list(synth_track)}}),
        ("synthetic_bipolar_trim_covers_span", "PASS",
         {"claim_type": "trim_qualified", "corners": PGA_CORNERS,
          # span -1.27..5.11 (6.38), need <=-2.546 / >=6.386 w/ 20%
          "compensation": {"kind": "bipolar_tracking_trim",
                           "range_min": -3.0, "range_max": 7.0,
                           "trim_step": 0.0196, "sensitivity": 102,
                           "residual_allowance": 1.0, "trim_bits": 10,
                           "measured_corners": list(PGA_CORNERS)}}),
        ("bipolar_range_too_narrow", "DEFECT",
         {"claim_type": "trim_qualified", "corners": PGA_CORNERS,
          "compensation": {"kind": "bipolar_trim",
                           "range_min": -1.27, "range_max": 5.11,
                           "measured_corners": list(PGA_CORNERS)}}),
        ("tracking_claimed_tt_only", "DEFECT",
         {"claim_type": "trim_qualified", "corners": PGA_CORNERS,
          "compensation": {"kind": "bipolar_tracking_trim",
                           "range_min": -3.0, "range_max": 7.0,
                           "measured_corners": ["tt27"]}}),
        ("fold_restoration_claimed_still_starved", "DEFECT",
         {"claim_type": "candidate_qualified", "corners": CHOP_REQ,
          "compensation": {"kind": "fold_restoration",
                           "range_min": -1000, "range_max": 1000,
                           "fold_restored": True,
                           "measured_corners": list(CHOP_REQ)}}),
        ("trim_resolution_too_coarse", "DEFECT",
         {"claim_type": "trim_qualified", "corners": PGA_CORNERS,
          "compensation": {"kind": "bipolar_tracking_trim",
                           "range_min": -3.0, "range_max": 7.0,
                           "trim_step": 0.0978, "sensitivity": 102,
                           "residual_allowance": 1.0,
                           "measured_corners": list(PGA_CORNERS)}}),
        ("missing_range_abstain", "ABSTAIN",
         {"claim_type": "trim_qualified", "corners": PGA_CORNERS,
          "compensation": {"kind": "bipolar_trim",
                           "measured_corners": list(PGA_CORNERS)}}),
        ("missing_evidence_abstain", "ABSTAIN",
         {"claim_type": "candidate_qualified"}),
    ]
    out = []
    for name, expected, claim in cases:
        v = check_r9({"claim": name, **claim})
        out.append({"case": name, "expected": expected, "got": v.status,
                    "match": v.status == expected, "defects": v.defects,
                    "quantities": v.quantities})
    return out


def main():
    proto = protocol()
    (HERE / "protocol.json").write_text(json.dumps(proto, indent=1))

    nominal = {k: v[4] for k, v in CORNERS.items()}
    allowed, detail = precondition(nominal)
    # gate-logic verification vs 014 implementation
    c13 = {"tt27": 319.31, "ff125": 349.88, "ffm40": 1444.94,
           "ssm40": 3050.40, "ss125": None}
    cross = {"import_014_error": IMPORT_ERR}
    if precondition_014:
        for label, nom in (("c13_013", c13), ("best_014", nominal)):
            a15, _ = precondition(nom)
            a14, _ = precondition_014(nom)
            cross[label] = {"allowed_015": a15, "allowed_014": a14,
                            "agree": a15 == a14}
    audits = {c: audit_deck((M014_CHOP / "decks" / v[0]).read_text())
              for c, v in CORNERS.items()}
    r9 = r9_cases()
    knowledge = {
        "registry_delta": "15 entries (mission014 KB-CHOP-005) -> 16 "
                          "with KB-CHOP-006; prior registry files NOT "
                          "modified in place",
        "entries": [{
            "id": "KB-CHOP-006",
            "title": "Opposite-corner sign-flip errors cannot be closed "
                     "by fixed/unipolar compensation (rule R9)",
            "statement": "014: chopper swing-up helped ff-40 but worsened "
                "ss-40; shrink w0.6 passes 4/5 corners (tt-53/ff125-265/"
                "ss125-76/ss-40+241uV) with ff-40+793 FAIL, D sign flip "
                "cold+/warm-, ss fold starved 0.121V. PGA fixed tt packet "
                "residual -372/-72/-653uV/us, Q_req -1.27..+5.11fC sign "
                "flip. Qualified claims closed by fixed rail/sizing or "
                "unipolar/single-point trim over a sign-flipping span, "
                "range without 20% span headroom, starvation-bought D "
                "pass (fold<0.30V any corner), or tracking claimed on "
                "tt-only evidence are DEFECT under R9; honest "
                "fail-retained/screen scoping is not. MC precondition "
                "consequence: ff-40 793>350uV blocks n=30 MC (015).",
            "evidence": "mission014 chopper/report.md, pga/report.md, "
                        "CHECKPOINT.md; mission015/mc_aeic code/r9_gate.py "
                        "seeded cases in results.json",
            "status": "MEASURED_NEGATIVE_PLUS_EXECUTABLE_GATE",
            "applicability_limits": [
                "20% span headroom and 0.30V fold are stated heuristics, "
                "not foundry limits",
                "chopper required_comp proxy = signed D; a real tracking "
                "rail must state its own range in volts and be measured "
                "per corner",
                "synthetic PASS cases prove gate logic, not circuit "
                "performance; no tracking-rail/bipolar circuit measured yet"],
            "invalidation": "MOS tracking-rail/fold-restored chopper or "
                "bipolar tracking trim measured at >=2 corners incl cold, "
                "range covering span+margin, fold>=0.30V, nominal "
                "|D|<=350uV all corners, then MC n=30 per 015 protocol",
            "reuse": "r9_gate.check_r9 preclaim; mc_gate015.precondition "
                     "before spending MC decks"}]}
    (HERE / "knowledge_entry.json").write_text(json.dumps(knowledge, indent=1))
    (HERE / "ledger.json").write_text(json.dumps(
        {"cap": 0, "used": 0, "kind": "mc_not_run_precondition_fail",
         "ledger": [], "note": "0 decks run in 015 workstream C by "
                               "design; ffm40 +793.24uV > 350uV limit"},
        indent=1))
    results = {
        "mission": "MISSION015 workstream C (MC precondition + AEIC R9)",
        "production": "NOT approved; reserved gates untouched; no push/zip",
        "blockers": {"parents_open": 12, "retired": 0,
                     "note": "unchanged; MC gated off retires nothing"},
        "decks_run_this_workstream": 0, "large_mc_run": False,
        "nominal_014_best_uV": nominal,
        "mc_precondition": {"allowed": allowed, "per_corner": detail,
                            "rule": "|D_nom|<=350uV all 5 corners",
                            "blocking_corner": "ffm40",
                            "cross_check_vs_014_gate": cross},
        "base_deck_audits": audits,
        "protocol_summary": {
            "primary_corner": proto["primary_corner"],
            "secondary_corner": proto["secondary_corner"],
            "planned_decks_primary": proto["planned_decks_primary"],
            "planned_decks_total_both_cold":
                proto["planned_decks_total_both_cold"],
            "deck_list_in": "protocol.json deck_list seq 1-60",
            "stats_plan_in": "protocol.json stats_plan"},
        "r9": {"seeded": r9,
               "seeded_match": f"{sum(c['match'] for c in r9)}/{len(r9)}",
               "thresholds": {"FOLD_MIN_V": 0.30,
                              "SPAN_MARGIN_FRAC": 0.20}},
        "knowledge": {"entries_before": 15, "entries_after": 16,
                      "new": ["KB-CHOP-006"]},
        "metrics": {"CPA": "UNKNOWN (unchanged)",
                    "sims_avoided": "UNKNOWN; 30-60 MC decks not spent "
                                    "while precondition FAILs is "
                                    "protocol gating, not a measured "
                                    "saving claim"},
    }
    (HERE / "results.json").write_text(json.dumps(results, indent=1))
    print(json.dumps({"mc_allowed": allowed, "cross": cross,
                      "r9_match": results["r9"]["seeded_match"],
                      "audits_par_ok": {k: v["par_eq_m_ok"]
                                        for k, v in audits.items()}},
                     indent=1))


if __name__ == "__main__":
    main()
