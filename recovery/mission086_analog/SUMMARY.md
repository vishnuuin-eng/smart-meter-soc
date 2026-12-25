# Mission 086 Workstream C/P0 — analog closure + ADC flicker/20mV addendum
2026-12-25. Isolated `mission086_analog/`, NO push, no production change, production HOLD.
205 ngspice-42 decks (183 OTA/PGA + 22 SC-integrator) + 38 behavioural ΣΔ cases ×3 seeds.
`scripts/run086.py`, `scripts/adc086.py`, `results/results086.json`,
`results/results086_adc.json`. Labels [M] measured, [E] arithmetic/model, [U] unqualified.
Specs preserved: SNDR ≥85 dB @20 mVpk (budget 0.795 µVrms total input-ref) and
@201 mVpk ADC input (7.992 µVrms), gates ≤105 °C, flicker fnoicor=1 retained.
**Failures retired: 0. No block closed.** Two root causes newly measured (below).

## 1. Noise decomposition + chopper folding residual [M PSD, E folding]
Follower .noise extended to 3 MHz; chopped+demod baseband residual computed by
harmonic folding of measured PSD: S_bb(f)=Σ_odd k (8/π²k²)·[S(k·fc+f)+S(k·fc−f)]/2,
fc=409.6 kHz, integrated 1–500 Hz. This is NOT tran-noise/PSS (still NOT_RUN);
injection/ripple aliasing excluded.
Baseline reproduces 069/085 exactly (base ss105 f1 11.076, inW4 6.048 µVrms).
| Variant ss105 f1 | unchopped µV | PSD@fc nV/√Hz | fold resid µV | r=resid/unchopped |
|---|---:|---:|---:|---:|
| base m24 | 11.076 | 26.3 | 0.574 | 0.052 |
| inW2 m48 | 7.915 | 24.8 | 0.543 | 0.069 |
| inW4 m96 | 6.048 | 24.1 | 0.531 | 0.088 |
| inW8 m192 | 4.935 | 23.9 | 0.537 | 0.109 |
| inW4+foldW2 bias-recentered | 5.649 | 24.3 | 0.535 | 0.095 |
| inW4+mirrW2 / ncascW2 | 5.916 / 6.058 | ~24 | 0.535 / 0.532 | — |
| inW4+inL2W8 (same W/L, WL×2) | 5.437 | 25.0 | 0.641 | 0.118 |
- **Chopped residual is white-floor-at-fc dominated (~0.53 µV ss105), almost
  independent of input W.** r ≪ 085 gate (≤0.131 inW4) for the OTA alone, but
  0.53 µV already consumes 67% of the 0.795 µV total budget. Input-W scaling
  buys unchopped flicker/offset, NOT chopped residual. fc 204.8/819.2 kHz
  changes resid <±3% [E] — fchop is not a lever here.
- Ablation: foldW2 with bias diode m2→4 recenters (Idd 217 µA, vs 085 collapse
  337 µA/65 µV): 5.649 µV (−6.6% vs inW4). mirrW2 −2.2%, ncascW2 +0.2%
  (falsified), tailW2 catastrophic (Idd 313 µA, vout 1.721 V, 28.8 µV — bias
  collapse, falsified as drawn). inL2W8 best unchopped but worse fold resid
  (peaking 17.7 dB @4.5 MHz lifts PSD near fc harmonics).
- Bands inW4 ss105 f1: 1–10/10–100/100–500 Hz = 3.789/3.675/2.953 µV (1/f).
  f0 = 1.859 µV (fnoicor=0 still has flicker; noia ×12.5 at f1).
- Follower peaking: Cl 3→30 pF cuts ss105 peak 12.6→6.5 dB, ff−40 22.0→1.4 dB
  [M]; noise unchanged. Buffer use still not qualified (peak >0 dB ss105).

## 2. PGA-config noise — switch Ron white floor found [M]
Static-phase .noise, gain −8 config, input-referred (inoise), ss105 f1:
base 21.55, inW2 15.63, inW4 12.16, inW8 10.10 µVrms unchopped (≈2× follower;
noise-gain 9/8 explains only 1.125×). Ablations inW4: R1/Rf noisy=0 → 12.162,
ideal buf → 12.163: **resistors and buffer contribute ~0**. PSD@fc 49.5 nV/√Hz
vs follower 24.1. Input-switch width sweep (both cores):
swi0.3: PSD@fc 49.5, fold resid 1.083 µV; swi0.5: 41.9, 0.915 µV;
**swi1.0: 32.2, 0.700 µV**. Unchopped flicker unchanged (12.14–12.16) —
**root cause: 0.3 µm input-switch Ron thermal noise sets the chopped white
floor**, not switch flicker. PGA-only chopped SNDR20 [E]: swi0.3 82.3 dB FAIL,
swi1.0 84.1 dB FAIL vs 85 before ADC noise. Phase A/B identical.
PGA AC [M]: gain 7.998–8.000 @50 Hz, BW 159–199 kHz ss105, no peaking except
inW8 ff−40 (+2.8 dB rel). Bug caught+fixed en route: first pganoise run had
.param fnoicor before design.ngspice include → all f0; rerun f1 (values above).

