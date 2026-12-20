# CP003 stream A — ADC: multibit defect (CP003-01) + 1-bit actual-chain requalification (CP003-02)

Date 2026-12-20. Behavioural + RTL-equivalence evidence only. No rtl/fw
edits by this stream, CP002 files untouched (cp002_adc.py sha256
ba019ea5… before and after; imported read-only, bytecode writing off),
85 dB/500 Hz spec not relaxed, no measurement freeze claimed — freeze
needs owner approval.

## 0. Verdict

1. **The CP002 "multibit 4b/15lvl 96.9% spec" claim is RETIRED.** It was
   the SNDR of the analog DAC feedback signal (nominal level + mismatch
   error), not of the digital output. Corrected digital SNDR at 0.5%
   unit mismatch: median **67.202 dB, 1/32 pass** (225 Hz). History is
   preserved in CP002; classification corrected here (§1).
2. **The 1-bit baseline passes 85 dB/500 Hz at 201 mV in the actual
   chain** (continuous CIC + droop, second-half coherent FFT): median
   **≈91.0 dB, min ≈89.2 dB, 64/64 and 32/32 pass** at 50/225/475 Hz,
   sigma offset 1.23 mV. The historical "collapse / low-SNDR broadband
   class / offset locking" was an **estimator defect**: rect-FFT of a
   truncated raw-bit segment leaks the huge out-of-band shaped noise
   into the 500 Hz band (§2.2). It is not evidence of a circuit limit
   cycle, and standalone-chopping / coefficient / multibit screening
   rankings made under that estimator (CP002 §3) do not stand as
   circuit rankings.
3. **Recommendation: retain the 1-bit architecture; do not redesign to
   multibit and do not add chopping for SNDR.** Even an ideal 15-level
   DAC processed correctly gives median 91.000 dB — the same input-noise
   floor as 1-bit — while 0.5% DAC mismatch without DEM destroys digital
   SNDR (67.3 dB processed). Offset still appears as DC at the output
   (sd ≈1.13 mV for sigma 1.23 mV) and must be handled by the existing
   metrology HPF/calibration path; it does not degrade in-band SNDR.
4. **Dynamic-range caveat:** 85 dB is amplitude-dependent. Median 85 dB
   crossing ≈**102 mV**; at 100 mV only 13/32 pass, at 20 mV median
   70.85 dB, 0/32. If the frozen spec requires 85 dB at low amplitude,
   that is a noise-floor redesign (≈14 dB at 20 mV), not an offset fix.
   Owner must freeze spec amplitude/frequency, measurement point,
   estimator, DC treatment and pass-rate criterion (§4).

## 1. CP003-01 — multibit defect, corrected model

Defect (cp002_adc.py `run()`, levels>2): `y = lvl[idx] + dac_err[idx]`
was used both as loop feedback (correct: analog DAC output) and as the
recorded output whose FFT gave SNDR (wrong: the ADC digital output is
the nominal level; mismatch error is not known digitally). Inside the
loop the mismatch is largely suppressed in the feedback signal, so the
recorded SNDR looked excellent; subtracting the error (digital output)
exposes unshaped, signal-correlated DAC distortion.

Corrected model (`cp003_adc.py: multibit()`): separates quantizer index
`idx`, nominal digital level `y_dig = linspace(-1,1,L)[idx]`, analog
feedback `y_fb = y_dig + dac_err[idx]`, and mismatch error `dac_err`
(unit-element cumulative INL, mean-removed, no DEM — construction
verbatim from CP002). SNDR from `y_dig`; `y_fb` SNDR kept for audit.
Original config recovered exactly from CP002 code: M=32 paired trials
(first 32 of seed-20261220 draws), sigma offset 1.23 mV unchopped,
201 mV, N=65536, rect FFT second half, bins 1..20 excl. signal,
DAC seed 20261222. No parameter search was needed.

| config (15 lvl, M=32) | feedback med/pass (defective) | digital med/pass (corrected) | Alita fb/dig/pass | digital processed* med/pass |
|---|---|---|---|---|
| ideal, 225 Hz | 88.604 / 29 | **88.604 / 29** | 88.604/88.604/29 ✓ | 91.000 / 32 |
| DAC unit σ0.5%, 225 Hz | 88.957 / 31 (=96.9%) | **67.202 / 1** | 88.957/67.202/1 ✓ | 67.252 / 1 |
| DAC unit σ2%, 225 Hz | 89.836 / 29 | **55.277 / 0** | 89.836/55.277/0 ✓ | 55.327 / 0 |
| DAC unit σ0.5%, 50 Hz | 87.784 / 27 | **60.563 / 0** | 87.784/60.563/0 ✓ | 60.576 / 0 |

