"""Offline10-C: corrected O1 area ledger, honest O2/reserve, comparator
kickback contract evaluator (UNREGISTERED). Offline arithmetic only.
0 live/ngspice/MC/builds, no push, no registry/production/state mutation.
NO FIT CLAIM, NO ADOPTION CLAIM. F5 preferred research, candB fallback,
adoption/architecture/freeze HOLD; fnoicor=1, 20mV, REG C05 MC FAIL retained.
Labels [M] file-verified [E] estimate [P] proposal [S] synthetic [U] unknown.
Units k um^2 (kum2) unless stated. Anchors cited, not re-derived: offline2
R0 rows, offline8 gap, offline9 O1/O2 + kickback ceiling, REGISTRY_GAPS
GAP-CMP-04, AFE_AREA_REDUCTION O1/O2.

CORRECTION (the point): a saving may be subtracted from a baseline only
for content that baseline actually contains. Every quantity here carries
a LEVEL (subtotal row vs routed total) and an inclusion flag vs R0.
Unknown inclusion -> ABSTAIN, never a default. Routing relief is a
bracket [fixed-absolute, scales-with-subtotal], never silently x1.25.
"""
import math
from dataclasses import dataclass

# ---------------- 1. Auditable area ledger --------------------------------
KEEPOUT, RESERVE = 330.0, 297.0          # kum2 [M frame]/[P 10% reserve]
ROUTING_FRAC = 0.25                      # [E] nominal, of subtotal
# R0 nominal rows [offline2/offline8]: name, kum2, label. Bias row separate:
# its contents (resistor pair? REG increment?) are the unsigned D1/D2 items.
CORE_ROWS = (("bandgap+reference", 75.0, "U"), ("decap", 24.0, "E"),
             ("Int1 cap array x3", 72.072, "M"), ("Int2 cap array x3", 27.0, "E"),
             ("OTA x6", 73.437, "E"), ("comparator x3", 15.0, "U"),
             ("switches+level shifters x3", 20.0, "E"))
BIAS_ROW_NOM, BIAS_ROW_RANGE = 11.0, (2.0, 20.0)   # [E], contents [U]
CORE_SUB = sum(v for _, v, _ in CORE_ROWS)          # 306.509
R0_SUB = CORE_SUB + BIAS_ROW_NOM                    # 317.509
R0_TOTAL = R0_SUB * (1 + ROUTING_FRAC)              # 396.886
REG_GATE_UM2 = 633.0                                # [M] once, shared
REG_LAYOUT = (REG_GATE_UM2 * 2.5 / 1000, REG_GATE_UM2 * 4.0 / 1000)  # 1.5825-2.532 [E]
PAIR = {"1k": (4.0, 8.0), "350": (25.0, 50.0)}      # Rnb/Rpb pair layout [E]
DUMMY_POOL = 50.8                                   # Int1 dummy overhead 3ch [E]
O2_GEOM = 11.04                                     # adjacency geometry [S offline9]

@dataclass(frozen=True)
class Entry:
    """One ledger line. level: 'subtotal'|'total'. in_r0: True/False/None[U]."""
    name: str; kum2: float; level: str; label: str; in_r0: object; source: str
    def __post_init__(self):
        if self.level not in ("subtotal", "total"):
            raise ValueError(f"bad level {self.level!r}")
        if self.in_r0 not in (True, False, None):
            raise ValueError("in_r0 must be True/False/None")
        if not math.isfinite(self.kum2):
            raise ValueError("non-finite area")

def relief_bracket(subtotal_relief):
    """Total-level relief bracket for a subtotal relief [S]: routing fixed
    in absolute kum2 (relief x1.0) .. routing scales at 25% (x1.25).
    Which end is real is [U] until layout; quoting one end alone was a
    prior-slice silent assumption (offline9 quoted x1.25 only)."""
    lo, hi = subtotal_relief, subtotal_relief * (1 + ROUTING_FRAC)
    return [round(min(lo, hi), 2), round(max(lo, hi), 2)]

