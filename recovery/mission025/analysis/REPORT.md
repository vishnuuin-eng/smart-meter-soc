# Mission 025 part 1 — offline trim analysis + code-map sensitivity (0 sims)

**Offline arithmetic only: 0 simulations, no push, no frozen file edited.** Source: `autonomy016/circuit/results.json`, 23 rows; the 22 core125 paired-MC rows (seeds 101–111 × ff125/ff−40, same mismatch realisation per seed pair) are reproduced and `core1125_ff125_nom` (recentre nominal, no seed) is excluded. Gate unchanged: per corner |mean|+3σ_sample ≤ 500 µV **and** max|D| ≤ 500 µV. Reproduce: `python3 analysis025.py` (stdlib only) regenerates this report, `analysis_summary.json`, `per_seed_trim_loo.csv`, `sensitivity_sweeps.csv`. Every sensitivity number is an **estimate** on the stored values, not a simulated actuator. n=11 seen seeds: screen, not qualification.

## 0. Proposed code map (reconciled)

- Format: **sign + 5-bit magnitude**, codes −31…+31 (Candidate A topology, post-demodulation injection at nd1c/nd2c, mission024).
- **LSB target 25 µV/code** (not Candidate A's earlier 20 µV). Reconciliation: Candidate A sized Iu=16 nA at gm_in≈0.8 mS [E] ⇒ 20 µV, range ±620 µV. The LOO arithmetic that closes the gate (mission024, reproduced §2) used 25 µV steps with clip [−50,+350] µV, so the actuator must be re-targeted to that map or the arithmetic redone. At gm=0.8 mS, 25 µV needs **Iu=20 nA** output (ref-side unit 320 nA at 16:1, shared ref 5.12 µA [E], +25% trim power vs Candidate A estimate); equivalently 16 nA only if gm_in=0.64 mS. gm_in is still unextracted [U] — Iu is the bounded parameter absorbing gm error, and §5 sweeps the resulting gain error. Quantisation ±12.5 µV (was ±10).
- Hardware range ±31×25 = **±775 µV** nominal. **Operating codes −2…+14** (clip shift [−50,+350] µV); codes −31…−3 and +15…+31 are reserved headroom for lot-mean shift / gain error / other corners and are **not** credited in any screen below. LOO codes actually used: 7,0,6,0,10,7,4,4,9,7,0 (0…+10).

## 1. Untrimmed reproduction

| corner | mean µV | σ µV | \|mean\|+3σ µV | max\|D\| µV | gate |
|---|---|---|---|---|---|
| FF 3.6 V +125 °C | -437.44 | 92.45 | **714.79** | 572.86 | FAIL |
| FF 3.6 V −40 °C | 192.49 | 96.48 | **481.93** | 330.96 | thin pass |

Paired span Dcold−Dhot = **629.93 ± 7.48 µV**, corr(hot,cold)=0.9978: one shared per-die mismatch component (σ≈94 µV) shifted by a near-constant ≈630 µV temperature span.

## 2. Three cases

| case | DOF / info used | hot screen | cold screen | worst max\|D\| | verdict |
|---|---|---|---|---|---|
| 1 global continuous shift 116.43 µV | 1, population | 598.36 | 598.36 | 456.43 | FAIL |
| 1 global quantised code +5 (+125 µV) | 1, population | 589.79 | 606.93 | 455.96 | FAIL |
| 2 per-die fixed code, LOO | 11 codes, hot meas/die | **338.95** | **352.02** | **331.82** | pass (arithmetic) |
| 3a temp-comp, global codes hot+17/cold−8 | 2, population+T | 289.79 | 296.95 | 161.91 | pass (arithmetic) |
| 3b temp-comp + per-die (upper bound) | 22 codes, meas/die/corner | 19.20 | 29.54 | 11.91 | quantisation only |

Case 1 infeasibility is exact: a common shift passes the screen iff s∈[214.79,660.08] µV (hot) and s∈[-403.05,18.07] µV (cold) — disjoint by **196.72 µV**. No global trim, however chosen, closes both corners.

Case 2 definition (LOO): S_i = mean span of the other 10 seeds; code_i = clip(round((−S_i/2 − Dhot_i)/25), −2, +14); same code added at both temperatures. It absorbs each die's shared mismatch and centres the ≈630 µV span at ≈∓315 µV; it does **not** shrink the span. Residual σ (hot 8.08, cold 12.27 µV) is quantisation + span spread only.

| seed | Dhot | Dcold | span | S_i LOO | raw µV | code | Dhot+code | Dcold+code |
|---|---|---|---|---|---|---|---|---|
| 101 | -493.20 | 135.14 | 628.34 | 630.09 | 178.16 | +7 | -318.20 | 310.14 |
| 102 | -313.62 | 314.79 | 628.41 | 630.08 | -1.42 | +0 | -313.62 | 314.79 |
| 103 | -455.30 | 175.34 | 630.64 | 629.86 | 140.37 | +6 | -305.30 | 325.34 |
| 104 | -307.91 | 330.96 | 638.87 | 629.04 | -6.61 | +0 | -307.91 | 330.96 |
| 105 | -572.86 | 38.09 | 610.95 | 631.83 | 256.95 | +10 | -322.86 | 288.09 |
| 106 | -492.52 | 138.79 | 631.31 | 629.79 | 177.62 | +7 | -317.52 | 313.79 |
| 107 | -404.62 | 231.82 | 636.44 | 629.28 | 89.98 | +4 | -304.62 | 331.82 |
| 108 | -423.74 | 210.57 | 634.31 | 629.49 | 108.99 | +4 | -323.74 | 310.57 |
| 109 | -548.01 | 86.84 | 634.85 | 629.44 | 233.29 | +9 | -323.01 | 311.84 |
| 110 | -478.33 | 146.45 | 624.78 | 630.44 | 163.11 | +7 | -303.33 | 321.45 |
| 111 | -321.68 | 308.64 | 630.32 | 629.89 | 6.73 | +0 | -321.68 | 308.64 |

**Reproduced: hot screen 338.95 µV, cold screen 352.02 µV, worst trimmed max|D| 331.82 µV** (seed 107 cold), clip never active. Case 3a shows temperature compensation *alone* (no per-die info) also passes arithmetically because it removes the 630 µV span, leaving σ≈92–96 µV — but it needs a temperature law/recal loop and codes +17/−8, outside the operating clip; 3b is the recal-per-corner upper bound. Case 2 needs neither: one factory code per die. That is the mechanism Gate 2 must test (actuator stability), not span shrink.

## 3. Negative controls

Same code multiset, wrong die (10 cyclic rotations): worst-corner screen 640.45–788.21 µV, every rotation FAILs (best rotation still 640.45 µV). Reversed assignment: 756.76 µV worst screen. Sign-flipped shift: 1108.37 µV. Zero code reproduces untrimmed (714.79/481.93 µV). Mean shift is identical in rotations/reversal, so the Case-2 improvement is per-die information, not centring. A sign error in the actuator is catastrophic and must be caught by the 2-point slope calibration / Gate 2 sign screen.

## 4. Held-out cold invariance

Code uses hot D only; cold is predicted as Dhot+code+S_i. Held-out residual (actual−predicted cold = span_i−S_i): mean -0.00 µV, σ 8.23 µV, max|resid| 20.88 µV (seed 105). Split-half (span trained on one half, codes and cold evaluated on the other):
- train101-105_test106-111: S_train=627.44 µV, hot screen 343.57, cold screen 342.68, worst max|D| 331.82 µV.
- train106-111_test101-105: S_train=632.00 µV, hot screen 335.22, cold screen 363.68, worst max|D| 330.96 µV.
- No cold data at all: nominal prior span 632.18 µV (autonomy015 nominal −424.40/+207.78) changes code only for seed(s) [110] (raw code near a rounding boundary); screens 341.21/352.77 µV, worst max|D| 331.82 µV. Cold invariance is not an artefact of fitting S on the same seeds — but n=11, ff only; ss/tt span invariance is untested [U].

## 5. Code-map sensitivity (estimates; full sweeps in sensitivity_sweeps.csv)

### 5.1 Gain error — actual LSB ≠ 25 µV

| gain err | LSB µV | open-loop worst screen | slope-calibrated worst screen |
|---|---|---|---|
| -40% | 15.00 | 479.77 | 373.57 |
| -20% | 20.00 | 403.08 | 341.70 |
| -10% | 22.50 | 366.91 | 348.71 |
| +0% | 25.00 | 352.02 | 352.02 |
| +10% | 27.50 | 362.31 | 344.80 |
| +20% | 30.00 | 390.19 | 350.01 |
| +40% | 35.00 | 462.41 | 360.19 |

Open loop = code computed assuming 25 µV (includes the Candidate-A 20 µV point at −20%: worst screen 403.08 µV, still inside gate on this sample). Slope-calibrated = 2-point cal measures the true LSB and re-chooses the code (clip in code units −2…+14, so at low LSB the +350 µV end is unreachable: that, not quantisation, is the binding term). Either way ±20% gain error does not break the arithmetic screen; it eats margin asymmetrically (cold screen grows fastest for positive gain error, since codes are ≥0 here).

### 5.2 Drift

Fractional cold-vs-hot actuator drift f (cold shift = code·25·(1+f)): f=-20%→cold 368.50; f=-10%→cold 357.44; f=-5%→cold 353.56; f=+0%→cold 352.02; f=+5%→cold 354.51; f=+10%→cold 362.31; f=+20%→cold 390.19 µV. Common absolute drift a (both corners) moves the two screens in opposite directions (span centred at ∓315 µV): a=-50→worst 388.95; a=-25→worst 363.95; a=-10→worst 348.95; a=+0→worst 352.02; a=+10→worst 362.02; a=+25→worst 377.02; a=+50→worst 402.02 µV. Differential (cold-only) drift: -50→cold 302.02; -25→cold 327.02; -10→cold 342.02; +0→cold 352.02; +10→cold 362.02; +25→cold 377.02; +50→cold 402.02 µV. Budget read: ±30 µV drift (Candidate A budget) keeps worst screen ≲385 µV; positive differential drift would need ≈+148 µV to break 500 on this sample — margin is real but this is arithmetic, not a drift measurement.

### 5.3 Calibration measurement uncertainty (arithmetic MC, 5000 trials/σ, seed 20251223)

| σ_meas µV | mean worst screen | p95 | p99 | max | P(worst>500) |
|---|---|---|---|---|---|
| 0 | 352.02 | 352.02 | 352.02 | 352.02 | 0.0000 |
| 5 | 353.28 | 363.18 | 365.96 | 374.99 | 0.0000 |
| 10 | 359.74 | 374.20 | 380.19 | 400.52 | 0.0000 |
| 15 | 371.41 | 391.73 | 399.41 | 418.32 | 0.0000 |
| 25 | 398.91 | 428.65 | 442.90 | 464.22 | 0.0000 |
| 50 | 470.40 | 529.61 | 554.16 | 657.18 | 0.1870 |

σ_meas ≤15 µV (Candidate A test requirement) is comfortably absorbed; σ_meas=50 µV (2 LSB) breaks the screen in ~19% of arithmetic trials. Measurement repeatability is therefore a hard test requirement, not a nicety.

### 5.4 Clipping and lot-mean shift

Narrowing clip to [−2,+10] or [0,+14] changes nothing on this sample (codes used 0…+10); [−2,+7] or [+2,+14] degrade worst screen to 418.10/412.82 µV. Lot-mean shift L (population D shifted, code re-chosen, clip fixed): L=-300→worst 621.56 (8/11 clipped); L=-200→worst 453.98 (5/11 clipped); L=-100→worst 352.02 (0/11 clipped); L=+0→worst 352.02 (0/11 clipped); L=+100→worst 412.82 (3/11 clipped); L=+200→worst 578.03 (5/11 clipped); L=+300→worst 731.93 (10/11 clipped) µV. The asymmetric clip [−50,+350] tolerates ≈−100 µV lot shift for free but clips already at +100 µV — the reserved codes +15…+31 / −31…−3 exist precisely for this; releasing them is a separate decision needing ss/tt and lot data, not assumed here.

### 5.5 Zero-code loading (parametric estimate)

Both output-mirror drains remain connected to nd1c/nd2c at code 0 (Candidate A), so loading/leakage offset L0 exists even untrimmed. Common L0: -50→worst 388.95; -25→worst 363.95; -10→worst 348.95; +0→worst 352.02; +10→worst 362.02; +25→worst 377.02; +50→worst 402.02 µV. Hot-only L0 (ff125 leakage worst case): -50→hot 388.95; -25→hot 363.95; -10→hot 348.95; +0→hot 338.95; +10→hot 328.95; +25→hot 313.95; +50→hot 288.95 µV. Equivalence L0=ΔI_leak/gm_in: ΔI=1/2/5/10/20 nA ⇒ 1.25/2.5/6.25/12.5/25 µV at gm=0.8 mS (÷0.6 mS: ×1.33). Candidate A budget ΔI≤2 nA ⇒ L0≤2.5 µV, negligible **iff** met at ff125; 20 nA differential leakage = 1 LSB. Capacitive loading (few fF [E]) is not in this arithmetic and must be screened in Gate 2 (ripple/excursion/plateau), not assumed away.

## 6. What this does not show

- No actuator exists in a deck yet: gain, sign, drift, leakage, loading, monotonicity, noise and settling impact are all unmeasured. Gate 2 (`../experiment/PREREGISTRATION.md`) is the first test.
- ff corner only, n=11 seen seeds, mismatch only (global/process off in source decks), D as stored (2 dp). ss/tt, supply, ageing, other OTAs/channels untested. Production HOLD; 12 blockers open / 0 retired; flicker fnoicor=1, 20 mV, AFE fit, foundry DRC TOOL_BLOCKED, POR/security FAILs retained.
- Calibration temperature: LOO used the hot measurement. A 27 °C factory cal (Candidate A) needs D(27 °C) per die + span-to-27 °C invariance evidence; not in this data. Do not silently substitute.
