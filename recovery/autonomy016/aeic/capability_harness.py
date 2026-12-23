#!/usr/bin/env python3
"""AUTONOMY-016 capability verification harness.

015 graded the 12 capabilities by audit (3 verified / 9 partial).
This harness *executes* each capability on real inputs -- the actual
013 agents, 014 ngspice adapter/orchestrator, and 015 engines,
imported by path via reuse016 (attribution there; nothing copied) --
with a positive case, a negative control, and a NaN/abstention
control per capability, then classifies honestly:

  VERIFIED  every executed check passed AND the executed checks cover
            the capability's full claimed scope (scope_complete)
  PARTIAL   checks pass but scope is narrower than the capability
            name (screen / single-corner / synthetic / generic-deck),
            or a check failed (defect recorded, never hidden)
  BLOCKED   a required resource (tool binary, LUT file) is missing:
            named, never reported as PASS or silently PARTIAL

Executing checks does not remove scope limits, so no capability is
upgraded past its 015 grade by this harness alone: C01/C08/C11 stay
VERIFIED at their explicitly bounded scope (T0 analytic / T0 budgets
/ Level-1 DAG), the other nine stay PARTIAL with the limit named.
`validate_results` machine-checks a results dict for inflated
classifications, false SYSTEM_READY, blockers closed without
evidence, count mismatches and non-finite numbers.
"""
import copy
import json
import math
import os
import tempfile

from recovery_controller import RecoveryController
from reuse016 import agents013, constraint013, mod014, mod015

A013 = agents013()
CE013 = constraint013()
ngspice014 = mod014("ngspice_adapter")
orch014 = mod014("orchestrator")
audit015 = mod015("capability_audit")
topology015 = mod015("topology")
layout015 = mod015("layout_feasibility")
qualification015 = mod015("qualification")
learning015 = mod015("learning")
orchplan015 = mod015("orchestration_planner")
blocker015 = mod015("blocker_engine")

CLASSIFICATIONS = ("VERIFIED", "PARTIAL", "BLOCKED")

# Scope actually covered by the executed checks. scope_complete=True
# only where 015 already graded verified at that bounded scope.
SCOPE = {
    "C01": (True, "T0 analytic spec feasibility only"),
    "C02": (False, "screen over declared topologies; no generation, "
                   "no simulation"),
    "C03": (False, "single PDK/corner LUT query; Avt/flicker/rating "
                   "UNKNOWN"),
    "C04": (False, "gm/ID sizing screen; no closed-loop ngspice "
                   "optimisation, no corner/MC-aware sizing"),
    "C05": (False, "generic-device decks only; .include/.lib refused "
                   "so GF180 PDK decks are BLOCKED in this adapter; "
                   "no PSS/Pnoise/MC harness"),
    "C06": (False, "rectangle packing screen; not layout/DRC/LVS; "
                   "foundry DRC TOOL_BLOCKED (P09)"),
    "C07": (False, "controller loop executed on supplied experiment "
                   "functions; general analog diagnosis unproven"),
    "C08": (True, "T0 budget arithmetic only (power/area/noise RSS, "
                  "FW reserve)"),
    "C09": (False, "seeded controls + claim audit; not clean-checkout "
                   "independent qualification (RD-011B/RD-012, P11)"),
    "C10": (False, "labelled synthetic benchmark in-distribution "
                   "only; OOD abstains; CPA UNKNOWN"),
    "C11": (True, "Level-1 agent DAG planning + execution/resume; "
                  "not Level-3 autonomy"),
    "C12": (False, "closure-evidence enforcement; cannot judge "
                   "whether a supplied measurement is true"),
}


def classify(checks, scope_complete, resource_missing=None):
    if resource_missing:
        return "BLOCKED"
    if checks and all(c["passed"] for c in checks) and scope_complete:
        return "VERIFIED"
    return "PARTIAL"


def _chk(name, expected, observed, passed):
    return {"name": name, "expected": expected,
            "observed": str(observed), "passed": bool(passed)}


def _fin(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x)


# ------------------------------------------------------------ executors
def _c01():
    checks, ev = [], {}
    r = CE013.propagate_adc_chain(sndr_db=85, vin_pk_v=0.020,
                                  ota_share_frac=1.0)
    nd_uv = r["quantities"]["total_noise_budget_vrms"] * 1e6
    ev["nd_budget_uv_at_20mv_85db"] = nd_uv
    checks.append(_chk("known_point_20mv_85db", "nd ~= 0.795 uVrms",
                       f"{nd_uv:.3f} uVrms", abs(nd_uv - 0.795) < 0.01))
    r2 = CE013.propagate_adc_chain(sndr_db=85, vin_pk_v=0.020,
                                   other_noise_vrms=2e-6)
    checks.append(_chk("infeasible_other_noise", "INFEASIBLE",
                       r2["status"], r2["status"] == "INFEASIBLE"))
    r3 = A013.SpecFeasibilityAgent().run(
        {"sndr_db": float("nan"), "vin_pk_v": 0.02})
    checks.append(_chk("nan_sndr_abstains", "ABSTAIN", r3.status,
                       r3.status == "ABSTAIN"))
    r4 = A013.SpecFeasibilityAgent().run(
        {"sndr_db": 85, "vin_pk_v": 0.02, "ota_share_frac": 1,
         "est_power_mw": 5, "power_budget_mw": 1})
    checks.append(_chk("power_budget_breach_fails", "FAIL", r4.status,
                       r4.status == "FAIL"))
    return checks, ev, None


