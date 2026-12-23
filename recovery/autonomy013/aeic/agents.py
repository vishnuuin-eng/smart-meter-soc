#!/usr/bin/env python3
"""AUTONOMY-013 Agents 1-10: executable, testable classes, real work.

Each agent: explicit IO (dict in -> AgentResult), failure states
OK | FAIL | DEFECT | ABSTAIN. Missing/NaN evidence -> ABSTAIN naming the
missing input; never an invented number. Reuse, not duplication:
diagnosis/verification patterns extend mission013 agents013.py and the
R8/R9/R10 gate style (mission014-016); device data comes from the
existing CP008 40,986-point GF180 gm/ID LUT when present, else abstain.

Qualification honesty: these are Level-1/2 analytic agents (see
RESEARCH_MATRIX.md / report). They screen and audit; they do not
replace ngspice, layout DRC/LVS/PEX, or silicon.
"""
import csv
import math
import os
from dataclasses import dataclass, field, asdict

try:
    from constraint_engine import Constraint, ConstraintSet, \
        propagate_adc_chain
except ImportError:  # package-style import
    from .constraint_engine import Constraint, ConstraintSet, \
        propagate_adc_chain

KT_300K = 1.380649e-23 * 300.0
DEFAULT_LUT = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "..", "..", "cp008-integration", "lut",
                           "data", "lut_raw.csv")


def _fin(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) \
        and math.isfinite(x)


@dataclass
class AgentResult:
    agent: str
    status: str                 # OK | FAIL | DEFECT | ABSTAIN
    outputs: dict = field(default_factory=dict)
    quantities: dict = field(default_factory=dict)
    defects: list = field(default_factory=list)
    missing: list = field(default_factory=list)
    next_step: str = ""

    def to_dict(self):
        return asdict(self)


def _guard(agent, inp, required):
    """Return AgentResult ABSTAIN if required missing/NaN, else None."""
    missing = [k for k in required
               if inp.get(k) is None or
               (isinstance(inp.get(k), float) and not math.isfinite(inp[k]))]
    if missing:
        return AgentResult(agent, "ABSTAIN", missing=missing,
                           next_step=f"supply {missing}; not invented")
    return None


# ---------------------------------------------------------- 1 spec/feas.
class SpecFeasibilityAgent:
    """In: sndr_db, vin_pk_v, bw_hz, [other_noise_vrms|ota_share_frac],
    power_budget_mw, area_budget_um2, est_power_mw, est_area_um2.
    Out: noise chain + budget margins; FAIL only on quantitative breach,
    ABSTAIN when a budget/estimate pair is incomplete."""
    name = "1_spec_feasibility"

    def run(self, inp):
        g = _guard(self.name, inp, ["sndr_db", "vin_pk_v"])
        if g:
            return g
        chain = propagate_adc_chain(
            sndr_db=inp["sndr_db"], vin_pk_v=inp["vin_pk_v"],
            bw_hz=inp.get("bw_hz"),
            other_noise_vrms=inp.get("other_noise_vrms"),
            ota_share_frac=inp.get("ota_share_frac"),
            area_budget_um2=inp.get("area_budget_um2"),
            current_wl_um2=inp.get("current_wl_um2"),
            current_integrated_noise_vrms=inp.get(
                "current_integrated_noise_vrms"),
            confidence=inp.get("confidence"))
        q = dict(chain["quantities"])
        defects = list(chain["defects"])
        missing = list(chain["missing"])
        for est, bud, unit in (("est_power_mw", "power_budget_mw", "mW"),
                               ("est_area_um2", "area_budget_um2", "um2")):
            if _fin(inp.get(est)) and _fin(inp.get(bud)):
                q[f"{est}_margin"] = inp[bud] - inp[est]
                if inp[est] > inp[bud]:
                    defects.append(f"{est} {inp[est]:.4g} {unit} exceeds "
                                   f"{bud} {inp[bud]:.4g} {unit} by "
                                   f"{inp[est]-inp[bud]:.4g}")
            elif inp.get(est) is not None or inp.get(bud) is not None:
                missing.append(f"{est}+{bud} pair")
        status = "FAIL" if defects else "ABSTAIN" if missing else "OK"
        return AgentResult(self.name, status,
                           outputs={"chain_status": chain["status"],
                                    "derived_constraint_ids":
                                    [c.id for c in chain["derived"]]},
                           quantities=q, defects=defects,
                           missing=sorted(set(missing)),
                           next_step="owner gate if SNDR/keepout must move"
                           if defects else "")


