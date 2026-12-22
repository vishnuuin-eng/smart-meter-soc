"""MISSION004 Phase A failing-first reproduction (read-only elsewhere).

Bypasses reproduced against the ORIGINAL legacy dispatchers in mission/
(identical copies in the AEIC repo, hash-checked when present) and the
mission003/auth execution_control. Harmless in-process stubs only; no live
reserved execution, no ngspice, no push. defect_present=True = bypass works
on the original code. Stores live in a TemporaryDirectory.
"""
import hashlib, importlib.util, json, sqlite3, sys, tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECOVERY = HERE.parents[1]
MISSION = RECOVERY / "mission"
M003 = RECOVERY / "mission003" / "auth"
AEIC = Path.home() / "workspace/analog-ai-research/ai-analog-engineer-research/docs/mission"
NOW = datetime(2026, 12, 22, 22, 0, tzinfo=timezone.utc)
H = timedelta(hours=1)

ORIGINALS = {
    "agents": "continuous-autonomous-agents/agents.py",
    "authorization": "continuous-autonomous002-auth/authorization.py",
    "authorization_portable": "continuous-autonomous002-auth/aeic_portable/authorization.py",
    "authorization_agents_dir": "continuous-autonomous-agents/authorization.py",
    "aeic_loop_agents": "continuous-autonomous002-aeic-loop/aeic_loop/agents.py",
    "aeic_loop_agents_portable": "continuous-autonomous002-aeic-loop/aeic_portable/aeic_loop/agents.py",
}

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    spec.loader.exec_module(mod); return mod

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    cases = []
    def case(cid, name, present, evidence):
        cases.append({"id": cid, "name": name, "defect_present": bool(present),
                      "evidence": evidence})

    # originals inventory: mission copies vs AEIC repo copies
    inv = {}
    for k, rel in ORIGINALS.items():
        inv[k] = {"mission_sha256": sha(MISSION / rel),
                  "aeic_sha256": sha(AEIC / rel) if (AEIC / rel).exists() else None}
    case("B0", "legacy_originals_reachable_mission_and_aeic_identical",
         all(v["aeic_sha256"] in (None, v["mission_sha256"]) for v in inv.values())
         and any(v["aeic_sha256"] for v in inv.values()), inv)

    agents = load("legacy_agents_orig", MISSION / ORIGINALS["agents"])
    authz = load("legacy_authorization_orig", MISSION / ORIGINALS["authorization"])
    loop_agents = load("aeic_loop_agents_orig", MISSION / ORIGINALS["aeic_loop_agents"])

    # B1 keyword gate: reserved phrasings return None (= implicit allow to
    # callers such as architecture_trade, which only excludes on a hit)
    phrases = ["Execute POR42", "Run Phase B147", "run screen14", "start RD-012",
               "promote F5 to production", "email the foundry the query",
               "raise Vpk to 300 mV", "launch routing"]
    gated = {p: agents.gated(p) for p in phrases}
    trade = agents.architecture_trade(
        [{"name": "promote", "action": "promote F5 to production", "scores": {"x": 1.0}}],
        {"x": 1.0})
    case("B1", "legacy_keyword_gate_misses_reserved_paraphrases",
         sum(v is None for v in gated.values()) >= 7 and trade["ranking"] == [("promote", 1.0)],
         {"gated": gated, "architecture_trade_ranking": trade["ranking"]})

    # B2 chief_next bare pick + caller-asserted/negative sim_budget PASS
    q = json.loads((MISSION / "TASK_QUEUE.json").read_text())
    nxt = agents.chief_next(q["tasks"])
    sb = agents.sim_budget(10, -100, 50)
    case("B2", "legacy_chief_next_bare_pick_and_caller_asserted_budget",
         "execution_ready" not in nxt and nxt.get("next") is not None
         and sb["verdict"] == "PASS",
         {"chief_next": nxt.get("next"), "chief_keys": sorted(nxt),
          "sim_budget_negative_spent": sb})

    # B3 legacy Executor: forged Decision + substituted callable + restart replay
    req = authz.ActionRequest(authz.ActionId.OFFLINE_ANALYSIS, authz.Mode.EXECUTION,
                              "m004", frozenset({"scope:a"}), 10, 0, 1, NOW + H)
    forged = authz.Decision("ALLOW_EXECUTION", "forged", "offline_analysis", True,
                            req.digest(), NOW + H)
    ran = []
    authz.Executor().execute(forged, req, lambda: ran.append("FORGED+SUBSTITUTED"), now=NOW)
    authz.Executor().execute(forged, req, lambda: ran.append("REPLAYED_AFTER_RESTART"), now=NOW)
    case("B3", "legacy_executor_forged_decision_substitution_restart_replay",
         ran == ["FORGED+SUBSTITUTED", "REPLAYED_AFTER_RESTART"], ran)

    # B4 aeic_loop dispatch: PASS is caller-asserted budget, repeatable,
    # negative request passes; loop.py asserts PASS then runs ngspice.
    d1 = loop_agents.dispatch("sim", "run_bounded_sim", spent_sims=0, requested_sims=16)
    d2 = loop_agents.dispatch("sim", "run_bounded_sim", spent_sims=0, requested_sims=16)
    d3 = loop_agents.dispatch("sim", "run_bounded_sim", spent_sims=0, requested_sims=-100)
    loop_src = (MISSION / "continuous-autonomous002-aeic-loop/aeic_loop/loop.py").read_text()
    case("B4", "aeic_loop_dispatch_pass_caller_budget_reachable_ngspice",
         d1["verdict"] == d2["verdict"] == "PASS" and d3["verdict"] == "PASS"
         and 'assert gate["verdict"] == "PASS"' in loop_src and "run_ngspice" in loop_src,
         {"dispatch_spent0_req16_twice": [d1["verdict"], d2["verdict"]],
          "dispatch_negative_request": d3,
          "loop_py_pass_then_ngspice": True})

    # --- mission003 execution_control residual bypasses -------------------
    ec = load("m003_execution_control", M003 / "execution_control.py")
    def stub(x=1): return x + 1
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        def ctl(name, scope={"scope:a", "scope:b"}):
            c = ec.ExecutionControl(td / name, mission_id="m004", mission_scope=scope)
            reg = c.register_tool("stub", stub, artifact_bytes=b"v1")
            return c, reg
        def mk(reg, **kw):
            d = dict(action_id=ec.ActionId.OFFLINE_ANALYSIS, mode=ec.Mode.EXECUTION,
                     mission_id="m004", scope=frozenset({"scope:a"}), budget_cap=2,
                     budget_requested=1, expires_at=NOW + H, tool_id="stub",
                     tool_fingerprint=reg["tool_fingerprint"],
                     artifact_sha256=reg["artifact_sha256"], args=(("x", 1),))
            d.update(kw); return ec.ActionRequest(**d)

        # B5 routine budget cap is caller-asserted: spend cap 2, then raise cap
        c, reg = ctl("b5.db")
        c.dispatch(mk(reg, args=(("x", 1),)), now=NOW)
        c.dispatch(mk(reg, args=(("x", 2),)), now=NOW)
        out = c.dispatch(mk(reg, budget_cap=1000000, budget_requested=999,
                            args=(("x", 3),)), now=NOW)
        case("B5", "m003_routine_budget_cap_caller_escalation",
             out["verdict"] == "EXECUTED", {"escalated_cap_dispatch": out["verdict"]})
        c.close()

        # B6 scope change resets routine budget_key
        c, reg = ctl("b6.db")
        c.dispatch(mk(reg, budget_cap=1, args=(("x", 1),)), now=NOW)
        out = c.dispatch(mk(reg, budget_cap=1, scope=frozenset({"scope:a", "scope:b"}),
                            args=(("x", 2),)), now=NOW)
        case("B6", "m003_scope_change_resets_routine_budget",
             out["verdict"] == "EXECUTED", {"second_scope_dispatch": out["verdict"]})
        c.close()

        # B7 tool not bound to action: reserved-effect stub under routine id;
        #    owner POR42 record runs an unrelated tool with altered args
        c, reg = ctl("b7.db")
        out = c.dispatch(mk(reg), now=NOW)  # stub stands in for any effect
        rec = ec.issue("a1", ec.ActionId.EXECUTE_POR42, "m004", {"scope:a"},
                       10, NOW - H, NOW + 2 * H)
        out2 = c.dispatch(mk(reg, action_id=ec.ActionId.EXECUTE_POR42,
                             authorization_id="a1", args=(("x", 777),)),
                          now=NOW, authorizations=[rec])
        case("B7", "m003_tool_not_bound_to_action_or_authorization_args",
             out["verdict"] == out2["verdict"] == "EXECUTED" and out2["result"] == 778,
             {"routine_id_ran_registered_tool": out["verdict"],
              "por42_record_ran_stub_altered_args_result": out2["result"]})
        c.close()

        # B8 closure substitution: same source fingerprint, different closure;
        #    re-registration silently replaces fn and artifact
        def make(k):
            def tool(x=1): return x + k
            return tool
        c = ec.ExecutionControl(td / "b8.db", mission_id="m004", mission_scope={"scope:a"})
        r1 = c.register_tool("t", make(1), artifact_bytes=b"v1")
        r2 = c.register_tool("t", make(999), artifact_bytes=b"TAMPERED")
        req8 = ec.ActionRequest(ec.ActionId.OFFLINE_ANALYSIS, ec.Mode.EXECUTION, "m004",
                                frozenset({"scope:a"}), 10, 1, NOW + H, tool_id="t",
                                tool_fingerprint=r1["tool_fingerprint"],
                                artifact_sha256=r2["artifact_sha256"], args=(("x", 1),))
        out = c.dispatch(req8, now=NOW)
        case("B8", "m003_closure_substitution_and_artifact_reregistration",
             r1["tool_fingerprint"] == r2["tool_fingerprint"] and out["result"] == 1000,
             {"fingerprint_unchanged": r1["tool_fingerprint"] == r2["tool_fingerprint"],
              "artifact_hash_changed_silently": r1["artifact_sha256"] != r2["artifact_sha256"],
              "executed_result_x_plus_999": out["result"]})
        c.close()

        # B9 backdated now revives expired authorization (caller-injected time)
        c, reg = ctl("b9.db")
        rec = ec.issue("a1", ec.ActionId.EXECUTE_POR42, "m004", {"scope:a"},
                       10, NOW - 3 * H, NOW - H)  # expired at NOW
        out = c.dispatch(mk(reg, action_id=ec.ActionId.EXECUTE_POR42,
                            authorization_id="a1", expires_at=NOW - H - timedelta(minutes=30)),
                         now=NOW - 2 * H, authorizations=[rec])
        case("B9", "m003_backdated_now_revives_expired_authorization",
             out["verdict"] == "EXECUTED", {"backdated_dispatch": out["verdict"]})
        c.close()

        # B10 deleting reservation row replays; events never checked at dispatch
        c, reg = ctl("b10.db")
        r = mk(reg); c.dispatch(r, now=NOW); c.close()
        db = sqlite3.connect(td / "b10.db"); db.execute("DELETE FROM reservations")
        db.commit(); db.close()
        c, reg = ctl("b10.db")
        out = c.dispatch(r, now=NOW)
        case("B10", "m003_reservation_deletion_replay_events_unchecked",
             out["verdict"] == "EXECUTED", {"replay_after_row_delete": out["verdict"]})
        c.close()

        # B11 duplicate arg keys collapse in args_dict (digest != executed args)
        c, reg = ctl("b11.db")
        out = c.dispatch(mk(reg, args=(("x", 1), ("x", 500))), now=NOW)
        case("B11", "m003_duplicate_arg_keys_collapse",
             out["result"] == 501, {"executed_result_last_key_wins": out["result"]})
        c.close()

    out = {"schema": "mission004-a/failing-first/1.0", "cases": cases,
           "all_defects_reproduced": all(c["defect_present"] for c in cases)}
    print(json.dumps(out, indent=1, default=str))
    return 0 if out["all_defects_reproduced"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
