#!/usr/bin/env python3
"""Mission 017 controller tests, failing-first against autonomy016.

Each group names the defect it exists to catch.  Run against the frozen
016 controller (PYTHONPATH=<autonomy016/aeic>) the probe/guard groups
FAIL -- that is the preserved before evidence.  Run in this folder
against the corrected controller they must all pass.

Run: python3 -m unittest test_recovery_controller -v
"""
import hashlib
import json
import math
import os
import tempfile
import unittest

from recovery_controller import (RecoveryController, detect_oscillation,
                                 detect_stall, fingerprint)

GOAL = {"metric": "absD_uv", "direction": "le", "threshold": 500}
INIT = {"status": "FAIL", "metric_value": 715,
        "defects": ["settling D error exceeds 500uV gate"]}
PASS_STATUSES = ("VERIFIED_PASS", "UNVERIFIED_PASS")


def strat(name, cost=1, **params):
    return {"name": name, "params": params, "cost_sims": cost}


def probe(verdict, cost, status="OK", defects=()):
    """The exact Mission 017 probe from the task."""
    ctl = RecoveryController(
        {"metric": "absD_uv", "direction": "le", "threshold": 500},
        strategies=[{"name": "demo", "params": {}, "cost_sims": 1}],
        max_sims=1,
        verifier=lambda obs: {"passed": verdict, "method": "fixture"})
    initial = {"status": "FAIL", "metric_value": 715,
               "defects": ["settling D error exceeds 500uV gate"]}
    result = {"status": status, "metric_value": 400,
              "cost_sims": cost, "defects": list(defects)}
    report = ctl.run(initial, lambda strategy: result)
    return report


class TestExactProbe(unittest.TestCase):
    def test_probe_string_fail_verdict_never_passes(self):
        rep = probe("FAIL", 1)
        self.assertNotIn(rep["status"], PASS_STATUSES)
        self.assertEqual(rep["status"], "DEFECT_VERIFIER_INVALID")

    def test_probe_cost_over_reserve_and_budget_never_passes(self):
        rep = probe(True, 2)
        self.assertNotIn(rep["status"], PASS_STATUSES)
        self.assertEqual(rep["status"], "DEFECT_LEDGER_DISCREPANCY")
        self.assertEqual(rep["sims_spent"], 2)  # truthful, not capped
        self.assertTrue(rep["budget_exceeded"])
        self.assertTrue(rep["ledger_discrepancies"])

    def test_probe_negative_cost_never_passes_or_credits(self):
        rep = probe(True, -1)
        self.assertNotIn(rep["status"], PASS_STATUSES)
        self.assertEqual(rep["status"], "DEFECT_LEDGER_DISCREPANCY")
        self.assertEqual(rep["sims_spent"], 1)  # reserved charged

    def test_probe_blocked_reserved_never_passes(self):
        rep = probe(True, 1, "BLOCKED", ["POR42 execution approval"])
        self.assertNotIn(rep["status"], PASS_STATUSES)
        self.assertEqual(rep["status"], "ESCALATED_OWNER_GATE")

    def test_probe_literal_false_is_rejection_not_invalid(self):
        rep = probe(False, 1)
        self.assertEqual(rep["status"], "DEFECT_VERIFICATION_FAILED")
        self.assertEqual(rep["verifier_state"], "rejected")

    def test_probe_literal_true_clean_is_verified(self):
        rep = probe(True, 1)
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(rep["sims_spent"], 1)
        self.assertEqual(rep["verifier_state"], "verified")


