#!/usr/bin/env python3
"""Offline5 tests — plain python3, stdlib only. Synthetic/offline."""
import copy, math, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sensitivity_sizing as ss
import cpa_telemetry as ct
import backlog as bl

X0 = [0.0, 0.0, 0.0, 0.0]  # infeasible start [S]

def expect_abstain(fn, code=None):
    try:
        fn()
    except ss.Abstain as e:
        assert code is None or e.code == code, (e.code, code)
        return
    raise AssertionError("expected Abstain")

def expect_invalid(fn):
    try:
        fn()
    except ct.Invalid:
        return
    raise AssertionError("expected Invalid")

# --- sensitivity sizing ---
def test_start_infeasible_and_fd_cost():
    m = ss.margins(X0); assert min(m.values()) < 0
    c = ss.Counter(); S = ss.sensitivities(X0, c)
    assert c.evals == 8 and c.by_kind == {"fd": 8}
    # analytic check: d(sigma)/dlnW_in = 0.5 exactly in surrogate
    assert abs(S["sigma"][0] - 0.5) < 1e-6  # FD truncation, cubic term
    assert abs(S["power"][3] + 1.0) < 1e-9

def test_step_convergence():
    c = ss.Counter(); d = ss.step_convergence(X0, c)
    assert c.evals == 16 and 0 < d < 1e-3, d  # nonzero (curvature) but small vs |S|~0.5

def test_guided_reaches_feasible_within_budget():
    r = ss.guided(X0, budget=120)
    assert r["feasible"] and r["evals"] <= 120, r
    assert sum(r["evals_by_kind"].values()) == r["evals"]
    assert r["label"] == "UNREGISTERED_SYNTHETIC"

def test_guided_beats_or_matches_random_same_budget():
    g = ss.guided(X0, budget=120)
    wins = 0
    for seed in range(5):
        b = ss.random_baseline(X0, budget=g["evals"], seed=seed)
        assert b["evals"] <= g["evals"]
        wins += g["feasible"] and not b["feasible"]
    assert wins >= 1  # at least some seeds fail where guided succeeds [S]

def test_abstentions():
    expect_abstain(lambda: ss.guided(X0, provenance="measured"), "REGIME")
    expect_abstain(lambda: ss.guided(X0, budget=0), "MISSING")
    expect_abstain(lambda: ss.margins([9, 0, 0, 0]), "OUT_OF_FENCE")
    expect_abstain(lambda: ss.margins([float("nan"), 0, 0, 0]), "NONFINITE")
    expect_abstain(lambda: ss.sensitivities(X0, ss.Counter(), h=1.0), "STEP")
    # FD probe leaving fence abstains rather than one-sided bias
    expect_abstain(lambda: ss.sensitivities([2.5, 0, 0, 0], ss.Counter()),
                   "OUT_OF_FENCE")

def test_ranking_shape():
    S = ss.sensitivities(X0, ss.Counter())
    r = ss.ranking(S)
    assert [n for n, _ in r] and set(n for n, _ in r) == set(ss.VARS)
    assert all(r[i][1] >= r[i + 1][1] for i in range(len(r) - 1))

# --- CPA telemetry ---
def base_rec(**over):
    rec = dict(run_id="synthetic-demo", task="offline5 sensitivity [S]",
               provenance="synthetic", verdict="PASS",
               evals_by_kind={"fd": 8, "line": 4}, budget_cap=120,
               budget_used=12, n_candidates=1, n_verified_valid=1,
               n_false_accept=0, human_time_s=None, n_reuse=1,
               costs={f: {"value": None, "provenance": "unknown"}
                      for f in ct.COST_FIELDS})
    rec.update(over); return rec

def test_cpa_unknown_when_human_unrecorded():
    r = ct.make_record(**base_rec())
    assert r["cpa"] is None
    assert any("human_time_s" in s for s in r["cpa_unknown_reasons"])

def test_cpa_computable_only_complete():
    costs = {"char": {"value": 2000, "provenance": "estimated"},
             "opt": {"value": 12, "provenance": "measured"},
             "verify": {"value": 50, "provenance": "measured"},
             "human": {"value": 200, "provenance": "measured"},
             "fail": {"value": 0, "provenance": "measured"}}
    r = ct.make_record(**base_rec(costs=costs, human_time_s=3600,
                                  n_reuse=20, provenance="measured"))
    assert abs(r["cpa"] - (100 + 12 + 50 + 200)) < 1e-9
    r0 = ct.make_record(**base_rec(costs=costs, human_time_s=3600,
                                   n_verified_valid=0, provenance="measured"))
    assert r0["cpa"] is None  # spend reported, CPA undefined

def test_cpa_fences():
    r = ct.make_record(**base_rec()); bad = copy.deepcopy(r); bad["cpa"] = 1.0
    expect_invalid(lambda: ct.validate(bad))            # claimed, not computable
    bad = copy.deepcopy(r); bad["budget_used"] = 999
    expect_invalid(lambda: ct.validate(bad))            # cap + accounting leak
    bad = copy.deepcopy(r); bad["n_verified_valid"] = 5
    expect_invalid(lambda: ct.validate(bad))            # unverified counted
    bad = copy.deepcopy(r); bad["evals_by_kind"] = {"fd": 1}
    expect_invalid(lambda: ct.validate(bad))            # eval leak
    bad = copy.deepcopy(r); del bad["human_time_s"]
    expect_invalid(lambda: ct.validate(bad))            # missing field
    bad = copy.deepcopy(r); bad["provenance"] = "measured-ish"
    expect_invalid(lambda: ct.validate(bad))

def test_emit_read_roundtrip():
    recs = [ct.make_record(**base_rec()),
            ct.make_record(**base_rec(run_id="synthetic-demo-2"))]
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "t.jsonl")
        assert ct.emit(recs, p) == 2
        back = ct.read(p)
        assert [r["run_id"] for r in back] == [r["run_id"] for r in recs]
        with open(p, "a") as fh: fh.write('{"schema": "bogus"}\n')
        expect_invalid(lambda: ct.read(p))

# --- backlog ---
def test_backlog_graph():
    assert bl.validate_graph() == []
    fb = bl.freeze_blockers()
    for n in ("SEC-T", "DFT-SCOPE", "CHOP", "POR"):
        assert n in fb, (n, fb)
    # B177/CAL-COLD block cal flow, not freeze signing (candB fallback)
    assert "B177" not in fb and "CAL-COLD" not in fb
    chain = bl.longest_chain()
    assert chain[-1] == "TAPEOUT-READY" and len(chain) >= 6
    assert all(not p["approved"] for p in bl.PROPOSALS)
    ids = [p["id"] for p in bl.PROPOSALS]
    assert "B177" in ids and "CHOP170" in ids and len(ids) == len(set(ids))

if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn(); print(f"PASS {fn.__name__}")
    print(f"{len(fns)}/{len(fns)} tests pass")
