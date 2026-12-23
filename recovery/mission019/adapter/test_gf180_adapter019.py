#!/usr/bin/env python3
"""Mission019 adapter tests (counting fakes, subprocess crash, 0 sims).
Run: python3 -m unittest test_gf180_adapter019 -v"""
import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "controller"))
sys.path.insert(0, str(HERE))          # 019 adapter wins over frozen 018
sys.path.append(str(HERE.parent.parent / "mission018" / "adapter"))
import gf180_adapter as ga
from gf180_adapter import GF180Adapter, CountingFakeLauncher, AdapterRefusal
import test_gf180_adapter as t018   # frozen request()/good_result() fixtures
request, good_result = t018.request, t018.good_result

PASS_VERIFIER = lambda req, res: {"passed": True,
                                  "method": "independent D recompute"}


def adapter(fake, **kw):
    kw.setdefault("gate_checker", lambda: "cleared")
    kw.setdefault("independent_verifier", PASS_VERIFIER)
    return GF180Adapter(fake, **kw)


class TestProbe019Fixed(unittest.TestCase):
    def test_mutated_results_decisively_rejected(self):
        import recovery_controller as rc
        mutations = {}
        r = good_result(metric_value=400.0)
        r["measurement"] = {"id": "D_pair_mean", "unit": "mV"}
        mutations["mV"] = r
        mutations["provenance_None"] = good_result(metric_value=400.0,
                                                   provenance=None)
        mutations["verifier_None"] = good_result(metric_value=400.0,
                                                 verifier=None)
        r = good_result(metric_value=400.0)
        r["verifier"] = {**r["verifier"], "passed": False}
        mutations["verifier_False"] = r
        for name, result in mutations.items():
            with self.subTest(name=name):
                # No independent verifier: producer evidence cannot qualify.
                fake = CountingFakeLauncher([copy.deepcopy(result)])
                ad = GF180Adapter(fake, gate_checker=lambda: "cleared")
                self.assertEqual(
                    ad.qualify(request(), copy.deepcopy(result))["status"],
                    "NOT_QUALIFIED")
                obs = ad.launch(request())
                self.assertEqual(obs["status"], "FAIL")
                self.assertTrue(obs["defects"])
                self.assertIs(obs["measurement_valid"], False)
                self.assertEqual(obs["cost_sims"], 1)
                ctl = rc.RecoveryController(
                    {"metric": "absD_uv", "direction": "le",
                     "threshold": 500},
                    strategies=[{"name": "A", "params": {}, "cost_sims": 1}],
                    max_sims=4, verifier=lambda o: {
                        "passed": True, "method": "always-True outer"})
                rep = ctl.run(
                    {"status": "FAIL", "metric_value": 715,
                     "defects": ["settling D error exceeds 500uV gate"]},
                    lambda s: obs)
                self.assertNotIn(rep["status"],
                                 ("VERIFIED_PASS", "UNVERIFIED_PASS"))

    def test_contradictory_permission_unknown_gate_refused(self):
        fake = CountingFakeLauncher([good_result()])
        ad = adapter(fake, gate_checker=lambda: None)
        req = request(permission={"disposition": "pending"},
                      permission_disposition="cleared",
                      requires_owner_approval=True)
        with self.assertRaises(AdapterRefusal):
            ad.launch(req)
        self.assertEqual((fake.calls, ad.spent), (0, 0))


