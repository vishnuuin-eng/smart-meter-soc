#!/usr/bin/env python3
"""Mission017 clean-checkout integration test (worker3).

Simulates a clean checkout as far as one workspace allows: fresh
subprocess, no __pycache__ reliance (PYTHONDONTWRITEBYTECODE=1),
imports mission017 controller/chopper modules if present, else
falls back to autonomy016. Every failure is RECORDED in
integration_test_results.json, never hidden and never fatal to the
recording itself. Exit 0 iff no recorded failures in the checks
that were applicable; fallback use is recorded, not a failure,
but mission017-module absence IS recorded as a finding.

Honest limit: this runs in the same checkout/filesystem, so a pass
does NOT close C09 (independent clean-checkout qualification) and
does not upgrade any capability.
Run: python3 clean_checkout_integration_test.py
"""
import importlib.util, json, os, pathlib, subprocess, sys, traceback

HERE = pathlib.Path(__file__).resolve().parent
REC = HERE.parents[1]           # recovery/
M017 = REC / "mission017"
OUT = HERE / "integration_test_results.json"

PROBE = r'''
import importlib.util, json, pathlib, sys, traceback
rec = pathlib.Path(sys.argv[1]); results = []
def try_import(label, path):
    try:
        spec = importlib.util.spec_from_file_location(
            "probe_" + label.replace("/", "_").replace(".", "_"), path)
        mod = importlib.util.module_from_spec(spec)
        sys.path.insert(0, str(path.parent))
        spec.loader.exec_module(mod)
        results.append({"target": label, "path": str(path),
                        "status": "IMPORT_OK",
                        "public": sorted(n for n in dir(mod)
                                         if not n.startswith("_"))[:40]})
        return mod
    except Exception:
        results.append({"target": label, "path": str(path),
                        "status": "IMPORT_FAIL",
                        "error": traceback.format_exc()[-2000:]})
        return None

found017 = {}
for sub in ("controller", "chopper"):
    d = rec / "mission017" / sub
    pys = sorted(p for p in d.glob("*.py")
                 if not p.name.startswith("test_")) if d.is_dir() else []
    found017[sub] = pys
    for p in pys:
        try_import(f"mission017/{sub}/{p.name}", p)
    if not pys:
        results.append({"target": f"mission017/{sub}",
                        "status": "ABSENT_FALLBACK",
                        "error": f"no importable .py in mission017/{sub} "
                                 "at run time"})
if not found017["controller"]:
    for name in ("recovery_controller.py", "capability_harness.py"):
        try_import(f"autonomy016/aeic/{name}",
                   rec / "autonomy016" / "aeic" / name)
    # exercise the fallback controller end-to-end (C07 scope)
    try:
        sys.path.insert(0, str(rec / "autonomy016" / "aeic"))
        from recovery_controller import RecoveryController
        vals = {"a": 700.0, "b": 320.0}
        ctl = RecoveryController(
            {"metric": "d_error_uv", "threshold": 500.0, "direction": "le"},
            strategies=[{"name": n, "params": {}, "cost_sims": 4}
                        for n in vals],
            verifier=lambda o: {"passed": o["metric_value"] <= 500,
                                "method": "independent_recompute"})
        rep = ctl.run({"status": "FAIL", "metric_value": 900.0,
                       "defects": ["D 900uV > 500uV"]},
                      lambda s: {"status": "OK",
                                 "metric_value": vals[s["name"]],
                                 "cost_sims": 4})
        ok = rep["status"] == "VERIFIED_PASS" and rep["audit_chain_intact"]
        results.append({"target": "autonomy016 controller smoke",
                        "status": "PASS" if ok else "FAIL",
                        "observed": rep["status"]})
        # negative control: NaN must abstain, 0 experiments
        ctl2 = RecoveryController(
            {"metric": "d_error_uv", "threshold": 500.0, "direction": "le"},
            strategies=[{"name": "a", "params": {}, "cost_sims": 4}])
        rep2 = ctl2.run({"status": "FAIL", "metric_value": float("nan")},
                        lambda s: {"status": "OK", "metric_value": 1.0})
        ok2 = (rep2["status"] == "ABSTAIN_NAN_OR_MISSING"
               and rep2["experiments_executed"] == 0)
        results.append({"target": "autonomy016 controller NaN control",
                        "status": "PASS" if ok2 else "FAIL",
                        "observed": rep2["status"]})
    except Exception:
        results.append({"target": "autonomy016 controller smoke",
                        "status": "FAIL",
                        "error": traceback.format_exc()[-2000:]})
print(json.dumps(results))
'''


