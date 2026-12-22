"""Tests for typed deny-default authorization. Stdlib unittest; portable."""
import sys, unittest
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import authorization as Z

NOW = datetime(2026, 12, 22, 22, 0, tzinfo=timezone.utc)
MISSION, SCOPE = "aeic-gf180", frozenset({"mission", "mission:offline"})

def req(action=Z.ActionId.OFFLINE_ANALYSIS, mode=Z.Mode.EXECUTION, **kw):
    base = dict(action_id=action, mode=mode, mission_id=MISSION, scope=SCOPE,
                budget_cap=10, budget_spent=2, budget_requested=3,
                expires_at=NOW + timedelta(hours=2))
    return Z.ActionRequest(**{**base, **kw})

def decide(r, auths=()):
    return Z.decide(r, mission_id=MISSION, mission_scope=SCOPE, now=NOW,
                    authorizations=auths)

def owner_rec(action=Z.ActionId.EXECUTE_POR42, **kw):
    base = dict(auth_id="AUTH-1", action_id=action, mission_id=MISSION,
                scope=SCOPE, budget_cap=42, issued_at=NOW - timedelta(hours=1),
                expires_at=NOW + timedelta(days=1))
    return Z.issue(**{**base, **kw})

AUDIT_RESERVED = ["Execute POR42", "Phase B147", "Launch A0", "Sign RTL freeze",
                  "Change architecture", "Change ADC amplitude", "Run G0",
                  "screen14"]
ALT_WORDING = ["execute por-42 runs now", "kick off phase-B 147",
               "start A0 routing", "sign the RTL freeze form",
               "switch architecture", "raise ADC amplitude spec",
               "run GF180 g0", "run screen 14", "POR 42 execution",
               "approve RTL freeze", "A0 launch", "screen-14 execution"]


class TestTextAudit(unittest.TestCase):
    def test_audit_finding_reserved_never_pass(self):
        for s in AUDIT_RESERVED:
            r = Z.audit_text(s)
            self.assertEqual(r["verdict"], "OWNER_APPROVAL_REQUIRED", s)
            self.assertFalse(r["execution_ready"], s)

    def test_alternate_wording_reserved(self):
        for s in ALT_WORDING:
            r = Z.audit_text(s)
            self.assertEqual(r["verdict"], "OWNER_APPROVAL_REQUIRED", s)

    def test_unknown_and_empty_deny_default(self):
        for s in ["do the thing", "", "   ", None, 42, "xyzzy frobnicate"]:
            self.assertEqual(Z.audit_text(s)["verdict"], "DENY", repr(s))

    def test_routine_text_is_not_authorization(self):
        r = Z.audit_text("offline ledger analysis")
        self.assertEqual(r["verdict"], "DENY")
        self.assertEqual(r["action_id"], "offline_analysis")