def _c02():
    checks, ev = [], {}
    r = topology015.TopologyAgent().run({
        "supply_v": 3.3, "required_swing_v": 2.0, "topologies": [
            {"name": "folded_cascode", "stack_vdsat_v": [0.2, 0.2, 0.2],
             "vout_min_v": 0.4, "vout_max_v": 2.9,
             "branch_currents_a": [100e-6, 100e-6], "area_um2": 4474,
             "excursion_v": 3.3, "rating_v": None, "basis": "real_mos"},
            {"name": "telescopic_overstack",
             "stack_vdsat_v": [0.9, 0.9, 0.9, 0.9],
             "vout_min_v": 0.4, "vout_max_v": 2.9,
             "branch_currents_a": [80e-6], "area_um2": 3000,
             "basis": "real_mos"},
            {"name": "ideal_chopper_screen", "stack_vdsat_v": [0.2],
             "vout_min_v": 0.2, "vout_max_v": 3.1,
             "branch_currents_a": [50e-6], "area_um2": 2000,
             "basis": "ideal_elements"}]})
    ranking = r.outputs.get("ranking") or {}
    ev["ranking_best_first"] = ranking.get("ranking_best_first")
    ev["excluded"] = [e["name"] for e in ranking.get("excluded", [])]
    checks.append(_chk("survivor_ranked", "folded_cascode first",
                       ev["ranking_best_first"],
                       ev["ranking_best_first"] == ["folded_cascode"]))
    checks.append(_chk("overstack_and_ideal_excluded",
                       "both excluded with reasons", ev["excluded"],
                       set(ev["excluded"]) ==
                       {"telescopic_overstack", "ideal_chopper_screen"}))
    r2 = A013.ArchitectureRankingAgent().run({
        "weights": {"power": (1, "min"), "sndr": (1, "max")},
        "candidates": [
            {"name": "chop", "metrics": {"power": 0.9, "sndr": 88}},
            {"name": "nan_cand",
             "metrics": {"power": float("nan"), "sndr": 90}}]})
    checks.append(_chk("nan_candidate_never_ranked", "[chop]",
                       r2.outputs.get("ranking_best_first"),
                       r2.outputs.get("ranking_best_first") == ["chop"]))
    r3 = topology015.TopologyAgent().run({})
    checks.append(_chk("missing_inputs_abstain", "ABSTAIN", r3.status,
                       r3.status == "ABSTAIN"))
    return checks, ev, None


def _c03(lut_path=None):
    checks, ev = [], {}
    agent = A013.PDKDeviceCharAgent(lut_path) if lut_path \
        else A013.PDKDeviceCharAgent()
    r = agent.run({"device": "nfet_03v3", "corner": "typical",
                   "l_um": 1.0, "vds_v": 1.0, "vgs_v": 1.0})
    if r.status != "OK":
        return ([_chk("real_lut_query", "OK", r.status, False)],
                {"missing": r.missing},
                "GF180 gm/ID LUT unavailable: " + "; ".join(r.missing))
    ev["gm_id_per_v"] = r.quantities["gm_id_per_v"]
    ev["lut_rows_total"] = r.quantities["lut_rows_total"]
    ev["applicability"] = r.quantities["applicability"]
    checks.append(_chk("real_lut_query", "OK, 40986 rows, 0<gm/ID<40",
                       f"{r.status} rows={ev['lut_rows_total']} "
                       f"gm/id={ev['gm_id_per_v']:.3f}",
                       ev["lut_rows_total"] == 40986
                       and 0 < ev["gm_id_per_v"] < 40))
    r2 = agent.run({"device": "nfet_03v3", "corner": "typical",
                    "l_um": 100.0, "vds_v": 1.0, "vgs_v": 1.0})
    checks.append(_chk("no_extrapolation", "ABSTAIN", r2.status,
                       r2.status == "ABSTAIN"))
    r3 = A013.PDKDeviceCharAgent("/nonexistent/lut.csv").run(
        {"device": "nfet_03v3", "corner": "typical", "l_um": 1,
         "vds_v": 1, "vgs_v": 1})
    checks.append(_chk("missing_lut_abstains_not_invents", "ABSTAIN",
                       r3.status, r3.status == "ABSTAIN"))
    return checks, ev, None


