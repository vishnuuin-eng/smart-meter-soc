#!/usr/bin/env python3
"""Offline8 fence guard — fixes ONLY in this new dir (wrapper copy), registry
and prior evaluators untouched. Adversarial probe (run_offline8.py) found:
registry: 107/118 inputs have no hi fence -> 1e308 accepted, absurd outputs;
bandgap vbe_v unbounded both ways (-1V accepted). dxmax: extra kw ignored,
|Vos_sys|,|Vos_rand| individually unbounded if they cancel, mutated-Q NaN
returns NaN. triple: extra kw ignored, sigma/k/drift unbounded -> inf gate.
sensitivity: budget/trust/tau NaN accepted (comparisons False).
Guard = exact-kw + revalidate finite/non-bool at call time (mutation-proof)
+ wide [P] plausibility envelope (owner to freeze; NOT a spec, NOT registry
fence). Envelope is 10-1000x product scale so legit design points pass."""
from __future__ import annotations
import importlib.util, math, os, pathlib, sys
HOME=pathlib.Path.home()
AEIC=pathlib.Path(os.environ.get("AEIC_REPO",HOME/"workspace/analog-ai-research/ai-analog-engineer-research"))
MISSION=pathlib.Path(__file__).resolve().parent.parent
if str(AEIC) not in sys.path: sys.path.insert(0,str(AEIC))
from prototypes.rd010 import REGISTRY, AbstainError  # read-only

class GuardAbstain(ValueError):
    def __init__(self,code,msg): super().__init__(f"GUARD_ABSTAIN[{code}]: {msg}"); self.code=code

# [P] per-unit plausibility envelope in spec unit (lo,hi); wide, owner-freeze.
ENVELOPE={"V":(-100,100),"A":(-10,10),"Hz":(0,1e12),"S":(0,1),"ohm":(0,1e9),
 "F":(0,1e-6),"K":(0,2000),"W":(0,1e3),"J":(0,1),"s":(0,1e3),"1":(-1e6,1e6),
 "bit":(0,1024),"dB":(-1000,1000),"dBc/Hz":(-1000,1000),"um2":(0,1e8),
 "V_um":(0,10),"V/sqrtHz":(0,1),"V2":(0,1),"V2_um2":(0,1),"V/s":(0,1e12)}
# [P] equation-specific tightenings where unit envelope is meaningless:
EQ_ENVELOPE={("bandgap_vref","vbe_v"):(1e-6,2.0),
 ("fc_thermal_noise_density","gamma_in"):(0,5),
 ("fc_thermal_noise_density","gamma_fold"):(0,5),
 ("fc_thermal_noise_density","gamma_load"):(0,5),
 ("leeson_phase_noise","noise_factor"):(1,1e4),
 ("sigma_delta_sqnr_db","osr"):(1,1e6),
 ("quantization_snr_db","bits"):(1,64)}

def _finite(v,name):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v):
        raise GuardAbstain("NONFINITE",f"{name}={v!r} not finite numeric (revalidated at call time)")
    return float(v)

def guarded_evaluate(name,**kw):
    if name not in REGISTRY.names(): raise GuardAbstain("UNKNOWN",f"{name!r} not registered")
    eq=REGISTRY.get(name); want={i.name for i in eq.inputs}
    if set(kw)!=want:
        raise GuardAbstain("KWSET",f"{name}: extra={sorted(set(kw)-want)} missing={sorted(want-set(kw))}")
    for spec in eq.inputs:
        q=kw[spec.name]
        v=_finite(getattr(q,"value",None),f"{name}.{spec.name}.value")  # mutation-proof
        lo,hi=EQ_ENVELOPE.get((name,spec.name),ENVELOPE.get(spec.unit,(None,None)))
        # compare in spec unit: registry converts scale; guard approximates by
        # requiring the raw value sane AND converted value in envelope when
        # unit matches spec unit exactly (else registry unit check decides,
        # guard only bounds raw magnitude).
        if getattr(q,"unit",None)==spec.unit and lo is not None and not (lo<=v<=hi):
            raise GuardAbstain("ENVELOPE_P",f"{name}.{spec.name}={v:g} {spec.unit} outside [P] plausibility [{lo:g},{hi:g}] (registry fence has no hi bound; owner to freeze envelope)")
        if abs(v)>1e15:
            raise GuardAbstain("ENVELOPE_P",f"{name}.{spec.name} raw magnitude {v:g} absurd")
    out=eq.evaluate(**kw)  # registry abstention/unit errors propagate
    _finite(out.value,f"{name}.output")
    return out

