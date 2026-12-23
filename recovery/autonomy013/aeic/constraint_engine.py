#!/usr/bin/env python3
"""AUTONOMY-013 constraint intelligence engine (AEIC reusable platform).

Versioned constraint schema across device/circuit/system levels with
units, hard/soft kind, source/authority, conditions, confidence,
verification and dependencies. UNKNOWN is a first-class value: a missing
or NaN input propagates as UNKNOWN/ABSTAIN, never as an invented number.

Propagation chain implemented quantitatively:
  ADC SNDR -> total input-referred noise budget -> OTA noise allocation
  -> flicker (1/f) integrated noise -> required W*L geometry scaling
  -> area vs keepout conflict check.

Conflict/infeasibility detection is interval arithmetic on constraints
sharing quantity+unit+conditions, with the quantitative gap reported.

Stdlib only. No simulator, no PDK data invented here: device parameters
(e.g. flicker coefficient via a measured integrated noise, Pelgrom Avt)
must be supplied by the caller with provenance, or the result abstains.
"""
import math
from dataclasses import dataclass, field, asdict

SCHEMA_VERSION = "1.0"
LEVELS = {"device", "circuit", "system"}
KINDS = {"hard", "soft"}
COMPARATORS = {">=", "<=", "==", "range"}
AUTHORITIES = {"owner", "foundry", "standard", "measured", "derived",
               "assumed", "unknown"}
# unit -> dimension; mismatched dimension on same quantity is a defect
UNITS = {"V": "voltage", "mV": "voltage", "uV": "voltage", "A": "current",
         "uA": "current", "mA": "current", "W": "power", "mW": "power",
         "dB": "ratio_db", "Hz": "freq", "kHz": "freq", "MHz": "freq",
         "um": "length", "um2": "area", "mm2": "area", "F": "cap",
         "pF": "cap", "fF": "cap", "ohm": "res", "kohm": "res",
         "V/sqrtHz": "noise_density", "nV/sqrtHz": "noise_density",
         "s": "time", "us": "time", "ns": "time", "B": "bytes",
         "frac": "dimensionless", "1": "dimensionless", "deg": "angle"}
SCALE_TO_SI = {"V": 1, "mV": 1e-3, "uV": 1e-6, "A": 1, "uA": 1e-6,
               "mA": 1e-3, "W": 1, "mW": 1e-3, "Hz": 1, "kHz": 1e3,
               "MHz": 1e6, "um": 1e-6, "um2": 1e-12, "mm2": 1e-6,
               "F": 1, "pF": 1e-12, "fF": 1e-15, "ohm": 1, "kohm": 1e3,
               "V/sqrtHz": 1, "nV/sqrtHz": 1e-9, "s": 1, "us": 1e-6,
               "ns": 1e-9, "B": 1, "frac": 1, "1": 1, "deg": 1, "dB": 1}


def _finite(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x)