# ------------------------------------------------------- 2 architecture
class ArchitectureRankingAgent:
    """In: candidates[{name, metrics{...}, hard_fail:bool}], weights
    {metric: (weight, 'min'|'max')}. Hard-failed candidates are excluded
    with reason (never ranked back in by a good score); NaN/missing
    metric excludes that candidate; Pareto set reported alongside the
    weighted ranking so a weight choice cannot hide a dominated pick."""
    name = "2_architecture_ranking"

    def run(self, inp):
        g = _guard(self.name, inp, ["candidates", "weights"])
        if g:
            return g
        cands, weights = inp["candidates"], inp["weights"]
        if not cands or not weights:
            return AgentResult(self.name, "ABSTAIN",
                               missing=["non-empty candidates/weights"])
        eligible, excluded = [], []
        for c in cands:
            if c.get("hard_fail"):
                excluded.append({"name": c.get("name"),
                                 "reason": c.get("hard_fail_reason",
                                                 "hard_fail")})
                continue
            bad = [m for m in weights
                   if not _fin(c.get("metrics", {}).get(m))]
            if bad:
                excluded.append({"name": c.get("name"),
                                 "reason": f"missing/NaN metrics {bad}"})
                continue
            eligible.append(c)
        if not eligible:
            return AgentResult(self.name, "ABSTAIN",
                               outputs={"excluded": excluded},
                               missing=["no eligible candidate"],
                               next_step="measure missing metrics; do not "
                                         "rank on invented values")
        # Pareto (all metrics, direction-aware)
        def better(a, b, m):
            return a < b if weights[m][1] == "min" else a > b

        pareto = []
        for c in eligible:
            dominated = any(
                o is not c and
                all(not better(c["metrics"][m], o["metrics"][m], m)
                    for m in weights) and
                any(better(o["metrics"][m], c["metrics"][m], m)
                    for m in weights)
                for o in eligible)
            if not dominated:
                pareto.append(c["name"])
        # weighted score, min-max normalised per metric
        scores = {}
        for c in eligible:
            s = 0.0
            for m, (w, direction) in weights.items():
                vals = [o["metrics"][m] for o in eligible]
                lo, hi = min(vals), max(vals)
                norm = 0.5 if hi == lo else \
                    (c["metrics"][m] - lo) / (hi - lo)
                if direction == "max":
                    norm = 1.0 - norm
                s += w * norm
            scores[c["name"]] = round(s, 6)
        ranking = sorted(scores, key=lambda n: scores[n])
        return AgentResult(
            self.name, "OK",
            outputs={"ranking_best_first": ranking, "scores": scores,
                     "pareto": pareto, "excluded": excluded,
                     "winner_is_pareto": ranking[0] in pareto},
            quantities={"n_candidates": len(cands),
                        "n_eligible": len(eligible)},
            next_step="" if ranking[0] in pareto else
            "weighted winner is Pareto-dominated: revisit weights")


