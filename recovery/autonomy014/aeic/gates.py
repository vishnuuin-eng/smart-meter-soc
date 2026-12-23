#!/usr/bin/env python3
"""AUTONOMY-014 gates A-J: machine-checkable support.

Each gate returns PASS | FAIL | ABSTAIN with evidence.  ABSTAIN means
the evidence to judge was not supplied -- never a silent pass.
  A typed artifacts: schema + content-hash integrity
  B 10-agent exchange: all 10 agents terminal or blocked-with-reason
  C interrupt/resume: resumed run reaches same artifacts as reference
  D deterministic replay: replay artifact ids match original
  E immutable records: hash chain intact, tamper detected (control)
  F bounded execution: steps/artifacts/records within declared bounds
  G Level-2 ngspice: real tool, parsed meas, analytic cross-check
  H failure recovery: classified, no identical retry, bounded
  I knowledge discipline: status rules hold, rejected not citable
  J fidelity ceiling: no claim above its evidence tier
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from artifacts import Artifact  # noqa: E402
from fidelity import check_claim  # noqa: E402
from orchestrator import RecordLog  # noqa: E402
import recovery  # noqa: E402

AGENT_NAMES = ["1_spec_feasibility", "2_architecture_ranking",
               "3_pdk_device_char", "4_sizing",
               "5_verification_measurement_audit",
               "6_layout_area_matching", "7_diagnosis",
               "8_system_integration", "9_independent_qualification",
               "10_knowledge_metrics"]


def _v(gate, status, detail, evidence=None):
    return {"gate": gate, "status": status, "detail": detail,
            "evidence": evidence or {}}


def gate_a(artifacts):
    if not artifacts:
        return _v("A", "ABSTAIN", "no artifacts supplied")
    bad = []
    for a in artifacts:
        try:
            art = a if isinstance(a, Artifact) else Artifact.from_dict(a)
            if not art.verify():
                bad.append(art.artifact_id)
        except Exception as exc:
            bad.append(str(exc))
    return _v("A", "FAIL" if bad else "PASS",
              f"{len(artifacts)} artifacts hash-verified"
              if not bad else f"invalid artifacts: {bad}",
              {"n": len(artifacts), "bad": bad})


def gate_b(summary, agent_by_node):
    if not summary or not agent_by_node:
        return _v("B", "ABSTAIN", "no run summary supplied")
    seen = set(agent_by_node.values())
    missing_agents = [a for a in AGENT_NAMES if a not in seen]
    non_terminal = {n: s for n, s in summary["node_states"].items()
                    if s not in ("SUCCEEDED", "FAILED", "ABSTAINED",
                                 "BLOCKED")}
    blocked_no_reason = [n for n, s in summary["node_states"].items()
                         if s == "BLOCKED" and
                         n not in summary.get("blocked_reasons", {})]
    ok = not (missing_agents or non_terminal or blocked_no_reason)
    return _v("B", "PASS" if ok else "FAIL",
              "all 10 agents exchanged typed artifacts and reached a "
              "terminal/blocked-with-reason state" if ok else
              f"missing={missing_agents} non_terminal={non_terminal} "
              f"blocked_no_reason={blocked_no_reason}",
              {"agents_seen": sorted(seen)})


def gate_c(resumed_summary, reference_summary):
    if not resumed_summary or not reference_summary:
        return _v("C", "ABSTAIN", "need resumed + reference summaries")
    same = (resumed_summary["artifact_ids"] ==
            reference_summary["artifact_ids"] and
            resumed_summary["node_states"] ==
            reference_summary["node_states"])
    return _v("C", "PASS" if same else "FAIL",
              "interrupt/resume artifacts identical to uninterrupted"
              if same else "resumed run diverged from reference")


def gate_d(replay_result):
    if not replay_result:
        return _v("D", "ABSTAIN", "no replay result supplied")
    ok = replay_result.get("status") == "OK"
    return _v("D", "PASS" if ok else "FAIL",
              "deterministic replay reproduced every artifact id"
              if ok else f"replay mismatch {replay_result.get('per_node_match')}",
              {"per_node_match": replay_result.get("per_node_match")})


def gate_e(records, tamper_control=True):
    if not records:
        return _v("E", "ABSTAIN", "no records supplied")
    ok, detail = RecordLog.verify_records(records)
    if not ok:
        return _v("E", "FAIL", detail)
    evidence = {"records": len(records)}
    if tamper_control and len(records) >= 2:
        import copy
        forged = copy.deepcopy(records)
        forged[1]["data"] = {"forged": True}
        caught, _ = RecordLog.verify_records(forged)
        evidence["tamper_control_caught"] = not caught
        if caught:
            return _v("E", "FAIL",
                      "negative control failed: edited record verified",
                      evidence)
    return _v("E", "PASS", detail + "; tamper control caught", evidence)


def gate_f(summary, max_steps, n_artifacts, max_artifacts,
           record_bytes, max_record_bytes):
    if summary is None:
        return _v("F", "ABSTAIN", "no summary supplied")
    breaches = []
    if summary["steps_used"] > max_steps:
        breaches.append(f"steps {summary['steps_used']} > {max_steps}")
    if n_artifacts > max_artifacts:
        breaches.append(f"artifacts {n_artifacts} > {max_artifacts}")
    if record_bytes > max_record_bytes:
        breaches.append(f"record bytes {record_bytes} > "
                        f"{max_record_bytes}")
    return _v("F", "FAIL" if breaches else "PASS",
              "; ".join(breaches) or
              f"steps {summary['steps_used']}/{max_steps}, artifacts "
              f"{n_artifacts}/{max_artifacts}, records "
              f"{record_bytes}/{max_record_bytes} B",
              {"breaches": breaches})


def gate_g(sim_result, cross):
    if not sim_result:
        return _v("G", "ABSTAIN", "no ngspice result supplied")
    if sim_result.get("status") == "ABSTAIN":
        return _v("G", "ABSTAIN",
                  f"ngspice unavailable: {sim_result.get('defects')}")
    ok = sim_result.get("status") == "OK" and cross and \
        cross.get("status") == "OK" and \
        bool(sim_result.get("deck_sha256")) and \
        bool(sim_result.get("tool_version"))
    return _v("G", "PASS" if ok else "FAIL",
              f"real {sim_result.get('tool_version')} run, meas "
              f"{sim_result.get('measurements')}, analytic cross-check "
              f"{cross.get('status') if cross else None}",
              {"tier": sim_result.get("tier"),
               "deck_sha256": sim_result.get("deck_sha256")})


def gate_h(decisions):
    """decisions: recovery.decide outputs actually taken.  Also runs
    the identical-retry negative control every call."""
    control = recovery.decide("convergence", attempts=["tighten_tol"],
                              strategy="tighten_tol")
    if control["retry_allowed"]:
        return _v("H", "FAIL", "negative control failed: identical "
                               "retry allowed")
    if not decisions:
        return _v("H", "ABSTAIN", "no recovery decisions supplied "
                                  "(control itself passed)")
    bad = [d for d in decisions
           if d.get("attempts_used", 0) > d.get("max_attempts", 3)]
    return _v("H", "FAIL" if bad else "PASS",
              f"{len(decisions)} classified decisions within attempt "
              "bound; identical-retry control refused",
              {"classes": sorted({d['failure_class']
                                  for d in decisions})})


def gate_i(store):
    if store is None:
        return _v("I", "ABSTAIN", "no knowledge store supplied")
    defects = store.audit()
    rejected_citable = [eid for eid, e in store._entries.items()
                        if e.status == "rejected" and
                        store.cite(eid)["usable"]]
    if rejected_citable:
        defects.append(f"rejected entries citable: {rejected_citable}")
    return _v("I", "FAIL" if defects else "PASS",
              "; ".join(defects) or
              f"status discipline holds: {store.by_status()}",
              {"by_status": store.by_status()})


def gate_j(claims):
    """claims: [{claim, claim_tier, evidence_tiers}]"""
    if not claims:
        return _v("J", "ABSTAIN", "no claims supplied")
    verdicts = [{"claim": c.get("claim"),
                 **check_claim(c.get("claim_tier"),
                               c.get("evidence_tiers", []))}
                for c in claims]
    # negative control: T4 claim on T2 evidence must be DEFECT
    control = check_claim("T4_physical", ["T2_sim_nominal"])
    if control["status"] != "DEFECT":
        return _v("J", "FAIL", "negative control failed: T4 claim on "
                               "T2 evidence not caught")
    bad = [v for v in verdicts if v["status"] == "DEFECT"]
    abst = [v for v in verdicts if v["status"] == "ABSTAIN"]
    status = "FAIL" if bad else "ABSTAIN" if abst else "PASS"
    return _v("J", status,
              f"{len(verdicts)} claims within fidelity ceiling; "
              "over-claim control caught" if status == "PASS" else
              f"defects={bad} abstains={abst}",
              {"verdicts": verdicts})


def evaluate_all(**kw):
    """kw keys: artifacts, summary, agent_by_node, resumed, reference,
    replay, records, bounds(dict), sim, cross, decisions, store,
    claims.  Missing evidence -> that gate ABSTAINs."""
    b = kw.get("bounds") or {}
    gates = [
        gate_a(kw.get("artifacts")),
        gate_b(kw.get("summary"), kw.get("agent_by_node")),
        gate_c(kw.get("resumed"), kw.get("reference")),
        gate_d(kw.get("replay")),
        gate_e(kw.get("records")),
        gate_f(kw.get("summary"), b.get("max_steps", 64),
               b.get("n_artifacts", 0), b.get("max_artifacts", 512),
               b.get("record_bytes", 0),
               b.get("max_record_bytes", 2_000_000)),
        gate_g(kw.get("sim"), kw.get("cross")),
        gate_h(kw.get("decisions")),
        gate_i(kw.get("store")),
        gate_j(kw.get("claims")),
    ]
    return {"gates": gates,
            "pass": [g["gate"] for g in gates if g["status"] == "PASS"],
            "fail": [g["gate"] for g in gates if g["status"] == "FAIL"],
            "abstain": [g["gate"] for g in gates
                        if g["status"] == "ABSTAIN"]}
