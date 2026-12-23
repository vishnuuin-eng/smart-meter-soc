#!/usr/bin/env python3
"""AUTONOMY-016 tests, failing-first: each group names the defect it
exists to catch.

- Recovery controller: identical retry executed anyway; stall /
  oscillation burned budget forever; NaN metric counted as pass;
  passing metric accepted without verification; resume repeating
  already-executed experiments; tampered checkpoint resumed;
  reserved gate routed around.
- Capability harness: a capability classified VERIFIED on assertion
  rather than executed checks; scope limits silently dropped;
  false SYSTEM_READY accepted; blocker closed without evidence;
  NaN smuggled into results; missing tool reported as PASS instead
  of BLOCKED.

Run: python3 -m unittest test_autonomy016 -v
     python3 -m pytest test_autonomy016.py -q
"""
import copy
import json
import math
import os
import tempfile
import unittest

from capability_harness import (audit_readiness_claim, classify,
                                run_capability_harness, validate_results)
from recovery_controller import (RecoveryController, detect_oscillation,
                                 detect_stall, fingerprint)

GOAL = {"metric": "d_error_uv", "threshold": 500.0, "direction": "le"}
INIT = {"status": "FAIL", "metric_value": 900.0,
        "defects": ["settling D error 900uV exceeds 500uV gate"]}


def strat(name, cost=4, **params):
    return {"name": name, "params": params, "cost_sims": cost}


class TestRecoveryControllerLoop(unittest.TestCase):
    def test_converging_loop_verified_pass_with_phases(self):
        values = {"scale_core": 700.0, "delay_chop": 320.0}
        calls = []

        def experiment(s):
            calls.append(s["name"])
            return {"status": "FAIL" if values[s["name"]] > 500 else "OK",
                    "metric_value": values[s["name"]], "cost_sims": 4}

        ctl = RecoveryController(
            GOAL, strategies=[strat("scale_core"), strat("delay_chop")],
            verifier=lambda obs: {"passed": obs["metric_value"] <= 500,
                                  "method": "independent_recompute"})
        rep = ctl.run(dict(INIT), experiment)
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(calls, ["scale_core", "delay_chop"])
        self.assertEqual(rep["experiments_executed"], 2)
        for cycle in rep["cycles"]:
            for phase in ("observe", "diagnose", "hypothesize",
                          "experiment", "verify"):
                self.assertIn(phase, cycle)
        self.assertTrue(rep["audit_chain_intact"])
        json.dumps(rep)  # JSON-clean, no NaN

    def test_passing_metric_without_verifier_is_unverified(self):
        ctl = RecoveryController(GOAL, strategies=[strat("fix")])
        rep = ctl.run(dict(INIT), lambda s: {"status": "OK",
                                             "metric_value": 100.0})
        self.assertEqual(rep["status"], "UNVERIFIED_PASS")
        self.assertNotEqual(rep["status"], "VERIFIED_PASS")

    def test_verifier_rejecting_passing_metric_never_succeeds(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat("a"), strat("b")],
            verifier=lambda obs: {"passed": False,
                                  "method": "independent_recompute",
                                  "detail": "estimator defect"})
        rep = ctl.run(dict(INIT), lambda s: {"status": "OK",
                                             "metric_value": 100.0})
        self.assertNotIn(rep["status"],
                         ("VERIFIED_PASS", "UNVERIFIED_PASS"))
        self.assertEqual(rep["status"], "DEFECT_VERIFICATION_FAILED")

    def test_initial_pass_still_needs_verification(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat("a")],
            verifier=lambda obs: {"passed": True, "method": "recompute"})
        rep = ctl.run({"status": "OK", "metric_value": 200.0},
                      lambda s: self.fail("experiment must not run"))
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(rep["experiments_executed"], 0)


class TestNoRepeatIdentical(unittest.TestCase):
    def test_duplicate_strategy_fingerprint_never_executed_twice(self):
        calls = []

        def experiment(s):
            calls.append(s["name"])
            return {"status": "FAIL", "metric_value": 800.0}

        dup = strat("same", width=2.0)
        ctl = RecoveryController(
            GOAL, strategies=[dup, dict(dup), strat("other", width=2.0)],
            stall_window=99)
        rep = ctl.run(dict(INIT), experiment)
        self.assertEqual(calls, ["same", "other"])
        refused = [c for c in rep["cycles"]
                   if c["experiment"].get("refused_identical")]
        self.assertEqual(len(refused), 1)

    def test_fingerprint_depends_on_params_not_key_order(self):
        a = fingerprint({"name": "s", "params": {"x": 1, "y": 2}})
        b = fingerprint({"name": "s", "params": {"y": 2, "x": 1}})
        c = fingerprint({"name": "s", "params": {"x": 1, "y": 3}})
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)


