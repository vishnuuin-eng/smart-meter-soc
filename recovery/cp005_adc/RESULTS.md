# CP005 stream B — ADC transistor-level qualification (D-26 blockers)

Date 2026-12-20. Scope: bounded ngspice transistor-level checks of the
retained 1-bit 2nd-order DS ADC. No architecture change, no chopping,
no multibit, no ADC closure claim. Provisional qualification retained
as CP004: SNDR ≥85 dB, 201 mVpk, 500 Hz BW, after continuous
CIC+droop; 20 mVpk FAIL (70.93 dB) retained explicitly.
Writes only in `recovery/cp005_adc/`. No git push.

Tools: ngspice-42 (apt copy lost in a VM restart mid-run; workspace
copy `~/workspace/tools/ngspice/bin/ngspice` used thereafter, same
version), GF180MCU PDK `sm141064.ngspice` typical/ss/ff (+bjt/res
libs for bandgap), decks include `adc/bias_gen.spice`,
`adc/ota_fc_v3.spice`, `adc/comp_latch.spice`, `adc/bandgap.spice`
read-only. Int1 caps Cs=Cd=2 pF, Cf=4 pF (a1=b1=0.5, NG=2);
Int2 Cs=Cd=0.25 pF, Cf=1 pF (a2=b2=0.25, NG=1.5); CL=1 pF;
fs=819.2 kHz, phi width 534 ns.

## Verdict summary

| D-26 item | verdict | headline |
|---|---|---|
| OTA white noise per-sample equivalence (227 µV/sample → 85.58 dB, 21/32) | **PASS (resolved, model was pessimistic in-band)** | Total per-cycle dx σ equiv 247 µV/sample input-referred, BUT dx noise is differenced (lag-1 corr −0.50/−0.44); alias-summed in-band white ND = 2.72 µVrms input-referred = 77.9 µV/sample white-equivalent. With kT/C 64: 100.8 µV/sample total vs CP004 baseline 118.7. White-only predicted SNDR 92.65 dB median, 32/32 (estimate) |
| OTA flicker corner (BLOCKED; 10 µVrms→86.37, 30→78.58) | **FAIL on PDK-model evidence** | Measured corner ≈63 kHz tt (59 ff / 66 ss), K=1.54e-11 V², e_n(100 Hz)=385 nV/√Hz. In-band (25–500 Hz) flicker ND = 13.36 µVrms input-referred ≡ 24.9 µVrms in CP004 record-normalised definition. Predicted SNDR @201 mV = **80.15 dB median, 0/32** (estimate). Provisional 201 mV qualification does **not** survive measured flicker |
| Slew proxy (0.5 fail / 0.75 V/µs pass, unmeasured) | **PASS** | Measured max slope (5 ns window) 12.9–29.4 V/µs for 0.2–0.5 V follower steps, tt/ss/ff — >17× the 0.75 V/µs proxy threshold. Settling err @490 ns ≤83 µV worst (ss, +0.5 V step; 0.017% of step), ≤4.5 µV tt |
| Reference noise (200 µV/sample → 85.12 dB, 18/32) | **PASS for divider thermal; BLOCKED for supply noise** | DAC divider node σ=11.73 µV total (vdacp/vdacn), vcm 8.30 µV — 17× below the 200 µV assumption; in-band bound 0.41 µVrms, negligible. But DAC/Vcm divider hangs off VDD: supply→vcm transfer 0.50 LF, input-referred ≈1.0× in-band supply noise — supply spectrum unknown, unquantified |
| Comparator (feasibility) | **PASS (delay)** | Decision 66–96 ns after clk2 for overdrive 200→0.2 mV, tt/ss/ff; nominal offset ~0 (symmetric ±dv delays identical). Noise/metastability not transistor-measured; CP004 behavioural pass retained |
| 20 mVpk | **FAIL retained** | White-only estimate 72.6 dB; with flicker 60.1 dB; 0/32 either way |
| Overall provisional qual @201 mV | **FAIL (flicker)** | CP004 CONDITIONAL_PASS condition (a) resolves adversely: white passes with margin, flicker fails by ~4.9 dB median. No closure; owner decision required (see §7) |