def o1_vs_r0(pair_kum2, reg_kum2, pair_in_r0, reg_in_r0):
    """Corrected O1 accounting vs R0 (subtotal level).
    R0 bias row = B_other + pair_in*P + reg_in*R  (definition of the flags)
    REG physical  = CORE + B_other + R
    => relief vs R0 = pair_in*P - (1-reg_in)*R.
    Claimed (uncorrected) relief P-R overstates by phantom =
    (1-pair_in)*P - reg_in*R. Unknown flag -> ABSTAIN (no booking)."""
    if pair_in_r0 is None or reg_in_r0 is None:
        return {"verdict": "ABSTAIN", "relief_subtotal_kum2": None,
                "reason": "D1/D2 inclusion unsigned [U]; booking would "
                          "assume the very content in dispute"}
    relief = (pair_kum2 if pair_in_r0 else 0.0) - (0.0 if reg_in_r0 else reg_kum2)
    claimed = pair_kum2 - reg_kum2
    b_other = BIAS_ROW_NOM - (pair_kum2 if pair_in_r0 else 0.0) \
        - (reg_kum2 if reg_in_r0 else 0.0)
    return {"verdict": "OK", "relief_subtotal_kum2": round(relief, 3),
            "relief_total_bracket_kum2_S": relief_bracket(relief),
            "claimed_relief_P_minus_R_kum2": round(claimed, 3),
            "phantom_credit_kum2": round(claimed - relief, 3),
            "implied_B_other_nominal_kum2": round(b_other, 3),
            "feasible_nominal": b_other >= 0,
            "feasible_any_row_in_range": BIAS_ROW_RANGE[1]
                - (pair_kum2 if pair_in_r0 else 0.0)
                - (reg_kum2 if reg_in_r0 else 0.0) >= 0,
            "hybrid_nonphysical": bool(pair_in_r0 and reg_in_r0),
            "bookable": False,
            "gate": "signed D1/D2 + REG adoption (HOLD, MC FAIL retained)"}

def o1_table():
    out = {}
    for kind, (plo, phi) in PAIR.items():
        for pin in (True, False):
            for rin in (False, True):
                cells = [o1_vs_r0(p, r, pin, rin)
                         for p in (plo, phi) for r in REG_LAYOUT]
                key = f"{kind}_pair{'IN' if pin else 'OUT'}_reg{'IN' if rin else 'OUT'}"
                out[key] = {
                    "relief_subtotal_range_kum2": [min(c["relief_subtotal_kum2"] for c in cells),
                                                   max(c["relief_subtotal_kum2"] for c in cells)],
                    "phantom_credit_range_kum2": [min(c["phantom_credit_kum2"] for c in cells),
                                                  max(c["phantom_credit_kum2"] for c in cells)],
                    "feasible_nominal_all": all(c["feasible_nominal"] for c in cells),
                    "feasible_any_row_all": all(c["feasible_any_row_in_range"] for c in cells),
                    "hybrid_nonphysical": cells[0]["hybrid_nonphysical"]}
    out["unsigned_flags"] = o1_vs_r0(6.0, 2.0, None, False)
    out["reg_absolute_total_if_pair_out_kum2"] = [
        round((R0_SUB + r) * 1.25, 2) for r in REG_LAYOUT]  # 398.86-400.05
    out["core_alone_routed_kum2"] = round(CORE_SUB * 1.25, 2)  # 383.14 > keepout
    out["note"] = ("350 pair-IN is infeasible at every row value in [2,20] "
                   "(child > parent container): the 350 branch cannot be "
                   "booked vs R0 at all; it needs a restated baseline, and "
                   "the REG absolute total (~399) is then unchanged because "
                   "R0 never contained the pair. Delta-vs-physical-F5 "
                   "(P-R) is real arithmetic but is NOT relief vs R0/keepout "
                   "unless pair_in_r0. Prior offline2 baseline_variants + "
                   "offline3 draft D2 also added subtotal deltas to the "
                   "routed total without the routing bracket: e.g. 350-out "
                   "total stated 421.9-446.9, corrected bracket "
                   "[421.89..428.14]-[446.89..459.39] (fixed..scaling).")
    return out

