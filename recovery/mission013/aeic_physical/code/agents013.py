#!/usr/bin/env python3
"""MISSION013 AEIC extension: diagnosis + verification agents.

Seeded with MISSION012 measured failures (MOS chop switches, PGA servo
drift, MC shift > margin, FW integrated size, AFE reserve FAIL, KLayout
BLOCKED). Extends mission012 agent_contracts (diagnosis/architecture/
sizing) with three new diagnosis kinds and a claim-verification agent.
Analytic/code only: 0 sims. Abstention outside evidence applicability.
Stdlib only. CPA UNKNOWN (no cost baseline; unchanged)."""
import math
from dataclasses import dataclass, field, asdict


@dataclass
class Diagnosis:
    label: str
    confidence: str            # HIGH | LOW | ABSTAIN
    missing_ablations: list = field(default_factory=list)
    next_experiment: str = ""
    quantities: dict = field(default_factory=dict)
    def to_dict(self): return asdict(self)


class DiagnosisAgent013:
    """Contract: (kind, evidence dict) -> Diagnosis. Never root-causes
    from a single observation; missing ablation => ABSTAIN naming the
    exact experiment. Thresholds are stated, not fitted to seeded cases
    beyond the 012 gate values they must respect."""
    REQUIRED = {
        # ideal-switch control + two MOS sizes: separates switch
        # realization failure from bias/topology failure, and Ron/
        # settling vs charge-injection by sign behaviour vs size.
        "mos_chop_switch": ["ideal_D_uV", "mos_large_D_uV",
                            "mos_small_D_uV", "gate_uV"],
        # drift ablation: leakage-off (or analytic leakage droop) vs
        # total drift separates intrinsic chop drift from leakage.
        "pga_servo_drift": ["drift_uV_per_us", "leakage_droop_uV_per_us",
                            "disturbance_budget_uV"],
        # MC qualification needs seed, n, nominal margin, observed shifts.
        "mc_margin": ["seed", "n", "nominal_margin_uV", "shifts_uV"],
    }

    def diagnose(self, kind, ev):
        if kind not in self.REQUIRED:
            return Diagnosis("UNKNOWN_KIND", "ABSTAIN", [],
                             f"register a contract for {kind!r} first")
        missing = [k for k in self.REQUIRED[kind] if ev.get(k) is None]
        if missing:
            return Diagnosis("INSUFFICIENT_EVIDENCE", "ABSTAIN", missing,
                             "run ablation(s): " + ", ".join(missing))

        if kind == "mos_chop_switch":
            gate, ideal = ev["gate_uV"], ev["ideal_D_uV"]
            large, small = ev["mos_large_D_uV"], ev["mos_small_D_uV"]
            q = {"large_over_gate_x": round(abs(large) / gate, 2),
                 "small_over_gate_x": round(abs(small) / gate, 2),
                 "sign_flip_with_size": (large > 0) != (small > 0)}
            if abs(ideal) > gate:
                return Diagnosis(
                    "FAIL_PRESENT_WITH_IDEAL_SWITCHES", "HIGH", [],
                    "fix bias/topology first; switch ablation is "
                    "confounded until ideal control passes", q)
            if abs(large) <= gate and abs(small) <= gate:
                return Diagnosis("MOS_SWITCH_PASS_BOTH_SIZES", "HIGH", [],
                                 "corner + MC qualification still required", q)
            if q["sign_flip_with_size"]:
                return Diagnosis(
                    "SWITCH_REALIZATION_FAIL_RON_INJECTION_TRADEOFF",
                    "HIGH", [],
                    "no tt-tuned size crossing is robust: redesign "
                    "switch architecture (dummy/compensation, bottom-"
                    "plate, bootstrap/level-shift, input-only chop, "
                    "edge-rate), then re-screen corners", q)
            return Diagnosis(
                "SWITCH_REALIZATION_FAIL_MONOTONIC", "HIGH", [],
                "same-sign size dependence: sweep size/edge-rate; "
                "compensation may close it, corner-check any crossing", q)

        if kind == "pga_servo_drift":
            drift = abs(ev["drift_uV_per_us"])
            leak = abs(ev["leakage_droop_uV_per_us"])
            budget = ev["disturbance_budget_uV"]
            interval = budget / drift if drift else float("inf")
            q = {"required_correction_interval_us": round(interval, 4),
                 "drift_over_leakage_x": (round(drift / leak, 1)
                                          if leak else None),
                 "equiv_current_pA_at_Cf1p": round(drift, 1)}
            # intrinsic dominates when leakage explains <10% of drift
            if leak <= 0.1 * drift:
                label = "INTRINSIC_CHOP_DRIFT_DOMINATES_LEAKAGE"
                nxt = ("leakage framing superseded: reduce chopped "
                       "input bias (Cg*Vos*fchop), larger Cf, lower "
                       "fchop, drift compensation, or continuous "
                       "sign-safe servo; digital servo interval "
                       f"{interval:.3g}us is the binding spec")
            elif leak >= 0.9 * drift:
                label = "LEAKAGE_DROOP_DOMINATES"
                nxt = f"set servo update period <= {interval:.3g}us"
            else:
                label = "MIXED_DRIFT_SOURCES"
                nxt = ("ablate separately: leakage-off tran and "
                       "fchop-halving (intrinsic scales, leakage does not)")
            return Diagnosis(label, "HIGH", [], nxt, q)

        # mc_margin
        n, margin, shifts = ev["n"], ev["nominal_margin_uV"], ev["shifts_uV"]
        max_shift = max((abs(s) for s in shifts), default=0.0)
        q = {"max_abs_shift_uV": max_shift,
             "shift_over_margin_x": (round(max_shift / margin, 2)
                                     if margin else None), "n": n}
        if max_shift > margin:
            return Diagnosis(
                "YIELD_NOT_QUALIFIED_SHIFT_EXCEEDS_MARGIN", "HIGH", [],
                "favourable draws do not qualify yield: MC n>=30 at "
                "binding corners, report sigma + worst-case vs margin", q)
        if n < 30:
            return Diagnosis(
                "YIELD_NOT_QUALIFIED_N_TOO_SMALL", "HIGH", [],
                "n>=30 with recorded seed before any yield claim", q)
        return Diagnosis("MC_MARGIN_CONSISTENT", "LOW", [],
                         "still requires sigma/yield statistic, not "
                         "max-shift alone", q)