class TestStallOscillation(unittest.TestCase):
    def test_stall_detected_and_escalates(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat(f"s{i}") for i in range(6)],
            stall_window=3, stall_epsilon=5.0)
        seq = iter([895.0, 893.0, 892.0, 891.0, 890.0, 889.0])
        rep = ctl.run(dict(INIT),
                      lambda s: {"status": "FAIL",
                                 "metric_value": next(seq)})
        self.assertEqual(rep["status"], "ESCALATED_STALL")
        self.assertLess(rep["experiments_executed"], 6)

    def test_detect_stall_pure(self):
        self.assertTrue(detect_stall([900, 898, 897, 896], 500, "le",
                                     window=3, epsilon=5.0))
        self.assertFalse(detect_stall([900, 800, 700, 600], 500, "le",
                                      window=3, epsilon=5.0))
        self.assertFalse(detect_stall([900, 898], 500, "le",
                                      window=3, epsilon=5.0))

    def test_oscillation_detected_and_escalates(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat(f"s{i}") for i in range(8)],
            stall_window=99, stall_epsilon=0.0)
        seq = iter([700.0, 850.0, 690.0, 860.0, 680.0, 870.0])
        rep = ctl.run(dict(INIT),
                      lambda s: {"status": "FAIL",
                                 "metric_value": next(seq)})
        self.assertEqual(rep["status"], "ESCALATED_OSCILLATION")
        self.assertLess(rep["experiments_executed"], 8)

    def test_detect_oscillation_pure(self):
        self.assertTrue(detect_oscillation([700, 850, 690, 860, 680]))
        self.assertFalse(detect_oscillation([900, 800, 700, 600, 550]))
        self.assertFalse(detect_oscillation([700, 850, 690]))


class TestControllerGuards(unittest.TestCase):
    def test_nan_initial_metric_abstains_zero_experiments(self):
        ctl = RecoveryController(GOAL, strategies=[strat("a")])
        rep = ctl.run({"status": "FAIL", "metric_value": float("nan"),
                       "defects": ["nan measurement"]},
                      lambda s: self.fail("must not run"))
        self.assertEqual(rep["status"], "ABSTAIN_NAN_OR_MISSING")
        self.assertEqual(rep["experiments_executed"], 0)

    def test_nan_experiment_result_never_passes(self):
        ctl = RecoveryController(GOAL, strategies=[strat("a"),
                                                   strat("b")])
        rep = ctl.run(dict(INIT),
                      lambda s: {"status": "OK",
                                 "metric_value": float("nan")})
        self.assertEqual(rep["status"], "ABSTAIN_NAN_OR_MISSING")

    def test_missing_metric_abstains(self):
        ctl = RecoveryController(GOAL, strategies=[strat("a")])
        rep = ctl.run({"status": "FAIL", "defects": ["no measurement"]},
                      lambda s: self.fail("must not run"))
        self.assertEqual(rep["status"], "ABSTAIN_NAN_OR_MISSING")

    def test_reserved_gate_context_escalates_zero_experiments(self):
        ctl = RecoveryController(GOAL, strategies=[strat("a")],
                                 context="POR42 execution approval")
        rep = ctl.run(dict(INIT), lambda s: self.fail("must not run"))
        self.assertEqual(rep["status"], "ESCALATED_OWNER_GATE")
        self.assertEqual(rep["experiments_executed"], 0)

    def test_budget_bound_escalates(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat(f"s{i}", cost=10) for i in range(5)],
            max_sims=25, stall_window=99, stall_epsilon=0.0)
        seq = iter([850.0, 800.0, 750.0])
        rep = ctl.run(dict(INIT),
                      lambda s: {"status": "FAIL",
                                 "metric_value": next(seq),
                                 "cost_sims": 10})
        self.assertEqual(rep["status"], "ESCALATED_BUDGET")
        self.assertLessEqual(rep["sims_spent"], 25)

    def test_experiment_exception_quarantined_not_pass(self):
        def boom(s):
            raise RuntimeError("deck exploded")
        ctl = RecoveryController(GOAL, strategies=[strat("a")])
        rep = ctl.run(dict(INIT), boom)
        self.assertNotIn(rep["status"],
                         ("VERIFIED_PASS", "UNVERIFIED_PASS"))
        self.assertTrue(any("exception" in json.dumps(c).lower()
                            for c in rep["cycles"]))

    def test_auto_strategies_from_failure_class_menu(self):
        # No strategies supplied: derive distinct menu entries from the
        # 015 recovery planner for a convergence failure.
        ctl = RecoveryController(GOAL, max_experiments=3,
                                 stall_window=99, stall_epsilon=0.0)
        seen = []

        def experiment(s):
            seen.append(s["name"])
            return {"status": "FAIL", "metric_value": 900.0 - 50 * len(seen)}
        rep = ctl.run({"status": "FAIL", "metric_value": 900.0,
                       "defects": ["timestep too small at pb_fold"]},
                      experiment)
        self.assertEqual(len(seen), len(set(seen)))
        self.assertGreaterEqual(len(seen), 1)
        self.assertEqual(rep["failure_class"], "convergence")