@dataclass
class Constraint:
    id: str
    level: str                    # device | circuit | system
    quantity: str
    unit: str
    kind: str = "hard"            # hard | soft
    comparator: str = "<="        # >= | <= | == | range
    value: object = None          # float, (lo,hi) for range, None=UNKNOWN
    source: str = ""
    authority: str = "unknown"    # owner|foundry|standard|measured|...
    conditions: dict = field(default_factory=dict)   # corner/temp/supply
    confidence: object = None     # 0..1 or None=UNKNOWN
    verification: dict = field(default_factory=dict)  # method/status/evidence
    dependencies: list = field(default_factory=list)  # constraint ids
    provenance: str = ""
    schema_version: str = SCHEMA_VERSION

    @property
    def unknown(self):
        return self.value is None

    def validate(self):
        errs = []
        if self.schema_version != SCHEMA_VERSION:
            errs.append(f"schema_version {self.schema_version!r} != "
                        f"{SCHEMA_VERSION!r}")
        if self.level not in LEVELS:
            errs.append(f"bad level {self.level!r}")
        if self.kind not in KINDS:
            errs.append(f"bad kind {self.kind!r}")
        if self.comparator not in COMPARATORS:
            errs.append(f"bad comparator {self.comparator!r}")
        if self.authority not in AUTHORITIES:
            errs.append(f"bad authority {self.authority!r}")
        if self.unit not in UNITS:
            errs.append(f"unknown unit {self.unit!r}")
        if self.value is not None:
            vals = self.value if self.comparator == "range" else (self.value,)
            if self.comparator == "range" and len(tuple(vals)) != 2:
                errs.append("range needs (lo,hi)")
            for v in vals:
                if not _finite(v):
                    errs.append(f"non-finite value {v!r} (NaN/inf is a "
                                "defect, use None for UNKNOWN)")
            if self.comparator == "range" and len(tuple(vals)) == 2 \
                    and all(_finite(v) for v in vals) and vals[0] > vals[1]:
                errs.append("range lo>hi")
        if self.confidence is not None and not (
                _finite(self.confidence) and 0.0 <= self.confidence <= 1.0):
            errs.append(f"confidence {self.confidence!r} outside [0,1]")
        if self.kind == "hard" and self.authority == "assumed":
            errs.append("hard constraint cannot rest on 'assumed' authority")
        if self.kind == "hard" and not self.source and not self.provenance:
            errs.append("hard constraint needs source or provenance")
        if self.authority == "derived" and not self.dependencies:
            errs.append("derived constraint must list dependencies")
        return errs

    def interval_si(self):
        """Feasible interval in SI units, or None if UNKNOWN/invalid."""
        if self.value is None or self.validate():
            return None
        s = SCALE_TO_SI[self.unit]
        if self.comparator == ">=":
            return (self.value * s, math.inf)
        if self.comparator == "<=":
            return (-math.inf, self.value * s)
        if self.comparator == "==":
            return (self.value * s, self.value * s)
        lo, hi = self.value
        return (lo * s, hi * s)

    def check(self, measured, measured_unit=None):
        """-> dict status PASS|FAIL|UNKNOWN, margin_si (signed, >0 pass)."""
        if measured is None or not _finite(measured):
            return {"id": self.id, "status": "UNKNOWN",
                    "detail": "measured value missing/NaN; abstain",
                    "margin_si": None}
        if self.unknown:
            return {"id": self.id, "status": "UNKNOWN",
                    "detail": "constraint value UNKNOWN; cannot pass/fail",
                    "margin_si": None}
        unit = measured_unit or self.unit
        if unit not in UNITS or UNITS[unit] != UNITS[self.unit]:
            return {"id": self.id, "status": "DEFECT",
                    "detail": f"unit {unit!r} dimension != {self.unit!r}",
                    "margin_si": None}
        m = measured * SCALE_TO_SI[unit]
        lo, hi = self.interval_si()
        if m < lo:
            return {"id": self.id, "status": "FAIL", "margin_si": m - lo,
                    "detail": f"below lower bound by {lo-m:.6g} SI"}
        if m > hi:
            return {"id": self.id, "status": "FAIL", "margin_si": hi - m,
                    "detail": f"above upper bound by {m-hi:.6g} SI"}
        margin = min(m - lo if math.isfinite(lo) else math.inf,
                     hi - m if math.isfinite(hi) else math.inf)
        return {"id": self.id, "status": "PASS",
                "margin_si": None if math.isinf(margin) else margin,
                "detail": "within feasible interval"}

    def to_dict(self):
        d = asdict(self)
        if isinstance(d["value"], tuple):
            d["value"] = list(d["value"])
        return d

    @classmethod
    def from_dict(cls, d):
        d = dict(d)
        if d.get("comparator") == "range" and isinstance(d.get("value"), list):
            d["value"] = tuple(d["value"])
        return cls(**{k: v for k, v in d.items()
                      if k in cls.__dataclass_fields__})