@dataclass
class Verdict:
    claim: str
    status: str                # PASS | DEFECT | ABSTAIN
    detail: str
    def to_dict(self): return asdict(self)


class VerificationAgent013:
    """Contract: claim dict -> Verdict. Checks a stated claim against
    its own evidence fields (R7 claim-evidence consistency, extending
    012 R6 claim discipline). A claim whose evidence contradicts it is
    DEFECT even if the underlying work is sound; missing evidence is
    ABSTAIN, never PASS."""
    def verify(self, claim):
        kind = claim.get("kind")
        ev = claim.get("evidence", {})
        name = claim.get("claim", kind or "?")

        def need(*keys):
            return [k for k in keys if ev.get(k) is None]

        if kind == "block_pass":
            m = need("basis", "gate_pass_measured")
            if m: return Verdict(name, "ABSTAIN", f"missing {m}")
            if ev["basis"] == "ideal_elements" and \
                    ev.get("realization_measured") is False:
                return Verdict(name, "DEFECT",
                               "PASS claimed on ideal elements while "
                               "realization measured FAIL/unmeasured")
            if not ev["gate_pass_measured"]:
                return Verdict(name, "DEFECT",
                               "PASS claimed but gate_pass_measured=False")
            return Verdict(name, "PASS", "basis and gate consistent")

        if kind == "sndr_qualified":
            m = need("method", "fnoicor1_pass")
            if m: return Verdict(name, "ABSTAIN", f"missing {m}")
            if ev["method"] not in ("pss_pnoise", "tran_noise"):
                return Verdict(name, "DEFECT",
                               f"SNDR qualified on {ev['method']}; "
                               "stationary PSD estimate != chopped proof")
            if not ev["fnoicor1_pass"]:
                return Verdict(name, "DEFECT",
                               "SNDR qualified but fnoicor=1 FAILs")
            return Verdict(name, "PASS", "cyclostationary method + flicker ok")

        if kind == "yield_qualified":
            m = need("n", "seed", "max_shift_uV", "margin_uV")
            if m: return Verdict(name, "ABSTAIN", f"missing {m}")
            if ev["n"] < 30:
                return Verdict(name, "DEFECT",
                               f"yield claimed at n={ev['n']} (<30)")
            if ev["max_shift_uV"] > ev["margin_uV"]:
                return Verdict(name, "DEFECT",
                               "yield claimed but MC shift exceeds margin")
            return Verdict(name, "PASS", "n/margin consistent")

        if kind == "fit_claim":
            m = need("total_k", "limit_k", "limit_name")
            if m: return Verdict(name, "ABSTAIN", f"missing {m}")
            if ev["total_k"] > ev["limit_k"]:
                return Verdict(name, "DEFECT",
                               f"fit claimed vs {ev['limit_name']} but "
                               f"{ev['total_k']}k > {ev['limit_k']}k")
            if ev.get("unproven_k", 0) > 0.25 * ev["total_k"]:
                return Verdict(name, "DEFECT",
                               "fit claimed with >25% unproven geometry; "
                               "claim must be conditional")
            return Verdict(name, "PASS", "fit arithmetic consistent")

        if kind == "fw_reserve":
            m = need("size_B", "imem_B", "reserve_gate_frac")
            if m: return Verdict(name, "ABSTAIN", f"missing {m}")
            reserve = (ev["imem_B"] - ev["size_B"]) / ev["imem_B"]
            if reserve < ev["reserve_gate_frac"]:
                return Verdict(name, "DEFECT",
                               f"reserve {reserve:.2%} < gate "
                               f"{ev['reserve_gate_frac']:.0%}")
            return Verdict(name, "PASS", f"reserve {reserve:.2%}")

        if kind == "drc_pass":
            m = need("deck", "deck_completed")
            if m: return Verdict(name, "ABSTAIN", f"missing {m}")
            if not ev["deck_completed"]:
                return Verdict(name, "DEFECT",
                               f"{ev['deck']} DRC claimed PASS but deck "
                               "did not complete (BLOCKED != PASS)")
            if ev.get("errors", 0) != 0:
                return Verdict(name, "DEFECT", "errors != 0")
            return Verdict(name, "PASS", f"{ev['deck']} clean")

        return Verdict(name, "ABSTAIN", f"unknown claim kind {kind!r}")


