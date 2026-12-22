import json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import agents as A, kpi

def test_registry_complete():
    assert list(A.REGISTRY) == A.EXPECTED and len(A.REGISTRY) == 17
    assert all(callable(a.capability) and a.inputs and a.outputs for a in A.REGISTRY.values())

def test_chief_never_picks_blocked():
    tasks = [{"id": "X", "status": "blocked_owner"}, {"id": "Y", "status": "ready_prep_only"},
             {"id": "Z", "status": "hold"}]
    r = A.chief_next(tasks); assert r["next"] == "Y" and r["blocked_or_hold"] == ["X", "Z"]

def test_architecture_excludes_reserved():
    r = A.architecture_trade(
        [{"name": "a", "scores": {"ppa": 1.0}, "action": "offline analysis"},
         {"name": "b", "scores": {"ppa": 9.0}, "action": "adopt F5 into production claim"}],
        {"ppa": 1.0})
    assert r["ranking"] == [("a", 1.0)] and r["excluded_reserved"] == ["b"]
    assert A.architecture_trade([], {"ppa": 0.5})["verdict"] == "ABSTAIN"

def test_analog_sndr_math_and_abstain():
    # ND chosen so SNDR is exactly 85 dB at 201 mVpk
    nd = 201e3 / math.sqrt(2) / 10 ** (85 / 20)
    assert abs(A.analog_sndr(nd)["sndr_db"] - 85.0) < 0.01
    assert A.analog_sndr(nd * 2)["verdict"] == "FAIL"  # -6 dB
    assert A.analog_sndr(None)["verdict"] == "ABSTAIN"

def test_device_abstains_outside_lut():
    t = [(0.4, 20.0), (0.6, 12.0)]
    assert A.device_gmid(t, 0.5)["gm_id"] == 16.0
    assert A.device_gmid(t, 0.9)["verdict"] == "ABSTAIN"

def test_opt_pareto_and_missing():
    r = A.opt_pareto([{"name": "a", "area": 1, "pwr": 2}, {"name": "b", "area": 2, "pwr": 1},
                      {"name": "c", "area": 3, "pwr": 3}, {"name": "d", "area": 1}],
                     ["area", "pwr"])
    assert r["pareto"] == ["a", "b"] and r["abstained"] == ["d"]

def test_sim_budget_no_carryover():
    assert A.sim_budget(200, 165, 35)["verdict"] == "PASS"
    r = A.sim_budget(200, 165, 36, prior_unspent=35)
    assert r["verdict"] == "FAIL" and "expired" in r["reason"]

def test_verify_failure_parse():
    assert A.verify_claims("| C1 | x | REPRODUCED | e |")["claim_rows"] == 1
    d = A.failure_defects("| D-30 | Critical | x |\nD-13 CLOSED")
    assert d["by_severity"]["Critical"] == 1 and d["closed_mentions"] == ["D-13"]

def test_physver_gate():
    assert A.physver_gate(0, False)["verdict"] == "BLOCKED"
    assert A.physver_gate(259, True)["verdict"] == "FAIL"
    assert A.physver_gate(None, True)["verdict"] == "ABSTAIN"

def test_layout_reuse_nominal_overflows():
    r = A.layout_afe("nominal")
    assert r["fit_claimed"] is False and r["gap_kum2"] > 0 and r["verdict"] == "FAIL"
    assert A.layout_afe("low")["gap_kum2"] < 0  # low fits keepout, not reserve
    assert A.layout_afe("low")["gap_vs_reserve_kum2"] > 0

def test_digital_system():
    assert A.digital_fw(14718)["reserve_bytes"] == 1666
    assert A.digital_fw(14718)["verdict"] == "PASS"
    # 0.2 deg at PF0.5 -> tan(60)*0.00349 = 0.604% (mission record)
    assert abs(A.system_energy(0.2)["power_err_pct"] - 0.604) < 0.001
    assert A.system_energy(None)["verdict"] == "ABSTAIN"

def test_infra_knowledge_audit_learning():
    assert A.infra_manifest([Path(__file__)])["verdict"] == "PASS"
    assert A.infra_manifest(["/nonexistent/x"])["verdict"] == "FAIL"
    assert A.audit_action("push to github")["verdict"] == "OWNER_APPROVAL_REQUIRED"
    assert A.audit_action("offline ledger analysis")["verdict"] == "PASS"
    assert A.learning_lesson({"a": 1}, {"a": 3}, "a")["delta"] == 2
    assert A.learning_lesson({}, {"a": 3}, "a")["verdict"] == "ABSTAIN"
    assert A.knowledge_index()["verdict"] in ("INFO", "ABSTAIN")

def test_research_search_finds_register():
    r = A.research_search("fnoicor")
    assert r["n_hits"] > 0

def test_kpi_measured_from_ledgers():
    k = kpi.measure()
    tasks = json.loads((A.MISSION / "TASK_QUEUE.json").read_text())["tasks"]
    assert k["tasks"]["total"] == len(tasks)
    assert k["experiments_logged"] == 6
    assert k["aeic"]["registry_equations"] == 36 and k["aeic"]["headline_cpa"] == "unknown"
    assert k["afe_layout"]["nominal"]["gap_kum2"] > 0
    md = kpi.render_md(k); assert "No fit claimed" in md