\* float CIC+droop continuous, second-half decimated FFT (§2 method).
Processed ≈ raw for mismatched cases: the digital failure is real
in-band DAC distortion, not the estimator defect of §2. Ideal-DAC
processed 91.0 dB = same input-noise floor as 1-bit.

DAC error scale: σ0.5% unit → dac_err rms 0.0086 LSB, max 0.026 LSB,
error-sequence rms median 0.362 mV; σ2% → 0.034 LSB rms, 1.438 mV rms.
Small static INL, large SNDR loss because the error sequence is
unshaped and signal-correlated. DEM was not modelled in CP002 or here;
a multibit path would need DEM + mismatch/settling evidence and, per
the ideal-DAC result, would still not beat the 1-bit noise floor.

Same defect affected CP002 3b variants; corrected (225 Hz, M=32):
7lvl ideal fb/dig 84.141/84.141 (14/32), processed dig 90.992 (32/32);
7lvl σ0.5% fb 83.970 (14/32), dig **63.854 (0/32)**, processed 63.764;
7lvl σ2% fb 82.458 (11/32), dig **51.930 (0/32)**, processed 51.887.
CP002 V6/V7/V8/V9 conclusions are superseded by this table.

## 2. CP003-02 — 1-bit actual chain

### 2.1 Method (exact Alita reproduction)

Full bitstream (`full_bits=True`, same paired draws/noise/dither as
CP002) → continuous integer CIC reference → integer droop reference →
SNDR500 on the **second half of the decimated record** (startup
discarded after filtering; coherent tone; FFT bins 1..500 Hz excl.
signal bin; DC bin excluded). CIC reference replicates
rtl/cic_decimator.v semantics: x=±1, 3 integrators with nonblocking
delays (I2/I3 use previous I1/I2), decimation every R=128 sampling
I3[128k+126], 3 combs (third difference, zero history), 36-bit modular
arithmetic (wrap cancels in combs; int64 cumsums exact at these N),
output comb[21:4] with RTL saturation pattern. Droop reference
replicates rtl/droop_comp.v: Q12 b=[5993,3979,-92], a=[4491,1293],
y in counts<<4, `(acc+2048)>>>12`, 24-bit y clamp, `(y+8)>>>4`,
18-bit saturating output + sat flag; 2-sample reset flush ⇒ zero
histories. Historical estimator = rect FFT, second half of raw bits.

| config, σ1.23 mV, 201 mV unless stated | raw historical med/pass | CIC med/pass | CIC+droop med/min/pass | Alita raw/proc/pass |
|---|---|---|---|---|
| 50 Hz, N=65536, M=64 | 69.429 / 4 | 91.162 / 64 | **91.007 / 89.293 / 64** | 69.43/91.01/64 ✓ |
| 225 Hz, N=65536, M=64 | 68.473 / 3 | 91.152 / 64 | **91.102 / 89.158 / 64** | 68.47/91.10/64 ✓ |
| 475 Hz, N=65536, M=32 | 69.017 / 2 | 90.865 / 32 | **90.949 / 89.150 / 32** | 69.02/90.95/32 ✓ |
| 225 Hz, N=262144, M=32 | 75.360 / 4 | 90.736 / 32 | **90.633 / 89.269 / 32** | 75.36/90.63/32 ✓ |
| 225 Hz, N=65536, M=32, **20 mV** | 49.672 / 0 | 70.966 / 0 | **70.853 / 69.172 / 0** | 49.67/70.85/0 ✓ |

All Alita medians reproduced to <0.005 dB, pass counts exact. No droop
saturation in any main config; CIC output range ≈ ±66.9k counts
(201 mV). Per-trial values: cp003_per_trial.csv.

### 2.2 Why the historical estimator collapsed (leakage, not circuit)

Same 225 Hz M=64 bitstreams, different estimators (median/pass):

| estimator | med dB | pass |
|---|---|---|
| raw 2nd-half rect (historical) | 68.473 | 3/64 |
| raw full-record rect | 67.786 | 3/64 |
| raw 2nd-half Hann (demeaned, bin-sum) | 86.093 | 38/64 |
| raw 2nd-half Blackman (demeaned, bin-sum) | 84.860 | 30/64 |
| extracted segment, zero-pad centred sinc3 | 72.465 | 1/64 |
| extracted segment, circular Kaiser FIR decimation (CP002 extra3) | 68.828 | 3/64 |
| **continuous linear Kaiser FIR decimation** | **91.362** | **64/64** |
| **continuous CIC / CIC+droop (actual chain)** | **91.152 / 91.102** | **64/64** |
| truncated-then-CIC+droop, N=262144 (startup discarded) | 90.671 | 32/32 |

