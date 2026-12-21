#!/usr/bin/env python3
"""Tests for aeic_next (offline; synthetic actuals labelled as such).
Run: python3 test_aeic_next.py  (pytest-compatible)"""
import copy, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import aeic_next as N

def test_blind_unseen_frozen_and_abstains():
    t = N.blind_table()
    assert len(t["rows"]) == 18 and len(t["abstain_rows"]) == 5
    assert all((r["w_fold_um"], r["w_mcasc_um"]) not in N.SEEN_GEOMETRIES for r in t["rows"])
    assert all(a["model_abstained_now"] for a in t["abstain_rows"])
    assert N.verify_frozen(t) and t["live_budget_estimate"]["decks"] == 18
    assert "owner" in t["live_budget_estimate"]["status"]
    # boundary design: at least one no-accept and one accept call per protocol
    calls = [r["accept_call_pred_minus_gb_ge_28"] for r in t["rows"]]
    assert any(calls) and not all(calls), calls
    # deterministic refreeze
    assert N.blind_table()["table_sha256"] == t["table_sha256"]

def test_score_refuses_tamper_and_counts_fa_fr():
    t = N.blind_table()
    bad = copy.deepcopy(t); bad["rows"][0]["pm_pred_deg"] += 1.0
    try:
        N.score_blind(bad, {}); assert False, "tamper not refused"
    except ValueError as e:
        assert "HASH_MISMATCH" in str(e)
    # synthetic actuals (illustrative): force one FA + one FR
    acc = next(r for r in t["rows"] if r["accept_call_pred_minus_gb_ge_28"])
    rej = next(r for r in t["rows"] if not r["accept_call_pred_minus_gb_ge_28"])
    s = N.score_blind(t, {acc["id"]: 27.0, rej["id"]: 30.0})
    assert len(s["false_accept"]) == 1 and len(s["false_reject"]) == 1
    assert s["n_scored"] == 2 and s["n_unscored"] == 16

def test_lut_regime_margin_ordering_and_abstain():
    sat = N.lut_uncertainty_pct("gm_id_per_v", "nfet_03v3", "typical", True)
    tri = N.lut_uncertainty_pct("gm_id_per_v", "nfet_03v3", "typical", False)
    assert tri["margin_pct"] > sat["margin_pct"]          # triode ~1.18 vs sat envelope
    assert tri["margin_pct"] == 1.177 and sat["margin_pct"] == 0.7  # corner-typical dominates sat
    gds_tri = N.lut_uncertainty_pct("gds_id_per_v", "nfet_03v3", "typical", False)
    assert gds_tri["decision"] == "ABSTAIN_ESCALATE_TO_SIM" and gds_tri["margin_pct"] > 6
    assert N.lut_uncertainty_pct("gm_id_per_v", "nfet_03v3", "fs", True)["decision"] == "ABSTAIN"
    assert N.lut_uncertainty_pct("bogus", "nfet_03v3", "ss", True)["margin_pct"] is None
    # margin never shrinks below overall p95 floor
    for q in ("id_a", "gm_id_per_v", "gds_id_per_v", "cgg_per_w_f_um"):
        u = N.lut_uncertainty_pct(q, "pfet_03v3", "ff", True)
        assert u["margin_pct"] >= u["components_p95_pct"]["overall"]

def test_pm_margin_wiring_adds_never_shrinks():
    sat = N.pm_margin_from_lut(150, 90, "typical", True)
    tri = N.pm_margin_from_lut(150, 90, "typical", False)
    assert sat["total_guardband_deg"] >= 2.0 and tri["total_guardband_deg"] > sat["total_guardband_deg"]
    assert tri["lut_pm_delta_deg"] > 0

def test_cpa_reg_unknown_with_reasons():
    c = N.cpa_reg_event()
    assert c["validation_errors"] == []
    assert c["headline"]["cpa"] is None and c["headline"]["status"] == "unknown"
    assert set(c["headline"]["blocking_categories"]) == {"human_time", "failure_cost"}
    assert any("zero denominator" in r for r in c["headline_unknown_reasons"])
    lb = c["ledger_breakdown"]
    assert (lb["cap"], lb["count"], lb["unspent"]) == (84, 83, 1)
    assert lb["by_variant"] == {"REG": 38, "F5": 22, "candB": 17, "ideal_nb_phase0": 6}
    cats = c["event"]["categories"]
    assert cats["generation_evals"]["value"] + cats["verification"]["value"] == 83
    assert cats["compute_wall"]["value"] > 0 and cats["n_verified_valid"]["value"] == 0
    assert cats["human_time"]["value"] is None  # unknown never zero-filled

def test_sim_reduction_honest_bounds():
    s = N.sim_reduction()
    assert s["measured_sample"]["all_actual_pass"] is True
    a, b = s["policy_A_safe_screening"], s["policy_B_boundary_only"]
    assert a["reduction_frac"] == 0.0 and a["simulate"] == 21   # nothing confidently rejected
    assert b["false_accept_in_sample"] == 0 and b["skip_confident_accept"] == 18
    assert b["fa_rate_95pct_upper_bound_rule_of_three"] > 0.15  # 0/18 proves little
    sweep = s["guardband_sweep_measured_rows"]
    assert all(x["false_accept"] == 0 for x in sweep)           # one-sided sample
    assert [x["false_reject"] for x in sweep] == sorted(x["false_reject"] for x in sweep)
    assert sweep[3]["guardband_deg"] == 2.0 and sweep[3]["false_reject"] == 3  # matches C7
    p = s["illustrative_pool"]
    assert abs(p["confident_reject_frac"] + p["boundary_frac"] + p["confident_accept_frac"] - 1) < 0.01

if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
    print("ALL PASS")