class TestPermissionAndGate(unittest.TestCase):
    def test_contradictions_and_flags_anywhere_refuse_before_spend(self):
        variants = [
            request(permission={"disposition": "cleared"},
                    permission_disposition="pending"),
            request(permission={"disposition": "pending"},
                    permission_disposition="cleared"),
            request(requires_owner_approval=True),
            request(permission={"disposition": "cleared",
                                "requires_owner_approval": True}),
            request(nested={"deep": [{"requires_owner_approval": True}]}),
            request(pending_permissions=["foundry"]),
            request(reserved_gates=["x"]), request(owner_gates=["x"]),
            request(permissions_cleared=False),
            request(permission_status="PENDING"),
            request(permission={"disposition": "cleared"},
                    permission_disposition="cleared",
                    requires_owner_approval="yes"),
        ]
        for req in variants:
            fake = CountingFakeLauncher([good_result()])
            ad = adapter(fake)
            self.assertTrue(ad.validate_request(req), req)
            with self.assertRaises(AdapterRefusal):
                ad.launch(req)
            self.assertEqual((fake.calls, ad.spent), (0, 0))
        # Agreeing cleared fields are fine.
        fake = CountingFakeLauncher([good_result()])
        obs = adapter(fake).launch(request(
            permission_disposition="cleared", requires_owner_approval=False))
        self.assertEqual(obs["status"], "OK")

    def test_result_flags_disqualify(self):
        for over in ({"requires_owner_approval": True},
                     {"pending_permissions": ["x"]},
                     {"permission_disposition": "pending"}):
            res = good_result(**over)
            v = adapter(CountingFakeLauncher()).qualify(request(), res)
            self.assertEqual(v["status"], "NOT_QUALIFIED", over)
            self.assertIs(v["measurement_valid"], False)

    def test_gate_only_explicit_cleared(self):
        for gate in (lambda: None, lambda: [], lambda: False,
                     lambda: "blocked", lambda: 1, lambda: ["x"],
                     lambda: {"cleared": True}):
            fake = CountingFakeLauncher([good_result()])
            ad = adapter(fake, gate_checker=gate)
            with self.assertRaises(AdapterRefusal):
                ad.launch(request())
            self.assertEqual((fake.calls, ad.spent), (0, 0))
        for gate in (lambda: True, lambda: "cleared"):
            fake = CountingFakeLauncher([good_result()])
            self.assertEqual(adapter(fake, gate_checker=gate)
                             .launch(request())["status"], "OK")

    def test_no_gate_checker_refuses_unless_test_mode(self):
        fake = CountingFakeLauncher([good_result()])
        ad = GF180Adapter(fake, independent_verifier=PASS_VERIFIER)
        with self.assertRaises(AdapterRefusal) as cm:
            ad.launch(request())
        self.assertIn("test_mode", str(cm.exception))
        self.assertEqual((fake.calls, ad.spent), (0, 0))
        fake2 = CountingFakeLauncher([good_result()])
        ad2 = GF180Adapter(fake2, test_mode=True,
                           independent_verifier=PASS_VERIFIER)
        self.assertEqual(ad2.launch(request())["status"], "OK")


