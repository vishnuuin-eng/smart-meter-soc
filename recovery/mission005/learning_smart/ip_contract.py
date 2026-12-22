#!/usr/bin/env python3
"""Reusable analog IP generation contract (MISSION005 P4).

One typed boundary between a *request* (what IP, what spec, what budget,
what knowledge may be used) and a *result* (sizing + measured evidence, or
an explicit abstention/denial). Design rules carried from mission003/004:

- Deny-by-default: only action_id == "GENERATE_IP" executes; reserved
  gates (POR42/C35/PhaseB/screen14/foundry/freeze/tapeout/adoption) are
  refused by the contract, not by caller discipline.
- Knowledge has a declared domain (family + polarity + PDK). Using it
  outside that domain is never silent: the contract returns
  NEEDS_CHARACTERIZATION and the caller must spend budget on
  characterization decks (charged to the arm) before sizing.
- Infeasibility is a first-class result: if no candidate in the search
  grid is predicted to meet spec (with margin), the contract abstains
  (ABSTAIN_INFEASIBLE) instead of burning the budget or relaxing targets.
- Targets are immutable inside a request; selection applies a declared
  Rout margin on top of the target (mission004 transfer rule: >=10%).
- Every evaluation is charged to a BudgetLedger with a hard cap; equal-
  budget A/B comparisons are enforced by giving both arms the same cap.
- Results carry provenance (knowledge source id, characterization charge,
  evals, wall time) so marginal vs amortized accounting cannot be hidden.
"""
from __future__ import annotations
import csv, hashlib, json, math
from dataclasses import dataclass, field, asdict

SCHEMA_VERSION = "analog-ip-contract/1.0"
RESERVED_ACTIONS = {"POR42", "C35", "PHASE_B", "PHASEB", "SCREEN14",
                    "FOUNDRY_SEND", "RTL_FREEZE", "A0_ROUTING", "TAPEOUT",
                    "PRODUCTION_ADOPTION", "RD012", "G0"}
SUPPORTED_FAMILIES = {"simple_mirror"}
L_GRID = [0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0]


@dataclass
class Targets:
    err_pct_max: float = 2.5
    rout_kohm_min: float = 500.0
    vov_mV_max: float = 300.0
    vov_target_mV: float = 220.0     # robust sizing point (hot-Vov headroom)
    rout_margin_frac: float = 0.10   # mission004 transfer rule


@dataclass
class Knowledge:
    source_id: str                   # e.g. "mission003 sizing_pareto.csv"
    family: str
    polarity: str                    # "n" | "p"
    pdk: str = "gf180mcuD"
    characterization_charge_evals: int = 0   # sunk cost, for amortization


@dataclass
class IPRequest:
    request_id: str
    family: str
    polarity: str
    iref_uA: float
    ratio: float                     # Iout/Iref
    vdd_V: float = 3.3
    vout_V: float = 1.65             # |Vds| of output device = vout (n) / vdd-vout (p)
    targets: Targets = field(default_factory=Targets)
    budget_evals: int = 8
    knowledge: Knowledge | None = None
    action_id: str = "GENERATE_IP"
    schema_version: str = SCHEMA_VERSION

    @property
    def iout_uA(self): return self.iref_uA * self.ratio

    def validate(self) -> list[str]:
        e = []
        if self.schema_version != SCHEMA_VERSION: e.append("schema_version mismatch")
        if self.family not in SUPPORTED_FAMILIES: e.append(f"unsupported family {self.family}")
        if self.polarity not in ("n", "p"): e.append("polarity must be n|p")
        if not (1.0 <= self.iref_uA <= 5000.0): e.append("iref_uA out of range")
        if not (0.05 <= self.ratio <= 20.0): e.append("ratio out of range")
        if not (0.0 < self.vout_V < self.vdd_V): e.append("vout outside rails")
        if self.budget_evals < 1: e.append("budget_evals < 1")
        t = self.targets
        if min(t.err_pct_max, t.rout_kohm_min, t.vov_mV_max, t.vov_target_mV) <= 0:
            e.append("targets must be positive")
        if t.vov_target_mV > t.vov_mV_max: e.append("vov_target > vov_max")
        if not (0.0 <= t.rout_margin_frac <= 1.0): e.append("rout_margin_frac out of range")
        return e

    def canonical(self) -> str:
        return json.dumps(asdict(self), sort_keys=True)

    def sha256(self) -> str:
        return hashlib.sha256(self.canonical().encode()).hexdigest()


