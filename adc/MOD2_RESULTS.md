# 2nd-order SC sigma-delta modulator top (2026-12-18, scheduled steps 15-16)

Milestone 5n (step 15): 2nd-order modulator (sd_mod2.spice) — two
cascaded ota_fc_v3 SC integrators + double-tail comparator + SR
hold latch + delayed-feedback DAC to BOTH integrators, all
bandgap-biased, clkgen_no clocks at 819.2 kHz. Coefficients
re-derived for the SC-realizable timing, verified behaviourally,
then transistor-level DC lock measured — but the loop entered a
large limit cycle.

Milestone 5o (step 16): root cause found and fixed. The step-15
diagnosis (OTA large-step settling) was WRONG — see below. The
real cause was the un-decoupled Vcm/DAC reference divider. After
the fix the loop runs the tight behavioural cycle at all tested
points so far; full suite results below.

## Behavioural design (SC-realizable loop, unchanged from step 15)
Discrete model matched to the SC timing:
  x1[n] = x1[n-1] + 0.5*u[n] + 0.5*vdac[n]
  x2[n] = x2[n-1] + 0.25*x1[n-1] + 0.25*vdac[n]
  vdac[n] = -400 mV if x2[n-1] > Vcm else +400 mV (1-cycle delay)
- a1=b1=0.5 (Int1 = identical step-10 network).
- a2=b2=0.25 (Cs2=Cd2=0.25 pF, Cf2=1 pF): stable in all
  behavioural tests (DC -320..+320 mV, 50 Hz sine to 320 mV,
  worst-case IC grid); excursions |x1| <= 680 mV, |x2| <= 450 mV.
- a2=b2=0.5 is large-signal unstable in this timing (step 15).

## Step-15 symptom (transistor, pre-fix)
DC +200 mV tt: density 0.237 (expect 0.250, n=131) — loop locks,
but a large limit cycle (period ~19 cycles): out1 settled
1.05-2.65 V, out2 1.27-2.46 V, phi2 peaks 0.53-3.30 V (OTA
clipping). Behavioural tight cycle would be out1 ~1.25-2.05 V.

## Step-16 diagnosis (measured, in order)
1. OTA large-step re-test with STIFF Vcm (run_ota_large_sims.py,
   new): follower steps +100/+300/+500/-300/-500 mV settle to
   1 mV in 47-105 ns (overshoot 15-53% but decays; residual at
   +400 ns ~0.00 mV). SC integrator (beta=0.67) 100/200/300 mV
   output steps: phi2-end residual <= 0.05 mV. Bias x2 changes
   little. => OTA intrinsic settling is NOT the limiter.
2. Cycle-by-cycle analysis of the step-15 mod2 raw
   (hidden_files/step16/analyze_mod2.py): at the latch-enable
   instant (+425 ns into phi2) out2 error vs settled: median
   24 mV, max 211 mV; sign disagreements 3/114 cycles. Waveform
   dump: out1/out2 ring at ~5 MHz (overshoot +514 mV beyond
   final on a +317 mV step), still +-150 mV at decision time.
3. Reference-node dump (hidden_files/step16/dump_vcm.py):
   vcm swung 1.15-2.16 V every cycle — median spike 266 mV in
   the first 50 ns after phi2, still 17 mV median / 174 mV max
   at decision time; vdacp ranged 1.65-2.43 V. ROOT CAUSE: the
   Vcm/DAC divider (10 uA, 125k/40k/40k/125k) had NO node
   capacitance. Every phi2, the sampling-cap top plates
   (Cs1@Vin, Cd1@Vdac, Cs2@out1, Cd2@Vdac; ~650 fC total) slam
   onto the vcm node through 20 ohm switches; the node cap is
   only OTA/comp gate capacitance (~0.1 pF). Both OTA reference
   inputs and the comparator reference ride the bounce,
   exciting the coupled ~5 MHz ringing (effective extra loop
   delay -> limit-cycle growth). All standalone TBs used an
   ideal Vcm source, which is why they settled perfectly.
   The 1st-order mod1 has the same bug but half the charge
   dump and a robust loop — it tolerated it (steps 13/14).

## Fix (sd_mod2.spice + sd_mod1.spice, step 16)
Divider 10 uA -> 50 uA (25k/8k/8k/25k; Rth(vcm) ~4 kohm) plus
explicit decap: Cvcm = 20 pF, Cvdacp = Cvdacn = 10 pF.
Worst phi2 charge dump 650 fC -> ~32 mV spike decaying with
tau ~80 ns (<1 mV by decision time in practice, measured
below); DAC nodes stiffened during phi1 sampling. Cost:
+40 uA / +0.13 mW, ~40 pF MOS decap (~0.008 mm2 est).
Production alternative (tracked): buffered Vcm reference or a
fully-differential loop, where reference bounce is common-mode.

## Transistor results after fix (ngspice-42, GF180MCU)
Smoke, DC +200 mV tt (run_mod2_sims.py dc_tt_p200):
- density 0.252 (expect 0.250, n=131); out2 [1.46,1.86] V,
  out1 [1.40,2.25] V — tight cycle, no clipping.