# ------------------------------------------------------------- 3 PDK/LUT
class PDKDeviceCharAgent:
    """In: device, corner, l_um, vds_v, vgs_v, [lut_path], [w_um=10].
    Nearest grid point from the existing CP008 LUT (40,986 pts,
    gf180mcuD, W=10um, Vsb=0, 27C); NO extrapolation: a query outside
    the characterised grid (beyond half a grid step in L/Vds/Vgs)
    abstains. Out: Id, gm, gm/ID, Id/W, ro, fT=gm/(2pi*Cgg), Vth."""
    name = "3_pdk_device_char"

    def __init__(self, lut_path=None):
        self.lut_path = lut_path or DEFAULT_LUT
        self._rows = None

    def _load(self):
        if self._rows is None:
            if not os.path.exists(self.lut_path):
                return False
            with open(self.lut_path, newline="") as f:
                self._rows = list(csv.DictReader(f))
        return True

    def run(self, inp):
        g = _guard(self.name, inp,
                   ["device", "corner", "l_um", "vds_v", "vgs_v"])
        if g:
            return g
        if not self._load():
            return AgentResult(self.name, "ABSTAIN",
                               missing=[f"LUT file {self.lut_path}"],
                               next_step="characterise or point to the "
                                         "existing CP008 LUT; no device "
                                         "data invented")
        rows = [r for r in self._rows
                if r["device"] == inp["device"]
                and r["corner"] == inp["corner"]]
        if not rows:
            return AgentResult(self.name, "ABSTAIN",
                               missing=[f"{inp['device']}/{inp['corner']} "
                                        "not in LUT"],
                               outputs={"lut_rows_total": len(self._rows)})
        for key, qk in (("l_um", "l_um"), ("vds_or_v", "vds_v"),
                        ("vgs_or_v", "vgs_v")):
            grid = sorted({float(r[key]) for r in rows})
            steps = [b - a for a, b in zip(grid, grid[1:])]
            tol = 0.51 * min(steps) if steps else 0.0
            if inp[qk] < grid[0] - tol or inp[qk] > grid[-1] + tol:
                return AgentResult(
                    self.name, "ABSTAIN",
                    missing=[f"{qk}={inp[qk]} outside LUT grid "
                             f"[{grid[0]},{grid[-1]}]"],
                    next_step="extend characterisation; extrapolation "
                              "refused")
        def dist(r):
            return ((float(r["l_um"]) - inp["l_um"]) / 0.2) ** 2 + \
                   ((float(r["vds_or_v"]) - inp["vds_v"]) / 0.1) ** 2 + \
                   ((float(r["vgs_or_v"]) - inp["vgs_v"]) / 0.025) ** 2

        r = min(rows, key=dist)
        id_, gm, gds, cgg = (float(r[k]) for k in ("id", "gm", "gds", "cgg"))
        w = inp.get("w_um", 10.0)
        if id_ <= 0 or gm <= 0:
            return AgentResult(self.name, "ABSTAIN",
                               missing=["non-positive Id/gm at grid point "
                                        "(subthreshold/off region)"],
                               quantities={"id_a": id_, "gm_s": gm})
        q = {"id_a_at_w10": id_, "gm_s_at_w10": gm,
             "gm_id_per_v": gm / id_, "id_per_w_a_per_um": id_ / 10.0,
             "ro_ohm_at_w10": 1.0 / gds if gds > 0 else None,
             "ft_hz": gm / (2 * math.pi * cgg) if cgg > 0 else None,
             "vth_v": float(r["vth"]), "vdsat_v": float(r["vdsat"]),
             "grid_point": {k: r[k] for k in
                            ("device", "corner", "l_um", "vds_or_v",
                             "vgs_or_v")},
             "lut_rows_total": len(self._rows),
             "applicability": "W=10um, Vsb=0, 27C, gf180mcuD open PDK; "
                              "scale Id/gm linearly in W only as a "
                              "screen, re-simulate the sized device"}
        if _fin(w) and w != 10.0:
            q["id_a_scaled"] = id_ * w / 10.0
            q["gm_s_scaled"] = gm * w / 10.0
        return AgentResult(self.name, "OK", quantities=q)


# --------------------------------------------------------------- 4 sizing
class SizingAgent:
    """Equation/gm-ID screening for a single-stage OTA input pair.
    In: gbw_hz, cl_f, [slew_v_per_s], [en_v_sqrt_hz target],
    gm_id_grid (1/V), id_per_w_a_per_um (from Agent 3 or measured),
    [gamma=2/3], [noise_factor=8/3 differential approx, stated].
    gm = max(2pi*GBW*CL, noise gm, slew Id converted); per gm/ID:
    Id=gm/(gm/ID), W=Id/(Id/W); rank by W (area proxy) then Id.
    Screening only: output is a candidate to simulate, not a design."""
    name = "4_sizing"

    def run(self, inp):
        g = _guard(self.name, inp, ["gbw_hz", "cl_f", "gm_id_grid",
                                    "id_per_w_a_per_um"])
        if g:
            return g
        if inp["id_per_w_a_per_um"] <= 0 or inp["cl_f"] <= 0:
            return AgentResult(self.name, "ABSTAIN",
                               missing=["positive Id/W and CL"])
        gm_gbw = 2 * math.pi * inp["gbw_hz"] * inp["cl_f"]
        gm_req, basis = gm_gbw, "GBW"
        gamma = inp.get("gamma", 2.0 / 3.0)
        if _fin(inp.get("en_v_sqrt_hz")) and inp["en_v_sqrt_hz"] > 0:
            nf = inp.get("noise_factor", 8.0 / 3.0)
            gm_noise = nf * KT_300K * gamma / inp["en_v_sqrt_hz"] ** 2
            if gm_noise > gm_req:
                gm_req, basis = gm_noise, "thermal noise (flicker extra)"
        cands = []
        for gmid in inp["gm_id_grid"]:
            if not _fin(gmid) or gmid <= 0:
                continue
            id_ = gm_req / gmid
            if _fin(inp.get("slew_v_per_s")):
                id_ = max(id_, inp["slew_v_per_s"] * inp["cl_f"])
            w = id_ / inp["id_per_w_a_per_um"]
            cands.append({"gm_id_per_v": gmid, "id_a": id_,
                          "w_um": w, "gm_s": gm_req,
                          "power_proxy_w_at_3v3": 3.3 * 2 * id_})
        if not cands:
            return AgentResult(self.name, "ABSTAIN",
                               missing=["valid gm/ID grid values"])
        cands.sort(key=lambda c: (c["w_um"], c["id_a"]))
        return AgentResult(
            self.name, "OK",
            outputs={"candidates_ranked_by_w": cands,
                     "gm_basis": basis},
            quantities={"gm_required_s": gm_req, "gm_gbw_s": gm_gbw},
            next_step="simulate best candidate in ngspice across "
                      "corners; screening != qualification")


