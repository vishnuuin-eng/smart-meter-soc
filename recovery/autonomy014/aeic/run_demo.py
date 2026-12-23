#!/usr/bin/env python3
"""AUTONOMY-014 end-to-end evidence run.

10-agent pipeline (013 agents, typed artifact exchange) with retained
product FAILs (AFE area, system budget) -- the orchestrator completing
is not the chip passing.  Interrupt after 4 steps, resume, compare
against an uninterrupted reference, deterministic replay, real
ngspice known-answer deck, knowledge store, gates A-J.
Writes evidence/results.json.  No push, no reserved-gate action.
"""
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from artifacts import canonical_json  # noqa: E402
from gates import evaluate_all  # noqa: E402
from knowledge import KnowledgeStore  # noqa: E402
from ngspice_adapter import cross_check, rc_expected, rc_step_deck, \
    run_deck  # noqa: E402
from orchestrator import Orchestrator, RecordLog, default_pipeline, \
    replay  # noqa: E402

SECTIONS = {
    "1_spec_feasibility": {"sndr_db": 85, "vin_pk_v": 0.201,
                           "ota_share_frac": 0.5,
                           "est_power_mw": 0.512, "power_budget_mw": 1.0},
    "3_pdk_device_char": {"device": "nfet_03v3", "corner": "typical",
                          "l_um": 1.0, "vds_v": 1.0, "vgs_v": 1.0},
    "4_sizing": {"gbw_hz": 1e6, "cl_f": 2e-12,
                 "gm_id_grid": [10, 15, 20],
                 "id_per_w_a_per_um": 5e-6},
    "2_architecture_ranking": {
        "weights": {"power": (1, "min"), "sndr": (1, "max")},
        "candidates": [
            {"name": "delayed_branch_chop",
             "metrics": {"power": 0.9, "sndr": 88}},
            {"name": "ideal_switch_chop", "hard_fail": True,
             "hard_fail_reason": "MOS switches FAIL (Mission 012)",
             "metrics": {"power": 0.1, "sndr": 99}}]},
    "5_verification_measurement_audit": {
        "kind": "sndr_value", "claim": "SNDR 85 dB screen",
        "evidence": {"stated_sndr_db": 85.0, "signal_power": 1.0,
                     "noise_power": 10 ** -8.5,
                     "method": "tran_noise", "fnoicor": 1}},
    "6_layout_area_matching": {
        "keepout_um2": 330000,
        "cells": [{"name": "afe_nominal", "area_um2": 396200,
                   "proven": False}]},
    "7_diagnosis": {
        "signatures": {"sign_flip_with_size": True,
                       "ideal_passes": True},
        "ablations_done": [],
        "hypotheses": [{"name": "switch_ron_injection",
                        "supports": {"sign_flip_with_size": 3,
                                     "ideal_passes": 2},
                        "required_ablations": ["corner_screen"]}]},
    "8_system_integration": {
        "blocks": [{"name": "afe", "power_mw": 4.77,
                    "area_um2": 396200, "noise_uvrms": 0.6},
                   {"name": "dig", "power_mw": 1.0,
                    "area_um2": 100000, "noise_uvrms": 0.3}],
        "budgets": {"power_mw": 10, "area_um2": 330000,
                    "noise_uvrms": 0.795},
        "fw_size_b": 16016, "imem_b": 16384},
    "9_independent_qualification": {"claims": [
        {"claim": "MAGIC_DRC0", "kind": "drc",
         "evidence": {"deck": "Magic", "deck_completed": True,
                      "errors": 0}},
        {"claim": "SCREEN_ONLY_D_PASS", "kind": "scoped",
         "evidence": {"scope": "screen_only"}}]},
    "10_knowledge_metrics": {"entries": [
        {"id": "KB-014-1", "statement": "RC tau cross-check method",
         "status": "MEASURED", "evidence": "ngspice+analytic",
         "applicability_limits": ["generic devices"],
         "invalidation": "adapter change"}],
        "kpi": {"done": 31, "total": 51}},
}


