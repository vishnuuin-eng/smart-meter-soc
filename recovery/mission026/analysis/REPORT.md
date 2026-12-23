# Mission 026 part 2 — calibration + experiment analysis (offline, 0 sims)

Parameter set **mission026-calibration-experiment v1.0.0** (`params026.json`, single source;
`analysis026.py` + `../experiment/gate_plan.py` read only it). Source: autonomy016 core125 paired MC,
seeds 101–111 × ff125/ff−40 (22 rows). Gate unchanged: |mean|+3σ_sample ≤ 500 µV and max|D| ≤ 500 µV per
corner. Arithmetic screens on seen seeds — not qualification, no actuator simulated, production HOLD.

## 1. Reproduction: 20 µV LOO (frozen circuit nominal) vs historical 25 µV

Untrimmed: hot mean -437.44 σ 92.45 screen **714.79** max 572.86 FAIL;
cold mean 192.49 σ 96.48 screen **481.93** max 330.96 thin pass.
Span 629.93 ± 7.48 µV, corr 0.9978.

LOO definition: S_i = mean span of other 10 seeds; code_i = clip(round((−S_i/2 − Dhot_i)/LSB), window);
same code both temperatures (centres span at ∓~315 µV, does not shrink it).

| map | codes | hot screen | cold screen | worst max\|D\| |
|---|---|---|---|---|
| **20 µV strict −2..+17 (credited)** | [9, 0, 7, 0, 13, 9, 4, 5, 12, 8, 0] | **333.00** | **341.70** | **330.96** |
| 20 µV covering −3..+18 | [9, 0, 7, 0, 13, 9, 4, 5, 12, 8, 0] | 333.00 | 341.70 | 330.96 |
| historical 25 µV −2..+14 | [7, 0, 6, 0, 10, 7, 4, 4, 9, 7, 0] | 338.95 | 352.02 | 331.82 |

20 µV is the frozen Candidate-A nominal (16 nA / gm 0.8 mS); 25 µV was the mission024/025 analysis
retarget (would need 20 nA/unit, +25% bank current) and is **retired as the design map** — kept here only
as comparison. Finer quantisation (±10 vs ±12.5 µV) improves screens by 5.95/10.32 µV.

| seed | Dhot | Dcold | span | code20 | hot+trim | cold+trim | code25 | code −193@hot |
|---|---|---|---|---|---|---|---|---|
| 101 | -493.20 | 135.14 | 628.34 | +9 | -313.20 | 315.14 | +7 | +15 |
| 102 | -313.62 | 314.79 | 628.41 | +0 | -313.62 | 314.79 | +0 | +6 |
| 103 | -455.30 | 175.34 | 630.64 | +7 | -315.30 | 315.34 | +6 | +13 |
| 104 | -307.91 | 330.96 | 638.87 | +0 | -307.91 | 330.96 | +0 | +6 |
| 105 | -572.86 | 38.09 | 610.95 | +13 | -312.86 | 298.09 | +10 | +19 |
| 106 | -492.52 | 138.79 | 631.31 | +9 | -312.52 | 318.79 | +7 | +15 |
| 107 | -404.62 | 231.82 | 636.44 | +4 | -324.62 | 311.82 | +4 | +11 |
| 108 | -423.74 | 210.57 | 634.31 | +5 | -323.74 | 310.57 | +4 | +12 |
| 109 | -548.01 | 86.84 | 634.85 | +12 | -308.01 | 326.84 | +9 | +18 |
| 110 | -478.33 | 146.45 | 624.78 | +8 | -318.33 | 306.45 | +7 | +14 |
| 111 | -321.68 | 308.64 | 630.32 | +0 | -321.68 | 308.64 | +0 | +6 |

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
Applied instead against the **hot** measurement (separate arithmetic scenario): codes [15, 6, 13, 6, 19, 15, 11, 12, 18, 14, 6],
seed 105 needs **+19** (outside strict and covering windows), hot screen 208.55,
**cold screen 471.34** max 451.82 — thin pass, margin only 28.66 µV,
because it centres hot at −193 leaving cold at ≈+438. Clipped to covering −3..+18: cold 482.57;
strict −2..+17: cold 493.57 (seed 105/109 clipped). Conclusion: −193 is only correct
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
codes [9, 0, 7, 0, 13, 9, 4, 5, 12, 8, 0] = LOO codes, screens 333.00/341.70. If instead
D27_i = Dcold_i−509.02, codes [9, 0, 7, -1, 14, 9, 4, 5, 11, 8, 0] (3 codes differ by 1), screens 347.39/325.26.
The spread between these is the span-spread (σ 7.48 µV) showing up as ±1-code ambiguity —
absorbed. The real risk is a systematic identity error δ (per-die temp delta ≠ nominal delta, tt-vs-ff
process mixing: ff MC means sit −13.04/−15.30 µV from ff nominals; ss/tt span unmeasured): common δ=±25 µV
moves worst screen to 366.70/358.00, δ=±50 to 391.70/383.00 (sensitivity.csv) — margin survives δ≤50 µV
arithmetically, but δ itself is unmeasured. Mismatch identity across temperature is supported only by
hot↔cold corr 0.9978 at ff; identity at 27 °C / tt / ss is assumed, not shown.