Mechanism: the 1-bit stream's shaped quantization noise is enormous
out of band (median OOB floor −42.3 dBc/bin at bins 1025–4096 vs raw
in-band floor −81.3 dBc/bin; total-to-in-band noise power 77.5 dB).
A rect FFT of a finite raw segment leaks that OOB noise through window
sidelobes into bins 1..20, producing a flat in-band floor
(−81.3 dBc/bin vs −103.9 dBc/bin after droop) ~22 dB above the true
in-band noise. Circular convolution and zero-padding preserve/create
the segment-boundary discontinuity, so CP002's FIR/sinc3 checks
reproduced the leakage instead of removing it; windowed estimators
reduce but do not eliminate it (and carry their own bias). Filtering
continuously first (any adequate low-pass: CIC, droop, linear FIR)
removes OOB noise before truncation, and the result is estimator-stable
(90.6–91.4 dB across CIC/droop/FIR/record lengths).

Synthetic proof (no circuit): sine + 0.5·Δ²white shaped noise, true
in-band SNDR 129.81 dB (analytic PSD integral). Raw 2nd-half rect reads
median 67.02 dB (1/32 pass, wide spread min 57.4/p95 84.3 — the
"bimodal" signature), full-record rect 70.36, continuous CIC 126.39,
CIC+droop 123.73. The historical method fails on a known-good signal;
its trial-to-trial spread and offset/IC sensitivity reflect leakage
interaction with the bit pattern, not a modulator state class. We do
not claim a more detailed physical root cause: none is needed, and the
processed evidence shows no in-band defect to explain.

### 2.3 Bounded sweeps (M=32, σ1.23 mV, 201 mV, 225 Hz unless stated)

Raw = historical estimator, Droop = actual chain. Full table in
cp003_tables.csv / cp003_results.json.

- Frequency 50/125/225/475 Hz: droop med 90.91/90.92/90.90/90.95,
  all 32/32. Raw ≈69 at every frequency.
- Amplitude 20/100/201/320/360 mV: droop med
  70.85/84.85/91.10/94.88/95.89; pass 0/13/64(M=64)/32/32.
  ≈20 dB/decade (noise-floor limited); median 85 dB crossing ≈102 mV.
- Offset zero/+10 µV/+100 µV/+1 mV/−1 mV (constant, paired draws):
  droop med 90.80/90.87/91.04/90.96/90.86, all 32/32, while raw swings
  84.46/67.04/79.24/78.06/75.09. Output DC tracks offset
  (+1 mV → +0.997 mV, −1 mV → −1.000 mV, zero → −0.001 mV): offset is
  a DC/calibration term, excluded from SNDR500 as defined, handled
  downstream (HPF) — not an in-band noise mechanism.
- Initial conditions zero/random/large: droop med 90.94/90.90/90.91,
  all pass. Startup state does not select a performance class in the
  actual chain (second-half discard is conservative; CIC startup is
  3 outputs, droop settles in ~10 samples).
- Noise/dither: noise off → droop med 107.94; dither off → 91.02;
  both off → 109.07. The 91 dB floor is the modelled input white noise
  (√(64²+100²)=118.7 µVrms; predicted in-500 Hz SNDR at 201 mV ≈90.7 dB),
  not quantization, dither, offset or mismatch. ENOB at 201 mV ≈14.8 b.
- Record length 225 Hz N=65536/131072/262144: droop med
  90.90(M32 subset)/90.89/90.63, all pass; raw med rises
  69.06/73.28/75.36 with length (leakage dilution), confirming the
  historical "longer records heal/reveal" behaviour was estimator-side.

20 mV implication: SNDR 70.85 dB is exactly the input-noise floor
scaled by amplitude (201→20 mV = −20.05 dB; 91.10−20.05=71.05 ≈70.85).
Dynamic range to the 85 dB line is ≈102 mV–FS in this model. Whether
that meets the product requirement depends on the frozen spec
amplitude (ADC_SPEC.md states 85 dB/500 Hz without amplitude; the
2000:1 amplitude-error requirement is a separate accuracy criterion,
not SNDR at 20 mV). No circuit defect is indicated at 20 mV.

### 2.4 RTL equivalence (Icarus Verilog 12.0, actual RTL)

Exact bitstreams fed to rtl/cic_decimator.v and rtl/droop_comp.v;
**every output sample compared** with the integer references
(run_rtl_check.py, rtl_check_results.json, ALL_EXACT):