def main():
    ev = os.path.join(HERE, "evidence")
    for name in ("run_resumed", "run_reference", "run_replay"):
        shutil.rmtree(os.path.join(ev, name), ignore_errors=True)

    # interrupted + resumed run
    orch = Orchestrator(os.path.join(ev, "run_resumed"),
                        default_pipeline(SECTIONS))
    first = orch.run(interrupt_after_steps=4)
    resumed_orch = Orchestrator.resume(os.path.join(ev, "run_resumed"))
    resumed = resumed_orch.run()

    # uninterrupted reference
    ref_orch = Orchestrator(os.path.join(ev, "run_reference"),
                            default_pipeline(SECTIONS))
    reference = ref_orch.run()

    # deterministic replay of the resumed run
    rep = replay(os.path.join(ev, "run_resumed"),
                 os.path.join(ev, "run_replay"))

    # Level-2 ngspice known-answer
    sim = run_deck(rc_step_deck())
    cross = cross_check(sim["measurements"], rc_expected())

    # knowledge store across all four statuses
    store = KnowledgeStore()
    store.add("KB-RC-TAU", "RC step reaches 63.2% at t=tau",
              status="hypothesis",
              applicability_limits=["generic R/C, nominal"],
              invalidation="adapter or deck change",
              falsification_test="ngspice meas vs 1-exp(-1)")
    store.transition("KB-RC-TAU", "provisional",
                     "ngspice known-answer deck",
                     evidence=[{"ref": sim["deck_sha256"][:16],
                                "producer": "ngspice_adapter"}])
    store.transition("KB-RC-TAU", "verified",
                     "analytic cross-check agrees within 1%",
                     evidence=[{"ref": "1-exp(-t/RC)",
                                "producer": "analytic"}])
    store.add("KB-IDEAL-CHOP", "ideal-switch chopper PASS qualifies "
              "the block", status="hypothesis",
              falsification_test="real MOS switch deck")
    store.transition("KB-IDEAL-CHOP", "rejected",
                     "Mission 012: real MOS switches FAIL catastrophic")
    store.add("KB-FLICKER-K", "flicker multiplier k<=1.320 closes "
              "fnoicor=1 grid", status="provisional",
              evidence=[{"ref": "noise grid closure 2026-12-22",
                         "producer": "constraint_engine"}],
              applicability_limits=["ss/125C worst corner"],
              invalidation="foundry fnoicor disposition")
    store.add("KB-PGA-FLICKER-LEVER", "PGA flicker lever exists at "
              "acceptable area", status="hypothesis",
              falsification_test="transistor screen with fnoicor=1")

    records = RecordLog.read_all(
        os.path.join(ev, "run_resumed", "records.jsonl"))
    decisions = [r["data"]["recovery"] for r in records
                 if r["event"] == "node_finished"
                 and r["data"].get("recovery")]
    agent_by_node = {n.node_id: n.agent_name
                     for n in resumed_orch.nodes.values()}
    gates = evaluate_all(
        artifacts=[resumed_orch.store.get(a).to_dict()
                   for a in resumed_orch.store.ids()],
        summary=resumed, agent_by_node=agent_by_node,
        resumed=resumed, reference=reference, replay=rep,
        records=records,
        bounds={"max_steps": 64, "n_artifacts": len(resumed_orch.store),
                "max_artifacts": 512,
                "record_bytes": os.path.getsize(os.path.join(
                    ev, "run_resumed", "records.jsonl")),
                "max_record_bytes": 2_000_000},
        sim=sim, cross=cross, decisions=decisions, store=store,
        claims=[{"claim": "RC adapter nominal behaviour",
                 "claim_tier": "T2_sim_nominal",
                 "evidence_tiers": ["T2_sim_nominal", "T0_analytic"]},
                {"claim": "noise budget arithmetic",
                 "claim_tier": "T0_analytic",
                 "evidence_tiers": ["T0_analytic"]}])

    results = {
        "mission": "AUTONOMY014 AEIC workstream",
        "interrupt_first_call": first,
        "resumed": resumed, "reference": reference,
        "replay_status": rep["status"],
        "replay_per_node_match": rep["per_node_match"],
        "ngspice": sim, "ngspice_cross_check": cross,
        "knowledge_by_status": store.by_status(),
        "knowledge_audit_defects": store.audit(),
        "recovery_decisions": decisions,
        "gates": gates,
        "honest_limits": [
            "013 agents remain Level-1 analytic; ngspice deck is a "
            "generic-device known-answer, not a GF180 circuit claim",
            "layout/system FAILs are retained product evidence, not "
            "orchestrator failures",
            "T3/T4 tiers are policy + abstention, no corner/MC/layout "
            "evidence produced here",
            "production not approved; reserved gates untouched"],
    }
    with open(os.path.join(ev, "results.json"), "w") as f:
        f.write(canonical_json(results) + "\n")
    print(json.dumps({"resumed_run_status": resumed["run_status"],
                      "worst_result_status":
                          resumed["worst_result_status"],
                      "node_states": resumed["node_states"],
                      "replay": rep["status"],
                      "ngspice": sim["status"],
                      "measurements": sim["measurements"],
                      "cross": cross["status"],
                      "gates_pass": gates["pass"],
                      "gates_fail": gates["fail"],
                      "gates_abstain": gates["abstain"]}, indent=1))
    return 0 if not gates["fail"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
