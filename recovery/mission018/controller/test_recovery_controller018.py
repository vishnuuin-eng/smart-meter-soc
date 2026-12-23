#!/usr/bin/env python3
"""Mission 018 controller tests: unresolved stops persist.

Defect under test (Mission 017 controller): a quarantine stop
(DEFECT_LEDGER_DISCREPANCY / ESCALATED_OWNER_GATE / ESCALATED_BLOCKED
and the other DEFECT_/ESCALATED quarantine stops) did not survive a
repeated run(None), a run(new passing observation), or resume() --
the queued strategy B dispatched and/or the fresh passing metric was
verified, erasing the stop.  Run against the frozen Mission 017
controller these tests FAIL (failing-first evidence); run here
against the corrected Mission 018 controller they must all pass.

Resolution is only via the explicit validated API
(approve_owner_gate / reconcile_ledger / clear_blocked /
resolve_defect / resolve_stop / acknowledge_interrupted) with an
authorized record bound to the exact stop_id and scope.  Synthetic
fixtures only; no GF180 simulations.

Run: python3 -m unittest test_recovery_controller018 -v
"""
import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

from recovery_controller import RecoveryController

HERE = os.path.dirname(os.path.abspath(__file__))
GOAL = {"metric": "absD_uv", "direction": "le", "threshold": 500}
INIT = {"status": "FAIL", "metric_value": 715,
        "defects": ["settling D error exceeds 500uV gate"]}
PASSING = {"status": "OK", "metric_value": 400, "defects": []}
PASS_STATUSES = ("VERIFIED_PASS", "UNVERIFIED_PASS")

FAULTS = {
    "cost2": ({"status": "OK", "metric_value": 400, "cost_sims": 2,
               "defects": []}, "DEFECT_LEDGER_DISCREPANCY", 2),
    "requires_owner": ({"status": "OK", "metric_value": 400,
                        "cost_sims": 1, "defects": [],
                        "requires_owner_approval": True},
                       "ESCALATED_OWNER_GATE", 1),
    "BLOCKED": ({"status": "BLOCKED", "metric_value": 400,
                 "cost_sims": 1, "defects": []},
                "ESCALATED_BLOCKED", 1),
}


def strat(name, cost=1):
    return {"name": name, "params": {}, "cost_sims": cost}


class Harness:
    """Controller + counting experiment/verifier for one fault."""

    def __init__(self, fault_result, checkpoint_path=None,
                 strategies=None, verifier=None, gate_checker=None,
                 max_sims=10, context=""):
        self.calls = []
        self.verifier_calls = []
        self.fault_result = fault_result

        def counting_verifier(obs):
            self.verifier_calls.append(obs.get("metric_value"))
            if verifier is not None:
                return verifier(obs)
            return {"passed": True, "method": "fixture"}

        self.verifier = counting_verifier
        self.ctl = RecoveryController(
            dict(GOAL), strategies=strategies or [strat("A"),
                                                 strat("B")],
            max_sims=max_sims, checkpoint_path=checkpoint_path,
            verifier=counting_verifier, gate_checker=gate_checker,
            context=context)

    def experiment(self, strategy):
        self.calls.append(strategy["name"])
        if strategy["name"] == "A" and self.fault_result is not None:
            return copy.deepcopy(self.fault_result)
        return {"status": "OK", "metric_value": 400, "cost_sims": 1,
                "defects": []}

    def run_fault(self):
        return self.ctl.run(dict(INIT), self.experiment)


def scope_of(rep):
    return copy.deepcopy(rep["stop_record"]["scope"])


def owner_record(rep, **over):
    rec = {"kind": "owner_approval", "stop_id": rep["stop_record"]
           ["stop_id"], "status": rep["status"], "authorized": True,
           "approved": True, "authority": "owner",
           "actor": "synthetic-owner-fixture",
           "evidence": "synthetic owner approval fixture",
           "scope": scope_of(rep)}
    rec.update(over)
    return rec