class TestQualification(unittest.TestCase):
    def test_independent_verifier_required_and_bound(self):
        # Producer module/hash/Boolean alone: fixture scope, no qualify.
        ad = GF180Adapter(CountingFakeLauncher(),
                          gate_checker=lambda: "cleared")
        v = ad.qualify(request(), good_result())
        self.assertEqual(v["status"], "NOT_QUALIFIED")
        self.assertIs(v["measurement_valid"], False)
        # Independently selected verifier on exact evidence qualifies,
        # even with no producer verifier dict at all.
        seen = {}
        def verifier(req, res):
            seen["req"], seen["res"] = req, res
            return {"passed": True, "method": "recompute from raw"}
        ad2 = adapter(CountingFakeLauncher(), independent_verifier=verifier)
        v = ad2.qualify(request(), good_result(verifier=None))
        self.assertEqual(v["status"], "QUALIFIED_SCREEN")
        self.assertEqual(seen["res"]["metric_value"], -450.0)
        self.assertEqual(v["independent_verifier"]["evidence_hash"],
                         v["evidence_hash"])
        # Malformed / raising / unbound verifier decisions never qualify.
        for bad in (lambda r, s: True,
                    lambda r, s: {"passed": "yes", "method": "m"},
                    lambda r, s: {"passed": True},
                    lambda r, s: {"passed": True, "method": "m",
                                  "evidence_hash": "0" * 64},
                    lambda r, s: 1 / 0):
            v = adapter(CountingFakeLauncher(),
                        independent_verifier=bad).qualify(
                            request(), good_result())
            self.assertEqual(v["status"], "NOT_QUALIFIED")
            self.assertIs(v["measurement_valid"], False)

    def test_valid_measured_failure_vs_broken(self):
        # |D| > gate, both signs: valid failure, signed D preserved,
        # controller-facing metric is |D|.
        for d in (600.0, -600.0):
            fake = CountingFakeLauncher([good_result(metric_value=d)])
            obs = adapter(fake).launch(request())
            self.assertEqual(obs["status"], "FAIL")
            self.assertIs(obs["measurement_valid"], True)
            self.assertEqual(obs["signed_metric_value"], d)
            self.assertEqual(obs["metric_value"], 600.0)
            self.assertTrue(any("gate" in x for x in obs["defects"]))
            self.assertEqual(obs["cost_sims"], 1)
        # Verifier rejection on complete evidence: valid failure.
        ad = adapter(CountingFakeLauncher(),
                     independent_verifier=lambda r, s: {
                         "passed": False, "method": "recompute"})
        v = ad.qualify(request(), good_result(metric_value=400.0,
                                              verifier=None))
        self.assertEqual(v["status"], "NOT_QUALIFIED")
        self.assertIs(v["measurement_valid"], True)
        self.assertTrue(any("rejected" in x for x in v["errors"]))
        # Broken: bad unit / rc / incomplete / NaN.
        for over in ({"measurement": {"id": "D_pair_mean", "unit": "mV"}},
                     {"rc": 1}, {"evidence_complete": None},
                     {"metric_value": float("nan")},
                     {"provenance": None}):
            v = adapter(CountingFakeLauncher()).qualify(
                request(), good_result(**over))
            self.assertIs(v["measurement_valid"], False, over)
            self.assertEqual(v["status"], "NOT_QUALIFIED")

    def test_observation_reflects_result(self):
        res = good_result(evidence_complete=False,
                          permission={"disposition": "pending"})
        fake = CountingFakeLauncher([res])
        obs = adapter(fake).launch(request())
        self.assertEqual(obs["status"], "FAIL")
        self.assertIs(obs["evidence_complete"], False)
        self.assertIs(obs["permissions_cleared"], False)
        self.assertEqual(obs["permission_status"], "BLOCKED")
        self.assertTrue(obs["launch_id"])
        self.assertEqual(obs["adapter"]["launch_id"], obs["launch_id"])