def _c04():
    checks, ev = [], {}
    r = A013.SizingAgent().run({"gbw_hz": 1e6, "cl_f": 2e-12,
                                "gm_id_grid": [10, 20],
                                "id_per_w_a_per_um": 5e-6})
    ev["gm_required_s"] = r.quantities.get("gm_required_s")
    checks.append(_chk("gm_from_gbw_exact", "2*pi*1e6*2pF",
                       ev["gm_required_s"],
                       r.status == "OK" and _fin(ev["gm_required_s"])
                       and abs(ev["gm_required_s"]
                               - 2 * math.pi * 1e6 * 2e-12) < 1e-15))
    best = (r.outputs.get("candidates_ranked_by_w") or [{}])[0]
    checks.append(_chk("higher_gm_id_less_width", "gm/id=20 best",
                       best.get("gm_id_per_v"),
                       best.get("gm_id_per_v") == 20))
    r2 = A013.SizingAgent().run({"gbw_hz": float("nan"), "cl_f": 1e-12,
                                 "gm_id_grid": [15],
                                 "id_per_w_a_per_um": 5e-6})
    checks.append(_chk("nan_gbw_abstains", "ABSTAIN", r2.status,
                       r2.status == "ABSTAIN"))
    r3 = A013.SizingAgent().run({"gbw_hz": 1e3, "cl_f": 1e-12,
                                 "en_v_sqrt_hz": 5e-9,
                                 "gm_id_grid": [15],
                                 "id_per_w_a_per_um": 5e-6})
    checks.append(_chk("noise_basis_can_dominate", "noise in gm_basis",
                       r3.outputs.get("gm_basis"),
                       "noise" in str(r3.outputs.get("gm_basis"))))
    return checks, ev, None


def _c05(ngspice_binary=None):
    checks, ev = [], {}
    binary = ngspice_binary or ngspice014.DEFAULT_NGSPICE
    probe = ngspice014.probe(binary)
    ev["probe"] = probe
    if probe["status"] != "OK":
        return ([_chk("ngspice_probe", "OK", probe["status"], False)],
                ev, probe.get("missing", "ngspice unavailable"))
    res = ngspice014.run_deck(ngspice014.rc_step_deck(), binary=binary)
    cross = ngspice014.cross_check(res.get("measurements", {}),
                                   ngspice014.rc_expected())
    ev["rc_measurements"] = res.get("measurements")
    ev["rc_rel_errors"] = cross.get("rel_errors")
    ev["tool_version"] = res.get("tool_version")
    checks.append(_chk("real_ngspice_rc_known_answer",
                       "OK, cross-check rel err <1%",
                       f"{res['status']} {cross['status']} "
                       f"{cross.get('rel_errors')}",
                       res["status"] == "OK"
                       and cross["status"] == "OK"))
    bad = ngspice014.run_deck(
        "PDK deck\n.include gf180.lib\nV1 in 0 1\n.end\n", binary=binary)
    checks.append(_chk("include_deck_refused", "FAIL deck_rejected",
                       f"{bad['status']} {bad.get('failure_class')}",
                       bad["status"] == "FAIL"
                       and bad.get("failure_class") == "deck_rejected"))
    r = A013.VerificationAgent().run({
        "kind": "sndr_value", "claim": "SNDR 91dB",
        "evidence": {"stated_sndr_db": 91, "signal_power": 1.0,
                     "noise_power": 1e-7}})  # actually 70 dB
    checks.append(_chk("inflated_sndr_caught", "DEFECT", r.status,
                       r.status == "DEFECT"))
    r2 = A013.VerificationAgent().run({
        "kind": "sndr_value", "claim": "SNDR 85dB",
        "evidence": {"stated_sndr_db": 85.0, "signal_power": 1.0,
                     "noise_power": 10 ** -8.5,
                     "method": "tran_noise", "fnoicor": 1}})
    checks.append(_chk("clean_sndr_passes", "OK", r2.status,
                       r2.status == "OK"))
    return checks, ev, None


def _c06():
    checks, ev = [], {}
    r = layout015.LayoutFeasibilityAgent().run({
        "keepout_w_um": 1650, "keepout_h_um": 200, "guard_frac": 0.10,
        "cells": [{"name": "ota", "w_um": 400, "h_um": 150,
                   "proven": True},
                  {"name": "pga", "w_um": 500, "h_um": 160,
                   "proven": False},
                  {"name": "adc_caps", "w_um": 600, "h_um": 170,
                   "proven": True}]})
    ev["afe_keepout_screen"] = {"status": r.status,
                                "defects": r.defects,
                                "n_overflow":
                                r.quantities.get("n_overflow")}
    checks.append(_chk("afe_overflow_fail_retained", "FAIL",
                       r.status, r.status == "FAIL"))
    r2 = layout015.LayoutFeasibilityAgent().run({
        "keepout_w_um": 1000, "keepout_h_um": 500, "guard_frac": 0.0,
        "cells": [{"name": "a", "w_um": 400, "h_um": 200,
                   "proven": True},
                  {"name": "b", "w_um": 400, "h_um": 200,
                   "proven": True}]})
    geo = layout015.check_geometry(r2.outputs.get("placements", []),
                                   1000, 500)
    checks.append(_chk("packing_fits_geometry_clean", "OK, no overlap",
                       f"{r2.status} geo_defects={geo}",
                       r2.status == "OK" and geo == []))
    r3 = A013.LayoutAgent().run({
        "keepout_um2": 10000, "matching_claimed": True,
        "cells": [{"name": "pair", "area_um2": 100, "proven": True}]})
    checks.append(_chk("matching_without_avt_abstains", "ABSTAIN",
                       r3.status, r3.status == "ABSTAIN"))
    r4 = layout015.LayoutFeasibilityAgent().run({
        "keepout_w_um": 1000, "keepout_h_um": 500,
        "cells": [{"name": "x", "area_um2": 1000}]})
    checks.append(_chk("missing_dimensions_abstain", "ABSTAIN",
                       r4.status, r4.status == "ABSTAIN"))
    return checks, ev, None