Measurement repeatability (arithmetic MC, 5000 trials/σ, includes noisy code-0 **and** +8 slope probe,
σ_slope=√2·σ_meas/8): σ_meas ≤15 µV requirement retained.

| σ_meas µV | mean worst | p95 | p99 | max | P(worst>500) |
|---|---|---|---|---|---|
| 0 | 341.70 | 341.70 | 341.70 | 341.70 | 0.0000 |
| 5 | 348.75 | 361.32 | 365.52 | 373.56 | 0.0000 |
| 10 | 360.34 | 378.33 | 388.03 | 407.78 | 0.0000 |
| 15 | 375.84 | 403.91 | 420.98 | 452.64 | 0.0000 |
| 25 | 411.29 | 461.29 | 498.12 | 700.04 | 0.0096 |
| 50 | 529.07 | 707.04 | 781.75 | 921.15 | 0.5350 |

## 5. Code +14 predictions and LSB sensitivity (16–26.7 µV)

Nominal priors ff125 -424.40 / ff−40 207.78 µV. Code +14:
**nominal 20 µV → -144.40 / 487.78 µV** (E=+280 µV both corners if drift-free);
LSB 16.0 (gm 1.0 mS) → -200.40 / 431.78 (E=224);
LSB 26.67 (gm 0.6 mS) → -51.07 / 581.11 (E=373.3).
Cold +14 nominal 487.78 < 500 (unlike 25 µV map's 557.78) but the 500 gate is **not** applied to single
Gate-2 rows; at high LSB cold >500 is predicted and is not a failure. Slope-calibrated LOO screens stay
≤348.82 across LSB 16–26.67 (code re-chosen, strict window); open-loop (codes fixed assuming 20) degrades
to worst 393.85 @16 / 446.68 @26.67 — slope probe is mandatory, not optional.

## 6. Power: vs no-trim control and code 0 → +14 incremental

Bank 31×256 nA = **7.936 µA/OTA code-independent** (dummy steering) = **28.57 µW/OTA** at 3.6 V;
shared ref 4.096 µA = 14.75 µW once. Totals ×3+ref 27.904 µA = 100.5 µW;
×6+ref 51.712 µA = 186.2 µW [E nominal, +~5% λ systematic].
**Vs no-trim control** (trim absent/disabled): +28.57 µW/OTA + ref share. **Code 0 → +14 incremental:
bank Δ = 0 µA exactly** (units move dummy→L); only the output sink through the OTA,
14×16 nA = 224 nA ⇒ ≤0.81 µW/OTA. Any measured code-step power ≫1 µW
falsifies dummy steering / indicates bias disturbance. Gate-2 deck has no no-trim launch (cap 8), so
code-0 vs stored nominal prior (0.9774/0.9778 mW)
is a confounded control: expected +43.32 µW if shared ref is instantiated in-deck,
+28.57 µW if ref is external — deck must declare which before launch (Gate 0).

## 7. Sensitivity table (full: sensitivity.csv)

| family | setting | hot screen | cold screen | worst |
|---|---|---|---|---|
| loo20_strict | lsb=20.0 codes(-2, 17) | 333.00 | 341.70 | 341.70 |
| loo20_covering | lsb=20.0 codes(-3, 18) | 333.00 | 341.70 | 341.70 |
| hist25 | lsb=25 codes(-2,14) | 338.95 | 352.02 | 352.02 |
| target193_at_hot_hw | target=-193 vs Dhot, codes(-31,31) | 208.55 | 471.34 | 471.34 |
| target193_at_hot_strict | target=-193 vs Dhot, strict | 238.67 | 493.57 | 493.57 |
| target193_at_hot_covering | target=-193 vs Dhot, covering | 218.97 | 482.57 | 482.57 |
| identity27_via_hot | D27=Dhot+123.16 assumed | 333.00 | 341.70 | 341.70 |
| identity27_via_cold | D27=Dcold-509.02 assumed | 347.39 | 325.26 | 347.39 |
| lsb_slope_calibrated | actual_lsb=16.00 | 327.76 | 348.82 | 348.82 |
| lsb_open_loop | actual_lsb=16.00 codes_fixed_at_20 | 393.85 | 358.00 | 393.85 |
| lsb_slope_calibrated | actual_lsb=20.00 | 333.00 | 341.70 | 341.70 |
| lsb_open_loop | actual_lsb=20.00 codes_fixed_at_20 | 333.00 | 341.70 | 341.70 |
| lsb_slope_calibrated | actual_lsb=26.67 | 335.41 | 343.13 | 343.13 |
| lsb_open_loop | actual_lsb=26.67 codes_fixed_at_20 | 375.54 | 446.68 | 446.68 |
| lot_shift_strict | lot=-200uV | 466.61 | 422.05 | 466.61 |
| lot_shift_covering | lot=-200uV | 435.78 | 409.18 | 435.78 |
| lot_shift_strict | lot=-100uV | 340.46 | 353.25 | 353.25 |
| lot_shift_covering | lot=-100uV | 333.00 | 341.70 | 341.70 |
| lot_shift_strict | lot=+0uV | 333.00 | 341.70 | 341.70 |
| lot_shift_covering | lot=+0uV | 333.00 | 341.70 | 341.70 |
| lot_shift_strict | lot=+100uV | 387.37 | 425.84 | 425.84 |
| lot_shift_covering | lot=+100uV | 365.59 | 393.90 | 393.90 |
| lot_shift_strict | lot=+200uV | 467.57 | 592.24 | 592.24 |
| lot_shift_covering | lot=+200uV | 455.80 | 557.99 | 557.99 |
| common_offset_error | delta=-50uV both corners | 383.00 | 291.70 | 383.00 |
| common_offset_error | delta=-25uV both corners | 358.00 | 316.70 | 358.00 |
| common_offset_error | delta=-10uV both corners | 343.00 | 331.70 | 343.00 |
| common_offset_error | delta=+0uV both corners | 333.00 | 341.70 | 341.70 |
| common_offset_error | delta=+10uV both corners | 323.00 | 351.70 | 351.70 |
| common_offset_error | delta=+25uV both corners | 308.00 | 366.70 | 366.70 |
| common_offset_error | delta=+50uV both corners | 283.00 | 391.70 | 391.70 |
| cold_drift_frac | f=-20% | 333.00 | 358.00 | 358.00 |
| cold_drift_frac | f=-10% | 333.00 | 345.66 | 345.66 |
| cold_drift_frac | f=-5% | 333.00 | 341.74 | 341.74 |
| cold_drift_frac | f=+5% | 333.00 | 348.22 | 348.22 |
| cold_drift_frac | f=+10% | 333.00 | 361.07 | 361.07 |
| cold_drift_frac | f=+20% | 333.00 | 395.52 | 395.52 |

## 8. Limits

ff only, n=11 seen seeds, mismatch only, ideal actuator arithmetic. Actuator sign/gain/drift/leakage/
loading, shorted-27 °C observable equivalence, ss/tt, ageing, noise/SNDR, layout/DRC/LVS/PEX all
unmeasured. Hot MC FAIL untrimmed retained; flicker, 20 mV, AFE fit, foundry DRC, POR/security retained.
Gate plan: `../experiment/PREREGISTRATION.md` (Gate0 0 sims → Gate1 4 baselines → Gate2 4 nominal
code 0/+14, cap 8, no retries). Assertions: ALL PASS. Sims run: 0.