class TestBudgetAndRestart(unittest.TestCase):
    def test_exact_budget_failed_counts_refusal_no_spend(self):
        fake = CountingFakeLauncher([RuntimeError("died"),
                                     {"rc": 3, "metric_value": None}])
        ad = adapter(fake, max_launches=2)
        self.assertEqual(ad.launch(request())["status"], "FAIL")
        obs = ad.launch(request(name="retry"))
        self.assertEqual(obs["status"], "FAIL")
        self.assertEqual((fake.calls, ad.spent, ad.remaining), (2, 2, 0))
        with self.assertRaises(AdapterRefusal):
            ad.launch(request(name="third"))
        self.assertEqual(fake.calls, 2)

    def test_duplicate_launch_id_refused(self):
        fake = CountingFakeLauncher([good_result(), good_result()])
        ad = adapter(fake)
        ad.launch(request(launch_id="L1"))
        with self.assertRaises(AdapterRefusal) as cm:
            ad.launch(request(name="again", launch_id="L1"))
        self.assertIn("duplicate launch_id", str(cm.exception))
        self.assertEqual((fake.calls, ad.spent), (1, 1))
        ad.launch(request(name="retry-new-id", launch_id="L2"))
        self.assertEqual(ad.spent, 2)

    def test_stale_writer_refused(self):
        with tempfile.TemporaryDirectory() as td:
            state = str(Path(td) / "s.json")
            fake = CountingFakeLauncher([good_result(), good_result()])
            a1 = adapter(fake, state_path=state)
            a2 = adapter(CountingFakeLauncher([good_result()]),
                         state_path=state)
            a1.launch(request())
            with self.assertRaises(AdapterRefusal) as cm:
                a2.launch(request(name="stale"))
            self.assertIn("stale", str(cm.exception))
            self.assertEqual(a2.spent, 0)
            a1.launch(request(name="fresh-writer-continues"))
            self.assertEqual(a1.spent, 2)

    def test_keyboard_interrupt_scoped_reconciliation(self):
        fake = CountingFakeLauncher([KeyboardInterrupt(), good_result()])
        ad = adapter(fake)
        with self.assertRaises(KeyboardInterrupt):
            ad.launch(request())
        self.assertTrue(ad.pending_interrupted)
        self.assertEqual(ad.spent, 1)
        launch_id = ad.ledger[-1]["launch_id"]
        with self.assertRaises(AdapterRefusal):   # unscoped
            ad.acknowledge_interrupted()
        with self.assertRaises(AdapterRefusal):   # wrong scope
            ad.acknowledge_interrupted(launch_id="nope")
        with self.assertRaises(AdapterRefusal):   # blocked meanwhile
            ad.launch(request(name="blocked"))
        self.assertEqual(fake.calls, 1)
        ad.acknowledge_interrupted(launch_id=launch_id)
        self.assertFalse(ad.pending_interrupted)
        self.assertEqual(ad.launch(request(name="after"))["status"], "OK")
        self.assertEqual(ad.spent, 2)

    def test_restart_derives_pending_from_launched_entry(self):
        # Crafted state: LAUNCHED entry, stored flag False (crash shape).
        ad = adapter(CountingFakeLauncher())
        state = ad.state_dict()
        state["ledger"] = [{"n": 1, "name": "x", "status": "LAUNCHED",
                            "launch_id": "crash-1"}]
        state["spent"] = 1
        state["pending_interrupted"] = False
        body = {k: v for k, v in state.items() if k != "checksum"}
        state["checksum"] = ga._hash_obj(body)
        fake = CountingFakeLauncher([good_result()])
        ad2 = GF180Adapter.from_state(
            fake, state, gate_checker=lambda: "cleared",
            independent_verifier=PASS_VERIFIER)
        self.assertTrue(ad2.pending_interrupted)
        self.assertEqual(ad2.spent, 1)            # debit preserved
        with self.assertRaises(AdapterRefusal):
            ad2.launch(request())
        self.assertEqual(fake.calls, 0)
        ad2.acknowledge_interrupted(record={
            "launch_id": "crash-1", "reconciled": True,
            "actual_launches": 1})
        self.assertEqual(ad2.launch(request())["status"], "OK")
        self.assertEqual(ad2.spent, 2)

    def test_abrupt_child_exit_then_restart_blocked(self):
        with tempfile.TemporaryDirectory() as td:
            state = str(Path(td) / "s.json")
            child = (
                "import os, sys\n"
                f"sys.path.insert(0, {str(HERE)!r})\n"
                f"sys.path.insert(0, {str(HERE.parent.parent / 'mission018' / 'adapter')!r})\n"
                "from gf180_adapter import GF180Adapter\n"
                "from test_gf180_adapter import request\n"
                "ad = GF180Adapter(lambda req: os._exit(73), "
                "gate_checker=lambda: 'cleared', "
                f"state_path={state!r})\n"
                "ad.launch(request())\n")
            proc = subprocess.run([sys.executable, "-c", child],
                                  capture_output=True, text=True)
            self.assertEqual(proc.returncode, 73, proc.stderr)
            raw = json.loads(Path(state).read_text())
            self.assertEqual(raw["ledger"][0]["status"], "LAUNCHED")
            fake = CountingFakeLauncher([good_result()])
            ad = adapter(fake, state_path=state)
            self.assertTrue(ad.pending_interrupted)
            self.assertEqual(ad.spent, 1)
            with self.assertRaises(AdapterRefusal):
                ad.launch(request(name="relaunch"))
            self.assertEqual((fake.calls, ad.spent), (0, 1))
            ad.acknowledge_interrupted(
                launch_id=ad.ledger[-1]["launch_id"])
            self.assertEqual(ad.launch(request(name="ok"))["status"], "OK")
            self.assertEqual(ad.spent, 2)

    def test_state_atomic_and_tamper_refused(self):
        with tempfile.TemporaryDirectory() as td:
            state = Path(td) / "s.json"
            ad = adapter(CountingFakeLauncher([good_result()]),
                         state_path=str(state))
            ad.launch(request())
            self.assertEqual(list(Path(td).glob("*.tmp.*")), [])
            raw = json.loads(state.read_text())
            raw["spent"] = 0
            state.write_text(json.dumps(raw))
            with self.assertRaises(AdapterRefusal):
                adapter(CountingFakeLauncher(), state_path=str(state))


if __name__ == "__main__":
    unittest.main(verbosity=2)