class ConstraintSet:
    def __init__(self, constraints=()):
        self.by_id = {}
        for c in constraints:
            self.add(c)

    def add(self, c):
        if c.id in self.by_id:
            raise ValueError(f"duplicate constraint id {c.id!r}")
        self.by_id[c.id] = c
        return c

    def validate_all(self):
        return {cid: c.validate() for cid, c in self.by_id.items()
                if c.validate()}

    def dependency_order(self):
        """Topological order; returns (order, cycle_ids)."""
        order, state, cycle = [], {}, []

        def visit(cid, stack):
            if state.get(cid) == "done":
                return
            if state.get(cid) == "open":
                cycle.extend(stack[stack.index(cid):] + [cid])
                return
            state[cid] = "open"
            for dep in self.by_id[cid].dependencies:
                if dep in self.by_id:
                    visit(dep, stack + [cid])
            state[cid] = "done"
            order.append(cid)

        for cid in self.by_id:
            visit(cid, [])
        return order, sorted(set(cycle))

    def conflicts(self):
        """Quantitative conflicts: same quantity+dimension+conditions,
        feasible intervals disjoint. Hard/hard = INFEASIBLE; involving a
        soft constraint = SOFT_CONFLICT (trade-off, not infeasibility).
        UNKNOWN-valued constraints are reported separately, never as
        conflicts and never silently dropped."""
        groups, unknown = {}, []
        for c in self.by_id.values():
            if c.unknown or c.validate():
                unknown.append(c.id)
                continue
            key = (c.quantity, UNITS[c.unit],
                   tuple(sorted((k, str(v)) for k, v
                                in c.conditions.items())))
            groups.setdefault(key, []).append(c)
        out = []
        for (qty, dim, cond), cs in groups.items():
            lo = max(c.interval_si()[0] for c in cs)
            hi = min(c.interval_si()[1] for c in cs)
            if lo > hi:
                hard = [c.id for c in cs if c.kind == "hard"]
                out.append({
                    "quantity": qty, "dimension": dim,
                    "conditions": dict(cond),
                    "constraint_ids": [c.id for c in cs],
                    "status": "INFEASIBLE" if len(hard) >= 2
                              else "SOFT_CONFLICT",
                    "gap_si": lo - hi,
                    "feasible_lo_si": lo, "feasible_hi_si": hi,
                    "detail": f"intersection empty by {lo-hi:.6g} SI; "
                              "no value satisfies all constraints"})
        return {"conflicts": out, "unknown_or_invalid_ids": unknown}

    def to_dict(self):
        return {"schema_version": SCHEMA_VERSION,
                "constraints": [c.to_dict() for c in self.by_id.values()]}


# ------------------------------------------------------------ propagation
def _derived(cid, level, qty, unit, comp, value, deps, conf, detail):
    return Constraint(
        id=cid, level=level, quantity=qty, unit=unit, kind="hard",
        comparator=comp, value=value, source="constraint_engine propagation",
        authority="derived", confidence=conf, dependencies=list(deps),
        provenance=detail,
        verification={"method": "analytic propagation",
                      "status": "DERIVED_NOT_MEASURED"})


