#!/usr/bin/env python3
"""C7 CPA telemetry: schema + validator + measured-count ledger (offline).
Headline CPA stays UNKNOWN (null) while any required category is unknown --
never zero-filled (aeic.cpa/1.0 rule, RD-007 contract). This module only
records/validates; it authorizes no live budget and runs no simulation.
"""
import json, pathlib
HERE = pathlib.Path(__file__).resolve().parent
REQUIRED = ["characterization","generation_evals","verification","human_time",
            "compute_wall","failure_cost","n_verified_valid"]
KINDS = {"measured","estimated","illustrative","unknown"}

def validate_event(ev):
    errs=[]
    for f in ("attempt_id","task","started","categories","outcome"):
        if f not in ev: errs.append(f"MISSING:{f}")
    for cat,q in ev.get("categories",{}).items():
        if q.get("kind") not in KINDS: errs.append(f"BAD_KIND:{cat}")
        if q.get("kind")=="unknown" and q.get("value") is not None: errs.append(f"UNKNOWN_WITH_VALUE:{cat}")
        if q.get("kind")=="unknown" and not q.get("unknown_reason"): errs.append(f"UNKNOWN_WITHOUT_REASON:{cat}")
        if q.get("kind")=="measured" and not q.get("provenance"): errs.append(f"MEASURED_WITHOUT_PROVENANCE:{cat}")
        if q.get("kind") in ("measured","estimated") and isinstance(q.get("value"),(int,float)) and q["value"]<0:
            errs.append(f"NEGATIVE:{cat}")
    return errs

def headline_cpa(ev):
    """None (unknown) unless every required category is measured/estimated
    with a value AND n_verified_valid>0. Denominator: verified-valid only."""
    cats=ev.get("categories",{})
    missing=[c for c in REQUIRED if cats.get(c,{}).get("kind") in (None,"unknown","illustrative")
             or cats.get(c,{}).get("value") is None]
    if missing: return {"cpa":None,"status":"unknown","blocking_categories":missing}
    if cats["n_verified_valid"]["value"]<=0:
        return {"cpa":None,"status":"undefined_zero_valid","blocking_categories":[]}
    total=sum(cats[c]["value"] for c in REQUIRED if c!="n_verified_valid")
    return {"cpa":total/cats["n_verified_valid"]["value"],"status":"statable","blocking_categories":[]}

def q(v,unit,prov): return {"value":v,"kind":"measured","unit":unit,"provenance":prov}
def u(unit,why): return {"value":None,"kind":"unknown","unit":unit,"unknown_reason":why}

# Measured iteration counts transcribed from existing reports/ledgers only.
LEDGER=[
 {"attempt_id":"CP008-C","task":"AEIC router generation Candidate C (5 ngspice-feedback iterations)",
  "started":"2026-12-20","outcome":"conditional_candidate_ff_settling_FAIL_not_adopted",
  "categories":{
   "characterization":q(40986,"lut_op_points_95s_wall","cp008-integration/CP008_PILOT_REPORT.md Part2"),
   "generation_evals":q(8277,"evaluator_calls (154066 LUT predict, 174395 equation evals)","CP008_PILOT_REPORT.md Part3"),
   "verification":q(3,"candidates A/B/C identical-condition ngspice matrix","CP008_PILOT_REPORT.md Part4"),
   "human_time":u("hours","unrecorded"),
   "compute_wall":q(668,"s generation wall (+95s LUT char)","CP008_PILOT_REPORT.md Part3"),
   "failure_cost":u("cost","C1-C4 failed iterations counted in evals; no cost rate"),
   "n_verified_valid":q(0,"designs (C conditional, ff settling FAIL; adoption owner-gated)","CP008 verdict")}},
 {"attempt_id":"DAY1-F5","task":"Candidate C FF settling bounded iteration -> F5 experimental",
  "started":"2026-12-21","outcome":"preferred_research_candidate_production_HOLD",
  "categories":{
   "characterization":q(0,"new points (reused CP008 LUT/equations)","mission/DAILY_REPORT_2026-12-21.md"),
   "generation_evals":q(165,"solver evaluations of 200 authorized (12 ablation+60 router-abstain+5 model+40 shortlist+24 stress+24 rnb sweep); 35 retired unused","candidate-c-settling/metrics.json eval_ledger"),
   "verification":q(322,"decks on disk incl diagnostics+independent verify matrix+MC (not in 165)","candidate-c-settling/decks count 2026-12-21"),
   "human_time":u("hours","unrecorded"),
   "compute_wall":q(35,"min approx (metrics.json wall_min_approx; router abstain 10.0s of it)","candidate-c-settling/metrics.json+router_results.json"),
   "failure_cost":u("cost","router abstained 60/60 evals; no cost rate"),
   "n_verified_valid":q(0,"designs (F5 research-only, adoption HOLD)","Day1 verdict")}},
 {"attempt_id":"DAY2-SHARED-BIAS","task":"F5 shared-bias six-OTA qualification + AEIC model-defect corrections",
  "started":"2026-12-21","outcome":"conditional_pass_research_adoption_HOLD",
  "categories":{
   "characterization":q(0,"new points","mission/DAILY_REPORT_2026-12-21-DAY2.md"),
   "generation_evals":q(0,"solver evals (qualification, not generation)","day2-shared-bias/REPORT.md"),
   "verification":q(238,"cell decks + 800 MC trials + afe3 OP/comp/tran per report (300 decks on disk incl extras; counts not reconciled here)","day2-shared-bias/REPORT.md"),
   "human_time":u("hours","unrecorded"),
   "compute_wall":u("s","not totalled in report (afe3 tran ~232s/variant recorded)"),
   "failure_cost":u("cost","Rnb-20% stress FAIL retained; no cost rate"),
   "n_verified_valid":q(0,"designs (adoption HOLD)","Day2 verdict")}},
]
if __name__=="__main__":
    out={"schema":"aeic-gf180-mission/c7-cpa-telemetry/1.0","headline_cpa":"unknown",
         "attempts":[{**ev,"validation_errors":validate_event(ev),"headline":headline_cpa(ev)} for ev in LEDGER]}
    (HERE/"cpa_ledger.json").write_text(json.dumps(out,indent=1)+"\n")
    for a in out["attempts"]: print(a["attempt_id"],a["validation_errors"],a["headline"])
    # self-test: unknown never zero; complete synthetic event is statable
    assert headline_cpa(LEDGER[0])["cpa"] is None
    syn={"attempt_id":"syn","task":"t","started":"x","outcome":"ok","categories":{
        c:q(10,"cost","synthetic") for c in REQUIRED}}
    syn["categories"]["n_verified_valid"]=q(2,"designs","synthetic")
    assert headline_cpa(syn)["cpa"]==30.0 and not validate_event(syn)
    print("self-test PASS; headline CPA unknown (human_time/failure_cost/n_valid=0)")
