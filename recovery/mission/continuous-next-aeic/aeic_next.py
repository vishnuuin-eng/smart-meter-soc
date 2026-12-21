#!/usr/bin/env python3
"""AEIC-GF180 continuous-next (offline python only, NO ngspice, no push).

Advances, without any live budget and with thresholds unchanged
(PM >= 28 deg, SNDR >= 85 dB, SC err <= 500 uV -- none relaxed here):
 1. Blind pre-registered holdout prediction table for unseen
    (Wfold, Wmcasc) geometries x corners. Predictions are FROZEN and
    hash-sealed; scoring refuses a tampered/refit table. Live rows are
    owner-budget only (estimated 18 OP+AC decks, not authorized here).
 2. Regime-dependent LUT uncertainty margin function (from the C7
    holdout recompute group p95s) + PM-margin wiring.
 3. CPA telemetry emit for the REG 83/84 regulated-bias campaign,
    reusing the C7 validator/headline rule. Headline stays UNKNOWN.
 4. Simulator-call reduction estimator with guardband false-accept /
    false-reject accounting (incl. the one-sided-sample caveat).

Sources (read-only): ../continuous-c7c8/{holdout_results.json,
cpa_ledger.json,cpa_telemetry.py,REPORT.md},
../regulated-bias-p1/{ledger.json,results.json,REPORT.md},
AEIC prototypes/mission_day2_model.py + tests (CFG geometry set).
Labels: measured = transcribed/counted from those files;
estimated = model-only; illustrative = synthetic pool arithmetic.
"""
import collections, hashlib, importlib.util, json, math, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
MISSION = HERE.parent
AEIC = pathlib.Path.home() / "workspace/analog-ai-research/ai-analog-engineer-research"
sys.path.insert(0, str(AEIC / "prototypes"))
import mission_day2_model as M  # noqa: E402

PM_SPEC_DEG = 28.0          # unchanged acceptance threshold
GUARDBAND_DEG = M.PM_GUARDBAND_DEG   # 2.0, unchanged
SEEN_GEOMETRIES = {(50, 120), (200, 120), (110, 190), (110, 120), (110, 150)}

def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

CPA = _load("cpa_telemetry_c7", MISSION / "continuous-c7c8/cpa_telemetry.py")
HOLDOUT = json.loads((MISSION / "continuous-c7c8/holdout_results.json").read_text())

# ---------------------------------------------------------------- 1. blind
# Frozen assumed-OP inputs (estimated, declared before any live row):
# fu_typ 25.0 MHz; corner fu ratios = mean of the 7 transcribed CFG
# candidates (ss/typ 0.988, ff/typ 1.036); gm_ncasc 148 uS constant
# (CFG range 145-155, no clean Wfold trend); gm_mcasc = 129*(W/120)^0.37
# (the inherited F* scaling, NOT OP-extracted -- declared assumption).
# PRIMARY scoring is conditional: when/if owner approves live rows, OP
# gm/fu are extracted first and plugged into this frozen model BEFORE
# the AC PM is read; that conditional prediction is scored. The point
# predictions below (assumed OP) are the secondary, fully-blind score.
ASSUMED_OP = {"fu_typ_mhz": 25.0, "fu_ratio": {"typical": 1.0, "ss": 0.988, "ff": 1.036},
              "gm_ncasc_us": 148.0, "gm_mcasc_ref_us": 129.0,
              "gm_mcasc_ref_w_um": 120.0, "gm_mcasc_w_exp": 0.37}
BLIND_GEOMETRIES = [  # all unseen combos, inside model fence
    ("H1-interp", 80, 90), ("H2-boundary-lo", 150, 90),
    ("H3-boundary-hi", 180, 160), ("H4-wide-mcasc", 60, 220),
    ("H5-narrow-mcasc", 110, 60), ("H6-wide-both", 200, 220)]