- CIC: min/median/max processed-SNDR trials of the 225 Hz M=64 config
  (trials 23/34/15; droop SNDR 89.158/91.106/94.664), 65536 bits →
  512/512 outputs exact each; edge streams all-ones, all-zeros,
  alternating (8192 bits → 64 outputs) exact each.
- Droop: the 3 trials as 3 channels (512/512 per channel + sat OR),
  edges as 3 channels (64/64 per channel + sat OR), all exact.
- Cascade extension: cic→droop with chip_top mclk-domain wiring/timing
  (en strobe 1-in-16, droop in_valid=cic_valid) on the median trial:
  512/512 droop outputs + sat exact. Plus rtl/metrology_engine.v
  (WINDOW=256 override, v=i=droop out): p_sum=v2_sum=i2_sum=
  550332958270 for first 256 samples, exact vs Python; second window
  550353870651 also produced. **Full chip_top (soc_full/CPU/CDC/
  firmware) was not simulated** — precisely, only the ADC digital
  chain modules and metrology accumulator above.

CIC saturation edge (note only; RTL owned by another stream): the
pre-fix cic_decimator.v (sha256 ea643ad2…, as read at stream start)
clamped trunc pattern 18'h20000 to +131071 unconditionally, so both
comb=+2^21 (sustained all-ones) and comb=−2^21 (sustained all-zeros,
negative full-scale/overrange) read +131071 — a sign flip at negative
FS, verified by step-simulation. During this stream the RTL stream's
CP003-04 fix landed (current sha256 e191ce46…: clamp only if
`!comb_out[22]`); all-zero now reads −131072, all-ones +131071, and
the reference model + expected vectors were updated to current RTL
(only all0 expected entries changed). No SNDR config is affected
(no saturation at ≤360 mV in-model).

## 3. Claim reclassification (history preserved, CP002 untouched)

- "Multibit 4b 96.9% / only fix-class" — **retired** (§1).
- "Low-SNDR broadband class / locking / bimodality" as circuit
  behaviour — **retired**; it is rect-FFT leakage of shaped OOB noise
  (§2.2). CP002's spectral diagnostics described the leakage floor.
- "Offset collapses SNDR; chopping required/rejected" — **superseded**:
  offset does not degrade actual-chain SNDR500 (DC term only);
  chopping is not needed for SNDR. (Chopping might still be considered
  for DC offset itself, a separate metering-accuracy decision.)
- CP002 Option-C variant rankings (coeff retune, resonator, 3rd order,
  OSR×2, multibit) — **invalid as measured** (estimator defect, plus
  recording defect for multibit). Not automatically reversed; no
  variant is needed if the 1-bit chain meets the frozen spec.
- R-SNDR status: **PASS at 201 mV** under the actual-chain definition
  above (min 89.15 dB across main configs), pending owner freeze of
  that definition. R-EN/energy accuracy not re-verified in this stream.

## 4. Owner decisions needed (measurement freeze)

1. Measurement point + estimator: recommend droop-comp output (or CIC
   output; medians differ ≤0.15 dB), continuous filtering, coherent
   tone, discard ≥ startup (CIC 3 + droop ~10 samples; second-half
   discard used here is conservative), bins 1..500 Hz excl. signal,
   DC excluded and specified separately.
2. Spec amplitude/frequency: 85 dB holds with ≥4.15 dB margin at
   201 mV, fails below ≈102 mV (median). Freeze amplitude; if 85 dB is
   required at ≪100 mV, approve a noise-reduction redesign instead.
3. Pass-rate/yield criterion and trial count (M=32/64 here is
   screening resolution, not yield; 90% criterion remains unapproved
   provisional per CP002 §2.3).
4. DC offset handling confirmation (HPF/calibration) as a separate
   spec from SNDR500.

## 5. Evidence, commands, limits

Files in recovery/cp003/adc/: CP003_ADC_REPORT.md (this), cp003_adc.py,
run_rtl_check.py, tb_cic_cp003.v, tb_droop_cp003.v,
tb_cascade_cp003.v, cp003_results.json, cp003_tables.csv,
cp003_per_trial.csv, cp003_run.log, rtl_check.log,
rtl_check_results.json, rtl_vectors/ (bitstreams, expected.json,
RTL outputs). Commands: `python3 cp003_adc.py` (168 s),
`python3 run_rtl_check.py` (~15 s). Seeds: draws 20261220, DAC
20261222, long-record noise 20261221 (CP002 conventions).

Limits: behavioural model only (paired Monte Carlo draws, modelled
input noise/dither; no transistor-level, DEM, layout/PEX or silicon
evidence in this stream); coherent tones only; DC excluded from
SNDR500; amplitude sweep to 360 mV is in-model only (overload/headroom
in silicon unverified); full chip_top not simulated (§2.4).