# ------------------------------------------------------------- AFE fit
def afe_fit_status(ledger):
    """Recompute Option-C margins from mission012 afe_ledger.json fields
    independently of its stated verdict; sensitivity to the two
    unproven-growth risks (switches remainder, PGA cap technology)."""
    rows = ledger["nominal_rows_k"]
    subtotal = round(sum(rows.values()), 3)
    routing = round(0.25 * subtotal, 3)
    frame = ledger["frame"]
    out = {"subtotal_recomputed_k": subtotal,
           "subtotal_stated_k": ledger["subtotal_k"],
           "routing25_recomputed_k": routing,
           "rollup_consistent": abs(subtotal - ledger["subtotal_k"]) < 0.01
           and abs(routing - ledger["routing_guard_k"]) < 0.01,
           "scenarios": {}}
    for name, pga in [("pga0", 0.0), ("pga1_mosCl", 16.0),
                      ("pga1_mimCl", 27.0), ("pga3_mosCl", 48.0)]:
        total = subtotal + routing + pga
        out["scenarios"][name] = {
            "total_k": round(total, 3),
            "usable_margin_k": round(frame["usable_k"] - total, 3),
            "reserve90_margin_k": round(frame["reserve90_k"] - total, 3)}
    base = out["scenarios"]["pga1_mosCl"]
    unproven = ledger["unproven_geometry_k"]["total"]
    out.update({
        "unproven_k": unproven,
        "unproven_frac_of_total": round(unproven / base["total_k"], 4),
        "reduction_needed_for_reserve90_k":
            round(-base["reserve90_margin_k"], 3),
        "reduction_needed_frac": round(
            -base["reserve90_margin_k"] / base["total_k"], 4),
        "growth_budget_before_usable_fail_k": base["usable_margin_k"],
        # switches remainder (level-shift/driver/bootstrap/comp, undesigned)
        "switches_remainder_k":
            ledger["sub_rows_inside_existing"]["chopper_core"]
                  ["remainder_k"],
        "usable_margin_if_switches_remainder_plus50pct_k": round(
            base["usable_margin_k"] - 0.5 * ledger["sub_rows_inside_existing"]
            ["chopper_core"]["remainder_k"], 3),
        "usable_margin_if_chopper_core_doubles_k": round(
            base["usable_margin_k"] - ledger["sub_rows_inside_existing"]
            ["chopper_core"]["x3_k"], 3),
        "verdict": "NO_CLOSURE: usable packs only for PGAx1 MOS-Cl "
                   "(+7.864k, 1.9%); reserve-90% FAIL -4.511k; "
                   "MIM-Cl and PGAx3 usable FAIL; 25.7% of total is "
                   "unproven geometry. Growth budget 7.864k is "
                   "smaller than half the undesigned switches "
                   "remainder (8.097k)."})
    return out


