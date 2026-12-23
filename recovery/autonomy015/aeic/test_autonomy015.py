#!/usr/bin/env python3
"""AUTONOMY-015 tests: capability audit, agents12, topology/layout/
recovery/qualification/orchestration strengthening, blocker-closure
engine (negative controls: cannot close without evidence), persistent
learning with held-out evaluation. Run: python3 -m unittest
test_autonomy015"""
import copy
import json
import os
import tempfile
import unittest

import capability_audit
import learning
import qualification
from agents12 import AGENTS12, registry
from blocker_engine import BlockerEngine
from layout_feasibility import LayoutFeasibilityAgent, check_geometry, \
    pack_shelves
from orchestration_planner import plan_from_blockers, plan_tasks, \
    replan_after_failure
from recovery_planner import plan_recovery, validate_plan
from topology import TopologyAgent

SHA = "a" * 64


def good_evidence(eng, bid, spent=1):
    """Evidence satisfying every criterion of bid (test fixture)."""
    b = eng.blockers[bid]
    crit = {}
    for c in b["criteria"]:
        v = True if c["op"] == "is_true" else \
            False if c["op"] == "is_false" else c["threshold"]
        crit[c["id"]] = {"value": v, "tier": c["min_tier"], "refs": [
            {"ref": f"{bid}-{c['id']}-a", "producer": "ngspice",
             "sha256": SHA},
            {"ref": f"{bid}-{c['id']}-b",
             "producer": "independent_audit", "sha256": SHA}]}
    ev = {"criteria": crit, "spent_sims": spent}
    if b["owner_gate"]:
        ev["owner_approval"] = {"approver": "owner",
                                "ref": "owner-decision-record"}
    return ev


class TestCapabilityAudit(unittest.TestCase):
    def test_matrix_valid_12x10(self):
        self.assertEqual(capability_audit.validate(), [])
        s = capability_audit.summary()
        self.assertEqual(s["n_capabilities"], 12)
        self.assertEqual(s["n_agents_mapped"], 10)
        self.assertFalse(s["production_approved"])

    def test_status_vocabulary_and_no_silent_upgrade(self):
        for c in capability_audit.CAPABILITIES:
            self.assertIn(c["status_before"], capability_audit.STATUSES)
            self.assertIn(c["status_after_015"],
                          capability_audit.STATUSES)
        bad = copy.deepcopy(capability_audit.CAPABILITIES)
        bad[11]["status_after_015"] = "verified"   # C12 was missing
        self.assertTrue(capability_audit.validate(bad))

    def test_unknown_agent_caught(self):
        bad = copy.deepcopy(capability_audit.CAPABILITIES)
        bad[0]["agents"] = ["99_nope"]
        self.assertTrue(any("unknown agent" in d
                            for d in capability_audit.validate(bad)))

    def test_agents12_registry(self):
        r = registry()
        self.assertEqual(r["n_agents"], 12)
        self.assertEqual(len({c.name for c in AGENTS12}), 12)
        self.assertEqual(r["new_in_015"],
                         ["11_topology_screen", "12_layout_feasibility"])


class TestTopology(unittest.TestCase):
    BASE = {"supply_v": 3.3, "required_swing_v": 2.0, "topologies": [
        {"name": "folded", "stack_vdsat_v": [0.2, 0.2, 0.2],
         "vout_min_v": 0.4, "vout_max_v": 2.9,
         "branch_currents_a": [100e-6, 100e-6], "area_um2": 4474,
         "basis": "real_mos"},
        {"name": "overstack", "stack_vdsat_v": [0.9] * 4,
         "vout_min_v": 0.4, "vout_max_v": 2.9,
         "branch_currents_a": [80e-6], "area_um2": 3000,
         "basis": "real_mos"}]}

    def test_survivor_ranked_hardfail_excluded(self):
        r = TopologyAgent().run(copy.deepcopy(self.BASE))
        self.assertEqual(r.status, "OK")
        self.assertEqual(r.outputs["ranking"]["ranking_best_first"],
                         ["folded"])
        self.assertEqual(r.quantities["n_survivors"], 1)

    def test_ideal_and_unknown_rating_excluded(self):
        inp = copy.deepcopy(self.BASE)
        inp["topologies"].append(
            {"name": "ideal", "stack_vdsat_v": [0.1],
             "vout_min_v": 0.1, "vout_max_v": 3.2,
             "branch_currents_a": [10e-6], "area_um2": 100,
             "basis": "ideal_elements"})
        inp["topologies"].append(
            {"name": "excursion", "stack_vdsat_v": [0.2],
             "vout_min_v": 0.4, "vout_max_v": 2.9,
             "branch_currents_a": [10e-6], "area_um2": 100,
             "excursion_v": 3.49, "rating_v": None,
             "basis": "real_mos"})
        r = TopologyAgent().run(inp)
        self.assertEqual(r.outputs["ranking"]["ranking_best_first"],
                         ["folded"])

    def test_abstain_without_inputs(self):
        self.assertEqual(TopologyAgent().run({}).status, "ABSTAIN")


