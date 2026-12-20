# M1.2 ADC failure reproduction (bounded, 2026-12-20)

Scope: reproduce, do not rerun 5av/5aw/5ba-5bc campaigns. No transistor
redesign, no spec relaxation. R-SNDR (>=85 dB/500 Hz, ADC_SPEC.md) and
R-EN (proposed energy budget, OPTION_A_*) reported separately throughout.

## Sources read
adc/OTA_OFFSET_ROOT_CAUSE.md, ADC_MONTE_CARLO_EVIDENCE.md,
ADC_SNDR_MEASUREMENT_AUDIT.md, SMART_METER_ANALOG_GATE_REGISTER.md,
TRANSISTOR_MC_RESULTS.md, OPTION_A_ENERGY_STUDY.md, OPTION_A_PART2.md,
SNDR_RESULTS.md, DITHER_RESULTS.md, ADC_SPEC.md (+ MONTE_CARLO_RESULTS.md,
fw/CAL_RESULTS.md for 5bc). Model equations/parameters reused verbatim
from adc/run_offset_audit.c (5ax) = adc/run_mc_measured.c (5aw):
a1=b1=0.5, a2=b2=0.25, fs=819.2 kHz, FS=400 mV pk, coherent 225 Hz,
amp 201 mV, N=65536, FFT 2nd half (25 Hz bins, tone bin 9),
SNDR500 = bin9/(bins1..20-bin9), cap mismatch, OTA gain 69+-3 dB leak,
comp sigma 0.72 mV, hysteresis |N(0,10 uV)|, noise hypot(64,100) uV/sample,
HP PRBS dither +-6 mV pk, randomised ICs.

New script: `m1_repro.py` (this directory). Bounded differences:
M=64 trials/config (vs 256-512 previously) and **paired common random
numbers** — identical mismatch/noise/dither/IC draws in every config, so
deltas isolate the single changed variable. Seed 20261220.
Commands (from this directory):
  `python3 m1_repro.py`               -> exit 0, 63.4 s, writes m1_results.json
  `python3 m1_repro.py --assert-spec` -> exit 1 in 61.3 s (failing test case:
     `AssertionError: ADC_SPEC SNDR>=85dB/500Hz: only 4.7% of trials pass`)
Logs: m1_repro.log, m1_assert_spec.log. Python 3.12.3, NumPy 1.26.4.

## Results (M=64/config, amp 201 mV; lock = SNDR500<75 dB)
### Deterministic OTA offset sweep (paired)
| offset | lock | spec>=85 | med | p5 | p95 | DC mean+-sd (mV) |
|---|---|---|---|---|---|---|
| 0 uV | 37.5% | 54.7% | 86.0 | 59.1 | 92.1 | -0.002+-0.015 |
| +10 uV | 100% | 0.0% | 67.0 | 63.5 | 68.3 | +0.009+-0.012 |
| +20 uV | 85.9% | 0.0% | 73.5 | 60.8 | 76.6 | +0.019+-0.012 |
| +100 uV | 26.6% | 9.4% | 79.2 | 58.7 | 85.3 | +0.100+-0.012 |
| +1000 uV | 31.2% | 18.8% | 78.1 | 58.5 | 89.2 | +1.003+-0.011 |
Non-monotonic in magnitude, catastrophic in existence — matches 5ax
(0 mV: 61% spec; +-20 uV: 0%; +-1 mV: ~15%) at 1/4 the trials.
DC transfers ~1:1 (separate from SNDR; HPF removes it for energy).

### PDK-statistical (paired z draws)
| OTA offset sigma | lock | spec>=85 | med | p95 |
|---|---|---|---|---|
| 1.23 mV (5aw measured tt) | 81.2% | 4.7% | 68.5 | 83.1 |
| 0.123 mV (10x smaller pair sigma) | 78.1% | 4.7% | 68.1 | 84.6 |
Consistent with 5aw M=512 (79.3% lock, 4.9% spec, med 68.8).
M=64 binomial SE on 4.7% is ~2.6 pts — this is a reproduction check,
not a yield estimate (see M1_ENERGY_GAPS.md on uncertainty vs yield).

### Ablations — separating the five candidate causes
| test | result | interpretation |
|---|---|---|
| FFT synth sine+white, sigma 0.001/0.01/0.1 | err -1.78/+0.60/-0.38 dB vs analytic | measurement OK (single-realisation chi-square spread over 20 bins ~1 dB; 5ax: +1.08/+1.31/-0.41) |
| FFT off-bin 9.5 pure sine | apparent -1.2 dB | leakage artefact exists but guarded: coherent tone used |
| direct DFT vs FFT, same bits | max diff 4.3e-14 dB | not numerical (FFT) |
| float32 loop state, offset 100 uV | lock 40.6%, spec 6.2%, med 77.3 (vs float64 26.6/9.4/79.2) | not numerical precision; same bimodal failure |
| exact coefficients, offset 0 | lock 34.4%, spec 54.7%, med 85.6 | bimodality is intrinsic to 2nd-order 1-bit loop, not mismatch |
| exact, no noise/dither, offset 0 | lock 34.4%, spec 65.6%, med 119.5, p5 59.5 | good state is quantisation-limited ~120 dB; locked state ~59 dB floor persists with zero randomness |
| noise OFF, offset 100 uV | spec 0.0%, med 79.8 | input noise is not the cause, nor the cure |
| dither OFF, offset 100 uV | spec 7.8%, med 79.3 (on: 9.4/79.2) | HP dither neither causes nor fixes locking at this offset |

## Attribution
- **Analog (root cause)**: static OTA input offset at Int1. Existence
  (>=~10 uV) shifts the loop onto rational pattern limit cycles;
  magnitude is secondary/non-monotonic. Real sigma 1.23 mV (5aw,
  par=m-corrected Pelgrom) is ~100x the collapse threshold.
- **Model**: faithful enough for the verdict — paired ablations show
  the failure survives exact coefficients, no noise, no dither.
  Unmodelled silicon randomisation (charge injection, 1/f noise,
  comparator metastability, substrate coupling) could soften tone
  probability; magnitude UNKNOWN, cannot be claimed either way.
  Transistor loop cannot run 65k cycles in ngspice (5ax audit), so
  no transistor-level SNDR500 exists — behavioural only.
- **Numerical**: excluded (DFT cross-check, float32).
- **FFT/measurement**: excluded (synthetic validation, coherent tone,
  DC bin excluded, harmonics counted, startup half discarded).
- **PDK-statistical**: sigma value is not the issue — 10x smaller
  sigma gives identical spec rate. PDK Pelgrom itself is unvalidated
  against GF180 silicon by us (gate register: UNKNOWN), and agauss
  is parse-time (distributions only, trials not reproducible), but
  no plausible sigma rescues SNDR; only sigma <~3 uV would, which
  no input-pair sizing reaches.

## Verdict
R-SNDR FAIL reproduced independently at small N: as-built spec pass
4.7%, median 68.5 dB. Zero-offset baseline itself is only ~55% spec
(bimodal) — even perfect offset removal does not guarantee >=85 dB.
Energy accuracy is a separate metric (M1_ENERGY_GAPS.md); nothing
here relaxes ADC_SPEC.
