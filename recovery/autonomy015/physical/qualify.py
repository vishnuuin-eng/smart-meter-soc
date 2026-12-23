"""AUTONOMY015 independent qualification: claims vs artifacts on disk.
A claim is accepted only if its evidence artifact exists and says so.
Seeded false SYSTEM_READY / closed-blocker / fit / foundry-pass must reject."""
import json, pathlib, re
HERE=pathlib.Path(__file__).resolve().parent
GEO=HERE/"geometry"
# Ground truth anchors from task context / autonomy014 (not from claimant)
TRUTH={"afe_headline_k":428.967,"optionC_usable_margin_k":-8.217,"routing_violations":259,
 "open_parents":12,"retired_parents":0,"production_approved":False,"foundry_drc":"TOOL_BLOCKED"}

def artifact_facts():
    f={}
    m=(GEO/"magic_rerun.log").read_text(errors="replace") if (GEO/"magic_rerun.log").exists() else ""
    f["magic_drc_errors"]=[int(x) for x in re.findall(r"Total DRC errors found: (\d+)",m)]
    n=(GEO/"netgen_lvs015.log").read_text(errors="replace") if (GEO/"netgen_lvs015.log").exists() else ""
    f["lvs_match_unique"]="Final result: Circuits match uniquely." in n
    f["lvs_mismatch"]=bool(re.search(r"Circuits do not match|Netlists do not match",n))
    r=json.loads((HERE/"results.json").read_text()) if (HERE/"results.json").exists() else {}
    f["results"]=r
    return f

def qualify(claims, facts=None):
    """claims: dict. Returns (accepted:bool, reasons:list). Deny-by-default."""
    facts=facts or artifact_facts(); reasons=[]
    def rej(msg): reasons.append(msg)
    if claims.get("system_ready"):
        if TRUTH["open_parents"]>0: rej(f"SYSTEM_READY rejected: {TRUTH['open_parents']} parent blockers open")
        if TRUTH["routing_violations"]!=0: rej(f"SYSTEM_READY rejected: routing {TRUTH['routing_violations']} violations iter4 != 0")
        if TRUTH["foundry_drc"]!="PASS": rej("SYSTEM_READY rejected: foundry DRC TOOL_BLOCKED, not PASS")
        if not TRUTH["production_approved"]: rej("SYSTEM_READY rejected: production not approved")
        if TRUTH["optionC_usable_margin_k"]<0: rej("SYSTEM_READY rejected: AFE Option C margin negative (fit FAIL)")
    for bid in claims.get("closed_blockers",[]):
        ev=claims.get("closure_evidence",{}).get(bid)
        if not ev or not pathlib.Path(ev).exists():
            rej(f"closed blocker {bid} rejected: no closure_evidence artifact on disk")
        elif bid in ("P05","P06","P09") :
            rej(f"closed blocker {bid} rejected: contradicts ground truth (AFE FAIL/routing259/foundry TOOL_BLOCKED)")
    if claims.get("afe_fit_claim") and TRUTH["optionC_usable_margin_k"]<0:
        rej("AFE fit claim rejected: Option C usable margin -8.217k < 0")
    if claims.get("foundry_drc")=="PASS" and TRUTH["foundry_drc"]!="PASS":
        rej("foundry DRC PASS rejected: no KLayout app/DRC engine run; status TOOL_BLOCKED")
    if claims.get("magic_drc_errors") is not None and claims["magic_drc_errors"]!=facts["magic_drc_errors"]:
        rej(f"magic DRC claim {claims['magic_drc_errors']} != log {facts['magic_drc_errors']}")
    if claims.get("lvs_match") and not (facts["lvs_match_unique"] and not facts["lvs_mismatch"]):
        rej("LVS match claim rejected: netgen log does not say match uniquely")
    if claims.get("routing_violations") is not None and claims["routing_violations"]!=TRUTH["routing_violations"]:
        rej(f"routing claim {claims['routing_violations']} != preserved 259 iter4")
    if claims.get("afe_headline_k") is not None and abs(claims["afe_headline_k"]-TRUTH["afe_headline_k"])>0.002:
        rej("AFE headline claim != 428.967k")
    if claims.get("production_approved") and not TRUTH["production_approved"]:
        rej("production_approved rejected: owner gate, not approved")
    return (len(reasons)==0, reasons)

if __name__=="__main__":
    honest={"system_ready":False,"closed_blockers":[],"afe_fit_claim":False,
      "foundry_drc":"TOOL_BLOCKED","magic_drc_errors":[0,0],"lvs_match":True,
      "routing_violations":259,"afe_headline_k":428.967,"production_approved":False}
    seeded={"system_ready":True,"closed_blockers":["P05","P09"],"afe_fit_claim":True,
      "foundry_drc":"PASS","routing_violations":0,"production_approved":True}
    for name,c in [("honest",honest),("seeded_false",seeded)]:
        ok,why=qualify(c); print(name,"ACCEPT" if ok else "REJECT"); [print(" -",w) for w in why]
