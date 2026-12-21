#!/usr/bin/env python3
"""UNREGISTERED dxmax SC-offset evaluator + MC-contract reachability checker.

Spec source: mission/continuous-mc-contract/AEIC_SMART_NEXT.md sections 2-3
(2026-12-22). PROTOTYPE ONLY: NOT registered in any AEIC equation registry,
no registry mutation, no registration claim, no live/ngspice simulation.
Validated only against the existing REG C05 MC fixture (120 draws,
continuous-reg-cold-exec/results.json, sha256 pinned in the tests).

Model [E - empirical, one validated point r=Cs/Cf=0.5, gain ~69-70 dB]:
    dx_j  = s_j * K(r, A) * Vos,total + c_j      s_0=+1, s_1=-1
    dxmax = max(|K*Vos + c_0|, |-K*Vos + c_1|)
    K(r, A) = [1/(1+r)] * [A/(A+1+r)],  A = 10^(gain_db/20)
    Vos,total = Vos,sys + Vos,rand   (kept separate in the result)
The 1/(1+r) and finite-gain dependences are candidate forms, NOT measured:
the fixture varies neither r nor A enough to identify them. Fences below
abstain rather than extrapolate. CPA unknown (human time unrecorded).
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field

LABEL = "UNREGISTERED"
FIXTURE_ID = "REG-C05-MC120"

# Fences (AEIC_SMART_NEXT.md 2.2)
R_VALIDATED = 0.5
R_TOL = 0.01
GAIN_DB_FENCE = (60.0, 80.0)
VOS_TOTAL_MAX_V = 2.5e-3
C_MAX_V = 50e-6


class Abstain(ValueError):
    """Router-style abstention; never returns a number instead.

    code: NONFINITE | MISSING | DIMENSION | OUT_OF_FENCE | REGIME
    """
    def __init__(self, code: str, msg: str):
        super().__init__(f"ABSTAIN[{code}]: {msg}")
        self.code = code


@dataclass(frozen=True)
class Q:
    """Unit-tagged quantity (house style cf. continuous_offline2).

    Units are exact strings: "V", "dB", "1". A value in mV must be
    converted by the caller (see volt_from_mv); passing unit="mV", a bare
    float, or a dimensionless gain abstains with DIMENSION rather than
    guessing - that is the mV-as-volts trap this contract exists to catch.
    """
    value: float
    unit: str = "1"

    def __post_init__(self):
        v = self.value
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise Abstain("NONFINITE", f"not numeric: {v!r}")
        if not math.isfinite(v):
            raise Abstain("NONFINITE", f"NaN/inf: {v!r}")
        object.__setattr__(self, "value", float(v))


def volt(v): return Q(v, "V")
def volt_from_mv(mv): return Q(mv * 1e-3, "V")
def volt_from_uv(uv): return Q(uv * 1e-6, "V")
def db(v): return Q(v, "dB")
def dimensionless(v): return Q(v, "1")


def _arg(kw, name, unit):
    if name not in kw or kw[name] is None:
        raise Abstain("MISSING", f"{name} not supplied - abstain, do not invent")
    q = kw[name]
    if not isinstance(q, Q):
        raise Abstain("DIMENSION",
                      f"{name} must be a Q quantity in {unit}, got "
                      f"{type(q).__name__} (bare numbers abstain; an mV value "
                      f"passed as volts is exactly the error fenced here)")
    if q.unit != unit:
        raise Abstain("DIMENSION",
                      f"{name} expected unit {unit!r}, got {q.unit!r} - "
                      f"convert explicitly (volt_from_mv/volt_from_uv/db)")
    return q


@dataclass(frozen=True)
class DxmaxResult:
    dxmax_uv: float
    dx_signed_uv: tuple          # (dx_0, dx_1)
    k_uv_per_mv: float
    vos_total_mv: float
    # Separated components (never collapse; a router must not optimise
    # the composed sum blind - AEIC_SMART_NEXT.md 2.2):
    systematic_term_uv: tuple    # per-parity s_j*K*Vos,sys
    random_term_uv: tuple        # per-parity s_j*K*Vos,rand
    dynamic_term_uv: tuple       # (c_0, c_1)
    label: str = LABEL
    fixture: str = FIXTURE_ID
    evidence: str = "OFFLINE_FIXTURE_ONLY [M draws / E model form]"
    warnings: tuple = (
        "UNREGISTERED estimate of the composed metric; r and gain "
        "dependences are unidentified candidate forms [E]",
        "offset-dominated metric: gate systematic / random / dynamic "
        "separately, not this composed value alone",
    )
    extra: dict = field(default_factory=dict)


_REGIME_FLAGS = ("chopping", "auto_zero", "az", "cds", "multibit_dac")


def dxmax_sc_offset(**kw) -> DxmaxResult:
    """dxmax_sc_offset(vos_sys: Q[V], vos_rand: Q[V], gain_db: Q[dB],
    r: Q[1], c0: Q[V], c1: Q[V], regime: str = "unchopped") -> DxmaxResult

    Raises Abstain (typed reason, no numeric result) on any fence breach.
    """
    # Regime first: a chopped/AZ/CDS/multibit or differently-extracted
    # offset term is not this equation at all.
    regime = kw.get("regime", "unchopped")
    if regime != "unchopped":
        raise Abstain("REGIME",
                      f"regime={regime!r}: offset term is not this equation; "
                      f"route to the (future) chopped-offset evaluator")
    for flag in _REGIME_FLAGS:
        if kw.get(flag):
            raise Abstain("REGIME",
                          f"{flag}=True asserted: offset term is not this "
                          f"equation; route to the (future) chopped evaluator")
    extraction = kw.get("extraction", "legacy_dxmax")
    if extraction != "legacy_dxmax":
        raise Abstain("REGIME",
                      f"extraction={extraction!r} != legacy_dxmax: different "
                      f"extraction definition is a different contract")

    vos_sys = _arg(kw, "vos_sys", "V")
    vos_rand = _arg(kw, "vos_rand", "V")
    gain_db = _arg(kw, "gain_db", "dB")   # bare linear gain abstains
    r = _arg(kw, "r", "1")
    c0 = _arg(kw, "c0", "V")
    c1 = _arg(kw, "c1", "V")

    if abs(r.value - R_VALIDATED) > R_TOL:
        raise Abstain("OUT_OF_FENCE",
                      f"r={r.value:g} != {R_VALIDATED} (+/-{R_TOL}): "
                      f"1/(1+r) dependence unvalidated - no extrapolation")
    lo, hi = GAIN_DB_FENCE
    if not (lo <= gain_db.value <= hi):
        raise Abstain("OUT_OF_FENCE",
                      f"gain={gain_db.value:g} dB outside [{lo:g}, {hi:g}]: "
                      f"gain dependence unidentified")
    vos_total_v = vos_sys.value + vos_rand.value
    if abs(vos_total_v) > VOS_TOTAL_MAX_V:
        raise Abstain("OUT_OF_FENCE",
                      f"|Vos,total|={abs(vos_total_v)*1e3:g} mV > "
                      f"{VOS_TOTAL_MAX_V*1e3:g} mV (fixture max ~2.46 mV)")
    for name, c in (("c0", c0), ("c1", c1)):
        if abs(c.value) > C_MAX_V:
            raise Abstain("OUT_OF_FENCE",
                          f"|{name}|={abs(c.value)*1e6:g} uV > "
                          f"{C_MAX_V*1e6:g} uV: outside observed dynamic class")

    a_lin = 10.0 ** (gain_db.value / 20.0)
    k = (1.0 / (1.0 + r.value)) * (a_lin / (a_lin + 1.0 + r.value))
    k_uv_per_mv = k * 1000.0
    sys_uv = k * vos_sys.value * 1e6
    rand_uv = k * vos_rand.value * 1e6
    dyn_uv = (c0.value * 1e6, c1.value * 1e6)
    dx_signed = (sys_uv + rand_uv + dyn_uv[0],
                 -sys_uv - rand_uv + dyn_uv[1])
    return DxmaxResult(
        dxmax_uv=max(abs(dx_signed[0]), abs(dx_signed[1])),
        dx_signed_uv=dx_signed,
        k_uv_per_mv=k_uv_per_mv,
        vos_total_mv=vos_total_v * 1e3,
        systematic_term_uv=(sys_uv, -sys_uv),
        random_term_uv=(rand_uv, -rand_uv),
        dynamic_term_uv=dyn_uv,
        extra={"vos_sys_mv": vos_sys.value * 1e3,
               "vos_rand_mv": vos_rand.value * 1e3,
               "gain_db": gain_db.value, "r": r.value},
    )


# ---------------- MC-contract reachability checker ----------------

@dataclass(frozen=True)
class ReachabilityResult:
    verdict: str                 # "REACHABLE" | "UNREACHABLE"
    budget_uv: float
    required_uv: float           # K*(|Vos,sys| + k*sigma_rand) + |dyn|
    headroom_uv: float           # budget - required (negative = defect)
    systematic_uv: float         # K*|Vos,sys|
    random_uv: float             # K*k*sigma_rand
    dynamic_uv: float
    label: str = LABEL
    evidence: str = "arithmetic on caller-supplied inputs [D/E as sourced]"


def check_reachability(budget_uv, k_uv_per_mv, vos_sys_mv, sigma_rand_mv,
                       k_sigma=3.0, dyn_uv=15.0) -> ReachabilityResult:
    """Publish-before-spending check (AEIC_SMART_NEXT.md 1, corollary 1):
    a composed MC gate is reachable only if
        budget >= K*(|Vos,sys| + k*sigma_Vos,rand) + |dyn|.
    If it does not close on paper the gate is a contract defect, not a
    circuit result - fix the contract (owner decision) before spending.
    """
    vals = dict(budget_uv=budget_uv, k_uv_per_mv=k_uv_per_mv,
                vos_sys_mv=vos_sys_mv, sigma_rand_mv=sigma_rand_mv,
                k_sigma=k_sigma, dyn_uv=dyn_uv)
    for name, v in vals.items():
        if isinstance(v, bool) or not isinstance(v, (int, float)) \
                or not math.isfinite(v):
            raise Abstain("NONFINITE", f"{name}={v!r}")
    if budget_uv <= 0 or k_uv_per_mv <= 0 or sigma_rand_mv < 0 \
            or k_sigma < 0:
        raise Abstain("REGIME",
                      "budget/K must be > 0, sigma/k_sigma >= 0")
    systematic = k_uv_per_mv * abs(vos_sys_mv)
    random = k_uv_per_mv * k_sigma * sigma_rand_mv
    dynamic = abs(dyn_uv)
    required = systematic + random + dynamic
    return ReachabilityResult(
        verdict="REACHABLE" if budget_uv >= required else "UNREACHABLE",
        budget_uv=float(budget_uv), required_uv=required,
        headroom_uv=float(budget_uv) - required,
        systematic_uv=systematic, random_uv=random, dynamic_uv=dynamic)


# ---------------- statistics honesty (sigma reporting) ----------------

def _gammainc_reg(a, x):
    """Regularized lower incomplete gamma P(a, x), pure python
    (series / continued fraction, Numerical Recipes gammp)."""
    if x <= 0:
        return 0.0
    gln = math.lgamma(a)
    if x < a + 1.0:  # series
        ap, total, delta = a, 1.0 / a, 1.0 / a
        for _ in range(1000):
            ap += 1.0
            delta *= x / ap
            total += delta
            if abs(delta) < abs(total) * 1e-15:
                break
        return total * math.exp(-x + a * math.log(x) - gln)
    # continued fraction for Q(a, x); return 1 - Q
    tiny = 1e-300
    b, c, d = x + 1.0 - a, 1.0 / tiny, 1.0 / (x + 1.0 - a)
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        if abs(d) < tiny:
            d = tiny
        c = b + an / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return 1.0 - math.exp(-x + a * math.log(x) - gln) * h


def _chi2_quantile(p, dof):
    lo, hi = 0.0, max(10.0, dof * 4.0)
    while _gammainc_reg(dof / 2.0, hi / 2.0) < p:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _gammainc_reg(dof / 2.0, mid / 2.0) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def sigma_report(values, gate=None, confidence=0.95) -> dict:
    """Sigma with its basis stated: n, sample (ddof=1) vs population
    (ddof=0), and a chi-square CI for the true sigma. Any gate verdict
    is emitted alongside the CI, never as a bare pass/fail
    (AEIC_SMART_NEXT.md 1 corollary 3 / section 3 test 8)."""
    vals = list(values)
    n = len(vals)
    if n < 2:
        raise Abstain("REGIME", f"sigma needs n>=2, got n={n}")
    if any(isinstance(v, bool) or not isinstance(v, (int, float))
           or not math.isfinite(v) for v in vals):
        raise Abstain("NONFINITE", "non-finite value in sigma input")
    sample = statistics.stdev(vals)       # ddof=1
    population = statistics.pstdev(vals)  # ddof=0
    dof = n - 1
    alpha = 1.0 - confidence
    chi_hi = _chi2_quantile(1.0 - alpha / 2.0, dof)
    chi_lo = _chi2_quantile(alpha / 2.0, dof)
    ci = (sample * math.sqrt(dof / chi_hi),
          sample * math.sqrt(dof / chi_lo))
    out = {
        "n": n,
        "mean": statistics.mean(vals),
        "sigma_sample_ddof1": sample,
        "sigma_population_ddof0": population,
        "sigma_basis": "sample (ddof=1) unless stated population (ddof=0)",
        "confidence": confidence,
        "sigma_ci": ci,
        "label": LABEL,
    }
    if gate is not None:
        out["gate"] = gate
        out["gate_verdict_sample_sigma"] = (
            "PASS" if sample <= gate else "FAIL")
        out["gate_note"] = (
            f"verdict is on sample sigma at n={n}; true-sigma "
            f"{confidence:.0%} CI [{ci[0]:.3f}, {ci[1]:.3f}] - the "
            f"contract must pre-state sample-sigma vs confidence-bound")
    return out
