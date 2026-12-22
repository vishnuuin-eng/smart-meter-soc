#!/usr/bin/env python3
"""MISSION005 promotion: retire legacy bypasses in LIVE meter mission dirs.

Scope (permitted): recovery/mission/continuous-autonomous-agents,
continuous-autonomous002-auth, continuous-autonomous002-aeic-loop.
NOT touched: repo/smart-meter-soc and AEIC repo copies (elsewhere; dirty /
non-git checkouts) -- coordinator must sync those, see PROVENANCE.md.
Idempotent: re-running on promoted tree is a no-op for content copies.
"""
import hashlib, json
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parent.parent
MISSION = REC / "mission"
M004 = REC / "mission004" / "auth"

BANNER = ("# MISSION005 PROMOTED: legacy execution path retired here; typed\n"
          "# boundary is sibling execution_control.py (ExecutionControl.dispatch,\n"
          "# durable replay/budget). Source: mission004/auth guarded copy.\n"
          "# Repo copies elsewhere not synced by this slice (PROVENANCE.md).\n")

def sha(b): return hashlib.sha256(b).hexdigest()

def guarded(src: Path) -> bytes:
    lines = src.read_text().splitlines(keepends=True)
    i = 0
    while i < len(lines) and lines[i].startswith("# MISSION004"):
        i += 1
    # banner may wrap onto following comment lines without the marker
    while i < len(lines) and lines[i].startswith("#") and not lines[i].startswith('"""'):
        i += 1
        if i >= 10:
            break
    return (BANNER + "".join(lines[i:])).encode()

def write(p: Path, data: bytes, log, what):
    old = p.read_bytes() if p.exists() else None
    if old != data:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    log.append({"path": str(p.relative_to(REC)), "what": what,
                "sha256_before": sha(old) if old else None,
                "sha256_after": sha(data), "changed": old != data})

def sub(p: Path, pairs, log, what):
    t = p.read_text(); orig = t
    for a, b in pairs:
        if b in t:
            continue  # already promoted (b may contain a; idempotent)
        if a in t:
            t = t.replace(a, b)
        else:
            raise SystemExit(f"pattern not found in {p}: {a[:80]!r}")
    write(p, t.encode(), log, what)

