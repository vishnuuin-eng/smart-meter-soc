# Mission089-B — BG MC trim architecture closure (schematic only)
2026-12-26, GF180 smart meter, production HOLD, no layout, no push.
Labels: [M] measured ngspice-42 deck, [E] arithmetic/model on measured
data — **estimate, not silicon**. Gate throughout: max|err| ≤1.824 mV
(0.15% of 1.216 V) AND box ≤25 ppm/K over −40…105 °C (eval −40/27/85/105).

## Inputs found (existing decks, reused — not rebuilt)
- `mission061_bg` core `bg061_donly`; `mission066_bg_ota` curvature
  nominal box 1.18/5.48/5.35 ppm/K tt/ss/ff [M analytic on OP data].
- `mission067_bg` ratio-metric curvature generator (behavioral shape,
  ratio-metric amplitude), MC n=30/corner mismatch-only: PTAT-only trim
  yield 14/15/14 of 30, V27 σ 9.6 mV [M].
- `mission068_bg` transistor const-offset DAC (`src/bg068_dac.spice`,
  8-bit offset-binary, LSB 0.2816 mV, range +38.6/−35.8 mV rel mid-code,
  ratio-metric Iref=vref/Rref) + behavioral PTAT slope actuator
  (α·|ibp|, 1 µV/K quantisation), MC n=30/corner seeds 101–130,
  `sw_stat_mismatch=1, sw_stat_global=0`, Vdd=3.3 V only [M].
  Const trim 28/21/12 of 30 (ff 3 no-OP counted FAIL), two-point
  (27+105 °C) 30/30/26 of 30 (ff 4 no-OP). `analyze068.py` existed but
  was never run (no analysis068.json); this slice runs/extends it.
- New here: `scripts/analyze089.py`, `analyze089b.py`
  (`results/analysis089{,b}.json`), `scripts/run089_pvt.py`
  (`results/pvt089.json`, decks/logs) for Vdd PVT + ff no-OP retry.

## 1. Decomposition: what trim must absorb [E on 068 M]
Untrimmed (code 128) per-corner offset (V27−1.216) and slope (LSQ
−40…105 °C), n=30/corner:
| corner | off mean/σ mV | slope mean/σ µV/K | corr(off,slope) | shape resid max-abs mean/max mV |
|---|---|---|---|---|
| tt | −0.36 / 9.40 | −8.4 / 7.4 | −0.36 | 0.068 / 0.178 |
| ss | +5.44 / 9.70 | +15.7 / 7.5 | −0.35 | 0.067 / 0.179 |
| ff | −3.21 / 8.97 | −22.4 / 7.2 | −0.38 | 0.065 / 0.161 |
- σ_off ≈9.4 mV here vs 11.44 mV recorded 063 (different core state);
  sizing below checked against both. Offset is ±2.9% at 3σ — trim
  range, not curvature, is the sizing driver (066/067 conclusion holds).
- **Slope spread is corner-systematic, not just mismatch**: corner means
  span 38 µV/K (ss +15.7 vs ff −22.4), within-corner σ≈7.4 µV/K.
  Nominal tt slope is still ≈−8…−10 µV/K (code-128 nominal err
  +1.52 mV @−40 → +0.01 @105), i.e. the r2len recentering in 068 did
  not zero tt slope; a global slope shift cannot fix ss and ff
  simultaneously (069 sweep, reconfirmed: const-trim target-offset
  sweep δ=−1…+1 mV pooled 31/56/74/52/29 of 90, best at δ=0 [E]).
- Residual shape after offset+slope removal ≤0.18 mV max — curvature
  correction works per-seed; **two-parameter (offset+slope) trim is
  sufficient in shape**, single-parameter is not (below).

