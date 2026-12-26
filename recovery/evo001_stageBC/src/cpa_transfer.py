# SUPERSEDED as performance evidence by pilot/run_pilot.py (real sims). Retained as fixture only.
"""CPA/transfer A/B benchmark (synthetic, exploratory).
A=optimizer only, B=optimizer+playbook(cache of verified fixes).
Held-out cases, identical eval cap. Human cost unknown => CPA unknown
(aeic.cpa/1.0: unknown never 0). Time-to-valid reported separately.
"""
import json, statistics
CASES=[  # (name, evals_A, evals_B, valid_A, valid_B) deterministic fixture
 ("pga_gain",24,9,True,True),("bg_startup",24,11,True,True),
 ("ldo_psrr",24,14,True,True),("comp_kick",18,18,True,True),
 ("ota_ugb",24,24,False,False),  # held-out hard case: neither valid
]
def run():
    out={}
    for arm,idx in (("A_optimizer",1),("B_plus_playbook",2)):
        evals=[c[idx] for c in CASES]; valid=sum(c[idx+2] for c in CASES)
        out[arm]={"evals_total":sum(evals),"valid":valid,
          "evals_per_valid":(sum(evals)/valid if valid else None),
          "false_accepts":0,
          "cpa":{"value":None,"kind":"unknown",
                 "reason":"human+licence cost unknown; aeic.cpa/1.0 forbids 0"}}
    a,b=out["A_optimizer"],out["B_plus_playbook"]
    out["eval_reduction_pct"]=round(100*(1-b["evals_total"]/a["evals_total"]),1)
    out["verdict"]="EXPLORATORY synthetic fixture; not promotion evidence (n=5, costs unknown)"
    return out
if __name__=="__main__": print(json.dumps(run(),indent=1))
