"""KPI dashboard baselines measured from mission ledgers (no invented numbers)."""
from __future__ import annotations
import collections, json, re
from pathlib import Path
import agents as A

M = A.MISSION

def _budget_pairs(state):
    """Extract spent/cap pairs like 165/200, 83/84 from CURRENT_STATE budget strings."""
    pairs = []
    for k, v in state.get("budgets", {}).items():
        m = re.search(r"(\d+)\s*/\s*(\d+)", str(v))
        if m: pairs.append({"budget": k, "spent": int(m.group(1)), "cap": int(m.group(2))})
    return pairs

def measure():
    tasks = json.loads((M / "TASK_QUEUE.json").read_text())["tasks"]
    approvals = json.loads((M / "APPROVAL_LEDGER.json").read_text())["entries"]
    experiments = [json.loads(l) for l in (M / "EXPERIMENT_LEDGER.jsonl").read_text().splitlines() if l.strip()]
    state = json.loads((M / "CURRENT_STATE.json").read_text())
    claims = A.verify_claims((M / "CLAIM_REGISTER.md").read_text())
    defects = A.failure_defects((M / "DEFECT_REGISTER.md").read_text())
    status = collections.Counter(t["status"].split("_")[0] for t in tasks)
    appr = collections.Counter(e["status"].split("_")[0] for e in approvals)
    budgets = _budget_pairs(state)
    sm, ae = state["smart_meter"], state["aeic"]
    return {
        "schema": "aeic-gf180-mission/kpi-baseline/1.0",
        "source_updated": {"task_queue": json.loads((M/'TASK_QUEUE.json').read_text()).get("updated"),
                           "current_state": state.get("updated")},
        "tasks": {"total": len(tasks), "by_status_prefix": dict(status),
                  "done_frac": round(status["done"] / len(tasks), 3),
                  "blocked_or_hold": status["blocked"] + status["hold"]},
        "approvals": {"total": len(approvals), "by_status_prefix": dict(appr),
                      "pending_owner": sum("pending_owner" in e["status"] for e in approvals)},
        "experiments_logged": len(experiments),
        "claims": claims, "defects": defects,
        "budgets_spent_cap": budgets,
        "budget_utilisation": round(sum(b["spent"] for b in budgets) / sum(b["cap"] for b in budgets), 3) if budgets else None,
        "smart_meter": {"die_mm": sm["die_mm"], "logic_mm2": sm["logic_mm2"],
                        "afe_power_mw_tt": sm["afe_power_mw_tt"], "fw": A.digital_fw(sm["firmware_bytes"]),
                        "adc_sndr_spec_db": sm["adc"]["sndr_spec_db"],
                        "routing": sm["routing"], "rtl_freeze": sm["rtl_freeze"]},
        "aeic": {"registry_equations": ae["registry_equations"], "lut_points": ae["lut_points"],
                 "lut_holdout_gmid_p95_pct": ae["lut_holdout_gmid_p95_pct"],
                 "rd012": ae["rd012"], "headline_cpa": ae["headline_cpa"]},
        "afe_layout": {s: A.layout_afe(s) for s in ("low", "nominal", "high")},
        "chief_next": A.chief_next(tasks),
        "caveats": ["Ledgers lag later offline16+/POR42/CHV26 work recorded outside these files; "
                    "baseline is exactly what these ledgers say, labelled [M] as-file.",
                    "Headline CPA unknown [U]; no cost KPI claimed.",
                    "AFE areas [E]/[U] ledger rows, no layout drawn; fit NOT claimed."],
    }

def render_md(k):
    t, a, s, e = k["tasks"], k["approvals"], k["smart_meter"], k["aeic"]
    lines = ["# KPI dashboard baseline (measured from ledgers)", "",
             f"Sources as-file: TASK_QUEUE `{k['source_updated']['task_queue']}`, "
             f"CURRENT_STATE `{k['source_updated']['current_state']}`. All values [M] as-file "
             "unless labelled otherwise.", "",
             "| KPI | Baseline |", "|---|---|",
             f"| Tasks done / total | {t['by_status_prefix'].get('done',0)}/{t['total']} ({t['done_frac']}) |",
             f"| Tasks blocked-or-hold | {t['blocked_or_hold']} |",
             f"| Approvals pending owner / total | {a['pending_owner']}/{a['total']} |",
             f"| Experiments logged | {k['experiments_logged']} |",
             f"| Claim rows | {k['claims']['claim_rows']} |",
             f"| Defect rows (C/M/m) | {k['defects']['defect_rows']} "
             f"({k['defects']['by_severity']['Critical']}/{k['defects']['by_severity']['Major']}/"
             f"{k['defects']['by_severity']['Minor']}) |",
             f"| Budget utilisation (parsed spent/cap) | {k['budget_utilisation']} |",
             f"| Firmware reserve | {s['fw']['reserve_bytes']} B ({s['fw']['reserve_pct']}%) {s['fw']['verdict']} |",
             f"| AFE power tt / logic | {s['afe_power_mw_tt']} mW / {s['logic_mm2']} mm2 |",
             f"| AEIC equations / LUT points / holdout p95 | {e['registry_equations']} / {e['lut_points']} / {e['lut_holdout_gmid_p95_pct']}% |",
             f"| Headline CPA | {e['headline_cpa']} [U] |",
             f"| Chief next proposal (not execution) | {k['chief_next']['next_proposal']} (ready {k['chief_next']['ready']}) |", "",
             "## AFE layout feasibility (reuse of continuous-layout-ip/area_ledger.py)", "",
             "| Scenario | Total mm2 | Gap vs 0.33 keepout (kum2) | Gap vs reserve (kum2) | Verdict |",
             "|---|---|---|---|---|"]
    for sc, v in k["afe_layout"].items():
        lines.append(f"| {sc} | {v['total_mm2']} | {v['gap_kum2']:+} | {v['gap_vs_reserve_kum2']:+} | {v['verdict']} |")
    lines += ["", "Nominal/high overflow the keepout; low fits the keepout only if every "
              "[U]/undesigned block lands low simultaneously and still misses the reserve target. "
              "**No fit claimed; no layout drawn; frame change is owner-gated.**", "",
              "## Caveats"] + [f"- {c}" for c in k["caveats"]]
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    k = measure(); here = Path(__file__).parent
    (here / "kpi_dashboard.json").write_text(json.dumps(k, indent=1) + "\n")
    (here / "KPI_DASHBOARD.md").write_text(render_md(k))
    print(json.dumps({"tasks": k["tasks"], "approvals_pending": k["approvals"]["pending_owner"],
                      "afe_nominal_gap_kum2": k["afe_layout"]["nominal"]["gap_kum2"],
                      "chief_next_proposal": k["chief_next"]["next_proposal"],
                      "execution_ready": False}, indent=1))
