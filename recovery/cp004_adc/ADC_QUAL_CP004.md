# CP004 — 1-bit DS ADC qualification campaign (GF180 smart meter)

Date 2026-12-20. Stream output only in `recovery/cp004_adc/`. No edits to
`fw/`, `rtl/`, `adc/` spice/layout, or `pnr/`. No git push. Architecture
retained: 1-bit 2nd-order DS ADC. No chopping, no multibit (by instruction).

## 0. Provisional qualification definition (NOT customer/regulatory spec)

SNDR ≥ 85 dB at **201 mVpk**, 500 Hz BW, measured **after continuous
CIC + droop** (exact integer references reused from
`../cp003/adc/cp003_adc.py`, replicating `rtl/cic_decimator.v` +
`rtl/droop_comp.v`), startup discarded only after continuous filtering
(second half of decimated record, L=256 @ 6.4 kHz, 25 Hz bins),
DC bin excluded from SNDR but DC offset reported separately, coherent
tones, R-SNDR and R-EN reported separately. Evidence class:
**behavioural screening**; transistor-level evidence is cited, not rerun.

## 1. Verdict summary

| item | verdict | basis |
|---|---|---|
| Estimator / CP003 reference reproduction | **PASS** | §2: 91.102 dB median, 64/64 exact; synthetic shaped-noise check |
| R-SNDR @201 mV, 50/125/225/475 Hz, MC256/freq | **CONDITIONAL_PASS** | §3: 256/256 pass each freq, min 87.91 dB; conditional on modelled input noise (see noise item) |
| R-SNDR @20 mV (if 85 dB mandatory there) | **FAIL** | §4: median 70.93 dB, 0/64. Low-amplitude limitation is real and visible |
| ~101 mV median crossing | **NOT an approved threshold** | descriptive interpolation only; at 102 mV only 33/64 pass |
| Offset (OTA σ1.23 mV, ±3.69 mV, σ×3) | **PASS** (SNDR) / DC separate | §5: SNDR unchanged; output DC sd ≈1.20 mV must be handled by HPF/cal |
| Thermal (white) noise | **CONDITIONAL_PASS / BLOCKED** | passes at modelled 118.7 µV/sample; at 227 µV/sample (64 kT/C ⊕ 218 OTA) median 85.58 dB, only 21/32 pass. Per-sample equivalence of the 218 µVrms transistor OTA noise is unresolved |
| Flicker noise | **BLOCKED** (unbounded sensitivity) | §5: 10 µVrms record-normalised 1/f → 86.37 dB (25/32); 30 µVrms → 78.58 dB. No flicker-corner evidence exists |
| OTA finite gain / settling | **PASS** (behavioural) | gain ≥50 dB and settling ε≤5% leave SNDR ≥91.0 dB; gain 40 dB: 88.59 dB but amp err −3.95% (R-EN fail). Measured gain ~65–69 dB, settling ≤60 ppm cited |
| OTA slew | **CONDITIONAL_PASS** | proxy threshold between 0.5 (fail, 61.87 dB) and 0.75 V/µs (pass). No measured slew rate on record |
| Comparator offset/noise/timing/metastability | **PASS** (behavioural) | σ≤5 mV, noise ≤2 mVrms, ELD α≤0.5, flip p≤1e-2 all ≥91.0 dB median |
| Cap mismatch / coeff error | **PASS** SNDR / cal required R-EN | mismatch ×10: 90.95 dB; systematic ±1% coeff → amp err +0.81/−1.19% |
| Charge injection / clock feedthrough | **CONDITIONAL_PASS** | behavioural proxies pass (const ≤1 mV, sig-dep 1%, 1 mV@6.4 kHz); transistor switches not yet simulated (AFE3 limit) |
| Reference noise / gain / offset | **CONDITIONAL_PASS** | ref noise 100 µV/sample: 88.39 dB 32/32; 150: 87.01, 29/32; 200: 85.12, 18/32. Gain err ±0.5% → amp err ∓~0.5% (cal) |
| Clock jitter (input sampling) | **PASS** ≤100 ns | 100 ns: 90.89 dB @225 Hz, 90.36 @475 Hz; 1 µs stress: 85.38 dB, 20/32. SC charge-transfer jitter not modelled |
| Process/V/T corners | **CONDITIONAL_PASS** (proxy) | §6: all 9 deterministic proxy corners 32/32, worst ss-hot 89.76 dB. **Not** PDK corner SNDR sims |
| Overload / max stable amplitude | **CONDITIONAL_PASS** | 380 mVpk: 96.48 dB 64/64; 400 mVpk (=FS): collapses 74.89 dB, 3/64; ≥440 mV severe. Headroom above 201 mV is 1.89×, cliff at FS |
| Overload recovery | **CONDITIONAL_PASS** | §7: median recovery to <4 mV error (sustained 128 samples) 7.4 ms (600 mVpk sine), ~10.1–10.6 ms (DC ±600 mV), behavioural only |
| Idle tones / zero input | **PASS** (behavioural) | in-band RMS ~4.0 µV, max spur ≤−102.5 dBFS, dither on/off indistinguishable at this noise floor |
| Actual 3-channel digital processing | **CONDITIONAL_PASS** | §8: V/I SNDR ~90.3–90.5 dB, no droop saturation, shared ref noise 50 µV; P err median −0.25%, sd 0.34% uncalibrated over 40 ms |
| R-EN (energy accuracy) | **CONDITIONAL_PASS** (separate) | gain cal mandatory (systematic amp err −0.14…−0.17%, spread sd 0.22%/channel); CP003 budget 0.454% worst vs unconfirmed 0.5% not re-verified here |
| Power | **PASS** (cited, not new) | 3-ch AFE **4.77 mW tt** (1444 µA, `adc/AFE3_RESULTS.md` 5ap); ss 4.73 / ff 5.03 mW. No new power invented |
| Transistor-level SNDR / layout-PEX / silicon | **BLOCKED / NOT_STARTED** | no transistor SNDR FFT, no AFE layout/PEX, no silicon in this campaign |
| Chopping / multibit | **NOT_STARTED** (excluded) | retained 1-bit per instruction; see superseded claims §10 |