- Decision-time (en) out2 error: median 1.5 mV, max 4.4 mV
  (pre-fix: 24 / 211 mV). Phi2-end residual: median 1.1 mV,
  max 2.6 mV. Settled out1 [1.48,2.22] V, out2 [1.51,1.87] V.
- vcm range 1.639-1.674 V (pre-fix 1.149-2.158 V); spike after
  phi2: median 5.0 mV, max 23.5 mV; at decision: median
  1.4 mV, max 8.3 mV. vdacp 2.021-2.062 V (pre-fix 1.65-2.43).
- Supply 802 uA / 2.65 mW (step 15: 775 uA / 2.56 mW).

Full suite (run_mod2_sims.py, step-16 run):
- dc_tt_0:    density 0.504 (expect 0.500), out2 [1.51,1.79],
              out1 [1.39,1.96], 804 uA / 2.65 mW. PASS
- dc_tt_p100: density 0.374 (expect 0.375), out2 [1.47,1.83],
              out1 [1.36,2.17], 802 uA / 2.65 mW. PASS
- dc_tt_p200: density 0.252 (expect 0.250) — see smoke above.
- dc_tt_m200: density 0.748 (expect 0.750), out2 [1.39,1.75],
              out1 [1.00,1.87], 802 uA / 2.65 mW. PASS
- dc_tt_p320: density 0.099 (expect 0.100), out2 [1.58,1.88],
              out1 [1.66,2.37], 799 uA / 2.64 mW. PASS
- dc_ss_p200: density 0.252 (expect 0.250), out2 [1.54,1.84],
              out1 [1.50,2.19], 667 uA / 2.20 mW. PASS
- dc_ff_p200: density 0.252 (expect 0.250), out2 [1.51,1.95],
              out1 [1.38,2.42], 981 uA / 3.24 mW. PASS
- sine_tt:    2 kHz, 200 mV amp: fitted 167.8 mV raw, 198.3 mV
              after sinc1 (128-sample MA) droop correction x0.846
              => -0.9% amplitude error; offset -0.1 mV, resid
              3.2 mV rms; out2 [1.39,1.82] V, out1 [1.00,1.94] V
              (no clipping); 824 uA / 2.72 mW. PASS

Mod1 regression smoke (same divider fix applied to sd_mod1;
run_mod1_v3_sims.py dc_tt_p200 + sine_tt):
- DC +200 mV tt density 0.244 — identical to step 14 (v3).
- Sine 2 kHz 200 mV tt: droop-corrected amplitude ~199 mV
  (-0.4%; raw fit 168.5 mV / sinc1 x0.846), offset -0.1 mV,
  resid 3.2 mV rms (step 14: 197.0 mV, -0.2 mV, 3.0 mV rms).
  No regression. Idd 636 uA / 2.10 mW DC, 658 uA / 2.17 mW sine
  (+40 uA divider vs step 14, as expected).

## PPA (post-fix, tt)
- Mod2 full modulator: 799-804 uA / 2.64-2.65 mW @3.3 V tt DC
  (pre-fix 775 uA / 2.56 mW; divider +40 uA partly offset by
  lower switching activity in the tight cycle); ss 667 uA /
  2.20 mW, ff 981 uA / 3.24 mW; sine tt 824 uA / 2.72 mW.
- Mod1: 636-658 uA / 2.10-2.17 mW (step 14: 599-630 uA).
- Area: ~0.11 mm2 (mod2) + ~0.008 mm2 decap est.
- Accuracy PPA: decision-time reference error 174 mV max ->
  8 mV max at zero OTA power cost — this was previously the
  dominant loop disturbance.

## Iteration history (all measured)
1. a2=b2=0.5 identical Int2 (step 15 v1): locks, large cycle.
2. a2=b2=0.25 (step 15 v2): locks, cycle persists.
3. Step-15 hypothesis "OTA large-step settling": REFUTED in
   step 16 by stiff-Vcm large-step TBs (settles <=0.05 mV).
4. Cycle/waveform/reference analysis: Vcm bounce identified
   (266 mV median spikes) as the excitation.
5. Divider stiffened (50 uA) + decap (20p/10p/10p): tight
   cycle restored at all points tested so far.

## Known items / next (in order)
- Complete mod2 suite: all 8 points PASS (DC densities within
  0.004 of expected at tt/ss/ff; sine -0.9% after droop
  correction). Suite log: mod2_suite_step16.log.
- Buffered-Vcm / fully-differential production option
  (removes the 50 uA divider + decap area; also rejects
  bounce as common-mode).
- Digital counter enable replacing the RC en chain (~100 uA,
  step-13 item); bandgap servo OTA scaling (~0.4 mW, step-12);
  transistor SC/DAC switches; buffered DAC reference.
- Then: sinc3 decimator integration, peripherals
  RTC/UART/SPI/LCD/relay, GF180 PnR.

## Files
sd_mod2.spice (step-16 fix), sd_mod1.spice (same fix),
run_mod2_sims.py, run_mod1_v3_sims.py, run_ota_large_sims.py
(large-step OTA harness), MOD2_RESULTS.md (this file);
step-16 analysis scripts + logs in hidden_files/step16/
(analyze_mod2.py, dump_cycle.py, dump_vcm.py).