## 3. PGA chopped tran candidates [M] (±20 mV, period-mean; tran shortened to
10 chop periods, validated vs 085 full window: base ss105 err −0.668 vs −0.669%)
| Variant | ss105 err%/asym%/ripple mVpp | ff−40 err%/asym%/ripple |
|---|---|---|
| base (repro 085) | −0.668/0.090/27.1 | −1.617/0.611/46.6 |
| **inW2** | −0.667/0.144/27.5 | **−1.077/0.491/46.3** |
| inW4 (repro 085) | +0.073/0.235/27.5 | −0.663/1.666/79.7 |
| inW4+swi05 | −0.662/0.126/29.5 | −0.388/0.802/77.8 |
| inW4+swi10 | −0.584/0.234/34.4 | −0.615/2.090/53.0 |
| inW4+cfb100 | +1.121/0.775/27.2 | +2.961/5.371/80.9 FAIL |
| inW4+swi05 tt27 | +0.148/0.671/42.5 | — |
- **inW2 dominates inW4 system-wise**: same chopped noise resid (0.543 vs
  0.531 µV), ff−40 asym 0.491 vs 1.666%, ripple 46 vs 80 mVpp, offset σ
  307 µV ss105 (base 425/inW4 228, MC n=30 same seeds [M]). Cost: unchopped
  flicker 7.92 vs 6.05 µV (matters only if chop fails) + gate cap ×2 vs ×4.
- swi05 halves inW4 ff asym but ripple stays 78 mVpp and ss105 gain err
  regresses +0.073→−0.662%. swi10 cuts ripple/noise-floor but asym 2.09%.
  **No variant passes gain+asym+ripple+noise simultaneously; cal still
  mandatory.** cfb100 falsified. NOT_RUN (CPU-trimmed): swm05/cmid47/edge100/
  bufW4/ks110 tran, inW2+swi05 tran, ssm40 PGA tran.
- INL static [M pts, E HD]: inW4 ss105 HD2 0.061%/HD3 0.034%; ff−40 HD2
  0.328%. inW4+swi05 ss105 0.030/0.007%, ff−40 0.260/0.193%.
- Sine THD 12.8 kHz 20 mVpk, chop-period-mean FFT [M]: inW4 ss105 HD2 −65.6/
  HD3 −68.8 dBc, SNDR 63.6 dB (ripple-alias bins dominate, not HD); ff−40
  HD2 −45.3/HD3 −46.6, SNDR 39.9 dB FAIL. swi05 ff−40 HD2 −71.5/HD3 −47.9.
  50 Hz THD NOT_RUN (tran length); 12.8 kHz is near Cfb pole, pessimistic [U].
- PGA tran MC inW4 ss105 n=4 [M, small-n U]: gain-err σ0.135%, asym mean
  0.264%, offset_out σ746 µV (93 µV in-ref), ripple 26.0±1.3 mVpp.