def propagate_adc_chain(sndr_db=None, vin_pk_v=None, bw_hz=None,
                        other_noise_vrms=None, ota_share_frac=None,
                        flicker_corner_hz=None, white_density_v_sqrt_hz=None,
                        f_low_hz=None, current_wl_um2=None,
                        current_integrated_noise_vrms=None,
                        area_budget_um2=None, confidence=None,
                        conditions=None):
    """ADC SNDR -> noise -> OTA flicker -> geometry -> area.

    Models (stated, not hidden):
      signal rms = Vin_pk/sqrt(2); total noise = sig_rms/10^(SNDR/20)
      OTA budget: RSS remainder after other_noise, or ota_share of total
      flicker+white integrated: en_w^2*[(fh-fl) + fc*ln(fh/fl)]
      flicker PSD ~ 1/(W*L): to cut integrated noise voltage by r,
        W*L must scale by r^2 (white part does NOT scale this way;
        applied only when caller asserts flicker-dominated via
        current_integrated_noise being the flicker component).
    Any missing/NaN input -> that stage and downstream = UNKNOWN with
    the missing inputs named. Returns dict with derived Constraint
    objects, quantities, status OK|INFEASIBLE|ABSTAIN, defects.
    """
    inputs = dict(sndr_db=sndr_db, vin_pk_v=vin_pk_v, bw_hz=bw_hz,
                  other_noise_vrms=other_noise_vrms,
                  ota_share_frac=ota_share_frac,
                  flicker_corner_hz=flicker_corner_hz,
                  white_density_v_sqrt_hz=white_density_v_sqrt_hz,
                  f_low_hz=f_low_hz, current_wl_um2=current_wl_um2,
                  current_integrated_noise_vrms=
                  current_integrated_noise_vrms,
                  area_budget_um2=area_budget_um2)
    bad = [k for k, v in inputs.items()
           if v is not None and not _finite(v)]
    q, derived, defects, missing = {}, [], [], []
    if bad:
        defects.append(f"non-finite inputs {bad}; abstaining")
        return {"status": "ABSTAIN", "quantities": q, "derived": [],
                "defects": defects, "missing": bad}
    cond = conditions or {}

    def need(*names):
        m = [n for n in names if inputs[n] is None]
        missing.extend(m)
        return not m

    # stage 1: SNDR -> total noise
    if not need("sndr_db", "vin_pk_v"):
        return {"status": "ABSTAIN", "quantities": q, "derived": derived,
                "defects": defects, "missing": sorted(set(missing)),
                "detail": "SNDR/Vin UNKNOWN: noise budget not invented"}
    sig_rms = vin_pk_v / math.sqrt(2.0)
    total_noise = sig_rms / 10.0 ** (sndr_db / 20.0)
    q.update(signal_rms_v=sig_rms, total_noise_budget_vrms=total_noise)
    c1 = _derived("DER-NOISE-TOTAL", "system", "adc_input_noise", "uV",
                  "<=", total_noise * 1e6, ["SPEC-SNDR"], confidence,
                  f"SNDR {sndr_db} dB at Vin {vin_pk_v} Vpk")
    c1.conditions = dict(cond)
    derived.append(c1)

    # stage 2: OTA allocation (RSS remainder preferred; share fallback)
    ota_budget = None
    if other_noise_vrms is not None:
        if other_noise_vrms >= total_noise:
            defects.append(
                f"INFEASIBLE: other noise {other_noise_vrms:.4g} Vrms "
                f">= total budget {total_noise:.4g} Vrms "
                f"(excess {other_noise_vrms-total_noise:.4g}); OTA budget "
                "would be imaginary -- spec or other contributors must move")
            return {"status": "INFEASIBLE", "quantities": q,
                    "derived": derived, "defects": defects, "missing": []}
        ota_budget = math.sqrt(total_noise**2 - other_noise_vrms**2)
        q["ota_budget_basis"] = "RSS remainder"
    elif ota_share_frac is not None:
        if not 0 < ota_share_frac <= 1:
            defects.append(f"ota_share_frac {ota_share_frac} outside (0,1]")
            return {"status": "ABSTAIN", "quantities": q,
                    "derived": derived, "defects": defects, "missing": []}
        ota_budget = ota_share_frac * total_noise
        q["ota_budget_basis"] = "share of total (not RSS-verified)"
    else:
        missing += ["other_noise_vrms or ota_share_frac"]
        return {"status": "ABSTAIN", "quantities": q, "derived": derived,
                "defects": defects, "missing": sorted(set(missing)),
                "detail": "OTA allocation UNKNOWN"}
    q["ota_noise_budget_vrms"] = ota_budget
    derived.append(_derived("DER-NOISE-OTA", "circuit", "ota_input_noise",
                            "uV", "<=", ota_budget * 1e6,
                            ["DER-NOISE-TOTAL"], confidence,
                            q["ota_budget_basis"]))

    # stage 3: flicker/white integrated noise vs OTA budget
    integrated = None
    if need("white_density_v_sqrt_hz", "flicker_corner_hz", "bw_hz",
            "f_low_hz"):
        if f_low_hz <= 0 or bw_hz <= f_low_hz:
            defects.append("need 0 < f_low < bw for 1/f integration")
            return {"status": "ABSTAIN", "quantities": q,
                    "derived": derived, "defects": defects, "missing": []}
        var = white_density_v_sqrt_hz**2 * (
            (bw_hz - f_low_hz)
            + flicker_corner_hz * math.log(bw_hz / f_low_hz))
        integrated = math.sqrt(var)
        q["integrated_noise_vrms_model"] = integrated
        q["noise_margin_ratio"] = ota_budget / integrated \
            if integrated else None
        # required white density (at same fc) and required fc (same en_w)
        denom = (bw_hz - f_low_hz) + flicker_corner_hz * math.log(
            bw_hz / f_low_hz)
        q["required_white_density_v_sqrt_hz"] = ota_budget / math.sqrt(denom)
        ln_term = math.log(bw_hz / f_low_hz)
        fc_req = ((ota_budget / white_density_v_sqrt_hz) ** 2
                  - (bw_hz - f_low_hz)) / ln_term
        q["required_flicker_corner_hz"] = fc_req
        if fc_req < 0:
            defects.append(
                "INFEASIBLE by flicker reduction alone: white noise alone "
                f"({white_density_v_sqrt_hz*math.sqrt(bw_hz-f_low_hz):.4g} "
                f"Vrms) exceeds OTA budget {ota_budget:.4g} Vrms; gm/power "
                "or chopping/PGA architecture must move, not just W*L")
    else:
        q["integrated_noise_vrms_model"] = None

    # stage 4: geometry scaling from a measured/modelled current point
    ref_noise = current_integrated_noise_vrms \
        if current_integrated_noise_vrms is not None else integrated
    if ref_noise is not None and current_wl_um2 is not None:
        ratio = ref_noise / ota_budget
        wl_req = current_wl_um2 * ratio**2 if ratio > 1 else current_wl_um2
        q.update(noise_ratio_current_over_budget=ratio,
                 wl_scale_factor=max(ratio**2, 1.0),
                 required_wl_um2=wl_req)
        derived.append(_derived(
            "DER-GEOM-WL", "device", "input_pair_wl", "um2", ">=", wl_req,
            ["DER-NOISE-OTA"], confidence,
            "flicker PSD ~1/(WL); valid only if flicker-dominated -- "
            "caller must assert; white-noise part does not scale so"))
        # stage 5: area conflict
        if area_budget_um2 is not None:
            q["area_budget_um2"] = area_budget_um2
            q["area_margin_um2"] = area_budget_um2 - wl_req
            if wl_req > area_budget_um2:
                defects.append(
                    f"AREA CONFLICT: required input-pair W*L {wl_req:.4g} "
                    f"um2 exceeds area budget {area_budget_um2:.4g} um2 "
                    f"by {wl_req-area_budget_um2:.4g} um2 "
                    f"({wl_req/area_budget_um2:.3f}x); options: chopping, "
                    "PGA gain ahead of OTA, relaxed SNDR (owner gate), "
                    "larger keepout (owner gate) -- not silently absorbed")
                return {"status": "INFEASIBLE", "quantities": q,
                        "derived": derived, "defects": defects,
                        "missing": sorted(set(missing))}
        else:
            missing.append("area_budget_um2")
    else:
        missing += [n for n in ("current_wl_um2",
                                "current_integrated_noise_vrms or "
                                "white/flicker model")
                    if (current_wl_um2 is None and "wl" in n) or
                    (ref_noise is None and "noise" in n)]

    status = "INFEASIBLE" if any(d.startswith("INFEASIBLE")
                                 for d in defects) else \
        "ABSTAIN" if missing else "OK"
    return {"status": status, "quantities": q, "derived": derived,
            "defects": defects, "missing": sorted(set(missing))}
