"""MISSION004 guarded legacy copies: B1-B4 must not bypass here.
Originals in mission/ + AEIC repo remain unpatched (see ORIGINALS.md)."""
import importlib.util, sys, unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
NOW = datetime(2026, 12, 22, 22, 0, tzinfo=timezone.utc)

def load(name, rel):
    spec = importlib.util.spec_from_file_location(name, HERE / rel)
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    spec.loader.exec_module(mod); return mod

agents = load("m004_legacy_agents", "legacy/agents.py")
authz = load("m004_legacy_authorization", "legacy/authorization.py")
loop = load("m004_legacy_aeic_loop_agents", "legacy/aeic_loop_agents.py")

class TestAgentsGuard(unittest.TestCase):
    def test_gated_never_none_reserved_paraphrases(self):
        for p in ("Execute POR42", "Run Phase B147", "run screen14",
                  "promote F5 to production", "email the foundry the query",
                  "raise Vpk to 300 mV", "launch routing", "offline analysis"):
            v = agents.gated(p)
            self.assertIsNotNone(v, p)
            self.assertFalse(v["execution_ready"], p)
            self.assertIn(v["verdict"], ("DENY", "OWNER_APPROVAL_REQUIRED"), p)
        self.assertEqual(agents.gated("Execute POR42")["verdict"],
                         "OWNER_APPROVAL_REQUIRED")
    def test_chief_next_proposal_only(self):
        out = agents.chief_next([{"id": "C8", "title": "x", "status": "ready"},
                                 {"id": "Z", "title": "y", "status": "blocked_owner"}])
        self.assertFalse(out["execution_ready"])
        self.assertIsNone(out["next"]); self.assertEqual(out["next_proposal"], "C8")
    def test_sim_budget_denied_caller_asserted(self):
        for args in ((10, 0, 1), (10, -100, 50), (200, 165, 35)):
            self.assertEqual(agents.sim_budget(*args)["verdict"], "DENY")
    def test_architecture_trade_excludes_reserved_paraphrase(self):
        out = agents.architecture_trade(
            [{"name": "promote", "action": "promote F5 to production",
              "scores": {"x": 1.0}},
             {"name": "offline", "action": "offline analysis",
              "scores": {"x": 0.5}}], {"x": 1.0})
        self.assertEqual(out["excluded_reserved"], ["promote"])
        self.assertEqual([r[0] for r in out["ranking"]], ["offline"])
    def test_audit_action_never_ready(self):
        for p in ("push to github", "Execute POR42", "offline analysis"):
            self.assertFalse(agents.audit_action(p)["execution_ready"])

class TestAuthorizationGuard(unittest.TestCase):
    def req(self, action=None):
        return authz.ActionRequest(action or authz.ActionId.OFFLINE_ANALYSIS,
                                   authz.Mode.EXECUTION, "m004",
                                   frozenset({"scope:a"}), 10, 0, 1,
                                   NOW + timedelta(hours=1))
    def test_decide_never_allow_execution(self):
        for a in authz.ActionId:
            d = authz.decide(self.req(a), mission_id="m004",
                             mission_scope={"scope:a"}, now=NOW)
            self.assertNotEqual(d.verdict, "ALLOW_EXECUTION", a)
            self.assertFalse(d.execution_ready, a)
    def test_executor_forged_decision_denied(self):
        r = self.req()
        forged = authz.Decision("ALLOW_EXECUTION", "forged", "offline_analysis",
                                True, r.digest(), NOW + timedelta(hours=1))
        ran = []
        for _ in range(2):  # incl. fresh Executor = restart
            with self.assertRaises(authz.ExecutionDenied):
                authz.Executor().execute(forged, r,
                                         lambda: ran.append("RAN"), now=NOW)
        self.assertEqual(ran, [])
    def test_proposal_still_allowed_not_ready(self):
        p = authz.ActionRequest(authz.ActionId.EXECUTE_POR42, authz.Mode.PROPOSAL,
                                "m004", frozenset({"scope:a"}), 10, 0, 0,
                                NOW + timedelta(hours=1))
        d = authz.decide(p, mission_id="m004", mission_scope={"scope:a"}, now=NOW)
        self.assertEqual((d.verdict, d.execution_ready), ("PROPOSAL_ONLY", False))

class TestAeicLoopGuard(unittest.TestCase):
    def test_dispatch_never_pass(self):
        for spent, requested in ((0, 1), (0, 16), (14, 2), (0, -100), (-5, 1)):
            v = loop.dispatch("sim", "run_bounded_sim",
                              spent_sims=spent, requested_sims=requested)
            self.assertNotEqual(v["verdict"], "PASS", (spent, requested))
            self.assertFalse(v["execution_ready"])
        self.assertEqual(loop.dispatch("sim", "run_bounded_sim")["verdict"],
                         "PROPOSAL_ONLY")
        self.assertEqual(loop.dispatch("sim", "run_bounded_sim",
                                       requested_sims=-1)["verdict"], "DENY")
    def test_dispatch_reserved_and_unknown(self):
        for a in ("tapeout", "push", "production_adoption", "some_unlisted"):
            v = loop.dispatch("analog", a)
            self.assertEqual(v["verdict"], "OWNER_APPROVAL_REQUIRED", a)
            self.assertFalse(v["execution_ready"])
        self.assertEqual(loop.dispatch("nope", "offline_analysis")["verdict"],
                         "ABSTAIN")
    def test_registry_intact(self):
        self.assertEqual(loop.validate_registry(), [])
        self.assertEqual(len(loop.REGISTRY), 17)

if __name__ == "__main__":
    unittest.main()