def ledger_record(rep, **over):
    rec = {"kind": "ledger_reconciliation",
           "stop_id": rep["stop_record"]["stop_id"],
           "status": rep["status"], "authorized": True,
           "reconciled": True, "authority": "ledger_reconciliation",
           "actor": "synthetic-ledger-fixture",
           "evidence": "actual charges acknowledged, history kept",
           "acknowledged_charged_sims": rep["sims_spent"],
           "acknowledged_discrepancies":
               len(rep["ledger_discrepancies"]),
           "scope": scope_of(rep)}
    rec.update(over)
    return rec


def blocked_record(rep, **over):
    rec = {"kind": "blocked_clearance",
           "stop_id": rep["stop_record"]["stop_id"],
           "status": rep["status"], "authorized": True,
           "blocked_cleared": True, "authority": "owner",
           "actor": "synthetic-clearance-fixture",
           "evidence": "blocking condition cleared (synthetic)",
           "scope": scope_of(rep)}
    rec.update(over)
    return rec


def defect_record(rep, **over):
    rec = {"kind": "defect_clearance",
           "stop_id": rep["stop_record"]["stop_id"],
           "status": rep["status"], "authorized": True,
           "defect_cleared": True, "authority": "owner",
           "actor": "synthetic-defect-fixture",
           "evidence": "defect root-caused and corrected (synthetic)",
           "scope": scope_of(rep)}
    rec.update(over)
    return rec


class TestProbeFaultsPersist(unittest.TestCase):
    def test_faults_same_and_resume(self):
        for fault, (result, status, spent) in FAULTS.items():
            for mode in ("same", "resume"):
                with self.subTest(fault=fault, mode=mode):
                    with tempfile.TemporaryDirectory() as td:
                        path = os.path.join(td, "ckpt.json")
                        h = Harness(result, checkpoint_path=path)
                        first = h.run_fault()
                        self.assertEqual(first["status"], status)
                        self.assertEqual(first["sims_spent"], spent)
                        self.assertEqual(h.calls, ["A"])
                        self.assertEqual(h.verifier_calls, [])
                        fps = list(h.ctl.executed_fingerprints)
                        self.assertEqual(len(fps), 1)
                        ctl = h.ctl
                        if mode == "resume":
                            ctl = RecoveryController.resume(
                                path, verifier=h.verifier)
                        for obs in (None, dict(PASSING), None,
                                    dict(PASSING)):
                            rep = ctl.run(obs, h.experiment)
                            self.assertEqual(rep["status"], status)
                            self.assertNotIn(rep["status"],
                                             PASS_STATUSES)
                            self.assertEqual(rep["reason"],
                                             first["reason"])
                            self.assertEqual(rep["sims_spent"], spent)
                            self.assertEqual(
                                rep["goal"]["threshold"], 500)
                            self.assertIsNotNone(rep["stop_record"])
                            self.assertEqual(
                                rep["stop_record"]["stop_id"],
                                first["stop_record"]["stop_id"])
                        self.assertEqual(h.calls, ["A"])
                        self.assertEqual(h.verifier_calls, [])
                        self.assertEqual(
                            list(ctl.executed_fingerprints), fps)

    def test_process_restart_resume_still_stopped(self):
        result, status, spent = FAULTS["cost2"]
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            h = Harness(result, checkpoint_path=path)
            first = h.run_fault()
            self.assertEqual(first["status"], status)
            src = (
                "import json,sys\n"
                f"sys.path.insert(0,{HERE!r})\n"
                "from recovery_controller import RecoveryController\n"
                "calls=[];vcalls=[]\n"
                "def ver(o):\n vcalls.append(1);"
                " return {'passed':True,'method':'fixture'}\n"
                f"ctl=RecoveryController.resume({path!r},verifier=ver)\n"
                "def exp(s):\n calls.append(s['name']);"
                " return {'status':'OK','metric_value':400,"
                "'cost_sims':1,'defects':[]}\n"
                "r1=ctl.run(None,exp)\n"
                "r2=ctl.run({'status':'OK','metric_value':400,"
                "'defects':[]},exp)\n"
                "print(json.dumps({'s1':r1['status'],'s2':r2['status'],"
                "'spent':r2['sims_spent'],'calls':calls,"
                "'vcalls':len(vcalls),'reason':r2['reason']}))\n")
            proc = subprocess.run(
                [sys.executable, "-c", src], capture_output=True,
                text=True, env=dict(os.environ,
                                    PYTHONDONTWRITEBYTECODE="1"))
            self.assertEqual(proc.returncode, 0, proc.stderr)
            out = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertEqual(out["s1"], status)
            self.assertEqual(out["s2"], status)
            self.assertEqual(out["spent"], spent)
            self.assertEqual(out["calls"], [])
            self.assertEqual(out["vcalls"], 0)
            self.assertEqual(out["reason"], first["reason"])