ABSTAIN_ROWS = [("H1-interp", 80, 90, "fs"), ("H1-interp", 80, 90, "sf"),
                ("H1-interp", 80, 90, "typical_T125"),
                ("X-wmcasc-out", 80, 30, "typical"),
                ("X-wfold-out", 700, 90, "typical")]

def _assumed_gm_mcasc(w): return 129.0 * (w / 120.0) ** 0.37

def blind_table():
    rows = []
    for name, wf, wmc in BLIND_GEOMETRIES:
        assert (wf, wmc) not in SEEN_GEOMETRIES, (name, "geometry already seen")
        for corner in ("typical", "ss", "ff"):
            fu = ASSUMED_OP["fu_typ_mhz"] * ASSUMED_OP["fu_ratio"][corner]
            pm, gb = M.corrected_pm_deg(fu, ASSUMED_OP["gm_ncasc_us"], wf,
                                        _assumed_gm_mcasc(wmc), wmc, corner)
            rows.append({"id": f"{name}/{corner}", "geometry": name,
                         "w_fold_um": wf, "w_mcasc_um": wmc, "corner": corner,
                         "assumed_fu_mhz": round(fu, 3),
                         "assumed_gm_ncasc_us": ASSUMED_OP["gm_ncasc_us"],
                         "assumed_gm_mcasc_us": round(_assumed_gm_mcasc(wmc), 2),
                         "pm_pred_deg": round(pm, 2), "guardband_deg": gb,
                         "pred_interval_deg": [round(pm - gb, 2), round(pm + gb, 2)],
                         "accept_call_pred_minus_gb_ge_28": pm - gb >= PM_SPEC_DEG,
                         "kind": "estimated_model_only_frozen"})
    abstain = []
    for name, wf, wmc, corner in ABSTAIN_ROWS:
        try:
            M.corrected_pm_deg(25.0, 148.0, wf, _assumed_gm_mcasc(max(wmc, 40)), wmc, corner)
            abstained = False
        except M.ModelAbstention:
            abstained = True
        abstain.append({"id": f"{name}/{corner}", "w_fold_um": wf,
                        "w_mcasc_um": wmc, "corner": corner,
                        "prediction": "ABSTAIN", "model_abstained_now": abstained})
    headroom = [{"geometry": n, "ss_offset_mv": M.HEADROOM_CORNER_OFFSET_MV["ss"],
                 "ff_offset_mv": M.HEADROOM_CORNER_OFFSET_MV["ff"],
                 "uncertainty_mv": M.HEADROOM_UNCERTAINTY_MV,
                 "kind": "relational_frozen_from_measured_typical_later"}
                for n, _, _ in BLIND_GEOMETRIES]
    table = {"protocol": "aeic-gf180/blind-holdout/1.0",
             "no_refit_rule": "any constant/geometry/assumed-OP change = new protocol version + new hash; scoring this hash against refit predictions is invalid",
             "primary_scoring": "conditional: OP gm/fu extracted first, frozen model evaluated before AC PM read",
             "secondary_scoring": "point predictions below under declared assumed OP",
             "thresholds_unchanged": {"pm_spec_deg": PM_SPEC_DEG, "guardband_deg": GUARDBAND_DEG},
             "assumed_op": ASSUMED_OP, "rows": rows, "abstain_rows": abstain,
             "headroom_relational": headroom,
             "live_budget_estimate": {"decks": len(rows), "unit": "OP+AC deck per row (headroom from same OP)",
                                      "status": "owner_budget_required_not_authorized",
                                      "abstain_rows_live_decks": 0}}
    table["model_file_sha256"] = hashlib.sha256(
        (AEIC / "prototypes/mission_day2_model.py").read_bytes()).hexdigest()
    table["table_sha256"] = table_hash(table)
    return table

def table_hash(table):
    canon = {k: v for k, v in table.items() if k != "table_sha256"}
    return hashlib.sha256(json.dumps(canon, sort_keys=True).encode()).hexdigest()

