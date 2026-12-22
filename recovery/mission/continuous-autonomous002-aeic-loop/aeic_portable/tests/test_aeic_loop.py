import json, math, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from aeic_loop import agents as A
from aeic_loop.circuit import analytic, check, characterize_lut, layout_geometry, lut_lookup, REQ
from aeic_loop.knowledge import KnowledgeBase, validate_record
from aeic_loop.loop import run_loop, optimize, independent_verify
from aeic_loop.promotion import evaluate_candidate

def test_registry_complete_and_acyclic():
    assert A.validate_registry() == []
    assert list(A.REGISTRY) == A.EXPECTED and len(A.REGISTRY) == 17
    for s in A.REGISTRY.values():
        assert s.inputs and s.outputs and s.auth_scope and s.budget and s.evidence_required
        assert s.failure_modes and s.validation and s.checkpoint_artifact and s.tests
        assert not (set(s.auth_scope) & set(A.RESERVED))
        assert s.budget.carryover is False
    reg = json.loads((ROOT / "registry.json").read_text())
    assert reg["n_agents"] == 17 and [a["name"] for a in reg["agents"]] == A.EXPECTED
    assert reg == A.registry_json()  # JSON and code cannot drift

def test_dispatch_reserved_gate_blocked():
    for action in ("production_adoption", "freeze_signing", "foundry_send", "push", "tapeout"):
        r = A.dispatch("analog", action)
        assert r["verdict"] == "OWNER_APPROVAL_REQUIRED" and r["live_spend"] == 0
    assert A.dispatch("analog", "size_circuit")["verdict"] == "PASS"
    assert A.dispatch("analog", "some_unlisted_action")["verdict"] == "OWNER_APPROVAL_REQUIRED"
    assert A.dispatch("nope", "offline_analysis")["verdict"] == "ABSTAIN"

def test_budget_no_carryover():
    assert A.dispatch("sim", "run_bounded_sim", spent_sims=15, requested_sims=2)["verdict"] == "FAIL"
    assert A.dispatch("sim", "run_bounded_sim", spent_sims=14, requested_sims=2)["verdict"] == "PASS"
    assert A.dispatch("chief", "offline_analysis", requested_sims=1)["verdict"] == "FAIL"  # cap 0

def test_analytic_sizing_math():
    m = analytic(25.0, 1.0)
    assert abs(m["vov_V"] - 0.19661) < 1e-4 and m["iout_err_pct"] > 4.0
    assert check(m, REQ["iout_tol_pct_train"])  # initial sizing must fail
    f = analytic(64.0, 4.0)
    assert check(f, REQ["iout_tol_pct_train"]) == [] and f["rout_kohm"] > 500

def test_lut_no_extrapolation():
    lut = characterize_lut(Path("."))
    assert lut_lookup(lut, 0.7)["gm_id_per_V"] == 10.0
    assert lut_lookup(lut, 1.5)["verdict"] == "ABSTAIN"
    assert lut_lookup(lut, 0.4)["verdict"] == "ABSTAIN"

def test_holdout_blocks_promotion():
    best1, _, _ = optimize(require_holdout=False)
    p1 = evaluate_candidate(best1["W_um"], best1["L_um"], independent_verdict="PASS")
    assert p1["train_fails"] == [] and p1["holdout_fails"]  # train pass, holdout fail
    assert p1["promotable"] is False and p1["status"] == "REJECTED"
    best2, _, _ = optimize(require_holdout=True)
    p2 = evaluate_candidate(best2["W_um"], best2["L_um"], independent_verdict="PASS")
    assert p2["electrical_pass"] and p2["fresh_holdout_fails"] == {}
    # still not promotable: DRC/LVS/PEX NOT_RUN
    assert p2["promotable"] is False and p2["status"] == "RESEARCH_CANDIDATE_NOT_PROMOTABLE"
    assert len(p2["promotion_blockers"]) == 3
    # only a (hypothetical) full physver PASS + independent PASS promotes
    p3 = evaluate_candidate(best2["W_um"], best2["L_um"], independent_verdict="PASS",
                            physver={"drc_status": "PASS", "lvs_status": "PASS", "pex_status": "PASS"})
    assert p3["promotable"] is True
    p4 = evaluate_candidate(best2["W_um"], best2["L_um"], independent_verdict="FAIL",
                            physver={"drc_status": "PASS", "lvs_status": "PASS", "pex_status": "PASS"})
    assert p4["promotable"] is False

