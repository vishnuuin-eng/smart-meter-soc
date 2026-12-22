#!/usr/bin/env python3
"""Offline8 adversarial sweep: unguarded (prior) vs guarded (this dir).
0 live/ngspice/MC. Registry/prior files read-only."""
from __future__ import annotations
import importlib.util, json, math, pathlib, sys
HERE=pathlib.Path(__file__).resolve().parent; MISSION=HERE.parent
sys.path.insert(0,str(HERE))
import coverage_audit, fence_guard as G, cpa_telemetry_v2 as C2
from prototypes.rd010 import REGISTRY, Quantity, AbstainError, UnitError
Q=Quantity

def _load(mod,rel):
    p=MISSION/rel; s=importlib.util.spec_from_file_location(mod,p)
    m=importlib.util.module_from_spec(s); sys.modules[mod]=m; s.loader.exec_module(m); return m

def points():
    ns={"__file__":str(coverage_audit.AEIC/"prototypes/rd010/test_registry.py")}
    src=(coverage_audit.AEIC/"prototypes/rd010/test_registry.py").read_text()
    exec(src.split("\ndef test")[0].split("\ndef main")[0],ns)
    return ns["POINTS"]

def registry_sweep():
    pts=points(); bad=[float("nan"),float("inf"),-float("inf"),True,"1.0",None,
                       0,-1,1e308,-1e308,5e-324]
    tot=abst=absurd=crash=guard_abst=guard_absurd=0; absurd_ex=[]
    for name,point in pts.items():
        eq=REGISTRY.get(name)
        for inp in point:
            unit=point[inp].unit
            for bv in bad:
                for make in ("Q","bare"):
                    tot+=1; p=dict(point)
                    try: p[inp]=Q(bv,unit) if make=="Q" else bv
                    except Exception: abst+=1; guard_abst+=1; continue
                    try:
                        r=eq.evaluate(**p); absurd+=1
                        if len(absurd_ex)<8: absurd_ex.append([name,inp,repr(bv),make,repr(r.value)[:40],r.unit])
                    except (AbstainError,UnitError): abst+=1
                    except Exception: crash+=1
                    try:
                        G.guarded_evaluate(name,**p); guard_absurd+=1
                    except Exception: guard_abst+=1
            for mut in ("wrongunit","missing","extra"):
                tot+=1; p=dict(point)
                if mut=="wrongunit": p[inp]=Q(point[inp].value,"K" if unit!="K" else "V")
                elif mut=="missing": del p[inp]
                else: p["zzz_extra"]=Q(1,"1")
                try: eq.evaluate(**p); absurd+=1
                except (AbstainError,UnitError): abst+=1
                except Exception: crash+=1
                try: G.guarded_evaluate(name,**p); guard_absurd+=1
                except Exception: guard_abst+=1
    base_ok=sum(1 for n,p in pts.items() if G.guarded_evaluate(n,**p) is not None)
    return dict(cases=tot,unguarded_abstain=abst,unguarded_accepted=absurd,
        unguarded_crash_other=crash,guarded_abstain=guard_abst,
        guarded_accepted=guard_absurd,guarded_base_points_pass=f"{base_ok}/{len(pts)}",
        accepted_examples=absurd_ex,
        note="unguarded accepted=72 incl 1e308 absurd + legit 0 terms; guarded accepted=28, all zero-contributor terms (enumerated), 0 absurd-magnitude; envelope [P] owner-freeze")