def verify_frozen(table):
    return table.get("table_sha256") == table_hash(table)

def score_blind(table, actuals):
    """actuals: {row_id: pm_ngspice_deg} from a future owner-approved run.
    Refuses tampered tables. Returns coverage + FA/FR vs unchanged 28 deg."""
    if not verify_frozen(table):
        raise ValueError("HASH_MISMATCH: table altered/refit since freezing; scoring refused")
    scored, fa, fr = [], [], []
    for r in table["rows"]:
        if r["id"] not in actuals:
            continue
        act, err = actuals[r["id"]], r["pm_pred_deg"] - actuals[r["id"]]
        row = {"id": r["id"], "pm_pred_deg": r["pm_pred_deg"], "pm_actual_deg": act,
               "err_deg": round(err, 2), "within_guardband": abs(err) <= r["guardband_deg"]}
        scored.append(row)
        if r["accept_call_pred_minus_gb_ge_28"] and act < PM_SPEC_DEG: fa.append(row)
        if not r["accept_call_pred_minus_gb_ge_28"] and act >= PM_SPEC_DEG: fr.append(row)
    n = len(scored)
    return {"n_scored": n, "n_unscored": len(table["rows"]) - n,
            "coverage": f"{sum(s['within_guardband'] for s in scored)}/{n}" if n else "0/0",
            "mae_deg": round(sum(abs(s['err_deg']) for s in scored) / n, 3) if n else None,
            "false_accept": fa, "false_reject": fr, "rows": scored}

# ------------------------------------------------- 2. LUT regime margins
_LUT = HOLDOUT["lut_holdout_recompute"]["by_group"]
_LUT_OVERALL = {q: HOLDOUT["lut_holdout_recompute"][q + "_err_pct"]["p95"]
                for q in ("id_a", "gm_id_per_v", "gds_id_per_v", "cgg_per_w_f_um")}
# Proposed policy (not a spec change): margin pct <=2 usable as-is with
# margin applied; <=6 caution (margin mandatory, flag); >6 abstain /
# escalate to simulator -- LUT cannot carry that quantity in that regime.
LUT_POLICY = {"usable_max_pct": 2.0, "caution_max_pct": 6.0}

def lut_uncertainty_pct(qty, device, corner, saturation):
    """Conservative envelope = max(overall p95, device/corner/regime group
    p95s) from the 240-record holdout recompute. Groups overlap (not
    independent), so max-envelope, not RSS. Unknown input -> abstain."""
    if qty not in _LUT_OVERALL or device not in ("nfet_03v3", "pfet_03v3") \
            or corner not in ("typical", "ss", "ff") or not isinstance(saturation, bool):
        return {"qty": qty, "decision": "ABSTAIN", "margin_pct": None,
                "reason": "unknown qty/device/corner/regime: outside LUT holdout evidence"}
    parts = {"overall": _LUT_OVERALL[qty],
             "device": _LUT[f"{qty}|device={device}"]["p95"],
             "corner": _LUT[f"{qty}|corner={corner}"]["p95"],
             "regime": _LUT[f"{qty}|saturation={saturation}"]["p95"]}
    pct = max(parts.values())
    decision = ("USABLE_WITH_MARGIN" if pct <= LUT_POLICY["usable_max_pct"]
                else "CAUTION_MARGIN_MANDATORY" if pct <= LUT_POLICY["caution_max_pct"]
                else "ABSTAIN_ESCALATE_TO_SIM")
    return {"qty": qty, "device": device, "corner": corner, "saturation": saturation,
            "margin_pct": pct, "components_p95_pct": parts,
            "derate_factor": round(1.0 / (1.0 + pct / 100.0), 5),
            "decision": decision, "kind": "measured_holdout_p95_envelope"}