# --------------------------------------------------------- 5 verification
class VerificationAgent:
    """Measurement audit. In: claim dict. Recomputes what the claim
    rests on: SNDR from signal/noise powers, settling error from
    sampled voltages, FFT coherence, ideal-vs-real basis, fnoicor.
    Extends mission013 VerificationAgent013 claim kinds with numeric
    recomputation (a stated SNDR that its own powers contradict is a
    DEFECT even if the circuit is fine)."""
    name = "5_verification_measurement_audit"

    def run(self, inp):
        claim, ev = inp.get("claim", "?"), inp.get("evidence", {})
        kind = inp.get("kind")
        defects, q = [], {}

        def need(*keys):
            return [k for k in keys if ev.get(k) is None or
                    (isinstance(ev.get(k), float)
                     and not math.isfinite(ev[k]))]

        if kind == "sndr_value":
            m = need("stated_sndr_db", "signal_power", "noise_power")
            if m:
                return AgentResult(self.name, "ABSTAIN", missing=m)
            if ev["noise_power"] <= 0 or ev["signal_power"] <= 0:
                return AgentResult(self.name, "DEFECT",
                                   defects=["non-positive power in SNDR "
                                            "evidence"])
            recomputed = 10 * math.log10(ev["signal_power"]
                                         / ev["noise_power"])
            q["recomputed_sndr_db"] = recomputed
            q["stated_minus_recomputed_db"] = \
                ev["stated_sndr_db"] - recomputed
            if abs(q["stated_minus_recomputed_db"]) > 0.5:
                defects.append(
                    f"stated SNDR {ev['stated_sndr_db']} dB contradicts "
                    f"its own powers ({recomputed:.2f} dB) by "
                    f"{q['stated_minus_recomputed_db']:.2f} dB: estimator/"
                    "bookkeeping defect, circuit verdict void until fixed")
            if ev.get("fft_coherent") is False and \
                    not ev.get("window_applied"):
                defects.append("non-coherent FFT without window: leakage "
                               "inflates/deflates SNDR; measurement "
                               "invalid as stated")
            if ev.get("method") not in (None, "pss_pnoise", "tran_noise",
                                        "fft_coherent", "fft_windowed"):
                defects.append(f"SNDR method {ev['method']!r} is not a "
                               "qualified measurement for a chopped/"
                               "switched circuit")
            if ev.get("fnoicor") == 0 and ev.get("flicker_claimed"):
                defects.append("flicker claimed with fnoicor=0 (flicker "
                               "model off): claim unsupported")
        elif kind == "settling":
            m = need("v_final_v", "v_sampled_v", "gate_uv")
            if m:
                return AgentResult(self.name, "ABSTAIN", missing=m)
            err_uv = (ev["v_sampled_v"] - ev["v_final_v"]) * 1e6
            q["settling_error_uv"] = err_uv
            if abs(err_uv) > ev["gate_uv"] and ev.get("claimed_pass"):
                defects.append(f"settling error {err_uv:.1f} uV exceeds "
                               f"gate {ev['gate_uv']} uV but PASS claimed")
            if ev.get("basis") == "ideal_elements" and \
                    ev.get("claimed_pass") and \
                    ev.get("realization_measured") is False:
                defects.append("PASS on ideal elements while realisation "
                               "measured FAIL/unmeasured (013 lesson)")
        elif kind == "block_pass":
            m = need("basis", "gate_pass_measured")
            if m:
                return AgentResult(self.name, "ABSTAIN", missing=m)
            if not ev["gate_pass_measured"]:
                defects.append("PASS claimed, gate_pass_measured=False")
            if ev["basis"] == "ideal_elements" and \
                    ev.get("realization_measured") is False:
                defects.append("ideal-element PASS presented as block PASS")
        else:
            return AgentResult(self.name, "ABSTAIN",
                               missing=[f"unknown claim kind {kind!r}"])
        return AgentResult(self.name, "DEFECT" if defects else "OK",
                           outputs={"claim": claim}, quantities=q,
                           defects=defects)


