#!/usr/bin/env python3
"""Mission026 part2 calibration analysis. Offline arithmetic, 0 sims.
Reads params026.json (single versioned parameter set) + autonomy016 results.
Regenerates REPORT.md, analysis_summary.json, per_seed_codes.csv, sensitivity.csv.
Stdlib only. Assertions reproduce mission025-checkpoint 20uV numbers."""
import csv, json, math, random, statistics as st
from pathlib import Path
HERE = Path(__file__).resolve().parent
P = json.loads((HERE / "params026.json").read_text())
CM, CAL, PW, EXP = P["code_map"], P["calibration"], P["power"], P["expected_reproduction"]
rows = json.loads((HERE / P["source"]["results_json"]).resolve().read_text())
sel = [r for r in rows if r.get("variant") == P["source"]["variant"] and r.get("seed") in P["source"]["seeds"]]
hot = {r["seed"]: r["D_pair_mean_uv"] for r in sel if r["corner"] == P["source"]["hot_corner"]}
cold = {r["seed"]: r["D_pair_mean_uv"] for r in sel if r["corner"] == P["source"]["cold_corner"]}
seeds = P["source"]["seeds"]; assert len(hot) == len(cold) == 11, (len(hot), len(cold))
H = [hot[s] for s in seeds]; C = [cold[s] for s in seeds]; span = [c - h for h, c in zip(H, C)]

def scr(v): return {"mean": st.mean(v), "sigma": st.stdev(v), "screen": abs(st.mean(v)) + 3 * st.stdev(v), "max_abs": max(abs(x) for x in v)}
def clip(c, w): return max(w[0], min(w[1], c))
def loo(lsb, window, lot=0.0):
    codes, raw = [], []
    for i in range(11):
        S = st.mean([span[j] for j in range(11) if j != i])
        r = (-S / 2 - (H[i] + lot)) / lsb; raw.append(r); codes.append(clip(round(r), window))
    return codes, raw, scr([H[i] + lot + codes[i] * lsb for i in range(11)]), scr([C[i] + lot + codes[i] * lsb for i in range(11)])
def target_codes(target, base, lsb, window):
    codes = [clip(round((target - b) / lsb), window) for b in base]
    return codes, scr([H[i] + codes[i] * lsb for i in range(11)]), scr([C[i] + codes[i] * lsb for i in range(11)])

lsb, strict, cover = CM["lsb_nominal_uv"], tuple(CM["strict_inside_codes"]), tuple(CM["covering_codes"])
loo_s = loo(lsb, strict); loo_c = loo(lsb, cover)
hist = loo(CM["historical_lsb_uv"], tuple(CM["historical_25uv_codes"]))
tgt = CAL["target_27c_uv"]
t193_hw = target_codes(tgt, H, lsb, tuple(CM["hardware_codes"]))   # -193 misapplied at hot meas
t193_strict = target_codes(tgt, H, lsb, strict); t193_cover = target_codes(tgt, H, lsb, cover)
# 27C identity illustrations: assumed D27 from nominal deltas
d27_via_hot = [h + (CAL["tt27_nominal_uv"] - CAL["ff125_nominal_uv"]) for h in H]
d27_via_cold = [c + (CAL["tt27_nominal_uv"] - CAL["ffm40_nominal_uv"]) for c in C]
id_hot = target_codes(tgt, d27_via_hot, lsb, strict); id_cold = target_codes(tgt, d27_via_cold, lsb, strict)
# assertions vs checkpoint
tol = EXP["tol_uv"]
assert loo_s[0] == EXP["loo20_codes"] and abs(loo_s[2]["screen"] - EXP["loo20_hot_screen_uv"]) < tol
assert abs(loo_s[3]["screen"] - EXP["loo20_cold_screen_uv"]) < tol
assert abs(max(loo_s[2]["max_abs"], loo_s[3]["max_abs"]) - EXP["loo20_worst_max_abs_uv"]) < tol
assert abs(hist[2]["screen"] - EXP["hist25_hot_screen_uv"]) < tol and abs(hist[3]["screen"] - EXP["hist25_cold_screen_uv"]) < tol
assert abs(t193_hw[2]["screen"] - EXP["target193_hot_applied_cold_screen_uv"]) < tol
assert t193_hw[0][seeds.index(105)] == EXP["target193_seed105_code"]
code14 = {k: P["nominal_priors"][k]["D_uv"] + PW["gate2_code"] * lsb for k in ("ff125", "ffm40")}
assert abs(code14["ff125"] - EXP["code14_hot_pred_uv"]) < tol and abs(code14["ffm40"] - EXP["code14_cold_pred_uv"]) < tol