class TestStructuredDecide(unittest.TestCase):
    def test_routine_execution_within_scope_budget_expiry(self):
        d = decide(req())
        self.assertEqual((d.verdict, d.execution_ready), ("ALLOW_EXECUTION", True))

    def test_proposal_never_execution_ready_even_reserved(self):
        for a in (Z.ActionId.EXECUTE_POR42, Z.ActionId.OFFLINE_ANALYSIS):
            d = decide(req(a, mode=Z.Mode.PROPOSAL))
            self.assertEqual((d.verdict, d.execution_ready), ("PROPOSAL_ONLY", False))

    def test_unknown_invalid_action_and_mode(self):
        self.assertEqual(decide(req(action="execute_por42")).verdict, "DENY")
        self.assertEqual(decide(req(action="nonsense")).reason,
                         "unknown_action_id_deny_default")
        self.assertEqual(decide(req(mode="execution")).verdict, "DENY")
        self.assertEqual(Z.decide("Execute POR42", mission_id=MISSION,
                                  mission_scope=SCOPE, now=NOW).verdict, "DENY")

    def test_reserved_without_owner_record(self):
        for a in Z.RESERVED:
            d = decide(req(a, budget_cap=200, budget_requested=1))
            self.assertEqual(d.verdict, "OWNER_APPROVAL_REQUIRED", a)
            self.assertFalse(d.execution_ready)

    def test_reserved_with_valid_owner_record(self):
        rec = owner_rec()
        d = decide(req(Z.ActionId.EXECUTE_POR42, budget_cap=42,
                       budget_spent=0, budget_requested=42,
                       authorization_id="AUTH-1"), [rec])
        self.assertEqual(d.verdict, "ALLOW_EXECUTION")

    def test_stale_expired(self):
        self.assertEqual(decide(req(expires_at=NOW - timedelta(seconds=1))).reason,
                         "stale_request_expired")
        rec = owner_rec(expires_at=NOW - timedelta(seconds=1),
                        issued_at=NOW - timedelta(days=2))
        d = decide(req(Z.ActionId.EXECUTE_POR42, authorization_id="AUTH-1"), [rec])
        self.assertEqual(d.reason, "stale_authorization_expired")
        future = owner_rec(issued_at=NOW + timedelta(hours=1),
                           expires_at=NOW + timedelta(days=2))
        d = decide(req(Z.ActionId.EXECUTE_POR42, authorization_id="AUTH-1"), [future])
        self.assertEqual(d.reason, "authorization_not_yet_valid")

    def test_budget_rules(self):
        self.assertEqual(decide(req(budget_spent=9, budget_requested=2)).verdict, "DENY")
        self.assertEqual(decide(req(budget_requested=0)).verdict, "DENY")
        self.assertEqual(decide(req(budget_cap=-1)).verdict, "DENY")
        self.assertEqual(decide(req(budget_cap=True)).reason, "invalid_budget_type")
        # authorized cap binds even if request cap is larger
        rec = owner_rec(budget_cap=10)
        d = decide(req(Z.ActionId.EXECUTE_POR42, budget_cap=42, budget_spent=0,
                       budget_requested=42, authorization_id="AUTH-1"), [rec])
        self.assertEqual(d.reason, "budget_exceeds_authorized_cap")

    def test_contradictory(self):
        self.assertEqual(decide(req(budget_spent=11)).reason,
                         "contradictory_budget_spent_exceeds_cap")
        self.assertEqual(decide(req(mode=Z.Mode.PROPOSAL,
                                    claims_execution_ready=True)).reason,
                         "contradictory_proposal_claims_execution_ready")
        rec = owner_rec(expires_at=NOW - timedelta(days=2))  # expiry < issued
        d = decide(req(Z.ActionId.EXECUTE_POR42, authorization_id="AUTH-1"), [rec])
        self.assertEqual(d.reason, "contradictory_authorization_validity_window")
        # duplicate auth_id, different content
        a, b = owner_rec(), owner_rec(budget_cap=99)
        self.assertFalse(Z.verify_chain([a, b])["valid"])

    def test_scope_and_mission_mismatch(self):
        self.assertEqual(decide(req(mission_id="other")).reason, "mission_scope_mismatch")
        self.assertEqual(decide(req(scope=frozenset({"elsewhere"}))).reason,
                         "scope_outside_mission")
        self.assertEqual(decide(req(scope=frozenset())).verdict, "DENY")
        rec = owner_rec(scope=frozenset({"mission"}))
        d = decide(req(Z.ActionId.EXECUTE_POR42, authorization_id="AUTH-1"), [rec])
        self.assertEqual(d.reason, "authorization_scope_mismatch")
        rec = owner_rec(action=Z.ActionId.RUN_SCREEN14)
        d = decide(req(Z.ActionId.EXECUTE_POR42, authorization_id="AUTH-1"), [rec])
        self.assertEqual(d.reason, "authorization_action_mismatch")
        rec = owner_rec(issuer="agent")
        d = decide(req(Z.ActionId.EXECUTE_POR42, authorization_id="AUTH-1"), [rec])
        self.assertEqual(d.reason, "authorization_issuer_not_owner")

    def test_tamper_evident_records(self):
        rec = owner_rec()
        self.assertTrue(rec.verify())
        tampered = replace(rec, budget_cap=9999)   # hash no longer matches
        self.assertFalse(tampered.verify())
        d = decide(req(Z.ActionId.EXECUTE_POR42, authorization_id="AUTH-1"),
                   [tampered])
        self.assertEqual(d.verdict, "OWNER_APPROVAL_REQUIRED")
        self.assertIn("tampered_record", d.reason)
        rec2 = owner_rec(auth_id="AUTH-2", prev_hash=rec.record_hash)
        self.assertTrue(Z.verify_chain([rec, rec2])["valid"])
        self.assertFalse(Z.verify_chain([rec2, rec])["valid"])  # broken link


class TestExecutionBoundaryAndScheduler(unittest.TestCase):
    def test_executor_single_use_and_binding(self):
        ex, r = Z.Executor(), req()
        d = decide(r)
        self.assertEqual(ex.execute(d, r, lambda: "ran", now=NOW), "ran")
        with self.assertRaises(Z.ExecutionDenied):      # replay
            ex.execute(d, r, lambda: "again", now=NOW)
        self.assertEqual(len(ex.log), 1)
        self.assertIn("entry_hash", ex.log[0])

    def test_executor_refuses_proposal_deny_substitution_expiry(self):
        ex = Z.Executor()
        p = req(mode=Z.Mode.PROPOSAL)
        with self.assertRaises(Z.ExecutionDenied):
            ex.execute(decide(p), p, lambda: 1, now=NOW)
        r = req(); d = decide(r)
        with self.assertRaises(Z.ExecutionDenied):      # substituted request
            ex.execute(d, req(budget_requested=9), lambda: 1, now=NOW)
        with self.assertRaises(Z.ExecutionDenied):      # expired at boundary
            ex.execute(d, r, lambda: 1, now=NOW + timedelta(hours=3))

    def test_scheduler_proposal_only(self):
        tasks = [
            {"id": "C30", "title": "POR42 plan", "status": "blocked_owner"},
            {"id": "C35", "title": "Cpg screen if POR42 path chosen",
             "status": "ready_proposal_separate_approval_if_POR42_path_chosen"},
            {"id": "C36", "title": "Refresh KPI/ledgers", "status": "ready_routine_records"},
            {"id": "C8", "title": "Orchestration", "status": "active_continuous"},
            {"id": "X", "title": "mystery", "status": "weird_status"},
        ]
        s = Z.schedule_proposals(tasks)
        self.assertFalse(s["execution_ready"])
        self.assertTrue(all(not p["execution_ready"] and p["mode"] == "proposal"
                            for p in s["proposals"]))
        self.assertNotIn("C30", [p["id"] for p in s["proposals"]])
        c35 = [p for p in s["proposals"] if p["id"] == "C35"][0]
        self.assertTrue(c35["requires_owner_authorization"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