Measured vs estimated: OTA spectra, H_dx(f), slew, divider/bandgap
noise, comparator delay are **measured** (ngspice). All SNDR numbers
in this file are **estimates** — CP004 behavioural `simulate()` /
analytic ND budget fed with measured equivalents; no transistor-level
SNDR FFT was run.

## 1. OTA noise spectra (.noise, measured)

Follower CL=1 pF, Ibias=12 µA. Reproduces 5aw: onoise_total
220.1 µVrms tt (10 Hz–100 MHz; 5aw 218 µV, 1 Hz–100 MHz),
211.5 ss / 224.9 ff.

Fit e_n² = e_w² + K/f (e_w from 0.8–2 MHz, K from 50–2000 Hz):

| corner | e_w nV/√Hz | K (V²) | corner K/e_w² | e_n@100 Hz | e_n@1 kHz | e_n@1 MHz |
|---|---|---|---|---|---|---|
| tt | 15.67 | 1.543e-11 | 62.8 kHz | 385 nV/√Hz | 128 | 15.5 |
| ss | 16.26 | 1.748e-11 | 66.1 kHz | 410 | 136 | 16.1 |
| ff | 15.10 | 1.353e-11 | 59.3 kHz | 361 | 120 | 14.9 |

Int1 phi2-frozen config (NG=2): onoise_total 187.0 µV tt
(198.9 ss / 187.8 ff); onoise 25–500 Hz = 13.81 µVrms tt.
Int2 phi2-frozen: 279.9 µV tt. Frozen-config totals are **not**
per-sample equivalents (see §2).

## 2. Per-sample equivalence — method and result (measured transfer)

Method: sine injection in series with OTA inp of the **cycling** SC
integrator; per-cycle output increment dx_n sampled at phi2 end;
H_dx(f)=|dx|/e_inj by least-squares fit. Cross-checked by PWL
bandlimited-white injection of known PSD.

Key measured facts (Int1, tt):
- H_dx → 0.97–1.00 at 500 Hz–10 kHz (= NG−1 = 1.0, charge-
  conservation prediction for slow e_n/offset: dx=(Cs+Cd)/Cf·e_n).
  Input-referred slow-noise/offset factor is therefore
  (NG−1)/a1 = **2.0×**, not 1.0× as in CP004's behavioural offset
  injection — DC offset sd in silicon predicted ≈2.46 mV
  (σ_OTA 1.23 mV ×2) vs CP004's 1.20 mV. DC-only, HPF/cal item,
  SNDR unaffected (CP004 §5).
- H_dx = 1.4–3.1 across 0.2–8 MHz (dense sweep, 38 pts), rolling
  off above ~10 MHz. ∫H_dx²df ≈ 70.7 MHz.
- PWL white injection (PSD 50 nV/√Hz, 2 seeds ×240 cycles):
  dx σ = 397/392 µV, lag-1 correlation **−0.50/−0.44**. Scaled to
  e_w=15.67 nV/√Hz: dx σ=123.6 µV/cycle ≡ 247 µV/sample
  input-referred total variance — consistent with ∫H² (263 µV,
  within PWL sinc-rolloff/statistical error). **But** the dx
  sequence is differenced: its PSD is concentrated out-of-band, so
  total variance is the wrong SNDR metric.
- Correct in-band metric: alias sum A(f0)=Σ_k|H_dx(f0+k·fs)|².
  Measured at f0=10 kHz (fit-conditioned proxy; f0=225 Hz fits are
  ill-conditioned over feasible record lengths and were discarded):
  H=1.00–1.11 for k=0..9, rolling to 0.30 at k=20; **A=15.09**.
  In-band white ND = e_w·√(A·500)/a1 = **2.72 µVrms**
  input-referred ≡ **77.9 µV/sample** white-equivalent
  (ND = σ·√(1000/fs)). ss/ff scaling by e_w: 80.9/75.1 µV/sample
  (estimate, same H).

