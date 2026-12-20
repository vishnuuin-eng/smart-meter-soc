# M1.4 Candidate screening + bounded new-hypothesis experiment

No transistor redesign in M1. PPA figures are **estimates** unless
marked measured; anchors: AFE 4.77 mW tt (3ch, 5ap), AFE keepout
0.33 mm2, die 3.3x3.3 mm, logic ~1.03 mm2.

## New hypothesis tested (only new experiment in M1)
5ax tested *ideal* chopping (pure offset sign-flip) at fs/2 and fs/64:
spec 54.5%/56.8% — recovery only to the bimodal zero-offset baseline.
Untested: intermediate chop rates and, critically, **imperfect**
chopping. Hypothesis: residual DC offset after demodulation (duty
imbalance / demod gain error, modelled as offset*(r + (1-r)*sgn(t)))
re-triggers locking at r*sigma ~ 10 uV, while per-edge charge
injection (spike Qinj/Cs1, Cs1=2 pF, alternating sign, 1 sample)
is comparatively benign because it is zero-mean and HP-shaped.
Same script/model/paired draws as M1_ADC_REPRODUCTION.md, M=64,
sigma=1.23 mV offset draws. Command: `python3 m1_repro.py` (chop
section; total runtime 63.4 s).

| config | lock | spec>=85 | med | DC sd (mV) |
|---|---|---|---|---|
| as-built (no chop) | 81.2% | 4.7% | 68.5 | 1.125 |
| chop fs/8 (102.4 kHz) ideal | 35.9% | 54.7% | 85.6 | 0.015 |
| chop fs/16 (51.2 kHz) ideal | 32.8% | 53.1% | 85.9 | 0.014 |
| chop fs/32 (25.6 kHz) ideal | 29.7% | 57.8% | 85.9 | 0.013 |
| chop fs/16, residual 1% (~12 uV rms) | 75.0% | 6.2% | 68.7 | 0.016 |
| chop fs/16, residual 5% (~62 uV rms) | 82.8% | 6.2% | 68.9 | 0.057 |
| chop fs/16, Qinj 1 fC (0.5 mV spike) | 40.6% | 51.6% | 85.3 | 0.016 |
| chop fs/16, Qinj 4 fC (2 mV spike) | 40.6% | 48.4% | 84.5 | 0.016 |
| chop fs/16, resid 1% + Qinj 1 fC | 79.7% | 6.2% | 69.9 | 0.016 |

**Finding**: hypothesis confirmed in-model. Chop rate fs/8-fs/32 is
not critical (all ~53-58% spec, i.e. baseline), injection up to
4 fC/edge costs only ~5 pts of spec rate, but **1% residual offset
destroys the entire chopping benefit** (53% -> 6% spec). A real
chopper must hold residual DC well under ~10 uV — i.e. duty/demod
accuracy well under 1% of a 1.23 mV sigma offset, across mismatch
and temperature — before it buys anything, and even then only to
the ~55% bimodal baseline. Threshold between r=0 and r=1% not yet
mapped; bounded follow-up (r = 0.03/0.1/0.3%, same script) is a
prerequisite to any transistor-level chop work. Model limits:
signal path not chopped/demodulated explicitly (offset-modulation
equivalent), ripple at chop frequency, switch Ron/settling,
OTA stability with chop switches, and clock feedthrough unmodelled.

## Candidates A-E
| # | candidate | R-SNDR expectation (evidence) | R-EN impact | PPA est. | complexity/risk |
|---|---|---|---|---|---|
| A | Retain baseline; R-EN as gating accuracy, R-SNDR reported (owner spec decision; NOT relaxed in M1) | FAIL stands (4.7-4.9% spec) | best evidence: ADC <=0.013% max, budget 0.387% worst-case vs proposed 0.5% (5ba/5bb) | zero change (measured anchors above) | lowest silicon risk; risk is contractual/datasheet SNDR-THD claim + open R-EN gaps (M1_ENERGY_GAPS.md) |
| B | Chop OTA1 only (fs/16-class) | ideal: ~53-58% spec (baseline, not guarantee); 1% residual: 6% (new, above) | DC sd 1.23 mV -> ~15 uV ideal; energy already HPF-protected, no R-EN gain | est +0.02-0.05 mW, est +0.001-0.005 mm2/ch switches+clock routing (5ax est ~+0.05 mW total) | medium: residual-offset control is the hard part; ripple/injection/stability unverified at transistor level; does NOT close R-SNDR alone |
| C | Chop + loop redesign (3rd order / OSR256 / multibit+DEM) | only path that can plausibly guarantee >=85 dB; unproven, needs new MC | neutral-to-positive if redesign holds gain/phase; re-verify all R-EN | est +~1.5 mW AFE (3rd order, 5ar) or OSR256 bias-up; est +0.02-0.05 mm2/ch; new layout/MC | highest: analog schedule reset, new modulator qualification |
| D | Static offset reduction: auto-zero / factory trim / input pair x4 | FAIL as SNDR fix (5ax M=512: spec 5.5/7.4/5.3%) — rejected for R-SNDR | DC improves (sd 51/58/600 uV); energy already passes, marginal | AZ: caps/switches + noise x1.41; trim: DAC + test time; pair x4: OTA area est x~2, GBW re-verify | low-medium, but spends PPA on a metric that already passes |
| E | Digital mitigation: bigger/reshaped dither, feedforward, tone-aware filtering | FAIL (5av/5as/5ax: dither to 96 mV pk, hysteresis, feedforward c=0.75 all lock ~78%) — rejected | dither already in design; shared-sequence bias avoided by per-channel seeds (5as) | ~zero (dither RTL 0.0057 mm2 total, measured 5as) | low cost, no effect; do not spend further without new mechanism |

Screening conclusion: B alone is **not** a fix (baseline cap +
residual fragility, new evidence); D/E are closed by prior evidence;
the real decision is A (energy-gated, spec decision by owner) vs
C (pay redesign for a guaranteed SNDR number). B only makes sense
as a component of C, gated on the residual-threshold experiment.
