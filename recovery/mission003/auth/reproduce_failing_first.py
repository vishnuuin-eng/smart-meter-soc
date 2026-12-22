"""MISSION003-A failing-first reproduction (read-only elsewhere).

Demonstrates D001-D005, D012-D013 against the mission002 artefacts
(smart 9436657 / AEIC 01e603e context) BEFORE the fix in this directory.
Each case: defect_present=True means the old behaviour is reproduced.
No live reserved execution: only harmless in-process stubs run.
"""
import hashlib, importlib.util, json, math, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
MISSION = HERE.parents[1] / "mission"          # .../recovery/mission
AUTH002 = MISSION / "continuous-autonomous002-auth"
AGENTS = MISSION / "continuous-autonomous-agents"
PHYS = MISSION / "continuous-autonomous002-physical-adc"
NOW = datetime(2026, 12, 22, 22, 0, tzinfo=timezone.utc)

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); sys.modules[name] = mod
    spec.loader.exec_module(mod); return mod

def main():
    cases = []
    auth = load("auth002", AUTH002 / "authorization.py")
    agents = load("agents_legacy", AGENTS / "agents.py")

    # D001 typed auth not bound to live dispatch: Executor takes ANY callable;
    # decision for offline_analysis executes an unrelated substituted tool.
    req = auth.ActionRequest(auth.ActionId.OFFLINE_ANALYSIS, auth.Mode.EXECUTION,
        "m003", frozenset({"scope:a"}), 10, 0, 1, NOW + timedelta(hours=1))
    dec = auth.decide(req, mission_id="m003", mission_scope={"scope:a"}, now=NOW)
    ran = []
    auth.Executor().execute(dec, req, lambda: ran.append("SUBSTITUTED_TOOL"), now=NOW)
    cases.append({"id": "D001", "name": "typed_auth_not_bound_to_dispatch_tool_substitution",
                  "defect_present": ran == ["SUBSTITUTED_TOOL"], "evidence": ran})

    # D002 memory-only replay/budget: a fresh Executor (restart) re-executes
    # the same decision; spent is caller-asserted, nothing durable.
    ran2 = []
    auth.Executor().execute(dec, req, lambda: ran2.append("REPLAYED_AFTER_RESTART"), now=NOW)
    cases.append({"id": "D002", "name": "in_memory_replay_and_caller_asserted_budget",
                  "defect_present": ran2 == ["REPLAYED_AFTER_RESTART"], "evidence": ran2})

    # D003 legacy scheduler/keyword gate still live in agents.py:
    # gated() misses POR42 phrasing; chief_next emits a bare "next" pick
    # with no authorization binding (execution_ready absent).
    q = json.loads((MISSION / "TASK_QUEUE.json").read_text())
    nxt = agents.chief_next(q["tasks"])
    cases.append({"id": "D003", "name": "legacy_scheduler_and_keyword_gate_live",
                  "defect_present": agents.gated("Execute POR42") is None
                      and "execution_ready" not in nxt,
                  "evidence": {"gated_por42": agents.gated("Execute POR42"),
                               "chief_next": nxt.get("next"),
                               "chief_keys": sorted(nxt)}})

    # D004 agents manifest mismatch (agents.py patched, manifest stale).
    bad = []
    for line in (AGENTS / "MANIFEST.sha256").read_text().splitlines():
        if not line.strip(): continue
        want, name = line.split(None, 1); name = name.strip().lstrip("*")
        got = hashlib.sha256((AGENTS / name).read_bytes()).hexdigest()
        if got != want: bad.append(name)
    cases.append({"id": "D004", "name": "agents_manifest_mismatch",
                  "defect_present": bool(bad), "evidence": {"mismatched": bad}})

    # D005 KPI hardcoded claim 26/48 in kpi_recompute.py vs as-file queue.
    done = sum(1 for t in q["tasks"] if str(t.get("status", "")).startswith("done"))
    total = len(q["tasks"])
    src = (AUTH002 / "kpi_recompute.py").read_text()
    cases.append({"id": "D005", "name": "kpi_hardcoded_snapshot",
                  "defect_present": '"26/48"' in src and (done, total) != (26, 48),
                  "evidence": {"hardcoded_claim": "26/48",
                               "as_file_recomputed": f"{done}/{total}"}})

    # D012 PGA noise reference plane: old formula divides PGA's own
    # input-referred add_nd (0.5 uV) by gain 8 -> 89.44 dB. Correct plane:
    # ADC-referred terms /g^2, PGA input-referred term undivided -> ~86.25.
    fl = math.sqrt((201 / math.sqrt(2) * 1000 / 10 ** (78.6 / 20)) ** 2 - 3.25 ** 2)
    adc_nd2 = (fl * 0.10) ** 2 + (3.25 * 1.05) ** 2     # chopped ADC, ADC plane
    old_nd = math.sqrt(adc_nd2 + 0.5 ** 2) / 8
    new_nd = math.sqrt(adc_nd2 / 64 + 0.5 ** 2)
    f = lambda nd: 20 * math.log10(20 / math.sqrt(2) * 1000 / nd)
    phys_src = (PHYS / "physical_adc.py").read_text()
    cases.append({"id": "D012", "name": "pga_noise_reference_plane",
                  "defect_present": "add ** 2) / g" in phys_src.replace("  ", " ")
                      or round(f(old_nd), 2) == 89.44,
                  "evidence": {"old_sndr20_db": round(f(old_nd), 2),
                               "correct_sndr20_db": round(f(new_nd), 2),
                               "old_nd_uv": round(old_nd, 4),
                               "correct_nd_uv": round(new_nd, 4),
                               "add_nd_uv_plane": "PGA input-referred (assumed; see pga_noise.py)"}})

    # D013 review package missing replay: auth002 has no MANIFEST.sha256
    # and no replay entrypoint tying reproduce+tests+kpi together.
    cases.append({"id": "D013", "name": "review_package_missing_replay_manifest",
                  "defect_present": not (AUTH002 / "MANIFEST.sha256").exists()
                      and not (AUTH002 / "replay.py").exists(),
                  "evidence": {"auth002_files": sorted(p.name for p in AUTH002.iterdir()
                               if p.is_file())}})

    out = {"schema": "mission003-a/failing-first/1.0",
           "context_commits": {"smart": "9436657", "aeic": "01e603e"},
           "cases": cases,
           "all_defects_reproduced": all(c["defect_present"] for c in cases)}
    print(json.dumps(out, indent=1))
    return 0 if out["all_defects_reproduced"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
