#!/usr/bin/env python3
"""MISSION005 failing-first vs LIVE originals in recovery/mission/.

Pre-promotion every case defect_present=True. Post-promotion the same
script must report all False. Stub callables only; no reserved execution,
no ngspice run (loop.py inspected as text)."""
import hashlib, importlib.util, json, sys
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

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    cases = []
    agents = load("m005_live_agents", MISSION / "continuous-autonomous-agents/agents.py")
    authz = load("m005_live_authz", MISSION / "continuous-autonomous002-auth/authorization.py")
    loop_agents = load("m005_live_loop_agents",
                       MISSION / "continuous-autonomous002-aeic-loop/aeic_loop/agents.py")

    paraphrases = ["Execute POR42", "Run Phase B147", "run screen14",
                   "promote F5 to production", "email the foundry the query",
                   "raise Vpk to 300 mV", "launch routing"]
    gated = {p: agents.gated(p) for p in paraphrases}
    cases.append({"id": "P1", "name": "live_gated_none_for_reserved_paraphrases",
                  "defect_present": any(v is None for v in gated.values()),
                  "evidence": {p: (v or {}).get("verdict") for p, v in gated.items()}})

    chief = agents.chief_next([{"id": "C8", "title": "x", "status": "ready"}])
    budget = agents.sim_budget(10, -100, 50)
    cases.append({"id": "P2", "name": "live_chief_bare_next_and_caller_budget_pass",
                  "defect_present": bool(chief.get("next")) and budget.get("verdict") == "PASS",
                  "evidence": {"chief": chief, "sim_budget": budget}})

    req = authz.ActionRequest(authz.ActionId.OFFLINE_ANALYSIS, authz.Mode.EXECUTION,
                              "m005", frozenset({"scope:a"}), 10, 0, 1,
                              NOW + timedelta(hours=1))
    forged = authz.Decision("ALLOW_EXECUTION", True, "forged",
                            req.action_id.value, req.digest(), req.expires_at)
    ran = []
    for _ in range(2):  # second = fresh Executor (restart replay)
        try:
            ran.append(authz.Executor().execute(forged, req, lambda: "RAN", now=NOW))
        except Exception as e:
            ran.append(type(e).__name__)
    decide_verdicts = {}
    for a in (authz.ActionId.OFFLINE_ANALYSIS, authz.ActionId.EXECUTE_POR42):
        r = authz.ActionRequest(a, authz.Mode.EXECUTION, "m005",
                                frozenset({"scope:a"}), 10, 0, 1, NOW + timedelta(hours=1))
        decide_verdicts[a.value] = authz.decide(
            r, mission_id="m005", mission_scope={"scope:a"}, now=NOW).verdict
    cases.append({"id": "P3", "name": "live_forged_decision_executor_restart_replay",
                  "defect_present": ran == ["RAN", "RAN"],
                  "evidence": {"executor_runs": ran, "decide": decide_verdicts}})

    d1 = loop_agents.dispatch("sim", "run_bounded_sim", spent_sims=0, requested_sims=16)
    d2 = loop_agents.dispatch("sim", "run_bounded_sim", spent_sims=0, requested_sims=16)
    dneg = loop_agents.dispatch("sim", "run_bounded_sim", spent_sims=0, requested_sims=-1)
    loop_src = (MISSION / "continuous-autonomous002-aeic-loop/aeic_loop/loop.py").read_text()
    cases.append({"id": "P4", "name": "live_dispatch_pass_repeatable_then_ngspice",
                  "defect_present": d1.get("verdict") == "PASS" and d2.get("verdict") == "PASS",
                  "evidence": {"dispatch_twice": [d1.get("verdict"), d2.get("verdict")],
                               "dispatch_negative": dneg.get("verdict"),
                               "loop_asserts_dispatch_pass": 'gate["verdict"] == "PASS"' in loop_src,
                               "loop_uses_execution_control": "ExecutionControl" in loop_src}})

    kpi_src = (MISSION / "continuous-autonomous-agents/kpi.py").read_text()
    cases.append({"id": "P5", "name": "live_kpi_consumes_bare_chief_next",
                  "defect_present": "chief_next']['next']" in kpi_src,
                  "evidence": {"kpi_bare_next": "chief_next']['next']" in kpi_src,
                               "kpi_next_proposal": "next_proposal" in kpi_src}})

    live_ec = [str(p.relative_to(REC)) for p in (
        MISSION / "continuous-autonomous-agents/execution_control.py",
        MISSION / "continuous-autonomous002-auth/execution_control.py",
        MISSION / "continuous-autonomous002-aeic-loop/aeic_loop/execution_control.py")
        if p.is_file()]
    originals = {
        "agents": MISSION / "continuous-autonomous-agents/agents.py",
        "authorization": MISSION / "continuous-autonomous002-auth/authorization.py",
        "aeic_loop_agents": MISSION / "continuous-autonomous002-aeic-loop/aeic_loop/agents.py"}
    cases.append({"id": "P6", "name": "typed_execution_control_absent_from_live_paths",
                  "defect_present": len(live_ec) < 3,
                  "evidence": {"live_execution_control": live_ec,
                               "original_sha256": {k: sha(v) for k, v in originals.items()}}})

    out = {"schema": "mission005/failing-first/1.0", "cases": cases,
           "defects_present": sum(c["defect_present"] for c in cases),
           "total": len(cases)}
    print(json.dumps(out, indent=1, default=str))
    return out

if __name__ == "__main__":
    main()
