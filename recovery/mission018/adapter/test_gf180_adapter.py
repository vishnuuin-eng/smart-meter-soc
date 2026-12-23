#!/usr/bin/env python3
"""Mission018 GF180 adapter tests (counting fake launcher; 0 real sims).
Run: python3 test_gf180_adapter.py (or pytest)."""
import copy
import hashlib
import json
import tempfile
from pathlib import Path

from gf180_adapter import GF180Adapter, CountingFakeLauncher, AdapterRefusal

HERE = Path(__file__).resolve().parent
DECK = HERE / "gf180_adapter.py"          # any real file as provenance input
DECK_SHA = hashlib.sha256(DECK.read_bytes()).hexdigest()


def request(**over):
    req = {"name": "diag_s105_ff125",
           "measurement": {"id": "D_pair_mean", "unit": "uV"},
           "evidence_complete": True,
           "permission": {"disposition": "cleared"},
           "provenance": {"inputs": [{"path": str(DECK),
                                      "sha256": DECK_SHA}]},
           "gate": {"max_abs": 500.0}}
    req.update(over)
    return req


def good_result(**over):
    res = {"rc": 0, "metric_value": -450.0, "evidence_complete": True,
           "permission": {"disposition": "cleared"},
           "measurement": {"id": "D_pair_mean", "unit": "uV"},
           "provenance": {"inputs": [{"path": str(DECK),
                                      "sha256": DECK_SHA}]},
           "verifier": {"method": "independent D from 4 pair averages",
                        "level": "independent", "passed": True,
                        "module_path": str(DECK), "module_sha256": DECK_SHA}}
    res.update(over)
    return res


def refused(fn):
    try:
        fn()
    except AdapterRefusal as e:
        return e.reasons
    raise AssertionError("expected AdapterRefusal")


def test_missing_fields_cannot_launch_or_qualify():
    fake = CountingFakeLauncher()
    ad = GF180Adapter(fake, max_launches=12)
    variants = []
    for field in ("name", "measurement", "evidence_complete", "permission",
                  "provenance"):
        r = request()
        del r[field]
        variants.append(r)
    variants += [request(evidence_complete=1),
                 request(evidence_complete="true"),
                 request(permission={"disposition": "pending"}),
                 request(permission={"disposition": "cleared"},
                         pending_permissions=["foundry"]),
                 request(measurement={"id": "D_pair_mean"}),       # no unit
                 request(measurement={"unit": "uV"}),               # no id
                 request(provenance={"inputs": []}),
                 request(provenance={"inputs": [{"path": str(DECK),
                                                 "sha256": "0" * 64}]}),
                 request(provenance={"inputs": [{"path": "/nonexistent/x",
                                                 "sha256": DECK_SHA}]})]
    for r in variants:
        assert ad.validate_request(r), r
        assert refused(lambda r=r: ad.launch(r))
        assert not ad.qualify(r, good_result())["qualified"]
    assert fake.calls == 0 and ad.spent == 0     # refusals never launch/spend


def test_result_missing_fields_cannot_qualify():
    ad = GF180Adapter(CountingFakeLauncher())
    assert ad.qualify(request(), good_result())["status"] == \
        "QUALIFIED_SCREEN"
    for over in ({"evidence_complete": None}, {"evidence_complete": 1},
                 {"permission": {"disposition": "pending"}},
                 {"measurement": {"id": "other", "unit": "uV"}},
                 {"measurement": {"id": "D_pair_mean", "unit": "mV"}},
                 {"provenance": {"inputs": []}},
                 {"metric_value": float("nan")}, {"metric_value": True},
                 {"metric_value": -572.86},          # over 500 gate
                 {"rc": 1}):
        v = ad.qualify(request(), good_result(**over))
        assert not v["qualified"] and v["adopted"] is False, over


def test_fixture_boolean_distinguished_from_independent_verifier():
    ad = GF180Adapter(CountingFakeLauncher())
    fixture = good_result()
    del fixture["verifier"]
    fixture["fixture_pass"] = True
    v = ad.qualify(request(), fixture)
    assert v["verifier_level"] == "FIXTURE_BOOLEAN" and not v["qualified"]
    bare = good_result(verifier={"passed": True})     # no method/level/module
    v = ad.qualify(request(), bare)
    assert v["verifier_level"] == "FIXTURE_BOOLEAN" and not v["qualified"]
    no_method = good_result(verifier={"level": "independent",
                                      "passed": True,
                                      "module_path": str(DECK),
                                      "module_sha256": DECK_SHA})
    assert not ad.qualify(request(), no_method)["qualified"]
    bad_hash = good_result()
    bad_hash["verifier"] = {**bad_hash["verifier"], "module_sha256": "0" * 64}
    v = ad.qualify(request(), bad_hash)
    assert v["verifier_level"] == "independent_unverified" \
        and not v["qualified"]
    rejected = good_result()
    rejected["verifier"] = {**rejected["verifier"], "passed": False}
    assert not ad.qualify(request(), rejected)["qualified"]
    ok = ad.qualify(request(), good_result())
    assert ok["verifier_level"] == "independent" and ok["qualified"]