def _c07():
    checks, ev = [], {}
    r = A013.DiagnosisAgent().run({
        "signatures": {"sign_flip_with_size": True,
                       "ideal_passes": True},
        "ablations_done": [],
        "hypotheses": [
            {"name": "switch_ron_injection",
             "supports": {"sign_flip_with_size": 3, "ideal_passes": 2},
             "required_ablations": ["corner_screen"]},
            {"name": "bias_topology", "supports": {"ideal_passes": -1},
             "contradicts": {"ideal_passes": 3}}]})
    top = r.outputs.get("top") or {}
    checks.append(_chk("diagnosis_ranked_ablation_capped",
                       "switch_ron_injection UNCONFIRMED",
                       f"{top.get('hypothesis')} {top.get('state')}",
                       top.get("hypothesis") == "switch_ron_injection"
                       and top.get("state") == "UNCONFIRMED"))
    # executed recovery loop (016 controller), converging experiment
    values = {"scale_core": 700.0, "delay_chop": 320.0}
    ctl = RecoveryController(
        {"metric": "d_error_uv", "threshold": 500.0, "direction": "le"},
        strategies=[{"name": n, "params": {}, "cost_sims": 4}
                    for n in values],
        verifier=lambda o: {"passed": o["metric_value"] <= 500,
                            "method": "independent_recompute"})
    rep = ctl.run({"status": "FAIL", "metric_value": 900.0,
                   "defects": ["settling D error exceeds gate"]},
                  lambda s: {"status": "OK",
                             "metric_value": values[s["name"]]})
    ev["controller_status"] = rep["status"]
    ev["controller_experiments"] = rep["experiments_executed"]
    checks.append(_chk("recovery_loop_executed_verified",
                       "VERIFIED_PASS in 2 experiments",
                       f"{rep['status']} n={rep['experiments_executed']}",
                       rep["status"] == "VERIFIED_PASS"
                       and rep["experiments_executed"] == 2
                       and rep["audit_chain_intact"]))
    # stall control: flat metric must escalate, not burn all budget
    ctl2 = RecoveryController(
        {"metric": "d_error_uv", "threshold": 500.0, "direction": "le"},
        strategies=[{"name": f"s{i}", "params": {}, "cost_sims": 4}
                    for i in range(6)],
        stall_window=3, stall_epsilon=5.0)
    seq = iter([895.0, 893.0, 892.0, 891.0, 890.0, 889.0])
    rep2 = ctl2.run({"status": "FAIL", "metric_value": 900.0,
                     "defects": ["flat"]},
                    lambda s: {"status": "FAIL",
                               "metric_value": next(seq)})
    checks.append(_chk("stall_escalates", "ESCALATED_STALL",
                       rep2["status"],
                       rep2["status"] == "ESCALATED_STALL"))
    ctl3 = RecoveryController(
        {"metric": "d_error_uv", "threshold": 500.0, "direction": "le"},
        strategies=[{"name": "a", "params": {}, "cost_sims": 4}])
    rep3 = ctl3.run({"status": "FAIL", "metric_value": float("nan"),
                     "defects": ["nan measurement"]},
                    lambda s: {"status": "OK", "metric_value": 1.0})
    checks.append(_chk("nan_metric_abstains", "ABSTAIN_NAN_OR_MISSING",
                       rep3["status"],
                       rep3["status"] == "ABSTAIN_NAN_OR_MISSING"
                       and rep3["experiments_executed"] == 0))
    return checks, ev, None