class TestOtherQuarantineStopsPersist(unittest.TestCase):
    def _assert_persists(self, h, first, status, expected_calls):
        self.assertEqual(first["status"], status)
        self.assertEqual(h.calls, expected_calls)
        v_before = len(h.verifier_calls)
        for obs in (None, dict(PASSING)):
            rep = h.ctl.run(obs, h.experiment)
            self.assertEqual(rep["status"], status)
            self.assertEqual(rep["reason"], first["reason"])
            self.assertEqual(rep["sims_spent"], first["sims_spent"])
        self.assertEqual(h.calls, expected_calls)
        self.assertEqual(len(h.verifier_calls), v_before)

    def test_verifier_invalid_persists(self):
        h = Harness({"status": "OK", "metric_value": 400,
                     "cost_sims": 1, "defects": []},
                    verifier=lambda o: {"passed": "FAIL",
                                        "method": "m"})
        self._assert_persists(h, h.run_fault(),
                              "DEFECT_VERIFIER_INVALID", ["A"])

    def test_inconsistent_observation_persists(self):
        h = Harness({"status": "FAIL", "metric_value": 400,
                     "cost_sims": 1, "defects": []})
        self._assert_persists(h, h.run_fault(),
                              "DEFECT_INCONSISTENT_OBSERVATION", ["A"])

    def test_invalid_observation_persists(self):
        h = Harness({"status": "ERROR", "metric_value": 400,
                     "cost_sims": 1, "defects": []})
        self._assert_persists(h, h.run_fault(),
                              "DEFECT_INVALID_OBSERVATION", ["A"])

    def test_invalid_strategy_persists(self):
        h = Harness(None, strategies=[{"name": "A", "params": {},
                                       "cost_sims": -1}, strat("B")])
        self._assert_persists(h, h.run_fault(),
                              "DEFECT_INVALID_STRATEGY", [])

    def test_verification_failed_persists(self):
        h = Harness({"status": "OK", "metric_value": 400,
                     "cost_sims": 1, "defects": []},
                    verifier=lambda o: {"passed": False,
                                        "method": "m"})
        # A and B both pass the metric, verifier rejects both.
        h.fault_result = None
        first = h.ctl.run(dict(INIT), h.experiment)
        self._assert_persists(h, first, "DEFECT_VERIFICATION_FAILED",
                              ["A", "B"])

    def test_owner_gate_initial_and_blocked_initial_persist(self):
        h = Harness(None, context="POR42 execution approval")
        self._assert_persists(h, h.run_fault(),
                              "ESCALATED_OWNER_GATE", [])
        h2 = Harness(None)
        first = h2.ctl.run({"status": "BLOCKED", "metric_value": 400,
                            "defects": []}, h2.experiment)
        self._assert_persists(h2, first, "ESCALATED_BLOCKED", [])

    def test_negative_cost_ledger_persists(self):
        h = Harness({"status": "OK", "metric_value": 400,
                     "cost_sims": -1, "defects": []})
        first = h.run_fault()
        self.assertEqual(first["sims_spent"], 1)
        self._assert_persists(h, first, "DEFECT_LEDGER_DISCREPANCY",
                              ["A"])