So CP004's 227 µV/sample white case (85.58 dB, 21/32) was a
category error: 218 µV was a follower onoise_total, and even the
true total dx variance (247 µV/sample equiv) does not land in-band.
Measured white + kT/C: √(77.9²+64²)=100.8 µV/sample, **below** the
118.7 µV/sample CP004 baseline. White-only ND budget 3.57 µVrms
(incl. 0.566 µV residual) → analytic 92.0 dB @201 mV; CP004
behavioural rerun M=32: **92.65 dB median, min 90.05, 32/32**
(estimate). White noise is not the limiter.

## 3. Flicker (measured corner, estimated SNDR impact)

In-band flicker ND (input-referred, 25–500 Hz, H_dx≈1, /a1):
√(K·ln(500/25))/0.5 = **13.36 µVrms tt** (14.22 ss / 12.51 ff by
K scaling, estimate). CP004's flicker definition (record-normalised
1/f RMS, in-band fraction 0.537) equivalent: 13.36/0.537 =
**24.9 µVrms** — between CP004's 10 µV (86.37 dB) and 30 µV
(78.58 dB) cases, closer to the latter.

ND budget (tt, input-referred µVrms): white 2.72, flicker 13.36,
kT/C 2.24, ref bound 0.41, residual 0.57 → total 13.83 µVrms →
analytic SNDR 80.24 dB @201 mV, 60.20 dB @20 mV.
CP004 behavioural rerun (M=32, seed 20261224, white 100.8 µV/sample
+ flicker 24.9 µVrms): **201 mV: 80.15 dB median, min 76.93, 0/32**;
20 mV: 60.15 dB, 0/32. Adding ref 11.7 µV/sample: 80.16 dB
(unchanged). Baseline reproduction in same harness: 91.04 dB,
32/32 @201 mV; 71.00 dB @20 mV — harness validated.

Caveats: (i) flicker is PDK-model evidence only — GF180 open-PDK
1/f parameters are not silicon-qualified; actual corner could differ
either way, but no evidence supports assuming it away. (ii) Int2
flicker/white is loop-shaped (in-band suppression ~2πf/(fs·a1)
≈0.0035 @225 Hz) — negligible, estimate. (iii) H_dx low-f =1.0
measured at 5–10 kHz + charge-conservation theory; direct 25–500 Hz
H_dx fit is record-length limited.

## 4. Slew and settling (measured)

Follower CL=1 pF, steps from 1.65 V; max slope over 5 ns window:

| step | tt | ss | ff | err@490 ns (tt/ss/ff) |
|---|---|---|---|---|
| ±0.2 V | 14.0–14.1 V/µs | 12.9–13.8 | 13.8–14.9 | ≤0.7 µV |
| ±0.5 V | 21.7–27.5 | 13.6–29.4 | 22.4–24.1 | +1.2/+83/+0.005 µV (rise), −4.5/−1.9/−13.4 µV (fall) |
| +1.0 V | 19.2 | 14.3 | 23.9 | final 2.58/2.45/2.64 V — output-range limited, does not reach 2.65 V; settle 60 ppm 0.89–1.46 µs |
| −1.0 V | 26.4 | 32.2 | 22.7 | 45/7.9/242 µV |

SC Int1 cycling: dx=199.98 mV vs 200 ideal (vin−vcm=+0.4 V, tt,
before saturation); dx=399.30 vs 400 (+0.8 V). Slew proxy threshold
0.5–0.75 V/µs is cleared by >17× at operating steps; the binding
large-signal limit is output range near the positive rail, already
bounded by CP004 overload behaviour (cliff at 400 mVpk FS).
Settling ε at 490 ns ≤0.017% worst-case — inside CP004's benign
ε≤5% sweep. **PASS.**

## 5. Reference (measured)

Divider as in sd_mod2 (35 µA, decap 60/30/30 pF), .noise:
vdacp/vdacn σ_total=11.73 µV, PSD 19.17 nV/√Hz LF;
vcm σ=8.30 µV, 19.76 nV/√Hz. Sampled DAC noise ≈11.7 µV/sample
input-equivalent (Cd1/Cs1=1) vs CP004's 200 µV/sample stress case —
in-band bound 0.41 µVrms, negligible vs flicker. **PASS (thermal).**