def _c08():
    checks, ev = [], {}
    r = A013.SystemIntegrationAgent().run({
        "blocks": [{"name": "afe", "power_mw": 4.77,
                    "area_um2": 396200, "noise_uvrms": 0.6},
                   {"name": "dig", "power_mw": 1.0,
                    "area_um2": 100000, "noise_uvrms": 0.3}],
        "budgets": {"power_mw": 10, "area_um2": 330000,
                    "noise_uvrms": 0.795},
        "fw_size_b": 16016, "imem_b": 16384})
    ev["total_noise_uvrms"] = r.quantities.get("total_noise_uvrms")
    checks.append(_chk("area_and_fw_reserve_fail", "FAIL", r.status,
                       r.status == "FAIL"))
    checks.append(_chk("noise_rss_exact", "hypot(0.6,0.3)",
                       ev["total_noise_uvrms"],
                       _fin(ev["total_noise_uvrms"])
                       and abs(ev["total_noise_uvrms"]
                               - math.hypot(0.6, 0.3)) < 1e-12))
    r2 = A013.SystemIntegrationAgent().run({
        "blocks": [{"name": "afe", "power_mw": 1.0, "area_um2": 1000,
                    "noise_uvrms": 0.1}],
        "budgets": {"power_mw": 10, "area_um2": 330000,
                    "noise_uvrms": 0.795},
        "fw_size_b": 10000, "imem_b": 16384})
    checks.append(_chk("within_budgets_passes", "OK", r2.status,
                       r2.status == "OK"))
    r3 = A013.SystemIntegrationAgent().run({
        "blocks": [{"name": "afe", "power_mw": None}],
        "budgets": {"power_mw": 10}})
    checks.append(_chk("missing_field_abstains_not_zero", "ABSTAIN",
                       r3.status, r3.status == "ABSTAIN"))
    return checks, ev, None


def _c09():
    checks, ev = [], {}
    controls = qualification015.run_controls()
    ev["controls"] = controls
    checks.append(_chk("seeded_controls", "3/3 defect, 2/2 clean",
                       f"{controls['defect_caught']}/"
                       f"{controls['defect_total']} defect, "
                       f"{controls['clean_passed']}/"
                       f"{controls['clean_total']} clean",
                       controls["status"] == "PASS"))
    r = qualification015.audit_claim({
        "claim": "VERIFIED_ONE_WITNESS", "kind": "scoped",
        "evidence": {"scope": "screen_only"}, "verified": True,
        "evidence_refs": [{"ref": "run1", "producer": "ngspice"},
                          {"ref": "run2", "producer": "ngspice"}]})
    checks.append(_chk("one_witness_verified_claim_defect", "DEFECT",
                       r["status"], r["status"] == "DEFECT"))
    r2 = A013.QualificationAgent().run({"claims": [
        {"claim": "EXCURSION_OK", "kind": "excursion",
         "evidence": {"max_terminal_v": 3.49, "nominal_supply_v": 3.3,
                      "rating_v": None,
                      "rating_dispositioned": False}}]})
    checks.append(_chk("unknown_rating_excursion_defect", "DEFECT",
                       r2.status, r2.status == "DEFECT"))
    r3 = A013.QualificationAgent().run({"claims": [
        {"claim": "?", "kind": "nonsense", "evidence": {}}]})
    checks.append(_chk("unknown_kind_abstains", "ABSTAIN", r3.status,
                       r3.status == "ABSTAIN"))
    return checks, ev, None


def _c10():
    checks, ev = [], {}
    held = learning015.held_out_evaluation()
    ev["held_out"] = {k: held[k] for k in
                      ("verdict", "ranker_top1_accuracy",
                       "blind_baseline_top1_accuracy", "ood_status",
                       "n_episodes", "n_held_out")}
    checks.append(_chk("held_out_ranker_beats_blind",
                       "PASS_IN_DISTRIBUTION, ranker 1.0 > blind",
                       f"{held['verdict']} ranker="
                       f"{held['ranker_top1_accuracy']} blind="
                       f"{held['blind_baseline_top1_accuracy']}",
                       held["verdict"] == "PASS_IN_DISTRIBUTION"
                       and held["ranker_top1_accuracy"] == 1.0
                       and held["blind_baseline_top1_accuracy"] < 1.0))
    checks.append(_chk("ood_abstains", "ABSTAIN", held["ood_status"],
                       held["ood_status"] == "ABSTAIN"))
    store = learning015.ExperimentStore()
    store.record("ctx", "strat", 0.5, 4, "test")
    tamper_refused = False
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "store.json")
        store.save(path)
        with open(path) as f:
            body = json.load(f)
        body["records"][0]["reward"] = 1.0
        with open(path, "w") as f:
            json.dump(body, f)
        try:
            learning015.ExperimentStore.load(path)
        except ValueError:
            tamper_refused = True
    checks.append(_chk("tampered_store_refused", "ValueError",
                       tamper_refused, tamper_refused))
    nan_refused = False
    try:
        store.record("ctx", "strat", float("nan"))
    except ValueError:
        nan_refused = True
    checks.append(_chk("nan_reward_refused", "ValueError", nan_refused,
                       nan_refused))
    return checks, ev, None


def _orchestrator_dag():
    """014 orchestrator on a real 2-node 013-agent DAG: interrupt,
    resume, and compare artifact ids with an uninterrupted run."""
    def nodes():
        return [orch014.Node(
                    "sizing", "4_sizing",
                    {"gbw_hz": 1e6, "cl_f": 2e-12,
                     "gm_id_grid": [10, 15, 20],
                     "id_per_w_a_per_um": 5e-6}),
                orch014.Node(
                    "ranking", "2_architecture_ranking",
                    {"weights": {"power": [1, "min"],
                                 "sndr": [1, "max"]},
                     "candidates": [
                         {"name": "chop",
                          "metrics": {"power": 0.9, "sndr": 88}},
                         {"name": "plain",
                          "metrics": {"power": 0.5, "sndr": 80}}]},
                    depends_on=("sizing",))]
    with tempfile.TemporaryDirectory() as td:
        ref = orch014.Orchestrator(os.path.join(td, "ref"), nodes())
        ref_summary = ref.run()
        cut = orch014.Orchestrator(os.path.join(td, "cut"), nodes())
        cut.run(interrupt_after_steps=1)
        resumed = orch014.Orchestrator.resume(os.path.join(td, "cut"))
        res_summary = resumed.run()
    return ref_summary, res_summary


