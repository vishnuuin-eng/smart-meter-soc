#!/usr/bin/env python3
"""AUTONOMY-015 capability audit: 12 capabilities mapped to the 10
existing agents (013) + 014 infrastructure, honestly graded.

Status vocabulary (exactly the mission's):
  verified     executable + tested + evidence at the claimed tier
  partial      executable/tested but narrower than the capability name
  insufficient exists in name/screen only; cannot carry its claim
  missing      no executable capability before 015
  blocked      capability exists but an external/tool/owner gate stops it

status_before = audit of 013+014. status_after_015 = after this folder's
strengthening, still honest: a new screen is `partial`, never `verified`
at a tier it did not measure. validate() is the machine check; the
negative controls live in test_autonomy015.py.
"""
from _reuse import AGENT_NAMES_10

STATUSES = ("verified", "partial", "insufficient", "missing", "blocked")

# id, capability, mapped existing agents, status_before, evidence (013/014),
# gap, strengthened_by (015), status_after_015, remaining limit
CAPABILITIES = [
 dict(id="C01", capability="spec feasibility + constraint propagation",
      agents=["1_spec_feasibility", "8_system_integration"],
      status_before="verified",
      evidence=["autonomy013/aeic/constraint_engine.py",
                "autonomy013/aeic/test_autonomy013.py (56/56)",
                "0.795uV ADC noise chain reproduced"],
      gap="analytic only (T0); no spec negotiation / owner-gate workflow",
      strengthened_by="blocker_engine acceptance criteria reuse the "
                      "same UNKNOWN=abstain discipline",
      status_after_015="verified",
      remaining="T0 only; a feasible chain is not a qualified circuit"),
 dict(id="C02", capability="topology / architecture selection",
      agents=["2_architecture_ranking", "7_diagnosis"],
      status_before="partial",
      evidence=["autonomy013 ArchitectureRankingAgent: Pareto + weighted "
                "ranking, hard-fail exclusion, tested"],
      gap="ranks caller-supplied metrics only; no topology generation, "
          "headroom/swing feasibility, or excursion screening",
      strengthened_by="topology.py TopologyAgent (headroom stack, swing, "
                      "power proxy, rating gate, reuses 013 ranking)",
      status_after_015="partial",
      remaining="screen over declared topologies; does not invent new "
                "topologies or replace ngspice"),
 dict(id="C03", capability="device characterisation (gm/ID LUT)",
      agents=["3_pdk_device_char"],
      status_before="partial",
      evidence=["CP008 40,986-pt GF180 LUT query, no extrapolation, "
                "tested in 013"],
      gap="single PDK/corner set, W=10um Vsb=0 27C, no new "
          "characterisation runs, no mismatch/flicker parameters",
      strengthened_by="none in 015 (honest: not strengthened)",
      status_after_015="partial",
      remaining="Avt/flicker/rating parameters still UNKNOWN (P02/P03)"),
 dict(id="C04", capability="circuit sizing / optimisation",
      agents=["4_sizing", "3_pdk_device_char"],
      status_before="partial",
      evidence=["013 SizingAgent gm/ID screen; CP008 Candidate C beat "
                "manual area (historical, mission record)"],
      gap="single-stage OTA screen; no multi-objective optimiser loop "
          "closing on ngspice, no corner/MC-aware sizing",
      strengthened_by="learning.py ranks sizing/recovery strategies from "
                      "recorded outcomes (screen-level guidance only)",
      status_after_015="partial",
      remaining="no closed-loop transistor sizing qualified in 015"),
 dict(id="C05", capability="simulation execution + measurement audit",
      agents=["5_verification_measurement_audit"],
      status_before="partial",
      evidence=["014 ngspice_adapter: real ngspice-42, known-answer RC "
                "cross-check, deck screening, tested 39/39",
                "013 VerificationAgent recomputes SNDR/settling"],
      gap="adapter refuses .include/.lib so GF180 PDK decks need a "
          "reviewed allowlist extension; no PSS/Pnoise, no MC harness "
          "in the adapter itself",
      strengthened_by="qualification.py adds tier-ceiling + independence "
                      "checks over simulation claims",
      status_after_015="partial",
      remaining="T3 (corners/MC/noise) evidence still produced by "
                "mission scripts, not this adapter; CHOPPED_NOISE_"
                "BLOCKED stands"),
 dict(id="C06", capability="layout / physical feasibility",
      agents=["6_layout_area_matching"],
      status_before="insufficient",
      evidence=["013 LayoutAgent area ledger + Pelgrom + centroid check",
                "mission003-007 cells Magic DRC0/LVS PASS (historical)",
                "014 ws_cascode_2row 3559.8um2 DRC0/LVS match"],
      gap="area arithmetic only in the agent; no placement/packing "
          "feasibility, no drawn AFE slice, foundry DRC blocked",
      strengthened_by="layout_feasibility.py rectangle packing into a "
                      "WxH keepout with guard/overlap/unproven checks, "
                      "reusing 013 LayoutAgent ledger",
      status_after_015="partial",
      remaining="packing screen != layout; KLayout foundry DRC still "
                "TOOL_BLOCKED (P09, owner install gate); AFE fit FAIL "
                "stands (P05)"),
 dict(id="C07", capability="diagnosis + failure recovery",
      agents=["7_diagnosis"],
      status_before="partial",
      evidence=["013 DiagnosisAgent ablation-capped hypotheses",
                "014 recovery.py classify/decide, identical-retry "
                "refused, tested"],
      gap="single-step decision only; no multi-step recovery plan, "
          "budget, stop criteria, or reserved-gate routing",
      strengthened_by="recovery_planner.py bounded multi-step plans over "
                      "014 recovery.decide + reserved-gate escalation",
      status_after_015="partial",
      remaining="plan execution still needs the mission/sim layer; "
                "planner does not run decks"),
 dict(id="C08", capability="system integration budgets",
      agents=["8_system_integration", "1_spec_feasibility"],
      status_before="verified",
      evidence=["013 SystemIntegrationAgent power/area/noise RSS + FW "
                "reserve, missing-field abstention, tested"],
      gap="budget arithmetic only; no RTL/FW build or co-simulation",
      strengthened_by="blocker_engine P05/P08 criteria encode the same "
                      "budgets as closure gates",
      status_after_015="verified",
      remaining="verified at T0 budget tier only"),
 dict(id="C09", capability="independent qualification / claim audit",
      agents=["9_independent_qualification"],
      status_before="partial",
      evidence=["013 QualificationAgent seeded controls 6/6 defect + "
                "3/3 clean every run",
                "014 fidelity claim ceiling + gates A-J"],
      gap="claim kinds fixed; no evidence-independence, tier, or "
          "blocker-closure qualification; 014 gate I only PARTIAL "
          "(clean rerun, not clean checkout)",
      strengthened_by="qualification.py (controls + fidelity ceiling + "
                      "producer independence + knowledge citation) and "
                      "blocker_engine closure gate",
      status_after_015="partial",
      remaining="still not an independent clean-checkout qualification; "
                "RD-011B/RD-012 blocked (P11)"),
 dict(id="C10", capability="knowledge store + learning from outcomes",
      agents=["10_knowledge_metrics"],
      status_before="insufficient",
      evidence=["014 knowledge.py status discipline, tested",
                "013 KnowledgeMetricsAgent registry audit, CPA UNKNOWN"],
      gap="in-memory only, no persistence, no experiment ranking / "
          "learning; OOD learning NOT_QUALIFIED (013/014 record)",
      strengthened_by="learning.py persistent hash-verified experiment "
                      "store + context UCB ranking + held-out "
                      "evaluation vs context-blind baseline + OOD "
                      "abstention",
      status_after_015="partial",
      remaining="qualified only on the labelled synthetic benchmark + "
                "seeded historical outcomes in learning.py; no claim "
                "of general analog-design learning; CPA UNKNOWN"),
 dict(id="C11", capability="orchestration (DAG, resume, replay, bounds)",
      agents=["1_spec_feasibility", "2_architecture_ranking",
              "3_pdk_device_char", "4_sizing",
              "5_verification_measurement_audit",
              "6_layout_area_matching", "7_diagnosis",
              "8_system_integration", "9_independent_qualification",
              "10_knowledge_metrics"],
      status_before="verified",
      evidence=["014 orchestrator: 10/10 demo, interrupt/resume "
                "identical, replay 10/10, hash-chained records, "
                "bounds; gates A-J PASS; 39/39 tests"],
      gap="fixed default pipeline; no task-graph planning from "
          "blockers, critical path, budget allocation, or replan on "
          "failure",
      strengthened_by="orchestration_planner.py (topological plan, "
                      "critical path, ready set, budget, reserved-gate "
                      "blocking, failure replan via recovery_planner)",
      status_after_015="verified",
      remaining="verified for Level-1 agent DAGs; not Level-3 autonomy"),
 dict(id="C12", capability="blocker / program closure management",
      agents=["9_independent_qualification", "10_knowledge_metrics",
              "8_system_integration"],
      status_before="missing",
      evidence=["autonomy014/physical_system/BLOCKER_REGISTER.json: "
                "12 parents open / 0 retired, static JSON only"],
      gap="no machine-readable acceptance criteria, dependencies, "
          "budgets, or closure/reopen rules; closure was prose",
      strengthened_by="blocker_engine.py (12 blockers, criteria, deps, "
                      "budgets, evidence-gated closure/reopen, "
                      "hash-chained audit, persistence)",
      status_after_015="partial",
      remaining="engine enforces evidence shape/tier/independence; it "
                "cannot judge whether a supplied measurement is true "
                "-- that stays with qualification + owner gates"),
]