def restated_baseline_totals():
    """Physical-baseline totals under pair-OUT reading (B_other = row 11):
    total bracket = subtotal + routing fixed(79.38) .. x1.25 [S]."""
    routing_abs = R0_SUB * ROUTING_FRAC
    def bracket(sub): return [round(sub + routing_abs, 2), round(sub * 1.25, 2)]
    out = {"R0_as_defined_total_kum2": round(R0_TOTAL, 2)}
    for kind, (plo, phi) in PAIR.items():
        out[f"F5_{kind}_pair_out_total_bracket"] = [bracket(R0_SUB + plo),
                                                    bracket(R0_SUB + phi)]
    out["REG_pair_out_total_bracket"] = [bracket(R0_SUB + REG_LAYOUT[0]),
                                         bracket(R0_SUB + REG_LAYOUT[1])]
    out["gap_keepout_kum2"] = round(R0_TOTAL - KEEPOUT, 2)    # 66.89
    out["gap_reserve_kum2"] = round(R0_TOTAL - RESERVE, 2)    # 99.89
    return out

def o2_and_reserve():
    """O2 honestly: subtotal pool -> total relief bracket -> residuals vs
    BOTH keepout and reserve. Required subtotal cut depends on routing
    model: scaling 53.51/79.91, fixed 66.89/99.89."""
    req = {"keepout": [round((R0_TOTAL - KEEPOUT) / 1.25, 2),
                       round(R0_TOTAL - KEEPOUT, 2)],
           "reserve": [round((R0_TOTAL - RESERVE) / 1.25, 2),
                       round(R0_TOTAL - RESERVE, 2)]}
    cases = {}
    for name, sub in (("geometry_adjacency_a", O2_GEOM), ("pool_25pct", 12.7),
                      ("pool_40pct_needs_b_or_redesign", 20.3),
                      ("pool_50pct_needs_b_or_redesign", 25.4),
                      ("pool_100pct_deletion_REJECTED", DUMMY_POOL)):
        rel = relief_bracket(sub)
        cases[name] = {"subtotal_kum2_E_S": sub,
                       "total_relief_bracket_kum2_S": rel,
                       "residual_gap_keepout_kum2_S": [round(66.89 - rel[1], 2),
                                                       round(66.89 - rel[0], 2)],
                       "residual_gap_reserve_kum2_S": [round(99.89 - rel[1], 2),
                                                       round(99.89 - rel[0], 2)],
                       "closes_keepout": rel[1] >= 66.89,
                       "closes_reserve": rel[1] >= 99.89}
    # Only arithmetically-bookable-vs-R0 O1 branch: 1k pair-IN, reg-OUT.
    o1_lo = o1_vs_r0(4.0, REG_LAYOUT[1], True, False)["relief_subtotal_kum2"]
    o1_hi = o1_vs_r0(8.0, REG_LAYOUT[0], True, False)["relief_subtotal_kum2"]
    stack_sub = [round(o1_lo + O2_GEOM, 2), round(o1_hi + O2_GEOM, 2)]
    stack_rel = [stack_sub[0], round(stack_sub[1] * 1.25, 2)]
    return {"required_subtotal_cut_kum2_S": req, "cases": cases,
            "dummy_pool_vs_required": "50.8 < 53.51 (best routing model, "
                "keepout) and << 79.91 (reserve): O2 alone cannot close "
                "either target at any sharing fraction, incl. rejected "
                "100% deletion",
            "stack_O1_1k_bookable_branch_plus_O2_geometry": {
                "subtotal_relief_kum2": stack_sub,
                "total_relief_bracket_kum2_S": stack_rel,
                "residual_gap_keepout_kum2_S": [round(66.89 - stack_rel[1], 2),
                                                round(66.89 - stack_rel[0], 2)],
                "residual_gap_reserve_kum2_S": [round(99.89 - stack_rel[1], 2),
                                                round(99.89 - stack_rel[0], 2)]},
            "fit_claimed": False,
            "caveat": "[U] rows (bandgap/comparator point estimates, phi/ESD/"
                      "POR no-row items) excluded from every total; residuals "
                      "are pool arithmetic, not fit. Reserve is [P] 10%."}