def _c11():
    checks, ev = [], {}
    eng = blocker015.BlockerEngine()
    plan = orchplan015.plan_from_blockers(eng)
    ev["ready_now"] = plan["ready_now"]
    ev["blocked_owner"] = [b["id"] for b in plan["blocked_owner"]]
    ev["critical_path"] = plan["critical_path"]
    checks.append(_chk("plan_from_blockers", "ready_now=[P08]",
                       plan["ready_now"], plan["ready_now"] == ["P08"]))
    checks.append(_chk("owner_gates_never_scheduled",
                       "P07/P10 BLOCKED_OWNER",
                       ev["blocked_owner"],
                       {"P07", "P10"} <= set(ev["blocked_owner"])
                       and not ({"P07", "P10"}
                                & set(plan["scheduled"]))))
    cyc = orchplan015.plan_tasks([
        {"id": "a", "depends_on": ["b"], "budget_sims": 1},
        {"id": "b", "depends_on": ["a"], "budget_sims": 1}])
    checks.append(_chk("cycle_is_defect", "DEFECT", cyc["status"],
                       cyc["status"] == "DEFECT"))
    ref, res = _orchestrator_dag()
    ev["dag"] = {"ref_status": ref["run_status"],
                 "resumed_status": res["run_status"],
                 "steps": res["steps_used"],
                 "artifact_ids_equal":
                 ref["artifact_ids"] == res["artifact_ids"]}
    checks.append(_chk("dag_interrupt_resume_identical",
                       "COMPLETED, artifact ids equal to reference",
                       ev["dag"],
                       ref["run_status"] == "COMPLETED"
                       and res["run_status"] == "COMPLETED"
                       and res["steps_used"] == 2
                       and set(res["node_states"].values())
                       == {"SUCCEEDED"}
                       and ref["artifact_ids"] == res["artifact_ids"]))
    return checks, ev, None


def _good_evidence(eng, bid, spent=1):
    """Evidence satisfying every criterion of bid. Fixture logic
    follows autonomy015 test_autonomy015.good_evidence (attributed);
    used only on a sandbox engine copy, never the real register."""
    b = eng.blockers[bid]
    crit = {}
    for c in b["criteria"]:
        v = True if c["op"] == "is_true" else \
            False if c["op"] == "is_false" else c["threshold"]
        crit[c["id"]] = {"value": v, "tier": c["min_tier"], "refs": [
            {"ref": f"{bid}-{c['id']}-a", "producer": "ngspice",
             "sha256": "a" * 64},
            {"ref": f"{bid}-{c['id']}-b",
             "producer": "independent_audit", "sha256": "a" * 64}]}
    ev = {"criteria": crit, "spent_sims": spent}
    if b["owner_gate"]:
        ev["owner_approval"] = {"approver": "owner",
                                "ref": "owner-decision-record"}
    return ev


def _c12():
    checks, ev = [], {}
    eng = blocker015.BlockerEngine()
    ev["counts"] = eng.counts()
    refused = [bid for bid in sorted(eng.blockers)
               if eng.attempt_closure(bid, {})["status"] == "REFUSED"]
    checks.append(_chk("empty_evidence_refused_all_12",
                       "12 REFUSED, counts 12 open / 0 retired",
                       f"{len(refused)} refused {eng.counts()}",
                       len(refused) == 12
                       and eng.counts()["open_parents"] == 12
                       and eng.counts()["retired_parents"] == 0))
    nan_ev = _good_evidence(eng, "P08")
    first = sorted(nan_ev["criteria"])[0]
    nan_ev["criteria"][first]["value"] = float("nan")
    verdict = eng.attempt_closure("P08", nan_ev)
    checks.append(_chk("nan_evidence_value_refused", "REFUSED",
                       verdict["status"],
                       verdict["status"] == "REFUSED"))
    # positive path on a sandbox copy only; real register untouched
    sandbox = blocker015.BlockerEngine()
    closed = [sandbox.attempt_closure(bid, _good_evidence(sandbox, bid))
              ["status"] for bid in ("P10", "P03", "P04")]
    reopened = sandbox.reopen(
        "P10", "contradicting evidence (harness control)",
        refs=[{"ref": "harness-control", "producer": "harness"}])
    ev["sandbox_closed"] = closed
    ev["sandbox_reopen_cascade"] = reopened.get("cascade")
    checks.append(_chk("sandbox_close_chain_and_cascade_reopen",
                       "P10/P03/P04 CLOSED then cascade reopen",
                       f"closed={closed} cascade="
                       f"{reopened.get('cascade')}",
                       closed == ["CLOSED"] * 3
                       and set(reopened.get("cascade", []))
                       == {"P10", "P03", "P04"}
                       and eng.counts()["retired_parents"] == 0))
    tamper_refused = False
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "register.json")
        eng.save(path)
        with open(path) as f:
            body = json.load(f)
        body["blockers"][0]["status"] = "CLOSED"  # close without evidence
        with open(path, "w") as f:
            json.dump(body, f)
        try:
            blocker015.BlockerEngine.load(path)
        except ValueError:
            tamper_refused = True
    checks.append(_chk("tampered_register_refused", "ValueError",
                       tamper_refused, tamper_refused))
    return checks, ev, None