Supply path **BLOCKED**: divider hangs off VDD. Measured AC
transfer VDD→vdacp 0.621, →vcm 0.500, →vdacn 0.379 at LF
(decap rolls off ≥100 kHz). DAC level (vdacp−vcm) supply gain
0.121; vcm noise enters via OTA inp with input-referred factor 2.0,
so in-band supply noise maps ≈1.0× to input-referred ND. No supply
noise spectrum exists in evidence; a 10 µVrms in-band supply
component would alone rival flicker. Requires supply spec/PSRR
budget decision.

Bandgap: vref=1.2162 V tt (1.2202 ss / 1.2179 ff), Idd=134 µA tt
(111 ss / 169 ff) with bias loads. vref .noise is large
(PSD 3.24 µV/√Hz @100 Hz, 55.1 µVrms 25–500 Hz, onoise_total
2.47 mVrms hi-Z node) but vref does not drive the DAC (divider
does); it sets bias currents only. Bias-noise modulation of OTA
operating point unquantified — minor BLOCKED, second-order.

## 6. Comparator (measured delay; noise BLOCKED)

Double-tail, bias diodes 24/18 µA as in sd_mod2, CM=1.65 V:
decision (|outp−outb|>1.65 V) 67.9 ns @200 mV, 82.7 @20 mV,
88.5 @5 mV, 92.6 @1 mV, 96.0 @0.2 mV after clk2 (tt);
ss/ff within ±1.5 ns. ±dv delays identical → nominal offset ≈0
(random σ0.72 mV cited from 5aw, not rerun). Eval-window average
Idd ≈76.7 µA incl. bias diodes. Delay ≪ phi2 window. **PASS.**
Input-referred noise/metastability not transistor-measured
(dynamic latch, no .noise); CP004 behavioural pass
(noise ≤2 mVrms, flip p≤1e-2) retained as estimate.

Int2 zero-injection anomaly (flagged, not resolved): standalone
cycling Int2 output sat at ~0.28 V drifting +2.2 mV/cycle with
zero input — startup/ringing rectification in the standalone TB
(phi2 last-200 ns pp 26 µV once settled). In-loop feedback bounds
x2; equivalent is a shaped offset. Needs one confirmatory in-loop
check before relying on Int2 standalone numbers; Int2 noise
contribution is shaped-negligible regardless (§3).

## 7. PPA and disposition

Power (measured, tt): OTA+bias_gen 156.2 µA = 0.515 mW per
integrator (155.0 ss / 157.1 ff µA); bandgap 134.3 µA = 0.443 mW;
divider 35 µA = 0.116 mW; comparator eval avg 76.7 µA incl. bias
diodes (duty-cycled in loop). No new AFE total claimed; CP004-cited
3-ch AFE 4.77 mW tt stands. Area: unchanged (no layout change).

Disposition for owner (no action taken here): provisional
201 mV/85 dB qualification **fails on measured flicker**
(~80.1 dB predicted) while white/slew/ref-thermal/comparator pass.
Options are owner-gated and were out of scope: (a) accept/re-spec
SNDR or spec amplitude/frequency, (b) flicker mitigation
architecture decision (previously excluded chopping/auto-zero, or
input-pair area/device-type re-trade — K must fall ~×12 in power,
i.e. e_n,fl ×3.5, for median 85 dB with margin), (c) silicon/PDK
flicker-model validation. 20 mV FAIL retained under all measured
scenarios. ADC not closed.

## 8. Reproducibility

Scripts: `cp005_spice.py` (noise/hdx/slew/ref/comp/power),
`cp005_hdx_dense.py`, `cp005_white_pwl.py`, `cp005_alias.py`
(superseded f0=225 fits, kept for audit), `cp005_alias2.py`,
`cp005_post.py`, `cp005_predict.py`. Results: `cp005_results.json`,
logs `*.log`, decks `*.spice` (tran raws deleted for size,
regenerable; ngspice logs truncated to head/tail). PATH must include
workspace ngspice after VM restart. Prediction harness imports
`../cp004_adc/cp004_adc.py` read-only.
