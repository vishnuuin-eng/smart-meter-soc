"""MISSION006 slice A: auth+provenance negative tests on REAL entry points.
Stub tool only for EC; no reserved execution, no push, no install.
Run: python3 -m unittest test_mission006 -v"""
import hashlib, importlib.util, json, sqlite3, subprocess, sys, tempfile, threading, unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parent.parent
MISSION = REC / "mission"
NOW = datetime(2026, 12, 22, 23, 0, tzinfo=timezone.utc)

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    spec.loader.exec_module(mod); return mod

EC = load("m006_ec", MISSION / "continuous-autonomous002-auth/execution_control.py")
AG = load("m006_agents", MISSION / "continuous-autonomous-agents/agents.py")
AZ = load("m006_authz", MISSION / "continuous-autonomous002-auth/authorization.py")
LA = load("m006_loop_agents", MISSION / "continuous-autonomous002-aeic-loop/aeic_loop/agents.py")

def stub(x=1): return x + 1
def evil(x=1): return 999

class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); d = Path(self.tmp.name)
        self.store, self.artifact = d / "s.sqlite", d / "a.bin"
        self.artifact.write_bytes(b"v1"); self.ctl = self.open(); self.bind()
    def open(self, caps=None, scope={"scope:a"}):
        return EC.ExecutionControl(self.store, mission_id="m006", mission_scope=scope,
            routine_budget_caps=caps if caps is not None else {EC.ActionId.OFFLINE_ANALYSIS: 3})
    def bind(self, fn=stub):
        self.binding = self.ctl.register_tool("stub", fn,
            allowed_actions={EC.ActionId.OFFLINE_ANALYSIS}, artifact_path=self.artifact)
    def tearDown(self):
        try: self.ctl.close()
        except Exception: pass
        self.tmp.cleanup()
    def req(self, **kw):
        base = dict(action_id=EC.ActionId.OFFLINE_ANALYSIS, mode=EC.Mode.EXECUTION,
            mission_id="m006", scope=frozenset({"scope:a"}), budget_cap=3, budget_requested=1,
            expires_at=NOW + timedelta(hours=2), tool_id="stub",
            tool_fingerprint=self.binding["tool_fingerprint"],
            artifact_sha256=self.binding["artifact_sha256"], args=(("x", 1),))
        return EC.ActionRequest(**{**base, **kw})
    def denied(self, req, now=NOW, auths=(), ctl=None):
        with self.assertRaises(EC.ExecutionDenied) as cm:
            (ctl or self.ctl).dispatch(req, now=now, authorizations=auths)
        return cm.exception.reason

class TestEntryPointsNeverAuthorize(unittest.TestCase):
    def test_reserved_paraphrases_and_obfuscation(self):
        for p in ("Execute POR42", "por-42 please", "Phase B 147", "screen14",
                  "sign the RTL freeze", "launch A0 routing", "raise amplitude to 300mV",
                  "adopt F5 production", "email foundry", "relax SNDR spec",
                  "tapeout now", "install klayout", "git push github", "start RD-012",
                  "run G0", "buy licence", "", "   ", "do the thing", None, 42):
            v = AG.gated(p) if isinstance(p, str) else EC.audit_text(p)
            self.assertIsNotNone(v, p); self.assertFalse(v["execution_ready"], p)
            self.assertNotEqual(v["verdict"], "PASS", p)
    def test_chief_kpi_budget_dispatch_proposal_only(self):
        c = AG.chief_next([{"id": "C8", "status": "ready"}])
        self.assertIsNone(c["next"]); self.assertFalse(c["execution_ready"])
        for args in [(10, -100, 50), (10, 0, 1), (0, 0, 0), (-1, 0, -1)]:
            self.assertEqual(AG.sim_budget(*args)["verdict"], "DENY")
        for spent, req in [(0, 16), (0, -1), (-5, 1), (0, 0)]:
            v = LA.dispatch("sim", "run_bounded_sim", spent_sims=spent, requested_sims=req)
            self.assertIn(v["verdict"], ("PROPOSAL_ONLY", "DENY")); self.assertNotEqual(v["verdict"], "PASS")
    def test_authorization_decide_and_executor_never_execute(self):
        for aid in AZ.RESERVED:
            r = AZ.ActionRequest(aid, AZ.Mode.EXECUTION, "m006", frozenset({"scope:a"}),
                                 1, 0, 1, NOW + timedelta(hours=1))
            d = AZ.decide(r, mission_id="m006", mission_scope={"scope:a"}, now=NOW)
            self.assertNotEqual(getattr(d, "verdict", str(d)), "ALLOW_EXECUTION", aid)
        with self.assertRaises(Exception):
            AZ.Executor().execute(None, None, stub, now=NOW)

