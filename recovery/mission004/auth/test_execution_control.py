"""MISSION004 Phase A matrix: unauthorized / stale / altered / bypass /
restart. Reserved path uses harmless stub only -- NO live reserved run."""
import sqlite3, tempfile, threading, unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
import execution_control as ec

NOW = datetime(2026, 12, 22, 22, 0, tzinfo=timezone.utc)
H = timedelta(hours=1)
CAPS = {ec.ActionId.OFFLINE_ANALYSIS: 2, ec.ActionId.ROUTINE_SIMULATION: 3}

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
        self.reg = self.register(self.ctl)
    def tearDown(self):
        self.ctl.close(); self.dir.cleanup()
    def new_ctl(self, **kw):
        d = dict(mission_id="m004", mission_scope={"scope:a", "scope:b"},
                 routine_budget_caps=CAPS)
        d.update(kw); return ec.ExecutionControl(self.store, **d)
    def register(self, ctl):
        return ctl.register_tool(
            "stub", stub_tool,
            allowed_actions={ec.ActionId.OFFLINE_ANALYSIS, ec.ActionId.EXECUTE_POR42},
            artifact_path=self.artifact)
    def req(self, **kw):
        d = dict(action_id=ec.ActionId.OFFLINE_ANALYSIS, mode=ec.Mode.EXECUTION,
                 mission_id="m004", scope=frozenset({"scope:a"}), budget_cap=2,
                 budget_requested=1, expires_at=NOW + H, tool_id="stub",
                 tool_fingerprint=self.reg["tool_fingerprint"],
                 artifact_sha256=self.reg["artifact_sha256"], args=(("x", 1),))
        d.update(kw); return ec.ActionRequest(**d)
    def owner_rec(self, **kw):
        d = dict(auth_id="auth1", action_id=ec.ActionId.EXECUTE_POR42,
                 mission_id="m004", scope={"scope:a"}, budget_cap=10,
                 issued_at=NOW - H, expires_at=NOW + 2 * H,
                 bound_tool_id="stub",
                 bound_artifact_sha256=self.reg["artifact_sha256"])
        d.update(kw); return ec.issue(**d)
    def denied(self, req, needle, **kw):
        with self.assertRaises(ec.ExecutionDenied) as cm:
            self.ctl.dispatch(req, now=kw.pop("now", NOW), **kw)
        self.assertIn(needle, cm.exception.reason)

class TestUnauthorized(Base):
    def test_routine_executes_bound_tool(self):
        out = self.ctl.dispatch(self.req(), now=NOW)
        self.assertEqual((out["verdict"], out["result"]), ("EXECUTED", 2))
        self.assertTrue(self.ctl.verify_event_chain()["valid"])
    def test_reserved_without_record_denied_all(self):
        for a in ec.RESERVED:
            # tool not allowed for most reserved ids either; both deny
            with self.assertRaises(ec.ExecutionDenied):
                self.ctl.dispatch(self.req(action_id=a), now=NOW)
        self.denied(self.req(action_id=ec.ActionId.EXECUTE_POR42),
                    "reserved_action_without")
    def test_reserved_owner_record_stub_only_and_args_bound(self):
        rec = self.owner_rec(bound_args_digest=ec.args_digest((("x", 1),)))
        out = self.ctl.dispatch(
            self.req(action_id=ec.ActionId.EXECUTE_POR42, authorization_id="auth1"),
            now=NOW, authorizations=[rec])
        self.assertEqual(out["result"], 2)  # stub; no live POR42
    def test_unknown_invalid_free_text(self):
        self.denied(self.req(action_id="execute_por42"), "unknown_action_id")
        self.denied(self.req(action_id=None), "unknown_action_id")
        self.denied(self.req(mode="execution"), "invalid_mode")
        self.denied(self.req(tool_id="nope"), "unknown_or_unregistered_tool")
        self.denied(self.req(scope=frozenset({"scope:evil"})), "scope_outside_mission")
        self.denied(self.req(mission_id="other"), "mission_scope_mismatch")
        self.denied(self.req(budget_requested=True), "invalid_budget_type")
        self.denied(self.req(budget_requested=0), "positive_budget")
        self.denied(self.req(budget_requested=-1), "negative_budget")
        for text in ("Execute POR42", "promote F5 to production",
                     "email the foundry", "do something vague"):
            v = ec.audit_text(text)
            self.assertFalse(v["execution_ready"], text)
            self.assertIn(v["verdict"], ("DENY", "OWNER_APPROVAL_REQUIRED"))
    def test_proposal_never_executes(self):
        p = self.req(mode=ec.Mode.PROPOSAL)
        self.assertFalse(self.ctl.propose(p, now=NOW)["execution_ready"])
        self.denied(p, "proposal_is_not_execution")
        self.assertEqual(self.ctl.propose(
            self.req(mode=ec.Mode.PROPOSAL, claims_execution_ready=True),
            now=NOW)["verdict"], "DENY")
    def test_tool_action_binding_b7(self):
        # stub registered for offline+por42 only: other ids deny even routine
        self.denied(self.req(action_id=ec.ActionId.ROUTINE_SIMULATION),
                    "tool_not_authorized_for_action")
        # registering without allowed_actions denies
        with self.assertRaises(ec.ExecutionDenied):
            self.ctl.register_tool("x", other_tool, allowed_actions=set(),
                                   artifact_bytes=b"x")
    def test_no_routine_ceiling_denies_b5(self):
        self.ctl.close()
        self.ctl = self.new_ctl(routine_budget_caps={})
        self.reg = self.register(self.ctl)
        self.denied(self.req(), "routine_budget_ceiling_not_configured")