## 2. Required range / LSB / bits [E]
**Const (offset) DAC.** Correction needed, mean±3σ / ±4σ per corner:
tt [−27.8,+28.5]/[−37.2,+37.9], ss [−34.5,+23.7]/[−44.2,+33.3],
ff [−23.7,+30.1]/[−32.7,+39.1] mV. Existing DAC [−35.8,+38.6] mV
covers 3σ all corners; Gaussian saturation probability [E]:
tt 0.008%, ss 0.088%, ff 0.005% at σ≈9.4 mV; at recorded σ=11.44 mV:
0.12/0.41/0.13%. 4σ coverage needs 83 mV span = 295 codes at
0.282 mV LSB → **8 bit is 3–3.5σ range, not 4σ**. Options: accept
~0.1–0.4% saturation loss (ss worst), or 8-bit with LSB≈0.35 mV
(span ≈89 mV; quantisation still fine, §4), or 9-bit at 0.282 mV.
Recentering mid-code by ≈−4 mV (range centre +1.4→−2.5 mV) equalises
corner saturation at no area cost — recommended either way.
**Slope (PTAT) DAC.** Correction slope needed mean±3σ:
tt [−13.7,+30.4], ss [−38.2,+6.7], ff [+0.7,+44.1] µV/K; pooled 4σ
[−45.6,+51.3] µV/K → design range **±52 µV/K** (asymmetric
−46/+52 if recentering is free). LSB: quantisation error at the
−40 °C extreme = LSB/2×67 K; LSB=2 µV/K → ≤67 µV, LSB=4 → ≤134 µV,
both ≪ gate. Bits: ±52 µV/K at LSB 2 → 53 codes = **6 bit**;
LSB 1 → 7 bit; LSB 4 → 5 bit (27 codes) still passed all seeds [E].
Recommend **6-bit, LSB 2 µV/K, ±64 µV/K span** (margin for actuator
gain error + nominal-slope recentering shifts).
**LSB (const).** Closed-loop quantisation floor σ=LSB/√12:
0.282 mV → 0.081 mV. Coarsening sweep on measured seeds [E]:
two-point yield stays 30/30/30 for const LSB up to 1.126 mV and slope
LSB up to 8 µV/K; const-only degrades 30/24/19 → 30/22/16 at
1.126 mV. LSB is not the limiter; range and slope are.

## 3. Open-loop code formula is a hidden yield loss [M+E] — fix first
068 codes were computed open-loop from the nominal DAC transfer
(`code_for_dV`), so per-die DAC gain/offset mismatch lands directly in
V27: residual σ 0.44–0.53 mV, range −1.75…+0.57 mV [M], vs 0.081 mV
quantisation floor. That, not slope, explains much of const-trim
28/21/12 vs the closed-loop (code-search) bound on the same seeds
30/24/20 [E], and two-point max-err up to 1.79 mV vs 0.68 mV
closed-loop bound. **Trim must be closed-loop search** (measure Vref,
step code) at each trim temperature — standard production practice,
zero circuit cost. All yields below assume closed-loop unless labelled
068-measured. DAC-added slope drift itself is small: mean ±0.3,
σ≈1.1 µV/K [E on M].

## 4. One-temp vs two-temp [E on M seeds; Wilson 95% CI for n=30]
| architecture (closed-loop, ideal slope actuator) | tt | ss | ff | pooled |
|---|---|---|---|---|
| const only @27 °C | 30/30 | 24/30 | 20/30 | 74/90 (82%) |
| const only @85 °C | 23/30 | 13/30 | 4/30 | 40/90 — worse, falsified |
| PTAT-only @27 °C (067 style) | 13/30 | 12/30 | 15/30 | 40/90 — falsified |
| const + slope from Idd27 proxy (LOO) | 30/30 | 30/30 | 30/30 | 90/90 |
| const + slope from ibp27 proxy (LOO) | 30/30 | 30/30 | 30/30 | 90/90 |
| two-temp 27+85 °C | 30/30 | 30/30 | 30/30 | 90/90, max-err ≤0.54 mV |
| two-temp 27+105 °C | 30/30 | 30/30 | 30/30 | 90/90, max-err ≤0.68 mV |
| two-temp −40+105 °C | 30/30 | 30/30 | 30/30 | 90/90, max-err ≤0.43 mV |
30/30 ⇒ Wilson CI [88.6%,100%] — n=30 cannot prove >99% yield.
- **Proxy-slope one-temp is the surprise**: slope ≈ 86.5 −0.758·Idd27
  (µV/K, Idd in µA) or 85.0 −7.26·ibp27, leave-one-out residual
  σ 8.3/8.7 µV/K vs pooled slope σ 17.4 µV/K. Mechanism is mostly
  **corner classification** (Idd means 117/98/147 µA, σ≈2 µA — corners
  are ~10σ apart in Idd; within-corner corr(Idd,slope) only −0.31),
  i.e. it removes the 38 µV/K corner-mean slope spread, leaving
  within-corner σ≈7.4 µV/K ≈0.58 mV at 105 °C. Caveats: MC had
  `sw_stat_global=0` — real global resistor/BJT variation will blur
  Idd↔corner mapping and is **unmeasured**; Idd includes DAC/aux
  current (trim-state dependent, must fix code during measurement);
  regression must be frozen from characterisation lots, not these
  90 seeds. Idd needs no extra pin; ibp needs test access.
- Two-temp needs no proxy assumption and has 3–4× margin
  (max-err mean ≈0.2 mV vs 1.824 gate). 27+85 °C is as good as
  27+105 (slightly better max-err, cheaper soak than 105; −40 soak
  best but most expensive). Measurement-noise sensitivity [E,
  200 trials/seed]: σ_meas=0.1 mV → 100% all; 0.25 mV → ≥99.5%
  (27+85) / ≥99.8% (27+105); 0.5 mV → 85–92%. Tester must resolve
  Vref to ≲0.25 mV σ — easy for a DMM-grade trim station, not for
  on-chip ADC self-trim without averaging (unqualified).

