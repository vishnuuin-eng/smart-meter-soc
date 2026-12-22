"""MISSION005: promoted live paths -- mutation/restart/replay/budget.

Imports execution_control from its LIVE promoted location, not mission004.
Stub tools only; no reserved execution."""
import hashlib, importlib.util, json, sqlite3, sys, tempfile, unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parent.parent
MISSION = REC / "mission"
NOW = datetime(2026, 12, 22, 22, 0, tzinfo=timezone.utc)

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    spec.loader.exec_module(mod); return mod

EC = load("m005_live_ec", MISSION / "continuous-autonomous002-auth/execution_control.py")
AGENTS = load("m005_live_agents2", MISSION / "continuous-autonomous-agents/agents.py")
AUTHZ = load("m005_live_authz2", MISSION / "continuous-autonomous002-auth/authorization.py")
LOOP_AGENTS = load("m005_live_loop2",
                   MISSION / "continuous-autonomous002-aeic-loop/aeic_loop/agents.py")

def stub(x=1):
    return x + 1

class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.tmp.name) / "store.sqlite"
        self.artifact = Path(self.tmp.name) / "artifact.bin"
        self.artifact.write_bytes(b"artifact-v1")
        self.ctl = self.open()
        self.binding = self.ctl.register_tool(
            "stub", stub, allowed_actions={EC.ActionId.OFFLINE_ANALYSIS},
            artifact_path=self.artifact)
    def open(self, caps=None, scope={"scope:a", "scope:b"}):
        return EC.ExecutionControl(
            self.store, mission_id="m005", mission_scope=scope,
            routine_budget_caps=caps if caps is not None
            else {EC.ActionId.OFFLINE_ANALYSIS: 3})
    def tearDown(self):
        try: self.ctl.close()
        except Exception: pass
        self.tmp.cleanup()
    def req(self, **kw):
        base = dict(action_id=EC.ActionId.OFFLINE_ANALYSIS, mode=EC.Mode.EXECUTION,
                    mission_id="m005", scope=frozenset({"scope:a"}), budget_cap=3,
                    budget_requested=1, expires_at=NOW + timedelta(hours=2),
                    tool_id="stub",
                    tool_fingerprint=self.binding["tool_fingerprint"],
                    artifact_sha256=self.binding["artifact_sha256"],
                    args=(("x", 1),))
        return EC.ActionRequest(**{**base, **kw})
    def denied(self, req, now=NOW, auths=(), ctl=None):
        with self.assertRaises(EC.ExecutionDenied) as cm:
            (ctl or self.ctl).dispatch(req, now=now, authorizations=auths)
        return cm.exception.reason

class TestLiveLegacyRetired(unittest.TestCase):
    def test_all_live_copies_guarded_and_ec_identical(self):
        groups = {
            "agents": ["continuous-autonomous-agents/agents.py"],
            "authorization": ["continuous-autonomous-agents/authorization.py",
                              "continuous-autonomous002-auth/authorization.py",
                              "continuous-autonomous002-auth/aeic_portable/authorization.py"],
            "loop_agents": ["continuous-autonomous002-aeic-loop/aeic_loop/agents.py",
                            "continuous-autonomous002-aeic-loop/aeic_portable/aeic_loop/agents.py"],
            "execution_control": [
                "continuous-autonomous-agents/execution_control.py",
                "continuous-autonomous002-auth/execution_control.py",
                "continuous-autonomous002-auth/aeic_portable/execution_control.py",
                "continuous-autonomous002-aeic-loop/aeic_loop/execution_control.py",
                "continuous-autonomous002-aeic-loop/aeic_portable/aeic_loop/execution_control.py"]}
        for name, rels in groups.items():
            hashes = {hashlib.sha256((MISSION / r).read_bytes()).hexdigest() for r in rels}
            self.assertEqual(len(hashes), 1, (name, hashes))
            for r in rels:
                self.assertIn(b"MISSION005 PROMOTED", (MISSION / r).read_bytes()[:400], r)
    def test_legacy_surfaces_never_authorize(self):
        for p in ("Execute POR42", "Run Phase B147", "run screen14",
                  "promote F5 to production", "offline analysis"):
            v = AGENTS.gated(p)
            self.assertIsNotNone(v); self.assertFalse(v["execution_ready"])
        self.assertIsNone(AGENTS.chief_next(
            [{"id": "C8", "status": "ready"}])["next"])
        self.assertEqual(AGENTS.sim_budget(10, -100, 50)["verdict"], "DENY")
        self.assertEqual(LOOP_AGENTS.dispatch(
            "sim", "run_bounded_sim", spent_sims=0, requested_sims=16)["verdict"],
            "PROPOSAL_ONLY")
        self.assertEqual(LOOP_AGENTS.dispatch(
            "sim", "run_bounded_sim", spent_sims=0, requested_sims=-1)["verdict"], "DENY")
    def test_loop_and_kpi_use_typed_or_proposal(self):
        for rel in ("continuous-autonomous002-aeic-loop/aeic_loop/loop.py",
                    "continuous-autonomous002-aeic-loop/aeic_portable/aeic_loop/loop.py"):
            src = (MISSION / rel).read_text()
            self.assertIn("ExecutionControl", src); self.assertIn("ctl.dispatch", src)
            self.assertNotIn('gate["verdict"] == "PASS"', src)
            self.assertNotIn("sim0, status0 = run_ngspice(", src)
        kpi = (MISSION / "continuous-autonomous-agents/kpi.py").read_text()
        self.assertIn("next_proposal", kpi)
        self.assertNotIn("chief_next']['next']", kpi)

