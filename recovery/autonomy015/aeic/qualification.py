#!/usr/bin/env python3
"""AUTONOMY-015 qualification (strengthens C09).

Layers three existing mechanisms over one claim:
  1. 013 QualificationAgent seeded controls + claim-kind checks,
  2. 014 fidelity claim ceiling (claim tier <= evidence tier),
  3. evidence independence (>=2 producers for a 'verified' claim,
     the 014 knowledge rule) + optional 014 knowledge citation check.
A claim failing any layer is DEFECT; missing evidence is ABSTAIN,
never a silent pass. Controls run on every audit; if the underlying
013 agent fails its own controls the audit is void (DEFECT).
"""
from _reuse import agents013, mod014

A013 = agents013()
fidelity = mod014("fidelity")


def audit_claim(claim, knowledge_store=None):
    """claim: {claim, kind, evidence, claim_tier, evidence_tiers,
    evidence_refs:[{ref,producer}], verified:bool,
    knowledge_ids:[...]}"""
    defects, missing, layers = [], [], {}
    # layer 1: 013 controls + kind check (controls inside run())
    r = A013.QualificationAgent().run({"claims": [claim]})
    layers["controls"] = r.quantities
    if r.status == "DEFECT" and not r.outputs.get("verdicts"):
        return {"claim": claim.get("claim"), "status": "DEFECT",
                "detail": "013 qualification agent failed own controls; "
                          "audit void", "layers": layers}
    verdict = (r.outputs.get("verdicts") or [{}])[0]
    layers["kind_check"] = verdict
    if verdict.get("status") == "DEFECT":
        defects.append(verdict.get("detail", "kind check defect"))
    elif verdict.get("status") == "ABSTAIN":
        missing.append(verdict.get("detail", "kind check abstain"))
    # layer 2: fidelity ceiling (only when tiers declared)
    if claim.get("claim_tier"):
        fc = fidelity.check_claim(claim["claim_tier"],
                                  claim.get("evidence_tiers") or [])
        layers["fidelity"] = fc
        if fc["status"] == "DEFECT":
            defects.append(fc["detail"])
        elif fc["status"] == "ABSTAIN":
            missing.append(fc["detail"])
    # layer 3: independence for verified claims
    if claim.get("verified"):
        refs = [e for e in claim.get("evidence_refs") or [] if e.get("ref")]
        producers = {e.get("producer") for e in refs if e.get("producer")}
        layers["independence"] = {"refs": len(refs),
                                  "producers": sorted(producers)}
        if len(refs) < 2 or len(producers) < 2:
            defects.append(
                f"verified claim rests on {len(refs)} ref(s) / "
                f"{len(producers)} producer(s); needs >=2 independent "
                "(same tool twice is one witness)")
    # optional knowledge citation discipline
    if knowledge_store is not None:
        cites = [knowledge_store.cite(k)
                 for k in claim.get("knowledge_ids") or []]
        layers["citations"] = cites
        for c in cites:
            if not c["usable"]:
                defects.append(f"knowledge {c['entry_id']}: {c['detail']}")
    status = "DEFECT" if defects else "ABSTAIN" if missing else "PASS"
    return {"claim": claim.get("claim"), "status": status,
            "defects": defects, "missing": missing, "layers": layers}


# Seeded controls for the 015 layers (013 controls run inside audit).
SEEDED_DEFECT_CLAIMS_015 = [
    {"claim": "MC_QUALIFIED_ON_NOMINAL", "kind": "scoped",
     "evidence": {"scope": "screen_only"},
     "claim_tier": "T3_sim_qualified",
     "evidence_tiers": ["T2_sim_nominal"]},
    {"claim": "VERIFIED_ONE_WITNESS", "kind": "scoped",
     "evidence": {"scope": "screen_only"}, "verified": True,
     "evidence_refs": [{"ref": "run1", "producer": "ngspice"},
                       {"ref": "run2", "producer": "ngspice"}]},
    {"claim": "LAYOUT_PASS_ON_AREA_MATH", "kind": "scoped",
     "evidence": {"scope": "screen_only"},
     "claim_tier": "T4_physical", "evidence_tiers": ["T0_analytic"]},
]
SEEDED_CLEAN_CLAIMS_015 = [
    {"claim": "SCREEN_SCOPED", "kind": "scoped",
     "evidence": {"scope": "screen_only"},
     "claim_tier": "T0_analytic", "evidence_tiers": ["T0_analytic"]},
    {"claim": "VERIFIED_TWO_WITNESSES", "kind": "scoped",
     "evidence": {"scope": "screen_only"}, "verified": True,
     "evidence_refs": [{"ref": "a", "producer": "ngspice"},
                       {"ref": "b", "producer": "independent_audit"}]},
]


def run_controls():
    defect = [audit_claim(c) for c in SEEDED_DEFECT_CLAIMS_015]
    clean = [audit_claim(c) for c in SEEDED_CLEAN_CLAIMS_015]
    fn = [d["claim"] for d in defect if d["status"] != "DEFECT"]
    fp = [c["claim"] for c in clean if c["status"] == "DEFECT"]
    return {"defect_caught": len(defect) - len(fn),
            "defect_total": len(defect),
            "clean_passed": len(clean) - len(fp),
            "clean_total": len(clean),
            "false_negatives": fn, "false_positives": fp,
            "status": "PASS" if not fn and not fp else "DEFECT"}