@dataclass
class IPResult:
    request_id: str
    status: str          # PASS|FAIL|ABSTAIN_INFEASIBLE|NEEDS_CHARACTERIZATION|DENIED_RESERVED|INVALID
    evals_used: int = 0
    wall_s: float = 0.0
    sizing: dict | None = None
    measured: dict | None = None
    reason: str = ""
    provenance: dict = field(default_factory=dict)
    schema_version: str = SCHEMA_VERSION

    def to_dict(self): return asdict(self)


class BudgetLedger:
    """Hard-capped evaluation accounting; one per arm per task."""
    def __init__(self, cap: int):
        assert cap >= 1
        self.cap, self.entries = cap, []
    def charge(self, name: str, wall_s: float = 0.0):
        if len(self.entries) >= self.cap:
            raise RuntimeError(f"budget cap {self.cap} reached before {name}")
        self.entries.append(dict(name=name, wall_s=round(wall_s, 4)))
    @property
    def used(self): return len(self.entries)
    @property
    def wall_s(self): return round(sum(e["wall_s"] for e in self.entries), 4)


# ---------- knowledge providers: predict(L, vov_V) -> (id_per_W uA/um, lambda /V, |vth| V)
class LUTKnowledge:
    """Per-L Id/W and lambda interpolated in Vov from a characterization CSV
    (mission003 sizing_pareto.csv format). Domain = the device measured."""
    def __init__(self, csv_path: str, polarity: str = "n"):
        self.rows = [{k: float(v) for k, v in r.items()}
                     for r in csv.DictReader(open(csv_path))]
        self.polarity = polarity
    def _interp(self, L, vov, col):
        pts = sorted((r["vov_t"], r[col]) for r in self.rows if r["L"] == L)
        if not pts: raise KeyError(f"L={L} not in LUT")
        if vov <= pts[0][0]: (x0, y0), (x1, y1) = pts[0], pts[1]
        elif vov >= pts[-1][0]: (x0, y0), (x1, y1) = pts[-2], pts[-1]
        else:
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                if x0 <= vov <= x1: break
        return y0 + (y1 - y0) * (vov - x0) / (x1 - x0)
    def predict(self, L, vov_V):
        return (self._interp(L, vov_V, "id_per_W_uA_um"),
                self._interp(L, vov_V, "lambda_per_V"),
                abs(self._interp(L, vov_V, "vth")))


