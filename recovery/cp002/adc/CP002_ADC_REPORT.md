# CP002 Workstream A — ADC model audit + Option C behavioural screening
Date 2026-12-20. Resume context a90b8ab / RECOVERY_CHECKPOINT_001.
**No spec relaxed: SNDR >= 85 dB in 500 Hz stands. No transistor redesign,
no full AFE layout, no git push (parent consolidates).** Behavioural only.
Originals preserved before any work in `preserved/` + `preserved/SHA256SUMS.preserved`
(m1_repro.py 3deef2ac…, sd_model.py ef7c2990…, ADC_SPEC.md a2d3a92c…).

Method (unless stated): paired common-random-number draws, seed 20261220,
model equations = recovery/m1/m1_repro.py (= 5ax/5aw), fs 819.2 kHz,
FS 400 mV pk, 225 Hz coherent, amp 201 mV, N=65536, rect FFT 2nd half,
SNDR500 = bin9/(bins1..20-bin9). M=64 residual/diagnostics, M=32 sweeps/
screening (binomial SE ~±6 pts at M=64, ~±9 pts at M=32 near 50% — screening
resolution, not yield). "low<75" = low-performance class (see §2.2 rename).

## 1. Residual table reproduction — ONCE, exact match
M=64, seed 20261220, sigma 1.23 mV, chop_div=16:

| residual | spec>=85 (given) | med dB (given) | low<75 |
|---|---|---|---|
| ideal 0% | **53.1% (53.1)** | **85.9 (85.9)** | 32.8% |
| 0.03% | **45.3% (45.3)** | **84.3 (84.3)** | 43.8% |
| 0.1% | **40.6% (40.6)** | **82.0 (82.0)** | 35.9% |
| 0.3% | **23.4% (23.4)** | **73.9 (73.9)** | 53.1% |
| 1% | **6.2% (6.2)** | **68.7 (68.7)** | 75.0% |

All five match exactly. Not rerun again. **Standalone chopping rejected**:
even ideal chopping caps at the ~53% bimodal baseline, and 0.03% residual
(~0.4 uV rms of sigma) already costs 8 pts; 1% (~12 uV) collapses to 6.2%.

## 2. CP002-01 model audit / correction
### 2.1 Chop-frequency label correction
`sgn` flips every `chop_div` samples => period `2*chop_div`,
**f_chop = fs/(2*chop_div)**. Prior labels were 2x too high:
div8 = fs/16 = 51.2 kHz (labelled fs/8/102.4k), **div16 = fs/32 = 25.6 kHz
(labelled fs/16/51.2k)**, div32 = fs/64 = 12.8 kHz (labelled fs/32/25.6k).
5ax C model: mode1 div1 = fs/2 correct; mode2 div64 = fs/128 = 6.4 kHz
(labelled "fs/64 (6.4kHz)" — frequency right, divisor label wrong).
All CP002 labels use chop_div + corrected frequency. Conclusions unchanged
(rate was not critical), but any transistor chop-clock spec must use 25.6 kHz
for the div16 configuration, not 51.2 kHz.

### 2.2 "Locking / limit cycle" is not supported — rename to low-performance class
SNDR<75 dB is a performance class, not proof of a limit cycle. Diagnostics
(M=64; zero / +10 uV / sigma / ideal-chop / resid-0.1%):
- Low class: spectral entropy 0.999–1.000 (flat), tone prominence
  (max spur / median in-band bin) 0.3–0.6 dB, top-3 spur share of in-band
  noise 0.167–0.178 (≈3/19, i.e. no dominant spur), spur -72 to -79 dBc.
  Pass class by contrast: entropy 0.88–0.90, prominence 5.0–6.1 dB,
  top-3 share 0.38–0.40. **The low class is broadband in-band noise-floor
  elevation (~30 dB), not an idle tone.**
