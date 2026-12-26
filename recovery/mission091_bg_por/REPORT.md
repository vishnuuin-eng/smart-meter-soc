# Mission091-B — BG startup fix + const recentre + Pandey POR (schematic only)
2026-12-26, GF180 smart meter, production HOLD/frozen, layout gated,
no push, ≤105 °C gates. **POR42 NOT executed** (owner-reserved);
POR here is diagnostic redesign only.
Labels: [M] measured ngspice-42 deck here, [E] arithmetic/model,
[B] behavioral element in deck, [P] proposal, [U] unqualified.
Gate: max|err| ≤1.824 mV AND box ≤25 ppm/K, eval −40/27/85/105 °C.
Failures retired: 2 (ff−40 slow-ramp startup; const-DAC centring
risk reduced ~15×, not eliminated). Raw nb overshoot FAIL retained
and worsened at 1 µs ramp; containment holds. BG block NOT closed.

## Research basis
- Pandey POR, DOI 10.1049/el.2014.4203 (known summary supplied):
  open-loop modified bandgap, supply-proportional current into BG
  arms, opamp as comparator, no startup circuit, hysteresis
  ~30 mV, masking. Adapted here, not copied: supply-proportional
  resistor seed currents into both BG arms + vref arm, masked off
  after start (src/bg091.spice); BG arms themselves (vref vs nt1)
  as comparator inputs with size-ratio intentional offset,
  supply-proportional tail bias, ~25–30 mV hysteresis, dwell
  masking (src/por091.spice).
- Sub-1 V BG, DOI 10.1049/el.2014.4521 (known: low-power compact
  BG for RFID): not adopted — this BG is 3.3 V / ~121 µA tt27;
  only the compactness lesson applies (seed resistors are the
  area cost, §1). No sub-1 V claim.
- Kim & Jang, IEEE Access 2025, DOI 10.1109/ACCESS.2025.3583830
  (uploaded PDF): reference-driver/BGR flicker noise determines
  DSM SNDR; chopping moves offset/flicker to chop frequency;
  they instead enlarged BGR devices to avoid a reference clock.
  Here chopped core is measured bounded (§4): offset σ not proven
  better than unchopped at n=6, ripple up to 3.2 mVpp — Kim's
  caution applies, ripple filtering/SC-notch interaction owed.

## 1. ff−40 slow-ramp startup — root cause + fix [M]
Diagnosis (scripts in decks/diag_base_*, results/diag_base091.json):
baseline bg061_donly ff−40 ramp200 µs: at t=75 µs vdd=1.235 V,
nt2=0.677 V while vref=0.019 V, nt1=0.262 V. Detector Xsdet2
(W20, gate=nt2) pulled st to 0.002 V, seed turned off before the
core latched; degenerate state held to 400 µs: vref=0.113 V,
nt1=0.114 V, nt2=0.609 V, pg=2.78 V, st only 0.49 V. nt2≈Vbe is
not proof of start — that detector was the latch-off mechanism.
tt27 ramp200 starts because nt2 stays low (0.057 V at 75 µs) and
st rises to 1.22 V, seed active. Baseline ff−40: r50 starts,
r200/1000/5000 stuck vref 0.118/0.107/0.102 V [M].
Fix (src/bg091.spice, copy of bg061_donly, startup section only;
same port to bg091_chop.spice):
- Xsdet2 (nt2 detector) removed.
- vref detector Xsdet W20 L1 + 30 kΩ source degeneration
  (ppolyf_u_3k 10u/1u): only a truly risen vref releases startup.
  Rejected iterations preserved: diode-degenerated detector
  (threshold ~1.5 V > vref, seed stayed on, OP vref 1.72 V tt27;
  results/v1_diode_det_rejected/); W8/100 kΩ detector gave
  ss−40 r1 µs vref peak +106 mV, weaker seed (seedrlen 1500u)
  did not fix it (+104 mV), W20/30 kΩ gives +0.13 mV
  (results/startup_variants091.json, startup_v1_weakdetector.json).