class TestNeverAutoClears(unittest.TestCase):
    def test_fresh_budget_verifier_gate_and_tamper_do_not_clear(self):
        for fault, (result, status, spent) in FAULTS.items():
            with self.subTest(fault=fault):
                gate = {"reserved": True}
                h = Harness(result, gate_checker=lambda: (
                    ["POR42 execution approval"] if gate["reserved"]
                    else []))
                # Gate checker would block dispatch in the first run
                # for non-owner faults; only use it after the stop.
                h.ctl.gate_checker = None
                first = h.run_fault()
                self.assertEqual(first["status"], status)
                # Fresh budget, fresh verifier, cleared gate checker,
                # weakened threshold, tampered status/quarantine.
                h.ctl.max_sims = 999
                h.ctl.max_experiments = 999
                h.ctl.verifier = lambda o: {"passed": True,
                                            "method": "fresh"}
                gate["reserved"] = False
                h.ctl.gate_checker = lambda: []
                h.ctl.goal["threshold"] = 9999
                h.ctl.status = "VERIFIED_PASS"
                rep = h.ctl.run(dict(PASSING), h.experiment)
                self.assertEqual(rep["status"], status)
                self.assertEqual(rep["goal"]["threshold"], 500)
                self.assertEqual(rep["sims_spent"], spent)
                self.assertEqual(h.calls, ["A"])
                # Clearing every in-memory stop field still derives
                # the stop from ledger/audit history.
                h.ctl.status = "PENDING"
                h.ctl.quarantine = None
                h.ctl.stop_record = None
                rep2 = h.ctl.run(dict(PASSING), h.experiment)
                self.assertEqual(rep2["status"], status)
                self.assertEqual(rep2["reason"], first["reason"])
                self.assertEqual(h.calls, ["A"])


def rehash(body):
    body = copy.deepcopy(body)
    body.pop("snapshot_hash", None)
    canon = json.dumps(body, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=True, allow_nan=False)
    body["snapshot_hash"] = hashlib.sha256(canon.encode()).hexdigest()
    return body