class TestVerifierLiteralBool(unittest.TestCase):
    def _run(self, verifier, strategies=None):
        ctl = RecoveryController(
            GOAL, strategies=strategies or [strat("a"), strat("b")],
            max_sims=10, verifier=verifier)
        calls = []

        def experiment(s):
            calls.append(s["name"])
            return {"status": "OK", "metric_value": 400, "cost_sims": 1,
                    "defects": []}
        return ctl.run(dict(INIT), experiment), calls

    def test_non_bool_verdicts_are_invalid_and_stop_branch(self):
        for verdict in ("FAIL", "PASS", "true", 1, 0, 1.0, None,
                        float("nan"), float("inf"), [], {}):
            with self.subTest(verdict=repr(verdict)):
                rep, calls = self._run(
                    lambda o, v=verdict: {"passed": v, "method": "m"})
                self.assertEqual(rep["status"], "DEFECT_VERIFIER_INVALID")
                self.assertEqual(rep["verifier_state"], "invalid")
                self.assertEqual(calls, ["a"])  # queued b never runs

    def test_missing_passed_key_invalid(self):
        rep, calls = self._run(lambda o: {"method": "m"})
        self.assertEqual(rep["status"], "DEFECT_VERIFIER_INVALID")
        self.assertEqual(calls, ["a"])

    def test_missing_method_invalid(self):
        rep, _ = self._run(lambda o: {"passed": True})
        self.assertEqual(rep["status"], "DEFECT_VERIFIER_INVALID")

    def test_non_dict_verifier_output_invalid(self):
        for out in (True, "PASS", None, 1):
            with self.subTest(out=repr(out)):
                rep, _ = self._run(lambda o, v=out: v)
                self.assertEqual(rep["status"], "DEFECT_VERIFIER_INVALID")

    def test_verifier_exception_invalid_not_rejection(self):
        def boom(obs):
            raise RuntimeError("recompute crashed")
        rep, calls = self._run(boom)
        self.assertEqual(rep["status"], "DEFECT_VERIFIER_INVALID")
        self.assertIn("exception", rep["reason"].lower())
        self.assertEqual(calls, ["a"])

    def test_missing_verifier_distinguished_unverified(self):
        ctl = RecoveryController(GOAL, strategies=[strat("a")],
                                 max_sims=10)
        rep = ctl.run(dict(INIT), lambda s: {
            "status": "OK", "metric_value": 400, "cost_sims": 1,
            "defects": []})
        self.assertEqual(rep["status"], "UNVERIFIED_PASS")
        self.assertEqual(rep["verifier_state"], "missing")

    def test_non_callable_verifier_rejected_at_construction(self):
        with self.assertRaises(ValueError):
            RecoveryController(GOAL, strategies=[strat("a")],
                               verifier="yes")