- PSD (dBc/bin, median): low class flat -72.3 from bins1–256; pass class
  -102 in-band, -92 bins65–256, -69 bins257–1024; both -42 bins1025–4096,
  -32.6 above. Noise shaping is absent in-band in the low class.
- State/sequence: residual autocorrelation peak ~0.16 at lag 2 in **all**
  classes (HP dither signature); unique 128- and 1024-bit blocks = 100%
  in all classes; quantised-state (2^-10 grid) repeat fraction 2.5–2.9%
  in all classes, uncorrelated with SNDR. No periodicity evidence.
- Correct language going forward: "low-SNDR broadband class", mechanism
  UNKNOWN (state-space regime with lost in-band shaping), not "tone locking".
  This also weakens tone-targeted fixes (dither/hysteresis — consistent
  with their prior failure).

### 2.3 90% pass-rate provenance: UNAPPROVED PROVISIONAL
Repo search (meter/ + project/, *.md/*.py/*.c): the only ">=90%" ADC
pass-rate criterion is the assertion in `recovery/m1/m1_repro.py:220`
(`assert spec_pct >= 90.0`), introduced in M1 with no owner approval,
standard, or datasheet source found. ADC_SPEC.md specifies SNDR>=85 dB/500 Hz
with **no pass-rate/yield criterion and no estimator definition**.
Classification: **unapproved provisional** — do not use as a gate until the
owner sets a yield criterion (and M large enough to measure it; M=64 cannot
resolve 90% vs 85%).

### 2.4 Zero-offset baseline is inadequate — not offset-only
Zero offset (M=64): spec 54.7%, med 86.0, low 37.5%. Ideal chop ≈ same.
Offset worsens it (sigma: 4.7%/68.5; +10 uV: 0%/67.0) but removing offset
perfectly still fails ~45% of trials. Any fix must address the loop's
intrinsic bimodality, not only offset. Sweep evidence (M=32):
- Freq 50/125/225/475 Hz: zero spec 53/41/47/50%, sigma 6.2% at all freqs.
- Amp 20/100/201/320 mV: zero spec 0/16/47/63% (med 64/81/85/91);
  sigma 0/0/6/16%. Spec is amplitude-dependent; 85 dB at 20 mV is
  unreachable in this model (noise floor) — spec amplitude must be frozen.
- Polarity: +10/-10 uV both 0% spec med ~67; ±100 uV 12.5/6.2%;
  ±1000 uV 21.9/15.6%. Symmetric, non-monotonic in magnitude (reproduced).
- Initial conditions (zero offset): IC=zero spec 31.2% med 59.8,
  random 46.9%/84.5, large 59.4%/86.6. **Startup state selects the class**
  — reset/IC control is a real (untested in silicon) variable.
- Longer records: 225 Hz N=262144 zero spec 50.0% med 85.6, low 43.8%
  (histogram <65:12%, 65–75:31%, 75–85:6%, >=85:50%) — **bimodality
  survives**; sigma N=262144 spec 12.5% med 75.4 (mid class grows:
  65–75:44%, 75–85:44%). 250 Hz record series +100 uV: spec
  21.9% (N=32k) -> 9.4% (64k) -> 0% (128k) -> 0% (256k), med 79.9->73.8:
  short records overstate pass rate (state switching averaged in).

### 2.5 Numerical / measurement artifacts — FFT-vs-DFT was not sufficient
FFT vs direct DFT (M1, max diff 4e-14 dB) validates only transform
arithmetic. CP002 checks (M=32 unless stated):
- **Estimator definition is the largest uncertainty.** Synthetic
  2nd-order-shaped noise (true in-band SNDR 129.2 dB, OOB level similar to
  modulator): rect FFT reads 67–71 dB, Hann 106, Blackman 122,
  sinc3-decimated 74. Rect leakage from shaped OOB noise is severe in
  principle. BUT on modulator bits, circular-Kaiser-FIR decimation
  (fc550 Hz, alias bands -121 dB or better) agrees with rect within
  ~0.3 dB median and identical spec% (zero 50.0 vs 46.9, sigma 6.2/6.2,
  +10 uV 0/0), and longer records do not heal the low class (§2.4).
  Conclusion: low class is real in-band noise, not rect leakage; absolute
  dB values carry estimator uncertainty, pass/fail ordering does not.
- Windowed estimators are **biased and must not be used to claim pass**:
  Hann/Blackman without demeaning read sigma med 52/51 dB (DC-bin leakage
  into bins1–2; synthetic DC test reproduces: true 129 -> Hann 46.7 at
  DC=0.003 FS); with demeaning they read spec 56–75% for **all** conditions
  incl. sigma (75%, med 88.1) — a leakage floor (synthetic demeaned Hann
  floor ~92 dB at true 129). First naive 3-bin window attempt in
  cp002_run.log was invalid (Blackman med 19.7) and is superseded by
  cp002_extra/extra2/extra3 logs; kept for audit trail.
- Decimation matters if spec is at decimator output: boxcar128 med
  54.4 (zero), sinc3 CIC (centred, droop-corrected) med 75.4 spec 9.4%
  (zero) / 82.0 spec 21.9% (+100 uV) vs raw-bit rect 84.5/46.9% and
  79.2/12.5%. CIC aliasing of shaped noise degrades output SNDR;
  ADC_SPEC does not state whether 85 dB applies at modulator PSD,
  CIC output, or post-metrology-filter. **Freeze this definition.**
- Coherent tone required: 237.5 Hz off-coherent rect med -1.2 dB,
  Hann 31.7, Blackman 53.0 (all spec 0%) — leakage artefact, guarded by
  coherent test tones only; silicon test plan must use coherent sampling
  or a validated window+bin-sum method.
- Precision: float32 ≈ float64 (zero spec 53.1 vs 46.9 M=32, med 86.2/84.5;
  +100 uV 9.4/12.5) — not a precision artefact at float32. Float16 state
  distorts badly (zero 34.4%, +100 uV 0%/med 69.7; leak 7e-4 below eps) —
  irrelevant to analog silicon, relevant only to any fixed-point model.
- First vs second half: zero spec 46.9/46.9 med 82.7/84.5; +100 uV
  9.4/12.5 — startup transient discard is not driving results (but IC
  choice is, §2.4).

## 3. CP002-03 Option C behavioural screening (no transistor redesign)
Same SNDR method/seeds. Conditions: sigma 1.23 mV unchopped, and sigma +
chop_div16 (25.6 kHz) with 0.1% residual. M=32. Full table: cp002_tables.csv.

| variant | sigma spec/med/low | chop-resid0.1% spec/med/low | maxX | ampErr med |
|---|---|---|---|---|
| V0 baseline 2nd a.5/.25 b.5/.25 | 6.2 / 69.1 / 78.1 | 43.8 / 81.7 / 40.6 | 1.36 | -0.116% |
| V1 coeff a.25/.5 b.25/.5 | 9.4 / 67.7 / 84.4 | **59.4 / 86.5 / 12.5** | 0.81 | -0.264% |
| V1b 2nd poles0.7 a.18/.5 b.18/.6 | 6.2 / 69.0 / 75.0 | 56.2 / 87.6 / 6.2 | 0.87 | -0.451% |
| V2 coeff a.5/.125 b.5/.125 | 6.2 / 69.7 / 78.1 | 43.8 / 82.1 / 28.1 | 1.36 | -0.116% |
| V3 resonator g=0.01 (~6.5kHz zero) | 0 / 66.5 / 100 | 0 / 68.8 / 96.9 | 1.36 | -0.555% |
| V3b resonator g=3e-5 (~350Hz zero) | 9.4 / 69.3 / 78.1 | 40.6 / 81.9 / 34.4 | 1.36 | -0.118% |
| V4/V5 naive 3rd CIFB | **unstable, states diverge to 1e7–1e8, ampErr -82%** | same | — | — |
| V4b 3rd poles0.5 a.5/.5/.5 b.5/1.5/1.5 | 9.4 / 69.0 / 81.2 | 46.9 / 82.6 / 40.6 | 3.78 | -0.402% |
| V4c 3rd poles0.6 a.256/.5/.5 b.256/.96/1.2 | 9.4 / 68.3 / 75.0 | 59.4 / 87.6 / 9.4 | 2.48 | -0.502% |
| V4d 3rd poles0.5 + 3b multibit | 40.6 / 82.4 / 15.6 | 53.1 / 85.3 / 6.2 | 1.89 | -0.402% |
| V6 multibit 3b/7lvl DAC ideal | 43.8 / 84.1 / **0** | 59.4 / 87.6 / **0** | 0.65 | -0.114% |
| V7 3b DAC unit-sigma0.5% no DEM | 43.8 / 84.0 / 0 | 62.5 / 86.3 / 0 | 0.65 | -0.114% |
| V8 multibit 4b/15lvl DAC 0.5% no DEM | **96.9 / 89.0 / 0** | 84.4 / 88.5 / 0 | 0.57 | -0.115% |
| V9 3b DAC unit-sigma2% no DEM | 34.4 / 82.5 / 3.1 | 50.0 / 85.2 / 0 | 0.65 | -0.114% |
| V10 OSR x2 fs=1.6384 MHz | 12.5 / 74.5 / 56.2 | 56.2 / 88.0 / 21.9 | 1.36 | -0.117% |

Zero-offset references: V6 71.9%/89.1, V1b 68.8%/88.2, V4c 68.8%/88.5,
V4b 46.9%/84.6, V0 46.9%/84.5 (M=32).
Overload (M=16, N=32768, 250 Hz, zero offset): amp320/360 mV —
V0 spec 50/75% maxX1.56/1.58; V1 87.5/81.2 maxX1.08/1.17;
V1b 93.8% @320 maxX1.15; V6 93.8/87.5 maxX0.94/1.04;
V8 93.8/100 maxX0.86/0.96; **V4b diverges @320, V4c diverges in 69%
@320** (maxX 1e7) despite pole placement — 1-bit 3rd-order overload
instability at 0.8 FS; V4d (multibit) stable @320 (75%, maxX2.80).

Interpretation / honest negatives:
- **Multibit is the only screened change that eliminates the low class**
  (3b: low 0% in all conditions; 4b sigma-unchopped spec 96.9% med 89.0
  p5 85.4 — best result, M=32 so 95% CI on 96.9% is roughly 84–100%).
  DAC unit mismatch 0.5% without DEM costs ~nothing at 3b/4b in-model;
  2% costs ~9 pts at 3b. DEM not modelled (static INL only) — DEM would
  shape DAC error but adds logic/switching; not claimed.
- Coefficient retuning (V1/V1b) helps only with chopping (59/56% spec,
  low 12.5/6.2%), reduces state swing (maxX 0.81–0.87 vs 1.36, better OTA
  headroom), worsens gain error (-0.26/-0.45%, calibratable in principle).
  Alone (sigma unchopped) it does not fix offset sensitivity.
- Resonator: harmful at g=0.01, neutral at g=3e-5 (zero in 500 Hz band
  needs g~3e-5, cap ratio impractical and effect nil). Rejected.
- 3rd order 1-bit: naive coefficients unstable; pole-placed versions match
  baseline at best, need 1.8–2.8x state swing, and overload-diverge at
  320 mV. Rejected as screened; 3rd+multibit (V4d) works but is dominated
  by 2nd+multibit (V6/V8) on swing/complexity.
- OSR x2: improves medians (chop-resid med 88.0) but low class persists
  (21.9%); per-sample noise held constant (optimistic). Not sufficient alone.
- Quant-noise ceiling: p95 ~91–92 dB for all 1-bit variants (input
  noise/dither floor in model); multibit raises p5 (V8 p5 85.4 sigma)
  rather than p95. Metering: ampErr median -0.11% baseline/multibit
  (gain-calibratable), DC sd 1.18 mV sigma-unchopped -> ~0.015 mV
  chop-resid0.1% (1-bit) / 0.001–0.002 mV (multibit+chop); energy HPF
  handling unchanged from prior Option A evidence. R-EN not re-verified
  for any variant — required before any adoption.
- Clock/OTA/power/area (**estimates**, anchors AFE 4.77 mW/3ch tt,
  keepout 0.33 mm2): coeff change ~zero PPA, same OTA (GBW 29–31 MHz
  class) and clock; resonator ~zero (rejected anyway); 3rd order
  +1 OTA est +0.3–0.6 mW/ch, +0.01–0.03 mm2/ch, swing/headroom risk;
  multibit 3b 6 comparators + DAC est +0.05–0.15 mW/ch, 4b 14 comparators
  est +0.1–0.3 mW/ch, DAC cap area + DEM logic if added, DAC settling to
  3–4b in half-period is the new OTA/switch requirement, clock unchanged
  819.2 kHz, chop clock 25.6 kHz if retained; OSR x2 clock 1.6384 MHz,
  OTA GBW ~2x class est +0.5–1.0 mW/ch. None measured; transistor
  feasibility UNVERIFIED for all.
- Alternative architectures (note only, justified by multibit result +
  metering use): MASH 2-1 (digital cancellation, mismatch-sensitive),
  incremental sigma-delta (line-cycle reset integration fits metering,
  offset/IC behaviour differs — IC sensitivity in §2.4 makes this worth
  a bounded behavioural look), SAR ~16b at 6.4 kS/s (no idle-class
  mechanism, cap-DAC linearity/area is the cost). None screened here;
  do not claim.

## 4. Verdict / next bounded steps (owner-gated)
1. R-SNDR FAIL stands under the historical rect-FFT definition; standalone
   chopping rejected (§1). Spec not relaxed.
2. Before any pass/fail or yield claim: owner freezes (a) estimator +
   measurement point (modulator PSD vs CIC output vs post-filter),
   (b) spec amplitude/frequency, (c) pass-rate criterion (90% currently
   unapproved provisional, §2.3).
3. Only promising screened direction: **2nd-order multibit (4b > 3b),
   with or without chopping** — next bounded step if owner approves:
   larger M (>=256), DEM modelling, DAC mismatch/settling sensitivity,
   R-EN re-verification, then transistor feasibility. This is a redesign
   decision, not authorised by CP002.
4. Language correction: "low-SNDR broadband class", not tone locking (§2.2);
   chop clock for div16 is 25.6 kHz (§2.1).

## 5. Evidence / commands / runtime
Files in recovery/cp002/adc/: CP002_ADC_REPORT.md (this), cp002_adc.py,
cp002_resume.py, cp002_extra.py, cp002_extra2.py, cp002_extra3.py,
merge_evidence.py, cp002_run.log, cp002_resume.log, cp002_extra.log,
cp002_extra2.log, cp002_extra3.log, cp002_resume_results.json,
cp002_extra_results.json, cp002_extra2_results.json,
cp002_extra3_results.json, cp002_tables.csv (115 rows),
cp002_combined.json, SHA256SUMS.cp002, preserved/ (originals+hashes).
Commands: `timeout 570 python3 cp002_adc.py` (hit timeout in Option C
after V3b-sigma; log preserved, residual not rerun),
`timeout 540 python3 cp002_resume.py` (204 s, remaining variants +
corrected artifacts), `python3 cp002_extra.py` (113 s),
`python3 cp002_extra2.py` (29 s), `python3 cp002_extra3.py` (28 s),
`python3 merge_evidence.py`. Total sim wall ~16 min across bounded runs
(CPU-throttled VM; each run <10 min). Seeds: draws 20261220, long-record
noise 20261221, DAC mismatch 20261222, synthetic 7/42 as in scripts.
No files edited outside recovery/cp002/adc/. No git push.