class TestLayoutFeasibility(unittest.TestCase):
    def test_pack_fits_and_geometry_clean(self):
        r = LayoutFeasibilityAgent().run({
            "keepout_w_um": 1000, "keepout_h_um": 500,
            "guard_frac": 0.05,
            "cells": [{"name": "a", "w_um": 400, "h_um": 200,
                       "proven": True},
                      {"name": "b", "w_um": 400, "h_um": 200,
                       "proven": True}]})
        self.assertEqual(r.status, "OK")
        self.assertEqual(check_geometry(r.outputs["placements"],
                                        1000, 500), [])

    def test_overflow_fails(self):
        r = LayoutFeasibilityAgent().run({
            "keepout_w_um": 1650, "keepout_h_um": 200,
            "guard_frac": 0.10,
            "cells": [{"name": "big", "w_um": 1600, "h_um": 190,
                       "proven": True},
                      {"name": "big2", "w_um": 1600, "h_um": 190,
                       "proven": True}]})
        self.assertEqual(r.status, "FAIL")
        self.assertTrue(r.outputs["overflow"])

    def test_missing_dimensions_abstain(self):
        r = LayoutFeasibilityAgent().run({
            "keepout_w_um": 100, "keepout_h_um": 100,
            "cells": [{"name": "x", "area_um2": 5000}]})
        self.assertEqual(r.status, "ABSTAIN")

    def test_overlap_checker_catches(self):
        bad = [{"name": "a", "x": 0, "y": 0, "w": 10, "h": 10},
               {"name": "b", "x": 5, "y": 5, "w": 10, "h": 10}]
        self.assertTrue(check_geometry(bad, 100, 100))
        p = pack_shelves([{"name": "a", "w_um": 10, "h_um": 10}],
                         100, 100)
        self.assertEqual(p["overflow"], [])


class TestRecoveryPlanner(unittest.TestCase):
    def test_convergence_plan_bounded_distinct(self):
        p = plan_recovery("FAIL", defects=["timestep too small"],
                          budget_sims=24)
        self.assertTrue(p["retry_allowed"])
        self.assertTrue(p["steps"])
        self.assertEqual(validate_plan(p), [])
        self.assertLessEqual(p["budget_sims"], 24)

    def test_identical_attempt_not_replanned(self):
        first = plan_recovery("FAIL", defects=["timestep too small"])
        strat = first["steps"][0]["strategy_change"]
        p = plan_recovery("FAIL", defects=["timestep too small"],
                          attempts=[strat])
        self.assertNotIn(strat,
                         [s["strategy_change"] for s in p["steps"]])
        self.assertEqual(validate_plan(p, attempts=[strat]), [])

    def test_reserved_escalates_no_steps(self):
        p = plan_recovery("FAIL", defects=["timestep too small"],
                          context="POR42 execution")
        self.assertEqual(p["action"], "escalate_owner_gate")
        self.assertEqual(p["steps"], [])

    def test_missing_input_abstains(self):
        p = plan_recovery("ABSTAIN", missing=["Avt"])
        self.assertFalse(p["retry_allowed"])


class TestQualification(unittest.TestCase):
    def test_controls(self):
        c = qualification.run_controls()
        self.assertEqual(c["status"], "PASS")
        self.assertEqual(c["defect_caught"], c["defect_total"])
        self.assertEqual(c["clean_passed"], c["clean_total"])

    def test_tier_overclaim_defect(self):
        r = qualification.audit_claim({
            "claim": "X", "kind": "scoped",
            "evidence": {"scope": "screen_only"},
            "claim_tier": "T3_sim_qualified",
            "evidence_tiers": ["T2_sim_nominal"]})
        self.assertEqual(r["status"], "DEFECT")

    def test_missing_tier_evidence_abstain(self):
        r = qualification.audit_claim({
            "claim": "X", "kind": "scoped",
            "evidence": {"scope": "screen_only"},
            "claim_tier": "T3_sim_qualified", "evidence_tiers": []})
        self.assertEqual(r["status"], "ABSTAIN")


