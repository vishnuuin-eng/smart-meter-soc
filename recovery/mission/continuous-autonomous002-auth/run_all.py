"""Run reproduction + tests + KPI recompute; write results.json (this dir)."""
import io, json, sys, unittest
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import kpi_recompute, reproduce_failing_first

def run_suite(module_names, start_dir):
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for m in module_names:
        suite.addTests(loader.loadTestsFromName(m))
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=1).run(suite)
    return {"tests_run": result.testsRun, "failures": len(result.failures),
            "errors": len(result.errors), "ok": result.wasSuccessful(),
            "output_tail": stream.getvalue().strip().splitlines()[-3:]}

if __name__ == "__main__":
    repro = reproduce_failing_first.reproduce()
    tests = run_suite(["test_authorization", "test_kpi"], HERE)
    kpi = kpi_recompute.measure()
    results = {"schema": "mission002/workstream-a-auth-kpi/1.0",
               "checkpoints_context": {"smart": "4ab1b0a", "aeic": "2828945"},
               "failing_first_reproduction": repro, "tests": tests, "kpi": kpi,
               "verdict": "PASS" if (repro["finding_reproduced"]
                                     and repro["finding_fixed"] and tests["ok"]
                                     and kpi["snapshot_verification"]["verified"])
               else "FAIL"}
    (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps({"verdict": results["verdict"], "tests": tests,
                      "old_pass": repro["old_pass_count"],
                      "new_owner_approval": repro["new_owner_approval_count"],
                      "kpi_tasks": kpi["snapshot_verification"]}, indent=1))
    sys.exit(0 if results["verdict"] == "PASS" else 1)