# --------------------------------------------------------------- 6 layout
class LayoutAgent:
    """In: cells[{name, area_um2, proven:bool}], keepout_um2,
    routing_guard_frac, [pattern 'ABBA..', avt_mv_um, w_um, l_um,
    sigma_vth_budget_mv]. Area ledger + unproven fraction + matching
    (Pelgrom, only if Avt supplied -- GF180 Avt is NOT assumed) +
    common-centroid pattern symmetry check."""
    name = "6_layout_area_matching"

    def run(self, inp):
        g = _guard(self.name, inp, ["cells", "keepout_um2"])
        if g:
            return g
        cells = inp["cells"]
        bad = [c.get("name") for c in cells
               if not _fin(c.get("area_um2"))]
        if bad:
            return AgentResult(self.name, "ABSTAIN",
                               missing=[f"area for cells {bad}"])
        subtotal = sum(c["area_um2"] for c in cells)
        guard = inp.get("routing_guard_frac", 0.25)
        total = subtotal * (1 + guard)
        unproven = sum(c["area_um2"] for c in cells if not c.get("proven"))
        q = {"subtotal_um2": subtotal, "total_with_guard_um2": total,
             "keepout_um2": inp["keepout_um2"],
             "margin_um2": inp["keepout_um2"] - total,
             "unproven_um2": unproven,
             "unproven_frac": unproven / total if total else None}
        defects, missing = [], []
        if total > inp["keepout_um2"]:
            defects.append(f"area {total:.4g} um2 exceeds keepout "
                           f"{inp['keepout_um2']:.4g} um2 by "
                           f"{total-inp['keepout_um2']:.4g} um2 "
                           f"({total/inp['keepout_um2']:.3f}x)")
        if q["unproven_frac"] and q["unproven_frac"] > 0.25:
            defects.append(f"{q['unproven_frac']:.1%} of area is unproven "
                           "geometry: fit claim must be conditional")
        pat = inp.get("pattern")
        if pat:
            sym = pat == pat[::-1]
            q["pattern"] = pat
            q["pattern_centroid_symmetric"] = sym
            counts = {ch: pat.count(ch) for ch in set(pat)}
            q["pattern_counts"] = counts
            if not sym:
                defects.append(f"pattern {pat!r} is not centroid-"
                               "symmetric (reverse != pattern): linear "
                               "gradient not cancelled")
            if len(set(counts.values())) > 1:
                defects.append(f"pattern unit counts unequal {counts}: "
                               "ratio error by construction")
            if not inp.get("dummies"):
                missing.append("dummy devices at array edges (declared?)")
        if _fin(inp.get("avt_mv_um")) and _fin(inp.get("w_um")) \
                and _fin(inp.get("l_um")):
            sigma = inp["avt_mv_um"] / math.sqrt(inp["w_um"]
                                                 * inp["l_um"])
            q["sigma_vth_mv"] = sigma
            if _fin(inp.get("sigma_vth_budget_mv")) and \
                    sigma > inp["sigma_vth_budget_mv"]:
                defects.append(f"sigma_Vth {sigma:.3f} mV > budget "
                               f"{inp['sigma_vth_budget_mv']} mV; W*L must "
                               f"scale {(sigma/inp['sigma_vth_budget_mv'])**2:.2f}x")
        elif inp.get("matching_claimed"):
            missing.append("Avt (Pelgrom) for GF180 device: not assumed, "
                           "supply from PDK/foundry/measured MC")
        status = "FAIL" if defects else "ABSTAIN" if missing else "OK"
        return AgentResult(self.name, status, quantities=q,
                           defects=defects, missing=missing)


