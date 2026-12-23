#!/usr/bin/env python3
"""Mission 025 part 1 - offline trim/code-map analysis. 0 simulations.

Reads ONLY frozen autonomy016/circuit/results.json (stored D values).
Regenerates analysis_summary.json, per_seed_trim_loo.csv,
sensitivity_sweeps.csv and REPORT.md in this directory.
Stdlib only. All sensitivity rows are arithmetic ESTIMATES on the stored
11 paired values, not simulated actuator behaviour.
"""
import csv, json, math, random, statistics as st
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "autonomy016" / "circuit" / "results.json"
LSB = 25.0            # uV/code, proposed target (see REPORT reconciliation)
CLIP_LO, CLIP_HI = -2, 14   # operating codes; clip shift [-50,+350] uV
HW_LO, HW_HI = -31, 31      # sign+5-bit magnitude hardware range
GATE = 500.0

def stats(v):
    m, s = st.mean(v), st.stdev(v)
    return {"n": len(v), "values_uv": [round(x, 4) for x in v],
            "mean_uv": m, "sigma_sample_uv": s,
            "absmean_plus_3sigma_uv": abs(m) + 3 * s,
            "max_abs_uv": max(abs(x) for x in v),
            "min_uv": min(v), "max_uv": max(v)}

def rnd_half_away(x):
    return math.floor(x + 0.5) if x >= 0 else math.ceil(x - 0.5)

def code_for(raw_uv, lsb=LSB, lo=CLIP_LO, hi=CLIP_HI):
    return max(lo, min(hi, rnd_half_away(raw_uv / lsb)))

def screens(hot, cold, shift_hot, shift_cold):
    """shift_* are per-seed lists (uV). Returns compact dict."""
    h = stats([d + s for d, s in zip(hot, shift_hot)])
    c = stats([d + s for d, s in zip(cold, shift_cold)])
    return {"hot_screen_uv": h["absmean_plus_3sigma_uv"],
            "cold_screen_uv": c["absmean_plus_3sigma_uv"],
            "worst_screen_uv": max(h["absmean_plus_3sigma_uv"],
                                   c["absmean_plus_3sigma_uv"]),
            "hot_max_abs_uv": h["max_abs_uv"], "cold_max_abs_uv": c["max_abs_uv"],
            "worst_max_abs_uv": max(h["max_abs_uv"], c["max_abs_uv"]),
            "hot_mean_uv": h["mean_uv"], "cold_mean_uv": c["mean_uv"],
            "hot_sigma_uv": h["sigma_sample_uv"],
            "cold_sigma_uv": c["sigma_sample_uv"]}