- Pandey-style masked supply-proportional seeds: vdd via
  ppolyf_u_3k resistors into nt1 and nt2 (500u/1u = 1.5 MΩ,
  ~1.7 µA/arm at 3.3 V) and weaker into vref (4.5 MΩ, ~0.57 µA),
  PMOS switches gated by stb (inverted st): on while not started,
  masked off in normal operation (st final 0.04–0.08 V [M]).
  Existing pg seed retained. Area [E]: resistors 500+500+1500
  µm² + switches/inverter — order 2.6k µm², layout gated.
- Self-retry property [E]: detector senses vref only, so a
  premature release collapses vref, re-raises st, re-seeds;
  no nt2-held latch-off state exists in this topology.
Result: candidate starts in all 16 tran decks (§3): ff−40
r1/50/200/1000/5000 µs vref final 1.2127 V every ramp [M].
ff−40 OP Vdd sweep 3.0–3.6 V now normal (vref 1.21274 V at
3.55/3.6 V, results/nominal091.json) — 090 OP collapse not
reproduced with new startup; tran at 3.6 V not run [U].

## 2. Const recentre −10 mV [M, scripts/run091_nominal.py]
src/bg091_dac.spice = bg068_dac with standing source W12→W9
(standw 6u→4.5u/finger, standing ~384→~288 nA, mid-code net
~−96 nA). Nominal mid codes (const128/ptat32):
| corner | v27 V | offset27 mV | Δ vs 090 mV | slope27–85 µV/K (090) | Idd27 µA (090) |
|---|---|---|---|---|---|
| tt | 1.214693 | −1.31 | −9.32 | +0.95 (−0.17) | 120.66 (120.87) |
| ss | 1.220418 | +4.42 | −9.39 | +25.09 (+24.21) | 100.35 (100.53) |
| ff | 1.211863 | −4.14 | −9.27 | −13.34 (−14.62) | 150.80 (151.07) |
- Recentring −9.3 mV realised (target −10); slope shift ≤1.3 µV/K
  (<1 PTAT code); Idd −0.2 µA. Const extremes tt27: code0
  1.253219 V, code255 1.179017 V (correction +38.5/−35.7 mV
  about mid, avg LSB 0.291 mV) [M].
- Saturation estimate [E, σ_off=9.5 mV from 089, Gaussian]:
  worst corner ss P(code255 sat) ≈0.050%, ff P(code0) ≈0.015%,
  vs 090 ss ≈0.75–0.9% — ~15× reduction, not zero. Larger-n MC
  + global set still owed for yield proof.
Trim MC bounded (scripts/run091_mc.py, mismatch n=6/corner
seeds101–106, two-temp closed-loop as 090; results/mc091.json):
| set | yield | const codes (mean) | ptat codes | untrim27 mean/σ mV | max-err max mV | box max ppm/K |
|---|---|---|---|---|---|---|
| tt | 6/6 | 109–165 (133.5) | 28–36 | +2.43/5.90 | 0.333 | 1.92 |
| ss | 6/6 | 103–164 (129.8) | 40–49 | +8.30/6.09 | 0.439 | 1.58 |
| ff | 6/6 | 114–167 (137.7) | 21–28 | −0.61/5.62 | 0.325 | 3.16 |
Const codes now centred near 128 (090: 130–205, means ~165);
no saturation, no no-OP in 18 seeds. n=6 cannot prove yield;
090 n=12/corner + global n=20 remains the yield basis, rerun
with recentred DAC owed before freeze.

