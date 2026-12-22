"""C36 KPI recompute from TASK_QUEUE / ledgers as-file (read-only).

Verifies the snapshot claim 26/48 done against the stale offline8 baseline
18/36 in continuous-autonomous-agents/kpi_dashboard.json. Anything the
ledgers do not establish is reported as "UNKNOWN", never estimated.
"""
from __future__ import annotations
import collections, hashlib, json, re
from pathlib import Path
import authorization as Z

MISSION = Path(__file__).resolve().parent.parent
UNKNOWN = "UNKNOWN"


def _sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()


def measure(mission=MISSION):
    mission = Path(mission)
    tq = json.loads((mission / "TASK_QUEUE.json").read_text())
    tasks = tq["tasks"]
    appr_doc = json.loads((mission / "APPROVAL_LEDGER.json").read_text())
    approvals = appr_doc["entries"]
    exp_lines = [l for l in (mission / "EXPERIMENT_LEDGER.jsonl")
                 .read_text().splitlines() if l.strip()]
    experiments = [json.loads(l) for l in exp_lines]
    state = json.loads((mission / "CURRENT_STATE.json").read_text())
    old = json.loads((mission / "continuous-autonomous-agents"
                      / "kpi_dashboard.json").read_text())

    status = collections.Counter(t["status"].split("_")[0] for t in tasks)
    done, total = status["done"], len(tasks)
    ids = [t["id"] for t in tasks]
    claims_text = (mission / "CLAIM_REGISTER.md").read_text()
    defect_text = (mission / "DEFECT_REGISTER.md").read_text()
    claim_rows = [l for l in claims_text.splitlines() if re.match(r"\| C\d+", l)]
    defect_rows = re.findall(r"\| (D-\d+) \| (Critical|Major|Minor) \|", defect_text)

    # Budget spent/cap: first explicit pair per CURRENT_STATE budget string.
    # Strings without a pair, or with several pairs, are flagged, not guessed.
    budgets, ambiguous = [], []
    for k, v in state.get("budgets", {}).items():
        pairs = re.findall(r"(\d+)\s*/\s*(\d+)", str(v))
        if len(pairs) == 1:
            budgets.append({"budget": k, "spent": int(pairs[0][0]),
                            "cap": int(pairs[0][1])})
        elif len(pairs) > 1:
            ambiguous.append(k)
    sched = Z.schedule_proposals(tasks)
    sm, ae = state.get("smart_meter", {}), state.get("aeic", {})
    cpa = ae.get("headline_cpa")
    return {
        "schema": "aeic-gf180-mission/kpi-recompute/002-auth",
        "sources": {f: {"sha256": _sha(mission / f)} for f in
                    ("TASK_QUEUE.json", "APPROVAL_LEDGER.json",
                     "EXPERIMENT_LEDGER.jsonl", "CURRENT_STATE.json",
                     "CLAIM_REGISTER.md", "DEFECT_REGISTER.md")},
        "source_updated": {"task_queue": tq.get("updated"),
                           "current_state": state.get("updated"),
                           "approval_ledger": appr_doc.get("updated")},
        "tasks": {"total": total, "done": done,
                  "done_frac": round(done / total, 4) if total else UNKNOWN,
                  "by_status_prefix": dict(sorted(status.items())),
                  "blocked_or_hold": status["blocked"] + status["hold"],
                  "duplicate_ids": sorted(i for i, c in
                                          collections.Counter(ids).items() if c > 1),
                  "done_ids": [t["id"] for t in tasks
                               if t["status"].startswith("done")]},
        "snapshot_verification": {
            "claimed": "26/48", "recomputed": f"{done}/{total}",
            "verified": (done, total) == (26, 48),
            "old_baseline": f"{old['tasks']['by_status_prefix'].get('done')}"
                            f"/{old['tasks']['total']}",
            "old_baseline_source_updated": old.get("source_updated"),
            "delta_done": done - old["tasks"]["by_status_prefix"].get("done", 0),
            "delta_total": total - old["tasks"]["total"],
            "note": "Old 18/36 was the offline8 as-file baseline; queue has "
                    "since grown to C36 and 8 more tasks are done. Both "
                    "numbers are as-file counts, not quality claims."},
        "approvals": {"total": len(approvals),
                      "pending_owner": sum("pending_owner" in e["status"]
                                           for e in approvals),
                      "by_status_prefix": dict(sorted(collections.Counter(
                          e["status"].split("_")[0] for e in approvals).items())),
                      "freshness": UNKNOWN + ": approval ledger stamp "
                      f"{appr_doc.get('updated')} predates task-queue stamp "
                      f"{tq.get('updated')}; post-offline6 approvals (OP-1, "
                      "CHV26, host-build, POR42 gates) are not entries here, "
                      "so pending count is as-file only"},
        "experiments_logged": len(experiments),
        "experiments_freshness": UNKNOWN + ": ledger ends "
            f"{max((e.get('date','') for e in experiments), default=UNKNOWN)}; "
            "later campaigns are recorded in CURRENT_STATE, not this ledger",
        "claims_rows": len(claim_rows),
        "defects": {"rows": len(defect_rows),
                    "by_severity": {s: sum(1 for _, x in defect_rows if x == s)
                                    for s in ("Critical", "Major", "Minor")}},
        "budgets_parsed_single_pair": budgets,
        "budgets_ambiguous_multi_pair": ambiguous,
        "budget_utilisation_parsed": (
            round(sum(b["spent"] for b in budgets) /
                  sum(b["cap"] for b in budgets), 4) if budgets else UNKNOWN),
        "budget_utilisation_note": "Parsed over single-pair budget strings "
            "only; multi-pair strings listed as ambiguous and excluded, so "
            "this is NOT comparable with the old 0.475 (different budget set).",
        "smart_meter_as_file": {
            "die_mm": sm.get("die_mm", UNKNOWN),
            "logic_mm2": sm.get("logic_mm2", UNKNOWN),
            "afe_power_mw_tt": sm.get("afe_power_mw_tt", UNKNOWN),
            "firmware_bytes": sm.get("firmware_bytes", UNKNOWN),
            "firmware_reserve_bytes": sm.get("firmware_reserve_bytes", UNKNOWN),
            "adc_sndr_spec_db": sm.get("adc", {}).get("sndr_spec_db", UNKNOWN),
            "routing": sm.get("routing", UNKNOWN),
            "rtl_freeze": sm.get("rtl_freeze", UNKNOWN)},
        "aeic_as_file": {
            "registry_equations": ae.get("registry_equations", UNKNOWN),
            "lut_points": ae.get("lut_points", UNKNOWN),
            "lut_holdout_gmid_p95_pct": ae.get("lut_holdout_gmid_p95_pct", UNKNOWN),
            "rd012": ae.get("rd012", UNKNOWN), "g0": ae.get("g0", UNKNOWN),
            "python313": ae.get("python313", UNKNOWN)},
        "unavailable_unknown": {
            "headline_cpa": cpa if cpa not in (None, "unknown") else UNKNOWN,
            "afe_layout_fit": UNKNOWN + ": no layout drawn; nominal ledger "
                              "overflow retained, fit not claimed",
            "post_layout_drc_lvs_pex_sta": UNKNOWN + ": routing not converged, "
                              "freeze unsigned, A0 not launched",
            "fnoicor1_flicker_verdict": "FAIL retained (78.5-78.9 dB vs 85 dB); "
                              "foundry correlation " + UNKNOWN,
            "adc_20mv": "FAIL retained; amplitude spec disposition " + UNKNOWN,
            "rd011b_qualification": UNKNOWN + ": blocked on owner PC "
                              "Python 3.13 rerun"},
        "scheduler_proposal_only": {
            "execution_ready": sched["execution_ready"],
            "next_proposal": sched["next_proposal"],
            "proposal_ids": [p["id"] for p in sched["proposals"]],
            "owner_authorization_flagged": [
                p["id"] for p in sched["proposals"]
                if p["requires_owner_authorization"]]},
    }


if __name__ == "__main__":
    print(json.dumps(measure(), indent=1))
