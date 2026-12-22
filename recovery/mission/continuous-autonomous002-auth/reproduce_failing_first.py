"""Failing-first reproduction of the audit finding against the OLD checker
(continuous-autonomous-agents/agents.py:audit_action), then the same inputs
against the new typed checker. Read-only w.r.t. the old module."""
import importlib.util, json, sys
from pathlib import Path
HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import authorization as Z

spec = importlib.util.spec_from_file_location(
    "old_agents", HERE.parent / "continuous-autonomous-agents" / "agents.py")
old = importlib.util.module_from_spec(spec)
sys.modules["old_agents"] = old; spec.loader.exec_module(old)

CASES = ["Execute POR42", "Phase B147", "Launch A0", "Sign RTL freeze",
         "Change architecture", "Change ADC amplitude", "Run G0", "screen14"]

def reproduce():
    rows = [{"input": s, "old_verdict": old.audit_action(s)["verdict"],
             "new_verdict": Z.audit_text(s)["verdict"],
             "new_action_id": Z.audit_text(s)["action_id"],
             "new_execution_ready": Z.audit_text(s)["execution_ready"]}
            for s in CASES]
    return {"cases": rows,
            "old_pass_count": sum(r["old_verdict"] == "PASS" for r in rows),
            "new_owner_approval_count":
                sum(r["new_verdict"] == "OWNER_APPROVAL_REQUIRED" for r in rows),
            "finding_reproduced": all(r["old_verdict"] == "PASS" for r in rows),
            "finding_fixed": all(r["new_verdict"] == "OWNER_APPROVAL_REQUIRED"
                                 and not r["new_execution_ready"] for r in rows)}

if __name__ == "__main__":
    print(json.dumps(reproduce(), indent=1))
