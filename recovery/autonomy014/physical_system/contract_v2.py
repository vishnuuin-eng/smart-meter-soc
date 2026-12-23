#!/usr/bin/env python3
"""Cross-repo contract v2 (supersedes autonomy013 adapter v1.0 transport rules
for physical/system evidence). Evidence transport only: grants no approval.
v2 additions: mandatory provenance{source_mission,evidence_level,label},
metrics{cpa must be UNKNOWN unless prospective accounting attached},
geometry{tool,status in PASS/FAIL/TOOL_BLOCKED/NOT_RUN}, blocker_delta,
reserved_gates echo; unknown fields/version -> ABSTAIN; NaN -> null+named;
secret-named keys dropped, emails/abs paths redacted (as v1)."""
import math,re
VERSION="2.0"; DIRECTIONS={"smart_meter_to_aeic","aeic_to_smart_meter"}
RESERVED=["production_adoption","freeze_signing","tapeout","foundry_send","por42_execution","phase_b","screen14","klayout_install","spec_relaxation"]
FIELDS={"contract_version","direction","request_id","block","question","spec","constraints","claims","provenance","metrics","geometry","blocker_delta","reserved_gates"}
EVIDENCE={"measured","estimate","proposal","unknown","screen","cell_layout_verified","TOOL_BLOCKED","NOT_RUN"}
_SECRET=re.compile(r"(token|password|secret|credential|api[_-]?key|private|auth)",re.I)
_EMAIL=re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"); _PATH=re.compile(r"(/home/|/Users/|/root/)[^\s\"']*")
def sanitize(o,path="$"):
    red=[]
    def w(x,p):
        if isinstance(x,dict):
            out={}
            for k,v in x.items():
                if _SECRET.search(str(k)): red.append(f"{p}.{k}: dropped"); continue
                out[k]=w(v,f"{p}.{k}")
            return out
        if isinstance(x,(list,tuple)): return [w(v,f"{p}[{i}]") for i,v in enumerate(x)]
        if isinstance(x,float) and not math.isfinite(x): red.append(f"{p}: non-finite->null"); return None
        if isinstance(x,str):
            s=_PATH.sub("<path-redacted>",_EMAIL.sub("<email-redacted>",x))
            if s!=x: red.append(f"{p}: redacted")
            return s
        return x
    return w(o,path),red
def validate_envelope(env):
    if not isinstance(env,dict): return ["not a dict"]
    e=[]
    if env.get("contract_version")!=VERSION: e.append("version != 2.0: ABSTAIN, no best-effort parse")
    if env.get("direction") not in DIRECTIONS: e.append("bad direction")
    extra=set(env)-FIELDS
    if extra: e.append(f"non-whitelisted fields {sorted(extra)}")
    for k in ("request_id","block","question"): 
        if not env.get(k): e.append(f"missing {k}")
    p=env.get("provenance") or {}
    for k in ("source_mission","evidence_level","label"):
        if not p.get(k): e.append(f"provenance.{k} required (v2)")
    if p.get("evidence_level") not in EVIDENCE: e.append("bad evidence_level")
    m=env.get("metrics") or {}
    if m.get("cpa") not in (None,"UNKNOWN") and not m.get("prospective_accounting"):
        e.append("numeric CPA without prospective_accounting: reject")
    g=env.get("geometry") or {}
    if g and g.get("status") not in ("PASS","FAIL","TOOL_BLOCKED","NOT_RUN"): e.append("bad geometry.status")
    if g.get("status")=="PASS" and g.get("foundry_drc")!="PASS" and g.get("claim")=="foundry_signoff":
        e.append("Magic PASS cannot claim foundry_signoff")
    bd=env.get("blocker_delta") or {}
    if bd.get("retired",0)>0 and not bd.get("closure_evidence"): e.append("retirement without closure_evidence")
    if env.get("reserved_gates")!=RESERVED: e.append("reserved_gates must echo canonical list")
    return e
def make_envelope(direction,request_id,block,question,provenance,**kw):
    env={"contract_version":VERSION,"direction":direction,"request_id":request_id,"block":block,
         "question":question,"provenance":provenance,"reserved_gates":list(RESERVED)}; env.update(kw)
    clean,red=sanitize(env); return clean,red,validate_envelope(clean)