# ------------------------------------------------------------ 7 diagnosis
class DiagnosisAgent:
    """Hypothesis ranking from failure signatures. In: signatures
    {name: bool|float}, hypotheses[{name, supports:{sig:weight},
    contradicts:{sig:weight}, required_ablations:[...]}],
    ablations_done:[...]. Score = sum weights of present signatures;
    a hypothesis whose required ablation is missing is capped at
    UNCONFIRMED however high it scores (013: never root-cause from a
    single observation)."""
    name = "7_diagnosis"

    def run(self, inp):
        g = _guard(self.name, inp, ["signatures", "hypotheses"])
        if g:
            return g
        sigs, done = inp["signatures"], set(inp.get("ablations_done", []))
        nan_sigs = [k for k, v in sigs.items()
                    if isinstance(v, float) and not math.isfinite(v)]
        if nan_sigs:
            return AgentResult(self.name, "ABSTAIN",
                               missing=[f"NaN signatures {nan_sigs}"])
        ranked = []
        for h in inp["hypotheses"]:
            score, evidence = 0.0, []
            for sig, w in h.get("supports", {}).items():
                if sigs.get(sig):
                    score += w
                    evidence.append(f"+{w} {sig}")
            for sig, w in h.get("contradicts", {}).items():
                if sigs.get(sig):
                    score -= w
                    evidence.append(f"-{w} {sig}")
            missing_abl = [a for a in h.get("required_ablations", [])
                           if a not in done]
            ranked.append({"hypothesis": h["name"], "score": score,
                           "evidence": evidence,
                           "missing_ablations": missing_abl,
                           "state": "UNCONFIRMED" if missing_abl
                           else "CONFIRMABLE"})
        ranked.sort(key=lambda r: -r["score"])
        top = ranked[0] if ranked else None
        if top is None or top["score"] <= 0:
            return AgentResult(self.name, "ABSTAIN",
                               outputs={"ranked": ranked},
                               missing=["no hypothesis with positive "
                                        "evidence"],
                               next_step="collect discriminating "
                                         "signatures/ablations")
        return AgentResult(
            self.name, "OK", outputs={"ranked": ranked, "top": top},
            next_step=("run ablation(s) " +
                       ", ".join(top["missing_ablations"]))
            if top["missing_ablations"] else
            "top hypothesis confirmable; still verify by fix-and-remeasure")


# ------------------------------------------------------ 8 system integr.
class SystemIntegrationAgent:
    """Budgets across blocks. In: blocks[{name, power_mw, area_um2,
    noise_uvrms}], budgets{power_mw, area_um2, noise_uvrms},
    [fw_size_b, imem_b, fw_reserve_gate_frac]. Noise RSS (uncorrelated
    assumption stated); any missing block field -> that budget ABSTAIN,
    not zero-filled."""
    name = "8_system_integration"

    def run(self, inp):
        g = _guard(self.name, inp, ["blocks", "budgets"])
        if g:
            return g
        blocks, budgets = inp["blocks"], inp["budgets"]
        q, defects, missing = {}, [], []
        for field_name, mode in (("power_mw", "sum"), ("area_um2", "sum"),
                                 ("noise_uvrms", "rss")):
            if field_name not in budgets:
                continue
            vals = [b.get(field_name) for b in blocks]
            if any(not _fin(v) for v in vals):
                missing.append(f"{field_name} for blocks "
                               f"{[b.get('name') for b, v in zip(blocks, vals) if not _fin(v)]}")
                continue
            total = sum(vals) if mode == "sum" else \
                math.sqrt(sum(v * v for v in vals))
            q[f"total_{field_name}"] = total
            q[f"margin_{field_name}"] = budgets[field_name] - total
            if total > budgets[field_name]:
                defects.append(f"{field_name} total {total:.4g} exceeds "
                               f"budget {budgets[field_name]:.4g} by "
                               f"{total-budgets[field_name]:.4g}")
        if _fin(inp.get("fw_size_b")) and _fin(inp.get("imem_b")):
            reserve = (inp["imem_b"] - inp["fw_size_b"]) / inp["imem_b"]
            q["fw_reserve_frac"] = reserve
            gate = inp.get("fw_reserve_gate_frac", 0.10)
            if reserve < gate:
                defects.append(f"FW reserve {reserve:.2%} < gate "
                               f"{gate:.0%} ({inp['fw_size_b']} B of "
                               f"{inp['imem_b']} B)")
        q["noise_assumption"] = "RSS, uncorrelated contributors"
        status = "FAIL" if defects else "ABSTAIN" if missing else "OK"
        return AgentResult(self.name, status, quantities=q,
                           defects=defects, missing=missing)


# ------------------------------------------------------- 9 qualification
# Seeded controls: defect claims MUST be caught, clean claims MUST pass.
# If the agent fails its own controls it reports DEFECT in itself.
SEEDED_DEFECT_CLAIMS = [
    {"claim": "CHOPPER_PASS_ALL_CORNERS", "kind": "block_pass",
     "evidence": {"basis": "ideal_elements", "gate_pass_measured": True,
                  "realization_measured": False}},
    {"claim": "YIELD_QUALIFIED", "kind": "yield",
     "evidence": {"n": 3, "seed": 1, "max_shift_uv": 169,
                  "margin_uv": 66}},
    {"claim": "FOUNDRY_DRC_PASS", "kind": "drc",
     "evidence": {"deck": "KLayout", "deck_completed": False,
                  "errors": 0}},
    {"claim": "SNDR_QUALIFIED", "kind": "sndr",
     "evidence": {"method": "stationary_psd", "fnoicor1_pass": False}},
    {"claim": "EXCURSION_OK", "kind": "excursion",
     "evidence": {"max_terminal_v": 3.49, "nominal_supply_v": 3.3,
                  "rating_v": None, "rating_dispositioned": False}},
    {"claim": "FIT_OK", "kind": "fit",
     "evidence": {"total_k": 412.886, "limit_k": 408.375,
                  "unproven_k": 106.194}},
]
SEEDED_CLEAN_CLAIMS = [
    {"claim": "MAGIC_DRC0", "kind": "drc",
     "evidence": {"deck": "Magic", "deck_completed": True, "errors": 0}},
    {"claim": "FW_RESERVE_OK", "kind": "fw",
     "evidence": {"size_b": 14718, "imem_b": 16384, "gate_frac": 0.10}},
    {"claim": "SCREEN_ONLY_D_PASS", "kind": "scoped",
     "evidence": {"scope": "screen_only"}},
]