class CharacterizedKnowledge:
    """Knowledge built from a small number of in-budget characterization
    points (one per L), rescaled to the sizing Vov using a *shape prior*
    from another domain (e.g. NMOS lambda(Vov)/IdW(Vov) shape applied to
    PMOS anchors). The shape transfer is declared, not hidden: absolute
    levels come from the new domain's own decks."""
    def __init__(self, points: list[dict], shape_prior: LUTKnowledge | None = None):
        # point: {L, vov_V, id_per_W, lambda_per_V, vth_abs}
        self.points = {p["L"]: p for p in points}
        self.shape = shape_prior
    def predict(self, L, vov_V):
        # lambda(L): power-law fit through char points (log-log), Id/W: log-log too
        pts = sorted(self.points.values(), key=lambda p: p["L"])
        def powerlaw(key):
            if len(pts) == 1: return pts[0][key] * (pts[0]["L"] / L)
            (a, b) = pts[0], pts[-1]
            s = math.log(b[key] / a[key]) / math.log(b["L"] / a["L"])
            return a[key] * (L / a["L"]) ** s
        lam, idw = powerlaw("lambda_per_V"), powerlaw("id_per_W")
        vth = pts[0]["vth_abs"]
        # rescale char Vov -> sizing Vov with shape prior (nearest char L for shape)
        ref = min(pts, key=lambda p: abs(p["L"] - L))
        if abs(ref["vov_V"] - vov_V) > 0.08:
            # mission005 U3 lesson: shape rescaling from a far-Vov char point
            # (PMOS 404/608mV -> 220mV) extrapolates the prior outside its
            # measured Vov range and mispredicts Vov by >200mV. Refuse.
            raise ValueError(f"char Vov {ref['vov_V']:.3f} too far from sizing "
                             f"Vov {vov_V:.3f}; characterize bracketing the target")
        if self.shape is not None and abs(ref["vov_V"] - vov_V) > 1e-9:
            Ls = min(L_GRID, key=lambda x: abs(x - ref["L"]))
            idw_t, lam_t, _ = self.shape.predict(Ls, vov_V)
            idw_c, lam_c, _ = self.shape.predict(Ls, ref["vov_V"])
            idw *= idw_t / idw_c
            lam *= lam_t / lam_c
        elif abs(ref["vov_V"] - vov_V) > 1e-9:   # square-law fallback
            idw *= (vov_V / ref["vov_V"]) ** 2
        return idw, lam, vth


def size_candidates(req: IPRequest, provider) -> list[dict]:
    """All grid candidates with predicted metrics; selection is separate."""
    t, vov = req.targets, req.targets.vov_target_mV / 1e3
    vds_out = req.vout_V if req.polarity == "n" else req.vdd_V - req.vout_V
    out = []
    for L in L_GRID:
        idw, lam, vth = provider.predict(L, vov)
        wref = req.iref_uA / idw
        rout = 1.0 / (lam * req.iout_uA * 1e-6) / 1e3
        # err from lambda * (|Vds_out| - |Vgs_ref|); |Vgs_ref| = vth+vov
        err = lam * (vds_out - (vth + vov)) * 100.0
        out.append(dict(L=L, wref_um=wref, wout_um=wref * req.ratio,
                        rout_pred_kohm=rout, err_pred_pct=err,
                        vov_pred_mV=t.vov_target_mV,
                        area_um2=(wref + wref * req.ratio) * L))
    return out


def select(req: IPRequest, cands: list[dict]) -> dict | None:
    """Smallest gate area predicted to pass WITH margin; None = infeasible."""
    t = req.targets
    ok = [c for c in cands
          if c["rout_pred_kohm"] >= t.rout_kohm_min * (1 + t.rout_margin_frac)
          and abs(c["err_pred_pct"]) <= t.err_pct_max
          and c["vov_pred_mV"] <= t.vov_mV_max]
    return min(ok, key=lambda c: c["area_um2"]) if ok else None


def gate(req: IPRequest) -> IPResult | None:
    """Pre-execution gate. Returns a terminal result, or None to proceed."""
    if req.action_id in RESERVED_ACTIONS or req.action_id != "GENERATE_IP":
        return IPResult(req.request_id, "DENIED_RESERVED",
                        reason=f"action {req.action_id} is reserved/unknown; deny-by-default")
    errs = req.validate()
    if errs:
        return IPResult(req.request_id, "INVALID", reason="; ".join(errs))
    k = req.knowledge
    if k is not None and (k.family != req.family or k.polarity != req.polarity):
        return IPResult(req.request_id, "NEEDS_CHARACTERIZATION",
                        reason=(f"knowledge domain {k.family}/{k.polarity} != request "
                                f"{req.family}/{req.polarity}; silent transfer refused, "
                                "spend budget on characterization first"),
                        provenance=dict(knowledge_source=k.source_id,
                                        characterization_charge_evals=k.characterization_charge_evals))
    return None


def check_measured(req: IPRequest, m: dict) -> bool:
    t = req.targets
    return (abs(m["err_pct"]) <= t.err_pct_max
            and m["rout_gds_kohm"] >= t.rout_kohm_min
            and m["vov_mV"] <= t.vov_mV_max)