# sensitivities
sens = []
def add(fam, setting, hs, cs, note=""):
    sens.append({"family": fam, "setting": setting, "hot_screen_uv": round(hs["screen"], 2),
                 "cold_screen_uv": round(cs["screen"], 2), "worst_screen_uv": round(max(hs["screen"], cs["screen"]), 2),
                 "hot_max_abs_uv": round(hs["max_abs"], 2), "cold_max_abs_uv": round(cs["max_abs"], 2), "note": note})
add("loo20_strict", f"lsb={lsb} codes{strict}", loo_s[2], loo_s[3], f"codes={loo_s[0]}")
add("loo20_covering", f"lsb={lsb} codes{cover}", loo_c[2], loo_c[3], f"codes={loo_c[0]} identical on sample")
add("hist25", "lsb=25 codes(-2,14)", hist[2], hist[3], f"codes={hist[0]}")
add("target193_at_hot_hw", "target=-193 vs Dhot, codes(-31,31)", t193_hw[1], t193_hw[2], f"codes={t193_hw[0]} SEPARATE scenario, not 27C cal")
add("target193_at_hot_strict", "target=-193 vs Dhot, strict", t193_strict[1], t193_strict[2], f"codes={t193_strict[0]}")
add("target193_at_hot_covering", "target=-193 vs Dhot, covering", t193_cover[1], t193_cover[2], f"codes={t193_cover[0]}")
add("identity27_via_hot", "D27=Dhot+123.16 assumed", id_hot[1], id_hot[2], f"codes={id_hot[0]}")
add("identity27_via_cold", "D27=Dcold-509.02 assumed", id_cold[1], id_cold[2], f"codes={id_cold[0]}")
for L in [CM["lsb_bounds_uv"][0], lsb, CM["lsb_bounds_uv"][1]]:  # slope-calibrated: code re-chosen
    c, _, hs, cs = loo(L, strict); add("lsb_slope_calibrated", f"actual_lsb={L:.2f}", hs, cs, f"codes={c}")
    hs2 = scr([H[i] + loo_s[0][i] * L for i in range(11)]); cs2 = scr([C[i] + loo_s[0][i] * L for i in range(11)])
    add("lsb_open_loop", f"actual_lsb={L:.2f} codes_fixed_at_20", hs2, cs2)
for lot in (-200, -100, 0, 100, 200):
    for nm, w in (("strict", strict), ("covering", cover)):
        c, _, hs, cs = loo(lsb, w, lot); add(f"lot_shift_{nm}", f"lot={lot:+d}uV", hs, cs, f"codes={c} clipped={sum(1 for i in range(11) if c[i] in w and abs((-st.mean([span[j] for j in range(11) if j!=i])/2-(H[i]+lot))/lsb)>abs(c[i]))}")
residH = [H[i] + loo_s[0][i] * lsb for i in range(11)]; residC = [C[i] + loo_s[0][i] * lsb for i in range(11)]
for d in (-50, -25, -10, 0, 10, 25, 50):  # common identity/observable offset error
    add("common_offset_error", f"delta={d:+d}uV both corners", scr([x + d for x in residH]), scr([x + d for x in residC]))
for f in (-0.2, -0.1, -0.05, 0.05, 0.1, 0.2):  # cold actuator drift fraction
    add("cold_drift_frac", f"f={f:+.0%}", scr(residH), scr([C[i] + loo_s[0][i] * lsb * (1 + f) for i in range(11)]))
# measurement-noise arithmetic MC (seeded, estimate): code from noisy hot meas + noisy slope probe
rng = random.Random(20261223); mc = {}
for sm in (0, 5, 10, 15, 25, 50):
    worst = []
    for _ in range(5000):
        codes = []
        for i in range(11):
            S = st.mean([span[j] for j in range(11) if j != i])
            d0 = H[i] + rng.gauss(0, sm); d8 = H[i] + 8 * lsb + rng.gauss(0, sm)
            m = (d8 - d0) / 8
            codes.append(clip(round((-S / 2 - d0) / m), strict) if m > 5 else strict[1])
        worst.append(max(scr([H[i] + codes[i] * lsb for i in range(11)])["screen"],
                         scr([C[i] + codes[i] * lsb for i in range(11)])["screen"]))
    worst.sort(); mc[sm] = {"mean_worst": st.mean(worst), "p95": worst[int(.95 * len(worst))],
                            "p99": worst[int(.99 * len(worst))], "max": worst[-1],
                            "p_gt_500": sum(w > 500 for w in worst) / len(worst)}
    add("meas_noise_mc", f"sigma_meas={sm}uV incl slope probe", {"screen": mc[sm]["mean_worst"], "max_abs": mc[sm]["max"]},
        {"screen": mc[sm]["p95"], "max_abs": mc[sm]["p99"]}, f"cols=mean_worst/p95, max/p99; P(>500)={mc[sm]['p_gt_500']:.4f}")