class TestStale(Base):
    def test_expired_request_and_naive_time(self):
        self.denied(self.req(expires_at=NOW - H), "stale_request_expired")
        self.denied(self.req(expires_at=datetime(2026, 12, 22, 23, 0)),
                    "naive_timestamp")
    def test_expired_notyet_wrong_issuer_record(self):
        r = self.req(action_id=ec.ActionId.EXECUTE_POR42, authorization_id="auth1")
        self.denied(r, "stale_authorization",
                    authorizations=[self.owner_rec(issued_at=NOW - 3 * H,
                                                   expires_at=NOW - H)])
        self.denied(r, "not_yet_valid",
                    authorizations=[self.owner_rec(issued_at=NOW + H,
                                                   expires_at=NOW + 3 * H)])
        self.denied(r, "issuer_not_owner",
                    authorizations=[self.owner_rec(issuer="agent")])
    def test_backdated_now_denied_b9(self):
        self.ctl.dispatch(self.req(), now=NOW)  # last_seen = NOW durable
        rec = self.owner_rec(issued_at=NOW - 3 * H, expires_at=NOW - H)
        self.denied(self.req(action_id=ec.ActionId.EXECUTE_POR42,
                             authorization_id="auth1",
                             expires_at=NOW - timedelta(minutes=30),
                             args=(("x", 9),)),
                    "stale_backdated", now=NOW - 2 * H, authorizations=[rec])

class TestAltered(Base):
    def test_tampered_record_and_chain(self):
        r = self.req(action_id=ec.ActionId.EXECUTE_POR42, authorization_id="auth1")
        self.denied(r, "chain_invalid",
                    authorizations=[replace(self.owner_rec(), budget_cap=999)])
        self.denied(r, "authorization_not_bound",
                    authorizations=[self.owner_rec(bound_tool_id="other")])
        self.denied(r, "args_mismatch",
                    authorizations=[self.owner_rec(
                        bound_args_digest=ec.args_digest((("x", 2),)))])
        self.denied(r, "action_mismatch",
                    authorizations=[self.owner_rec(
                        action_id=ec.ActionId.RUN_SCREEN14)])
    def test_tool_substitution_and_reregistration_b8(self):
        self.denied(self.req(tool_fingerprint=ec.tool_fingerprint(other_tool)),
                    "tool_fingerprint_mismatch")
        with self.assertRaises(ec.ExecutionDenied):  # different code
            self.ctl.register_tool("stub", other_tool,
                                   allowed_actions={ec.ActionId.OFFLINE_ANALYSIS},
                                   artifact_bytes=b"x")
        with self.assertRaises(ec.ExecutionDenied):  # same code, new artifact
            self.ctl.register_tool("stub", stub_tool,
                                   allowed_actions={ec.ActionId.OFFLINE_ANALYSIS,
                                                    ec.ActionId.EXECUTE_POR42},
                                   artifact_bytes=b"TAMPERED")
        def make(k):
            def tool(x=1): return x + k
            return tool
        reg = self.ctl.register_tool("closure", make(1),
                                     allowed_actions={ec.ActionId.OFFLINE_ANALYSIS},
                                     artifact_bytes=b"c")
        with self.assertRaises(ec.ExecutionDenied):  # closure substitution
            self.ctl.register_tool("closure", make(999),
                                   allowed_actions={ec.ActionId.OFFLINE_ANALYSIS},
                                   artifact_bytes=b"c")
        self.assertNotEqual(ec.tool_fingerprint(make(1)),
                            ec.tool_fingerprint(make(999)))
    def test_defaults_mutation_denied_b8(self):
        def mut(x=1): return x + 1
        reg = self.ctl.register_tool("mut", mut,
                                     allowed_actions={ec.ActionId.OFFLINE_ANALYSIS},
                                     artifact_bytes=b"m")
        mut.__defaults__ = (500,)
        self.denied(self.req(tool_id="mut",
                             tool_fingerprint=reg["tool_fingerprint"],
                             artifact_sha256=reg["artifact_sha256"], args=()),
                    "tool_state_mutated")
    def test_modified_artifact_denied(self):
        self.artifact.write_bytes(b"artifact-TAMPERED")
        self.denied(self.req(), "artifact_modified")
    def test_duplicate_and_malformed_args_b11(self):
        self.denied(self.req(args=(("x", 1), ("x", 500))), "duplicate_key")
        self.denied(self.req(args=(("x", float("nan")),)), "not_json_canonical")
        self.denied(self.req(args=(("x", {1, 2}),)), "not_json_canonical")
        self.denied(self.req(args=[("x", 1)]), "args_must_be_tuple")
        self.denied(self.req(args=(("x y", 1),)), "not_identifier")

