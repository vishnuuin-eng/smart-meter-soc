"""MISSION003-A execution-control tests. Reserved-path test uses a
harmless in-process stub only -- NO live reserved execution."""
import tempfile, threading, unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import execution_control as ec

NOW = datetime(2026, 12, 22, 22, 0, tzinfo=timezone.utc)
H = timedelta(hours=1)

def stub_tool(x=1): return x + 1
def other_tool(x=1): return x + 999
def boom_tool(x=1): raise RuntimeError("simulated crash")

class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.store = Path(self.dir.name) / "control.db"
        self.artifact = Path(self.dir.name) / "artifact.bin"
        self.artifact.write_bytes(b"artifact-v1")
        self.ctl = self.new_ctl()
        self.reg = self.ctl.register_tool("stub", stub_tool, artifact_path=self.artifact)
    def tearDown(self):
        self.ctl.close(); self.dir.cleanup()
    def new_ctl(self):
        return ec.ExecutionControl(self.store, mission_id="m003", mission_scope={"scope:a"})
    def req(self, **kw):
        d = dict(action_id=ec.ActionId.OFFLINE_ANALYSIS, mode=ec.Mode.EXECUTION,
                 mission_id="m003", scope=frozenset({"scope:a"}), budget_cap=10,
                 budget_requested=1, expires_at=NOW + H, tool_id="stub",
                 tool_fingerprint=self.reg["tool_fingerprint"],
                 artifact_sha256=self.reg["artifact_sha256"], args=(("x", 1),))
        d.update(kw); return ec.ActionRequest(**d)
    def denied(self, req, needle, **kw):
        with self.assertRaises(ec.ExecutionDenied) as cm:
            self.ctl.dispatch(req, now=kw.pop("now", NOW), **kw)
        self.assertIn(needle, cm.exception.reason)

