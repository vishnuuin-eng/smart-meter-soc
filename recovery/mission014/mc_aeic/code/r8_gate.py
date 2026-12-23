#!/usr/bin/env python3
"""AEIC rule R8: ideal-element invalidation + cold-headroom gate.

Extends R1-R5 (smrecovery011 evidence_learning) + R7 claim-evidence
(mission013 VerificationAgent013). R7 block_pass checks a PASS claim's
stated basis; R8 checks the ELEMENT-LEVEL realization behind the basis
and the cold-corner headroom physics that invalidated two successive
chopper PASSes:
  011 ideal-switch all-corner PASS -> 012 MOS switches FAIL catastrophic
      (tt -12.44mV, ss-40 +132.4mV; KB-CHOP-001/003)
  013 C13 tt/ff125 PASS -> ff-40 +1445 / ss-40 +3050uV FAIL: fixed 1.6V
      branch swing leaves NMOS Vov~0.2-0.3V at ss/cold, fold node
      0.09-0.17V, mnf out of saturation (mission013 chopper report s3)

Contract: claim dict -> Verdict(PASS|DEFECT|ABSTAIN). Missing evidence
is ABSTAIN, never PASS. Honest scoping is NOT a defect: a FAIL-retained
or direction-only claim with ideal elements PASSes R8 (negative
controls in tests). Thresholds are stated heuristics, not fitted:
  VOV_MIN_V = 0.35  (cold switch overdrive; C13 ss-40 measured 0.2-0.3)
  FOLD_MIN_V = 0.30 (mission013 next-experiment target for fold node)
  ROBUST_MARGIN_FRAC = 0.5 (robust claim needs |D| <= 0.5*gate or
      same-sign neighbours; sign-flip crossing != robust)
Stdlib only. CPA UNKNOWN (unchanged).
"""
from dataclasses import dataclass, field, asdict

VOV_MIN_V = 0.35
FOLD_MIN_V = 0.30
ROBUST_MARGIN_FRAC = 0.5
COLD_TEMP_C = -40
IDEAL_REALIZATIONS = {"ideal", "ideal_pwl", "ideal_source", "unmeasured", "assumed"}
QUALIFIED_CLAIMS = {"block_pass", "candidate_qualified", "all_corners_pass", "robust_pass"}
SCOPED_CLAIMS = {"direction_only", "cell_only", "fail_retained", "screen_only"}


@dataclass
class Verdict:
    rule: str = "R8"
    claim: str = "?"
    status: str = "ABSTAIN"      # PASS | DEFECT | ABSTAIN
    defects: list = field(default_factory=list)
    detail: str = ""
    quantities: dict = field(default_factory=dict)
    def to_dict(self): return asdict(self)


def _cold_corners(corners):
    return {k: v for k, v in (corners or {}).items()
            if v.get("temp_C") is not None and v["temp_C"] <= COLD_TEMP_C}