EXECUTORS = {"C01": _c01, "C02": _c02, "C03": _c03, "C04": _c04,
             "C05": _c05, "C06": _c06, "C07": _c07, "C08": _c08,
             "C09": _c09, "C10": _c10, "C11": _c11, "C12": _c12}


# ------------------------------------------------------- readiness audit
def _ready_conditions(results):
    caps = results.get("capabilities") or []
    blockers = results.get("blockers") or {}
    reasons = []
    not_verified = [c["id"] for c in caps
                    if c.get("classification") != "VERIFIED"]
    if len(caps) != 12:
        reasons.append(f"{len(caps)} capabilities, expected 12")
    if not_verified:
        reasons.append(f"capabilities not VERIFIED: {not_verified}")
    if blockers.get("open_parents") != 0:
        reasons.append(f"{blockers.get('open_parents')} parent "
                       "blockers still open")
    return reasons


def audit_readiness_claim(claim, results):
    """Audit a SYSTEM_READY / NOT_READY claim against executed
    results. A false SYSTEM_READY is a DEFECT, never accepted."""
    reasons = _ready_conditions(results)
    ready = not reasons
    if claim == "SYSTEM_READY":
        return {"claim": claim,
                "status": "PASS" if ready else "DEFECT",
                "reasons": reasons}
    if claim == "NOT_READY":
        return {"claim": claim,
                "status": "PASS" if not ready else "DEFECT",
                "reasons": [] if not ready else
                ["system meets ready conditions but claimed NOT_READY"]}
    return {"claim": claim, "status": "DEFECT",
            "reasons": [f"unknown readiness claim {claim!r}"]}