# power
bank_uw = PW["bank_ua_per_ota"] * PW["vdd_v"]; ref_uw = PW["shared_ref_ua"] * PW["vdd_v"]
power = {"bank_ua_per_ota": PW["bank_ua_per_ota"], "bank_uw_per_ota": bank_uw, "shared_ref_ua": PW["shared_ref_ua"],
         "shared_ref_uw": ref_uw, "code0_to_code14_bank_delta_ua": 0.0,
         "code14_output_sink_na": PW["gate2_code"] * CM["unit_output_na"],
         "code14_sink_uw_per_ota": PW["gate2_code"] * CM["unit_output_na"] * 1e-3 * PW["vdd_v"]}
for n in PW["ota_counts"]:
    power[f"x{n}_plus_ref_ua"] = n * PW["bank_ua_per_ota"] + PW["shared_ref_ua"]
    power[f"x{n}_plus_ref_uw"] = power[f"x{n}_plus_ref_ua"] * PW["vdd_v"]
power["per_deck_code0_vs_notrim_prior_uw_if_ref_in_deck"] = bank_uw + ref_uw
power["per_deck_code0_vs_notrim_prior_uw_if_ref_external"] = bank_uw

summary = {"parameter_set": P["parameter_set"], "sims_run": 0,
  "untrimmed": {"hot": scr(H), "cold": scr(C), "span_mean": st.mean(span), "span_sigma": st.stdev(span),
                "corr_hot_cold": st.correlation(H, C)},
  "loo20_strict": {"codes": loo_s[0], "hot": loo_s[2], "cold": loo_s[3]},
  "loo20_covering": {"codes": loo_c[0], "hot": loo_c[2], "cold": loo_c[3]},
  "hist25": {"codes": hist[0], "hot": hist[2], "cold": hist[3]},
  "target193_at_hot": {"hw": {"codes": t193_hw[0], "hot": t193_hw[1], "cold": t193_hw[2]},
                       "strict": {"codes": t193_strict[0], "hot": t193_strict[1], "cold": t193_strict[2]},
                       "covering": {"codes": t193_cover[0], "hot": t193_cover[1], "cold": t193_cover[2]}},
  "identity27": {"via_hot": {"codes": id_hot[0], "hot": id_hot[1], "cold": id_cold[2] if False else id_hot[2]},
                 "via_cold": {"codes": id_cold[0], "hot": id_cold[1], "cold": id_cold[2]}},
  "code14_predictions_uv": {"nominal20": code14,
    "lsb16": {k: P["nominal_priors"][k]["D_uv"] + 14 * 16.0 for k in code14},
    "lsb26.6667": {k: P["nominal_priors"][k]["D_uv"] + 14 * CM["lsb_bounds_uv"][1] for k in code14}},
  "meas_noise_mc": mc, "power": power, "assertions": "ALL PASS"}
(HERE / "analysis_summary.json").write_text(json.dumps(summary, indent=1, sort_keys=True) + "\n")
with open(HERE / "per_seed_codes.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["seed", "D_hot_uv", "D_cold_uv", "span_uv", "loo20_code_strict", "D_hot_trim20_uv",
        "D_cold_trim20_uv", "hist25_code", "target193_at_hot_code_hw", "D27_assumed_via_hot_uv", "identity27_code_via_hot",
        "D27_assumed_via_cold_uv", "identity27_code_via_cold"])
    for i, s in enumerate(seeds):
        w.writerow([s, H[i], C[i], round(span[i], 2), loo_s[0][i], round(residH[i], 2), round(residC[i], 2),
                    hist[0][i], t193_hw[0][i], round(d27_via_hot[i], 2), id_hot[0][i], round(d27_via_cold[i], 2), id_cold[0][i]])