class TestBlockerEngine(unittest.TestCase):
    def setUp(self):
        self.eng = BlockerEngine()

    def test_initial_state_12_open_0_retired(self):
        self.assertEqual(self.eng.counts(),
                         {"open_parents": 12, "retired_parents": 0,
                          "production_approved": False})
        self.assertEqual(self.eng.validate(), [])
        self.assertEqual(sorted(self.eng.blockers),
                         [f"P{i:02d}" for i in range(1, 13)])

    def test_cannot_close_without_evidence(self):
        for bid in self.eng.blockers:
            v = self.eng.attempt_closure(bid, {})
            self.assertEqual(v["status"], "REFUSED", bid)
            self.assertTrue(v["reasons"], bid)
        self.assertEqual(self.eng.counts()["retired_parents"], 0)

    def test_cannot_close_wrong_tier_or_value(self):
        ev = good_evidence(self.eng, "P10")
        ev["criteria"]["frozen"]["tier"] = "T9_nope"
        self.assertEqual(self.eng.attempt_closure("P10", ev)["status"],
                         "REFUSED")
        ev = good_evidence(self.eng, "P08")
        ev["criteria"]["fw_reserve"]["value"] = 0.05   # below 10% gate
        v = self.eng.attempt_closure("P08", ev)
        self.assertEqual(v["status"], "REFUSED")
        self.assertTrue(any("fw_reserve" in r for r in v["reasons"]))

    def test_single_witness_refused_where_two_required(self):
        ev = good_evidence(self.eng, "P08")
        ev["criteria"]["fw_reserve"]["refs"] = [
            {"ref": "only", "producer": "ngspice", "sha256": SHA}]
        v = self.eng.attempt_closure("P08", ev)
        self.assertEqual(v["status"], "REFUSED")
        self.assertTrue(any("producer" in r for r in v["reasons"]))

    def test_owner_gate_and_dependency_enforced(self):
        ev = good_evidence(self.eng, "P10")
        del ev["owner_approval"]
        self.assertEqual(self.eng.attempt_closure("P10", ev)["status"],
                         "REFUSED")
        # P04 needs P03+P10 closed first, even with perfect evidence
        v = self.eng.attempt_closure("P04",
                                     good_evidence(self.eng, "P04"))
        self.assertEqual(v["status"], "REFUSED")
        self.assertTrue(any("dependency" in r for r in v["reasons"]))

    def test_budget_enforced(self):
        ev = good_evidence(self.eng, "P08", spent=10_000)
        v = self.eng.attempt_closure("P08", ev)
        self.assertEqual(v["status"], "REFUSED")
        self.assertTrue(any("budget" in r for r in v["reasons"]))

    def test_close_then_reopen_cascades(self):
        eng = self.eng
        self.assertEqual(eng.attempt_closure(
            "P10", good_evidence(eng, "P10"))["status"], "CLOSED")
        self.assertEqual(eng.attempt_closure(
            "P03", good_evidence(eng, "P03"))["status"], "CLOSED")
        self.assertEqual(eng.attempt_closure(
            "P04", good_evidence(eng, "P04"))["status"], "CLOSED")
        self.assertEqual(eng.counts()["retired_parents"], 3)
        # double-close refused
        self.assertEqual(eng.attempt_closure(
            "P04", good_evidence(eng, "P04"))["status"], "REFUSED")
        # reopen without evidence refused; with evidence cascades
        self.assertEqual(eng.reopen("P10", "bad")["status"], "REFUSED")
        v = eng.reopen("P10", "sensor scaling changed",
                       refs=[{"ref": "owner-note"}])
        self.assertEqual(v["status"], "REOPENED")
        self.assertEqual(sorted(v["cascade"]), ["P03", "P04", "P10"])
        self.assertEqual(eng.counts()["retired_parents"], 0)
        ok, _ = eng.verify_audit()
        self.assertTrue(ok)

    def test_persistence_roundtrip_and_tamper_refused(self):
        eng = self.eng
        eng.attempt_closure("P10", good_evidence(eng, "P10"))
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "reg.json")
            eng.save(path)
            loaded = BlockerEngine.load(path)
            self.assertEqual(loaded.counts()["retired_parents"], 1)
            with open(path) as f:
                body = json.load(f)
            body["blockers"][0]["status"] = "CLOSED"   # smuggled closure
            with open(path, "w") as f:
                json.dump(body, f)
            with self.assertRaises(ValueError):
                BlockerEngine.load(path)

    def test_ready_set(self):
        ready = self.eng.ready()
        self.assertIn("P02", ready)       # no deps
        self.assertNotIn("P01", ready)    # waits on P02
        self.assertNotIn("P12", ready)