**Overall: CONDITIONAL_PASS** for the provisional 201 mV qualification,
conditioned on (a) input-noise model validity (white per-sample
equivalence + flicker corner), (b) gain/offset calibration path for
R-EN/DC, (c) owner freeze of spec amplitude — 85 dB does **not** hold
at low amplitude.

## 2. Method and estimator validation

Modulator equations and baseline distributions replicate `cp002_adc.py`:
cap mismatch (0.11–0.3%), OTA gain 69±3 dB leak, comparator offset
σ0.72 mV, hysteresis, input white noise √(64²+100²)=118.7 µV/sample,
HP-shaped PRBS dither, OTA offset σ1.23 mV (transistor MC 5aw, par=m
corrected). N=65536 @ 819.2 kHz; continuous integer CIC (R=128) +
integer droop; FFT on second half of decimated record. SNR excludes
in-band harmonic bins; THD is in-band harmonics only (at 475 Hz the
2nd harmonic is out of band, THD n/a, SNR=SNDR). Noise floor = in-band
noise RMS referred to input (µVrms in 500 Hz).

Validation: CP003 main config reproduced **exactly** — droop SNDR
median 91.102 dB, min 89.158, 64/64 (metrics code vs CP003 max diff
6e-6 dB). Synthetic 2nd-order-shaped noise (true in-band SNDR
129.81 dB): raw rect-FFT reads 67.02 dB median, continuous CIC+droop
123.73 dB — estimator defect mechanism reconfirmed. Analytic white
floor: in-band noise 4.15 µVrms → predicted 90.70 dB @201 mV,
70.65 dB @20 mV, matching simulation (91.0 / 70.93). The 91 dB floor
is modelled input noise, not quantisation (noise-off @20 mV:
87.94 dB; residual ND floor 0.566 µVrms).

## 3. Monte Carlo at reference condition (201 mV)

256 independent trials per frequency (4 seeds × 64: 20261224–27;
same seed set per frequency, independent within frequency). Full
distributions incl. offset, cap mismatch, gain, comparator offset,
noise, dither, random ICs.

