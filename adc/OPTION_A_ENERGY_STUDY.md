# Option A energy-accuracy study, part 1 (5ba, 2026-12-20)

User decision 2026-12-20: energy-accuracy requirements/verification
study first; SNDR >=85 dB/500 Hz NOT removed or relaxed; Option C
(chopping + loop redesign) kept as fallback. This document is the
evidence base for a future spec-change request; it changes no spec.

## Dual reporting (mandatory)

- R-SNDR: SNDR >=85 dB in 500 Hz metrology band -- FAIL as-built.
  Spec met in 4.9% of trials (median 68.8 dB, lock 79%) with
  transistor-measured offset sigmas (5aw); chopping recovers only
  to the zero-offset baseline (~55% spec, still bimodal, 5ax).
  Neither metric below hides this.
- R-EN (proposed, this study): active-energy error after one-point
  factory gain cal + mandatory metrology HPF. Proposed internal
  budget, to be confirmed against the IS 16444 / IEC 62053-21
  class-1 table before any spec change: |P err| <= 0.5% for
  0.05Ib..Imax at PF >= 0.5, <= 1.0% at PF 0.1, starting current
  detected at 0.004Ib, no-load creep residual << starting-current
  power. (Class limits per current/PF point are NOT asserted here;
  confirming the exact table is an open study item.)

## Method

adc/run_option_a_energy.c, log adc/option_a_energy_5ba.log.
Behavioural chain per channel: 2nd-order SC SD modulator
(a1=b1=0.5, a2=b2=0.25, OTA finite-gain leak, kT/C 64 uV rms/sample
at 2 pF, HP PRBS dither +-6 mV pk, OTA input offset MC
sigma 1.23 mV = 5aw transistor-measured tt) -> sinc3 CIC R=128 ->
droop_comp IIR (rtl coefficients) -> metrology HPF
alpha=4095/4096 @6.4 kHz -> P sums. M=48 offset trials per point,
0.5 s discard + 1.0 s measure (HPF pre-initialised to offset
steady state). FS = 400 mV pk. V: 230 V -> 201 mV pk.
I scaling assumption (new, explicit): Imax = 6*Ib mapped to
320 mV pk, so Ib = 53 mV pk -- the 5av evidence point (both
channels 201 mV) is reproduced as a reference row. One-point gain
cal at 230 V / Ib / PF1: flat gain 0.99736 (uncal err -0.264%,
the 5au flat modulator gain), cal factor 1.00265.

## Results (P err % after cal, M=48 offset MC)

| point | mean | sd | p95 abs | max |
|---|---|---|---|---|
| ref 201mV/201mV PF0.8 (5av) | +0.0001 | 0.0001 | 0.0002 | 0.0002 |
| 0.002 Ib PF1 | +0.0044 | 0.1010 | 0.1667 | 0.2320 |
| 0.004 Ib PF1 (starting) | -0.0020 | 0.0443 | 0.0651 | 0.1331 |
| 0.01 Ib PF1 | -0.0011 | 0.0210 | 0.0368 | 0.0490 |
| 0.05 Ib PF1 | -0.0001 | 0.0040 | 0.0071 | 0.0101 |
| 0.1 Ib PF1 | -0.0003 | 0.0022 | 0.0039 | 0.0048 |
| 0.5 / 1 / 2 / 6 Ib PF1 | ~0.0000 | <=0.0003 | <=0.0006 | <=0.0008 |
| Ib PF0.8 lag / 0.5 lag / 0.5 lead | <=0.0002 | <=0.0004 | <=0.0007 | <=0.0010 |
| Ib PF0.1 lag | +0.0005 | 0.0024 | 0.0041 | 0.0057 |
| 0.1Ib PF0.5 / 0.05Ib PF0.8 | <=0.0007 | <=0.0046 | <=0.0074 | <=0.0132 |
| 0.8Un / 1.15Un at Ib | 0.0000 | 0.0002 | 0.0004 | 0.0006 |
| 47.5 / 52.5 Hz Ib PF1 | +0.0023 | 0.0002 | 0.0026 | 0.0027 |
| 47.5 Hz Ib PF0.5 | +0.0057 | 0.0004 | 0.0063 | 0.0064 |
| harmonics Ib PF1 / PF0.8 / 0.1Ib | <=0.0006 | <=0.0016 | <=0.0030 | <=0.0040 |
| creep I=0, V nominal | residual P max 1.87e-7 norm = 0.013 W at 230V/10A Ib scaling, ~700x below 0.004Ib power (9.2 W) | | | |

