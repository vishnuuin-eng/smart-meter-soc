# Mission007-A — reference-to-output + generator robustness

**Verdict: CONDITIONAL_PASS. A Vref/Rset servo + one-point (27 °C) trim is the
first measured path to absolute ±2 % on the exact W40/L1.5 cascode 1:4 mirror:
trimmed Iout error −0.99…+0.99 % over tt/ss/ff × −40/27/125 °C (schematic
mirror), Rout 1.52–2.18 MΩ. Untrimmed ±2 % is impossible — measured
−16.9…+24.9 %, resistor corner alone is ±20 % — trim is mandatory, range
0.80–1.30× Rset at 0.5 % step (7 bit). Correlated bandgap-current feed still
FAILs absolute (−38.5…+53.4 %) while ratio/Rout pass. Cascoded (regulated-Vds)
servo mirror buys exact Igen/Iref = 1.1250 for +24 µA — not worth it.
Generator ratio 1.15–1.20 extracted: Rout min 1.67–2.09 MΩ, Vov ≤284 mV,
compliance (Rout≥500 kΩ) Vout ≥0.70 V worst corner. Servo loop as first drawn
OSCILLATES (failure preserved); Miller 2 pF + 50 kΩ stabilizes all tested
corners but startup peak Iref is 5.9–9.2× final during the ramp — bias-valid
gating/clamp still required. Production ±2 % NOT yet proven: post-trim
mismatch-TC, trim-switch Ron, aging NOT_RUN. No push, no other subdir touched.**

Base: mission006 EXECUTIVE_REPORT / elec / ref_layout. GF180 models:
`~/workspace/pdk/gf180mcuD/libs.tech/ngspice/{design,sm141064}.ngspice`
(typical/ss/ff + bjt_* + res_*), bandgap/ota_fc_v3/bias_gen_lp from
`project/meter/adc/`, extracted mirror body verbatim from mission006
`elec/decks/ext_pvt_typical_T27.spice` (two-row R-PEX). Runner
`run_mission007_ref.py`; `results.json`/`results.csv`; decks/logs retained.
Targets unchanged: Iref = 100 µA, Iout = 400 µA @1.65 V |err| ≤2 %,
Rout ≥500 kΩ (secant 1.4–1.9 V), Vov ≤300 mV.

**Budget spent: 101 runner decks + 6 exploratory compensation decks
(`decks/exploratory_*`) + 5 aborted exploratory decks (Miller/vs-cap/RC
variants killed on timeout while oscillating) = 112 ≤ ~120.** DC PVT via
`.op`+nodeset (avoids bandgap degenerate zero state; cross-checked vs tran
final: tt27 Iref 99.85 µA both, Rout op 1845 kΩ vs Miller-tran 1841 kΩ).
Tran (20 µs VDD ramp) only for startup/stability.

## 1. Architecture (1): Vref/Rset servo + trim — CONDITIONAL_PASS

Circuit: second ota_fc_v3 (own bias_gen_lp, Ibias 3 µA; inp=vs, inn=vref)
drives PMOS gate pg2; servo branch PMOS m4 (W10/L2) into Rset ppolyf_u
L=556 µm/W=4 µm (≈48.6 kΩ, Iset = 25 µA); outputs PMOS m16 → TOP (Iref),
m18 → VB (Igen, ratio 1.125). Vref is gate-loaded only — note unloaded
Vref = 1.2282 V tt27, +11 mV vs mission006's 10 MΩ-loaded 1.2162 V
(hi-Z source ≈93.8 kΩ, loading sensitivity confirmed).

Untrimmed PVT (3.3 V): Iout err tt −0.99/−0.04/−0.13 %, ss −16.9/−16.3/−15.6 %,
ff +23.8/+24.9/+24.6 % (−40/27/125 °C). **FAIL ±2 % untrimmed, by resistor
corner.** Vref span 1.2222–1.2418 V; vs−Vref residual 2–4 µV typical,
0.61 mV worst (ss/−40, servo gain/offset degradation); Igen/Iref
1.1227–1.1236 (−0.13 % vs 1.125, PMOS Vds mismatch); Rout 1.48–2.28 MΩ.
Supply: tt27 err −0.44 % @3.0 V, +0.35 % @3.6 V; ss125 @3.0 V is −1.03 pp
vs 3.3 V. Idd tt27 = 410 µA excl. output branch (includes bandgap dummy
loads in deck; incremental servo ≈ +67 µA vs correlated at equal Iref/Igen:
Iset 25 + OTA/bias ≈42 µA, ESTIMATED split).