## 3. Pandey-style POR / bias_valid diagnostic [M/B]
src/por091.spice por091_cmp: PMOS pair gate-only sensing vref
(Xb W16L8) vs nt1 (Xa W2L8), ratio-8 intentional offset, NMOS
mirror load, supply-proportional tail bias (900 kΩ from vdd),
skewed inverter output, resistor-degenerated hysteresis leg
(6 MΩ). No divider load on vref (100 nA would shift vref
~10 mV). nt1/pg/vbc export from BG core still owed — decks tap
xbg.nt1 hierarchically. Rejected v1/v2 preserved
(results/por_sweep_v1_broken.json, startup_v2_por.json): normal
inverter + strong hysteresis leg latched / por always high ss.
DC sweep (scripts/run091_por_sweep.py, nt1 forced to nominal OP,
results/por_sweep091.json):
| case | nt1 V | trip_up V | Δtrip mV | hysteresis mV | normal Δ mV | margin mV | Idd µA |
|---|---|---|---|---|---|---|---|
| tt27 | 0.709 | 1.040 | 331 | 30 | 506 | 175 | 1.33 |
| ss−40 | 0.821 | 1.060 | 239 | 25 | 398 | 159 | 0.83 |
| ff−40 | 0.819 | 1.115 | 296 | 25 | 394 | 98 | 1.60 |
| ss105 | 0.583 | 0.960 | 377 | 30 | 639 | 262 | 1.18 |
| ff105 | 0.577 | 1.035 | 458 | 25 | 633 | 175 | 2.20 |
Hysteresis 25–30 mV ≈ Pandey ~30 mV [M]. Comparator mismatch
MC not run [U] — ff−40 margin 98 mV must absorb pair offset σ.
Tran decks (scripts/run091_startup_por.py, results/
startup_por091.json): candidate = bg091+bg091_dac+ptat32+
por091_cmp + dwell 300 µs [B] + vdd>3.0 [B] + soft-start ibn
gating (090 candidate). 16 candidate + 5 baseline decks.
| deck | vref fin/peak+ mV | nb_raw+ mV | nb_gated+ mV | t_por µs | t_valid µs | verr@valid mV |
|---|---|---|---|---|---|---|
| cand tt27 r1 | 1.2147/+0.13 | 410 | 0.001 | 8.5 | 309 | +0.071 |
| cand tt27 r200 | 1.2147/+0.51 | 1.1 | 0.001 | 101 | 483 | −0.080 |
| cand tt27 r1000 | 1.2147/+0.12 | 0.1 | 0.001 | 501 | 1210 | +0.020 |
| cand tt27 r5000 | 1.2147/+0.06 | 0.0 | 0.050 | 2501 | 4847 | +0.010 |
| cand ss−40 r1 | 1.2188/+0.07 | 367 | 0.000 | 0.6 | 330 | −0.111 |
| cand ss−40 r200 | 1.2188/+0.27 | 1.5 | 0.000 | 121 | 482 | −0.080 |
| cand ss−40 r1000 | 1.2188/+26.7 | 0.3 | 0.000 | 549 | 1211 | +0.016 |
| cand ff−40 r1 | 1.2127/+0.11 | 366 | 0.038 | 16.9 | 318 | −0.033 |
| cand ff−40 r50 | 1.2127/+0.09 | 43 | 0.038 | 31.9 | 346 | +0.021 |
| cand ff−40 r200 | 1.2127/+0.32 | 1.0 | 0.082 | 99.6 | 482 | −0.008 |
| cand ff−40 r1000 | 1.2127/+12.4 | 0.1 | 0.078 | 500.9 | 1211 | +0.003 |
| cand ff−40 r5000 | 1.2127/+0.02 | 3.9 | 0.096 | 2943 | 4846 | +0.005 |
| cand ff105 r200 | 1.2109/+0.58 | 0.7 | 0.040 | 100 | 483 | +0.011 |
| cand ss105 r200 | 1.2225/+0.59 | 1.1 | 0.000 | 105 | 483 | +0.002 |
| base ff−40 r50 | 1.2221/+0.07 | 0.0 | – | – | – | – |
| base ff−40 r200 | 0.1184 FAIL | 280 | – | – | – | – |
| base ff−40 r1000 | 0.1067 FAIL | 159 | – | – | – | – |
| base ff−40 r5000 | 0.1017 FAIL | 56 | – | – | – | – |
- Startup fix holds every corner/ramp incl 5 ms [M].
- Containment holds: gated nb ≤0.096 mV over final, vref err at
  valid ≤0.111 mV [M/B]. **Raw nb FAIL retained and worse at
  r1 µs: +366…+410 mV vs 090 +85…+232 mV, gate ≤50 mV** —
  seed/detector interaction at fast ramp [U root cause];
  gating contains, does not cure. Ungated nb consumers remain
  exposed; do not claim raw pass.