| tone | SNDR med/min/p5 (dB) | pass | SNR med | THD med | amp err med (sd) | DC sd | noise µVrms | spur med |
|---|---|---|---|---|---|---|---|---|
| 50 Hz | 91.01 / 88.17 / 89.50 | 256/256 | 93.79 | −94.4 dBc | −0.144% (0.223) | 1.195 mV | 2.90 | −99.2 dBc |
| 125 Hz | 91.01 / 87.91 / 89.40 | 256/256 | 91.80 | −99.3 | −0.145% (0.223) | 1.195 | 3.65 | −98.5 |
| 225 Hz | 91.00 / 88.08 / 89.53 | 256/256 | 91.23 | −105.7 | −0.151% (0.223) | 1.195 | 3.89 | −98.4 |
| 475 Hz | 90.97 / 88.49 / 89.44 | 256/256 | 90.97 | n/a in-band | −0.170% (0.223) | 1.195 | 4.01 | −98.3 |

ENOB (median) 14.82–14.83 b. Margin over 85 dB: median ~6.0 dB,
worst trial 2.91 dB. DC offset: mean +0.19 mV, sd 1.195 mV,
range −3.10…+3.75 mV (excluded from SNDR, separate spec needed).

**Statistics:** 256/256 pass ⇒ Clopper–Pearson 95% two-sided lower
bound **98.57%**, one-sided 95% lower **98.84%**, Wilson 95% lower
98.52%. Zero failures ≠ guaranteed yield: demonstrating ≥99% yield
(one-sided 95%, zero failures) needs n=299; ≥99.9% needs n=2995.
Per-frequency results share seeds/parameter draws across frequencies,
so the four 256s must not be pooled as 1024 independent trials.

## 4. Amplitude sweep (225 Hz, M=64 paired; 50 Hz spot checks)

| amp mVpk | 5 | 10 | 20 | 50 | 80 | 100 | 102 | 110 | 120 | 150 | 201 | 250 | 320 | 360 | 380 | 400 | 440 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SNDR med dB | 58.95 | 64.94 | 70.93 | 78.93 | 82.93 | 84.92 | 85.09 | 85.85 | 86.49 | 88.35 | 90.99 | 92.86 | 95.01 | 95.97 | 96.48 | 74.89 | 27.14 |
| pass/64 | 0 | 0 | 0 | 0 | 1 | 30 | 33 | 52 | 59 | 64 | 64 | 64 | 64 | 64 | 64 | 3 | 0 |

20 mV @50 Hz: 71.04 dB, 0/64 (SNR 73.59, THD −74.3 dBc — harmonics
are a larger share at low amplitude). 102 mV @50 Hz: 85.14 dB, 37/64.
Median 85 dB crossing ≈**101 mV** by log-linear interpolation —
descriptive only, **not an approved threshold** (pass rate there is
~50%). Behaviour is ≈20 dB/decade (fixed input-noise floor
~4.0 µVrms ND) until the overload cliff between 380 and 400 mVpk.
Amp error median −0.156% across 5–380 mV (gain-like, calibratable);
noise RMS ~3.9 µV independent of amplitude.

### If 85 dB were mandatory at 20 mV — required noise reduction

Measured @20 mV: median 70.93 dB, p5 69.29 dB, ND floor 4.00 µVrms.
Budget for exactly 85 dB: ND ≤ **0.795 µVrms** in 500 Hz.
Simple dB-shift: +14.07 dB (median) / +15.71 dB (p5) ⇒ white noise
×0.198 / ×0.164 (118.7 → 23.5 / 19.5 µV/sample). **Floor-aware**
(measured residual ND 0.566 µVrms with white noise off, SNDR
87.94 dB): white in-band component must fall from 3.96 to
√(0.795²−0.566²)=0.558 µVrms ⇒ scale **×0.141**, total white
**≤16.8 µV/sample** for median 85 dB. Simulation confirms:
×0.125 → 85.68 dB median, 51/64 pass; ×0.0625 (7.4 µV/sample) →
87.14 dB, 63/64. A yield-grade criterion (p5 ≥85 dB) needs roughly
the ×0.0625 class. If kT/C-dominated, ×0.141 voltage ⇒ ~50× sampling
capacitance (area/power re-trade); if OTA-noise-dominated, gm/bias
scaling of similar order. This is a noise-floor redesign, not an
offset/chopping fix. (Cap factor in JSON `derived` uses the simple
shift; floor-aware values above supersede it.)

## 5. Impairment sweeps (225 Hz, 201 mV, M=32 paired, seed 20261224)

Full table: `cp004_tables.csv` / `cp004_results.json`. Headlines
(SNDR median / pass of 32; baseline 91.04 dB, 32/32, ND 4.00 µVrms;
extra uncorrelated in-band ND allowance to the 85 dB budget
7.99 µVrms is 6.92 µVrms):