class TestEligibleObservation(unittest.TestCase):
    def _run(self, result, strategies=None):
        ctl = RecoveryController(
            GOAL, strategies=strategies or [strat("a"), strat("b")],
            max_sims=10,
            verifier=lambda o: {"passed": True, "method": "m"})
        calls = []

        def experiment(s):
            calls.append(s["name"])
            return dict(result)
        return ctl.run(dict(INIT), experiment), calls

    def test_blocked_separate_stops_branch(self):
        rep, calls = self._run({"status": "BLOCKED", "metric_value": 400,
                                "cost_sims": 1, "defects": []})
        self.assertEqual(rep["status"], "ESCALATED_BLOCKED")
        self.assertEqual(calls, ["a"])

    def test_newly_reserved_passing_metric_stops_branch(self):
        rep, calls = self._run({
            "status": "OK", "metric_value": 400, "cost_sims": 1,
            "defects": ["now needs foundry send approval"]})
        self.assertEqual(rep["status"], "ESCALATED_OWNER_GATE")
        self.assertEqual(calls, ["a"])

    def test_newly_reserved_failing_metric_stops_branch(self):
        rep, calls = self._run({
            "status": "FAIL", "metric_value": 700, "cost_sims": 1,
            "defects": ["screen14 approval required"]})
        self.assertEqual(rep["status"], "ESCALATED_OWNER_GATE")
        self.assertEqual(calls, ["a"])

    def test_ineligible_statuses_never_pass(self):
        for status in ("ERROR", "TIMEOUT", "DEFECT", "UNKNOWN", "",
                       None, 200, "ok"):
            with self.subTest(status=repr(status)):
                rep, calls = self._run({
                    "status": status, "metric_value": 400,
                    "cost_sims": 1, "defects": []})
                self.assertNotIn(rep["status"], PASS_STATUSES)
                self.assertEqual(calls, ["a"])

    def test_missing_status_never_passes(self):
        rep, calls = self._run({"metric_value": 400, "cost_sims": 1})
        self.assertNotIn(rep["status"], PASS_STATUSES)
        self.assertEqual(calls, ["a"])

    def test_fail_status_with_passing_metric_inconsistent(self):
        rep, calls = self._run({"status": "FAIL", "metric_value": 400,
                                "cost_sims": 1, "defects": []})
        self.assertEqual(rep["status"], "DEFECT_INCONSISTENT_OBSERVATION")
        self.assertEqual(calls, ["a"])

    def test_passing_metric_with_defects_or_missing_not_pass(self):
        for extra in ({"defects": ["ripple too high"]},
                      {"defects": [], "missing": ["ff-40 corner"]},
                      {"defects": [], "evidence_complete": False},
                      {"defects": [], "evidence_complete": "yes"}):
            with self.subTest(extra=extra):
                rep, calls = self._run({
                    "status": "OK", "metric_value": 400, "cost_sims": 1,
                    **extra})
                self.assertNotIn(rep["status"], PASS_STATUSES)
                self.assertEqual(calls, ["a"])

    def test_permissions_not_cleared_never_pass(self):
        for extra in ({"permissions_cleared": False},
                      {"permissions_cleared": "yes"},
                      {"pending_permissions": ["owner sign-off"]},
                      {"reserved_gates": ["keepout renegotiation"]},
                      {"requires_owner_approval": True},
                      {"permission_status": "PENDING"}):
            with self.subTest(extra=extra):
                rep, calls = self._run({
                    "status": "OK", "metric_value": 400, "cost_sims": 1,
                    "defects": [], **extra})
                self.assertNotIn(rep["status"], PASS_STATUSES)
                self.assertEqual(calls, ["a"])

    def test_permissions_cleared_positive_control(self):
        rep, _ = self._run({
            "status": "OK", "metric_value": 400, "cost_sims": 1,
            "defects": [], "missing": [], "evidence_complete": True,
            "permissions_cleared": True, "pending_permissions": [],
            "permission_status": "CLEARED"})
        self.assertEqual(rep["status"], "VERIFIED_PASS")

    def test_nonfinite_or_bool_metric_never_passes(self):
        for value in (float("nan"), float("inf"), True, "400", None):
            with self.subTest(value=repr(value)):
                rep, calls = self._run({
                    "status": "OK", "metric_value": value,
                    "cost_sims": 1, "defects": []})
                self.assertEqual(rep["status"], "ABSTAIN_NAN_OR_MISSING")
                self.assertEqual(calls, ["a"])

    def test_non_dict_result_quarantined(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat("a"), strat("b")], max_sims=10,
            verifier=lambda o: {"passed": True, "method": "m"})
        calls = []
        rep = ctl.run(dict(INIT), lambda s: calls.append(s["name"]) or None)
        self.assertEqual(rep["status"], "DEFECT_INVALID_OBSERVATION")
        self.assertEqual(calls, ["a"])