- Mid-ramp vref overshoot at r1000 µs ss−40 +26.7 mV /
  ff−40 +12.4 mV peak (before valid, gated loads protected);
  r5000 peak ≤0.06 mV. Non-monotonic in ramp rate [M/U].
- por asserts mid-ramp (ss−40 r1 t_por 0.6 µs) — raw por is a
  started flag only; vdd>3.0 + 300 µs dwell masking is load-
  bearing and still [B]. Transistor vdd comparator + dwell
  counter/FSM + RTL gating still owed.
- Brownout (dip 3.3→1.8 V, 600–700 µs, tt27/ff−40): BG stays
  alive vref≈1.212 V at 1.8 V, por does NOT detect brownout
  (Δ still normal), valid drops only via vdd>3.0 [B], nb load
  disconnects, revalidates t≈1009 µs (recovery + ~300 µs
  dwell) [M/B]. Brownout comparator is mandatory, not optional.

## 4. Chopped MC bounded [M, scripts/run091_chop_mc.py]
bg091_chop (startup fix ported, r2poly=578u) chopw=5u 100 kHz +
bg091_dac128 + ptat32, tran 200 µs, avg/ripple 150–200 µs,
47 pF load. results/chop091.json.
| set | n | nominal avg/ripple mVpp | offset mean/σ mV | offset range mV | ripple mean/max mVpp |
|---|---|---|---|---|---|
| tt27 mis | 6 | 1.214299 / 0.69 | +4.17/5.66 | −5.96…+11.28 | 1.84/3.20 |
| ss105 mis | 3 | 1.221780 / 0.57 | +4.23/9.16 | −5.82…+12.11 | 1.84/2.97 |
- Chopped offset σ tt27 5.66 mV (n=6) vs unchopped untrim σ
  5.90 mV (n=6, §2): **no offset benefit proven** at this n;
  trim absorbs offset either way. Flicker benefit not measured
  here (no noise sim; fnoicor=0) — Kim lesson stands: reference
  flicker can dominate SNDR, chopping trades it for ripple.
- Ripple mismatch-dependent, mean 1.84, max 3.20 mVpp at vref
  with 47 pF [M] — consistent with 090 seed102 2.98 mVpp.
  Ripple filter / SC-notch / chop-frequency placement vs ADC
  sampling still owed; n=6/3 is NOT chopped qualification.

## Verdict
- **Startup: fixed in-deck.** Root cause was nt2 detector
  latch-off; removed + masked supply-proportional arm seeds +
  strong vref detector. ff−40 starts at ramps 1 µs–5 ms,
  all 16 candidate decks start [M]. MC/PVT of startup (mismatch
  seeds in tran, supply impedance, 3.6 V tran) still owed.
- **Const recentre: −9.3 mV realised**, codes centred
  (means 130–138), trim 18/18 bounded MC max-err ≤0.439 mV,
  saturation risk ~0.05% worst corner [E] vs ~0.9% in 090.
- **POR: transistor comparator diagnostic works** (trip Δ
  239–458 mV, hysteresis 25–30 mV, Idd 0.8–2.2 µA), containment
  gated nb ≤0.096 mV, verr@valid ≤0.111 mV [M/B]; **raw nb
  +366…+410 mV at 1 µs ramp FAIL retained**, brownout detection
  still behavioral, dwell/vdd-sense/FSM/RTL owed, POR42 not
  executed (owner-reserved).
- **Chopped: bounded only**, ripple max 3.20 mVpp, offset/
  flicker benefit unproven.
- Next: (1) raw nb fast-ramp overshoot root-cause (seed masking
  speed vs pg clamp); (2) transistor vdd/brownout comparator +
  dwell FSM; (3) startup tran MC + comparator mismatch MC;
  (4) larger-n + global trim MC with recentred DAC; (5) chopped
  noise (fnoicor) + ripple filter; (6) owner POR42 decision.
Production HOLD, BG not closed, nothing pushed, no layout.