# ---------------- 2. Comparator kickback evaluator [UNREGISTERED] ----------
# Contract GAP-CMP-04: dV_int2 = Qkick/Cf2. Cf2=1pF [M]; dV_allow=100uV [P]
# provisional allocation (20% of 500uV residual budget; Day-2 residual max
# 84uV F5 [M] cited). Qkick measured: [U]. This evaluator checks contract
# arithmetic on DECLARED inputs only; it cannot pass a comparator.
UNITS = {  # unit -> (dimension, factor to SI)
    "C": ("charge", 1.0), "pC": ("charge", 1e-12), "fC": ("charge", 1e-15),
    "F": ("capacitance", 1.0), "pF": ("capacitance", 1e-12),
    "fF": ("capacitance", 1e-15),
    "V": ("voltage", 1.0), "mV": ("voltage", 1e-3), "uV": ("voltage", 1e-6)}
# Plausibility fences [P] (wide, owner to freeze; NOT specs): SI bounds.
FENCE = {"charge": (0.0, 1e-9), "capacitance": (1e-14, 1e-10),
         "voltage": (1e-6, 1e-2)}
E_CHARGE_C = 1.602176634e-19

def _qty(x, dim, name):
    """(value, unit) -> SI float, or raise ValueError with abstain code.
    Bare numbers are rejected: dimension must be declared (fC vs pC is a
    1000x error class). bool/NaN/inf/str/None rejected."""
    if x is None:
        raise ValueError(f"ABSTAIN:{name}_unknown_U")
    if not (isinstance(x, tuple) and len(x) == 2):
        raise ValueError(f"ABSTAIN:{name}_needs_(value,unit)_tuple")
    v, u = x
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise ValueError(f"ABSTAIN:{name}_non_numeric")
    if not math.isfinite(v):
        raise ValueError(f"ABSTAIN:{name}_nonfinite")
    if u not in UNITS:
        raise ValueError(f"ABSTAIN:{name}_unknown_unit_{u!r}")
    d, f = UNITS[u]
    if d != dim:
        raise ValueError(f"ABSTAIN:{name}_dimension_{d}_not_{dim}")
    si = v * f
    lo, hi = FENCE[dim]
    if not (lo <= abs(si) <= hi) and not (dim == "charge" and si == 0.0):
        raise ValueError(f"ABSTAIN:{name}_outside_plausibility_fence_P")
    return si

def kickback_ceiling(dv_allow=None, cf2=None):
    """Qmax = dv_allow * Cf2. No defaults: budget/cap must be declared."""
    try:
        dv = _qty(dv_allow, "voltage", "dv_allow")
        cf = _qty(cf2, "capacitance", "cf2")
    except ValueError as e:
        return {"verdict": "ABSTAIN", "reason": str(e), "q_max_fC": None}
    if dv <= 0 or cf <= 0:
        return {"verdict": "ABSTAIN", "reason": "ABSTAIN:dv_and_cf_must_be_positive",
                "q_max_fC": None}
    q = dv * cf
    return {"verdict": "OK", "q_max_fC": q / 1e-15,
            "q_max_electrons_S": q / E_CHARGE_C,
            "derivative_dV_dQ_uV_per_fC": 1e-15 / cf * 1e6,
            "status": "UNREGISTERED contract arithmetic; dv_allow [P], "
                      "Cf2 declared by caller, Qkick measured [U]"}