def main():
    rows = json.loads(SRC.read_text())
    assert len(rows) == 23, len(rows)
    excluded = [r for r in rows if r["variant"] == "core1125"]
    assert len(excluded) == 1 and excluded[0]["name"] == "core1125_ff125_nom"
    assert excluded[0]["seed"] is None
    paired = [r for r in rows if r["variant"] == "core125"]
    assert len(paired) == 22 and all(r["valid"] and r["rc"] == 0 for r in paired)
    by = {(r["seed"], r["corner"]): r["D_pair_mean_uv"] for r in paired}
    seeds = list(range(101, 112))
    assert sorted({r["seed"] for r in paired}) == seeds
    hot = [by[(s, "ff125")] for s in seeds]
    cold = [by[(s, "ffm40")] for s in seeds]
    span = [c - h for h, c in zip(hot, cold)]          # cold - hot
    n = len(seeds)

    # ---- LOO per-die trim (reproduction target) ----
    loo, codes = [], []
    for i, s in enumerate(seeds):
        S = (sum(span) - span[i]) / (n - 1)            # span excl. seed i
        raw = -S / 2 - hot[i]                          # centre span on hot meas
        k = code_for(raw)
        codes.append(k)
        loo.append({"seed": s, "D_hot_uv": hot[i], "D_cold_uv": cold[i],
                    "span_cold_minus_hot_uv": span[i], "S_loo_uv": S,
                    "raw_code_uv": raw, "code": k, "code_shift_uv": LSB * k,
                    "clip_active": k != rnd_half_away(raw / LSB),
                    "D_hot_trim_uv": hot[i] + LSB * k,
                    "D_cold_trim_uv": cold[i] + LSB * k,
                    "cold_pred_from_hot_uv": hot[i] + LSB * k + S,
                    "cold_heldout_resid_uv": span[i] - S})
    loo_hot = stats([r["D_hot_trim_uv"] for r in loo])
    loo_cold = stats([r["D_cold_trim_uv"] for r in loo])
    assert round(loo_hot["absmean_plus_3sigma_uv"], 2) == 338.95, loo_hot
    assert round(loo_cold["absmean_plus_3sigma_uv"], 2) == 352.02, loo_cold
    assert round(max(loo_hot["max_abs_uv"], loo_cold["max_abs_uv"]), 2) == 331.82
    assert codes == [7, 0, 6, 0, 10, 7, 4, 4, 9, 7, 0], codes
    assert not any(r["clip_active"] for r in loo)

    base_shift = [LSB * k for k in codes]
    sens = []   # long-form sensitivity rows for CSV
    def add(family, setting, hot_sh, cold_sh, note=""):
        r = screens(hot, cold, hot_sh, cold_sh)
        sens.append({"family": family, "setting": setting, **r, "note": note})
        return r

    # ---- Case 1: global (one fixed shift/code for every die) ----
    # continuous minimax shift + best quantised code in operating clip
    mh, mc = st.mean(hot), st.mean(cold)
    sh_, sc_ = stats(hot)["sigma_sample_uv"], stats(cold)["sigma_sample_uv"]
    # worst(s)=max(|mh+s|+3sh, |mc+s|+3sc); minimax by deterministic scan
    cand = [x / 1000 for x in range(-400000, 400001)]
    s_star = min(cand, key=lambda s: max(abs(mh + s) + 3 * sh_, abs(mc + s) + 3 * sc_))
    global_cont = add("case_global_continuous", f"shift={s_star:.2f}uV",
                      [s_star] * n, [s_star] * n, "minimax common shift, 1 DOF")
    gq = min(range(CLIP_LO, CLIP_HI + 1),
             key=lambda k: screens(hot, cold, [LSB * k] * n, [LSB * k] * n)["worst_screen_uv"])
    global_quant = add("case_global_quantised", f"code={gq} shift={LSB*gq:.0f}uV",
                       [LSB * gq] * n, [LSB * gq] * n, "best single code in clip")
    # feasible common-shift intervals for the screen
    def interval(m, s):
        r = GATE - 3 * s
        return [-m - r, -m + r]
    iv_h, iv_c = interval(mh, sh_), interval(mc, sc_)
    gap = iv_h[0] - iv_c[1]

    # ---- Case 2: per-die fixed code (LOO above) ----
    case_perdie = add("case_per_die_loo", "codes=" + ",".join(map(str, codes)),
                      base_shift, base_shift, "LOO span, hot measurement only")

    # ---- Case 3: temperature compensation ----
    # 3a global temp-dependent shift (2 DOF, no per-die info), quantised codes
    kh = rnd_half_away(-mh / LSB); kc = rnd_half_away(-mc / LSB)
    case_temp_global = add("case_tempcomp_global", f"hot_code={kh} cold_code={kc}",
                           [LSB * kh] * n, [LSB * kc] * n,
                           "codes outside operating clip: authority comparison only")
    case_temp_global_cont = add("case_tempcomp_global_continuous",
                                f"hot_shift={-mh:.2f} cold_shift={-mc:.2f}",
                                [-mh] * n, [-mc] * n, "mean-centred each corner")
    # 3b per-die + temp-dependent code (upper bound; code re-chosen per corner)
    ch = [code_for(-h, lo=HW_LO, hi=HW_HI) for h in hot]
    cc = [code_for(-c, lo=HW_LO, hi=HW_HI) for c in cold]
    case_temp_perdie = add("case_tempcomp_per_die_upper_bound",
                           f"hot_codes={ch} cold_codes={cc}",
                           [LSB * k for k in ch], [LSB * k for k in cc],
                           "quantisation-only residual; needs recal/temp law")

    # ---- Negative controls (same code multiset, wrong die / wrong sign) ----
    neg = {}
    rots = []
    for r in range(1, n):
        rc = codes[r:] + codes[:r]
        res = add("negative_control_rotation", f"rotate_by_{r}",
                  [LSB * k for k in rc], [LSB * k for k in rc],
                  "code of another die; same mean shift")
        rots.append(res)
    neg["rotation_worst_screen_range_uv"] = [min(x["worst_screen_uv"] for x in rots),
                                             max(x["worst_screen_uv"] for x in rots)]
    neg["rotation_best"] = min(rots, key=lambda x: x["worst_screen_uv"])
    neg["reversed"] = add("negative_control_reversed", "codes_reversed",
                          [LSB * k for k in codes[::-1]],
                          [LSB * k for k in codes[::-1]])
    neg["sign_flipped"] = add("negative_control_sign_flip", "shift=-code*25uV",
                              [-s for s in base_shift], [-s for s in base_shift])
    neg["zero_code"] = add("negative_control_zero", "code=0 all dies",
                           [0.0] * n, [0.0] * n, "untrimmed reproduction")

    # ---- Held-out cold invariance ----
    resid = [r["cold_heldout_resid_uv"] for r in loo]   # span_i - S_loo_i
    held = {"resid_uv": resid, "mean_uv": st.mean(resid),
            "sigma_sample_uv": st.stdev(resid),
            "max_abs_uv": max(abs(x) for x in resid),
            "worst_seed": seeds[max(range(n), key=lambda i: abs(resid[i]))]}
    # split-half: span from one half, codes+cold evaluated on the other
    splits = []
    for name, tr, te in [("train101-105_test106-111", range(5), range(5, 11)),
                         ("train106-111_test101-105", range(5, 11), range(5))]:
        S = st.mean([span[i] for i in tr])
        ks = [code_for(-S / 2 - hot[i]) for i in te]
        r = screens([hot[i] for i in te], [cold[i] for i in te],
                    [LSB * k for k in ks], [LSB * k for k in ks])
        splits.append({"split": name, "S_train_uv": S, "test_codes": ks, **r})
        sens.append({"family": "heldout_split_half", "setting": name, **r,
                     "note": f"S_train={S:.2f}uV codes={ks}"})
    # no-cold-at-all: nominal prior span 632.18 uV (autonomy015 nominal
    # ff125 -424.40 / ff-40 +207.78, via mission024 candidates.json)
    prior_span = 207.78 - (-424.40)
    ks_prior = [code_for(-prior_span / 2 - h) for h in hot]
    prior = add("heldout_prior_span_no_cold", f"S_prior={prior_span:.2f}uV",
                [LSB * k for k in ks_prior], [LSB * k for k in ks_prior],
                f"codes={ks_prior}")
    held["split_half"] = splits
    held["prior_span"] = {"S_uv": prior_span, "codes": ks_prior,
                          "codes_changed_vs_loo": [seeds[i] for i in range(n)
                                                   if ks_prior[i] != codes[i]],
                          **prior}

    # ---- Sensitivity: gain error (actual LSB != 25 uV) ----
    gain = []
    for g in [-0.40, -0.30, -0.20, -0.10, -0.05, 0.0, 0.05, 0.10, 0.20, 0.30, 0.40]:
        lsb_a = LSB * (1 + g)
        # open loop: code chosen assuming 25 uV, actuator delivers lsb_a
        r = add("gain_error_open_loop", f"g={g:+.0%} LSB={lsb_a:.2f}uV",
                [lsb_a * k for k in codes], [lsb_a * k for k in codes],
                "code fixed from nominal-LSB calculation")
        # slope-calibrated: 2-point cal measures lsb_a, code re-chosen, clip in codes
        ks = [code_for(loo[i]["raw_code_uv"], lsb=lsb_a) for i in range(n)]
        r2 = add("gain_error_slope_calibrated", f"g={g:+.0%} LSB={lsb_a:.2f}uV",
                 [lsb_a * k for k in ks], [lsb_a * k for k in ks],
                 f"codes={ks} clip[-2,14] in code units")
        gain.append({"g": g, "lsb_uv": lsb_a, "open_loop": r,
                     "slope_calibrated": r2, "slope_cal_codes": ks})

    # ---- Sensitivity: drift ----
    drift = []
    for f in [-0.20, -0.10, -0.05, 0.0, 0.05, 0.10, 0.20]:
        # fractional actuator drift at cold relative to hot (shift scales)
        r = add("drift_fractional_cold_vs_hot", f"f={f:+.0%}",
                base_shift, [s * (1 + f) for s in base_shift],
                "cold shift = code*25*(1+f), hot nominal")
        drift.append({"kind": "fractional_cold", "f": f, **r})
    for a in [-50, -25, -10, 0, 10, 25, 50]:
        r = add("drift_common_absolute", f"a={a:+d}uV both corners",
                [s + a for s in base_shift], [s + a for s in base_shift],
                "ageing/offset drift common to both corners")
        drift.append({"kind": "common_abs", "a_uv": a, **r})
        r = add("drift_differential_absolute", f"cold_extra={a:+d}uV hot=0",
                base_shift, [s + a for s in base_shift],
                "temperature-dependent offset drift")
        drift.append({"kind": "differential_abs", "a_uv": a, **r})

    # ---- Sensitivity: calibration measurement uncertainty (arithmetic MC) ----
    rng = random.Random(20251223)
    meas = []
    TRIALS = 5000
    for sig in [0, 5, 10, 15, 25, 50]:
        worst = []
        for _ in range(TRIALS):
            ks = [code_for(-loo[i]["S_loo_uv"] / 2 - (hot[i] + rng.gauss(0, sig)))
                  for i in range(n)]
            worst.append(screens(hot, cold, [LSB * k for k in ks],
                                 [LSB * k for k in ks])["worst_screen_uv"])
        worst.sort()
        row = {"sigma_meas_uv": sig, "trials": TRIALS,
               "worst_screen_mean_uv": st.mean(worst),
               "worst_screen_p95_uv": worst[int(0.95 * TRIALS)],
               "worst_screen_p99_uv": worst[int(0.99 * TRIALS)],
               "worst_screen_max_uv": worst[-1],
               "frac_worst_screen_gt500": sum(w > GATE for w in worst) / TRIALS}
        meas.append(row)
        sens.append({"family": "measurement_uncertainty_mc",
                     "setting": f"sigma={sig}uV trials={TRIALS}",
                     "hot_screen_uv": "", "cold_screen_uv": "",
                     "worst_screen_uv": row["worst_screen_mean_uv"],
                     "hot_max_abs_uv": "", "cold_max_abs_uv": "",
                     "worst_max_abs_uv": row["worst_screen_max_uv"],
                     "hot_mean_uv": "", "cold_mean_uv": "",
                     "hot_sigma_uv": "", "cold_sigma_uv": "",
                     "note": f"mean worst screen; p95={row['worst_screen_p95_uv']:.2f} "
                             f"p99={row['worst_screen_p99_uv']:.2f} "
                             f"max={row['worst_screen_max_uv']:.2f} "
                             f"P(>500)={row['frac_worst_screen_gt500']:.4f}"})

    # ---- Sensitivity: clipping / lot-mean shift ----
    clip_rows = []
    for lo, hi in [(-2, 14), (-2, 10), (-2, 7), (0, 14), (0, 10), (2, 14), (-31, 31)]:
        ks = [code_for(loo[i]["raw_code_uv"], lo=lo, hi=hi) for i in range(n)]
        r = add("clipping_bounds", f"codes[{lo},{hi}]",
                [LSB * k for k in ks], [LSB * k for k in ks], f"codes={ks}")
        clip_rows.append({"lo": lo, "hi": hi, "codes": ks,
                          "n_clipped": sum(1 for i in range(n)
                                           if ks[i] != rnd_half_away(loo[i]["raw_code_uv"] / LSB)),
                          **r})
    lot = []
    for L in [-300, -200, -100, -50, 0, 50, 100, 200, 300]:
        # whole population D shifted by L (lot mean), code re-chosen, clip fixed
        ks = [code_for(-loo[i]["S_loo_uv"] / 2 - (hot[i] + L)) for i in range(n)]
        r = screens([h + L for h in hot], [c + L for c in cold],
                    [LSB * k for k in ks], [LSB * k for k in ks])
        sens.append({"family": "clipping_lot_mean_shift", "setting": f"L={L:+d}uV",
                     **r, "note": f"codes={ks}"})
        lot.append({"lot_shift_uv": L, "codes": ks,
                    "n_clipped": sum(1 for i in range(n)
                                     if ks[i] != rnd_half_away(
                                         (-loo[i]["S_loo_uv"] / 2 - (hot[i] + L)) / LSB)),
                    **r})

    # ---- Sensitivity: zero-code loading (ESTIMATES, parametric) ----
    # Even at code 0 both output mirror drains sit on nd1c/nd2c. Modelled as
    # an added input-referred offset L0 (common and/or differential), and
    # equivalently a differential leakage dI = L0 * gm_in.
    zero = []
    for L0 in [-50, -25, -10, 0, 10, 25, 50]:
        r = add("zero_code_loading_common", f"L0={L0:+d}uV both corners",
                [s + L0 for s in base_shift], [s + L0 for s in base_shift],
                "estimate: loading offset present even at code 0")
        zero.append({"kind": "common", "L0_uv": L0, **r})
        r = add("zero_code_loading_differential", f"L0_hot={L0:+d}uV L0_cold=0",
                [s + L0 for s in base_shift], base_shift,
                "estimate: hot-only leakage/loading (ff125 worst case)")
        zero.append({"kind": "hot_only", "L0_uv": L0, **r})
    leak = [{"dI_nA": dI,
             "L0_uv_at_gm_mS": {str(gm): dI / gm for gm in (0.6, 0.8, 1.0)}}
            for dI in (0, 1, 2, 5, 10, 20)]  # uV = nA / mS

    summary = {
        "mission": "025 part1 offline, 0 sims, no push",
        "source": "autonomy016/circuit/results.json (23 rows; core1125 excluded)",
        "seeds": seeds, "gate_uv": GATE,
        "code_map": {"format": "sign+5bit magnitude", "lsb_target_uv": LSB,
                     "hardware_codes": [HW_LO, HW_HI],
                     "hardware_range_uv": [HW_LO * LSB, HW_HI * LSB],
                     "operating_codes": [CLIP_LO, CLIP_HI],
                     "operating_clip_uv": [CLIP_LO * LSB, CLIP_HI * LSB],
                     "loo_codes_used": codes,
                     "candidateA_earlier": {"lsb_uv": 20, "range_uv": [-620, 620],
                                            "Iu_nA": 16, "gm_mS": 0.8},
                     "reconciled_Iu_nA_at_gm0p8mS": 20.0},
        "untrimmed": {"hot_ff125": stats(hot), "cold_ffm40": stats(cold),
                      "span_cold_minus_hot": stats(span),
                      "correlation_hot_cold": st.correlation(hot, cold)},
        "case1_global": {"continuous_minimax_shift_uv": s_star,
                         "continuous": global_cont,
                         "best_quantised_code": gq, "quantised": global_quant,
                         "feasible_shift_interval_hot_uv": iv_h,
                         "feasible_shift_interval_cold_uv": iv_c,
                         "interval_gap_uv": gap, "feasible": gap <= 0},
        "case2_per_die_loo": {"hot": loo_hot, "cold": loo_cold,
                              "worst_max_abs_uv": max(loo_hot["max_abs_uv"],
                                                      loo_cold["max_abs_uv"]),
                              **case_perdie},
        "case3_tempcomp": {"global_quantised": case_temp_global,
                           "global_continuous": case_temp_global_cont,
                           "per_die_upper_bound": case_temp_perdie},
        "negative_controls": neg,
        "heldout_cold_invariance": held,
        "sensitivity": {"gain_error": gain, "drift": drift,
                        "measurement_uncertainty_mc": meas,
                        "clipping_bounds": clip_rows, "lot_mean_shift": lot,
                        "zero_code_loading": zero,
                        "zero_code_leakage_equiv": leak},
    }
    (HERE / "analysis_summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    with open(HERE / "per_seed_trim_loo.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(loo[0].keys())); w.writeheader()
        for r in loo:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v)
                        for k, v in r.items()})
    with open(HERE / "sensitivity_sweeps.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sens[0].keys())); w.writeheader()
        for r in sens:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v)
                        for k, v in r.items()})
    write_report(summary, loo, sens)
    print(f"LOO hot {loo_hot['absmean_plus_3sigma_uv']:.2f} "
          f"cold {loo_cold['absmean_plus_3sigma_uv']:.2f} "
          f"worst|D| {summary['case2_per_die_loo']['worst_max_abs_uv']:.2f}")
    print(f"global quant code {gq} worst {global_quant['worst_screen_uv']:.2f}; "
          f"tempcomp-global worst {case_temp_global['worst_screen_uv']:.2f}; "
          f"neg-rot worst range {neg['rotation_worst_screen_range_uv']}")