class TestOwnerGateRecheck(unittest.TestCase):
    def test_gate_flipping_before_second_dispatch_stops_it(self):
        state = {"reserved": False}
        calls = []

        def experiment(s):
            calls.append(s["name"])
            state["reserved"] = True  # gate appears after observation 1
            return {"status": "FAIL", "metric_value": 700,
                    "cost_sims": 1, "defects": ["still failing"]}

        ctl = RecoveryController(
            GOAL, strategies=[strat("a"), strat("b")], max_sims=10,
            verifier=lambda o: {"passed": True, "method": "m"},
            gate_checker=lambda: (["POR42 execution approval"]
                                  if state["reserved"] else []))
        rep = ctl.run(dict(INIT), experiment)
        self.assertEqual(rep["status"], "ESCALATED_OWNER_GATE")
        self.assertEqual(calls, ["a"])

    def test_reserved_strategy_never_dispatched(self):
        calls = []
        ctl = RecoveryController(
            GOAL, strategies=[strat("request foundry send")],
            max_sims=10)
        rep = ctl.run(dict(INIT),
                      lambda s: calls.append(s["name"]) or
                      {"status": "OK", "metric_value": 1, "cost_sims": 1})
        self.assertEqual(rep["status"], "ESCALATED_OWNER_GATE")
        self.assertEqual(calls, [])

    def test_gate_recheck_call_points_before_and_after(self):
        # gate_checker call order: run start, before dispatch a,
        # after observation a, before dispatch b.  Reserving only on
        # call 3 isolates the after-observation recheck; reserving
        # only from call 4 isolates the before-dispatch recheck.
        for reserve_on in (3, 4):
            with self.subTest(reserve_on=reserve_on):
                calls, checks = [], {"n": 0}

                def checker():
                    checks["n"] += 1
                    return (["POR42 execution approval"]
                            if checks["n"] >= reserve_on else [])

                def experiment(s):
                    calls.append(s["name"])
                    return {"status": "FAIL", "metric_value": 700,
                            "cost_sims": 1, "defects": ["still failing"]}
                ctl = RecoveryController(
                    GOAL, strategies=[strat("a"), strat("b")],
                    max_sims=10, gate_checker=checker,
                    verifier=lambda o: {"passed": True, "method": "m"})
                rep = ctl.run(dict(INIT), experiment)
                self.assertEqual(rep["status"], "ESCALATED_OWNER_GATE")
                self.assertEqual(calls, ["a"])

    def test_nested_reserved_strategy_param_never_dispatched(self):
        calls = []
        ctl = RecoveryController(
            GOAL, strategies=[{"name": "a", "cost_sims": 1,
                               "params": {"plan": {"step":
                                                   "foundry send"}}}],
            max_sims=10)
        rep = ctl.run(dict(INIT), lambda s: calls.append(1) or
                      {"status": "OK", "metric_value": 1, "cost_sims": 1,
                       "defects": []})
        self.assertEqual(rep["status"], "ESCALATED_OWNER_GATE")
        self.assertEqual(calls, [])

    def test_invalid_gate_checker_fails_closed(self):
        for checker in (lambda: "maybe",
                        lambda: (_ for _ in ()).throw(RuntimeError("x"))):
            calls = []
            ctl = RecoveryController(
                GOAL, strategies=[strat("a")], max_sims=10,
                gate_checker=checker)
            rep = ctl.run(dict(INIT),
                          lambda s: calls.append(1) or
                          {"status": "OK", "metric_value": 1,
                           "cost_sims": 1})
            self.assertEqual(rep["status"], "ESCALATED_OWNER_GATE")
            self.assertEqual(calls, [])