One-point trim simulated honestly: per process corner, Rset scaled by
Iref(27 °C)/100 quantized to 0.5 % step (tt ×1.000, ss ×0.835, ff ×1.250),
then re-run −40/27/125 °C:

| corner | err −40 °C | err 27 °C | err 125 °C | Rout range |
|---|---|---|---|---|
| tt | −0.99 % | −0.04 % | −0.13 % | 1.59–2.12 MΩ |
| ss | −0.48 % | +0.22 % | +0.99 % | 1.68–2.18 MΩ |
| ff | −0.91 % | 0.00 % | −0.23 % | 1.52–2.06 MΩ |

**Systematic PVT after trim: −0.99…+0.99 % — inside ±2 % with ~1 % margin**
(schematic mirror; extracted parasitics add +0.10…+0.15 pp, §4, and supply
adds −0.44…+0.35 %, worst stack ≈ −1.4 %, ESTIMATED stack of measured terms).

### Trim range / resolution (measured)
- Correlated corners need Rset scale 0.836 (ss) … 1.248 (ff).
- Decoupled MOS/resistor corners at 27 °C (tt+res_ss, tt+res_ff, ss+res_ff,
  ff+res_ss): Iref 83.2…126.2 µA → scale 0.832…1.262. **Design trim range
  0.80–1.30× (Rset L 445–723 µm @W4) for margin.**
- Step sensitivity verified: Rset ±0.5 % → Iout ∓0.50 % (measured
  +0.46/−0.53 %). 0.5 % step ⇒ quantization ±0.25 %, ~98 codes over
  0.80–1.30 ⇒ **7-bit trim**; 0.25 % step/8-bit if margin is wanted.
- Feasibility: segmented ppolyf_u serpentine, poly area ≈1.8–2.9 kµm²
  (L×W only, ESTIMATED; serpentine spacing/switches extra). Trim-switch
  Ron must be ≪500 Ω (1 % of Rset) and its TC is NOT_RUN — a static Ron is
  absorbed by trim, Ron TC is not. This is the main trim implementation risk.
- **Honest statement: resistor absolute variation (±19.9 % ppolyf_u corner,
  mission006) makes untrimmed ±2 % impossible for any Vref/Rset or
  bandgap-current scheme on-chip. Trim (or external precision R, pin/ESD
  NOT_RUN) is mandatory. With trim, ±2 % systematic is measured-feasible.**

### Servo stability / startup — FAIL as drawn, fix screened
- No compensation: sustained oscillation, Iref swing ≈110 µA p-p tt27
  (`tran_servo_c0_tt27`, preserved). Exploratory Ccomp pg2→vdd 1/5/10/15 pF
  all still oscillate (late-window Iref swing tens of µA); 20 pF stabilizes
  (tt/ff−40/ss125, peak Iref 1.46× final, settle ±2 % by ~17 µs) but
  20 pF MIM @2 fF/µm² ≈ 10,000 µm² — area FAIL vs 3,560 µm² mirror.
- Series RC 20 kΩ+5 pF to vdd: oscillates (FAIL preserved). Low-bias servo
  OTA (feed R ×4) + 5 pF: stable but DC wrong (vs=1.435 V, Iref +16.8 %,
  OTA cannot pull pg2 down — FAIL preserved).
- **Miller 50 kΩ + 2 pF pg2→vs: stable tt27/ff−40/ss125**, late swing
  <0.02 µA, Rout matches op (1841/1478/2289 kΩ), settle ±2 % by
  15.8/17.2/19.5 µs. Area ≈1,000 µm² MIM + Rcomp (ppolyf_u_1k ≈800 µm²
  poly, ESTIMATED). **But startup peak Iref = 806/1134/497 µA
  (8.1/9.2/5.9× final) at ~12.5 µs during ramp** — pg2 slews before loop
  closure. Requires bias-valid gating of loads and/or pg2 clamp/soft-start;
  POR42 remains owner-reserved and is not claimed solved here.
- Loop phase margin / PSRR / noise: NOT_RUN (tran stability at 3 corners only).