def kickback_evaluate(q_kick=None, cf2=None, dv_allow=None,
                      q_definition=None, context=None, **extra):
    """PASS/FAIL only on declared synthetic/measured inputs vs declared
    budget; ABSTAIN on any [U]/dimension/fence/definition gap. A PASS is
    'declared Q satisfies declared budget', never a product claim:
    context (Vid, clock slope, corner, OTA Zout model, precharge state)
    is [U] here and required for any future measured claim."""
    if extra:
        return {"verdict": "ABSTAIN", "reason": f"ABSTAIN:extra_kwargs_{sorted(extra)}"}
    if q_definition != "single_ended_into_cf2":
        return {"verdict": "ABSTAIN",
                "reason": "ABSTAIN:q_definition_must_be_declared_"
                          "single_ended_into_cf2 (differential conversion [U])"}
    try:
        q = _qty(q_kick, "charge", "q_kick")
        cf = _qty(cf2, "capacitance", "cf2")
        dv = _qty(dv_allow, "voltage", "dv_allow")
    except ValueError as e:
        return {"verdict": "ABSTAIN", "reason": str(e)}
    if cf <= 0 or dv <= 0:
        return {"verdict": "ABSTAIN", "reason": "ABSTAIN:cf_and_dv_positive_required"}
    dv_actual = abs(q) / cf
    return {"verdict": "PASS" if dv_actual <= dv * (1 + 1e-12) else "FAIL",  # 1e-12 rel. numerical tol. only
            "scope": "declared-input contract arithmetic ONLY; not measured "
                     "kickback, not comparator/adoption evidence",
            "dv_actual_uV": dv_actual * 1e6, "dv_allow_uV": dv * 1e6,
            "q_kick_fC_signed": q / 1e-15, "q_max_fC": dv * cf / 1e-15,
            "margin_fC": (dv * cf - abs(q)) / 1e-15,
            "context_declared": context is not None,
            "context_U_for_measured_claim": ["Vid", "clock_slope", "corner",
                "OTA_output_impedance_model", "precharge_state"]}

def kickback_sensitivity():
    """Ceiling vs provisional allocation + Cf2 tolerance scenarios [S]."""
    rows = {}
    for dv_uv in (50, 100, 200, 416, 500):
        r = kickback_ceiling((dv_uv, "uV"), (1.0, "pF"))
        rows[f"dv_{dv_uv}uV"] = round(r["q_max_fC"], 3)
    tol = {f"Cf2_{s}pct": round(kickback_ceiling((100, "uV"),
           (1.0 * (1 + s / 100), "pF"))["q_max_fC"], 3) for s in (-20, -10, 10, 20)}
    return {"q_max_fC_at_Cf2_1pF_S": rows, "q_max_fC_Cf2_tolerance_S": tol,
            "note": "416uV = 500uV residual budget - 84uV Day-2 max [M] if "
                    "ALL headroom were allocated to kickback [S, not an "
                    "allocation]; 100uV [P] is the provisional allocation. "
                    "Cf2 tolerance [U]; scenarios only. 0.1fC ~ 624 electrons."}

def run_all():
    return {"ledger": {"core_subtotal_kum2": round(CORE_SUB, 3),
                       "bias_row_nominal_kum2_E_contents_U": BIAS_ROW_NOM,
                       "r0_subtotal_kum2": round(R0_SUB, 3),
                       "r0_total_kum2": round(R0_TOTAL, 2),
                       "keepout_kum2": KEEPOUT, "reserve_kum2_P": RESERVE,
                       "fit_claimed": False},
            "o1_corrected": o1_table(),
            "restated_baselines": restated_baseline_totals(),
            "o2_reserve": o2_and_reserve(),
            "kickback_ceiling_P100uV_M1pF": kickback_ceiling((100, "uV"), (1.0, "pF")),
            "kickback_sensitivity": kickback_sensitivity(),
            "kickback_measured_q_U": kickback_evaluate(
                None, (1.0, "pF"), (100, "uV"),
                q_definition="single_ended_into_cf2"),
            "fit_claimed": False, "adoption_claimed": False,
            "registered": False,
            "live_spend": {"ngspice": 0, "mc": 0, "builds": 0}}

if __name__ == "__main__":
    import json; print(json.dumps(run_all(), indent=1))
