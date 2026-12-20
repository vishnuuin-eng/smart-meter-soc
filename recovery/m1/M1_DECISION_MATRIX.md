# M1 Decision matrix (recovery M1, 2026-12-20)

Inputs: M1_ADC_REPRODUCTION.md, M1_ENERGY_GAPS.md, M1_CANDIDATES.md.
Constraints honoured: no spec relaxation in M1, no transistor
redesign, 5ba-5bc/5av/5aw not rerun, Option C fallback preserved.
PPA anchors (measured): die 3.3x3.3 mm, logic ~1.03 mm2, SRAM
3.109 mm2, AFE keepout 0.33 mm2, AFE 4.77 mW tt. Other PPA = estimates.

## Facts the decision rests on
1. R-SNDR >=85 dB/500 Hz FAIL as-built, reproduced bounded:
   spec pass 4.7% (M=64, median 68.5 dB); 5aw M=512: 4.9%/68.8 dB.
2. Cause = existence of static OTA offset (>=~10 uV collapses;
   sigma 1.23 mV). Not FFT, not numerics, not sigma magnitude
   (10x smaller sigma: same 4.7%).
3. Zero-offset baseline is bimodal ~55% spec — offset removal
   alone (chop/AZ/trim/pair) cannot guarantee R-SNDR.
4. NEW: imperfect chopping with 1% residual offset (~12 uV)
   loses the entire ideal-chop benefit (53% -> 6% spec);
   Qinj <=4 fC/edge is comparatively benign (48-52% spec).
5. R-EN evidence strong but incomplete: ADC <=0.013% max,
   budget 0.387% worst-case vs proposed (unconfirmed) 0.5%;
   gaps = standard table, sensor/cal, supply, clock, HPF
   fixed-point/settling, 3ch correlation, full-chain temp.
6. Energy and SNDR are decoupled by the mandatory HPF
   (P err sd 0.0003% with offset MC, 5av/5aw).

## Matrix (5 = best)
| criterion | A retain+R-EN gate | B chop only | C chop+loop redesign | D static offset red. | E digital mitigation |
|---|---|---|---|---|---|
| Meets R-SNDR as written | 1 (fail stands) | 2 (~55% ideal, 6% @1% resid) | 4 (only plausible path, unproven) | 1 (rejected, 5ax) | 1 (rejected, 5av/5as) |
| Meets R-EN (proposed) | 4 (gaps closable, no redesign) | 4 (no gain over A) | 3 (re-verify after redesign) | 4 (DC gain, unneeded) | 4 (as A) |
| PPA (est.) | 5 (zero) | 4 (+0.02-0.05 mW est) | 2 (+~1.5 mW est, area up) | 3 (noise/area/test) | 5 (~zero) |
| Schedule | 5 | 3 (residual control + transistor verify) | 1 (analog reset) | 3 | 5 |
| Technical risk | 4 (contractual SNDR risk) | 2 (residual fragility, ripple unverified) | 2 (new qualification) | 4 | 5 (known no-effect) |
| Evidence completeness | 3 (gap list M1.3) | 2 (threshold unmapped) | 1 (not started) | 5 (closed: no) | 5 (closed: no) |

## Recommendation
- **Owner decision required: A vs C.** A if class-1 energy is the
  product requirement and no contractual SNDR/THD claim exists —
  conditional on closing M1_ENERGY_GAPS.md priorities 1-4 and a
  formal spec disposition (not done in M1). C only if >=85 dB/500 Hz
  (or THD/harmonic-accuracy beyond energy) is contractual.
- **Do not approve B standalone.** New residual evidence removes
  its premise; B is admissible only inside C, gated on:
  (i) bounded residual-threshold sweep r=0.03/0.1/0.3% (same
  script, ~1 min), (ii) transistor chop sim incl. duty error,
  injection, ripple, settling, (iii) loop change that lifts the
  ~55% bimodal baseline.
- **D and E closed** for R-SNDR; no further spend.
- Regardless of A/C: close energy gaps #1 standard table,
  #8/#9 sensor+cal persistence, #3/#4 supply/clock, #7 bit-true
  HPF — needed under both, none blocked by the ADC decision.
- Gates unchanged from SMART_METER_ANALOG_GATE_REGISTER.md except:
  chopping gate tightened — behavioural ideal-chop PASS superseded
  by residual-fragility evidence (UNKNOWN -> FAIL at 1% residual,
  threshold UNKNOWN below 1%).

## Artifacts (recovery/m1/)
M1_ADC_REPRODUCTION.md, M1_ENERGY_GAPS.md, M1_CANDIDATES.md,
M1_DECISION_MATRIX.md, m1_repro.py, m1_repro.log,
m1_assert_spec.log (failing test, exit 1), m1_results.json.
Commands: `python3 m1_repro.py` (63.4 s, exit 0);
`python3 m1_repro.py --assert-spec` (61.3 s, exit 1).
No existing design files modified; nothing pushed.