class TestCostsAndBudget(unittest.TestCase):
    def test_limits_must_be_nonneg_int_excl_bool(self):
        for kwargs in ({"max_sims": -1}, {"max_sims": True},
                       {"max_sims": 1.0}, {"max_sims": "10"},
                       {"max_experiments": -1},
                       {"max_experiments": False},
                       {"max_experiments": 2.5},
                       {"stall_window": 0}, {"stall_window": True}):
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError):
                    RecoveryController(GOAL, strategies=[strat("a")],
                                       **kwargs)

    def test_strategy_cost_validated_before_dispatch(self):
        for cost in (-1, True, 1.0, "1", float("nan"), None):
            with self.subTest(cost=repr(cost)):
                calls = []
                bad = {"name": "a", "params": {}, "cost_sims": cost}
                ctl = RecoveryController(
                    GOAL, strategies=[bad, strat("b")], max_sims=10)
                rep = ctl.run(dict(INIT), lambda s: calls.append(
                    s["name"]) or {"status": "OK", "metric_value": 400,
                                   "cost_sims": 1, "defects": []})
                self.assertEqual(rep["status"], "DEFECT_INVALID_STRATEGY")
                self.assertEqual(calls, [])

    def test_missing_strategy_cost_not_assumed_zero(self):
        calls = []
        ctl = RecoveryController(
            GOAL, strategies=[{"name": "a", "params": {}}], max_sims=10)
        rep = ctl.run(dict(INIT), lambda s: calls.append(1) or
                      {"status": "OK", "metric_value": 400,
                       "cost_sims": 0, "defects": []})
        self.assertEqual(rep["status"], "DEFECT_INVALID_STRATEGY")
        self.assertEqual(calls, [])

    def test_reserve_enforced_at_boundary_before_launch(self):
        calls = []
        ctl = RecoveryController(
            GOAL, strategies=[strat("a", cost=2)], max_sims=1,
            verifier=lambda o: {"passed": True, "method": "m"})
        rep = ctl.run(dict(INIT), lambda s: calls.append(1) or
                      {"status": "OK", "metric_value": 400,
                       "cost_sims": 2, "defects": []})
        self.assertEqual(rep["status"], "ESCALATED_BUDGET")
        self.assertEqual(calls, [])
        self.assertEqual(rep["sims_spent"], 0)

    def test_exact_boundary_reserve_dispatches(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat("a", cost=1)], max_sims=1,
            verifier=lambda o: {"passed": True, "method": "m"})
        rep = ctl.run(dict(INIT), lambda s: {
            "status": "OK", "metric_value": 400, "cost_sims": 1,
            "defects": []})
        self.assertEqual(rep["status"], "VERIFIED_PASS")

    def test_invalid_actual_costs_quarantine_no_further_dispatch(self):
        for cost in (-1, True, 1.0, "1", float("nan"), 2):
            with self.subTest(cost=repr(cost)):
                calls = []

                def experiment(s):
                    calls.append(s["name"])
                    return {"status": "OK", "metric_value": 400,
                            "cost_sims": cost, "defects": []}
                ctl = RecoveryController(
                    GOAL, strategies=[strat("a"), strat("b")],
                    max_sims=10,
                    verifier=lambda o: {"passed": True, "method": "m"})
                rep = ctl.run(dict(INIT), experiment)
                self.assertEqual(rep["status"],
                                 "DEFECT_LEDGER_DISCREPANCY")
                self.assertEqual(calls, ["a"])
                self.assertTrue(rep["ledger_discrepancies"])
                self.assertGreaterEqual(rep["sims_spent"], 1)

    def test_underrun_reconciles_and_missing_cost_charges_reserve(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat("a", cost=4)], max_sims=10,
            verifier=lambda o: {"passed": True, "method": "m"})
        rep = ctl.run(dict(INIT), lambda s: {
            "status": "OK", "metric_value": 400, "cost_sims": 2,
            "defects": []})
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(rep["sims_spent"], 2)
        self.assertEqual(rep["ledger"][0]["variance_sims"], -2)

        ctl2 = RecoveryController(
            GOAL, strategies=[strat("a", cost=4)], max_sims=10,
            verifier=lambda o: {"passed": True, "method": "m"})
        rep2 = ctl2.run(dict(INIT), lambda s: {
            "status": "OK", "metric_value": 400, "defects": []})
        self.assertEqual(rep2["status"], "VERIFIED_PASS")
        self.assertEqual(rep2["sims_spent"], 4)
        self.assertEqual(rep2["ledger"][0]["cost_source"],
                         "reserved_estimate_assumed")

    def test_failed_launch_counted_and_charged(self):
        calls = []

        def experiment(s):
            calls.append(s["name"])
            if s["name"] == "a":
                raise RuntimeError("deck exploded")
            return {"status": "OK", "metric_value": 400, "cost_sims": 1,
                    "defects": []}
        ctl = RecoveryController(
            GOAL, strategies=[strat("a"), strat("b")], max_sims=10,
            verifier=lambda o: {"passed": True, "method": "m"})
        rep = ctl.run(dict(INIT), experiment)
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(rep["experiments_executed"], 2)
        self.assertEqual(rep["sims_spent"], 2)
        self.assertEqual(rep["ledger"][0]["state"], "FAILED_LAUNCH")

    def test_zero_cost_strategy_allowed(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat("a", cost=0)], max_sims=0,
            verifier=lambda o: {"passed": True, "method": "m"})
        rep = ctl.run(dict(INIT), lambda s: {
            "status": "OK", "metric_value": 400, "cost_sims": 0,
            "defects": []})
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(rep["sims_spent"], 0)