def f2(x): return f"{x:.2f}"

def write_report(S, loo, sens):
    u, g, p, t = S["untrimmed"], S["case1_global"], S["case2_per_die_loo"], S["case3_tempcomp"]
    neg, held = S["negative_controls"], S["heldout_cold_invariance"]
    gain = {r["g"]: r for r in S["sensitivity"]["gain_error"]}
    meas = S["sensitivity"]["measurement_uncertainty_mc"]
    lot = {r["lot_shift_uv"]: r for r in S["sensitivity"]["lot_mean_shift"]}
    lines = []
    A = lines.append
    A("# Mission 025 part 1 — offline trim analysis + code-map sensitivity (0 sims)")
    A("")
    A("**Offline arithmetic only: 0 simulations, no push, no frozen file edited.** "
      "Source: `autonomy016/circuit/results.json`, 23 rows; the 22 core125 paired-MC "
      "rows (seeds 101–111 × ff125/ff−40, same mismatch realisation per seed pair) are "
      "reproduced and `core1125_ff125_nom` (recentre nominal, no seed) is excluded. "
      "Gate unchanged: per corner |mean|+3σ_sample ≤ 500 µV **and** max|D| ≤ 500 µV. "
      "Reproduce: `python3 analysis025.py` (stdlib only) regenerates this report, "
      "`analysis_summary.json`, `per_seed_trim_loo.csv`, `sensitivity_sweeps.csv`. "
      "Every sensitivity number is an **estimate** on the stored values, not a "
      "simulated actuator. n=11 seen seeds: screen, not qualification.")
    A("")
    A("## 0. Proposed code map (reconciled)")
    A("")
    A("- Format: **sign + 5-bit magnitude**, codes −31…+31 (Candidate A topology, "
      "post-demodulation injection at nd1c/nd2c, mission024).")
    A("- **LSB target 25 µV/code** (not Candidate A's earlier 20 µV). Reconciliation: "
      "Candidate A sized Iu=16 nA at gm_in≈0.8 mS [E] ⇒ 20 µV, range ±620 µV. The LOO "
      "arithmetic that closes the gate (mission024, reproduced §2) used 25 µV steps "
      "with clip [−50,+350] µV, so the actuator must be re-targeted to that map or "
      "the arithmetic redone. At gm=0.8 mS, 25 µV needs **Iu=20 nA** output "
      "(ref-side unit 320 nA at 16:1, shared ref 5.12 µA [E], +25% trim power vs "
      "Candidate A estimate); equivalently 16 nA only if gm_in=0.64 mS. gm_in is "
      "still unextracted [U] — Iu is the bounded parameter absorbing gm error, and "
      "§5 sweeps the resulting gain error. Quantisation ±12.5 µV (was ±10).")
    A("- Hardware range ±31×25 = **±775 µV** nominal. **Operating codes −2…+14** "
      "(clip shift [−50,+350] µV); codes −31…−3 and +15…+31 are reserved headroom "
      "for lot-mean shift / gain error / other corners and are **not** credited in "
      "any screen below. LOO codes actually used: "
      + ",".join(map(str, S["code_map"]["loo_codes_used"])) + " (0…+10).")
    A("")
    A("## 1. Untrimmed reproduction")
    A("")
    A("| corner | mean µV | σ µV | \\|mean\\|+3σ µV | max\\|D\\| µV | gate |")
    A("|---|---|---|---|---|---|")
    for name, k in [("FF 3.6 V +125 °C", "hot_ff125"), ("FF 3.6 V −40 °C", "cold_ffm40")]:
        v = u[k]
        A(f"| {name} | {f2(v['mean_uv'])} | {f2(v['sigma_sample_uv'])} | "
          f"**{f2(v['absmean_plus_3sigma_uv'])}** | {f2(v['max_abs_uv'])} | "
          f"{'FAIL' if v['absmean_plus_3sigma_uv'] > 500 or v['max_abs_uv'] > 500 else 'thin pass'} |")
    sp = u["span_cold_minus_hot"]
    A("")
    A(f"Paired span Dcold−Dhot = **{f2(sp['mean_uv'])} ± {f2(sp['sigma_sample_uv'])} µV**, "
      f"corr(hot,cold)={u['correlation_hot_cold']:.4f}: one shared per-die mismatch "
      "component (σ≈94 µV) shifted by a near-constant ≈630 µV temperature span.")
    A("")
    A("## 2. Three cases")
    A("")
    A("| case | DOF / info used | hot screen | cold screen | worst max\\|D\\| | verdict |")
    A("|---|---|---|---|---|---|")
    A(f"| 1 global continuous shift {f2(g['continuous_minimax_shift_uv'])} µV | 1, population | "
      f"{f2(g['continuous']['hot_screen_uv'])} | {f2(g['continuous']['cold_screen_uv'])} | "
      f"{f2(g['continuous']['worst_max_abs_uv'])} | FAIL |")
    A(f"| 1 global quantised code {g['best_quantised_code']:+d} ({25*g['best_quantised_code']:+d} µV) | 1, population | "
      f"{f2(g['quantised']['hot_screen_uv'])} | {f2(g['quantised']['cold_screen_uv'])} | "
      f"{f2(g['quantised']['worst_max_abs_uv'])} | FAIL |")
    A(f"| 2 per-die fixed code, LOO | 11 codes, hot meas/die | **{f2(p['hot_screen_uv'])}** | "
      f"**{f2(p['cold_screen_uv'])}** | **{f2(p['worst_max_abs_uv'])}** | pass (arithmetic) |")
    A(f"| 3a temp-comp, global codes hot+17/cold−8 | 2, population+T | "
      f"{f2(t['global_quantised']['hot_screen_uv'])} | {f2(t['global_quantised']['cold_screen_uv'])} | "
      f"{f2(t['global_quantised']['worst_max_abs_uv'])} | pass (arithmetic) |")
    A(f"| 3b temp-comp + per-die (upper bound) | 22 codes, meas/die/corner | "
      f"{f2(t['per_die_upper_bound']['hot_screen_uv'])} | {f2(t['per_die_upper_bound']['cold_screen_uv'])} | "
      f"{f2(t['per_die_upper_bound']['worst_max_abs_uv'])} | quantisation only |")
    A("")
    A(f"Case 1 infeasibility is exact: a common shift passes the screen iff "
      f"s∈[{f2(g['feasible_shift_interval_hot_uv'][0])},{f2(g['feasible_shift_interval_hot_uv'][1])}] µV (hot) "
      f"and s∈[{f2(g['feasible_shift_interval_cold_uv'][0])},{f2(g['feasible_shift_interval_cold_uv'][1])}] µV (cold) — "
      f"disjoint by **{f2(g['interval_gap_uv'])} µV**. No global trim, however chosen, closes both corners.")
    A("")
    A("Case 2 definition (LOO): S_i = mean span of the other 10 seeds; "
      "code_i = clip(round((−S_i/2 − Dhot_i)/25), −2, +14); same code added at both "
      "temperatures. It absorbs each die's shared mismatch and centres the ≈630 µV "
      "span at ≈∓315 µV; it does **not** shrink the span. Residual σ "
      f"(hot {f2(p['hot_sigma_uv'])}, cold {f2(p['cold_sigma_uv'])} µV) is quantisation + span spread only.")
    A("")
    A("| seed | Dhot | Dcold | span | S_i LOO | raw µV | code | Dhot+code | Dcold+code |")
    A("|---|---|---|---|---|---|---|---|---|")
    for r in loo:
        A(f"| {r['seed']} | {f2(r['D_hot_uv'])} | {f2(r['D_cold_uv'])} | "
          f"{f2(r['span_cold_minus_hot_uv'])} | {f2(r['S_loo_uv'])} | {f2(r['raw_code_uv'])} | "
          f"{r['code']:+d} | {f2(r['D_hot_trim_uv'])} | {f2(r['D_cold_trim_uv'])} |")
    A("")
    A(f"**Reproduced: hot screen {f2(p['hot_screen_uv'])} µV, cold screen "
      f"{f2(p['cold_screen_uv'])} µV, worst trimmed max|D| {f2(p['worst_max_abs_uv'])} µV** "
      "(seed 107 cold), clip never active. Case 3a shows temperature compensation "
      "*alone* (no per-die info) also passes arithmetically because it removes the "
      "630 µV span, leaving σ≈92–96 µV — but it needs a temperature law/recal loop "
      "and codes +17/−8, outside the operating clip; 3b is the recal-per-corner "
      "upper bound. Case 2 needs neither: one factory code per die. That is the "
      "mechanism Gate 2 must test (actuator stability), not span shrink.")
    A("")
    A("## 3. Negative controls")
    A("")
    A(f"Same code multiset, wrong die (10 cyclic rotations): worst-corner screen "
      f"{f2(neg['rotation_worst_screen_range_uv'][0])}–{f2(neg['rotation_worst_screen_range_uv'][1])} µV, "
      f"every rotation FAILs (best rotation still "
      f"{f2(neg['rotation_best']['worst_screen_uv'])} µV). Reversed assignment: "
      f"{f2(neg['reversed']['worst_screen_uv'])} µV worst screen. Sign-flipped shift: "
      f"{f2(neg['sign_flipped']['worst_screen_uv'])} µV. Zero code reproduces untrimmed "
      f"({f2(neg['zero_code']['hot_screen_uv'])}/{f2(neg['zero_code']['cold_screen_uv'])} µV). "
      "Mean shift is identical in rotations/reversal, so the Case-2 improvement is "
      "per-die information, not centring. A sign error in the actuator is catastrophic "
      "and must be caught by the 2-point slope calibration / Gate 2 sign screen.")
    A("")
    A("## 4. Held-out cold invariance")
    A("")
    A(f"Code uses hot D only; cold is predicted as Dhot+code+S_i. Held-out residual "
      f"(actual−predicted cold = span_i−S_i): mean {f2(held['mean_uv'])} µV, "
      f"σ {f2(held['sigma_sample_uv'])} µV, max|resid| {f2(held['max_abs_uv'])} µV "
      f"(seed {held['worst_seed']}). Split-half (span trained on one half, codes and "
      "cold evaluated on the other):")
    for s in held["split_half"]:
        A(f"- {s['split']}: S_train={f2(s['S_train_uv'])} µV, hot screen "
          f"{f2(s['hot_screen_uv'])}, cold screen {f2(s['cold_screen_uv'])}, "
          f"worst max|D| {f2(s['worst_max_abs_uv'])} µV.")
    pr = held["prior_span"]
    A(f"- No cold data at all: nominal prior span {f2(pr['S_uv'])} µV "
      f"(autonomy015 nominal −424.40/+207.78) changes code only for seed(s) "
      f"{pr['codes_changed_vs_loo']} (raw code near a rounding boundary); screens "
      f"{f2(pr['hot_screen_uv'])}/{f2(pr['cold_screen_uv'])} µV, worst max|D| "
      f"{f2(pr['worst_max_abs_uv'])} µV. Cold invariance is not an artefact of fitting "
      "S on the same seeds — but n=11, ff only; ss/tt span invariance is untested [U].")
    A("")
    A("## 5. Code-map sensitivity (estimates; full sweeps in sensitivity_sweeps.csv)")
    A("")
    A("### 5.1 Gain error — actual LSB ≠ 25 µV")
    A("")
    A("| gain err | LSB µV | open-loop worst screen | slope-calibrated worst screen |")
    A("|---|---|---|---|")
    for gg in [-0.40, -0.20, -0.10, 0.0, 0.10, 0.20, 0.40]:
        r = gain[gg]
        A(f"| {gg:+.0%} | {f2(r['lsb_uv'])} | {f2(r['open_loop']['worst_screen_uv'])} | "
          f"{f2(r['slope_calibrated']['worst_screen_uv'])} |")
    A("")
    A("Open loop = code computed assuming 25 µV (includes the Candidate-A 20 µV "
      "point at −20%: worst screen "
      f"{f2(gain[-0.20]['open_loop']['worst_screen_uv'])} µV, still inside gate on this sample). "
      "Slope-calibrated = 2-point cal measures the true LSB and re-chooses the code "
      "(clip in code units −2…+14, so at low LSB the +350 µV end is unreachable: "
      "that, not quantisation, is the binding term). Either way ±20% gain error "
      "does not break the arithmetic screen; it eats margin asymmetrically "
      "(cold screen grows fastest for positive gain error, since codes are ≥0 here).")
    A("")
    A("### 5.2 Drift")
    A("")
    A("Fractional cold-vs-hot actuator drift f (cold shift = code·25·(1+f)): "
      + "; ".join(f"f={r['f']:+.0%}→cold {f2(r['cold_screen_uv'])}"
                  for r in S["sensitivity"]["drift"] if r["kind"] == "fractional_cold")
      + " µV. Common absolute drift a (both corners) moves the two screens in "
      "opposite directions (span centred at ∓315 µV): "
      + "; ".join(f"a={r['a_uv']:+d}→worst {f2(r['worst_screen_uv'])}"
                  for r in S["sensitivity"]["drift"] if r["kind"] == "common_abs")
      + " µV. Differential (cold-only) drift: "
      + "; ".join(f"{r['a_uv']:+d}→cold {f2(r['cold_screen_uv'])}"
                  for r in S["sensitivity"]["drift"] if r["kind"] == "differential_abs")
      + " µV. Budget read: ±30 µV drift (Candidate A budget) keeps worst screen "
      "≲385 µV; positive differential drift would need ≈+148 µV to break 500 on this sample "
      "— margin is real but this is arithmetic, not a drift measurement.")
    A("")
    A("### 5.3 Calibration measurement uncertainty (arithmetic MC, 5000 trials/σ, seed 20251223)")
    A("")
    A("| σ_meas µV | mean worst screen | p95 | p99 | max | P(worst>500) |")
    A("|---|---|---|---|---|---|")
    for r in meas:
        A(f"| {r['sigma_meas_uv']} | {f2(r['worst_screen_mean_uv'])} | "
          f"{f2(r['worst_screen_p95_uv'])} | {f2(r['worst_screen_p99_uv'])} | "
          f"{f2(r['worst_screen_max_uv'])} | {r['frac_worst_screen_gt500']:.4f} |")
    A("")
    A("σ_meas ≤15 µV (Candidate A test requirement) is comfortably absorbed; "
      "σ_meas=50 µV (2 LSB) breaks the screen in ~19% of arithmetic trials. "
      "Measurement repeatability is therefore a hard test requirement, not a nicety.")
    A("")
    A("### 5.4 Clipping and lot-mean shift")
    A("")
    A("Narrowing clip to [−2,+10] or [0,+14] changes nothing on this sample "
      "(codes used 0…+10); [−2,+7] or [+2,+14] degrade worst screen to "
      + "/".join(f2(r["worst_screen_uv"]) for r in S["sensitivity"]["clipping_bounds"]
                 if (r["lo"], r["hi"]) in [(-2, 7), (2, 14)])
      + " µV. Lot-mean shift L (population D shifted, code re-chosen, clip fixed): "
      + "; ".join(f"L={L:+d}→worst {f2(lot[L]['worst_screen_uv'])} "
                  f"({lot[L]['n_clipped']}/11 clipped)"
                  for L in [-300, -200, -100, 0, 100, 200, 300])
      + " µV. The asymmetric clip [−50,+350] tolerates ≈−100 µV lot shift for free "
      "but clips already at +100 µV — the reserved codes +15…+31 / −31…−3 exist "
      "precisely for this; releasing them is a separate decision needing ss/tt and "
      "lot data, not assumed here.")
    A("")
    A("### 5.5 Zero-code loading (parametric estimate)")
    A("")
    A("Both output-mirror drains remain connected to nd1c/nd2c at code 0 "
      "(Candidate A), so loading/leakage offset L0 exists even untrimmed. "
      "Common L0: "
      + "; ".join(f"{r['L0_uv']:+d}→worst {f2(r['worst_screen_uv'])}"
                  for r in S["sensitivity"]["zero_code_loading"] if r["kind"] == "common")
      + " µV. Hot-only L0 (ff125 leakage worst case): "
      + "; ".join(f"{r['L0_uv']:+d}→hot {f2(r['hot_screen_uv'])}"
                  for r in S["sensitivity"]["zero_code_loading"] if r["kind"] == "hot_only")
      + " µV. Equivalence L0=ΔI_leak/gm_in: ΔI=1/2/5/10/20 nA ⇒ "
      "1.25/2.5/6.25/12.5/25 µV at gm=0.8 mS (÷0.6 mS: ×1.33). Candidate A budget "
      "ΔI≤2 nA ⇒ L0≤2.5 µV, negligible **iff** met at ff125; 20 nA differential "
      "leakage = 1 LSB. Capacitive loading (few fF [E]) is not in this arithmetic "
      "and must be screened in Gate 2 (ripple/excursion/plateau), not assumed away.")
    A("")
    A("## 6. What this does not show")
    A("")
    A("- No actuator exists in a deck yet: gain, sign, drift, leakage, loading, "
      "monotonicity, noise and settling impact are all unmeasured. Gate 2 "
      "(`../experiment/PREREGISTRATION.md`) is the first test.")
    A("- ff corner only, n=11 seen seeds, mismatch only (global/process off in "
      "source decks), D as stored (2 dp). ss/tt, supply, ageing, other OTAs/channels "
      "untested. Production HOLD; 12 blockers open / 0 retired; flicker fnoicor=1, "
      "20 mV, AFE fit, foundry DRC TOOL_BLOCKED, POR/security FAILs retained.")
    A("- Calibration temperature: LOO used the hot measurement. A 27 °C factory cal "
      "(Candidate A) needs D(27 °C) per die + span-to-27 °C invariance evidence; "
      "not in this data. Do not silently substitute.")
    (HERE / "REPORT.md").write_text("\n".join(lines) + "\n")

if __name__ == "__main__":
    main()