def test_layout_geometry_and_honest_status():
    g = layout_geometry(64.0, 4.0)
    assert g["toy_spacing_check"] == "PASS" and g["bbox_area_um2"] > 0
    assert g["drc_status"].startswith("NOT_RUN") and g["lvs_status"].startswith("NOT_RUN")
    assert g["pex_status"].startswith("NOT_RUN")
    assert len(g["rectangles"]) == 16

def test_knowledge_query_and_indexes():
    with tempfile.TemporaryDirectory() as d:
        kb = KnowledgeBase(Path(d) / "kb")
        kb.add({"id": "EQ-1", "kind": "equation", "title": "mirror eq", "body": {},
                "source": "test", "evidence_label": "[E]", "status": "active",
                "tags": ["mirror"], "created_by": "analog"})
        kb.add({"id": "EQ-0", "kind": "equation", "title": "old mirror eq", "body": {},
                "source": "test", "evidence_label": "[E]", "status": "superseded",
                "tags": ["mirror"], "created_by": "analog"})
        assert [r["id"] for r in kb.query("mirror", kind="equation")] == ["EQ-1"]  # superseded excluded
        assert len(kb.query("mirror", kind="equation", status=None)) == 2  # but retained
        try:
            kb.add({"id": "EQ-1", "kind": "equation", "title": "dup", "body": {}, "source": "t",
                    "evidence_label": "[E]", "status": "active", "tags": [], "created_by": "analog"})
            assert False, "duplicate id accepted"
        except ValueError:
            pass
        assert validate_record({"id": "X"})  # missing fields reported
        s = kb.write()
        assert s["index_sizes"]["equation"] == 2
        for f in ("schema.json", "failure_db.jsonl", "indexes.json", "equation_index.json",
                  "lut_index.json", "topology_index.json", "layout_pattern_index.json"):
            assert (Path(d) / "kb" / f).is_file(), f

def test_failure_db_append_and_query():
    with tempfile.TemporaryDirectory() as d:
        r = run_loop(Path(d))
        lines = (Path(d) / "knowledge" / "failure_db.jsonl").read_text().strip().splitlines()
        recs = [json.loads(x) for x in lines]
        assert len(recs) == 2 and all(x["status"] == "failed" for x in recs)
        assert {x["id"] for x in recs} == {"FAIL-MIRROR-L1-001", "FAIL-MIRROR-HOLDOUT-001"}

def test_independent_verify_catches_tamper():
    with tempfile.TemporaryDirectory() as d:
        r = run_loop(Path(d))
        if r["ngspice_final"]["status"] != "RAN":
            return  # behavioural-only environment; loop test asserts honesty instead
        log = Path(d) / "ngspice" / r["ngspice_final"]["metrics"]["log"]
        good = independent_verify(log, r["ngspice_final"]["metrics"])
        assert good["verdict"] == "PASS"
        tampered = dict(r["ngspice_final"]["metrics"], iout_uA=90.0)
        assert independent_verify(log, tampered)["verdict"] == "FAIL"

def test_closed_loop_end_to_end():
    with tempfile.TemporaryDirectory() as d:
        r = run_loop(Path(d))
        stages = [t["stage"] for t in r["trace"]]
        assert stages == ["requirements", "architecture", "equation", "characterization",
                          "sizing_initial", "simulation_initial", "diagnosis_initial",
                          "optimization_round1_train_only", "holdout_regression_round1",
                          "optimization_round2_holdout_disclosed", "simulation_final",
                          "independent_verify", "layout_geometry", "drc_lvs", "pex",
                          "promotion_gate", "knowledge"]
        assert r["initial"]["iout_err_pct"] > REQ["iout_tol_pct_train"]
        assert r["promotion"]["status"] == "RESEARCH_CANDIDATE_NOT_PROMOTABLE"
        assert r["sim_budget"]["spent"] <= r["sim_budget"]["cap"]
        if r["ngspice_final"]["status"] == "RAN":
            # analytic vs ngspice agree (same generic equations - stated, not silicon)
            assert abs(r["ngspice_final"]["metrics"]["iout_uA"] - r["final"]["iout_uA"]) < 0.5
            assert r["independent_verify"]["verdict"] == "PASS"
        else:
            assert r["independent_verify"]["verdict"] == "ABSTAIN"

def test_manifest_covers_artifacts():
    man = (ROOT / "MANIFEST.sha256").read_text()
    for name in ("registry.json", "artifacts/loop_trace.json", "artifacts/checkpoint.json",
                 "artifacts/knowledge/failure_db.jsonl"):
        assert name in man, name

if __name__ == "__main__":
    fns = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_")]
    for name, fn in fns:
        fn(); print(f"PASS {name}")
    print(f"{len(fns)}/{len(fns)} tests passed")
