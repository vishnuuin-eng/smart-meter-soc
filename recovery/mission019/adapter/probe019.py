#!/usr/bin/env python3
"""Mission019 probe (worker B): reproduce 018 adapter/controller defects,
then assert the 019 fix with --fixed. Offline, counting fakes, 0 sims.

Usage:
  probe019.py --adapter-dir <dir> --controller-dir <dir> [--fixed]

request/good_result are imported from the frozen mission018 adapter tests.
"""
import argparse
import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
M018_ADAPTER = HERE.parent.parent / "mission018" / "adapter"


def make_adapter(cls, fake, **kw):
    """No independent verifier supplied: in 018 the producer verifier
    dict decided; in 019 nothing can QUALIFY without an independently
    selected verifier (fixture scope only), so every mutation below
    must be decisively NOT_QUALIFIED."""
    return cls(fake, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter-dir", required=True)
    ap.add_argument("--controller-dir", required=True)
    ap.add_argument("--fixed", action="store_true")
    args = ap.parse_args()
    sys.path.insert(0, str(M018_ADAPTER))
    sys.path.insert(0, args.controller_dir)
    sys.path.insert(0, args.adapter_dir)
    import gf180_adapter as ga
    import recovery_controller as rc
    import test_gf180_adapter as t018  # request()/good_result() fixtures
    print("adapter_module", ga.__file__)
    print("controller_module", rc.__file__)
    print("fixtures_module", t018.__file__)
    request, good_result = t018.request, t018.good_result
    GF180Adapter, CountingFakeLauncher = ga.GF180Adapter, ga.CountingFakeLauncher
    AdapterRefusal = ga.AdapterRefusal

    # (1) Mutated good_result: qualify NOT_QUALIFIED but controller passes.
    mutations = {}
    r = good_result(metric_value=400.0)
    r["measurement"] = {"id": "D_pair_mean", "unit": "mV"}
    mutations["measurement_mV"] = r
    mutations["provenance_None"] = good_result(metric_value=400.0,
                                               provenance=None)
    mutations["verifier_None"] = good_result(metric_value=400.0,
                                             verifier=None)
    r = good_result(metric_value=400.0)
    r["verifier"] = {**r["verifier"], "passed": False}
    mutations["verifier_passed_False"] = r
    for name, result in mutations.items():
        fake = CountingFakeLauncher([copy.deepcopy(result)])
        ad = make_adapter(GF180Adapter, fake, max_launches=12,
                          gate_checker=lambda: "cleared")
        verdict = ad.qualify(request(), copy.deepcopy(result))
        obs = ad.launch(request())
        ctl = rc.RecoveryController(
            {"metric": "absD_uv", "direction": "le", "threshold": 500},
            strategies=[{"name": "A", "params": {}, "cost_sims": 1}],
            max_sims=4,
            verifier=lambda o: {"passed": True, "method": "always-True outer"})
        rep = ctl.run({"status": "FAIL", "metric_value": 715,
                       "defects": ["settling D error exceeds 500uV gate"]},
                      lambda strategy: obs)
        print(json.dumps({
            "case": "1_mutated_result", "mutation": name,
            "qualify": verdict["status"],
            "measurement_valid": verdict.get("measurement_valid"),
            "obs_status": obs["status"], "obs_metric": obs["metric_value"],
            "obs_defects": obs["defects"],
            "obs_cost_sims": obs.get("cost_sims"),
            "controller": rep["status"]}, sort_keys=True))
        if args.fixed:
            assert verdict["status"] == "NOT_QUALIFIED", name
            assert obs["status"] == "FAIL" and obs["defects"], name
            assert obs["measurement_valid"] is False, name
            assert obs["cost_sims"] == 1, name
            assert rep["status"] not in ("VERIFIED_PASS", "UNVERIFIED_PASS"), name

    # (2) Contradictory permission + requires_owner_approval + gate None.
    fake = CountingFakeLauncher([good_result()])
    ad = make_adapter(GF180Adapter, fake, max_launches=12,
                      gate_checker=lambda: None)
    req = request(permission={"disposition": "pending"},
                  permission_disposition="cleared",
                  requires_owner_approval=True)
    try:
        obs = ad.launch(req)
        outcome = {"launched": True, "obs_status": obs["status"]}
    except AdapterRefusal as e:
        outcome = {"launched": False, "refusal": e.reasons}
    print(json.dumps({"case": "2_contradictory_permission_unknown_gate",
                      **outcome, "fake_calls": fake.calls,
                      "spent": ad.spent}, sort_keys=True))
    if args.fixed:
        assert outcome["launched"] is False
        assert fake.calls == 0 and ad.spent == 0

    # (3) Abrupt child exit (os._exit(73)) inside the fake launcher.
    with tempfile.TemporaryDirectory() as td:
        state = str(Path(td) / "adapter_state.json")
        child = (
            "import os, sys\n"
            f"sys.path.insert(0, {str(M018_ADAPTER)!r})\n"
            f"sys.path.insert(0, {args.adapter_dir!r})\n"
            "from gf180_adapter import GF180Adapter\n"
            "from test_gf180_adapter import request\n"
            "def crash(req): os._exit(73)\n"
            f"ad = GF180Adapter(crash, max_launches=12, "
            f"gate_checker=lambda: 'cleared', state_path={state!r})\n"
            "ad.launch(request())\n")
        proc = subprocess.run([sys.executable, "-c", child],
                              capture_output=True, text=True)
        raw = json.loads(Path(state).read_text())
        print(json.dumps({"case": "3_crash_child", "child_rc": proc.returncode,
                          "state_spent": raw["spent"],
                          "state_pending_interrupted":
                              raw["pending_interrupted"],
                          "ledger": raw["ledger"]}, sort_keys=True))
        fake2 = CountingFakeLauncher([good_result()])
        ad2 = make_adapter(GF180Adapter, fake2, max_launches=12,
                           gate_checker=lambda: "cleared", state_path=state)
        print(json.dumps({"case": "3_restart",
                          "pending_interrupted": ad2.pending_interrupted,
                          "spent": ad2.spent}, sort_keys=True))
        try:
            obs = ad2.launch(request(name="unresolved-relaunch"))
            outcome = {"launched_again": True, "obs_status": obs["status"]}
        except AdapterRefusal as e:
            outcome = {"launched_again": False, "refusal": e.reasons}
        print(json.dumps({"case": "3_unresolved_relaunch", **outcome,
                          "fake_calls": fake2.calls, "spent": ad2.spent},
                         sort_keys=True))
        if args.fixed:
            assert proc.returncode == 73
            assert ad2.pending_interrupted is True and ad2.spent == 1
            assert outcome["launched_again"] is False
            assert fake2.calls == 0 and ad2.spent == 1  # debit preserved
            launch_id = ad2.ledger[-1]["launch_id"]
            ad2.acknowledge_interrupted(
                actual_launches=1,
                record={"launch_id": launch_id, "reconciled": True,
                        "actual_launches": 1})
            assert ad2.pending_interrupted is False and ad2.spent == 1
            obs = ad2.launch(request(name="after-reconciliation"))
            assert fake2.calls == 1 and ad2.spent == 2
            print(json.dumps({"case": "3_reconciled_then_launched",
                              "launch_id": launch_id, "spent": ad2.spent,
                              "fake_calls": fake2.calls}, sort_keys=True))
    print("probe019_fixed PASS" if args.fixed else "probe019 reproduction done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