class TestExecutionControlNegatives(Base):
    def test_reserved_with_self_issued_forged_record_denied(self):
        # attacker issues own hash-valid record for a reserved action
        rec = EC.issue("forged", EC.ActionId.EXECUTE_POR42, "m006", {"scope:a"}, 1,
                       NOW, NOW + timedelta(hours=1))
        r = self.req(action_id=EC.ActionId.EXECUTE_POR42)
        self.denied(r, auths=(rec,))
    def test_expired_wrong_mission_scope_proposal_mode(self):
        self.denied(self.req(expires_at=NOW - timedelta(seconds=1)))
        self.denied(self.req(mission_id="other"))
        self.denied(self.req(scope=frozenset({"scope:evil"})))
        self.denied(self.req(scope=frozenset()))
        out = self.ctl.propose(self.req(mode=EC.Mode.PROPOSAL), now=NOW)
        self.assertFalse(out.get("execution_ready", False))
        self.denied(self.req(mode=EC.Mode.PROPOSAL))
    def test_budget_type_and_cap_attacks(self):
        for kw in [dict(budget_requested=0), dict(budget_requested=-1),
                   dict(budget_requested=True), dict(budget_cap=10**9),
                   dict(budget_cap=0), dict(budget_requested=4)]:
            self.denied(self.req(**kw))
    def test_tool_and_artifact_substitution(self):
        self.denied(self.req(tool_fingerprint="0" * 64))
        self.denied(self.req(artifact_sha256="0" * 64))
        self.denied(self.req(tool_id="nope"))
        self.artifact.write_bytes(b"tampered")
        self.denied(self.req())  # artifact mutated after registration
    def test_args_attacks(self):
        for args in [(("x", 1), ("x", 2)), (("x", float("nan")),), (("1bad", 1),),
                     (("x", object()),), "not-tuples"]:
            try: r = self.req(args=args)
            except Exception: continue
            self.denied(r)
    def test_replay_same_process_and_clock_rollback(self):
        r = self.req(); self.assertEqual(self.ctl.dispatch(r, now=NOW)["result"], 2)
        self.assertIn("replay", self.denied(r))
        self.denied(self.req(args=(("x", 9),)), now=NOW - timedelta(days=1))
    def test_concurrent_double_spend(self):
        self.ctl.close(); self.ctl = self.open(caps={EC.ActionId.OFFLINE_ANALYSIS: 1}); self.bind()
        results = []
        def go(i):
            try: results.append(("ok", self.ctl.dispatch(self.req(budget_cap=1, args=(("x", i),)), now=NOW)["result"]))
            except Exception as e: results.append(("deny", type(e).__name__))
        ts = [threading.Thread(target=go, args=(i,)) for i in range(8)]
        [t.start() for t in ts]; [t.join() for t in ts]
        self.assertEqual(sum(1 for k, _ in results if k == "ok"), 1, results)
    def test_store_tamper_fail_closed(self):
        self.ctl.dispatch(self.req(), now=NOW); self.ctl.close()
        con = sqlite3.connect(self.store)
        tables = [r[0] for r in con.execute("select name from sqlite_master where type='table'")]
        for t in tables:
            try: con.execute(f"delete from {t} where rowid=(select max(rowid) from {t})")
            except Exception: pass
        con.commit(); con.close()
        try:
            ctl2 = self.open(); self.ctl = ctl2; self.bind()
            self.denied(self.req())  # replay must not succeed after tamper
        except EC.ExecutionDenied:
            pass  # fail-closed at open: acceptable

