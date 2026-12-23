#!/usr/bin/env python3
"""AUTONOMY-015 evidence run -> evidence/results.json +
evidence/blocker_register015.json + evidence/capability_matrix.json.
Deterministic, no sims: screens/engines only. Blockers stay 12 open /
0 retired; negative controls are exercised and must be REFUSED."""
import json
import os

import capability_audit
import learning
import qualification
from agents12 import registry
from blocker_engine import BlockerEngine
from layout_feasibility import LayoutFeasibilityAgent
from orchestration_planner import plan_from_blockers, \
    replan_after_failure
from recovery_planner import plan_recovery, validate_plan
from topology import TopologyAgent

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    eng = BlockerEngine()
    # negative controls: every one must be REFUSED, counts unchanged
    neg = {
        "empty_evidence_P01": eng.attempt_closure("P01", {}),
        "no_evidence_P10_owner": eng.attempt_closure("P10", {}),
        "estimate_tier_P04": eng.attempt_closure("P04", {"criteria": {
            "sndr20": {"value": 86.2, "tier": "T0_analytic",
                       "refs": [{"ref": "estimate",
                                 "producer": "analytic"}]},
            "vin": {"value": 20, "tier": "T0_analytic",
                    "refs": [{"ref": "estimate",
                              "producer": "analytic"}]}}}),
        "dep_open_P12": eng.attempt_closure("P12", {"criteria": {}}),
    }
    topo = TopologyAgent().run({
        "supply_v": 3.3, "required_swing_v": 2.0,
        "topologies": [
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
    layout = LayoutFeasibilityAgent().run({
        "keepout_w_um": 1650, "keepout_h_um": 200, "guard_frac": 0.10,
        "cells": [{"name": "ota", "w_um": 400, "h_um": 150,
                   "proven": True},
                  {"name": "pga", "w_um": 500, "h_um": 160,
                   "proven": False},
                  {"name": "adc_caps", "w_um": 600, "h_um": 170,
                   "proven": True}]})
    rec = plan_recovery("FAIL", defects=["timestep too small at pb_fold"],
                        attempts=[], budget_sims=24)
    results = {
        "mission": "AEIC-ANALOG-AUTONOMY-015 child A",
        "baseline": {"smart": "5acd17f", "aeic": "9b44be7"},
        "production_approved": False,
        "sprint": "Sprint12 active, MVP unchanged",
        "registry": registry(),
        "capability_summary": capability_audit.summary(),
        "blockers": {"counts": eng.counts(), "ready": eng.ready(),
                     "validate_defects": eng.validate(),
                     "audit": eng.verify_audit()[1]},
        "blocker_negative_controls": {
            k: {"status": v["status"], "n_reasons": len(v["reasons"])}
            for k, v in neg.items()},
        "topology_screen": {"status": topo.status,
                            "quantities": topo.quantities,
                            "ranking": topo.outputs.get("ranking")},
        "layout_screen": {"status": layout.status,
                          "defects": layout.defects,
                          "quantities": {k: v for k, v in
                                         layout.quantities.items()
                                         if k != "ledger"}},
        "recovery_plan": rec,
        "recovery_plan_defects": validate_plan(rec),
        "orchestration_from_blockers": plan_from_blockers(eng),
        "replan_example": replan_after_failure(
            "P01", "FAIL", defects=["timestep too small"],
            budget_sims=24),
        "qualification_controls": qualification.run_controls(),
        "learning_held_out": learning.held_out_evaluation(),
        "honest_limits": [
            "screens/engines only; no new transistor evidence, "
            "blockers remain 12 open / 0 retired",
            "topology/layout screens are not simulation/layout/DRC",
            "learning qualified in-distribution on labelled synthetic "
            "benchmark only; OOD abstains; CPA UNKNOWN",
            "production not approved; reserved gates untouched",
        ],
    }
    ev = os.path.join(HERE, "evidence")
    os.makedirs(ev, exist_ok=True)
    with open(os.path.join(ev, "results.json"), "w") as f:
        json.dump(results, f, indent=1, sort_keys=True)
    eng.save(os.path.join(ev, "blocker_register015.json"))
    with open(os.path.join(ev, "capability_matrix.json"), "w") as f:
        json.dump({"summary": capability_audit.summary(),
                   "capabilities": capability_audit.CAPABILITIES},
                  f, indent=1, sort_keys=True)
    print(json.dumps({"blockers": results["blockers"],
                      "neg_controls": results[
                          "blocker_negative_controls"],
                      "capability": results["capability_summary"],
                      "learning_verdict": results["learning_held_out"]
                      ["verdict"],
                      "qual_controls": results[
                          "qualification_controls"]}, indent=1))
    return results


if __name__ == "__main__":
    main()