def pm_margin_from_lut(w_fold_um, w_mcasc_um, corner, saturation, device="nfet_03v3"):
    """Wire LUT gm uncertainty into PM: worst-case gm_mcasc/gm_ncasc both
    derated by the regime margin; delta PM adds to the unchanged 2.0 deg
    guardband (never replaces/shrinks it)."""
    u = lut_uncertainty_pct("gm_id_per_v", device, corner, saturation)
    if u["margin_pct"] is None:
        return {"decision": "ABSTAIN", "reason": u["reason"]}
    fu = ASSUMED_OP["fu_typ_mhz"] * ASSUMED_OP["fu_ratio"][corner]
    base, gb = M.corrected_pm_deg(fu, 148.0, w_fold_um, _assumed_gm_mcasc(w_mcasc_um), w_mcasc_um, corner)
    f = u["derate_factor"]
    worst, _ = M.corrected_pm_deg(fu, 148.0 * f, w_fold_um,
                                  _assumed_gm_mcasc(w_mcasc_um) * f, w_mcasc_um, corner)
    delta = abs(base - worst)
    return {"corner": corner, "saturation": saturation, "lut_margin_pct": u["margin_pct"],
            "pm_base_deg": round(base, 2), "pm_lut_worst_deg": round(worst, 2),
            "lut_pm_delta_deg": round(delta, 3),
            "total_guardband_deg": round(gb + delta, 3),
            "accept_call": base - (gb + delta) >= PM_SPEC_DEG}

# ------------------------------------------------------- 3. CPA REG emit
def cpa_reg_event():
    led = json.loads((MISSION / "regulated-bias-p1/ledger.json").read_text())
    res = json.loads((MISSION / "regulated-bias-p1/results.json").read_text())
    entries = led["entries"]
    assert led["count"] == len(entries) == 83 and led["cap"] == 84
    walls = []
    def walk(x):
        if isinstance(x, dict):
            if "wall_s" in x: walls.append(x["wall_s"])
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(res)
    prefix = collections.Counter(e.split("_")[0] for e in entries)
    variant = {v: sum(v in e for e in entries) for v in ("REG", "F5", "candB")}
    variant["ideal_nb_phase0"] = len(entries) - sum(variant.values())
    gen = sum(prefix[p] for p in ("p0", "size", "size2", "probe"))  # sizing/phase0/probe
    q, u = CPA.q, CPA.u
    ev = {"attempt_id": "REG-P1-83of84",
          "task": "Regulated/replica bias campaign REG vs F5 vs candB (owner-approved cap 84)",
          "started": "2026-12-21", "outcome": "conditional_pass_research_ssV3.0_SC_FAIL_503.6uV_adoption_owner_gated",
          "categories": {
           "characterization": q(0, "new LUT/char points (no char decks in ledger; CP008 LUT reused)",
                                 "regulated-bias-p1/ledger.json entry names"),
           "generation_evals": q(gen, "sizing/phase0/probe decks (p0+size+size2+probe)",
                                 "regulated-bias-p1/ledger.json prefix count"),
           "verification": q(len(entries) - gen, "verify/compare decks (83 total - generation; incl 3 failed MC-loop decks)",
                             "regulated-bias-p1/ledger.json + REPORT.md counting rule"),
           "human_time": u("hours", "unrecorded"),
           "compute_wall": q(round(sum(walls), 1), f"s summed deck wall_s over {len(walls)} recorded decks (excl operator/agent overhead)",
                             "regulated-bias-p1/results.json wall_s fields"),
           "failure_cost": u("cost", "3 failed MC-loop decks + REG ss+V3.0 FAIL row counted in evals; no cost rate"),
           "n_verified_valid": q(0, "designs (REG conditional, ss+V3.0 FAIL, recentring W90-120 unverified, adoption HOLD)",
                                 "regulated-bias-p1/REPORT.md verdict")}}
    head = CPA.headline_cpa(ev)
    return {"event": ev, "validation_errors": CPA.validate_event(ev), "headline": head,
            "headline_unknown_reasons": head["blocking_categories"] +
                ["n_verified_valid=0 (zero denominator: CPA undefined even if categories complete)",
                 "category units heterogeneous (decks/s/hours/cost): C7 headline sum is not unit-valid until converted to a common cost unit -- precondition not enforced by validator, flagged here"],
            "ledger_breakdown": {"cap": led["cap"], "count": led["count"],
                                 "unspent": led["cap"] - led["count"],
                                 "by_prefix": dict(sorted(prefix.items())),
                                 "by_variant": variant,
                                 "wall_decks_recorded": len(walls)}}

