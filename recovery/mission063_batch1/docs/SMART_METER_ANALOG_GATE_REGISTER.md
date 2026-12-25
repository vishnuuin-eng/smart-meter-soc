# Analog gate register — reconciled staged copy (Mission063 Batch1, 2026-12-25)

> Original 5ax register (2026-12-19/20) below, unchanged. Superseded
> rows: chopping UNKNOWN -> chopped PGA/OTA evidence Missions 044-062
> (dynamic gain/ripple + tran-noise still FAIL/NOT_QUALIFIED);
> LVS/PEX BLOCKED -> OTA/passives LVS PASS, RC PEX unblocked (062),
> die-level density/compaction open; DRT UNKNOWN -> 259 violations
> iter4 preserved, convergence NOT proven, RTL freeze unsigned;
> SNDR FAIL -> split: 201 mVpk processed ~91 dB, flicker f1 + 20 mV
> FAIL retained. BG slow-ramp/TC/ripple fixed in 061 (peak 1.252 V,
> TC 13.3/22.0/20.9 ppm/K, ripple 73-134 uVpp) with POR blanking
> mandatory. Production HOLD.


---

## Original (unchanged, for reference)

# Smart meter analog gate register (5ax, 2026-12-19/20)
| gate | status | evidence |
|---|---|---|
| OTA systematic offset | PASS | 5m, ~0 mV tt/ss/ff |
| OTA random offset sigma | PASS (measured 1.23mV) | 5aw transistor MC N=400 |
| Comparator offset | PASS (0.72mV) | 5aw probit |
| Integrator coeff/offset | PASS | 5aw sigma 0.23% |
| Modulator DC density tt/ss/ff | PASS | 5o/5v/5aw |
| 3ch AFE DC + power 4.77mW tt | PASS | 5ap |
| SNDR>=85dB/500Hz as-built | FAIL | 5av/5aw/5ax: spec 4.9% trials |
| SNDR measurement method | PASS | 5ax audit, coherent FFT validated |
| Static offset fixes (AZ/trim/pair) for SNDR | FAIL (rejected) | 5ax M=512 |
| Chopping for SNDR | UNKNOWN | behavioural PASS to baseline (~55% spec); transistor ripple/injection unverified |
| Energy accuracy with HPF | PASS | P err sd 0.0003% 5av/5aw |
| R-EN across operating conditions (Option A pt1) | PASS (behavioural) | 5ba: P err max <=0.013% 0.05Ib..Imax, PF/voltage/freq/harmonics, offset MC; creep 700x below starting |
| R-EN standard limits mapping | UNKNOWN | exact IS 16444/IEC 62053-21 class-1 table not yet confirmed (5ba) |
| Temp/sensor drift budget | UNKNOWN | bandgap TC up to +-0.20% energy est.; sensor phase/gain unbudgeted (5ba) |
| DC accuracy (offset 1:1, HPF removes) | PASS | 5ax audit D |
| Silicon mismatch qualification | UNKNOWN | PDK Pelgrom unvalidated by us |
| Analog layout first block DRC/extraction | PASS | 5ax cap array, DRC 0 |
| Analog LVS/PEX/post-layout sim | BLOCKED | no ports/routing yet |
| Full-chip analog layout | BLOCKED | awaiting ADC electrical baseline approval |
| SRAM macro PDN (edge-tab vias) | PASS | 5ay: 146 VDD + 144 VSS vias/macro, iterms on net |
| Core grid to DVDD/DVSS pad tie | PASS | 5az: ring inside core, 48 finger straps, checker PASS |
| DRT convergence | UNKNOWN | 5az full rerun in detailed routing iter0 (40%, 1,933 viol) at 5ba report |
Decision 2026-12-20: Option A conditional -- energy-accuracy
study first (5ba part 1 done), SNDR>=85dB NOT relaxed yet,
Option C (chopping + loop redesign) fallback. Spec-change
request only after study completes (standard limits, sensor/
temp budget, Q/Vrms/Irms). SMIC180/AEIC
Sprint 13 untouched; no AEIC qualification claimed from GF180 results.
PPA: die 3.3x3.3mm, logic ~1.03mm2, SRAM 3.109mm2, AFE keepout
0.33mm2, AFE 4.77mW tt -- unchanged this step.