with open(HERE / "sensitivity.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(sens[0])); w.writeheader(); w.writerows(sens)

def f2(x): return f"{x:.2f}"
u, l20, h25 = summary["untrimmed"], summary["loo20_strict"], summary["hist25"]
rows_md = "\n".join(f"| {s} | {H[i]:.2f} | {C[i]:.2f} | {span[i]:.2f} | {loo_s[0][i]:+d} | {residH[i]:.2f} | {residC[i]:.2f} | {hist[0][i]:+d} | {t193_hw[0][i]:+d} |" for i, s in enumerate(seeds))
mc_md = "\n".join(f"| {sm} | {mc[sm]['mean_worst']:.2f} | {mc[sm]['p95']:.2f} | {mc[sm]['p99']:.2f} | {mc[sm]['max']:.2f} | {mc[sm]['p_gt_500']:.4f} |" for sm in mc)
sens_md = "\n".join(f"| {r['family']} | {r['setting']} | {r['hot_screen_uv']:.2f} | {r['cold_screen_uv']:.2f} | {r['worst_screen_uv']:.2f} |" for r in sens if r["family"] != "meas_noise_mc")
report = f"""# Mission 026 part 2 — calibration + experiment analysis (offline, 0 sims)

Parameter set **{P['parameter_set']['name']} v{P['parameter_set']['version']}** (`params026.json`, single source;
`analysis026.py` + `../experiment/gate_plan.py` read only it). Source: autonomy016 core125 paired MC,
seeds 101–111 × ff125/ff−40 (22 rows). Gate unchanged: |mean|+3σ_sample ≤ 500 µV and max|D| ≤ 500 µV per
corner. Arithmetic screens on seen seeds — not qualification, no actuator simulated, production HOLD.

## 1. Reproduction: 20 µV LOO (frozen circuit nominal) vs historical 25 µV

Untrimmed: hot mean {f2(u['hot']['mean'])} σ {f2(u['hot']['sigma'])} screen **{f2(u['hot']['screen'])}** max {f2(u['hot']['max_abs'])} FAIL;
cold mean {f2(u['cold']['mean'])} σ {f2(u['cold']['sigma'])} screen **{f2(u['cold']['screen'])}** max {f2(u['cold']['max_abs'])} thin pass.
Span {f2(u['span_mean'])} ± {f2(u['span_sigma'])} µV, corr {u['corr_hot_cold']:.4f}.

LOO definition: S_i = mean span of other 10 seeds; code_i = clip(round((−S_i/2 − Dhot_i)/LSB), window);
same code both temperatures (centres span at ∓~315 µV, does not shrink it).

| map | codes | hot screen | cold screen | worst max\\|D\\| |
|---|---|---|---|---|
| **20 µV strict −2..+17 (credited)** | {loo_s[0]} | **{f2(l20['hot']['screen'])}** | **{f2(l20['cold']['screen'])}** | **{f2(max(l20['hot']['max_abs'], l20['cold']['max_abs']))}** |
| 20 µV covering −3..+18 | {loo_c[0]} | {f2(loo_c[2]['screen'])} | {f2(loo_c[3]['screen'])} | {f2(max(loo_c[2]['max_abs'], loo_c[3]['max_abs']))} |
| historical 25 µV −2..+14 | {hist[0]} | {f2(h25['hot']['screen'])} | {f2(h25['cold']['screen'])} | {f2(max(h25['hot']['max_abs'], h25['cold']['max_abs']))} |

20 µV is the frozen Candidate-A nominal (16 nA / gm 0.8 mS); 25 µV was the mission024/025 analysis
retarget (would need 20 nA/unit, +25% bank current) and is **retired as the design map** — kept here only
as comparison. Finer quantisation (±10 vs ±12.5 µV) improves screens by {f2(h25['hot']['screen']-l20['hot']['screen'])}/{f2(h25['cold']['screen']-l20['cold']['screen'])} µV.

| seed | Dhot | Dcold | span | code20 | hot+trim | cold+trim | code25 | code −193@hot |
|---|---|---|---|---|---|---|---|---|
{rows_md}

## 2. Strict window −2..+17 vs covering −3..+18

Historical shift window [−50,+350] µV at 20 µV/code: codes strictly inside it are
ceil(−50/20)=−2 … floor(350/20)=+17 (shifts −40..+340 µV, 10 µV short at each end); codes covering it are
−3..+18 (shifts −60..+360 µV, 10 µV beyond each end). LOO codes used are 0..+13, so **both windows give
identical screens on this sample** — the choice is not decided by seeds 101–111. It binds only under
lot-mean shift / other targets (sensitivity.csv: lot −100 µV strict worst 353.25 vs covering 341.70;
lot +100 strict 425.84 vs covering 393.90; lot −200 strict 466.61 vs covering 435.78). **Credited window
is strict −2..+17**; releasing −3/+18 (or beyond, hardware ±31) is a separate decision needing lot/ss/tt
data. Gate-2 code +14 lies inside both.

## 3. −193 µV target: separate scenario, do not conflate with LOO centring

−193 µV is the **27 °C** target (tt nominal −301.24 + centre shift ≈+108, mission024 A3 / 025 A6).
Applied instead against the **hot** measurement (separate arithmetic scenario): codes {t193_hw[0]},
seed 105 needs **+19** (outside strict and covering windows), hot screen {f2(t193_hw[1]['screen'])},
**cold screen {f2(t193_hw[2]['screen'])}** max {f2(t193_hw[2]['max_abs'])} — thin pass, margin only {f2(500-t193_hw[2]['screen'])} µV,
because it centres hot at −193 leaving cold at ≈+438. Clipped to covering −3..+18: cold {f2(t193_cover[2]['screen'])};
strict −2..+17: cold {f2(t193_strict[2]['screen'])} (seed 105/109 clipped). Conclusion: −193 is only correct
paired with a 27 °C measurement; using it at ff125 nearly breaks the cold gate. The LOO centring target
(hot ≈−315) and the 27 °C target (−193) differ by the nominal hot→27 °C delta 123.16 µV — same mechanism,
different measurement temperature. Mixing them is a calibration bug, screened in §5.

## 4. Tester observable vs deck observable; room-temperature cal

Deck D is **not** a pin voltage and **not** a shorted-input reading: it is extracted from an SC integrator
(Cs=Cd=2 pF, Cf=4 pF, Cl=1 pF) driven by Vin square 2.05/1.25 V about vcm=1.65 V (±0.4 V), chop+bridge
active, 4 pair averages. The A6 tester proposal (inputs shorted to vcm, ~27 °C, conversions halted,
code 0/+8 slope probe, verify ±40 µV) measures a **different observable at a different temperature**:
signal-dependent settling/charge-injection terms in deck D vanish or change when shorted, and D(27 °C)
per die is unmeasured. Equivalence shorted-27 °C ↔ deck-ff is **[U] unproven**; Gate 2 (deck observable,
nominal ff) cannot prove it. A separate equivalence characterisation (same die/deck, shorted vs driven,
27 °C vs extremes) is required before production cal; not in cap-8.

What room-temp cal relies on, quantified as identity assumptions (illustrative, using nominal deltas
tt27−ff125 = +123.16 µV, tt27−ff−40 = −509.02 µV): if D27_i = Dhot_i+123.16 exactly, target −193 gives
codes {id_hot[0]} = LOO codes, screens {f2(id_hot[1]['screen'])}/{f2(id_hot[2]['screen'])}. If instead
D27_i = Dcold_i−509.02, codes {id_cold[0]} (3 codes differ by 1), screens {f2(id_cold[1]['screen'])}/{f2(id_cold[2]['screen'])}.
The spread between these is the span-spread (σ {f2(u['span_sigma'])} µV) showing up as ±1-code ambiguity —
absorbed. The real risk is a systematic identity error δ (per-die temp delta ≠ nominal delta, tt-vs-ff
process mixing: ff MC means sit −13.04/−15.30 µV from ff nominals; ss/tt span unmeasured): common δ=±25 µV
moves worst screen to 366.70/358.00, δ=±50 to 391.70/383.00 (sensitivity.csv) — margin survives δ≤50 µV
arithmetically, but δ itself is unmeasured. Mismatch identity across temperature is supported only by
hot↔cold corr {u['corr_hot_cold']:.4f} at ff; identity at 27 °C / tt / ss is assumed, not shown.

Measurement repeatability (arithmetic MC, 5000 trials/σ, includes noisy code-0 **and** +8 slope probe,
σ_slope=√2·σ_meas/8): σ_meas ≤15 µV requirement retained.

| σ_meas µV | mean worst | p95 | p99 | max | P(worst>500) |
|---|---|---|---|---|---|
{mc_md}

## 5. Code +14 predictions and LSB sensitivity (16–26.7 µV)

Nominal priors ff125 {CAL['ff125_nominal_uv']:.2f} / ff−40 {CAL['ffm40_nominal_uv']:.2f} µV. Code +14:
**nominal 20 µV → {code14['ff125']:.2f} / {code14['ffm40']:.2f} µV** (E=+280 µV both corners if drift-free);
LSB 16.0 (gm 1.0 mS) → {summary['code14_predictions_uv']['lsb16']['ff125']:.2f} / {summary['code14_predictions_uv']['lsb16']['ffm40']:.2f} (E=224);
LSB 26.67 (gm 0.6 mS) → {summary['code14_predictions_uv']['lsb26.6667']['ff125']:.2f} / {summary['code14_predictions_uv']['lsb26.6667']['ffm40']:.2f} (E=373.3).
Cold +14 nominal 487.78 < 500 (unlike 25 µV map's 557.78) but the 500 gate is **not** applied to single
Gate-2 rows; at high LSB cold >500 is predicted and is not a failure. Slope-calibrated LOO screens stay
≤348.82 across LSB 16–26.67 (code re-chosen, strict window); open-loop (codes fixed assuming 20) degrades
to worst 393.85 @16 / 446.68 @26.67 — slope probe is mandatory, not optional.

## 6. Power: vs no-trim control and code 0 → +14 incremental

Bank 31×256 nA = **7.936 µA/OTA code-independent** (dummy steering) = **{bank_uw:.2f} µW/OTA** at 3.6 V;
shared ref 4.096 µA = {ref_uw:.2f} µW once. Totals ×3+ref {power['x3_plus_ref_ua']:.3f} µA = {power['x3_plus_ref_uw']:.1f} µW;
×6+ref {power['x6_plus_ref_ua']:.3f} µA = {power['x6_plus_ref_uw']:.1f} µW [E nominal, +~5% λ systematic].
**Vs no-trim control** (trim absent/disabled): +{bank_uw:.2f} µW/OTA + ref share. **Code 0 → +14 incremental:
bank Δ = 0 µA exactly** (units move dummy→L); only the output sink through the OTA,
14×16 nA = 224 nA ⇒ ≤{power['code14_sink_uw_per_ota']:.2f} µW/OTA. Any measured code-step power ≫1 µW
falsifies dummy steering / indicates bias disturbance. Gate-2 deck has no no-trim launch (cap 8), so
code-0 vs stored nominal prior ({P['nominal_priors']['ff125']['power_mw']}/{P['nominal_priors']['ffm40']['power_mw']} mW)
is a confounded control: expected +{bank_uw+ref_uw:.2f} µW if shared ref is instantiated in-deck,
+{bank_uw:.2f} µW if ref is external — deck must declare which before launch (Gate 0).

## 7. Sensitivity table (full: sensitivity.csv)

| family | setting | hot screen | cold screen | worst |
|---|---|---|---|---|
{sens_md}

## 8. Limits

ff only, n=11 seen seeds, mismatch only, ideal actuator arithmetic. Actuator sign/gain/drift/leakage/
loading, shorted-27 °C observable equivalence, ss/tt, ageing, noise/SNDR, layout/DRC/LVS/PEX all
unmeasured. Hot MC FAIL untrimmed retained; flicker, 20 mV, AFE fit, foundry DRC, POR/security retained.
Gate plan: `../experiment/PREREGISTRATION.md` (Gate0 0 sims → Gate1 4 baselines → Gate2 4 nominal
code 0/+14, cap 8, no retries). Assertions: ALL PASS. Sims run: 0.
"""
(HERE / "REPORT.md").write_text(report)
print(f"loo20 strict codes={loo_s[0]} hot={loo_s[2]['screen']:.2f} cold={loo_s[3]['screen']:.2f} worstmax={max(loo_s[2]['max_abs'],loo_s[3]['max_abs']):.2f}")
print(f"hist25 hot={hist[2]['screen']:.2f} cold={hist[3]['screen']:.2f} worstmax={max(hist[2]['max_abs'],hist[3]['max_abs']):.2f}")
print(f"t193@hot cold={t193_hw[2]['screen']:.2f} seed105code={t193_hw[0][4]} strictcold={t193_strict[2]['screen']:.2f} covercold={t193_cover[2]['screen']:.2f}")
print(f"code14 {code14['ff125']:.2f}/{code14['ffm40']:.2f} bank={bank_uw:.2f}uW x3={power['x3_plus_ref_uw']:.1f} x6={power['x6_plus_ref_uw']:.1f} sink14={power['code14_sink_uw_per_ota']:.2f}uW")
print("assertions ALL PASS; wrote REPORT.md analysis_summary.json per_seed_codes.csv sensitivity.csv")