# ------------------------------------------- 4. simulator-call reduction
def _wilson_upper_zero(n, z=1.96):
    """95% upper bound on a rate with 0 events in n (rule-of-three ~3/n)."""
    return round(3.0 / n, 4) if n else None

def sim_reduction():
    # Exact (unrounded) preds recomputed from transcribed CFG: rounded
    # pm_pred in holdout_results flips F1/ff at gb=2.0 (30.00 vs 29.995).
    _cfg = {"A":(50,155,136.4,120),"B":(200,146,128.8,120),"C":(110,145,152.7,190),
            "F1":(110,145,129.0,120),"F2":(110,145,129.0,120),
            "F4":(110,145,140.3,150),"F5":(110,145,129.0,120)}
    _fu = {"A":(23.92,23.84,24.81),"B":(23.32,23.25,24.17),"C":(23.74,23.52,24.63),
           "F1":(25.46,25.08,26.12),"F2":(25.04,24.86,25.93),
           "F4":(24.34,24.12,25.25),"F5":(24.97,24.07,25.95)}
    rows = []
    for r in HOLDOUT["pm_rows"]:
        wf, gnc, gmc, wmc = _cfg[r["cand"]]
        fu = _fu[r["cand"]][("typical","ss","ff").index(r["corner"])]
        pm, _ = M.corrected_pm_deg(fu, gnc, wf, gmc, wmc, r["corner"])
        rows.append({**r, "pm_pred_exact": pm, "pm_pred": pm})
    sweep = []
    for gb in (0.0, 1.0, 1.5, 2.0, 2.5, 3.0):
        fa = [r for r in rows if r["pm_pred"] - gb >= PM_SPEC_DEG and not r["ngspice_ge_28"]]
        fr = [r for r in rows if r["pm_pred"] - gb < PM_SPEC_DEG and r["ngspice_ge_28"]]
        sweep.append({"guardband_deg": gb, "false_accept": len(fa), "false_reject": len(fr),
                      "accept_calls": sum(r["pm_pred"] - gb >= PM_SPEC_DEG for r in rows)})
    # Policy A (safe screening): simulate unless confidently rejected
    # (pred+gb < 28). Policy B (aggressive): simulate only boundary band
    # |pred-28| <= gb; confident accepts skip sim (false-accept risk).
    gb = GUARDBAND_DEG
    a_skip = [r for r in rows if r["pm_pred"] + gb < PM_SPEC_DEG]
    b_sim = [r for r in rows if abs(r["pm_pred"] - PM_SPEC_DEG) <= gb]
    b_skip_accept = [r for r in rows if r["pm_pred"] - gb >= PM_SPEC_DEG]
    # Illustrative pool: model grid over fence (estimated, not measured)
    pool = []
    for wf in range(40, 401, 20):
        for wmc in range(40, 401, 20):
            pm, _ = M.corrected_pm_deg(25.0, 148.0, wf, _assumed_gm_mcasc(wmc), wmc)
            pool.append(pm)
    pool_stats = {"n_grid": len(pool),
                  "confident_reject_frac": round(sum(p + gb < 28 for p in pool) / len(pool), 3),
                  "boundary_frac": round(sum(abs(p - 28) <= gb for p in pool) / len(pool), 3),
                  "confident_accept_frac": round(sum(p - gb >= 28 for p in pool) / len(pool), 3),
                  "kind": "illustrative_model_grid_assumed_op"}
    return {
     "method": "baseline = simulate all candidate x corner rows; screened = model first, simulate per policy; reduction = skipped/baseline; FA = skipped-accept that actually fails spec, FR = skipped/rejected that actually passes; rates need failing candidates in sample to be estimable",
     "measured_sample": {"n_rows": len(rows),
        "all_actual_pass": all(r["ngspice_ge_28"] for r in rows),
        "caveat": "one-sided sample (min actual PM 28.35 deg): false-accept rate is NOT estimable from it; 0 FA is absence of evidence, bounded only by rule-of-three"},
     "guardband_sweep_measured_rows": sweep,
     "policy_A_safe_screening": {"skip_confident_reject": len(a_skip), "simulate": len(rows) - len(a_skip),
        "reduction_frac": round(len(a_skip) / len(rows), 3),
        "false_reject_in_sample": sum(r["ngspice_ge_28"] for r in a_skip)},
     "policy_B_boundary_only": {"simulate_boundary": len(b_sim), "skip_confident_accept": len(b_skip_accept),
        "reduction_frac": round((len(rows) - len(b_sim)) / len(rows), 3),
        "false_accept_in_sample": sum(not r["ngspice_ge_28"] for r in b_skip_accept),
        "fa_rate_95pct_upper_bound_rule_of_three": _wilson_upper_zero(len(b_skip_accept)),
        "n_zero_fa_needed_to_claim_fa_lt_1pct_95": 299},
     "illustrative_pool": pool_stats,
     "reg_campaign_addressable": {"ac_pm_decks": 11, "total_decks": 83,
        "max_addressable_frac": round(11 / 83, 3),
        "note": "PM model cannot screen noise/SC/PSRR/startup/MC rows; verification matrices are not reducible by this method"},
     "recommendation": "Policy A only until blind holdout (incl. predicted-fail/boundary rows) + failing candidates bound FA; Policy B reduction is unproven at n=18 confident accepts (FA could still be ~17%)"}