Harmonic profile is a proposed study profile (V 3rd-13th
3-6%, I 3rd 21% etc.), not a claimed standard profile.
Low-current sd is per 1 s window; accumulated energy over
minutes averages it down as 1/sqrt(T). Even per-second, worst
p95 (0.17% at 0.002Ib, below starting current) is inside the
proposed 0.5% budget; every point >=0.05Ib is <=0.013% max.

## Analytic sensitivities not in the behavioural chain

- Phase mismatch V vs I: dP/P = tan(phi)*dphi. Per 0.01 deg:
  PF0.8 0.013%, PF0.5 0.030%, PF0.1 0.174%. Per 1 us inter-channel
  delay at 50 Hz: PF0.5 0.054%, PF0.1 0.31%. Identical CIC/droop/
  HPF on all channels makes digital phase common-mode; residual
  is sensor (CT/shunt + divider) phase + modulator sampling skew.
  Phase cal (one coefficient) is required for PF0.5 margin if
  sensor phase exceeds ~0.05 deg; budget item, not yet designed.
- Temperature gain drift: bandgap TC within +-29 ppm/K (5w).
  Cal at 25 C, -10..60 C: +-0.10% per channel reference; if V and
  I share the bandgap-derived DAC span, energy drift doubles to
  +-0.20% worst-case -- the largest single R-EN budget item found
  so far, still inside 0.5% but it dominates the ADC contribution
  (~0.01%) by 20x. Corner (ss/ff) offset sigmas 1.29/1.21 mV
  (5aw) do not change conclusions.
- Sensor gain drift, CT ratio/phase error, divider TC, supply
  sensitivity (bandgap line +17 mV/V, 5w): not modelled; study
  part 2 must budget them before a spec-change request.

## Trade-off: Option A vs Option C

- Option A (energy criteria, HPF mandatory): ADC contribution to
  energy error <=0.013% max over 0.05Ib..Imax all PF/voltage/
  frequency/harmonic points tested; creep ~700x below starting
  power. Zero PPA change: die 3.3x3.3 mm, logic ~1.03 mm2,
  SRAM 3.109 mm2, AFE keepout 0.33 mm2, AFE 4.77 mW tt.
  Risk: harmonic/reactive/apparent quantities derived from the
  same samples inherit the idle-tone floor (R-SNDR fail stands);
  any future contractual SNDR/THD claim reopens Option C.
- Option C (chopping + loop redesign): chopping alone reaches
  only ~55% SNDR spec (bimodal, 5ax) and adds ripple/injection
  risk unverified at transistor level; guaranteed >=85 dB needs
  loop redesign (3rd-order/OSR256/multibit) = new modulator,
  new MC/layout, AFE power/area up, schedule reset on analog.
  It buys a datasheet SNDR number the energy results show the
  meter does not need for class-1 energy.

## Open items before spec-change request (study part 2+)

1. Confirm exact IS 16444 / IEC 62053-21 class-1 limits per
   current/PF point + influence quantities (temp, voltage,
   frequency, harmonics, DC in AC, external fields) and map
   R-EN budget to them.
2. Sensor chain budget: CT/shunt + V divider gain/phase/TC;
   phase-cal design decision.
3. Temperature sweep of full chain (bandgap + OTA gain leak at
   ss/ff, -10..60 C) -- behavioural corners, then transistor
   spot checks.
4. Reactive/apparent energy + Vrms/Irms accuracy under R-EN
   (Q uses 32-sample delay; known +0.35% Q err at 49.8 Hz, 5a).
5. Long-window energy accumulation + creep threshold/starting
   current firmware behaviour verification.

PPA unchanged this step. DRT: 5az full rerun reached detailed
routing (step 42) and was running at report time; convergence
still unproven. No spec changed; no full-chip analog layout
started; SMIC180/AEIC untouched.