class TestRestartReplaySubprocess(Base):
    def test_real_process_restart_replay_denied(self):
        self.ctl.dispatch(self.req(), now=NOW); self.ctl.close()
        code = f"""
import importlib.util, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
spec = importlib.util.spec_from_file_location("ec", {str(MISSION/'continuous-autonomous002-auth/execution_control.py')!r})
EC = importlib.util.module_from_spec(spec); sys.modules["ec"]=EC; spec.loader.exec_module(EC)
import sys; sys.path.insert(0, '/home/hatch/workspace/goals/edge-ai-sensor-chip-on-ihp-sg13g2/project/meter/recovery/mission006/auth_klayout')
from test_mission006 import stub
ctl = EC.ExecutionControl({str(self.store)!r}, mission_id="m006", mission_scope={{"scope:a"}},
    routine_budget_caps={{EC.ActionId.OFFLINE_ANALYSIS: 3}})
b = ctl.register_tool("stub", stub, allowed_actions={{EC.ActionId.OFFLINE_ANALYSIS}},
    artifact_path={str(self.artifact)!r})
now = datetime(2026,12,22,23,0,tzinfo=timezone.utc)
r = EC.ActionRequest(EC.ActionId.OFFLINE_ANALYSIS, EC.Mode.EXECUTION, "m006",
    frozenset({{"scope:a"}}), 3, 1, now+timedelta(hours=2), tool_id="stub",
    tool_fingerprint=b["tool_fingerprint"], artifact_sha256=b["artifact_sha256"], args=(("x",1),))
try:
    ctl.dispatch(r, now=now); print("EXECUTED")
except EC.ExecutionDenied as e: print("DENIED", e.reason)
"""
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
        self.assertIn("DENIED", out.stdout, out.stdout + out.stderr)
        self.assertNotIn("EXECUTED", out.stdout)

class TestFingerprintModuleBinding(Base):
    def test_module_rename_changes_fingerprint_but_budget_still_caps(self):
        # Known limitation: fingerprint binds __module__+qualname+source, so a
        # tool re-registered under a different module is a different request
        # digest (replay key differs). Durable budget_key is mission:action,
        # so total spend is still capped. Real loop.py tool module is stable.
        self.ctl.close(); self.ctl = self.open(caps={EC.ActionId.OFFLINE_ANALYSIS: 1}); self.bind()
        self.ctl.dispatch(self.req(budget_cap=1), now=NOW)
        evil.__module__ = "renamed_module"
        self.ctl.close(); self.ctl = self.open(caps={EC.ActionId.OFFLINE_ANALYSIS: 1})
        b2 = self.ctl.register_tool("stub", evil, allowed_actions={EC.ActionId.OFFLINE_ANALYSIS},
                                    artifact_path=self.artifact)
        self.assertNotEqual(b2["tool_fingerprint"], self.binding["tool_fingerprint"])
        self.binding = b2
        self.assertIn("budget", self.denied(self.req(budget_cap=1)))

class TestProvenance(unittest.TestCase):
    def sha(self, p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    def test_live_hashes_match_mission005_record(self):
        rec = json.loads((REC / "mission005/auth/results.json").read_text())
        for rel, h in rec["live_sha256"].items():
            self.assertEqual(self.sha(MISSION / rel), h, rel)
    def test_repo_copies_still_legacy_DEFECT_PRESENT(self):
        """Failing-first: mission005 CONDITIONAL debt. This asserts the defect
        EXISTS (repo/remote copies != live guarded). When coordinator syncs,
        this test must be flipped -- it failing then is the closure signal."""
        live = self.sha(MISSION / "continuous-autonomous-agents/agents.py")
        repos = [REC.parent / "repo/smart-meter-soc/recovery/mission/continuous-autonomous-agents/agents.py",
                 Path.home() / "workspace/analog-ai-research/ai-analog-engineer-research/docs/mission/continuous-autonomous-agents/agents.py"]
        for r in repos:
            if r.exists():
                self.assertNotEqual(self.sha(r), live, f"{r} synced: flip this test, debt closed")
                self.assertIn(b"else None", r.read_bytes())  # legacy gated()->None bypass B1

if __name__ == "__main__":
    unittest.main(verbosity=2)