- **Offset:** zero / ±3.69 mV / σ×3 → 91.24 / 91.19 / 91.09 dB, all
  32/32. DC sd tracks offset (σ×3 → 3.73 mV). Offset is DC-only.
- **White noise:** 60 µV/sample → 96.81 dB; **227 µV (64⊕218) →
  85.58 dB, 21/32**; 400 µV → 80.64 dB, 0/32. Median-85 crossing
  ≈243 µV/sample by interpolation, but pass-rate-grade (median
  ≳86.7 dB) needs ≲200 µV/sample. The 218 µVrms transistor OTA
  noise (integrated 1 Hz–100 MHz, white ~15.5 nV/√Hz @1 MHz) is
  **not** established as 218 µV/sample in the SC loop — resolving
  this equivalence is the top open item.
- **Flicker** (1/f, record-normalised RMS, DC removed): 10 µVrms →
  86.37 dB, 25/32, ND 6.81 µV; 30 µVrms → 78.58 dB, 0/32;
  100 µVrms → 68.25 dB (@50 Hz tone 68.63). Median-85 crossing
  ≈12 µVrms under this definition. No measured flicker corner
  exists; definition is record-length dependent. **BLOCKED.**
- **OTA gain:** 40/50/60/80 dB → 88.59/91.04/91.06/91.13 dB;
  amp err −3.95/−1.32/−0.47/−0.11%. SNDR robust, gain accuracy is
  the constraint (measured 65–69 dB cited).
- **Settling ε:** 60 ppm (measured bound) / 0.1% / 1% / 5% →
  91.21/91.12/91.13/91.04 dB. Incomplete settling is benign in-model
  (coefficient-like). GBW 23.9–31 MHz cited vs 490 ns window.
- **Slew proxy** (increment clip SR×0.49 µs): 2/1/0.75 V/µs →
  91.04 dB; 0.5 → 61.87 dB, amp err −14%; 0.2 → collapse.
  Threshold 0.5–0.75 V/µs; no measured SR — verify transistor-level.
- **Comparator:** offset σ2/5 mV, noise 0.5/2 mVrms, ELD α
  0.1/0.25/0.5, metastable flip p=1e-3/1e-2 (|q|<0.01 FS) — all
  90.99–91.33 dB, 32/32. Quantiser-side impairments are shaped.
- **Caps/coeffs:** mismatch ×3/×10 → 91.22/90.95 dB (amp-err med
  −0.34/−0.80%); systematic coeff ±1% → amp err +0.81/−1.19%.
- **Charge injection / feedthrough:** const 100 µV/1 mV → 91.11/
  91.23 dB (DC-like); signal-dependent 1% → amp err +0.80%;
  1 mV @6.4 kHz feedthrough → 91.25 dB (CIC-rejected). Contrast:
  100 µV in-band pickup @50 Hz → 66.05 dB (interference, not
  feedthrough). Transistor-switch injection still unsimulated.
- **Reference:** noise 50/100/150/200 µV/sample → 90.70/88.39/
  87.01/85.12 dB, pass 32/32/29/18. Gain err ±0.5% → amp err
  −0.69/+0.31%; offset 5 mV → 91.26 dB. Ref-noise budget for
  pass-rate grade ≲100 µV/sample.
- **Jitter:** 10/100 ns → 91.09/90.89 dB (@475 Hz 100 ns: 90.36);
  1 µs stress → 85.38 dB, 20/32.
- **Dither/IC:** dither off 91.33, ×2 90.91; IC zero/large
  91.12/91.21 dB. No startup class selection in actual chain.

## 6. Deterministic PVT proxy corners (M=32 paired)

Proxy parameter bundles (gain/settling/noise/offset/comp/ref-TC/coeff),
**not** PDK corner simulations. All 32/32 pass: tt 91.04;
ss-hot60 °C/3.0 V **89.76** (min 87.37, amp err −0.80%);
ff-cold−10 °C/3.6 V 92.36; ss-cold 91.78; ff-hot 90.90;
T-hot only 90.75; T-cold only 91.54; V3.0 proxy 91.08; V3.6 91.14 dB.
Bandgap TC ±29 ppm/K cited as ±0.10% ref gain over −10…60 °C.

## 7. Idle tones, zero input, overload recovery