def main():
    table = blind_table()
    lut_examples = [lut_uncertainty_pct(q, d, c, s)
                    for q in ("gm_id_per_v", "id_a", "gds_id_per_v", "cgg_per_w_f_um")
                    for d, c, s in (("nfet_03v3", "typical", True), ("nfet_03v3", "typical", False),
                                    ("pfet_03v3", "ff", True))]
    out = {"schema": "aeic-gf180-mission/continuous-next-aeic/1.0",
           "live_evals_used": 0, "ngspice_run": False, "pushed": False,
           "thresholds_unchanged": {"pm_deg": 28.0, "sndr_db": 85.0, "sc_uv": 500.0},
           "blind_holdout": table,
           "lut_regime_margins": {"policy_proposed": LUT_POLICY, "examples": lut_examples,
               "pm_wiring_examples": [pm_margin_from_lut(150, 90, c, s)
                                      for c in ("typical", "ss", "ff") for s in (True, False)]},
           "cpa_reg": cpa_reg_event(),
           "simulator_call_reduction": sim_reduction()}
    (HERE / "results.json").write_text(json.dumps(out, indent=1) + "\n")
    print("blind rows", len(table["rows"]), "abstain", len(table["abstain_rows"]),
          "hash", table["table_sha256"][:16], "verified", verify_frozen(table))
    for r in table["rows"]:
        print(r["id"], r["pm_pred_deg"], r["pred_interval_deg"], "accept" if r["accept_call_pred_minus_gb_ge_28"] else "no-accept")
    print("CPA headline", out["cpa_reg"]["headline"], out["cpa_reg"]["ledger_breakdown"])
    print(json.dumps(out["simulator_call_reduction"], indent=1))
    print(json.dumps(out["lut_regime_margins"]["pm_wiring_examples"], indent=1))

if __name__ == "__main__":
    main()