## 2. Architecture (2): correlated generation — FAIL absolute, PASS ratio

PMOS taps m16/m18 off bandgap pg (ratio 1.125 overbias added vs mission006
1.0): Iout err −38.5…+53.4 % over PVT (**FAIL ±2 % absolute, retained**;
PTAT +0.32 %/K + resistor/MOS corner, as mission006). Ratio err
+0.088…+0.165 %, Rout 1.55–2.17 MΩ at all 9 points, Igen/Iref
1.1226–1.1236 — correlation + overbias fully protects Rout/Vov; only the
absolute value is wrong. Use only where absolute current does not matter,
or as the ratio-tracking mechanism inside architecture (1).

## 3. Architecture (3): cascoded regulated-Vds servo mirror — REJECT (marginal)

Plain servo + PMOS cascodes (m4/m16/m18) + replica cbias branch
(cbias = 1.76 V tt27, Rcb ppolyf_u 797 µm): Igen/Iref = 1.1250 exactly at
all 5 tested points (tt −40/27/125, ss125, ff−40) vs 1.1227–1.1236 plain;
Iref −0.2 % vs plain; ratio err and Rout essentially unchanged
(1.49–2.32 MΩ); Idd +24 µA (replica branch); extra headroom loss at
3.0 V/ss NOT_RUN, loop stability with cascode pole NOT_RUN.
**Verdict: measured benefit is a 0.13 % ratio systematic that trim already
absorbs — reject/defer.** (CTAT+PTAT current-summing alternative assessed
and not simulated: Veb/R CTAT needs its own servo, so it is not simpler
than (1) and still needs the same trim.)

## 4. Error budget (absolute Iout, trimmed servo unless noted)

| Term | Magnitude | Class |
|---|---|---|
| Rset corner (untrimmed) | Iout −16.9…+24.9 % PVT; decoupled 27 °C −16.7…+26.3 % | VERIFIED — FAIL untrimmed |
| Trim range needed | Rset scale 0.832…1.262 measured; design 0.80–1.30, 7-bit @0.5 % | VERIFIED |
| Trim quantization | ±0.25 % max @0.5 % step; 27 °C residual −0.04…+0.22 % | VERIFIED |
| Vref PVT (unloaded) | 1.2222–1.2418 V (−0.49…+1.11 % vs tt27) | VERIFIED |
| Residual TC after 27 °C trim | total err −0.99…+0.99 % over −40…125 °C, all corners (Vref TC + Rset TC −69 ppm/K avg + mirror, combined) | VERIFIED |
| Supply 3.0/3.6 V | −0.44/+0.35 % tt27; ss125@3.0 V −1.03 pp vs 3.3 V | VERIFIED |
| Servo finite gain | vs−Vref 2–4 µV typ, 0.61 mV ss/−40 (≤0.05 %) | VERIFIED |
| Servo offset sensitivity | 0.082 %/mV (Vos ±2/±5 mV injected: ∓0.17/∓0.41 %); systematic offset ~0 tt27 | VERIFIED |
| PMOS mirror ratio Igen/Iref | 1.1227–1.1236 (−0.13 %); cascoded 1.1250 | VERIFIED |
| NMOS mirror ratio systematic | +0.09…+0.15 % trimmed PVT | VERIFIED |
| Mismatch MC tt27 (n=10, global off) | σ Iout 1.27 % pre-trim (σ Vref 1.10 %, ratio σ≈0.48 %); per-die trim absorbs mean at trim T | VERIFIED (n=10, σ rel. unc. ~23 %) |
| Post-trim mismatch TC | unknown — needs per-sample-trim MC at −40/125 °C | NOT_RUN |
| Parasitics (extracted vs schematic) | err +0.10…+0.15 pp, Rout −2…−3 % at same generator ratio | VERIFIED |
| Rset routing / trim-switch Ron + TC | design req. Ron ≪500 Ω; TC unquantified | NOT_RUN |
| Servo loop stability | oscillates uncompensated; Miller 2 pF+50 kΩ stable 3 corners; PM/PSRR/noise unknown | CONDITIONAL / NOT_RUN |
| Startup peak (Miller) | Iref 5.9–9.2× final during ramp; settle ±2 % ≤19.5 µs | VERIFIED — gating required |
| Aging / drift | — | NOT_RUN |