Zero input (dither on/off): DC sd 1.243 mV (offset), in-band RMS
3.99/3.96 µV, max spur −102.7/−102.8 dBFS — no idle tone above the
noise floor. DC ±10/+100 mV: recovered DC within ~0.4 mV of nominal
plus offset spread; spur ≤−102.6 dBFS. 5 mV sine: SNDR 59.04 dB
(noise-floor scaling, no tone pathology).

Recovery (M=16; 20 ms overload in 50 Hz 201 mV sine; recovery =
|error|<4 mV sustained 128 decimated samples): 600 mVpk sine median
**7.42 ms** (range 31–140 samples); DC +600 mV **10.08 ms**;
DC −600 mV **10.55 ms**. Droop saturation occurs during overload
(423–585 counts) and clears; windowed amplitude back to ~201 mV
within the first 20 ms window after overload. Behavioural only;
state-clamp/anti-windup behaviour in silicon unverified.

## 8. Actual 3-channel processing and R-EN

32 systems × 3 channels (V 201 mV, I-phase 201 mV, I-neutral 20 mV,
50 Hz, shared reference noise 50 µV/sample, independent offsets/
noise/mismatch), exact CIC+droop per channel, 40 ms window:
SNDR V 90.34, I 90.17–90.51 dB (32/32 each), I-neutral (20 mV)
~70.0–70.2 dB (low-amp floor, as §4), droop saturation 0.
P error (uncalibrated): median −0.25%, sd 0.34%, range
−0.95…+0.34%, essentially PF-independent (1.0/0.8/0.5) — dominated
by per-channel gain spread (amp-err sd 0.22%), so **per-channel gain
calibration is mandatory**; DC offset must be HPF/cal removed
(sd ~1.27 mV/channel). Longer averaging reduces noise terms, not
gain spread. R-EN remains **separate** from R-SNDR: CP003 budget
0.454% worst-case vs unconfirmed 0.5% stands unre-verified here;
nothing in CP004 relaxes it. Power: cited 4.77 mW tt (§1), unchanged.

## 9. Reproducibility

- Command: `cd recovery/cp004_adc && python3 -u cp004_adc.py`
  (deterministic 4-worker fork pool; per-config seeds unchanged,
  results identical to serial). Runtime **405.5 s** wall.
- Seeds: MC 20261224–27 (4×64/freq); sweeps/corners/idle paired
  seed 20261224; 3-channel 20261228; synthetic 7; CP003 validation
  uses CP002 paired draws (seed 20261220).
- Outputs: `cp004_adc.py`, `cp004_results.json`, `cp004_tables.csv`,
  `cp004_per_trial_mc.csv` (1024 MC rows), `cp004_run.log`, this file.
- Limits: behavioural only; coherent tones; DC excluded from SNDR;
  flicker/slew/charge-injection/jitter/PVT terms are labelled
  proxies; no transistor SNDR, DEM, layout/PEX, or silicon evidence;
  full chip_top not simulated (CIC+droop exact references only).

## 10. Superseded conclusions (marked, not deleted)

- "Offset locking / SNDR collapse ~69 dB / ~5% pass" (5av/5aw notes
  in `adc/ADC_SPEC.md`, CP001/CP002): **superseded** — raw-FFT
  estimator leakage (CP003 §2.2, reconfirmed §2 here). History
  preserved in those files; do not cite as circuit behaviour.
- "Multibit 96.9% pass / only fix-class" (CP002): **retired** —
  feedback-signal recording defect (CP003 §1).
- "Standalone chopping is the/only SNDR fix" (5ax): **superseded** —
  chopping not needed for SNDR at 201 mV; DC offset is a separate
  calibration item. CP002 variant rankings under the defective
  estimator: **invalid as measured**, not automatically reversed.
- "~102 mV crossing" as a spec threshold: **not approved** (§4).
- Simple dB-shift noise-reduction estimate for 20 mV: superseded by
  floor-aware derivation (§4).

## 11. Next gates (owner / follow-up)

1. Resolve OTA noise per-sample equivalence + flicker corner
   (transistor SC-loop noise sim) — decides whether 201 mV margin
   is ~6 dB or ~0.6 dB median.
2. Freeze spec amplitude/frequency/pass-rate/DC treatment; decide
   whether 85 dB at ≪100 mV is required (noise redesign, §4).
3. Transistor-switch charge injection, measured slew, PDK-corner
   modulator SNDR, then layout/PEX — before any tapeout claim.
