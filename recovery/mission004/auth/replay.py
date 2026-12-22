"""MISSION004 Phase A replay: failing-first + tests + manifest.

  python3 replay.py                 # reproduce + tests, print summary
  python3 replay.py --write         # also write results.json
  python3 replay.py --check-manifest
"""
import hashlib, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = ["REPORT.md", "ORIGINALS.md", "TRUST_BOUNDARY.md",
         "execution_control.py", "reproduce_failing_first.py", "replay.py",
         "test_execution_control.py", "test_legacy_guards.py",
         "legacy/agents.py", "legacy/authorization.py",
         "legacy/aeic_loop_agents.py"]

def sha(p): return hashlib.sha256((HERE / p).read_bytes()).hexdigest()

def run(cmd):
    r = subprocess.run(cmd, cwd=HERE, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr

def main():
    if "--check-manifest" in sys.argv:
        bad = []
        for line in (HERE / "MANIFEST.sha256").read_text().splitlines():
            if not line.strip(): continue
            want, name = line.split(None, 1); name = name.strip().lstrip("*")
            if sha(name) != want: bad.append(name)
        print(json.dumps({"manifest_ok": not bad, "mismatched": bad}))
        return 1 if bad else 0
    rc, out, err = run([sys.executable, "reproduce_failing_first.py"])
    ff = json.loads(out) if out.strip() else {"error": err[-500:]}
    rc2, out2, err2 = run([sys.executable, "-m", "unittest",
                           "test_execution_control", "test_legacy_guards"])
    tail = (err2 or out2).strip().splitlines()[-3:]
    tests_ok = rc2 == 0
    n = 0
    for line in tail:
        if line.startswith("Ran "): n = int(line.split()[1])
    results = {
        "schema": "mission004-a/auth-integrity/1.0",
        "failing_first": ff,
        "tests": {"run": n, "ok": tests_ok, "output_tail": tail},
        "bypasses": {
            "B1_keyword_gate_paraphrase": "guarded_in_legacy_copy_original_live",
            "B2_chief_next_caller_budget": "guarded_in_legacy_copy_original_live",
            "B3_forged_decision_executor": "guarded_in_legacy_copy_original_live",
            "B4_aeic_loop_dispatch_pass_ngspice": "guarded_in_legacy_copy_original_live",
            "B5_routine_cap_escalation": "fixed_constructor_ceiling",
            "B6_scope_budget_reset": "fixed_mission_action_key",
            "B7_tool_action_auth_binding": "fixed_allowed_actions_bound_tool_artifact_args",
            "B8_closure_reregistration": "fixed_fingerprint_live_recheck",
            "B9_backdated_now": "fixed_durable_monotonic_last_seen",
            "B10_reservation_deletion": "fixed_cross_verified_store_fail_closed",
            "B11_duplicate_args": "fixed_strict_args",
        },
        "reserved_gates_preserved": ["POR42", "PhaseB147", "screen14", "foundry",
            "adoption", "freeze/A0", "tapeout", "RD012", "G0", "push"],
        "live_reserved_execution": "none_stub_only",
        "manifest_files": {f: sha(f) for f in FILES},
        "verdict": "PASS" if (ff.get("all_defects_reproduced") and tests_ok) else "FAIL",
    }
    if "--write" in sys.argv:
        (HERE / "results.json").write_text(json.dumps(results, indent=1) + "\n")
    print(json.dumps({k: results[k] for k in ("tests", "verdict")}, indent=1))
    print("failing_first_all_reproduced:", ff.get("all_defects_reproduced"))
    return 0 if results["verdict"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