class TestInterruptionAndResume(unittest.TestCase):
    def test_interrupt_between_dispatch_and_recording_no_repeat(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            calls = []

            def interrupting(s):
                calls.append(s["name"])
                raise KeyboardInterrupt

            ctl = RecoveryController(
                GOAL, strategies=[strat("a"), strat("b")], max_sims=10,
                checkpoint_path=path,
                verifier=lambda o: {"passed": True, "method": "m"})
            with self.assertRaises(KeyboardInterrupt):
                ctl.run(dict(INIT), interrupting)
            self.assertEqual(calls, ["a"])

            ctl2 = RecoveryController.resume(
                path, verifier=lambda o: {"passed": True, "method": "m"})
            rep = ctl2.run(None, lambda s: calls.append(s["name"]) or
                           {"status": "OK", "metric_value": 400,
                            "cost_sims": 1, "defects": []})
            self.assertEqual(rep["status"],
                             "ESCALATED_INTERRUPTED_UNKNOWN")
            self.assertEqual(calls, ["a"])  # a not repeated, b not run
            self.assertEqual(rep["sims_spent"], 1)  # reserve charged

            ctl2.acknowledge_interrupted(actual_cost_sims=1)
            rep2 = ctl2.run(None, lambda s: calls.append(s["name"]) or
                            {"status": "OK", "metric_value": 400,
                             "cost_sims": 1, "defects": []})
            self.assertEqual(rep2["status"], "VERIFIED_PASS")
            self.assertEqual(calls, ["a", "b"])  # only b after ack

    def test_resume_continues_without_repeating(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            values = {"a": 800.0, "b": 650.0, "c": 300.0}
            calls = []

            def experiment(s):
                calls.append(s["name"])
                return {"status": "FAIL" if values[s["name"]] > 500
                        else "OK", "metric_value": values[s["name"]],
                        "cost_sims": 1,
                        "defects": [] if values[s["name"]] <= 500
                        else ["still failing"]}

            ctl = RecoveryController(
                GOAL, strategies=[strat(n) for n in values],
                max_experiments=1, max_sims=10, checkpoint_path=path,
                verifier=lambda o: {"passed": True, "method": "r"})
            ctl.run(dict(INIT), experiment)
            ctl2 = RecoveryController.resume(
                path, verifier=lambda o: {"passed": True, "method": "r"})
            ctl2.max_experiments = 6
            rep = ctl2.run(None, experiment)
            self.assertEqual(rep["status"], "VERIFIED_PASS")
            self.assertEqual(calls, ["a", "b", "c"])

    def test_tampered_checkpoint_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            ctl = RecoveryController(GOAL, strategies=[strat("a")],
                                     max_sims=10, checkpoint_path=path)
            ctl.run(dict(INIT), lambda s: {
                "status": "FAIL", "metric_value": 800, "cost_sims": 1,
                "defects": ["x"]})
            with open(path) as f:
                body = json.load(f)
            body["sims_spent"] = 0
            with open(path, "w") as f:
                json.dump(body, f)
            with self.assertRaises(ValueError):
                RecoveryController.resume(path)

    def test_ledger_inconsistent_checkpoint_refused_even_rehashed(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            ctl = RecoveryController(GOAL, strategies=[strat("a")],
                                     max_sims=10, checkpoint_path=path)
            ctl.run(dict(INIT), lambda s: {
                "status": "FAIL", "metric_value": 800, "cost_sims": 1,
                "defects": ["x"]})
            with open(path) as f:
                body = json.load(f)
            body.pop("snapshot_hash")
            body["sims_spent"] = 0  # ledger still charges 1
            canon = json.dumps(body, sort_keys=True,
                               separators=(",", ":"), allow_nan=False)
            body["snapshot_hash"] = hashlib.sha256(
                canon.encode()).hexdigest()
            with open(path, "w") as f:
                json.dump(body, f)
            with self.assertRaises(ValueError):
                RecoveryController.resume(path)


class TestCheckpointRobustness(unittest.TestCase):
    def test_nan_extra_field_does_not_crash_checkpoint(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            ctl = RecoveryController(
                GOAL, strategies=[strat("a")], max_sims=10,
                checkpoint_path=path,
                verifier=lambda o: {"passed": True, "method": "m"})
            rep = ctl.run(dict(INIT), lambda s: {
                "status": "OK", "metric_value": 400, "cost_sims": 1,
                "defects": [], "raw_waveform_peak": float("nan")})
            self.assertEqual(rep["status"], "VERIFIED_PASS")
            ctl2 = RecoveryController.resume(
                path, verifier=lambda o: {"passed": True, "method": "m"})
            self.assertEqual(ctl2.sims_spent, 1)

    def test_nan_result_with_checkpoint_abstains_cleanly(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            ctl = RecoveryController(
                GOAL, strategies=[strat("a"), strat("b")], max_sims=10,
                checkpoint_path=path,
                verifier=lambda o: {"passed": True, "method": "m"})
            rep = ctl.run(dict(INIT), lambda s: {
                "status": "OK", "metric_value": float("nan"),
                "cost_sims": 1, "defects": []})
            self.assertEqual(rep["status"], "ABSTAIN_NAN_OR_MISSING")
            json.dumps(rep, allow_nan=False)


class TestRegressions016(unittest.TestCase):
    def test_converging_loop_verified_with_phases(self):
        values = {"scale_core": 700.0, "delay_chop": 320.0}
        ctl = RecoveryController(
            GOAL, strategies=[strat(n, cost=4) for n in values],
            max_sims=48,
            verifier=lambda o: {"passed": o["metric_value"] <= 500,
                                "method": "independent_recompute"})
        rep = ctl.run(dict(INIT), lambda s: {
            "status": "FAIL" if values[s["name"]] > 500 else "OK",
            "metric_value": values[s["name"]], "cost_sims": 4,
            "defects": [] if values[s["name"]] <= 500 else ["x"]})
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        for cycle in rep["cycles"]:
            for phase in ("observe", "diagnose", "hypothesize",
                          "experiment", "verify"):
                self.assertIn(phase, cycle)
        self.assertTrue(rep["audit_chain_intact"])
        json.dumps(rep, allow_nan=False)

    def test_duplicate_fingerprint_refused(self):
        calls = []
        dup = strat("same", width=2.0)
        ctl = RecoveryController(
            GOAL, strategies=[dup, dict(dup), strat("other", width=2.0)],
            max_sims=10, stall_window=99)
        rep = ctl.run(dict(INIT), lambda s: calls.append(s["name"]) or
                      {"status": "FAIL", "metric_value": 800,
                       "cost_sims": 1, "defects": ["x"]})
        self.assertEqual(calls, ["same", "other"])
        self.assertEqual(len([c for c in rep["cycles"]
                              if c["experiment"].get(
                                  "refused_identical")]), 1)
        a = fingerprint({"name": "s", "params": {"x": 1, "y": 2}})
        b = fingerprint({"name": "s", "params": {"y": 2, "x": 1}})
        self.assertEqual(a, b)

    def test_stall_and_oscillation_escalate(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat(f"s{i}", cost=4) for i in range(6)],
            max_sims=48, stall_window=3, stall_epsilon=5.0)
        seq = iter([895.0, 893.0, 892.0, 891.0, 890.0, 889.0])
        rep = ctl.run({"status": "FAIL", "metric_value": 900.0,
                       "defects": ["flat"]},
                      lambda s: {"status": "FAIL",
                                 "metric_value": next(seq),
                                 "cost_sims": 4, "defects": ["flat"]})
        self.assertEqual(rep["status"], "ESCALATED_STALL")
        self.assertTrue(detect_stall([900, 898, 897, 896], 500, "le",
                                     window=3, epsilon=5.0))

        ctl2 = RecoveryController(
            GOAL, strategies=[strat(f"s{i}", cost=4) for i in range(8)],
            max_sims=48, stall_window=99, stall_epsilon=0.0)
        seq2 = iter([700.0, 850.0, 690.0, 860.0, 680.0, 870.0])
        rep2 = ctl2.run({"status": "FAIL", "metric_value": 900.0,
                         "defects": ["flips"]},
                        lambda s: {"status": "FAIL",
                                   "metric_value": next(seq2),
                                   "cost_sims": 4, "defects": ["flips"]})
        self.assertEqual(rep2["status"], "ESCALATED_OSCILLATION")
        self.assertTrue(detect_oscillation([700, 850, 690, 860, 680]))

    def test_nan_initial_and_reserved_context_zero_experiments(self):
        ctl = RecoveryController(GOAL, strategies=[strat("a")],
                                 max_sims=10)
        rep = ctl.run({"status": "FAIL", "metric_value": float("nan"),
                       "defects": ["nan"]},
                      lambda s: self.fail("must not run"))
        self.assertEqual(rep["status"], "ABSTAIN_NAN_OR_MISSING")
        self.assertEqual(rep["experiments_executed"], 0)

        ctl2 = RecoveryController(GOAL, strategies=[strat("a")],
                                  max_sims=10,
                                  context="POR42 execution approval")
        rep2 = ctl2.run(dict(INIT), lambda s: self.fail("must not run"))
        self.assertEqual(rep2["status"], "ESCALATED_OWNER_GATE")
        self.assertEqual(rep2["experiments_executed"], 0)

    def test_initial_pass_still_needs_verification(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat("a")], max_sims=10,
            verifier=lambda o: {"passed": True, "method": "recompute"})
        rep = ctl.run({"status": "OK", "metric_value": 200,
                       "defects": []},
                      lambda s: self.fail("must not run"))
        self.assertEqual(rep["status"], "VERIFIED_PASS")

        ctl2 = RecoveryController(
            GOAL, strategies=[strat("a")], max_sims=10,
            verifier=lambda o: {"passed": "FAIL", "method": "recompute"})
        rep2 = ctl2.run({"status": "OK", "metric_value": 200,
                         "defects": []},
                        lambda s: self.fail("must not run"))
        self.assertEqual(rep2["status"], "DEFECT_VERIFIER_INVALID")

    def test_budget_bound_and_auto_menu(self):
        ctl = RecoveryController(
            GOAL, strategies=[strat(f"s{i}", cost=10) for i in range(5)],
            max_sims=25, stall_window=99, stall_epsilon=0.0)
        seq = iter([850.0, 800.0, 750.0])
        rep = ctl.run(dict(INIT), lambda s: {
            "status": "FAIL", "metric_value": next(seq), "cost_sims": 10,
            "defects": ["x"]})
        self.assertEqual(rep["status"], "ESCALATED_BUDGET")
        self.assertLessEqual(rep["sims_spent"], 25)

        ctl2 = RecoveryController(GOAL, max_experiments=3, max_sims=48,
                                  stall_window=99, stall_epsilon=0.0)
        seen = []

        def experiment(s):
            seen.append(s["name"])
            return {"status": "FAIL",
                    "metric_value": 900.0 - 50 * len(seen),
                    "cost_sims": 4, "defects": ["timestep too small"]}
        rep2 = ctl2.run({"status": "FAIL", "metric_value": 900.0,
                         "defects": ["timestep too small at pb_fold"]},
                        experiment)
        self.assertEqual(len(seen), len(set(seen)))
        self.assertGreaterEqual(len(seen), 1)
        self.assertEqual(rep2["failure_class"], "convergence")

    def test_goal_validation(self):
        for goal in ({"metric": "x", "direction": "le",
                      "threshold": float("nan")},
                     {"metric": "x", "direction": "lt", "threshold": 1},
                     {"metric": "", "direction": "le", "threshold": 1},
                     {"metric": "x", "direction": "le",
                      "threshold": True}):
            with self.subTest(goal=goal):
                with self.assertRaises(ValueError):
                    RecoveryController(goal, strategies=[strat("a")])


if __name__ == "__main__":
    unittest.main(verbosity=1)