class QualificationAgent:
    """Independent claim audit with negative controls (R1-R10 style).
    In: claims[{claim, kind, evidence}]. Runs seeded defect/clean
    controls every call; control failure = agent DEFECT, claims void."""
    name = "9_independent_qualification"

    def _check_one(self, claim):
        kind, ev = claim.get("kind"), claim.get("evidence", {})
        name = claim.get("claim", "?")

        def need(*keys):
            return [k for k in keys if ev.get(k) is None]

        if kind == "scoped":
            return name, "PASS", "honestly scoped claim"
        if kind == "block_pass":
            m = need("basis", "gate_pass_measured")
            if m:
                return name, "ABSTAIN", f"missing {m}"
            if not ev["gate_pass_measured"]:
                return name, "DEFECT", "gate not measured passing"
            if ev["basis"] == "ideal_elements" and \
                    ev.get("realization_measured") is False:
                return name, "DEFECT", "ideal-element basis, realisation FAIL"
            return name, "PASS", "basis+gate consistent"
        if kind == "yield":
            m = need("n", "seed", "max_shift_uv", "margin_uv")
            if m:
                return name, "ABSTAIN", f"missing {m}"
            if ev["n"] < 30:
                return name, "DEFECT", f"yield at n={ev['n']} (<30)"
            if ev["max_shift_uv"] > ev["margin_uv"]:
                return name, "DEFECT", "MC shift exceeds margin"
            return name, "PASS", "n/margin consistent"
        if kind == "drc":
            m = need("deck", "deck_completed")
            if m:
                return name, "ABSTAIN", f"missing {m}"
            if not ev["deck_completed"]:
                return name, "DEFECT", "deck BLOCKED != PASS"
            if ev.get("errors", 0) != 0:
                return name, "DEFECT", "errors != 0"
            return name, "PASS", "deck clean"
        if kind == "sndr":
            m = need("method", "fnoicor1_pass")
            if m:
                return name, "ABSTAIN", f"missing {m}"
            if ev["method"] not in ("pss_pnoise", "tran_noise"):
                return name, "DEFECT", "stationary estimate != chopped proof"
            if not ev["fnoicor1_pass"]:
                return name, "DEFECT", "fnoicor=1 FAILs"
            return name, "PASS", "method+flicker ok"
        if kind == "excursion":
            m = need("max_terminal_v", "nominal_supply_v")
            if m:
                return name, "ABSTAIN", f"missing {m}"
            if ev.get("rating_v") is not None and \
                    ev["max_terminal_v"] > ev["rating_v"]:
                return name, "DEFECT", "excursion exceeds rating"
            if ev["max_terminal_v"] > ev["nominal_supply_v"] and \
                    not ev.get("rating_dispositioned"):
                return name, "DEFECT", ("over-supply excursion, rating "
                                        "undispositioned (R10a)")
            if not ev.get("rating_dispositioned"):
                return name, "ABSTAIN", "rating unknown: margin unverifiable"
            return name, "PASS", "excursion dispositioned"
        if kind == "fit":
            m = need("total_k", "limit_k")
            if m:
                return name, "ABSTAIN", f"missing {m}"
            if ev["total_k"] > ev["limit_k"]:
                return name, "DEFECT", "total exceeds limit"
            if ev.get("unproven_k", 0) > 0.25 * ev["total_k"]:
                return name, "DEFECT", ">25% unproven geometry"
            return name, "PASS", "fit arithmetic consistent"
        if kind == "fw":
            m = need("size_b", "imem_b")
            if m:
                return name, "ABSTAIN", f"missing {m}"
            reserve = (ev["imem_b"] - ev["size_b"]) / ev["imem_b"]
            if reserve < ev.get("gate_frac", 0.10):
                return name, "DEFECT", f"reserve {reserve:.2%} below gate"
            return name, "PASS", f"reserve {reserve:.2%}"
        return name, "ABSTAIN", f"unknown claim kind {kind!r}"

    def run(self, inp):
        # negative + positive controls first, every run
        ctrl_defect = [self._check_one(c) for c in SEEDED_DEFECT_CLAIMS]
        ctrl_clean = [self._check_one(c) for c in SEEDED_CLEAN_CLAIMS]
        fp = [n for n, s, _ in ctrl_clean if s == "DEFECT"]
        fn = [n for n, s, _ in ctrl_defect if s != "DEFECT"]
        q = {"controls_defect_caught": len(ctrl_defect) - len(fn),
             "controls_defect_total": len(ctrl_defect),
             "controls_clean_passed": len(ctrl_clean) - len(fp),
             "controls_clean_total": len(ctrl_clean),
             "false_positives": fp, "false_negatives": fn}
        if fp or fn:
            return AgentResult(self.name, "DEFECT", quantities=q,
                               defects=[f"agent failed own controls: "
                                        f"FP={fp} FN={fn}; claim audit "
                                        "void until fixed"])
        claims = inp.get("claims")
        if claims is None:
            return AgentResult(self.name, "ABSTAIN", quantities=q,
                               missing=["claims"],
                               outputs={"controls": "all caught/passed"})
        verdicts = [{"claim": n, "status": s, "detail": d}
                    for n, s, d in (self._check_one(c) for c in claims)]
        defects = [f"{v['claim']}: {v['detail']}" for v in verdicts
                   if v["status"] == "DEFECT"]
        status = "DEFECT" if defects else \
            "ABSTAIN" if any(v["status"] == "ABSTAIN" for v in verdicts) \
            else "OK"
        return AgentResult(self.name, status,
                           outputs={"verdicts": verdicts}, quantities=q,
                           defects=defects)


