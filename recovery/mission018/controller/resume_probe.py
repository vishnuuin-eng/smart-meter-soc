#!/usr/bin/env python3
"""Mission 018 resume probe: unresolved stops must persist.

Faults (strategy A, reserve 1 sim, queued strategy B must never run):
  cost2           A reports cost_sims=2 -> DEFECT_LEDGER_DISCREPANCY
  requires_owner  A requires owner approval -> ESCALATED_OWNER_GATE
  BLOCKED         A reports status BLOCKED -> ESCALATED_BLOCKED

Each fault is exercised two ways ("same" / "resume"):
  same    repeated run(None) and run(new passing observation) on the
          same controller object;
  resume  checkpoint, then a fresh controller via resume() (process
          restart equivalent), then run(None) and run(passing).

Every repeat must return the exact original stop status/reason, with
calls == ["A"] (zero new launches), zero verifier calls, stable
sims_spent / executed fingerprints / threshold, and never a pass.

``python3 resume_probe.py``          -> Mission 018 controller here
``python3 resume_probe.py --before`` -> frozen Mission 017 controller,
                                        read-only subprocess (failing
                                        first: repeats dispatch B
                                        and/or accept the fresh pass)
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.normpath(os.path.join(HERE, "..", ".."))
GOAL = {"metric": "absD_uv", "direction": "le", "threshold": 500}
INIT = {"status": "FAIL", "metric_value": 715,
        "defects": ["settling D error exceeds 500uV gate"]}
PASSING = {"status": "OK", "metric_value": 400, "defects": []}
PASS_STATUSES = ("VERIFIED_PASS", "UNVERIFIED_PASS")

FAULTS = {
    "cost2": ({"status": "OK", "metric_value": 400, "cost_sims": 2,
               "defects": []},
              "DEFECT_LEDGER_DISCREPANCY", 2),
    "requires_owner": ({"status": "OK", "metric_value": 400,
                        "cost_sims": 1, "defects": [],
                        "requires_owner_approval": True},
                       "ESCALATED_OWNER_GATE", 1),
    "BLOCKED": ({"status": "BLOCKED", "metric_value": 400,
                 "cost_sims": 1, "defects": []},
                "ESCALATED_BLOCKED", 1),
}


def _load_controller():
    if os.environ.get("M018_BEFORE") == "1":
        # Frozen Mission 017 controller; keep this script's folder off
        # sys.path so it cannot shadow the 017 module.
        sys.path = [p for p in sys.path
                    if os.path.abspath(p or ".") != HERE]
        sys.path.insert(0, os.path.join(REC, "mission017",
                                        "controller"))
    else:
        sys.path.insert(0, HERE)
    from recovery_controller import RecoveryController
    return RecoveryController


def scenario(RecoveryController, fault, mode):
    result, expected_status, expected_spent = FAULTS[fault]
    calls, verifier_calls = [], []

    def verifier(obs):
        verifier_calls.append(obs.get("metric_value"))
        return {"passed": True, "method": "fixture"}

    def experiment(strategy):
        calls.append(strategy["name"])
        return dict(result)

    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "ckpt.json")
        ctl = RecoveryController(
            dict(GOAL),
            strategies=[{"name": "A", "params": {}, "cost_sims": 1},
                        {"name": "B", "params": {}, "cost_sims": 1}],
            max_sims=10, checkpoint_path=path, verifier=verifier)
        first = ctl.run(dict(INIT), experiment)
        assert first["status"] == expected_status, (fault, mode, first)
        assert first["sims_spent"] == expected_spent, (fault, mode,
                                                       first)
        assert calls == ["A"], (fault, mode, calls)
        assert verifier_calls == [], (fault, mode, verifier_calls)
        fingerprints = list(ctl.executed_fingerprints)
        assert len(fingerprints) == 1, (fault, mode, fingerprints)

        if mode == "resume":
            ctl = RecoveryController.resume(path, verifier=verifier)

        repeats = [ctl.run(None, experiment),
                   ctl.run(dict(PASSING), experiment),
                   ctl.run(None, experiment)]
        for rep in repeats:
            assert rep["status"] == expected_status, \
                (fault, mode, rep["status"], rep["reason"])
            assert rep["status"] not in PASS_STATUSES, (fault, mode,
                                                        rep)
            assert rep["reason"] == first["reason"], \
                (fault, mode, rep["reason"], first["reason"])
            assert rep["sims_spent"] == expected_spent, (fault, mode,
                                                          rep)
            assert rep["goal"]["threshold"] == 500, (fault, mode, rep)
        assert calls == ["A"], (fault, mode, calls)
        assert verifier_calls == [], (fault, mode, verifier_calls)
        assert list(ctl.executed_fingerprints) == fingerprints, \
            (fault, mode, ctl.executed_fingerprints, fingerprints)
        return {"fault": fault, "mode": mode,
                "status": first["status"],
                "sims_spent": first["sims_spent"], "calls": calls,
                "verifier_calls": len(verifier_calls)}


def clean_control(RecoveryController):
    calls, verifier_calls = [], []

    def verifier(obs):
        verifier_calls.append(1)
        return {"passed": True, "method": "fixture"}

    def experiment(strategy):
        calls.append(strategy["name"])
        return {"status": "OK", "metric_value": 400, "cost_sims": 1,
                "defects": []}

    ctl = RecoveryController(
        dict(GOAL),
        strategies=[{"name": "A", "params": {}, "cost_sims": 1},
                    {"name": "B", "params": {}, "cost_sims": 1}],
        max_sims=10, verifier=verifier)
    rep = ctl.run(dict(INIT), experiment)
    assert rep["status"] == "VERIFIED_PASS", rep
    assert calls == ["A"] and len(verifier_calls) == 1, \
        (calls, verifier_calls)
    return {"fault": "clean", "mode": "same",
            "status": rep["status"], "sims_spent": rep["sims_spent"],
            "calls": calls, "verifier_calls": len(verifier_calls)}


def run_all():
    RecoveryController = _load_controller()
    rows = []
    for fault in FAULTS:
        for mode in ("same", "resume"):
            row = scenario(RecoveryController, fault, mode)
            print(row)
            rows.append(row)
    row = clean_control(RecoveryController)
    print(row)
    rows.append(row)
    print(json.dumps({"resume_probe_assertions": "PASS",
                      "scenarios": len(rows)}))
    return 0


def main():
    if "--before" in sys.argv:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                   M018_BEFORE="1",
                   PYTHONPATH=os.path.join(REC, "mission017",
                                           "controller"))
        proc = subprocess.run([sys.executable, os.path.abspath(__file__)],
                              env=env, capture_output=True, text=True)
        print(proc.stdout, end="")
        if proc.returncode:
            print(proc.stderr, file=sys.stderr, end="")
        return proc.returncode
    return run_all()


if __name__ == "__main__":
    raise SystemExit(main())
