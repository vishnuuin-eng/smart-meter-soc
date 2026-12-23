#!/usr/bin/env python3
"""MISSION012 prospective application of the 011 R1-R5 gate.

No mission012 plan/artifact existed at task start (checked tree), so:
 (a) REAL: --precommit-equivalent checks on available 011 artifacts;
 (b) PROSPECTIVE: presim checks on mission012 candidate plans built
     from the 011 next queue (chopper MC/MOS/poly-R; PGA reset/leakage/
     servo; AFE ledger), each in a clean form and a seeded-defect draft
     form (labelled synthetic -- a caught seeded defect is NOT a sim
     avoided and does not move CPA from UNKNOWN).
Plus R6 claim-discipline checks new in 012: ideal-element / estimate
claims must carry their limits; SNDR 'qualified' without PSS/PNoise or
tran-noise is a DEFECT; MC without seed/n is a DEFECT.
Imports the 011 gate read-only; writes nothing itself.
"""
import json, pathlib, sys
HERE = pathlib.Path(__file__).parent
REC = HERE.parents[2]                       # .../recovery
EL011 = REC / "smrecovery011" / "evidence_learning"
sys.path.insert(0, str(EL011))
import gate as gate011  # noqa: E402

def r6_claims(plan):
    out = []
    for c in plan.get("claims", []):
        lim = c.get("limits", [])
        if c.get("basis") in ("ideal_elements", "estimate") and not lim:
            out.append({"rule": "R6", "status": "DEFECT",
                        "detail": f"claim {c['text']!r} basis={c['basis']} "
                                  f"with no applicability limits"})
        elif c.get("text") == "SNDR_QUALIFIED" and \
                c.get("basis") not in ("pss_pnoise", "tran_noise", "measured"):
            out.append({"rule": "R6", "status": "DEFECT",
                        "detail": "SNDR_QUALIFIED claimed without "
                                  "PSS/PNoise/tran-noise basis"})
        else:
            out.append({"rule": "R6", "status": "PASS",
                        "detail": f"claim {c['text']!r} limits disclosed"})
    mc = plan.get("monte_carlo")
    if mc is not None:
        if not mc.get("seed") or (mc.get("n") or 0) < 30:
            out.append({"rule": "R6", "status": "DEFECT",
                        "detail": f"MC plan seed={mc.get('seed')} n={mc.get('n')}: "
                                  f"need recorded seed and n>=30"})
        else:
            out.append({"rule": "R6", "status": "PASS",
                        "detail": f"MC seed={mc['seed']} n={mc['n']}"})
    if not out:
        out.append({"rule": "R6", "status": "SKIP", "detail": "no claims/MC in plan"})
    return out

# --- mission012 candidate plans (011 next queue), clean + seeded draft
PLANS = {
 "chop_mc_clean": {
   "monte_carlo": {"seed": 12012, "n": 60},
   "claims": [{"text": "CHOP_MC_SCHEMATIC", "basis": "ideal_elements",
               "limits": ["MOS switches + poly-R corners included",
                          "no layout/PEX"]}]},
 "chop_mc_seeded_draft": {   # synthetic: production claim, ideal basis, MC w/o seed
   "monte_carlo": {"seed": None, "n": 10},
   "claims": [{"text": "CHOP_PRODUCTION_READY", "basis": "ideal_elements",
               "limits": []}]},
 "pga_servo_clean": {
   "pga_rf": {"rf_ohm": 1e13, "cf_F": 1e-12, "gain": 8,
              "f_lo_Hz": 40, "f_hi_Hz": 500},
   "claims": [{"text": "PGA_ND_ESTIMATE", "basis": "estimate",
               "limits": ["CHOPPED_NOISE_BLOCKED", "SNDR_NOT_QUALIFIED"]}]},
 "pga_servo_seeded_draft": {  # synthetic: 100G pseudo-Rf + SNDR qualified claim
   "pga_rf": {"rf_ohm": 1e11, "cf_F": 1e-12, "gain": 8,
              "f_lo_Hz": 40, "f_hi_Hz": 500},
   "claims": [{"text": "SNDR_QUALIFIED", "basis": "estimate",
               "limits": ["tt only"]}]},
 "afe_ledger_clean": {
   "area_ledger": {"rows_kum2": [100.0, 50.0], "routing_frac": 0.1,
                   "stated_total_kum2": 165.0, "keepout_kum2": 330.0,
                   "usable_kum2": 300.0, "fit_claimed": False}},
 "afe_ledger_seeded_draft": {  # synthetic: roll-up understated, fit claimed
   "area_ledger": {"rows_kum2": [200.0, 150.0], "routing_frac": 0.1,
                   "stated_total_kum2": 330.0, "keepout_kum2": 330.0,
                   "usable_kum2": 300.0, "fit_claimed": True}},
}

def run():
    findings = []
    # (a) real available artifacts, precommit dispatch
    for p in [EL011 / "BLOCKER_REGISTER.json"]:
        for f in gate011.precommit([str(p)]):
            findings.append({**f, "kind": "real_artifact",
                             "plan": p.name})
    # (b) prospective presim on candidate plans
    for name, plan in PLANS.items():
        kind = "seeded_draft_synthetic" if "seeded" in name else "candidate_clean"
        for f in gate011.presim(plan) + r6_claims(plan):
            if f["status"] == "SKIP":
                continue
            findings.append({**f, "kind": kind, "plan": name})
    seeded = [f for f in findings if f["kind"] == "seeded_draft_synthetic"]
    clean = [f for f in findings if f["kind"] != "seeded_draft_synthetic"]
    metrics = {
        "real_artifacts_checked": 1,
        "candidate_plans": len(PLANS),
        "seeded_defects_caught": f"{sum(f['status']=='DEFECT' for f in seeded)}/{len(seeded)} checks DEFECT (synthetic drafts)",
        "false_positives_on_clean": f"{sum(f['status']=='DEFECT' for f in clean)}/{len(clean)}",
        "late_same_class_defects": "UNKNOWN - mission012 sims not run yet",
        "sims_avoided": "UNKNOWN - no real batch was stopped; seeded drafts are not savings",
        "CPA": "UNKNOWN - no cost-per-accepted-outcome baseline; unchanged from 011",
    }
    return findings, metrics

if __name__ == "__main__":
    f, m = run()
    for x in f:
        print(x["plan"], x["rule"], x["status"], "-", x["detail"])
    print(json.dumps(m, indent=1))
