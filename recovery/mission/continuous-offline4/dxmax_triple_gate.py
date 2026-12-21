#!/usr/bin/env python3
"""UNREGISTERED dxmax triple-gate extension spec, in code (offline).

Extends continuous-offline3-aeic/dxmax_sc_offset.py semantics with the
three separately-gated quantities of continuous-mc-contract/
AEIC_SMART_NEXT.md section 1: (a) systematic offset term, (b) random
offset term (k*sigma, basis + n + CI policy pre-stated), (c) dynamic
offset-removed residual. The composed dxmax is a DERIVED quantity:
it can never mask an individual gate FAIL, and if the caller gates
it, it is an additional gate, not a substitute.

Synthetic/offline only. No registry mutation, no registration claim,
no live simulation. Fences abstain with typed reasons, never return
a number instead.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

LABEL = "UNREGISTERED"
R_VALIDATED, R_TOL = 0.5, 0.01
GAIN_DB_FENCE = (60.0, 80.0)
VOS_SYS_MAX_V = 2.5e-3
C_MAX_V = 50e-6
SIGMA_POLICIES = ("sample", "ci_upper")  # pre-stated; no default
DYN_SOURCES = ("measured_fixture", "synthetic")  # "unknown" abstains


class Abstain(ValueError):
    def __init__(self, code, msg):
        super().__init__(f"ABSTAIN[{code}]: {msg}")
        self.code = code


@dataclass(frozen=True)
class Q:
    value: float
    unit: str = "1"

    def __post_init__(self):
        if isinstance(self.value, bool) \
                or not isinstance(self.value, (int, float)) \
                or not math.isfinite(self.value):
            raise Abstain("NONFINITE", f"not finite numeric: {self.value!r}")
        object.__setattr__(self, "value", float(self.value))


def volt(v): return Q(v, "V")
def volt_from_mv(mv): return Q(mv * 1e-3, "V")
def volt_from_uv(uv): return Q(uv * 1e-6, "V")
def db(v): return Q(v, "dB")
def dimensionless(v): return Q(v, "1")


def _arg(kw, name, unit):
    if name not in kw or kw[name] is None:
        raise Abstain("MISSING", f"{name} not supplied - no default, abstain")
    q = kw[name]
    if not isinstance(q, Q) or q.unit != unit:
        raise Abstain("DIMENSION",
                      f"{name} must be Q[{unit}], got {q!r} "
                      f"(bare/mV-as-volts values abstain)")
    return q


def _plain(kw, name):
    if name not in kw or kw[name] is None:
        raise Abstain("MISSING", f"{name} not supplied - no default, abstain")
    v = kw[name]
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v):
        raise Abstain("NONFINITE", f"{name}={v!r}")
    return float(v)


@dataclass(frozen=True)
class TripleGateResult:
    gates: dict            # name -> {value_uv, limit_uv, verdict}
    overall: str           # PASS only if every gated row passes
    composed_dxmax_uv: float   # derived, labelled
    composed_gated: bool
    k_uv_per_mv: float
    label: str = LABEL
    evidence: str = "SYNTHETIC_OR_CALLER_SUPPLIED_INPUTS_ONLY"
    warnings: tuple = (
        "UNREGISTERED; r/gain dependences unidentified candidate forms [E]",
        "composed value is derived and never overrides a gate FAIL",
    )
    extra: dict = field(default_factory=dict)


def dxmax_triple_gate(**kw) -> TripleGateResult:
    """Required (no defaults for any gate input):
      vos_sys Q[V], sigma_rand Q[V], sigma_n int>=2,
      sigma_basis 'sample'|'population', sigma_policy in SIGMA_POLICIES,
      sigma_ci_upper Q[V] iff policy='ci_upper',
      k_sigma float>0, gain_db Q[dB], r Q[1],
      dyn_uv float>=0 (offset-removed residual magnitude),
      dyn_source in DYN_SOURCES,
      limit_sys_uv, limit_rand_uv, limit_dyn_uv float>0,
      corner str (non-empty), cal_state 'none'|'post_cal_residual'
        (if post_cal_residual, drift_uv float>=0 also required and is
         added to the systematic row, never hidden),
      regime='unchopped', extraction='legacy_dxmax' (else REGIME).
    Optional: limit_composed_uv (gates the derived row additionally).
    """
    regime = kw.get("regime", "unchopped")
    if regime != "unchopped" or kw.get("chopping") or kw.get("auto_zero") \
            or kw.get("cds") or kw.get("multibit_dac"):
        raise Abstain("REGIME", "chopped/AZ/CDS/multibit offset is not "
                                "this equation; route elsewhere")
    if kw.get("extraction", "legacy_dxmax") != "legacy_dxmax":
        raise Abstain("REGIME", "different extraction = different contract")
    corner = kw.get("corner")
    if not isinstance(corner, str) or not corner.strip():
        raise Abstain("MISSING", "corner label required (sys term is "
                                 "corner-driven; unlabelled abstains)")
    cal_state = kw.get("cal_state")
    if cal_state not in ("none", "post_cal_residual"):
        raise Abstain("MISSING", "cal_state must be declared: 'none' or "
                                 "'post_cal_residual'")
    drift_uv = 0.0
    if cal_state == "post_cal_residual":
        drift_uv = _plain(kw, "drift_uv")  # offline3: drift row separate
        if drift_uv < 0:
            raise Abstain("OUT_OF_FENCE", "drift_uv must be >=0")

    vos_sys = _arg(kw, "vos_sys", "V")
    sigma = _arg(kw, "sigma_rand", "V")
    gain_db = _arg(kw, "gain_db", "dB")
    r = _arg(kw, "r", "1")
    k_sigma = _plain(kw, "k_sigma")
    dyn_uv = _plain(kw, "dyn_uv")
    limits = {g: _plain(kw, f"limit_{g}_uv")
              for g in ("sys", "rand", "dyn")}
    if any(v <= 0 for v in limits.values()) or k_sigma <= 0 or dyn_uv < 0:
        raise Abstain("OUT_OF_FENCE", "limits/k_sigma >0, dyn_uv >=0")
    if kw.get("dyn_source") not in DYN_SOURCES:
        raise Abstain("MISSING", f"dyn_source must be one of {DYN_SOURCES}; "
                                 f"unknown provenance abstains")
    n = kw.get("sigma_n")
    if isinstance(n, bool) or not isinstance(n, int) or n < 2:
        raise Abstain("MISSING", "sigma_n int>=2 required with any sigma gate")
    if kw.get("sigma_basis") not in ("sample", "population"):
        raise Abstain("MISSING", "sigma_basis must be pre-stated: "
                                 "'sample' (ddof=1) or 'population' (ddof=0)")
    policy = kw.get("sigma_policy")
    if policy not in SIGMA_POLICIES:
        raise Abstain("MISSING", f"sigma_policy must be pre-stated in "
                                 f"{SIGMA_POLICIES}; no default policy")
    sigma_eff_v = sigma.value
    if policy == "ci_upper":
        sigma_eff_v = _arg(kw, "sigma_ci_upper", "V").value
        if sigma_eff_v < sigma.value:
            raise Abstain("OUT_OF_FENCE",
                          "CI upper below point sigma: inconsistent input")
    if abs(r.value - R_VALIDATED) > R_TOL:
        raise Abstain("OUT_OF_FENCE", f"r={r.value:g} != 0.5+/-0.01")
    lo, hi = GAIN_DB_FENCE
    if not (lo <= gain_db.value <= hi):
        raise Abstain("OUT_OF_FENCE", f"gain {gain_db.value:g} dB outside "
                                      f"[{lo:g},{hi:g}]")
    if abs(vos_sys.value) > VOS_SYS_MAX_V:
        raise Abstain("OUT_OF_FENCE", "|Vos,sys| > 2.5 mV fence")
    if sigma.value < 0 or sigma_eff_v < 0:
        raise Abstain("OUT_OF_FENCE", "sigma must be >=0")
    if dyn_uv > C_MAX_V * 1e6:
        raise Abstain("OUT_OF_FENCE", "dyn_uv > 50 uV: outside observed "
                                      "dynamic class")

    a = 10.0 ** (gain_db.value / 20.0)
    k = (1.0 / (1.0 + r.value)) * (a / (a + 1.0 + r.value))
    sys_uv = k * abs(vos_sys.value) * 1e6 + drift_uv
    rand_uv = k * k_sigma * sigma_eff_v * 1e6
    composed = sys_uv + rand_uv + dyn_uv  # reachability composition
    values = {"sys": sys_uv, "rand": rand_uv, "dyn": dyn_uv}
    gates = {g: {"value_uv": values[g], "limit_uv": limits[g],
                 "verdict": "PASS" if values[g] <= limits[g] else "FAIL"}
             for g in values}
    overall = all(g["verdict"] == "PASS" for g in gates.values())
    composed_gated = kw.get("limit_composed_uv") is not None
    if composed_gated:
        lim = _plain(kw, "limit_composed_uv")
        if lim <= 0:
            raise Abstain("OUT_OF_FENCE", "limit_composed_uv >0")
        gates["composed_derived"] = {
            "value_uv": composed, "limit_uv": lim,
            "verdict": "PASS" if composed <= lim else "FAIL"}
        overall = overall and composed <= lim
    return TripleGateResult(
        gates=gates, overall="PASS" if overall else "FAIL",
        composed_dxmax_uv=composed, composed_gated=composed_gated,
        k_uv_per_mv=k * 1000.0,
        extra={"corner": corner, "cal_state": cal_state,
               "drift_uv": drift_uv, "sigma_n": n,
               "sigma_basis": kw["sigma_basis"], "sigma_policy": policy,
               "k_sigma": k_sigma, "dyn_source": kw["dyn_source"]})