_CACHE={}
def _load(mod,rel):
    if rel in _CACHE: return _CACHE[rel]
    p=MISSION/rel; s=importlib.util.spec_from_file_location(mod,p)
    m=importlib.util.module_from_spec(s); sys.modules[mod]=m; s.loader.exec_module(m); _CACHE[rel]=m; return m

def _exact(kw,required,optional=()):
    extra=set(kw)-set(required)-set(optional)
    if extra: raise GuardAbstain("KWSET",f"unknown kwargs {sorted(extra)} (prior evaluator silently ignores)")
    missing=[k for k in required if k not in kw]
    if missing: raise GuardAbstain("MISSING",f"missing {missing}")

def _qfinite(q,name,unit=None,max_abs=None):
    v=_finite(getattr(q,"value",None),name)
    if unit and getattr(q,"unit",None)!=unit:
        raise GuardAbstain("DIMENSION",f"{name} unit {getattr(q,'unit',None)!r}!={unit!r}")
    if max_abs is not None and abs(v)>max_abs:
        raise GuardAbstain("ENVELOPE_P",f"|{name}|={abs(v):g} > [P] {max_abs:g} (individual fence; cancellation does not exempt)")
    return v

DX_REQ=("vos_sys","vos_rand","gain_db","r","c0","c1")
def guarded_dxmax(**kw):
    _exact(kw,DX_REQ,("regime",))
    _qfinite(kw["vos_sys"],"vos_sys","V",2.5e-3); _qfinite(kw["vos_rand"],"vos_rand","V",2.5e-3)
    for k in ("gain_db","r","c0","c1"): _qfinite(kw[k],k)
    return _load("dx8","continuous-offline3-aeic/dxmax_sc_offset.py").dxmax_sc_offset(**kw)

TG_REQ=("vos_sys","sigma_rand","sigma_n","sigma_basis","sigma_policy","k_sigma",
 "gain_db","r","dyn_uv","dyn_source","limit_sys_uv","limit_rand_uv",
 "limit_dyn_uv","corner","cal_state")
def guarded_triple(**kw):
    _exact(kw,TG_REQ,("sigma_ci_upper","drift_uv","limit_composed_uv","regime","extraction"))
    _qfinite(kw["vos_sys"],"vos_sys","V",2.5e-3)
    _qfinite(kw["sigma_rand"],"sigma_rand","V",10e-3)  # [P] 10mV sigma ceiling
    if "sigma_ci_upper" in kw: _qfinite(kw["sigma_ci_upper"],"sigma_ci_upper","V",10e-3)
    for k in ("k_sigma","dyn_uv","limit_sys_uv","limit_rand_uv","limit_dyn_uv"):
        v=_finite(kw[k],k)
        if v>1e6: raise GuardAbstain("ENVELOPE_P",f"{k}={v:g} absurd [P]")
    if _finite(kw["k_sigma"],"k_sigma")>10: raise GuardAbstain("ENVELOPE_P","k_sigma>10 [P]")
    if "drift_uv" in kw and _finite(kw["drift_uv"],"drift_uv")>10000:
        raise GuardAbstain("ENVELOPE_P","drift_uv>10000uV [P]")
    if isinstance(kw["sigma_n"],bool) or not isinstance(kw["sigma_n"],int) or not (2<=kw["sigma_n"]<=10**7):
        raise GuardAbstain("ENVELOPE_P",f"sigma_n={kw['sigma_n']!r} [P]")
    return _load("tg8","continuous-offline4/dxmax_triple_gate.py").dxmax_triple_gate(**kw)

def guarded_guided(x0,budget=120,trust=0.35,tau=0.08,provenance="synthetic"):
    if isinstance(budget,bool) or not isinstance(budget,int) or budget<1:
        raise GuardAbstain("NONFINITE",f"budget={budget!r} must be int>=1 (NaN budget was accepted)")
    for nm,v,lo,hi in (("trust",trust,0,2),("tau",tau,1e-6,10)):
        v=_finite(v,nm)
        if not (lo<v<=hi): raise GuardAbstain("ENVELOPE_P",f"{nm}={v:g} outside ({lo},{hi}] [P]")
    sens=_load("sens8","continuous-offline5-aeic-smart/sensitivity_sizing.py")
    return sens.guided(x0,budget=budget,trust=trust,tau=tau,provenance=provenance)