def main():
    log = []
    agents_g = guarded(M004 / "legacy/agents.py")
    authz_g = guarded(M004 / "legacy/authorization.py")
    loop_g = guarded(M004 / "legacy/aeic_loop_agents.py")
    ec = (("# MISSION005 PROMOTED copy of mission004/auth/execution_control.py\n"
           "# (typed deny-default boundary). Keep all promoted copies identical;\n"
           "# provenance + repo-sync debt: mission005/auth/PROVENANCE.md.\n")
          + (M004 / "execution_control.py").read_text()).encode()

    write(MISSION / "continuous-autonomous-agents/agents.py", agents_g, log, "guarded_agents")
    for rel in ("continuous-autonomous-agents/authorization.py",
                "continuous-autonomous002-auth/authorization.py",
                "continuous-autonomous002-auth/aeic_portable/authorization.py"):
        write(MISSION / rel, authz_g, log, "guarded_authorization")
    for rel in ("continuous-autonomous002-aeic-loop/aeic_loop/agents.py",
                "continuous-autonomous002-aeic-loop/aeic_portable/aeic_loop/agents.py"):
        write(MISSION / rel, loop_g, log, "guarded_aeic_loop_agents")
    for rel in ("continuous-autonomous-agents/execution_control.py",
                "continuous-autonomous002-auth/execution_control.py",
                "continuous-autonomous002-auth/aeic_portable/execution_control.py",
                "continuous-autonomous002-aeic-loop/aeic_loop/execution_control.py",
                "continuous-autonomous002-aeic-loop/aeic_portable/aeic_loop/execution_control.py"):
        write(MISSION / rel, ec, log, "promoted_execution_control")

    # kpi.py: consume proposal, never bare next
    sub(MISSION / "continuous-autonomous-agents/kpi.py", [
        ("f\"| Chief next unblocked | {k['chief_next']['next']}",
         "f\"| Chief next proposal (not execution) | {k['chief_next']['next_proposal']}"),
        ("\"chief_next\": k[\"chief_next\"][\"next\"]}",
         "\"chief_next_proposal\": k[\"chief_next\"][\"next_proposal\"],\n                      \"execution_ready\": False}"),
    ], log, "kpi_proposal_only")

    # repair duplicates from any prior non-idempotent run
    for rel in ("continuous-autonomous002-aeic-loop/aeic_loop/loop.py",
                "continuous-autonomous002-aeic-loop/aeic_portable/aeic_loop/loop.py"):
        pth = MISSION / rel; txt = pth.read_text()
        for dup in ("from . import execution_control as EC\n",
                    "import hashlib, json, math, re\nfrom datetime import datetime, timedelta, timezone\n"):
            while dup + dup in txt: txt = txt.replace(dup + dup, dup)
        import re as _re
        helper = _re.search(r"(\ndef _ngspice_tool.*?return out\[\"metrics\"\], out\[\"status\"\]\n)", txt, _re.S)
        if helper and txt.count("def _ngspice_tool") > 1:
            txt = txt.replace(helper.group(1), "", txt.count("def _ngspice_tool") - 1)
        ctl = _re.search(r"(    ctl = EC\.ExecutionControl\(.*?artifact_path=Path\(__file__\)\.parent / \"circuit\.py\"\)\n)", txt, _re.S)
        if ctl and txt.count("ctl = EC.ExecutionControl") > 1:
            txt = txt.replace(ctl.group(1), "", txt.count("ctl = EC.ExecutionControl") - 1)
        write(pth, txt.encode(), log, "loop_dedupe_repair")

    # loop.py (both copies): ngspice only via typed ExecutionControl.dispatch
    for rel in ("continuous-autonomous002-aeic-loop/aeic_loop/loop.py",
                "continuous-autonomous002-aeic-loop/aeic_portable/aeic_loop/loop.py"):
        sub(MISSION / rel, [
            ("import hashlib, json, math, re",
             "import hashlib, json, math, re\nfrom datetime import datetime, timedelta, timezone"),
            ("from .promotion import evaluate_candidate, fresh_holdout",
             "from .promotion import evaluate_candidate, fresh_holdout\n"
             "from . import execution_control as EC"),
            ('''SIM_BUDGET_CAP = 4  # ngspice runs for the whole demo; unspent expires''',
             '''SIM_BUDGET_CAP = 4  # ngspice runs for the whole demo; unspent expires

def _ngspice_tool(W_um, L_um, outdir, tag):
    metrics, status = run_ngspice(W_um, L_um, outdir, tag)
    return {"metrics": metrics, "status": status}

def _run_ngspice_typed(ctl, binding, W_um, L_um, outdir, tag):
    """MISSION005: sole ngspice path = typed dispatch (durable budget/replay).
    Legacy A.dispatch is proposal-only and must never gate execution."""
    now = datetime.now(timezone.utc)
    req = EC.ActionRequest(
        EC.ActionId.ROUTINE_SIMULATION, EC.Mode.EXECUTION, "aeic-loop-demo",
        frozenset({"aeic_loop_demo"}), SIM_BUDGET_CAP, 1,
        now + timedelta(hours=1), tool_id="run_ngspice",
        tool_fingerprint=binding["tool_fingerprint"],
        artifact_sha256=binding["artifact_sha256"],
        args=(("W_um", W_um), ("L_um", L_um),
              ("outdir", str(outdir)), ("tag", tag)))
    out = ctl.dispatch(req, now=now)["result"]
    return out["metrics"], out["status"]'''),
            ('''    trace, kb = [], KnowledgeBase(out / "knowledge")
    sims_spent = 0''',
             '''    trace, kb = [], KnowledgeBase(out / "knowledge")
    sims_spent = 0
    ctl = EC.ExecutionControl(
        out / "auth_store.sqlite", mission_id="aeic-loop-demo",
        mission_scope={"aeic_loop_demo"},
        routine_budget_caps={EC.ActionId.ROUTINE_SIMULATION: SIM_BUDGET_CAP})
    binding = ctl.register_tool(
        "run_ngspice", _ngspice_tool,
        allowed_actions={EC.ActionId.ROUTINE_SIMULATION},
        artifact_path=Path(__file__).parent / "circuit.py")'''),
            ('''    gate = A.dispatch("sim", "run_bounded_sim", spent_sims=sims_spent, requested_sims=1)
    assert gate["verdict"] == "PASS", gate
    sim0, status0 = run_ngspice(W0, L0, out / "ngspice", "initial")''',
             '''    sim0, status0 = _run_ngspice_typed(ctl, binding, W0, L0, out / "ngspice", "initial")'''),
            ('''    gate = A.dispatch("sim", "run_bounded_sim", spent_sims=sims_spent, requested_sims=1)
    assert gate["verdict"] == "PASS", gate
    sim2, status2 = run_ngspice(best2["W_um"], best2["L_um"], out / "ngspice", "final")''',
             '''    sim2, status2 = _run_ngspice_typed(ctl, binding, best2["W_um"], best2["L_um"], out / "ngspice", "final")'''),
        ], log, "loop_typed_dispatch")

    # legacy tests: assert retired behaviour, not old PASS/ALLOW
    sub(MISSION / "continuous-autonomous-agents/test_agents.py", [
        ('r = A.chief_next(tasks); assert r["next"] == "Y" and r["blocked_or_hold"] == ["X", "Z"]',
         'r = A.chief_next(tasks); assert r["next"] is None and r["next_proposal"] == "Y" and r["execution_ready"] is False and r["blocked_or_hold"] == ["X", "Z"]  # MISSION005 proposal-only'),
        ('''def test_sim_budget_no_carryover():
    assert A.sim_budget(200, 165, 35)["verdict"] == "PASS"
    r = A.sim_budget(200, 165, 36, prior_unspent=35)
    assert r["verdict"] == "FAIL" and "expired" in r["reason"]''',
         '''def test_sim_budget_no_carryover():
    # MISSION005: caller-asserted budget retired; durable store decides.
    for args in ((200, 165, 35), (200, 165, 36), (10, -100, 50)):
        r = A.sim_budget(*args)
        assert r["verdict"] == "DENY" and r["execution_ready"] is False'''),
        ('assert A.audit_action("offline ledger analysis")["verdict"] == "PASS"',
         'assert A.audit_action("offline ledger analysis")["verdict"] == "DENY"  # MISSION005 free text never authorizes'),
    ], log, "test_agents_retired")

    for rel in ("continuous-autonomous002-auth/test_authorization.py",
                "continuous-autonomous002-auth/aeic_portable/test_authorization.py"):
        sub(MISSION / rel, [
            ('''    def test_routine_execution_within_scope_budget_expiry(self):
        d = decide(req())
        self.assertEqual((d.verdict, d.execution_ready), ("ALLOW_EXECUTION", True))''',
             '''    def test_routine_execution_within_scope_budget_expiry(self):
        # MISSION005: legacy decide never ALLOW_EXECUTION (typed boundary).
        d = decide(req())
        self.assertEqual((d.verdict, d.execution_ready), ("DENY", False))
        self.assertIn("legacy_execution_retired", d.reason)'''),
            ('''        self.assertEqual(d.verdict, "ALLOW_EXECUTION")

    def test_stale_expired(self):''',
             '''        self.assertEqual(d.verdict, "OWNER_APPROVAL_REQUIRED")  # MISSION005 retired
        self.assertIn("legacy_execution_retired", d.reason)

    def test_stale_expired(self):'''),
            ('self.assertEqual(decide(req(expires_at=NOW - timedelta(seconds=1))).reason,\n                         "stale_request_expired")',
             'self.assertIn("legacy_execution_retired", decide(req(expires_at=NOW - timedelta(seconds=1))).reason)  # MISSION005'),
            ('self.assertEqual(d.reason, "stale_authorization_expired")',
             'self.assertIn("legacy_execution_retired", d.reason)  # MISSION005'),
            ('self.assertEqual(d.reason, "authorization_not_yet_valid")',
             'self.assertIn("legacy_execution_retired", d.reason)  # MISSION005'),
            ('self.assertEqual(decide(req(budget_requested=0)).verdict, "DENY")',
             'self.assertEqual(decide(req(budget_requested=0)).verdict, "DENY")  # retired path'),
            ('self.assertEqual(d.reason, "budget_exceeds_authorized_cap")',
             'self.assertIn("legacy_execution_retired", d.reason)  # MISSION005'),
            ('self.assertEqual(d.reason, "contradictory_authorization_validity_window")',
             'self.assertIn("legacy_execution_retired", d.reason)  # MISSION005'),
            ('self.assertEqual(d.reason, "authorization_scope_mismatch")',
             'self.assertIn("legacy_execution_retired", d.reason)  # MISSION005'),
            ('self.assertEqual(d.reason, "authorization_action_mismatch")',
             'self.assertIn("legacy_execution_retired", d.reason)  # MISSION005'),
            ('self.assertEqual(d.reason, "authorization_issuer_not_owner")',
             'self.assertIn("legacy_execution_retired", d.reason)  # MISSION005'),
            ('self.assertIn("tampered_record", d.reason)',
             'self.assertIn("legacy_execution_retired", d.reason)  # MISSION005 (tamper checks live in execution_control)'),
            ('''    def test_executor_single_use_and_binding(self):
        ex, r = Z.Executor(), req()
        d = decide(r)
        self.assertEqual(ex.execute(d, r, lambda: "ran", now=NOW), "ran")
        with self.assertRaises(Z.ExecutionDenied):      # replay
            ex.execute(d, r, lambda: "again", now=NOW)
        self.assertEqual(len(ex.log), 1)
        self.assertIn("entry_hash", ex.log[0])''',
             '''    def test_executor_single_use_and_binding(self):
        # MISSION005: legacy Executor retired; forged/fresh/restart all deny.
        ex, r = Z.Executor(), req()
        d = decide(r)
        for executor in (ex, Z.Executor()):
            with self.assertRaises(Z.ExecutionDenied):
                executor.execute(d, r, lambda: "ran", now=NOW)
        self.assertEqual(len(ex.log), 0)'''),
        ], log, "test_authorization_retired")

    for rel in ("continuous-autonomous002-aeic-loop/tests/test_aeic_loop.py",
                "continuous-autonomous002-aeic-loop/aeic_portable/tests/test_aeic_loop.py"):
        sub(MISSION / rel, [
            ('assert A.dispatch("analog", "size_circuit")["verdict"] == "PASS"',
             'r = A.dispatch("analog", "size_circuit"); assert r["verdict"] == "PROPOSAL_ONLY" and r["execution_ready"] is False  # MISSION005'),
            ('''def test_budget_no_carryover():
    assert A.dispatch("sim", "run_bounded_sim", spent_sims=15, requested_sims=2)["verdict"] == "FAIL"
    assert A.dispatch("sim", "run_bounded_sim", spent_sims=14, requested_sims=2)["verdict"] == "PASS"
    assert A.dispatch("chief", "offline_analysis", requested_sims=1)["verdict"] == "FAIL"  # cap 0''',
             '''def test_budget_no_carryover():
    # MISSION005: caller-asserted spent never yields PASS; typed store decides.
    for spent, req_ in ((15, 2), (14, 2), (0, 16), (0, -1)):
        r = A.dispatch("sim", "run_bounded_sim", spent_sims=spent, requested_sims=req_)
        assert r["verdict"] in ("PROPOSAL_ONLY", "DENY") and r["execution_ready"] is False
    assert A.dispatch("sim", "run_bounded_sim", spent_sims=0, requested_sims=-1)["verdict"] == "DENY"'''),
        ], log, "test_aeic_loop_retired")

    # manifests: refresh changed entries, add execution_control entries
    def refresh(manifest: Path, base: Path, add=()):
        lines, seen = [], set()
        for line in manifest.read_text().splitlines():
            if not line.strip():
                continue
            _, _, name = line.partition("  ")
            if "__pycache__" in name:
                continue  # MISSION005: pycache hashes churn; drop from manifest
            p = base / name
            if p.is_file():
                lines.append(f"{sha(p.read_bytes())}  {name}"); seen.add(name)
            else:
                lines.append(line); seen.add(name)
        for name in add:
            if name not in seen and (base / name).is_file():
                lines.append(f"{sha((base / name).read_bytes())}  {name}")
        write(manifest, ("\n".join(lines) + "\n").encode(), log, "manifest_refresh")

    refresh(MISSION / "continuous-autonomous-agents/MANIFEST.sha256",
            MISSION / "continuous-autonomous-agents",
            add=("authorization.py", "execution_control.py"))
    refresh(MISSION / "continuous-autonomous002-aeic-loop/MANIFEST.sha256",
            MISSION / "continuous-autonomous002-aeic-loop",
            add=("aeic_loop/execution_control.py",
                 "aeic_portable/aeic_loop/execution_control.py"))
    refresh(MISSION / "continuous-autonomous002-aeic-loop/aeic_portable/MANIFEST.sha256",
            MISSION / "continuous-autonomous002-aeic-loop/aeic_portable",
            add=("aeic_loop/execution_control.py",))

    out = {"schema": "mission005/promotion/1.0", "files": log,
           "changed": sum(1 for e in log if e["changed"]), "total": len(log)}
    (HERE / "promotion_log.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({"changed": out["changed"], "total": out["total"]}))
    return out

if __name__ == "__main__":
    main()