def main():
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
               PYTHONNOUSERSITE="1")
    proc = subprocess.run([sys.executable, "-c", PROBE, str(REC)],
                          capture_output=True, text=True, env=env,
                          cwd="/tmp", timeout=120)
    checks = []
    try:
        checks = json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception:
        checks = [{"target": "probe subprocess", "status": "FAIL",
                   "error": (proc.stdout + proc.stderr)[-2000:]}]
    # ledger / register arithmetic checks (independent recompute)
    try:
        led = json.loads((HERE / "physical_ledger_corrected.json")
                         .read_text())
        margin = round(led["afe_ledger"]["frames_usable_k_um2"]
                       ["C_1650x275"]
                       - led["afe_ledger"]["headline_k_um2"], 3)
        checks.append({"target": "OptionC margin recompute",
                       "status": "PASS" if margin == -8.217 else "FAIL",
                       "observed": margin, "expected": -8.217})
        checks.append({"target": "stale MC correction present",
                       "status": "PASS" if "MC WAS run" in
                       led["stale_statement_corrected"]["correction"]
                       else "FAIL"})
    except Exception:
        checks.append({"target": "physical ledger checks", "status": "FAIL",
                       "error": traceback.format_exc()[-2000:]})
    try:
        reg = json.loads((HERE / "blocker_register.json").read_text())
        ok = (reg["counts"]["open_parents"] == 12
              and reg["counts"]["retired_parents"] == 0
              and len(reg["blockers"]) == 12
              and all(b["status"] == "OPEN" for b in reg["blockers"]))
        checks.append({"target": "blocker register 12 open/0 retired",
                       "status": "PASS" if ok else "FAIL"})
        cap = json.loads((HERE / "capability_audit.json").read_text())
        ok = (cap["counts_unchanged"] == {"VERIFIED": 3, "PARTIAL": 9,
                                          "BLOCKED": 0}
              and all(t["classification_017_worker3"].startswith("PARTIAL")
                      for t in cap["targets"]))
        checks.append({"target": "capability counts not inflated",
                       "status": "PASS" if ok else "FAIL"})
        heads = json.loads((HERE / "heads_verification.json").read_text())
        ok = all(r["match"] and r["is_tip_of_main"]
                 for r in heads["repos"]) and len(heads["repos"]) == 2
        checks.append({"target": "heads verification match",
                       "status": "PASS" if ok else "FAIL"})
    except Exception:
        checks.append({"target": "register/capability/heads checks",
                       "status": "FAIL",
                       "error": traceback.format_exc()[-2000:]})
    failures = [c for c in checks
                if c["status"] in ("FAIL", "IMPORT_FAIL")]
    findings = [c for c in checks if c["status"] == "ABSENT_FALLBACK"]
    report = {"mission": "MISSION017 worker3 integration",
              "checks": checks, "n_checks": len(checks),
              "n_failures": len(failures), "failures": failures,
              "findings": findings,
              "verdict": "PASS_WITH_FINDINGS" if findings and not failures
                         else ("PASS" if not failures else "FAIL"),
              "c09_note": "same-checkout run; does not close C09",
              "production_approved": False, "system_ready": False}
    OUT.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({k: report[k] for k in
                      ("n_checks", "n_failures", "verdict")}, indent=1))
    for c in checks:
        print(c["status"], c["target"])
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
