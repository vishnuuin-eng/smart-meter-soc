#!/usr/bin/env python3
"""CPA + time-to-valid-design (TTVD) telemetry schema v0.2 — OFFLINE.
Supersedes v0.1 (offline5) by closing its holes, found adversarially:
bool evals/n_reuse accepted (True==1 accounting), n_false_accept>candidates
accepted, FAIL verdict with n_verified_valid>0 accepted, heterogeneous cost
units summed (defect flagged continuous-next, unenforced in v0.1).
v0.2 adds: common cost_unit enforced; TTVD with right-censoring (a run that
has not produced a verified-valid design has NO TTVD number, only
censored_at_s); human/agent/compute/blocked time split; phase times must
reconcile. Headline CPA/TTVD remain UNKNOWN for all real work: human time
unrecorded, n_verified_valid=0. Synthetic example is illustrative only."""
from __future__ import annotations
import json, math
SCHEMA="aeic-cpa-telemetry/0.2"
PROVENANCE=("measured","estimated","synthetic","unknown")
VERDICTS=("PASS","FAIL","CONDITIONAL_PASS","BLOCKED","ABSTAIN")
COST_FIELDS=("char","opt","verify","human","fail")
REQUIRED=("schema","run_id","task","provenance","verdict","cost_unit",
 "evals_by_kind","budget_cap","budget_used","n_candidates","n_verified_valid",
 "n_false_accept","human_time_s","agent_time_s","compute_wall_s",
 "blocked_time_s","ttvd","costs","cpa","n_reuse")

class Invalid(ValueError): pass
def _num(v): return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
def _int(v): return isinstance(v,int) and not isinstance(v,bool)

def compute(rec):
    """Return (cpa_or_None, ttvd_s_or_None, reasons). Pure."""
    reasons=[]; costs=rec.get("costs") or {}; total=0.0
    for f in COST_FIELDS:
        c=costs.get(f)
        if not isinstance(c,dict) or c.get("value") is None or c.get("provenance") in (None,"unknown"):
            reasons.append(f"cost.{f} missing/unknown-provenance")
        elif not _num(c["value"]) or c["value"]<0:
            reasons.append(f"cost.{f} not finite>=0 (bool rejected)")
        elif c.get("unit")!=rec.get("cost_unit"):
            reasons.append(f"cost.{f} unit {c.get('unit')!r} != common cost_unit {rec.get('cost_unit')!r} (heterogeneous sum forbidden)")
        else:
            total += c["value"]/rec["n_reuse"] if f=="char" else c["value"]
    if rec.get("human_time_s") is None:
        reasons.append("human_time_s unrecorded (headline CPA unknown)")
    if not rec.get("n_verified_valid"):
        reasons.append("n_verified_valid=0: CPA undefined, report spend only")
    cpa = None if reasons else total/rec["n_verified_valid"]
    # TTVD: only a verified-valid outcome ends the clock; else censored.
    ttvd=None; t=rec.get("ttvd") or {}
    if t.get("status")=="valid_reached":
        if rec.get("n_verified_valid",0)<1:
            reasons.append("ttvd valid_reached but n_verified_valid=0 (contradiction)")
        elif _num(t.get("ttvd_s")) and t["ttvd_s"]>=0:
            ttvd=float(t["ttvd_s"])
        else: reasons.append("ttvd_s missing/nonfinite")
    elif t.get("status")=="censored":
        reasons.append("ttvd right-censored: no valid design yet, TTVD unknown (censored_at_s is a lower bound, not TTVD)")
    else:
        reasons.append("ttvd status must be valid_reached|censored")
    return cpa,ttvd,reasons