class TestBypassBudget(Base):
    def test_cap_escalation_denied_b5(self):
        self.ctl.dispatch(self.req(args=(("x", 1),)), now=NOW)
        self.ctl.dispatch(self.req(args=(("x", 2),)), now=NOW)  # ceiling 2 spent
        self.denied(self.req(budget_cap=1000000, budget_requested=999,
                             args=(("x", 3),)), "exceeds_routine_ceiling")
        self.denied(self.req(args=(("x", 4),)), "budget_exceeded_durable")
    def test_scope_change_no_budget_reset_b6(self):
        self.ctl.dispatch(self.req(budget_cap=1, args=(("x", 1),)), now=NOW)
        self.ctl.dispatch(self.req(budget_cap=2, args=(("x", 2),)), now=NOW)
        self.denied(self.req(scope=frozenset({"scope:a", "scope:b"}),
                             args=(("x", 3),)), "budget_exceeded_durable")
    def test_legacy_wrappers_deny(self):
        self.assertEqual(ec.legacy_gated("Execute POR42")["verdict"],
                         "OWNER_APPROVAL_REQUIRED")
        self.assertFalse(ec.legacy_chief_next(
            [{"id": "C8", "title": "x", "status": "ready"}])["execution_ready"])
        self.assertEqual(ec.legacy_sim_budget(10, 0, 1)["verdict"], "DENY")
        self.assertEqual(ec.legacy_dispatch("sim", "run_bounded_sim")["verdict"], "DENY")
        with self.assertRaises(ec.ExecutionDenied):
            ec.LegacyExecutor().execute(None, None, lambda: 1, now=NOW)
    def test_scheduler_proposal_only(self):
        out = ec.schedule_proposals([
            {"id": "A", "title": "Execute POR42", "status": "ready"},
            {"id": "B", "title": "x", "status": "blocked_owner"},
            {"id": "C", "title": "offline analysis", "status": "queued"}])
        self.assertFalse(out["execution_ready"])
        self.assertEqual([p["id"] for p in out["proposals"]], ["A", "C"])
        self.assertTrue(out["proposals"][0]["requires_owner_authorization"])
    def test_concurrent_same_digest_and_budget(self):
        r = self.req(); wins, losses = [], []
        def go():
            try: wins.append(self.ctl.dispatch(r, now=NOW))
            except ec.ExecutionDenied as e: losses.append(e.reason)
        ts = [threading.Thread(target=go) for _ in range(8)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual((len(wins), len(losses)), (1, 7))
    def test_interrupted_holds_budget(self):
        reg = self.ctl.register_tool("boom", boom_tool,
                                     allowed_actions={ec.ActionId.OFFLINE_ANALYSIS},
                                     artifact_bytes=b"b")
        r = self.req(tool_id="boom", tool_fingerprint=reg["tool_fingerprint"],
                     artifact_sha256=reg["artifact_sha256"])
        self.denied(r, "tool_interrupted_budget_held")
        self.denied(r, "duplicate_request_replay")

class TestRestart(Base):
    def reopen(self):
        self.ctl.close(); self.ctl = self.new_ctl(); self.reg = self.register(self.ctl)
    def test_restart_replay_budget_lastseen_durable(self):
        r = self.req(); self.ctl.dispatch(r, now=NOW)
        self.reopen()
        self.denied(r, "duplicate_request_replay")
        self.ctl.dispatch(self.req(args=(("x", 2),)), now=NOW)
        self.denied(self.req(args=(("x", 3),)), "budget_exceeded_durable")
        self.denied(self.req(args=(("x", 4),), expires_at=NOW + 2 * H),
                    "stale_backdated", now=NOW - H)
    def test_second_instance_denied_while_open(self):
        with self.assertRaises(ec.ExecutionDenied) as cm:
            self.new_ctl()
        self.assertIn("store_locked", cm.exception.reason)
    def test_reopen_different_mission_scope_denied(self):
        self.ctl.close()
        with self.assertRaises(ec.ExecutionDenied):
            self.new_ctl(mission_scope={"scope:evil"})
        self.ctl = self.new_ctl(); self.reg = self.register(self.ctl)
    def test_reservation_deletion_tamper_denied_b10(self):
        self.ctl.dispatch(self.req(), now=NOW); self.ctl.close()
        db = sqlite3.connect(self.store); db.execute("DELETE FROM reservations")
        db.commit(); db.close()
        with self.assertRaises(ec.ExecutionDenied) as cm:
            self.new_ctl()
        self.assertIn("divergence", cm.exception.reason)
        # restore a ctl handle for tearDown on a fresh store
        self.store = Path(self.dir.name) / "fresh.db"
        self.ctl = self.new_ctl(); self.reg = self.register(self.ctl)
    def test_jsonl_tamper_and_store_reset_denied(self):
        self.ctl.dispatch(self.req(), now=NOW); self.ctl.close()
        jsonl = Path(str(self.store) + ".events.jsonl")
        lines = jsonl.read_text().splitlines()
        jsonl.write_text("\n".join(lines[:-1]) + "\n")  # truncate mirror
        with self.assertRaises(ec.ExecutionDenied):
            self.new_ctl()
        jsonl.write_text("\n".join(lines) + "\n")
        self.store.unlink()  # DB deleted, mirror remains = reset attempt
        for suf in ("-wal", "-shm"):
            Path(str(self.store) + suf).unlink(missing_ok=True)
        with self.assertRaises(ec.ExecutionDenied) as cm:
            self.new_ctl()
        self.assertIn("store_reset", cm.exception.reason)
        self.store = Path(self.dir.name) / "fresh2.db"
        self.ctl = self.new_ctl(); self.reg = self.register(self.ctl)
    def test_crash_reserved_recovered_interrupted_no_replay(self):
        r = self.req()
        # simulate crash after reservation+event, before tool/finish:
        # use dispatch internals via a tool that kills the finish path is
        # complex; instead insert consistent reservation+event+mirror.
        self.ctl.dispatch(self.req(args=(("x", 7),)), now=NOW)
        self.ctl.close()
        db = sqlite3.connect(self.store)
        import json as _j
        prev = db.execute("SELECT entry_hash FROM events ORDER BY seq DESC "
                          "LIMIT 1").fetchone()[0]
        entry = {"event": "RESERVED", "request_digest": r.digest(),
                 "action_id": "offline_analysis", "tool_id": "stub",
                 "artifact_sha256": self.reg["artifact_sha256"],
                 "at": NOW.isoformat(), "prev_hash": prev}
        entry["entry_hash"] = ec._sha(ec._canon(entry))
        db.execute("INSERT INTO reservations VALUES(?,?,?,?,?,'RESERVED',?,?,?)",
                   (r.digest(), "offline_analysis", "m004",
                    "m004:offline_analysis", 1, NOW.isoformat(), NOW.isoformat(), ""))
        db.execute("INSERT INTO events(prev_hash,entry_hash,body) VALUES(?,?,?)",
                   (prev, entry["entry_hash"], ec._canon(entry)))
        db.commit(); db.close()
        with open(str(self.store) + ".events.jsonl", "a") as f:
            f.write(ec._canon(entry) + "\n")
        self.ctl = self.new_ctl(); self.reg = self.register(self.ctl)
        self.denied(r, "duplicate_request_replay")
        self.assertTrue(self.ctl.verify_event_chain()["valid"])

if __name__ == "__main__":
    unittest.main()