class TestContradictoryCheckpointsRefused(unittest.TestCase):
    def _stopped_checkpoint(self, td, fault="cost2"):
        result, status, spent = FAULTS[fault]
        path = os.path.join(td, "ckpt.json")
        h = Harness(result, checkpoint_path=path)
        first = h.run_fault()
        assert first["status"] == status
        with open(path) as f:
            body = json.load(f)
        return path, body, first

    def _assert_refused(self, td, body):
        path = os.path.join(td, "mutated.json")
        with open(path, "w") as f:
            json.dump(rehash(body), f)
        with self.assertRaises(ValueError):
            RecoveryController.resume(
                path, verifier=lambda o: {"passed": True,
                                          "method": "m"})

    def test_quarantine_plus_pass_refused(self):
        with tempfile.TemporaryDirectory() as td:
            _, body, _ = self._stopped_checkpoint(td)
            body["status"] = "VERIFIED_PASS"
            self._assert_refused(td, body)

    def test_pass_plus_unresolved_discrepancy_refused(self):
        with tempfile.TemporaryDirectory() as td:
            _, body, _ = self._stopped_checkpoint(td)
            body["status"] = "VERIFIED_PASS"
            body["quarantine"] = None
            body["stop_record"] = None
            body["verifier_state"] = "verified"
            self._assert_refused(td, body)

    def test_stop_status_mismatch_refused(self):
        with tempfile.TemporaryDirectory() as td:
            _, body, _ = self._stopped_checkpoint(td)
            body["status"] = "ESCALATED_BLOCKED"
            self._assert_refused(td, body)

    def test_threshold_tamper_refused(self):
        with tempfile.TemporaryDirectory() as td:
            _, body, _ = self._stopped_checkpoint(td)
            body["goal"]["threshold"] = 9999
            self._assert_refused(td, body)

    def test_ledger_charge_tamper_refused(self):
        with tempfile.TemporaryDirectory() as td:
            _, body, _ = self._stopped_checkpoint(td)
            body["ledger"][0]["charged_sims"] = 1
            body["sims_spent"] = 1  # consistent with ledger, not
            # with the preserved discrepancy record (charged 2)
            self._assert_refused(td, body)

    def test_resolved_and_active_same_stop_refused(self):
        with tempfile.TemporaryDirectory() as td:
            _, body, first = self._stopped_checkpoint(td)
            body["resolved_stops"] = [{
                "stop_id": first["stop_record"]["stop_id"],
                "status": first["status"], "reason": first["reason"]}]
            self._assert_refused(td, body)

    def test_verified_pass_with_rejected_verifier_refused(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            h = Harness(None, checkpoint_path=path)
            h.fault_result = None
            rep = h.ctl.run(dict(INIT), h.experiment)
            self.assertEqual(rep["status"], "VERIFIED_PASS")
            with open(path) as f:
                body = json.load(f)
            body["verifier_state"] = "rejected"
            self._assert_refused(td, body)

    def test_legacy_017_checkpoint_derives_stop(self):
        # A Mission 017-format checkpoint (no stop_record /
        # resolved_stops) with a consistent quarantine stop resumes
        # stopped; the stop is derived, not dropped.
        with tempfile.TemporaryDirectory() as td:
            path, body, first = self._stopped_checkpoint(td)
            body.pop("stop_record", None)
            body.pop("resolved_stops", None)
            body.pop("stop_sequence", None)
            body.pop("last_reason", None)
            body["controller"] = "MISSION017 RECOVERY"
            if isinstance(body.get("quarantine"), dict):
                for k in ("stop_id", "scope", "sims_spent",
                          "fingerprints"):
                    body["quarantine"].pop(k, None)
            with open(path, "w") as f:
                json.dump(rehash(body), f)
            calls = []
            ctl = RecoveryController.resume(
                path, verifier=lambda o: {"passed": True,
                                          "method": "m"})
            rep = ctl.run(dict(PASSING),
                          lambda s: calls.append(s["name"]) or
                          dict(PASSING, cost_sims=1))
            self.assertEqual(rep["status"],
                             "DEFECT_LEDGER_DISCREPANCY")
            self.assertEqual(rep["reason"], first["reason"])
            self.assertEqual(calls, [])


class TestExplicitResolution(unittest.TestCase):
    def test_owner_approval_resolves_then_b_runs(self):
        result, status, _ = FAULTS["requires_owner"]
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            h = Harness(result, checkpoint_path=path)
            first = h.run_fault()
            rec = owner_record(first)
            out = h.ctl.approve_owner_gate(rec)
            self.assertEqual(out["status"], "PENDING")
            self.assertIsNone(out["stop_record"])
            self.assertEqual(len(out["resolved_stops"]), 1)
            # Stale reuse of the same approval is refused.
            with self.assertRaises(ValueError):
                h.ctl.approve_owner_gate(rec)
            # Resolution survives checkpoint/resume.
            ctl = RecoveryController.resume(path, verifier=h.verifier)
            rep = ctl.run(None, h.experiment)
            self.assertEqual(rep["status"], "VERIFIED_PASS")
            self.assertEqual(h.calls, ["A", "B"])
            self.assertEqual(rep["sims_spent"], 2)
            self.assertTrue(rep["audit_chain_intact"])

    def test_owner_approval_consumes_reserved_context(self):
        h = Harness(None, context="POR42 execution approval")
        h.fault_result = None
        first = h.run_fault()
        self.assertEqual(first["status"], "ESCALATED_OWNER_GATE")
        self.assertEqual(h.calls, [])
        h.ctl.approve_owner_gate(owner_record(first))
        rep = h.ctl.run(dict(INIT), h.experiment)
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(h.calls, ["A"])

    def test_ledger_reconciliation_preserves_history(self):
        result, status, _ = FAULTS["cost2"]
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        path = os.path.join(td.name, "ckpt.json")
        h = Harness(result, checkpoint_path=path)
        first = h.run_fault()
        out = h.ctl.reconcile_ledger(ledger_record(first))
        self.assertEqual(out["status"], "PENDING")
        self.assertEqual(out["sims_spent"], 2)  # actual kept
        entry = out["ledger"][0]
        self.assertEqual(entry["charged_sims"], 2)
        self.assertEqual(entry["actual_sims"], 2)
        self.assertEqual(entry["reserved_sims"], 1)
        self.assertEqual(entry["state"], "RECONCILED_DISCREPANCY")
        disc = out["ledger_discrepancies"][0]
        self.assertEqual(disc["charged_sims"], 2)
        self.assertEqual(disc["reserved_sims"], 1)
        self.assertTrue(disc["reconciled"])
        # Reconciliation checkpoint resumes cleanly (audit intact
        # despite discrepancy annotation), then B runs.
        ctl = RecoveryController.resume(path, verifier=h.verifier)
        rep = ctl.run(None, h.experiment)
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(h.calls, ["A", "B"])  # A never repeated
        self.assertEqual(rep["sims_spent"], 3)
        self.assertTrue(rep["audit_chain_intact"])

    def test_blocked_clearance_resolves_then_b_runs(self):
        result, status, _ = FAULTS["BLOCKED"]
        h = Harness(result)
        first = h.run_fault()
        out = h.ctl.clear_blocked(blocked_record(first))
        self.assertEqual(out["status"], "PENDING")
        rep = h.ctl.run(None, h.experiment)
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(h.calls, ["A", "B"])

    def test_defect_clearance_and_resolve_stop_dispatcher(self):
        h = Harness({"status": "FAIL", "metric_value": 400,
                     "cost_sims": 1, "defects": []})
        first = h.run_fault()
        self.assertEqual(first["status"],
                         "DEFECT_INCONSISTENT_OBSERVATION")
        out = h.ctl.resolve_stop(defect_record(first))
        self.assertEqual(out["status"], "PENDING")
        rep = h.ctl.run(None, h.experiment)
        self.assertEqual(rep["status"], "VERIFIED_PASS")
        self.assertEqual(h.calls, ["A", "B"])

    def test_wrong_or_stale_clearance_refused_and_still_stopped(self):
        cases = []
        result, _, _ = FAULTS["requires_owner"]
        cases.append(("owner", result, owner_record,
                      lambda r: r.update(stop_id="stale-stop-id")))
        cases.append(("owner", result, owner_record,
                      lambda r: r["scope"].update(threshold=9999)))
        cases.append(("owner", result, owner_record,
                      lambda r: r["scope"].update(strategy="B")))
        cases.append(("owner", result, owner_record,
                      lambda r: r.update(authorized=1)))
        cases.append(("owner", result, owner_record,
                      lambda r: r.update(approved="yes")))
        cases.append(("owner", result, owner_record,
                      lambda r: r.update(authority="caller")))
        cases.append(("owner", result, owner_record,
                      lambda r: r.update(kind="blocked_clearance")))
        cases.append(("owner", result, owner_record,
                      lambda r: r.update(scope="all")))
        result2, _, _ = FAULTS["cost2"]
        cases.append(("ledger", result2, ledger_record,
                      lambda r: r.update(
                          acknowledged_charged_sims=1)))
        cases.append(("ledger", result2, ledger_record,
                      lambda r: r.update(charged_sims=1)))
        cases.append(("ledger", result2, ledger_record,
                      lambda r: r.update(
                          acknowledged_discrepancies=0)))
        result3, _, _ = FAULTS["BLOCKED"]
        cases.append(("blocked", result3, blocked_record,
                      lambda r: r.update(blocked_cleared=1)))
        cases.append(("blocked", result3, blocked_record,
                      lambda r: r.update(evidence="")))
        for name, result, builder, mutate in cases:
            with self.subTest(case=name, mutate=mutate):
                h = Harness(result)
                first = h.run_fault()
                rec = builder(first)
                mutate(rec)
                method = {"owner": h.ctl.approve_owner_gate,
                          "ledger": h.ctl.reconcile_ledger,
                          "blocked": h.ctl.clear_blocked}[name]
                with self.assertRaises(ValueError):
                    method(rec)
                rep = h.ctl.run(dict(PASSING), h.experiment)
                self.assertEqual(rep["status"], first["status"])
                self.assertEqual(h.calls, ["A"])
                self.assertEqual(h.verifier_calls, [])

    def test_wrong_method_for_stop_refused(self):
        result, _, _ = FAULTS["cost2"]
        h = Harness(result)
        first = h.run_fault()
        with self.assertRaises(ValueError):
            h.ctl.approve_owner_gate(owner_record(first))
        with self.assertRaises(ValueError):
            h.ctl.clear_blocked(blocked_record(first))
        rep = h.ctl.run(None, h.experiment)
        self.assertEqual(rep["status"], "DEFECT_LEDGER_DISCREPANCY")
        self.assertEqual(h.calls, ["A"])


class TestInterruptionStillHandled(unittest.TestCase):
    def test_interrupted_persists_then_ack_then_b(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            calls, vcalls = [], []

            def verifier(obs):
                vcalls.append(1)
                return {"passed": True, "method": "m"}

            def interrupting(s):
                calls.append(s["name"])
                raise KeyboardInterrupt

            ctl = RecoveryController(
                dict(GOAL), strategies=[strat("A"), strat("B")],
                max_sims=10, checkpoint_path=path, verifier=verifier)
            with self.assertRaises(KeyboardInterrupt):
                ctl.run(dict(INIT), interrupting)
            ctl2 = RecoveryController.resume(path, verifier=verifier)

            def experiment(s):
                calls.append(s["name"])
                return {"status": "OK", "metric_value": 400,
                        "cost_sims": 1, "defects": []}

            for obs in (None, dict(PASSING)):
                rep = ctl2.run(obs, experiment)
                self.assertEqual(rep["status"],
                                 "ESCALATED_INTERRUPTED_UNKNOWN")
            self.assertEqual(calls, ["A"])
            self.assertEqual(vcalls, [])
            ctl2.acknowledge_interrupted(actual_cost_sims=1)
            rep = ctl2.run(None, experiment)
            self.assertEqual(rep["status"], "VERIFIED_PASS")
            self.assertEqual(calls, ["A", "B"])

    def test_ack_overcost_becomes_persistent_ledger_stop(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            calls = []

            def interrupting(s):
                calls.append(s["name"])
                raise KeyboardInterrupt

            ctl = RecoveryController(
                dict(GOAL), strategies=[strat("A"), strat("B")],
                max_sims=10, checkpoint_path=path,
                verifier=lambda o: {"passed": True, "method": "m"})
            with self.assertRaises(KeyboardInterrupt):
                ctl.run(dict(INIT), interrupting)
            out = ctl.acknowledge_interrupted(actual_cost_sims=3)
            self.assertEqual(out["status"],
                             "DEFECT_LEDGER_DISCREPANCY")
            self.assertEqual(out["sims_spent"], 3)
            rep = ctl.run(dict(PASSING),
                          lambda s: calls.append(s["name"]) or
                          dict(PASSING, cost_sims=1))
            self.assertEqual(rep["status"],
                             "DEFECT_LEDGER_DISCREPANCY")
            self.assertEqual(calls, ["A"])
            ctl.reconcile_ledger(ledger_record(rep))
            rep2 = ctl.run(None, lambda s: calls.append(s["name"]) or
                           dict(PASSING, cost_sims=1))
            self.assertEqual(rep2["status"], "VERIFIED_PASS")
            self.assertEqual(calls, ["A", "B"])


class TestCleanControls(unittest.TestCase):
    def test_clean_path_and_terminal_pass_stable(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            h = Harness(None, checkpoint_path=path)
            h.fault_result = None
            rep = h.ctl.run(dict(INIT), h.experiment)
            self.assertEqual(rep["status"], "VERIFIED_PASS")
            self.assertEqual(h.calls, ["A"])
            self.assertEqual(len(h.verifier_calls), 1)
            # Terminal pass is stable: no re-verify, no dispatch.
            ctl = RecoveryController.resume(path, verifier=h.verifier)
            rep2 = ctl.run(None, h.experiment)
            self.assertEqual(rep2["status"], "VERIFIED_PASS")
            self.assertEqual(rep2["reason"], rep["reason"])
            self.assertEqual(h.calls, ["A"])
            self.assertEqual(len(h.verifier_calls), 1)

    def test_clean_resume_continues_without_repeating(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ckpt.json")
            values = {"A": 800.0, "B": 650.0, "C": 300.0}
            calls = []

            def experiment(s):
                calls.append(s["name"])
                v = values[s["name"]]
                return {"status": "FAIL" if v > 500 else "OK",
                        "metric_value": v, "cost_sims": 1,
                        "defects": [] if v <= 500 else ["still failing"]}

            ctl = RecoveryController(
                dict(GOAL), strategies=[strat(n) for n in values],
                max_experiments=1, max_sims=10, checkpoint_path=path,
                verifier=lambda o: {"passed": True, "method": "r"})
            first = ctl.run(dict(INIT), experiment)
            self.assertEqual(first["status"], "ESCALATED_BUDGET")
            ctl2 = RecoveryController.resume(
                path, verifier=lambda o: {"passed": True,
                                          "method": "r"})
            ctl2.max_experiments = 6
            rep = ctl2.run(None, experiment)
            self.assertEqual(rep["status"], "VERIFIED_PASS")
            self.assertEqual(calls, ["A", "B", "C"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