RSS is not used across corner/temp systematics. Worst measured systematic
stack ≈ −1.4 % (trimmed PVT + supply + parasitics, ESTIMATED stack);
remaining ~0.6 % margin must absorb mismatch-TC, switch Ron TC and aging —
hence CONDITIONAL, not a production ±2 % claim.

## 5. Generator ratio refinement 1.05–1.30 (Iref = 100 µA fixed)

Schematic + extracted, corners tt27 / ff−40 (Rout min) / ss125 (Vov max),
Vout sweep 0.3–1.9 V. Extracted worst-of-3-corners:

| Igen/Iref | Rout min | err range | Vov,bot max | comp Rout≥500k | mirror supply* |
|---|---|---|---|---|---|
| 1.05 | 1,082 kΩ | +0.21…+0.36 % | 286 mV | ≤0.70 V | 2.00 mW |
| 1.10 | 1,340 kΩ | +0.20…+0.33 % | 284 mV | ≤0.70 V | 2.01 mW |
| 1.15 | 1,672 kΩ | +0.18…+0.31 % | 283 mV | ≤0.70 V | 2.03 mW |
| 1.20 | 2,092 kΩ | +0.17…+0.29 % | 282 mV | ≤0.70 V | 2.05 mW |
| 1.25 | 2,618 kΩ | +0.16…+0.28 % | 281 mV | ≤0.70 V | 2.06 mW |
| 1.30 | 3,226 kΩ | +0.16…+0.27 % | 281 mV | ≤0.70 V | 2.08 mW |

\* (Iref+Igen+Iout)·3.3 V, ideal-source decks. Schematic tracks extracted
within +0.10…0.15 pp err / Rout +2…3 %. Vov,cas max ≤285 mV all ratios;
bottom sat margin (mido−Vdsat, ss125) crosses zero at ratio ≈1.18
(−7 mV @1.15, +6 mV @1.20 extracted). comp98 ≤0.50 V all points.
Igen = 75 µA independent-starvation FAIL from mission006 is retained
(not re-run; ratio ≥1.05 here is a different, overbiased regime).

**Recommendation: nominal ratio 1.15–1.20.** Finger-quantized options:
18/16 = 1.125 (as simulated in servo decks: Rout 1.48–2.28 MΩ PVT,
acceptable) or 19/16 = 1.1875 (preferred if reference is being designed
now: Rout min ≈2 MΩ, positive sat margin, tolerates −25 % Igen drop to
the 0.90 floor vs −22 % at 1.15, cost +6.25 µA vs 1.125). Ratio must be
derived from the same trimmed reference as Iref (correlation), never
independently generated. Compliance spec unchanged: Vout ≥0.75 V for
Rout guarantee with margin (0.70 V measured worst), ≥0.50 V for current
accuracy (comp98).

## 6. Verdicts / next steps

- Vref/Rset servo + 7-bit trim, DC accuracy: **CONDITIONAL_PASS**
  (−0.99…+0.99 % PVT systematic; conditions: Miller comp, startup gating,
  mismatch-TC + switch-Ron closure).
- Untrimmed absolute ±2 % (any on-chip-R scheme): **FAIL** (measured).
- Correlated bandgap feed: **FAIL absolute / PASS ratio+Rout**.
- Cascoded regulated-Vds mirror: **REJECT** (benefit ≪ cost).
- Generator ratio 1.15–1.20 (19/16 preferred): **PASS** extracted+schematic.
- Servo stability as drawn: **FAIL**; Miller 2 pF+50 kΩ **CONDITIONAL**
  (3-corner tran; startup peak 5.9–9.2× must be gated/clamped).
- Production adoption / ±2 % claim: **NOT approved / NOT proven**.

Next (routine scope): per-sample-trim mismatch MC at −40/125 °C (n≥30);
trim-switch Ron/TC deck + segmented-Rset layout estimate; pg2 clamp or
bias-valid gating sim for startup peak; servo loop PM/PSRR; extracted-mirror
+ servo combined deck at trimmed ss/ff. Reserved gates untouched
(POR42, Phase B, screen14, foundry, freeze/adoption, push).

Files: `run_mission007_ref.py`, `results.json`, `results.csv`, `decks/`
(101 runner + 6 exploratory), `logs/` (incl. tran `.raw`), this REPORT.