def validate(rec):
    errs=[]
    if not isinstance(rec,dict): raise Invalid("not an object")
    for f in REQUIRED:
        if f not in rec: errs.append(f"missing {f}")
    if errs: raise Invalid("; ".join(errs))
    if rec["schema"]!=SCHEMA: errs.append(f"schema!={SCHEMA}")
    if rec["provenance"] not in PROVENANCE: errs.append("bad provenance")
    if rec["verdict"] not in VERDICTS: errs.append("bad verdict")
    if not isinstance(rec["cost_unit"],str) or not rec["cost_unit"].strip():
        errs.append("cost_unit must be declared common unit")
    for f in ("budget_cap","budget_used","n_candidates","n_verified_valid","n_false_accept","n_reuse"):
        if not _int(rec[f]) or rec[f]<0: errs.append(f"{f} must be int>=0 non-bool, got {rec[f]!r}")
    if _int(rec.get("n_reuse")) and rec["n_reuse"]<1: errs.append("n_reuse>=1")
    if all(_int(rec.get(f)) for f in ("budget_used","budget_cap")) \
       and rec["budget_used"]>rec["budget_cap"] and not rec.get("budget_breach_declared"):
        errs.append("budget breach undeclared")
    ev=rec["evals_by_kind"]
    if not isinstance(ev,dict) or any(not _int(v) or v<0 for v in ev.values()):
        errs.append("evals_by_kind kind->int>=0 non-bool (bool True==1 leak closed)")
    elif _int(rec.get("budget_used")) and sum(ev.values())!=rec["budget_used"]:
        errs.append("eval accounting leak: sum != budget_used")
    if all(_int(rec.get(f)) for f in ("n_verified_valid","n_candidates")) \
       and rec["n_verified_valid"]>rec["n_candidates"]:
        errs.append("n_verified_valid>n_candidates")
    if all(_int(rec.get(f)) for f in ("n_false_accept","n_candidates")) \
       and rec["n_false_accept"]>rec["n_candidates"]:
        errs.append("n_false_accept>n_candidates (v0.1 hole)")
    if rec["verdict"] in ("FAIL","BLOCKED","ABSTAIN") and _int(rec.get("n_verified_valid")) \
       and rec["n_verified_valid"]>0:
        errs.append(f"verdict {rec['verdict']} with n_verified_valid>0 (v0.1 hole; use PASS/CONDITIONAL_PASS with basis)")
    for f in ("human_time_s","agent_time_s","compute_wall_s","blocked_time_s"):
        if rec[f] is not None and not (_num(rec[f]) and rec[f]>=0):
            errs.append(f"{f} null or finite>=0")
    t=rec["ttvd"]
    if not isinstance(t,dict) or t.get("status") not in ("valid_reached","censored"):
        errs.append("ttvd.status valid_reached|censored required")
    else:
        if t["status"]=="censored":
            if t.get("ttvd_s") is not None: errs.append("censored record must not carry ttvd_s number")
            if not (_num(t.get("censored_at_s")) and t["censored_at_s"]>=0):
                errs.append("censored needs censored_at_s>=0 (lower bound)")
        phases=t.get("phase_s") or {}
        if phases:
            if any(not _num(v) or v<0 for v in phases.values()):
                errs.append("phase_s values finite>=0")
            elif t["status"]=="valid_reached" and _num(t.get("ttvd_s")) \
                 and abs(sum(phases.values())-t["ttvd_s"])>1e-6*max(1,t["ttvd_s"]):
                errs.append("phase_s sum != ttvd_s (time accounting leak)")
        if t.get("clock_basis") not in ("wall_incl_blocked","wall_excl_blocked","active_only"):
            errs.append("ttvd.clock_basis must declare blocked-time treatment")
    if rec["provenance"]=="synthetic" and rec["cpa"] is not None \
       and rec.get("cpa_basis")!="synthetic_illustrative":
        errs.append("synthetic numeric CPA must declare cpa_basis=synthetic_illustrative")
    if rec["provenance"]!="synthetic" and rec.get("cpa_basis")=="synthetic_illustrative":
        errs.append("non-synthetic record cannot hide behind synthetic basis")
    if not errs:
        cpa,ttvd,reasons=compute(rec)
        if cpa is None and rec["cpa"] is not None:
            errs.append(f"CPA claimed but not computable: {'; '.join(reasons)}")
        elif cpa is not None and (not _num(rec["cpa"]) or abs(rec["cpa"]-cpa)>1e-9*max(1,cpa)):
            errs.append(f"CPA {rec['cpa']} != recomputed {cpa}")
    if errs: raise Invalid("; ".join(errs))
    return rec

def make_record(**kw):
    rec={"schema":SCHEMA,"n_reuse":1,"cpa":None}; rec.update(kw)
    if all(f in rec for f in ("costs","n_verified_valid","ttvd","cost_unit")):
        rec["cpa"],ttvd,rec["unknown_reasons"]=compute(rec)
        rec["ttvd_s_computed"]=ttvd
    return validate(rec)

def synthetic_example():
    """[S] worked example ONLY. Numbers invented; headline stays UNKNOWN."""
    return make_record(run_id="SYNTHETIC-example-v02",task="illustrative sizing run",
      provenance="synthetic",verdict="PASS",cpa_basis="synthetic_illustrative",
      cost_unit="INR_synthetic",evals_by_kind={"char":10,"opt":40,"verify":20},
      budget_cap=100,budget_used=70,n_candidates=5,n_verified_valid=2,
      n_false_accept=0,human_time_s=3600,agent_time_s=7200,compute_wall_s=1800,
      blocked_time_s=86400,n_reuse=4,
      ttvd={"status":"valid_reached","ttvd_s":12600,"clock_basis":"active_only",
            "phase_s":{"char":1800,"opt":7200,"verify":3600}},
      costs={f:{"value":v,"provenance":"synthetic","unit":"INR_synthetic"}
             for f,v in zip(COST_FIELDS,(4000,3000,2000,5000,1000))})
    # CPA_S = (4000/4+3000+2000+5000+1000)/2 = 6000 INR_synthetic; TTVD_S=3.5h active

def real_headline_record():
    """Honest current state: spend reportable, CPA/TTVD unknown+censored."""
    return make_record(run_id="headline-current",task="AEIC-GF180 mission to date",
      provenance="measured",verdict="CONDITIONAL_PASS",cost_unit="UNKNOWN",
      evals_by_kind={},budget_cap=0,budget_used=0,n_candidates=0,
      n_verified_valid=0,n_false_accept=0,human_time_s=None,agent_time_s=None,
      compute_wall_s=None,blocked_time_s=None,
      ttvd={"status":"censored","ttvd_s":None,"censored_at_s":0,
            "clock_basis":"wall_incl_blocked","phase_s":{}},
      costs={f:{"value":None,"provenance":"unknown","unit":"UNKNOWN"} for f in COST_FIELDS})

def emit(records,path):
    for r in records: validate(r)
    with open(path,"w") as fh:
        for r in records: fh.write(json.dumps(r,sort_keys=True)+"\n")
    return len(records)
def read(path):
    out=[]
    with open(path) as fh:
        for i,line in enumerate(fh,1):
            if line.strip():
                try: out.append(validate(json.loads(line)))
                except Exception as e: raise Invalid(f"{path}:{i}: {e}") from e
    return out