## 4. ADC addendum — behavioural ΣΔ decomposition [E model, M-anchored]
2nd-order loop (sd_model coefficients), fs 819.2 kHz, fin 53.125 Hz coherent,
FFT SNDR 1–500 Hz, 3 seeds median. Noise injected input-ref at integrator 1:
kT/C Cs=Cd (σ/sample 105 °C: 0.5pF 144.5, 2pF 72.2, 8pF 36.1 µV), OTA
white+flicker anchored to §1 follower PSD (proxy [U]: integrator OTA is
ota_fc_v3/pga_core descendant, not identical), chop r from §1, ref white
30 nV/√Hz ASSUMED (transistor ref noise NOT_RUN), CDS model (flicker×0.1,
white×√2).
| Case median SNDR dB (margin vs 85) | 201 mV g1 | 20 mV g1 | 20 mV PGA×8 |
|---|---:|---:|---:|
| quant only | 113.9 (+28.9) | 100.4 | 100.4 |
| +kT/C 2 pF | 95.4 (+10.4) | 74.7 (−10.3) | 92.5 (+7.5) |
| +kT/C 8 pF | 101.3 | 80.6 | 96.3 |
| +OTA base chop OFF | 82.5 (−2.5) | 62.2 | 80.2 (−4.8) |
| +OTA inW4 chop OFF | 87.2 (+2.2) | 67.0 | 85.1 (+0.1) |
| +OTA inW4 chop fold-r | 94.5 (+9.5) | 74.0 | 91.3 (+6.3) |
| +OTA inW4 chop ideal | 95.3 | 74.6 | 91.8 |
| +OTA inW4 CDS model | 94.0 | 73.5 | 91.3 |
| select: kT/C2+inW4+fold+ref30 | 94.1 (+9.1) | 73.7 (−11.3) | 91.0 (+6.0) |
| select +kT/C 8 pF | 98.1 | 78.0 | 94.9 (+9.9) |
| select +dither ±6 mV HP | 94.0 | — | 90.1 (+5.1) |
| select +offset 2 mV / 0.2 mV+dither | 41.8 / 61.8 FAIL | — | 59.8 FAIL |
- Decomposition @201 mV: kT/C 2pF costs 18.5 dB from quant ceiling; unchopped
  base-OTA flicker costs another 12.9 dB (FAIL); inW4+chop recovers to within
  0.9 dB of kT/C-only. **20 mV without PGA gain FAILs every case (−11 dB
  select) — PGA×8 (or sensor scaling) is mandatory, confirming 069.**
  With PGA×8+inW4+chop, model margin +6.0 dB, but §2 PGA switch-noise floor
  (1.08 µV swi0.3 / 0.70 µV swi1.0 input-ref) is NOT in this model and alone
  caps SNDR20 at 82.3/84.1 dB [E] — **system 20 mV still FAILs until switch
  Ron floor + ADC noise jointly fit 0.795 µV.**
- Offset tone-lock reproduced (known failure, energy-accuracy unaffected per
  prior work): 0.2–2 mV DC offset collapses FFT SNDR to 42–62 dB even with
  dither. Chopped residual offset must be ≪0.2 mV; tran residual NOT_RUN.
- Model limits [U]: ideal coefficients/quantizer, no finite gain/settling/
  CIC droop, OTA PSD proxy, ref PSD assumed. Absolute dB optimistic vs
  062 anchors (f1 77.6 dB ss125 system); deltas/decomposition are the result.

## 5. SC integrator transistor [M] (tb_sc_int_v3, step/cycle, expect 100.0 mV)
Cs/Cf 0.5/1: 100.19 mV tt27; 2/4: 99.99; 8/16: 100.00. Input m12→24/48
(2×/4× area): 99.99/99.99 tt27, ss105 99.75→99.90 (in4x halves ss step err),
ff−40 100.00→100.01. Bias 2×: 99.88, Idd 157→287 µA — no benefit, falsified
for step accuracy. Cs8+in4x+bias2x: 99.95. Real TG switches: w2.0 dead100n
100.08, dead20n 100.08, **overlap20n 63.2 mV catastrophic**; w0.3: 99.54
(−0.46% Ron settling), overlap 87.5. PVT tg2: ss105 99.76, ff−40 100.05.
Zero-input drift −2 µV/cycle all switch types (injection below resolution,
offset-dominated [U]). Settle-tail metric in json is invalid (samples during
step) — not used. Idd integrator ~154–159 µA PVT.

## Retained FAIL / NOT_RUN / next
FAIL retained: 20 mV system SNDR (PGA switch-Ron floor + ADC), flicker f1
unchopped, PGA ff−40 asym/ripple/THD, unity-gain peaking, offset tone-lock,
overlap-clock sensitivity. NOT_RUN: tran-noise/PSS (folding [E] only),
transistor CDS/AZ, ref-buffer noise, full modulator transistor FFT/MC,
50 Hz THD, drawn inW2/inW4 parallel layout, BG MC (untouched).
Next in order: (1) switch-Ron vs injection co-design: swi0.5–1.0 with dummy/
bottom-plate + inW2 tran+noise (target fold resid ≤0.55 µV with asym ≤0.5%);
(2) chopped tran-noise deck to validate folding r; (3) inW2 as PGA core
candidate re-qual (UGB/MC/layout); (4) offset-residual tran + dither/HPF
SNDR definition freeze with owner. Production HOLD, failures retired 0.
Evidence: decks/ 205, logs/ 207, raw/ 151 MB regenerable, results/*.json,
MANIFEST.sha256.
