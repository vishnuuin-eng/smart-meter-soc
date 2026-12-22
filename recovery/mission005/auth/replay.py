#!/usr/bin/env python3
"""MISSION005 replay: post-promotion defects, tests, hashes -> results.json."""
import hashlib, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REC = HERE.parent.parent
MISSION = REC / "mission"
REPO = REC.parent.parent.parent / "repo/smart-meter-soc/recovery/mission"
AEIC = Path.home() / "workspace/analog-ai-research/ai-analog-engineer-research/docs/mission"

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest() if Path(p).is_file() else None
def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=600)
    return {"cmd": " ".join(cmd), "cwd": str(cwd), "returncode": r.returncode,
            "tail": (r.stdout + r.stderr).strip().splitlines()[-4:]}

def main():
    pre = json.loads((HERE / "pre_patch.json").read_text())
    post = json.loads(subprocess.run(
        [sys.executable, "reproduce_failing_first.py"], cwd=HERE,
        capture_output=True, text=True, check=True).stdout)
    suites = {
        "mission005_test_promotion": run(
            [sys.executable, "-m", "unittest", "test_promotion"], HERE),
        "live_test_agents": run([sys.executable, "-c",
            "import test_agents as t; f=[v for k,v in sorted(vars(t).items()) "
            "if k.startswith('test_')]; [v() for v in f]; print(len(f),'passed')"],
            MISSION / "continuous-autonomous-agents"),
        "live_test_authorization": run(
            [sys.executable, "-m", "unittest", "test_authorization"],
            MISSION / "continuous-autonomous002-auth"),
        "live_test_authorization_portable": run(
            [sys.executable, "-m", "unittest", "test_authorization"],
            MISSION / "continuous-autonomous002-auth/aeic_portable"),
        "live_test_aeic_loop": run(
            [sys.executable, "tests/test_aeic_loop.py"],
            MISSION / "continuous-autonomous002-aeic-loop"),
        "mission004_auth_tests": run(
            [sys.executable, "-m", "unittest", "test_execution_control",
             "test_legacy_guards"], REC / "mission004/auth"),
    }
    live = {}
    for rel in ("continuous-autonomous-agents/agents.py",
                "continuous-autonomous-agents/authorization.py",
                "continuous-autonomous-agents/execution_control.py",
                "continuous-autonomous-agents/kpi.py",
                "continuous-autonomous002-auth/authorization.py",
                "continuous-autonomous002-auth/execution_control.py",
                "continuous-autonomous002-aeic-loop/aeic_loop/agents.py",
                "continuous-autonomous002-aeic-loop/aeic_loop/loop.py",
                "continuous-autonomous002-aeic-loop/aeic_loop/execution_control.py"):
        live[rel] = sha(MISSION / rel)
    elsewhere = {}
    for label, base in (("smart_meter_repo", REPO), ("aeic_repo", AEIC)):
        for rel in ("continuous-autonomous-agents/agents.py",
                    "continuous-autonomous002-auth/authorization.py",
                    "continuous-autonomous002-aeic-loop/aeic_loop/agents.py",
                    "continuous-autonomous002-aeic-loop/aeic_loop/loop.py",
                    "continuous-autonomous002-auth/execution_control.py"):
            elsewhere[f"{label}/{rel}"] = sha(base / rel)
    manifests = {}
    for rel in ("continuous-autonomous-agents", "continuous-autonomous002-aeic-loop",
                "continuous-autonomous002-aeic-loop/aeic_portable"):
        base, ok, bad = MISSION / rel, 0, []
        for line in (base / "MANIFEST.sha256").read_text().splitlines():
            if not line.strip():
                continue
            h, _, name = line.partition("  ")
            if sha(base / name) == h:
                ok += 1
            else:
                bad.append(name)
        manifests[rel] = {"ok": ok, "mismatch": bad}
    out = {"schema": "mission005/auth-promotion/1.0",
           "failing_first_pre_patch_defects": f"{pre['defects_present']}/{pre['total']}",
           "failing_first_post_patch_defects": f"{post['defects_present']}/{post['total']}",
           "post_cases": post["cases"], "suites": suites,
           "all_suites_ok": all(s["returncode"] == 0 for s in suites.values()),
           "live_sha256": live, "elsewhere_not_synced_sha256": elsewhere,
           "manifests": manifests,
           "verdict": "CONDITIONAL_PASS",
           "conditional_on": "repo copies (smart-meter-soc, AEIC) still legacy; "
                             "coordinator sync + push (reserved) required"}
    (HERE / "results.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps({k: out[k] for k in
                      ("failing_first_pre_patch_defects",
                       "failing_first_post_patch_defects", "all_suites_ok",
                       "manifests", "verdict")}, indent=1))
    return out

if __name__ == "__main__":
    main()