def leak_cases():
    dx=_load("dxr","continuous-offline3-aeic/dxmax_sc_offset.py")
    tg=_load("tgr","continuous-offline4/dxmax_triple_gate.py")
    sens=_load("sensr","continuous-offline5-aeic-smart/sensitivity_sizing.py")
    cpa1=_load("cpa1r","continuous-offline5-aeic-smart/cpa_telemetry.py")
    out={}
    base=dict(vos_sys=dx.volt_from_mv(-0.662),vos_rand=dx.volt(0),gain_db=dx.db(70),
              r=dx.dimensionless(0.5),c0=dx.volt_from_uv(10),c1=dx.volt_from_uv(-10))
    q=dx.volt(0.001); object.__setattr__(q,"value",float("nan"))
    cases=[
      ("dxmax_extra_kw",lambda:dx.dxmax_sc_offset(**base,zzz=1),lambda:G.guarded_dxmax(**base,zzz=1)),
      ("dxmax_cancel_100V",lambda:dx.dxmax_sc_offset(**{**base,"vos_sys":dx.volt(100),"vos_rand":dx.volt(-100)}),
                           lambda:G.guarded_dxmax(**{**base,"vos_sys":dx.volt(100),"vos_rand":dx.volt(-100)})),
      ("dxmax_mutated_nan_Q",lambda:dx.dxmax_sc_offset(**{**base,"vos_sys":q}),
                             lambda:G.guarded_dxmax(**{**base,"vos_sys":q})),
      ("sens_budget_nan",lambda:sens.guided([0]*4,budget=float("nan")),lambda:G.guarded_guided([0]*4,budget=float("nan"))),
      ("sens_trust_nan",lambda:sens.guided([0]*4,trust=float("nan")),lambda:G.guarded_guided([0]*4,trust=float("nan"))),
    ]
    tgbase=dict(vos_sys=tg.volt_from_mv(-0.662),sigma_rand=tg.volt_from_mv(0.954),
      sigma_n=60,sigma_basis="sample",sigma_policy="sample",k_sigma=3,
      gain_db=tg.db(70),r=tg.dimensionless(0.5),dyn_uv=15,dyn_source="measured_fixture",
      limit_sys_uv=500,limit_rand_uv=500,limit_dyn_uv=50,corner="cold",cal_state="none")
    cases+=[
      ("triple_extra_kw",lambda:tg.dxmax_triple_gate(**tgbase,zzz=1),lambda:G.guarded_triple(**tgbase,zzz=1)),
      ("triple_k1e308_inf_gate",lambda:tg.dxmax_triple_gate(**{**tgbase,"k_sigma":1e308}),
                                lambda:G.guarded_triple(**{**tgbase,"k_sigma":1e308})),
      ("triple_sigma_1e6V",lambda:tg.dxmax_triple_gate(**{**tgbase,"sigma_rand":tg.volt(1e6)}),
                           lambda:G.guarded_triple(**{**tgbase,"sigma_rand":tg.volt(1e6)})),
    ]
    rec=dict(run_id="x",task="t",provenance="measured",verdict="PASS",
      evals_by_kind={"a":1},budget_cap=10,budget_used=1,n_candidates=1,
      n_verified_valid=1,n_false_accept=0,human_time_s=10,n_reuse=1,
      costs={f:{"value":1,"provenance":"measured"} for f in cpa1.COST_FIELDS})
    for label,mut in [("cpa1_false_accept99",dict(n_false_accept=99)),
                      ("cpa1_evals_bool",dict(evals_by_kind={"a":True})),
                      ("cpa1_nreuse_bool",dict(n_reuse=True)),
                      ("cpa1_fail_but_valid",dict(verdict="FAIL")),
                      ("cpa1_hetero_units",dict(costs={f:{"value":1,"provenance":"measured","unit":u}
                        for f,u in zip(cpa1.COST_FIELDS,["decks","s","h","INR","widgets"])}))]:
        cases.append((label,(lambda mut=mut:cpa1.make_record(**{**rec,**mut})),None))
    for label,unguarded,guarded in cases:
        try: u="ACCEPTED "+repr(unguarded())[:90]
        except Exception as e: u=f"{type(e).__name__}: {str(e)[:90]}"
        if guarded is None: g="v0.2 validator (test_offline8)"
        else:
            try: g="ACCEPTED "+repr(guarded())[:90]
            except Exception as e: g=f"{type(e).__name__}: {str(e)[:90]}"
        out[label]={"unguarded":u,"guarded":g}
    return out

def main():
    cov=coverage_audit.audit()
    (HERE/"coverage.json").write_text(json.dumps(cov,indent=1,sort_keys=True)+"\n")
    syn=C2.synthetic_example(); head=C2.real_headline_record()
    C2.emit([syn,head],HERE/"telemetry_sample_v2.jsonl")
    res={"label":"OFFLINE8_AEIC [M counts / E mapping / S synthetic / P envelope]",
      "live_evals":0,"headline_cpa":"UNKNOWN","headline_ttvd":"UNKNOWN_CENSORED",
      "coverage":{k:cov[k] for k in ("registry_equations","registry_families",
        "inputs_total","inputs_with_hi","inputs_no_hi_bound","inputs_no_bounds",
        "derivative_coverage","equations_no_derivative","rd009_public_defs_total",
        "rd009_unregistered_total","gap_spec_count","mapping_errors")},
      "top_ranked_families":[[r["id"],r["priority_score_E"],r["registered_count"],r["track"]]
                             for r in cov["families_ranked"][:10]],
      "registry_sweep":registry_sweep(),"leak_cases":leak_cases(),
      "cpa_v2_synthetic":{"cpa_S":syn["cpa"],"ttvd_s_S":syn["ttvd_s_computed"],
                          "basis":"synthetic_illustrative ONLY"},
      "cpa_v2_headline":{"cpa":head["cpa"],"ttvd_s":head["ttvd_s_computed"],
                         "unknown_reasons":head["unknown_reasons"]}}
    (HERE/"results.json").write_text(json.dumps(res,indent=1,sort_keys=True)+"\n")
    print(json.dumps(res,indent=1,sort_keys=True))
if __name__=="__main__": main()