# --------------------------------------------------- seeded 012 cases
SEEDED_DIAGNOSIS = [
    # mission012 analog/report.md s1: tt ideal inI2 D +187 (011),
    # MOS large -12435, MOS small +19759, gate 500
    ("mos_chop_switch_tt", "mos_chop_switch",
     {"ideal_D_uV": 187, "mos_large_D_uV": -12435,
      "mos_small_D_uV": 19759, "gate_uV": 500},
     "SWITCH_REALIZATION_FAIL_RON_INJECTION_TRADEOFF"),
    # s6: drift 514 uV/us, leakage 10pA/Cf1p = 10 uV/us, budget 100uV
    ("pga_servo_drift_tt", "pga_servo_drift",
     {"drift_uV_per_us": 514, "leakage_droop_uV_per_us": 10,
      "disturbance_budget_uV": 100},
     "INTRINSIC_CHOP_DRIFT_DOMINATES_LEAKAGE"),
    # s3: ff-40 margin 66uV, shifts 89..169, n=3 draws total
    ("chop_mc_ffm40", "mc_margin",
     {"seed": 12345, "n": 3, "nominal_margin_uV": 66,
      "shifts_uV": [89, 169]},
     "YIELD_NOT_QUALIFIED_SHIFT_EXCEEDS_MARGIN"),
]

SEEDED_CLAIMS = [
    # claims as they would read if 011/012 limits were dropped
    ({"claim": "CHOPPER_PASS_ALL_CORNERS", "kind": "block_pass",
      "evidence": {"basis": "ideal_elements", "gate_pass_measured": True,
                   "realization_measured": False}}, "DEFECT"),
    ({"claim": "SNDR20_QUALIFIED_86.6DB", "kind": "sndr_qualified",
      "evidence": {"method": "stationary_psd_estimate",
                   "fnoicor1_pass": False}}, "DEFECT"),
    ({"claim": "CHOP_YIELD_QUALIFIED", "kind": "yield_qualified",
      "evidence": {"n": 3, "seed": 12345, "max_shift_uV": 169,
                   "margin_uV": 66}}, "DEFECT"),
    ({"claim": "AFE_FITS_RESERVE90", "kind": "fit_claim",
      "evidence": {"total_k": 412.886, "limit_k": 408.375,
                   "limit_name": "reserve90", "unproven_k": 106.194}},
     "DEFECT"),
    ({"claim": "FW_RESERVE_OK", "kind": "fw_reserve",
      "evidence": {"size_B": 16016, "imem_B": 16384,
                   "reserve_gate_frac": 0.10}}, "DEFECT"),
    ({"claim": "FOUNDRY_DRC_PASS", "kind": "drc_pass",
      "evidence": {"deck": "KLayout GF180 foundry",
                   "deck_completed": False}}, "DEFECT"),
    # clean controls: correctly scoped 012 claims must PASS
    ({"claim": "CHOP_SW_ARRAY_MAGIC_DRC0_LVS_PASS", "kind": "drc_pass",
      "evidence": {"deck": "Magic", "deck_completed": True,
                   "errors": 0}}, "PASS"),
    ({"claim": "FW_BASELINE_RESERVE_OK", "kind": "fw_reserve",
      "evidence": {"size_B": 14718, "imem_B": 16384,
                   "reserve_gate_frac": 0.10}}, "PASS"),
    ({"claim": "AFE_USABLE_PACKS_SYNTHETIC_DRAWN_CELLS",
      "kind": "fit_claim",
      "evidence": {"total_k": 412.886, "limit_k": 420.75,
                   "limit_name": "usable", "unproven_k": 90.0}}, "PASS"),
]