class TestDispatch(Base):
    def test_routine_executes_bound_tool_and_args(self):
        out = self.ctl.dispatch(self.req(), now=NOW)
        self.assertEqual(out["result"], 2); self.assertEqual(out["verdict"], "EXECUTED")
        self.assertTrue(self.ctl.verify_event_chain()["valid"])
    def test_proposal_never_executes(self):
        p = self.req(mode=ec.Mode.PROPOSAL)
        self.assertFalse(self.ctl.propose(p, now=NOW)["execution_ready"])
        self.denied(p, "proposal_is_not_execution")
        self.denied(self.req(mode=ec.Mode.PROPOSAL, claims_execution_ready=True),
                    "proposal_is_not_execution")
    def test_reserved_without_record_denied_all(self):
        for a in ec.RESERVED:
            self.denied(self.req(action_id=a), "reserved_action_without")
    def test_reserved_with_owner_record_stub_only(self):
        rec = ec.issue("auth1", ec.ActionId.EXECUTE_POR42, "m003", {"scope:a"},
                       10, NOW - H, NOW + 2 * H)
        out = self.ctl.dispatch(self.req(action_id=ec.ActionId.EXECUTE_POR42,
                                         authorization_id="auth1"),
                                now=NOW, authorizations=[rec])
        self.assertEqual(out["result"], 2)  # stub; no live POR42
    def test_reserved_tampered_and_wrong_issuer_and_expired_record(self):
        rec = ec.issue("auth1", ec.ActionId.EXECUTE_POR42, "m003", {"scope:a"},
                       10, NOW - H, NOW + 2 * H)
        r = self.req(action_id=ec.ActionId.EXECUTE_POR42, authorization_id="auth1")
        self.denied(r, "chain_invalid", authorizations=[replace(rec, budget_cap=999)])
        bad = ec.issue("auth1", ec.ActionId.EXECUTE_POR42, "m003", {"scope:a"},
                       10, NOW - H, NOW + 2 * H, issuer="agent")
        self.denied(r, "issuer_not_owner", authorizations=[bad])
        old = ec.issue("auth1", ec.ActionId.EXECUTE_POR42, "m003", {"scope:a"},
                       10, NOW - 3 * H, NOW - H)
        self.denied(r, "stale_authorization", authorizations=[old])
    def test_unknown_invalid(self):
        self.denied(self.req(action_id="execute_por42"), "unknown_action_id")
        self.denied(self.req(action_id=None), "unknown_action_id")
        self.denied(self.req(mode="execution"), "invalid_mode")
        self.denied(self.req(tool_id="nope"), "unknown_or_unregistered_tool")
        self.denied(self.req(scope=frozenset({"scope:evil"})), "scope_outside_mission")
        self.denied(self.req(mission_id="other"), "mission_scope_mismatch")
        self.denied(self.req(budget_requested=True), "invalid_budget_type")
        self.denied(self.req(budget_requested=0), "positive_budget")
        self.denied(self.req(expires_at=datetime(2026, 12, 22, 23, 0)), "naive_timestamp")
        self.assertEqual(ec.audit_text("Execute POR42")["verdict"], "OWNER_APPROVAL_REQUIRED")
        self.assertEqual(ec.audit_text("do something vague")["verdict"], "DENY")
    def test_expired_request(self):
        self.denied(self.req(expires_at=NOW - H), "stale_request_expired")
    def test_tool_substitution_denied(self):
        self.denied(self.req(tool_fingerprint=ec.tool_fingerprint(other_tool)),
                    "tool_fingerprint_mismatch")
        with self.assertRaises(ec.ExecutionDenied):
            self.ctl.register_tool("stub", other_tool, artifact_bytes=b"x")
    def test_modified_artifact_denied(self):
        self.artifact.write_bytes(b"artifact-TAMPERED")
        self.denied(self.req(), "artifact_modified")
    def test_duplicate_replay_denied_same_process(self):
        r = self.req(); self.ctl.dispatch(r, now=NOW)
        self.denied(r, "duplicate_request_replay")
    def test_restart_replay_and_budget_durable(self):
        r = self.req(budget_cap=2); self.ctl.dispatch(r, now=NOW)
        self.ctl.close()
        self.ctl = self.new_ctl()   # restart: new process object, same store
        self.reg = self.ctl.register_tool("stub", stub_tool, artifact_path=self.artifact)
        self.denied(r, "duplicate_request_replay")
        # budget: 1 spent durably; request 2 more over cap 2 denies
        self.denied(self.req(budget_cap=2, budget_requested=2, args=(("x", 5),)),
                    "budget_exceeded_durable")
        out = self.ctl.dispatch(self.req(budget_cap=2, args=(("x", 6),)), now=NOW)
        self.assertEqual(out["result"], 7)
    def test_interrupted_holds_budget_no_replay(self):
        reg = self.ctl.register_tool("boom", boom_tool, artifact_bytes=b"b")
        r = self.req(tool_id="boom", tool_fingerprint=reg["tool_fingerprint"],
                     artifact_sha256=reg["artifact_sha256"], budget_cap=1)
        self.denied(r, "tool_interrupted_budget_held")
        self.denied(r, "duplicate_request_replay")
        self.denied(self.req(budget_cap=1, args=(("x", 9),)), "budget_exceeded_durable")
    def test_crash_reserved_row_recovered_interrupted(self):
        # simulate crash after reservation: insert RESERVED, reopen
        r = self.req()
        self.ctl._db.execute("INSERT INTO reservations VALUES(?,?,?,?,?,'RESERVED',?,?,?)",
                             (r.digest(), "offline_analysis", "m003", "k", 1,
                              NOW.isoformat(), NOW.isoformat(), ""))
        self.ctl.close(); self.ctl = self.new_ctl()
        self.reg = self.ctl.register_tool("stub", stub_tool, artifact_path=self.artifact)
        self.denied(r, "duplicate_request_replay")
    def test_concurrent_same_digest_exactly_one_wins(self):
        r = self.req(); wins, losses = [], []
        def go():
            try: wins.append(self.ctl.dispatch(r, now=NOW))
            except ec.ExecutionDenied as e: losses.append(e.reason)
        ts = [threading.Thread(target=go) for _ in range(8)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(len(wins), 1); self.assertEqual(len(losses), 7)
    def test_concurrent_budget_cap_never_exceeded(self):
        wins, losses = [], []
        def go(i):
            try: wins.append(self.ctl.dispatch(
                self.req(budget_cap=3, args=(("x", i),)), now=NOW))
            except ec.ExecutionDenied as e: losses.append(e.reason)
        ts = [threading.Thread(target=go, args=(i,)) for i in range(10)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(len(wins), 3)
        self.assertTrue(all("budget" in x for x in losses))
    def test_legacy_retired(self):
        self.assertEqual(ec.legacy_gated("Execute POR42")["verdict"],
                         "OWNER_APPROVAL_REQUIRED")
        self.assertFalse(ec.legacy_chief_next(
            [{"id": "C8", "title": "x", "status": "ready"}])["execution_ready"])
        self.assertEqual(ec.legacy_sim_budget(10, 0, 1)["verdict"], "DENY")
    def test_scheduler_proposal_only(self):
        out = ec.schedule_proposals([
            {"id": "A", "title": "Execute POR42", "status": "ready"},
            {"id": "B", "title": "x", "status": "blocked_owner"},
            {"id": "C", "title": "offline analysis", "status": "queued"}])
        self.assertFalse(out["execution_ready"])
        self.assertEqual([p["id"] for p in out["proposals"]], ["A", "C"])
        self.assertTrue(out["proposals"][0]["requires_owner_authorization"])

if __name__ == "__main__":
    unittest.main()