class TestRestartReplayBudget(Base):
    def test_replay_denied_after_restart_budget_durable(self):
        r = self.req()
        self.assertEqual(self.ctl.dispatch(r, now=NOW)["result"], 2)
        self.ctl.close()
        self.ctl = self.open()
        self.binding = self.ctl.register_tool(
            "stub", stub, allowed_actions={EC.ActionId.OFFLINE_ANALYSIS},
            artifact_path=self.artifact)
        self.assertIn("replay", self.denied(r))
        # budget: 1 spent of ceiling 3; 2 more distinct ok, 4th denied
        self.ctl.dispatch(self.req(args=(("x", 2),)), now=NOW)
        self.ctl.dispatch(self.req(args=(("x", 3),)), now=NOW)
        self.assertIn("budget", self.denied(self.req(args=(("x", 4),))))
    def test_cap_escalation_and_scope_reset_denied(self):
        self.assertIn("ceiling", self.denied(self.req(budget_cap=1000000)))
        self.ctl.dispatch(self.req(budget_requested=3), now=NOW)
        # different scope, same mission:action key -> no fresh budget
        self.assertIn("budget", self.denied(
            self.req(scope=frozenset({"scope:b"}), args=(("x", 9),))))
    def test_no_ceiling_denies_and_second_instance_denies(self):
        self.ctl.close()
        self.ctl = self.open(caps={})
        self.binding = self.ctl.register_tool(
            "stub", stub, allowed_actions={EC.ActionId.OFFLINE_ANALYSIS},
            artifact_path=self.artifact)
        self.assertIn("ceiling", self.denied(self.req()))
        with self.assertRaises(EC.ExecutionDenied):
            self.open()

class TestMutation(Base):
    def test_reserved_without_record_and_tool_action_mismatch(self):
        # denied before owner-record check: tool not allowed for POR42
        self.assertIn("tool_not_authorized", self.denied(
            self.req(action_id=EC.ActionId.EXECUTE_POR42)))
        self.assertIn("tool_not_authorized", self.denied(
            self.req(action_id=EC.ActionId.ROUTINE_SIMULATION)))
    def test_tampered_and_unbound_owner_record_denied(self):
        rec = EC.issue("A1", EC.ActionId.EXECUTE_POR42, "m005", {"scope:a"}, 3,
                       NOW - timedelta(hours=1), NOW + timedelta(days=1),
                       bound_tool_id="stub",
                       bound_artifact_sha256=self.binding["artifact_sha256"])
        r = self.req(action_id=EC.ActionId.EXECUTE_POR42, authorization_id="A1")
        # tool not allowed for POR42 even with valid record
        self.assertIn("tool_not_authorized", self.denied(r, auths=[rec]))
        tampered = replace(rec, budget_cap=9999)
        self.assertFalse(tampered.verify())
        self.assertIn("tool_not_authorized", self.denied(r, auths=[tampered]))
    def test_artifact_mutation_and_reregistration_denied(self):
        self.artifact.write_bytes(b"artifact-v2-mutated")
        self.assertIn("artifact", self.denied(self.req()))
        with self.assertRaises(EC.ExecutionDenied):
            self.ctl.register_tool("stub", stub,
                                   allowed_actions={EC.ActionId.OFFLINE_ANALYSIS},
                                   artifact_path=self.artifact)
    def test_closure_substitution_denied(self):
        k = 1
        def closure_tool(x=1):
            return x + k
        b = self.ctl.register_tool("closure", closure_tool,
                                   allowed_actions={EC.ActionId.OFFLINE_ANALYSIS},
                                   artifact_path=self.artifact)
        k = 1000  # mutate captured scalar after registration
        r = self.req(tool_id="closure", tool_fingerprint=b["tool_fingerprint"],
                     artifact_sha256=b["artifact_sha256"])
        self.assertIn("mutated", self.denied(r))
    def test_duplicate_args_and_backdated_denied(self):
        self.assertTrue(self.denied(self.req(args=(("x", 1), ("x", 500)))))
        self.ctl.dispatch(self.req(), now=NOW + timedelta(hours=1))
        self.assertIn("backdated", self.denied(
            self.req(args=(("x", 7),)), now=NOW))
    def test_row_deletion_and_mirror_truncation_fail_closed(self):
        self.ctl.dispatch(self.req(), now=NOW)
        self.ctl.close()
        db = sqlite3.connect(str(self.store))
        db.execute("DELETE FROM reservations"); db.commit(); db.close()
        with self.assertRaises(EC.ExecutionDenied):
            self.ctl = self.open()
        # restore-ish: fresh store, truncate mirror after a dispatch
        self.store = Path(self.tmp.name) / "s2.sqlite"
        self.ctl = self.open()
        self.binding = self.ctl.register_tool(
            "stub", stub, allowed_actions={EC.ActionId.OFFLINE_ANALYSIS},
            artifact_path=self.artifact)
        self.ctl.dispatch(self.req(), now=NOW)
        self.ctl.close()
        Path(str(self.store) + ".events.jsonl").write_text("")
        with self.assertRaises(EC.ExecutionDenied):
            self.ctl = self.open()

if __name__ == "__main__":
    unittest.main(verbosity=2)
