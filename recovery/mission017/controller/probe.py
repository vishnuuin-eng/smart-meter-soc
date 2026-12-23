#!/usr/bin/env python3
"""Exact Mission 017 probe against the corrected controller.

``python3 probe.py``          -> corrected controller (this folder)
``python3 probe.py --before`` -> frozen autonomy016 controller,
                                 read-only subprocess, no bytecode
                                 written into the frozen fixture.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.normpath(os.path.join(HERE, "..", ".."))
CASES = [("FAIL", 1), (True, 2), (True, -1),
         (True, 1, "BLOCKED", ["POR42 execution approval"]),
         (False, 1), (True, 1)]

PROBE_SRC = '''
from recovery_controller import RecoveryController
def probe(verdict,cost,status="OK",defects=()):
 ctl=RecoveryController({"metric":"absD_uv","direction":"le","threshold":500},strategies=[{"name":"demo","params":{},"cost_sims":1}],max_sims=1,verifier=lambda obs:{"passed":verdict,"method":"fixture"})
 initial={"status":"FAIL","metric_value":715,"defects":["settling D error exceeds 500uV gate"]}
 result={"status":status,"metric_value":400,"cost_sims":cost,"defects":list(defects)}
 report=ctl.run(initial,lambda strategy:result); return report["status"],report["sims_spent"]
cases=[("FAIL",1),(True,2),(True,-1),(True,1,"BLOCKED",["POR42 execution approval"]),(False,1),(True,1)]
for c in cases:
    print(c, "->", probe(*c))
'''


def main():
    if "--before" in sys.argv:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
                   PYTHONPATH=os.path.join(REC, "autonomy016", "aeic"))
        proc = subprocess.run(
            [sys.executable, "-c", PROBE_SRC], env=env,
            cwd=os.path.join(REC, "autonomy016", "aeic"),
            capture_output=True, text=True)
        print(proc.stdout, end="")
        if proc.returncode:
            print(proc.stderr, file=sys.stderr)
        return proc.returncode
    sys.path.insert(0, HERE)
    from recovery_controller import RecoveryController

    def probe(verdict, cost, status="OK", defects=()):
        ctl = RecoveryController(
            {"metric": "absD_uv", "direction": "le", "threshold": 500},
            strategies=[{"name": "demo", "params": {}, "cost_sims": 1}],
            max_sims=1,
            verifier=lambda obs: {"passed": verdict,
                                  "method": "fixture"})
        initial = {"status": "FAIL", "metric_value": 715,
                   "defects": ["settling D error exceeds 500uV gate"]}
        result = {"status": status, "metric_value": 400,
                  "cost_sims": cost, "defects": list(defects)}
        report = ctl.run(initial, lambda strategy: result)
        return report["status"], report["sims_spent"]

    rows = []
    for case in CASES:
        outcome = probe(*case)
        print(case, "->", outcome)
        rows.append({"case": [str(c) for c in case],
                     "status": outcome[0], "sims_spent": outcome[1]})
    first_four = rows[:4]
    assert all(r["status"] not in ("VERIFIED_PASS", "UNVERIFIED_PASS")
               for r in first_four), first_four
    assert rows[4]["status"] == "DEFECT_VERIFICATION_FAILED"
    assert rows[5]["status"] == "VERIFIED_PASS"
    print(json.dumps({"probe_assertions": "PASS"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