class TestLearning(unittest.TestCase):
    def test_held_out_beats_blind_baseline(self):
        r = learning.held_out_evaluation()
        self.assertEqual(r["verdict"], "PASS_IN_DISTRIBUTION")
        self.assertEqual(r["ranker_top1_accuracy"], 1.0)
        self.assertLess(r["blind_baseline_top1_accuracy"], 1.0)
        self.assertLess(r["ranker_mean_regret"],
                        r["blind_mean_regret"])
        self.assertEqual(r["ood_status"], "ABSTAIN")

    def test_ood_and_low_n_abstain(self):
        store = learning.ExperimentStore()
        ranker = learning.StrategyRanker(store)
        self.assertEqual(ranker.rank("nope:x")["status"], "ABSTAIN")
        store.record("ctx:a", "s1", 0.9)
        self.assertEqual(ranker.rank("ctx:a")["status"], "ABSTAIN")

    def test_historical_seeds_rank_core_over_naive(self):
        store = learning.ExperimentStore()
        for s in learning.HISTORICAL_SEEDS:
            store.record(s["context"], s["strategy"], s["reward"],
                         s["cost_sims"], s["source"])
        # pad context to min_obs with the same recorded outcomes
        for s in learning.HISTORICAL_SEEDS[:3]:
            store.record(s["context"], s["strategy"], s["reward"],
                         s["cost_sims"], s["source"])
        r = learning.StrategyRanker(store).rank(
            "mismatch_sigma:chopper")
        self.assertEqual(r["ranking"][0]["strategy"], "core_wl_x2")

    def test_persistence_and_tamper(self):
        store = learning.ExperimentStore()
        store.record("ctx:a", "s1", 0.5, 4, "test")
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "exp.json")
            store.save(path)
            self.assertEqual(len(learning.ExperimentStore
                                 .load(path).records), 1)
            with open(path) as f:
                body = json.load(f)
            body["records"][0]["reward"] = 1.0
            with open(path, "w") as f:
                json.dump(body, f)
            with self.assertRaises(ValueError):
                learning.ExperimentStore.load(path)

    def test_reward_validation(self):
        store = learning.ExperimentStore()
        with self.assertRaises(ValueError):
            store.record("c", "s", float("nan"))
        with self.assertRaises(ValueError):
            store.record("c", "s", 1.5)


class TestOrchestrationPlanner(unittest.TestCase):
    def test_plan_from_blockers(self):
        p = plan_from_blockers(BlockerEngine())
        self.assertEqual(p["status"], "OK")
        blocked = {b["id"] for b in p["blocked_owner"]}
        self.assertTrue({"P02", "P06", "P07", "P09", "P10", "P11"}
                        <= blocked)
        self.assertNotIn("P10", p["scheduled"])
        # dependency order respected
        pos = {t: i for i, t in enumerate(p["order"])}
        self.assertLess(pos["P10"], pos["P03"])
        self.assertLess(pos["P03"], pos["P04"])
        self.assertTrue(p["critical_path"])

    def test_cycle_and_unknown_dep_defects(self):
        p = plan_tasks([{"id": "a", "depends_on": ["b"]},
                        {"id": "b", "depends_on": ["a"]}])
        self.assertEqual(p["status"], "DEFECT")
        p = plan_tasks([{"id": "a", "depends_on": ["ghost"]}])
        self.assertEqual(p["status"], "DEFECT")

    def test_budget_and_replan(self):
        p = plan_tasks([{"id": "a", "depends_on": [],
                         "budget_sims": 100}], total_budget_sims=10)
        self.assertEqual(p["status"], "FAIL")
        r = replan_after_failure("a", "FAIL",
                                 defects=["timestep too small"])
        self.assertEqual(r["next_state"],
                         "RETRY_WITH_STRATEGY_CHANGE")


if __name__ == "__main__":
    unittest.main()