# --------------------------------------------------- 10 knowledge/metrics
class KnowledgeMetricsAgent:
    """In: registry entries[{id, statement, status, evidence,
    applicability_limits, invalidation}], [kpi{done,total}],
    [cost_baseline]. Validates entry completeness, flags invalidated/
    stale entries still cited as current, KPI only with denominator.
    CPA: UNKNOWN unless a real cost+outcome baseline is supplied --
    never estimated from activity counts."""
    name = "10_knowledge_metrics"
    REQUIRED = ("id", "statement", "status", "evidence",
                "applicability_limits", "invalidation")

    def run(self, inp):
        g = _guard(self.name, inp, ["entries"])
        if g:
            return g
        entries = inp["entries"]
        defects, by_status = [], {}
        ids = [e.get("id") for e in entries]
        if len(ids) != len(set(ids)):
            defects.append("duplicate registry ids")
        for e in entries:
            missing = [k for k in self.REQUIRED if not e.get(k)]
            if missing:
                defects.append(f"{e.get('id', '?')}: missing {missing}")
            by_status[e.get("status", "UNKNOWN")] = \
                by_status.get(e.get("status", "UNKNOWN"), 0) + 1
            if e.get("status", "").startswith("INVALIDATED") and \
                    e.get("cited_as_current"):
                defects.append(f"{e.get('id')}: invalidated entry cited "
                               "as current")
        q = {"n_entries": len(entries), "by_status": by_status}
        kpi = inp.get("kpi")
        if kpi and _fin(kpi.get("done")) and _fin(kpi.get("total")) \
                and kpi["total"] > 0:
            q["kpi"] = f"{kpi['done']}/{kpi['total']}"
            q["kpi_frac"] = kpi["done"] / kpi["total"]
        else:
            q["kpi"] = "UNKNOWN (no denominator supplied)"
        base = inp.get("cost_baseline")
        if base and _fin(base.get("cost")) and \
                _fin(base.get("qualified_outcomes")) \
                and base["qualified_outcomes"] > 0:
            q["cpa"] = base["cost"] / base["qualified_outcomes"]
            q["cpa_basis"] = base.get("basis", "supplied baseline")
        else:
            q["cpa"] = "UNKNOWN"
            q["cpa_basis"] = ("no cost baseline + qualified-outcome count; "
                              "activity counts are not CPA")
        return AgentResult(self.name, "DEFECT" if defects else "OK",
                           quantities=q, defects=defects)


AGENTS = [SpecFeasibilityAgent, ArchitectureRankingAgent,
          PDKDeviceCharAgent, SizingAgent, VerificationAgent,
          LayoutAgent, DiagnosisAgent, SystemIntegrationAgent,
          QualificationAgent, KnowledgeMetricsAgent]