def validate(capabilities=CAPABILITIES):
    """Return list of defects; [] = matrix is internally consistent."""
    defects = []
    if len(capabilities) != 12:
        defects.append(f"expected 12 capabilities, got {len(capabilities)}")
    ids = [c["id"] for c in capabilities]
    if len(set(ids)) != len(ids):
        defects.append("duplicate capability ids")
    covered = set()
    for c in capabilities:
        for k in ("capability", "agents", "status_before", "evidence",
                  "gap", "strengthened_by", "status_after_015",
                  "remaining"):
            if not c.get(k):
                defects.append(f"{c.get('id')}: missing {k}")
        for s in ("status_before", "status_after_015"):
            if c.get(s) not in STATUSES:
                defects.append(f"{c['id']}: {s}={c.get(s)!r} not in "
                               f"{STATUSES}")
        for a in c.get("agents", []):
            covered.add(a)
            if a not in AGENT_NAMES_10:
                defects.append(f"{c['id']}: unknown agent {a!r}")
        if c.get("status_before") == "verified" and not c.get("evidence"):
            defects.append(f"{c['id']}: verified without evidence")
        # no silent upgrade: missing/insufficient cannot jump to verified
        # on the strength of one folder of screens
        if c.get("status_before") in ("missing", "insufficient") and \
                c.get("status_after_015") == "verified":
            defects.append(f"{c['id']}: {c['status_before']} -> verified "
                           "in one step is not credible")
    missing_agents = [a for a in AGENT_NAMES_10 if a not in covered]
    if missing_agents:
        defects.append(f"agents not mapped to any capability: "
                       f"{missing_agents}")
    return defects


def summary(capabilities=CAPABILITIES):
    from collections import Counter
    return {
        "n_capabilities": len(capabilities),
        "n_agents_mapped": len({a for c in capabilities
                                for a in c["agents"]}),
        "before": dict(Counter(c["status_before"] for c in capabilities)),
        "after_015": dict(Counter(c["status_after_015"]
                                  for c in capabilities)),
        "defects": validate(capabilities),
        "production_approved": False,
        "sprint": "Sprint12 active, Sprint13 not started, SMIC180 MVP "
                  "unchanged",
    }