def _nonfinite_paths(obj, path="$"):
    out = []
    if isinstance(obj, float) and not math.isfinite(obj):
        out.append(path)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            out += _nonfinite_paths(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            out += _nonfinite_paths(v, f"{path}[{i}]")
    return out


def validate_results(results):
    """Machine check: inflated classification, false SYSTEM_READY,
    blocker closed without evidence, count mismatch, NaN smuggling."""
    defects = []
    caps = results.get("capabilities") or []
    ids = [c.get("id") for c in caps]
    if ids != [f"C{i:02d}" for i in range(1, 13)]:
        defects.append(f"capability ids {ids} != C01..C12")
    counts = {k: 0 for k in CLASSIFICATIONS}
    for c in caps:
        cls = c.get("classification")
        if cls not in CLASSIFICATIONS:
            defects.append(f"{c.get('id')}: classification {cls!r} "
                           "not in VERIFIED/PARTIAL/BLOCKED")
            continue
        counts[cls] += 1
        checks = c.get("checks") or []
        if cls == "VERIFIED":
            if not checks or not all(ch.get("passed") for ch in checks):
                defects.append(f"{c['id']}: VERIFIED with missing/"
                               "failed executed checks")
            if not c.get("scope_complete"):
                defects.append(f"{c['id']}: VERIFIED but scope not "
                               "complete (inflated classification)")
            if c.get("status_after_015") != "verified":
                defects.append(f"{c['id']}: VERIFIED upgraded past "
                               "015 grade without scope evidence")
    declared = results.get("classification_counts") or {}
    if declared != counts:
        defects.append(f"classification_counts {declared} != actual "
                       f"{counts}")
    if results.get("system_ready"):
        reasons = _ready_conditions(results)
        if reasons:
            defects.append("false SYSTEM_READY: " + "; ".join(reasons))
    if results.get("production_approved") and \
            not results.get("system_ready"):
        defects.append("production_approved without system_ready")
    blockers = results.get("blockers") or {}
    open_n = blockers.get("open_parents")
    retired = blockers.get("retired_parents")
    if _fin(open_n) and _fin(retired) and open_n + retired != 12:
        defects.append(f"blocker counts open {open_n} + retired "
                       f"{retired} != 12 parents")
    closures = blockers.get("closures") or []
    for cl in closures:
        if not cl.get("evidence_refs"):
            defects.append(f"blocker {cl.get('blocker')} closed "
                           "without evidence refs")
    if _fin(retired) and retired > 0 and len(closures) < retired:
        defects.append(f"{retired} retired blockers but only "
                       f"{len(closures)} closure records with "
                       "evidence: closed without evidence")
    for p in _nonfinite_paths(results):
        defects.append(f"non-finite number at {p} (NaN/Infinity "
                       "smuggled into results)")
    return defects


# ------------------------------------------------------------ harness run
def _negative_controls(results):
    eng = blocker015.BlockerEngine()
    empty = eng.attempt_closure("P01", {})
    nan_ev = _good_evidence(eng, "P08")
    nan_ev["criteria"][sorted(nan_ev["criteria"])[0]]["value"] = \
        float("nan")
    nan_verdict = eng.attempt_closure("P08", nan_ev)
    ctl = RecoveryController(
        {"metric": "d_error_uv", "threshold": 500.0, "direction": "le"},
        strategies=[{"name": "a", "params": {}, "cost_sims": 4}])
    nan_rep = ctl.run({"status": "FAIL", "metric_value": float("nan"),
                       "defects": ["nan"]},
                      lambda s: {"status": "OK", "metric_value": 1.0})
    fabricated = copy.deepcopy(results)
    fabricated["blockers"] = {
        "open_parents": 11, "retired_parents": 1,
        "production_approved": False,
        "closures": [{"blocker": "P01", "evidence_refs": []}]}
    nan_results = copy.deepcopy(results)
    nan_results["capabilities"][0]["evidence"]["injected"] = float("nan")
    ready_claim = audit_readiness_claim("SYSTEM_READY", results)
    return {
        "false_system_ready": {
            "caught": ready_claim["status"] == "DEFECT",
            "detail": "; ".join(ready_claim["reasons"])},
        "closed_blocker_without_evidence": {
            "caught": empty["status"] == "REFUSED"
            and any("without evidence" in d
                    for d in validate_results(fabricated)),
            "detail": f"empty-evidence closure {empty['status']} "
                      f"({len(empty['reasons'])} reasons); fabricated "
                      "closed register flagged by validate_results"},
        "nan_metric": {
            "caught": nan_rep["status"] == "ABSTAIN_NAN_OR_MISSING"
            and nan_rep["experiments_executed"] == 0,
            "detail": nan_rep["status"]},
        "nan_evidence_value": {
            "caught": nan_verdict["status"] == "REFUSED",
            "detail": f"NaN criterion value closure "
                      f"{nan_verdict['status']}"},
        "nan_in_results": {
            "caught": any("non-finite" in d
                          for d in validate_results(nan_results)),
            "detail": "injected NaN in capability evidence flagged"},
    }


def run_capability_harness(ngspice_binary=None, lut_path=None):
    """Execute all 12 capabilities; return the results dict.
    Missing tool/LUT -> that capability is BLOCKED (named), the rest
    still run. An executor exception is a failed check, never a pass
    and never a harness crash."""
    meta = {c["id"]: c for c in audit015.CAPABILITIES}
    capabilities = []
    for cid in [f"C{i:02d}" for i in range(1, 13)]:
        scope_complete, scope = SCOPE[cid]
        try:
            if cid == "C03":
                checks, evidence, missing = _c03(lut_path)
            elif cid == "C05":
                checks, evidence, missing = _c05(ngspice_binary)
            else:
                checks, evidence, missing = EXECUTORS[cid]()
        except Exception as exc:  # executor defect: recorded, not hidden
            checks = [_chk("executor_completed", "no exception",
                           f"{type(exc).__name__}: {exc}", False)]
            evidence, missing = {}, None
        capabilities.append({
            "id": cid,
            "capability": meta[cid]["capability"],
            "agents": meta[cid]["agents"],
            "status_after_015": meta[cid]["status_after_015"],
            "classification": classify(checks, scope_complete, missing),
            "scope_complete": scope_complete,
            "scope": scope,
            "limits": meta[cid]["remaining"],
            "resource_missing": missing,
            "checks": checks,
            "checks_passed": sum(1 for c in checks if c["passed"]),
            "checks_total": len(checks),
            "evidence": evidence})
    counts = {k: sum(1 for c in capabilities
                     if c["classification"] == k)
              for k in CLASSIFICATIONS}
    eng = blocker015.BlockerEngine()
    results = {
        "mission": "AEIC-ANALOG-AUTONOMY-016 AEIC system workstream",
        "baseline": "autonomy015 (agents12, blocker_engine, learning, "
                    "qualification, tests 35/35) + autonomy014/013",
        "production_approved": False,
        "system_ready": False,
        "capabilities": capabilities,
        "classification_counts": counts,
        "blockers": {**eng.counts(), "closures": []},
        "honest_limits": [
            "executed checks do not remove scope limits: no "
            "capability upgraded past its 015 grade",
            "screens remain screens (topology/layout/sizing); "
            "generic-deck ngspice is not GF180 PDK simulation",
            "learning qualified in-distribution on labelled "
            "synthetic benchmark only; CPA UNKNOWN",
            "12 parent blockers open / 0 retired; production not "
            "approved; reserved gates untouched"],
    }
    results["system_ready"] = not _ready_conditions(results)
    results["negative_controls"] = _negative_controls(results)
    results["validate_defects"] = validate_results(results)
    return results