## 5. Yield estimate with stated assumptions [E — not silicon]
Gaussian extrapolation, 200k dies/corner: off/slope bivariate normal
per corner (measured mean/σ/corr), shape residual resampled from the
30 measured seeds, closed-loop quantisation, DAC range saturation,
ideal slope actuator. **Excludes**: global process variation
(sw_stat_global=0 in source MC), Vdd variation (see §6), chopped-core
offset, PTAT actuator mismatch (budgeted separately below), ageing,
package shift, tester error.
| architecture | tt | ss | ff |
|---|---|---|---|
| const only | 98.1% | 80.0% | 55.7% |
| two-temp 27+85 | 99.99% | 99.95% | ~100% (p99 max-err 0.45–0.50 mV) |
| two-temp 27+105 | 99.99% | 99.96% | ~100% (p99 0.56–0.61 mV) |
| proxy-Idd one-temp | ≈99.5% | ≈99.5% | ≈99.5% |
PTAT actuator slope-error budget [E]: two-temp yield stays ≥99.6%
for actuator slope σ≤8 µV/K; proxy one-temp ≥99.3% at σ≤2,
98.8% at 4, 95.6% at 8 µV/K. **Actuator design target: slope
σ ≤4 µV/K** (≈8% of ±52 range, ≈0.3 mV at extremes) keeps both
architectures ≥98.8% in this model. Const-only FAIL is structural
(corner slope means), no LSB/range/centering fix — retained.

## 6. PVT [M, new decks]
**Deck/result inconsistency found**: stored 068 results were generated
at r2len=574 µm (reproduced exactly: tt27 code128 vref 1.216719 V),
while preserved 068 decks/scripts carry r2len=578 µm (vref 1.220086 V,
+3.37 mV, slope-recentered). MC above is therefore pre-recenter;
two-temp/proxy conclusions are invariant to that shift (absorbed by
codes / regression intercept), const-only corner balance shifts
(tt slope →≈0, ss/ff means →≈+24/−14 µV/K [E]) with pooled yield
unchanged per 069 sweep. MC should be re-run at 578 before freeze.
Vdd sweep nominal code128, tt/ss/ff × −40/27/105 °C × 3.0/3.3/3.6 V
(r2len=578, DAC pins scale with Vdd) [M]: ΔVref(3.0→3.6 V) =
+7…+16 µV at every point except below (≈17–27 µV/V, PSRR≈92–96 dB);
DAC span code0−255 at 27 °C changes <20 µV over Vdd (LSB Vdd-stable,
ratio-metric confirmed). Idd27 96–149 µA over corner/Vdd.
**FAIL retained**: ff −40 °C, Vdd≥≈3.55 V OP collapses to
vref≈0.62 V, Idd≈20 µA (3.45/3.50 V normal 1.21818 V; relaxed
itl1/gmin does not recover). Tran ramp 0→3.6 V/10 µs at ff−40
settles to 1.21819 V by 300 µs [M] — OP-solver degenerate point,
not a startup failure in this ramp; still, OP-based signoff at
ff-cold/high-Vdd is unreliable and a startup/POR tran sweep over
PVT remains owed. All other 26 PVT points normal.
**ff no-OP retry**: const seeds 114–116 and two-point 117–120 at
r2len=578 all converge at all 4 temps with original options [M] —
068 no-OP was OP-convergence fragility at 574/ff, not a die
failure; codes (computed at 574) are offset by +3.4 mV at 578 so
retry yields are not meaningful. Re-run MC at final r2len with
closed-loop code search and count no-OP separately from yield.

## Verdict
- **Trim architecture: two-parameter mandatory.** Const-only (any
  temp, any centering) and PTAT-only are falsified; offset+slope
  shape residual ≤0.18 mV proves two parameters suffice.
- **Recommended: closed-loop two-temp trim 27+85 °C**, const DAC
  8-bit LSB≈0.35 mV recentered (or 9-bit/0.282 mV) + slope DAC
  6-bit LSB 2 µV/K ±64 µV/K. Model yield ≥99.95%/corner [E];
  measured-seed yield 90/90 with max-err ≤0.54 mV [E on M].
- **Fallback if one-temp test cost dominates: const + Idd-proxy
  slope**, model ≈99.5% [E], but only after global-variation MC
  proves the Idd↔slope map survives `sw_stat_global=1` — currently
  unproven and the single biggest risk in that path.
- Still owed (not done here): transistor PTAT slope DAC design +
  its MC (actuator σ≤4 µV/K target), global-variation MC,
  chopped-core MC, startup/POR with trim DAC, trim register/OTP
  storage + test-flow definition. BG block NOT closed, production HOLD.