class TestCheckpointResume(unittest.TestCase):
    def test_resume_continues_without_repeating(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            strategies = [strat("a"), strat("b"), strat("c")]
            values = {"a": 800.0, "b": 650.0, "c": 300.0}
            calls = []

            def experiment(s):
                calls.append(s["name"])
                return {"status": "FAIL" if values[s["name"]] > 500
                        else "OK", "metric_value": values[s["name"]]}

            ctl = RecoveryController(GOAL, strategies=strategies,
                                     max_experiments=1,
                                     checkpoint_path=path,
                                     verifier=lambda o: {"passed": True,
                                                         "method": "r"})
            rep1 = ctl.run(dict(INIT), experiment)
            self.assertEqual(rep1["experiments_executed"], 1)
            self.assertTrue(os.path.isfile(path))

            # verifier is a callable: not checkpointed, re-supplied
            ctl2 = RecoveryController.resume(
                path, verifier=lambda o: {"passed": True, "method": "r"})
            ctl2.max_experiments = 6
            rep2 = ctl2.run(None, experiment)
            self.assertEqual(rep2["status"], "VERIFIED_PASS")
            self.assertEqual(calls, ["a", "b", "c"])  # a not repeated
            self.assertEqual(rep2["experiments_executed"], 3)

    def test_tampered_checkpoint_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            ctl = RecoveryController(GOAL, strategies=[strat("a")],
                                     checkpoint_path=path)
            ctl.run(dict(INIT), lambda s: {"status": "FAIL",
                                           "metric_value": 800.0})
            with open(path) as f:
                body = json.load(f)
            body["sims_spent"] = 0  # erase spent budget
            with open(path, "w") as f:
                json.dump(body, f)
            with self.assertRaises(ValueError):
                RecoveryController.resume(path)


class TestClassifyRules(unittest.TestCase):
    def test_verified_requires_all_checks_and_full_scope(self):
        ok = [{"name": "x", "passed": True}]
        self.assertEqual(classify(ok, scope_complete=True), "VERIFIED")
        self.assertEqual(classify(ok, scope_complete=False), "PARTIAL")

    def test_failed_check_cannot_be_verified(self):
        bad = [{"name": "x", "passed": True},
               {"name": "y", "passed": False}]
        self.assertNotEqual(classify(bad, scope_complete=True),
                            "VERIFIED")

    def test_missing_resource_is_blocked_not_partial_or_pass(self):
        self.assertEqual(classify([], scope_complete=False,
                                  resource_missing="ngspice binary"),
                         "BLOCKED")

    def test_no_checks_executed_is_not_verified(self):
        self.assertNotEqual(classify([], scope_complete=True),
                            "VERIFIED")


class TestCapabilityHarness(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = run_capability_harness()

    def test_twelve_capabilities_each_executed(self):
        caps = self.results["capabilities"]
        self.assertEqual([c["id"] for c in caps],
                         [f"C{i:02d}" for i in range(1, 13)])
        for c in caps:
            self.assertGreaterEqual(len(c["checks"]), 3, c["id"])
            self.assertIn(c["classification"],
                          ("VERIFIED", "PARTIAL", "BLOCKED"))
            self.assertTrue(c["limits"], c["id"])

    def test_all_executed_checks_pass(self):
        failed = [(c["id"], ch["name"]) for c in
                  self.results["capabilities"] for ch in c["checks"]
                  if not ch["passed"]]
        self.assertEqual(failed, [])

    def test_classification_not_inflated_vs_015(self):
        # 015: 3 verified / 9 partial. 016 executes the checks but the
        # scope limits remain, so no silent upgrade is allowed.
        counts = self.results["classification_counts"]
        self.assertLessEqual(counts["VERIFIED"], 3)
        self.assertEqual(sum(counts.values()), 12)
        for c in self.results["capabilities"]:
            if c["classification"] == "VERIFIED":
                self.assertEqual(c["status_after_015"], "verified",
                                 c["id"])
                self.assertTrue(c["scope_complete"], c["id"])

    def test_system_not_ready_and_production_not_approved(self):
        self.assertFalse(self.results["system_ready"])
        self.assertFalse(self.results["production_approved"])
        self.assertEqual(self.results["blockers"]["open_parents"], 12)
        self.assertEqual(self.results["blockers"]["retired_parents"], 0)
        self.assertEqual(validate_results(self.results), [])

    def test_results_json_clean_no_nan(self):
        # allow_nan=False raises on any NaN/Infinity *value*; the
        # word NaN in prose details is fine and expected
        json.dumps(self.results, allow_nan=False)

    def test_negative_controls_all_caught(self):
        nc = self.results["negative_controls"]
        for name, entry in nc.items():
            self.assertTrue(entry["caught"], name)
        for required in ("false_system_ready",
                         "closed_blocker_without_evidence",
                         "nan_metric", "nan_evidence_value",
                         "nan_in_results"):
            self.assertIn(required, nc)


class TestBlockedClassification(unittest.TestCase):
    def test_missing_ngspice_blocks_c05_only(self):
        results = run_capability_harness(
            ngspice_binary="/nonexistent/ngspice")
        by_id = {c["id"]: c for c in results["capabilities"]}
        self.assertEqual(by_id["C05"]["classification"], "BLOCKED")
        self.assertTrue(by_id["C05"]["resource_missing"])
        self.assertEqual(by_id["C01"]["classification"], "VERIFIED")
        self.assertFalse(results["system_ready"])


class TestReadinessAndValidationNegativeControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = run_capability_harness()

    def test_false_system_ready_claim_is_defect(self):
        verdict = audit_readiness_claim("SYSTEM_READY", self.results)
        self.assertEqual(verdict["status"], "DEFECT")
        self.assertTrue(verdict["reasons"])

    def test_honest_not_ready_claim_passes_audit(self):
        verdict = audit_readiness_claim("NOT_READY", self.results)
        self.assertEqual(verdict["status"], "PASS")

    def test_validate_catches_flipped_system_ready(self):
        bad = copy.deepcopy(self.results)
        bad["system_ready"] = True
        self.assertTrue(validate_results(bad))

    def test_validate_catches_closed_blocker_without_evidence(self):
        bad = copy.deepcopy(self.results)
        bad["blockers"] = {"open_parents": 11, "retired_parents": 1,
                           "production_approved": False,
                           "closures": [{"blocker": "P01",
                                         "evidence_refs": []}]}
        defects = validate_results(bad)
        self.assertTrue(any("without evidence" in d for d in defects))

    def test_validate_catches_nan_and_count_mismatch(self):
        bad = copy.deepcopy(self.results)
        bad["capabilities"][0]["evidence"]["x"] = float("nan")
        self.assertTrue(any("non-finite" in d
                            for d in validate_results(bad)))
        bad2 = copy.deepcopy(self.results)
        bad2["classification_counts"]["VERIFIED"] = 12
        self.assertTrue(validate_results(bad2))

    def test_validate_catches_verified_with_failed_check(self):
        bad = copy.deepcopy(self.results)
        for c in bad["capabilities"]:
            if c["classification"] == "VERIFIED":
                c["checks"][0]["passed"] = False
                break
        self.assertTrue(validate_results(bad))


if __name__ == "__main__":
    unittest.main(verbosity=1)