def test_budget_at_launch_boundary_counting_fake():
    fake = CountingFakeLauncher([good_result(), good_result()])
    ad = GF180Adapter(fake, max_launches=2)
    obs = ad.launch(request())
    assert obs["status"] == "OK" and obs["adapter"]["spent"] == 1
    assert obs["adapter"]["qualification"]["qualified"]
    ad.launch(request(name="second"))                 # exact boundary: ok
    assert fake.calls == 2 and ad.spent == 2 and ad.remaining == 0
    assert refused(lambda: ad.launch(request(name="third")))
    assert fake.calls == 2                            # launcher not called


def test_failed_calls_count_including_exception_and_rc():
    fake = CountingFakeLauncher([RuntimeError("ngspice died"),
                                 {"rc": 3, "metric_value": None}])
    ad = GF180Adapter(fake, max_launches=12)
    obs = ad.launch(request())
    assert obs["status"] == "FAIL" and ad.spent == 1 and fake.calls == 1
    obs = ad.launch(request(name="retry-is-new-launch"))
    assert obs["status"] == "FAIL" and ad.spent == 2 and fake.calls == 2
    assert [e["status"] for e in ad.ledger] == ["FAILED", "FAILED"]


def test_interruption_counts_blocks_and_reconciles():
    fake = CountingFakeLauncher([KeyboardInterrupt(), good_result()])
    ad = GF180Adapter(fake, max_launches=12)
    try:
        ad.launch(request())
        raise AssertionError("KeyboardInterrupt must propagate")
    except KeyboardInterrupt:
        pass
    assert fake.calls == 1 and ad.spent == 1 and ad.pending_interrupted
    assert ad.ledger[-1]["status"] == "INTERRUPTED_UNKNOWN"
    assert refused(lambda: ad.launch(request(name="blocked")))
    assert fake.calls == 1                            # no dispatch while pending
    ad.acknowledge_interrupted(actual_launches=1)
    assert not ad.pending_interrupted and ad.spent == 1   # counted once, no credit
    ad.launch(request(name="after-ack"))
    assert fake.calls == 2 and ad.spent == 2


def test_gate_blocks_dispatch_including_after_restart():
    with tempfile.TemporaryDirectory() as td:
        state = Path(td) / "adapter_state.json"
        fake = CountingFakeLauncher([good_result(), good_result()])
        ad = GF180Adapter(fake, max_launches=12,
                          gate_checker=lambda: "cleared",
                          state_path=state)
        ad.launch(request())
        assert ad.spent == 1 and fake.calls == 1
        # Restart: new adapter + fake, same state file, gate now blocked.
        fake2 = CountingFakeLauncher([good_result()])
        ad2 = GF180Adapter(fake2, max_launches=12,
                           gate_checker=lambda: ["POR42 reserved"],
                           state_path=state)
        assert ad2.spent == 1                         # budget not reset
        assert refused(lambda: ad2.launch(request(name="after-restart")))
        assert fake2.calls == 0                       # gate blocks dispatch
        # Gate cleared again: dispatch resumes, spent continues from 1.
        ad3 = GF180Adapter(fake2, max_launches=12,
                           gate_checker=lambda: True, state_path=state)
        ad3.launch(request(name="resumed"))
        assert fake2.calls == 1 and ad3.spent == 2
        # Tampered state (spent reset) is refused.
        raw = json.loads(state.read_text())
        raw["spent"] = 0
        state.write_text(json.dumps(raw))
        try:
            GF180Adapter(CountingFakeLauncher(), max_launches=12,
                         state_path=state)
            raise AssertionError("tampered state must refuse")
        except AdapterRefusal:
            pass


def test_experiment_fn_for_controller():
    fake = CountingFakeLauncher([good_result()])
    ad = GF180Adapter(fake, max_launches=12,
                      gate_checker=lambda: "cleared")
    obs = ad.as_experiment_fn(request())({"name": "H2-offset100"})
    assert obs["status"] == "OK" and obs["evidence_complete"] is True
    assert obs["permissions_cleared"] is True
    assert obs["permission_status"] == "CLEARED"
    assert fake.calls == 1


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print(f"{len(fns)}/{len(fns)} tests passed")
