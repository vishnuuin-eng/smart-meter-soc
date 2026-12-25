# Mission 087 — analog decisive co-design: inW2 × input-switch W
2026-12-25. Isolated `mission087_analog/`, NO push, production frozen/HOLD.
89 ngspice-42 decks (`scripts/run087.py`, copy-modified from 086; 069 PGA
template hash asserted = 086's). Labels [M] measured, [E] arithmetic/model,
[U] unqualified. Specs preserved: SNDR ≥85 dB @20 mVpk (0.795 µVrms total
input-ref) and @201 mVpk (7.992 µVrms), ≤105 °C, fnoicor=1.
**Pre-registered gate: fold resid ≤0.55 µV AND asym ≤0.5% (all corners) AND
|gain err| ≤2% (cal-able assumption) AND system SNDR20 ≥85 dB.
Verdict: NO width passes. Failures retired: 0. Widening alone is falsified
as a co-design (below).**

## Setup (single sweep, no sprawl)
inW2 = PGA input pair m24→48 (buf pair unchanged m8, as 086). Input TG
switches w=0.5/0.75/1.0/1.5 µm, l=0.5 µm, both cores (16 devices, as 086
swi). Static-phase .noise f1, 4 corners; chopped tran ±20/0 mV, 4 corners
(ss105/tt27/ff−40/ss−40), period-mean last 2 chop periods (086 method);
half-size dummy TG at g1/g2 (S/D shorted to gate node, opposite-phase gates)
tran ss105/ff−40 at swi0.75/1.0 only (CPU-trimmed) + 1 noise check;
single-TG Ron decks. Idd 326–330 µA all variants [M].

## 1. Noise / folding [M PSD, E folding]
| swi µm | PSD@fc ss105 nV/√Hz | fold resid ss105 µV | tt27 | ss−40 | ff−40 | unchopped ss105 µV |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 | 42.5 | 0.917 | 0.559 | 0.666 | 0.384 | 15.62 |
| 0.75 | 36.7 | 0.791 | 0.485 | 0.570 | 0.342 | 15.61 |
| 1.0 | 33.3 | 0.716 | 0.442 | 0.512 | 0.318 | 15.61 |
| 1.5 | 29.1 | **0.624** | 0.392 | 0.435 | 0.290 | 15.60 |
Reproduces 086 inW2+swi05 (0.917 µV) exactly. Unchopped flicker unchanged
by swi — white Ron floor only, confirming 086 root cause. ss105 is worst
corner by 1.4–2.4×. **No width meets ≤0.55 µV at ss105** (best 0.624).
Dummy noise identical to plain (0.716 µV, PSD@fc 33.3) [M].
- Device tran-noise/PSS: **NOT_RUN** — ngspice-42 has TRNOISE *source* only
  (probe deck verified), no device tran-noise. Alternative validation [E]:
  time-domain synthetic noise shaped to measured PSD, ×chop square,
  FFT-integrated 1–500 Hz gives 0.945/0.737/0.642 µV for swi05/10/15,
  ratio 1.03× the folding integral in all three (flat PSD extrapolation
  >3 MHz [U] accounts for the +3%). Folding arithmetic validated;
  injection/ripple aliasing still excluded [U].

## 2. Chopped tran PVT [M] (err% / asym% / ripple mVpp @+20 mV)
| swi | ss105 | tt27 | ss−40 | ff−40 | offset in-ref range µV |
|---:|---|---|---|---|---:|
| 0.5 | −0.60/0.13/29.5 | −0.74/0.34/41.3 | +0.27/**1.42**/44.4 | −1.32/0.68/50.3 | −5.2…+6.2 |
| 0.75 | −0.73/0.22/32.4 | −1.02/0.53/43.2 | −0.79/0.39/49.1 | −1.67/0.97/52.0 | −4.9…+8.4 |
| 1.0 | −0.85/0.32/33.7 | −1.20/0.76/44.4 | −0.62/0.15/49.9 | −1.92/**1.26**/52.9 | −4.8…+10.7 |
| 1.5 | −1.07/0.56/36.7 | −1.56/1.18/45.7 | −1.00/0.36/50.4 | **−2.34/1.72**/53.3 | −4.7…+15.6 |
- **Asym ≤0.5% fails at every width** (worst-corner 1.42/0.97/1.26/1.72%);
  ff−40 asym and |gain err| grow monotonically with W (injection/charge
  ∝W), ss−40 asym is non-monotonic (settling vs injection trade).
  Gain err cal-able (≤2%) except swi1.5 ff−40 (−2.34%). Ripple 30–53 mVpp,
  grows with W. Residual offset small (≤15.6 µV in-ref).
- **Dummy TG falsified as drawn**: asym Δ ≤0.012 pp, ripple/offset/gain
  unchanged at both widths/corners [M]. Simple dummy does not absorb the
  differential injection here; bottom-plate/advanced-clock not in deck.

## 3. System SNDR [E: measured PGA resid RSS 086 ADC select model]
ADC-side (086 select kT/C 2 pF + integrator inW4-fold + ref 30 nV/√Hz
assumed [U]) = 0.398 µVrms pre-PGA @20 mV g8; 0.253 µV with kT/C 8 pF.
| swi | PGA resid µV | total µV | SNDR20 RSS dB | kT/C8 dB | behavioural ΣΔ median dB |
|---:|---:|---:|---:|---:|---:|
| 0.5 | 0.917 | 1.000 | 83.01 FAIL | 83.44 | 83.69 |
| 0.75 | 0.791 | 0.885 | 84.07 FAIL | 84.63 | 84.71 |
| 1.0 | 0.716 | 0.819 | 84.74 FAIL | 85.40 | 85.28 |
| 1.5 | 0.624 | 0.740 | **85.62 PASS** | 86.44 | 86.38 |
Behavioural rerun (086 modulator, PGA resid injected as white-PSD baseband
noise, 3 seeds) runs +0.6–0.8 dB optimistic vs RSS; gate judged on RSS
(conservative). @201 mVpk g1, PGA bypassed (086 assumption): 94.11 dB RSS
control, 94.97 dB behavioural rerun — PASS, unchanged by this sweep.

## 4. Gate verdict + falsification [M+E]
| swi | fold ≤0.55 | asym ≤0.5% | gain ≤2% | SNDR20 ≥85 | ALL |
|---:|---|---|---|---|---|
| 0.5 | ✗ 0.917 | ✗ 1.42 | ✓ | ✗ 83.01 | FAIL |
| 0.75 | ✗ 0.791 | ✗ 0.97 | ✓ | ✗ 84.07 | FAIL |
| 1.0 | ✗ 0.716 | ✗ 1.26 | ✓ | ✗ 84.74 | FAIL |
| 1.5 | ✗ 0.624 | ✗ 1.72 | ✗ 2.34 | ✓ 85.62 | FAIL |
- PSD@fc decomposition fit [E on M]: PSD² = floor² + K/W with
  floor = 19.6 nV/√Hz (OTA+buf, switch-free asymptote), K = 714
  (nV/√Hz)²·µm; predicted vs measured PSD within 1% at all 4 widths.
  At swi1.5 switch excess is still 56% of PSD² — **switch Ron remains the
  dominant contributor**, OTA floor alone would give resid 0.422 µV.
- Required ceilings [E]: resid ≤0.55 µV ⇒ PSD@fc ≤25.6 nV/√Hz ⇒
  **W ≥2.65 µm**; system-85 alone ⇒ resid ≤0.688 µV ⇒ PSD@fc ≤32.0 ⇒
  W ≥1.12 µm (consistent with swi1.5 passing SNDR, swi1.0 failing).
- Single-TG Ron [M, Vcm 1.45 V, Vds 10 mV]: ss105 26.4/18.3/14.0/9.25 kΩ
  for W 0.5/0.75/1.0/1.5 (tt27 10.9→3.69 kΩ, ff−40 5.52→1.87 kΩ).
  W=2.65 µm ⇒ Ron ≈5.3 kΩ ss105 [E, Ron·W const]. One 14 kΩ TG alone is
  17.1 nV/√Hz thermal at 105 °C; series switches in both cores sum to the
  fitted excess.
- **Why W≥2.65 is not the answer**: ff−40 asym slope ≈+0.69 pp/µm and
  gain-err slope ≈−1.0 pp/µm extrapolate to asym ~2.5%, err ~−3.5% at
  2.65 µm [E] — noise gate bought with worse injection. Decoupling Ron
  from injected charge is mandatory.

## 5. Next physically feasible change (quantified, NOT run)
1. **Shorten switch L 0.5→~0.3 µm at W=1.5** [E/U]: Ron ∝L/W ⇒ equiv.
   W≈2.5 at L=0.5 (resid ≈0.56 µV) at injected-charge area of W≈0.9.
   First check pfet/nfet_03v3 min-L in GF180MCU model/DRC [U].
2. **Bootstrapped/boosted gate drive** [E/U]: Ron ∝1/(Vgs−Vth); +0.9 V
   boost at Vcm 1.45 V plausibly cuts Ron 2–3× at fixed W (equiv.
   W 3–4.5 at swi1.5, resid 0.52–0.55 µV) and makes Ron/injection
   signal-independent (attacks asym directly). Gate-oxide reliability
   for 3.3 V devices must be checked before any adoption.
3. **Cut OTA floor 19.6→14 nV/√Hz** (gm×~2, bias/input) [E]: W required
   for 0.55 µV falls 2.65→1.56 µm — combines with (1)/(2), alone does
   not fix asym.
4. Architecture fallback: capacitive-feedback PGA / ping-pong AZ moving
   chop switches out of the series signal path — larger change, only if
   1+2 fail asym. Advanced-clock (bottom-plate) timing remains untested;
   simple dummy is falsified (§2).
Recommended single next experiment: swi1.5 × {L0.3, boosted-gate} ×
{noise ss105, tran ss105/ff−40/ss−40} against the same pre-registered gate.

## Retained FAIL / NOT_RUN
FAIL retained: fold resid ≤0.55 µV (all W), asym ≤0.5% (all W), system
SNDR20 at W≤1.0, dummy-TG injection fix. NOT_RUN: device tran-noise/PSS
(unsupported in ngspice-42; TD validation instead), MC/mismatch, THD,
bottom-plate timing, bootstrapped/L-scaled switches, layout/DRC/LVS,
ref-buffer transistor noise (086 assumption carried), full-chip.
Evidence: decks/ 89, logs/ 89+stdout, raw/ 89 MB regenerable,
results/results087.json, MANIFEST.sha256. No push, production HOLD.
