#!/usr/bin/env python3
"""AUTONOMY-014 multi-fidelity tiers and claim ceilings.

Tier ladder (cheapest first).  A claim may never exceed the tier of
the evidence behind it -- an analytic screen cannot support a
'qualified' claim, one nominal ngspice run cannot support a corner/MC
claim, and no simulation tier supports a layout/DRC/LVS claim.

  T0 analytic      equations / constraint propagation      (013 L1)
  T1 lut_screen    gm/ID LUT lookup, sizing screen         (013 L1)
  T2 sim_nominal   ngspice, nominal corner, real deck      (013 L2)
  T3 sim_qualified ngspice corners + MC + noise, pre-registered n
  T4 physical      layout + DRC/LVS/PEX + post-layout sim  (013 L3)

Selection policy: cheapest tier that can answer the question; escalate
when the margin is inside the tier's stated uncertainty, or when the
question itself is about corners/mismatch/layout.  Escalation beyond
the available tooling ABSTAINS (names the missing tool) -- it never
substitutes a lower tier and relabels it.
"""
from dataclasses import dataclass

TIERS = ("T0_analytic", "T1_lut_screen", "T2_sim_nominal",
         "T3_sim_qualified", "T4_physical")
TIER_INDEX = {t: i for i, t in enumerate(TIERS)}

# question kind -> minimum tier that can answer it
QUESTION_MIN_TIER = {
    "feasibility": "T0_analytic",
    "sizing_screen": "T1_lut_screen",
    "nominal_performance": "T2_sim_nominal",
    "corner_performance": "T3_sim_qualified",
    "mismatch_yield": "T3_sim_qualified",
    "noise_qualified": "T3_sim_qualified",
    "layout_fit": "T4_physical",
    "drc_lvs": "T4_physical",
    "post_layout_performance": "T4_physical",
}

# relative uncertainty a tier is trusted to resolve (screening values,
# stated so escalation is a rule, not a vibe)
TIER_UNCERTAINTY_FRAC = {"T0_analytic": 0.50, "T1_lut_screen": 0.25,
                         "T2_sim_nominal": 0.10,
                         "T3_sim_qualified": 0.03, "T4_physical": 0.01}


@dataclass
class TierDecision:
    status: str            # OK | ABSTAIN
    tier: str = ""
    reason: str = ""
    missing: str = ""

    def to_dict(self):
        return {"status": self.status, "tier": self.tier,
                "reason": self.reason, "missing": self.missing}


def select_tier(question, margin_frac=None, available=TIERS):
    """Cheapest sufficient tier.  margin_frac = |margin|/budget: if it
    is inside the minimum tier's uncertainty, escalate one tier at a
    time until the uncertainty resolves it or tiers run out."""
    if question not in QUESTION_MIN_TIER:
        return TierDecision("ABSTAIN", missing=f"unknown question "
                            f"{question!r}; tier not guessed")
    idx = TIER_INDEX[QUESTION_MIN_TIER[question]]
    reason = f"{question} needs >= {TIERS[idx]}"
    if margin_frac is not None:
        while idx < len(TIERS) - 1 and \
                abs(margin_frac) < TIER_UNCERTAINTY_FRAC[TIERS[idx]]:
            idx += 1
            reason += (f"; margin {margin_frac:.3f} inside "
                       f"{TIERS[idx-1]} uncertainty "
                       f"{TIER_UNCERTAINTY_FRAC[TIERS[idx-1]]}, "
                       f"escalate to {TIERS[idx]}")
    tier = TIERS[idx]
    if tier not in available:
        return TierDecision(
            "ABSTAIN", tier=tier, reason=reason,
            missing=f"tier {tier} tooling/evidence not available; "
                    "lower tier must not be relabelled as this tier")
    return TierDecision("OK", tier=tier, reason=reason)


def check_claim(claim_tier, evidence_tiers):
    """Claim ceiling: PASS only if some evidence reaches claim_tier.
    Returns dict status PASS|DEFECT|ABSTAIN."""
    if claim_tier not in TIER_INDEX:
        return {"status": "ABSTAIN",
                "detail": f"unknown claim tier {claim_tier!r}"}
    known = [t for t in evidence_tiers if t in TIER_INDEX]
    if not known:
        return {"status": "ABSTAIN", "detail": "no tiered evidence"}
    best = max(known, key=lambda t: TIER_INDEX[t])
    if TIER_INDEX[best] < TIER_INDEX[claim_tier]:
        return {"status": "DEFECT",
                "detail": f"claim at {claim_tier} rests on {best} "
                          "evidence: claim exceeds fidelity ceiling"}
    return {"status": "PASS", "detail": f"evidence {best} >= claim "
                                        f"{claim_tier}"}
