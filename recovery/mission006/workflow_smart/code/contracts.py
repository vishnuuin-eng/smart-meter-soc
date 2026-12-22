"""Reusable workflow contracts for Mission 006 slice D.

Claim level: these contracts are process infrastructure. They make no
electrical claim by themselves; electrical evidence comes only from the
evaluator actually executed (ngspice/GF180 in run_holdout.py, an analytic
mock in unit tests, labelled as such).

Contract rules enforced here, at the boundary, for every caller:
  * every numeric input must be finite (NaN/inf -> explicit rejection,
    never silently feasible);
  * sizing bounds are part of the contract, not of any one solver;
  * an evaluation budget is a hard cap: exceeding it raises, it does not
    quietly extend (unspent budget never becomes a new budget);
  * acceptance is recomputed from raw metrics by code that shares no
    state with the search objective or the learned model.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass, field

# Sizing bounds (um) for the GF180 nfet_03v3 task family used in slice D.
# W_MAX is the model bin limit, found by failure: W=110 um aborts ngspice
# with "could not find a valid modelname"; W=100 um evaluates cleanly.
W_MIN_UM, W_MAX_UM = 1.0, 100.0
L_MIN_UM, L_MAX_UM = 0.5, 4.0


class ContractError(ValueError):
    """Raised when a caller violates a workflow contract."""


class BudgetExhausted(ContractError):
    """Raised when a solver tries to spend past its evaluation cap."""


def _finite(name: str, value: float) -> float:
    v = float(value)
    if not math.isfinite(v):
        raise ContractError(f"{name} must be finite, got {value!r}")
    return v


@dataclass(frozen=True)
class TaskSpec:
    """One sizing task: targets + operating conditions. Immutable."""

    task_id: str
    id_target_a: float
    vg_v: float
    vd_v: float
    temp_c: float
    gm_id_min_per_v: float
    rout_min_ohm: float
    sat_margin_min_v: float = 0.10
    id_tol_frac: float = 0.05

    def __post_init__(self) -> None:
        for name in ("id_target_a", "vg_v", "vd_v", "temp_c",
                     "gm_id_min_per_v", "rout_min_ohm",
                     "sat_margin_min_v", "id_tol_frac"):
            _finite(name, getattr(self, name))
        if self.id_target_a <= 0 or self.gm_id_min_per_v <= 0 \
                or self.rout_min_ohm <= 0:
            raise ContractError("targets must be positive")
        if not (0.0 < self.id_tol_frac < 1.0):
            raise ContractError("id_tol_frac must lie in (0, 1)")

    def feature_tuple(self) -> tuple:
        """Identity of the task conditions, for seen/holdout disjointness."""
        return (round(self.id_target_a, 12), round(self.vg_v, 6),
                round(self.vd_v, 6), round(self.temp_c, 3),
                round(self.gm_id_min_per_v, 6), round(self.rout_min_ohm, 3))


@dataclass(frozen=True)
class Sizing:
    """A candidate design point. Bounds-checked at construction."""

    w_um: float
    l_um: float

    def __post_init__(self) -> None:
        _finite("w_um", self.w_um)
        _finite("l_um", self.l_um)
        if not (W_MIN_UM <= self.w_um <= W_MAX_UM):
            raise ContractError(f"w_um {self.w_um} outside "
                                f"[{W_MIN_UM}, {W_MAX_UM}]")
        if not (L_MIN_UM <= self.l_um <= L_MAX_UM):
            raise ContractError(f"l_um {self.l_um} outside "
                                f"[{L_MIN_UM}, {L_MAX_UM}]")

    @property
    def area_um2(self) -> float:
        return self.w_um * self.l_um

    @classmethod
    def from_log(cls, log_w: float, log_l: float) -> "Sizing":
        """Clamp a log-space search point into bounds, then construct."""
        w = min(max(math.exp(_finite("log_w", log_w)), W_MIN_UM), W_MAX_UM)
        l = min(max(math.exp(_finite("log_l", log_l)), L_MIN_UM), L_MAX_UM)
        return cls(w_um=w, l_um=l)


@dataclass(frozen=True)
class EvalResult:
    """Raw metrics returned by one evaluator call. No verdict attached."""

    id_a: float
    gm_s: float
    gds_s: float
    vdsat_v: float
    vth_v: float

    def __post_init__(self) -> None:
        for name in ("id_a", "gm_s", "gds_s", "vdsat_v", "vth_v"):
            _finite(name, getattr(self, name))

    @property
    def gm_id_per_v(self) -> float:
        return self.gm_s / self.id_a if self.id_a > 0 else float("nan")

    @property
    def rout_ohm(self) -> float:
        return 1.0 / self.gds_s if self.gds_s > 0 else float("inf")


@dataclass
class Budget:
    """Hard evaluation cap for one solver run. Queries, not wall time."""

    cap: int
    spent: int = 0

    def __post_init__(self) -> None:
        if not isinstance(self.cap, int) or self.cap <= 0:
            raise ContractError("budget cap must be a positive int")

    def spend(self, n: int = 1) -> None:
        if self.spent + n > self.cap:
            raise BudgetExhausted(
                f"budget cap {self.cap} would be exceeded "
                f"(spent {self.spent}, requested {n})")
        self.spent += n

    @property
    def remaining(self) -> int:
        return self.cap - self.spent


@dataclass(frozen=True)
class AcceptanceReport:
    """Independent verdict, recomputed from raw metrics only."""

    passed: bool
    checks: dict = field(default_factory=dict)
    margins: dict = field(default_factory=dict)


def accept(task: TaskSpec, sizing: Sizing, result: EvalResult) -> AcceptanceReport:
    """Independent acceptance. Shares no code path with the search penalty
    or the learned model; a solver's own 'success' flag is never consulted
    (there is none). Must-fail controls are exercised in the test suite."""
    checks = {
        "id_within_tol": abs(result.id_a / task.id_target_a - 1.0)
        <= task.id_tol_frac,
        "gm_id_ok": result.gm_id_per_v >= task.gm_id_min_per_v,
        "rout_ok": result.rout_ohm >= task.rout_min_ohm,
        "saturation_ok": (task.vd_v - result.vdsat_v)
        >= task.sat_margin_min_v,
        "bounds_ok": (W_MIN_UM <= sizing.w_um <= W_MAX_UM
                      and L_MIN_UM <= sizing.l_um <= L_MAX_UM),
    }
    margins = {
        "id_err_frac": result.id_a / task.id_target_a - 1.0,
        "gm_id_per_v": result.gm_id_per_v,
        "rout_ohm": result.rout_ohm,
        "sat_margin_v": task.vd_v - result.vdsat_v,
        "area_um2": sizing.area_um2,
    }
    return AcceptanceReport(passed=all(checks.values()),
                            checks=checks, margins=margins)


def stable_hash(obj) -> str:
    """SHA-256 of a canonical JSON encoding; used to freeze artefacts."""
    blob = json.dumps(obj, sort_keys=True, default=str).encode()
    return hashlib.sha256(blob).hexdigest()


def task_to_dict(task: TaskSpec) -> dict:
    return asdict(task)