# ------------------------------------------------ independent holdout
def holdout():
    """Deterministic analytic holdout, parameters disjoint from seeded
    cases. Ground truth by construction from a generative model
    (drift = intrinsic + leakage; D(size) = a/size + b*size;
    claim margins by sign). This is a contract check on unseen
    parameter combinations -- NOT transistor evidence, NOT learning,
    NOT OOD qualification (OOD FAIL retained). Naive baselines scored
    alongside."""
    diag, ver = DiagnosisAgent013(), VerificationAgent013()
    res = {}

    # drift family: intrinsic fraction varied; ablation evidence given
    ok = naive = n = 0
    for intrinsic in (5, 40, 180, 900):          # uV/us, not 514
        for leak in (2, 25, 120, 700):           # uV/us, not 10
            if abs(math.log10(intrinsic / leak)) < 0.5:
                continue                          # ambiguous band excluded
            total = intrinsic + leak
            truth = ("INTRINSIC_CHOP_DRIFT_DOMINATES_LEAKAGE"
                     if intrinsic > 9 * leak else
                     "LEAKAGE_DROOP_DOMINATES" if leak > 9 * intrinsic
                     else "MIXED_DRIFT_SOURCES")
            got = diag.diagnose("pga_servo_drift", {
                "drift_uV_per_us": total,
                "leakage_droop_uV_per_us": leak,
                "disturbance_budget_uV": 50}).label
            ok += got == truth
            naive += "LEAKAGE_DROOP_DOMINATES" == truth
            n += 1
    res["drift"] = {"cases": n, "agent": ok, "naive_always_leakage": naive}

    # switch family: D = a/size + b*size (Ron term vs injection term)
    ok = naive = n = 0
    for a in (-9000, -3000, 2500, 8000):
        for b in (-1400, -350, 420, 1600):
            large, small = a / 4 + b * 4, a / 1 + b * 1   # sizes 4x, 1x
            if abs(large) <= 500 or abs(small) <= 500:
                continue
            truth = ("SWITCH_REALIZATION_FAIL_RON_INJECTION_TRADEOFF"
                     if (large > 0) != (small > 0) else
                     "SWITCH_REALIZATION_FAIL_MONOTONIC")
            got = diag.diagnose("mos_chop_switch", {
                "ideal_D_uV": 120, "mos_large_D_uV": large,
                "mos_small_D_uV": small, "gate_uV": 500}).label
            ok += got == truth
            naive += truth == "SWITCH_REALIZATION_FAIL_MONOTONIC"
            n += 1
    res["switch"] = {"cases": n, "agent": ok, "naive_always_monotonic": naive}

    # verification family: fit/fw/drc claims with varied margins
    ok = naive = n = 0
    for total in (300.0, 405.0, 415.0, 460.0):
        for limit in (408.375, 420.75, 453.75):
            truth = "PASS" if total <= limit else "DEFECT"
            got = ver.verify({"claim": "fit", "kind": "fit_claim",
                              "evidence": {"total_k": total,
                                           "limit_k": limit,
                                           "limit_name": "x",
                                           "unproven_k": 0}}).status
            ok += got == truth; naive += truth == "PASS"; n += 1
    for size in (12000, 14700, 15000, 16016, 16300):
        truth = "PASS" if (16384 - size) / 16384 >= 0.10 else "DEFECT"
        got = ver.verify({"claim": "fw", "kind": "fw_reserve",
                          "evidence": {"size_B": size, "imem_B": 16384,
                                       "reserve_gate_frac": 0.10}}).status
        ok += got == truth; naive += truth == "PASS"; n += 1
    for completed, errors in [(True, 0), (True, 3), (False, 0)]:
        truth = "PASS" if completed and errors == 0 else "DEFECT"
        got = ver.verify({"claim": "drc", "kind": "drc_pass",
                          "evidence": {"deck": "x",
                                       "deck_completed": completed,
                                       "errors": errors}}).status
        ok += got == truth; naive += truth == "PASS"; n += 1
    res["verification"] = {"cases": n, "agent": ok,
                           "naive_always_pass": naive}
    tot = sum(v["cases"] for v in res.values())
    res["total"] = {"cases": tot,
                    "agent": sum(v["agent"] for v in res.values())}
    res["note"] = ("analytic contract holdout on unseen parameter "
                   "combinations; NOT transistor sim, NOT GF180 "
                   "evidence, NOT learning/OOD (OOD FAIL retained)")
    return res