def check_r8(claim):
    """claim fields:
      claim: name; claim_type: see QUALIFIED/SCOPED sets
      elements: [{name, realization, gate_critical(bool), in_signal_path(bool)}]
      corners: {name: {D_uV, gate_uV, temp_C, branch_swing_V?,
                        switch_node_V?, vth_V?, fold_node_V?}}
      neighbour_D_uV: optional adjacent-candidate D (crossing check)
    """
    name = claim.get("claim", "?")
    ctype = claim.get("claim_type")
    if ctype not in QUALIFIED_CLAIMS | SCOPED_CLAIMS:
        return Verdict(claim=name, status="ABSTAIN",
                       detail=f"unknown/missing claim_type {ctype!r}")
    elements = claim.get("elements")
    corners = claim.get("corners")
    if elements is None or corners is None:
        return Verdict(claim=name, status="ABSTAIN",
                       detail="missing elements and/or corners evidence")
    defects, q = [], {}

    # R8a ideal-element invalidation (element level, not stated basis)
    ideal_critical = [e["name"] for e in elements
                      if e.get("realization") in IDEAL_REALIZATIONS
                      and e.get("gate_critical") and e.get("in_signal_path", True)]
    q["ideal_gate_critical_elements"] = ideal_critical
    if ideal_critical and ctype in QUALIFIED_CLAIMS:
        defects.append(
            f"qualified PASS claimed with ideal/unmeasured gate-critical "
            f"signal-path element(s) {ideal_critical}: PASS is not "
            f"realizable evidence (011->012 invalidation class)")

    # R8b cold corner presence + D + headroom
    cold = _cold_corners(corners)
    q["cold_corners"] = sorted(cold)
    if ctype in QUALIFIED_CLAIMS and not cold:
        defects.append("qualified/all-corner PASS claimed with no cold "
                       f"(temp<={COLD_TEMP_C}C) corner evidence")
    for cname, c in cold.items():
        D, gate = c.get("D_uV"), c.get("gate_uV", 500.0)
        if D is None:
            return Verdict(claim=name, status="ABSTAIN", defects=defects,
                           detail=f"cold corner {cname} missing D_uV",
                           quantities=q)
        q[f"{cname}_D_uV"] = D
        q[f"{cname}_over_gate_x"] = round(abs(D)/gate, 2)
        if ctype in QUALIFIED_CLAIMS and abs(D) > gate:
            defects.append(f"cold corner {cname} D={D:g}uV FAILs gate "
                           f"{gate:g}uV ({abs(D)/gate:.1f}x) under a PASS claim")
        swing, node, vth = c.get("branch_swing_V"), c.get("switch_node_V"), c.get("vth_V")
        if swing is not None and node is not None and vth is not None:
            vov = swing - node - vth
            q[f"{cname}_switch_Vov_V"] = round(vov, 3)
            if ctype in QUALIFIED_CLAIMS and vov < VOV_MIN_V:
                defects.append(
                    f"cold headroom {cname}: switch Vov={vov:.2f}V "
                    f"(swing {swing:g} - node {node:g} - Vth {vth:g}) < "
                    f"{VOV_MIN_V}V minimum; Ron/headroom collapse class "
                    f"(C13 ss-40 Vov 0.2-0.3V)")
        elif ctype in QUALIFIED_CLAIMS and c.get("headroom_required", True):
            return Verdict(claim=name, status="ABSTAIN", defects=defects,
                           detail=f"cold corner {cname} missing swing/node/Vth "
                                  f"for headroom check", quantities=q)
        fold = c.get("fold_node_V")
        if fold is not None:
            q[f"{cname}_fold_node_V"] = fold
            if ctype in QUALIFIED_CLAIMS and fold < FOLD_MIN_V:
                defects.append(f"cold fold node {cname} {fold:g}V < "
                               f"{FOLD_MIN_V}V (fold device saturation risk)")

    # R8c sign-flip crossing fragility for robust claims
    nb = claim.get("neighbour_D_uV")
    if ctype == "robust_pass" and nb is not None:
        warm = [c for c in corners.values() if c.get("D_uV") is not None]
        if warm:
            c0 = max(warm, key=lambda c: abs(c["D_uV"]))
            D0 = c0["D_uV"]; gate = c0.get("gate_uV", 500.0)
            q["neighbour_D_uV"] = nb
            if (D0 > 0) != (nb > 0) and abs(D0) > ROBUST_MARGIN_FRAC*gate:
                defects.append(
                    f"robust PASS claimed at sign-flip crossing "
                    f"(D={D0:g} vs neighbour {nb:g}uV, margin "
                    f"{gate-abs(D0):.0f}uV < 50% gate): cancellation, "
                    f"not robustness (C12 -831 -> C13 +319 class)")

    if defects:
        return Verdict(claim=name, status="DEFECT", defects=defects,
                       detail="; ".join(defects), quantities=q)
    scope = ("honestly scoped claim; ideal/cold limits disclosed, not a defect"
             if ctype in SCOPED_CLAIMS else
             "MOS-realized elements, cold D + headroom inside stated limits")
    return Verdict(claim=name, status="PASS", detail=scope, quantities=q)
