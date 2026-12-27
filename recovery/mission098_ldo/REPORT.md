# Mission 098 — LDO brownout / OP latch (transistor add/resize only)

Date: 2026-12-27. Schematic only, GF180MCU 3.3 V, ≤105 °C, layout gated,
production HOLD, **no push**. Base = Mission 097 final candidate
(Cc 3 pF, Cfb 6 pF, Rz 150 kΩ, prem 100, Cgpre 5 pF, Rgpd 3.3 MΩ,
cmpa 1 / cmpb 2 / pullm 8, divider unit L 135.229 µm, external fixture
Rpre 5 Ω / Cpre 100 nF / Cout 150 nF eff / ESR 0.05 Ω / 100 µA bleeder).

Verdict: **CONDITIONAL_PASS / NOT_QUALIFIED**. Brownout backfeed and the
precharge-switch OP latch are retired at schematic level by transistor
add/resize only. Startup inrush regresses (anti-latch pulldown defeats
soft-start), 5 deep-dip decks still time out, and a separate current-limit
DC bistability remains in 2/80 MC OP samples. AFE NOT closed.

## Root causes found (internal-node diagnosis, diag phase)

1. **Brownout comparator never tripped on a 0.7 V dip** (097 base):
   cout2 peaked 1.02 V (il 0.1 mA) / 0.38 V (il 5 mA), gpre never rose,
   backfeed flowed through the still-on precharge switch until Cpre
   discharged: peak −27.97/−23.11 mA, charge −0.063/−0.037 µC.
   gpre also coupled **negative** (−0.58 V) through Cgpre as vsw fell,
   lowering switch Ron further. On a 2.3 V dip it tripped at 20.38 µs
   but peak was already −35.0 mA.
2. **OP latch**: comparator correctly in normal state (cout2 0.009 V,
   gdrv = body) yet gpre held at 1.97–2.23 V by Xpull/Xrev subthreshold
   leakage against Rgpd (~0.6 µA), precharge switch off, vpre collapsed
   to ~0.49 V, vout ≈ −0.56 V. MC OP latch 20/80 in this harness
   (097 recorded 16/80; solver-landing sensitive).
3. Earlier trip alone (cmpb 2→1, pullm 8→32, the variant 097 rejected)
   fixes brownout (−9.94 mA, −0.0014 µC) but worsens MC OP latch to
   41/80 without an anti-latch device.

## Chosen candidate (choice098.json)

Transistor changes only, no R/C/topology change:

- XcB multiplier **2 → 1** (comparator trip threshold moves to
  vpre ≈ vsw; trips 20.30–20.50 µs on 0.7 V dip, during the fall).
- Xpull multiplier **8 → 32** (gpre pull-up strength).
- **Added Xpd**: NMOS W1 µm / L5 µm, drain gpre, gate vsw, source/body
  vss — anti-latch pulldown. On whenever input present, sinks the
  leakage that held gpre up; weak vs Xpull m32 during reverse block.

Rejected after measurement: pd gate=nb / pb_fold / delayed MOS-RC gate
(OP latch 2–3/18, delay did not preserve soft-start), revm 32 / revl
0.28 (no brownout gain, ff105 gpre 0.98 V), tailm 8 (Iq +23 µA, no
trip gain), hysteresis Xhys / reinforcement Xaln (no gain), low-threshold
inverter (ff105 false trip, gpre 3.0 V), loadm 2 (ratio unchanged, no
effect), cmpb 1.25/1.5 (peak −16.9/−21.8 mA), cmpb 0.9 (peak −5.9 mA
but MC partial-trip seed: gpre 1.85 V, Idd 802 µA normal — margin risk).

## Results (final phase, candidate)

- **OP**: 36/36 normal (6 corners × 0/0.05/0.1/0.5/5/10 mA),
  vout 2.489–2.495 V, gpre ≤ 2.4 mV, Iq tt27 579.4 µA (097: 579 µA;
  ff105 zero-load 605 µA, +20 µA inverter crowbar at cout2 0.76 V).
- **MC OP** (tt27, il 0.1 mA, mismatch+global+divider draw, 80 seeds):
  latch **2/80** vs base 20/80, cmpb1/no-pd 41/80. Remaining 2 are a
  different state: gpre ≈ 0, vpre 2.85 V, vout 0.31 V, Idd 23 mA —
  current-limit-loop DC bistability, not the precharge latch
  (precharge-latch signature gpre ≈ 2.2 V is gone in all 80).
  Valid vout mean 2.4928 V, σ 1.60 mV.
- **Brownout** (24 decks, 6 corners × 0.1/5 mA × drop 0.7 V/10 µs +
  2.3 V/50 µs): 19 completed, **5 deep-dip timeouts retained**
  (tt27/ss105/ffm40/ff105 il 0.1 mA + ffm40 il 5 mA, drop 2.3 V;
  deck-alone runtime ~40 s, parallel timeout — not proven
  nonconvergence, not passes).
  - Drop 0.7 V (12/12): peak backfeed **−6.86…−13.20 mA**
    (097 tt27 −27.97/−23.11), charge worst **−0.0052 µC**
    (097 −0.063), vout_min worst 2.370 V (ss105 5 mA),
    recover ≤10 mV worst 115.8 µs (ssm40 0.1 mA slow tail).
  - Drop 2.3 V (7/12): peak **−12.41…−16.07 mA** (097 tt27 il5
    −35.04), charge worst −0.0011 µC, vout_min worst 1.248 V
    (ssm40 5 mA; tt27 il5 1.572 V vs 097 1.011 V), recover ≤74 µs.
- **AC** (8 corners/loads): PSRRmin ≥ **30.7 dB**, closed-loop peaking
  ≤ 0.044 dB. Loop PM extraction returned no crossing in this harness
  (097 PM ≥57° by its method; not re-proven here).
- **Startup/prebias**: prebias backfeed −0.61…−1.53 mA (097 −1.55 worst,
  preserved), settle ≤34.9 µs. **Startup inrush regresses**:
  tt27 peak **58.9 mA (1 µs ramp) / 55.9 mA (10 µs)** vs base 27.0 mA
  in same harness (097: 26.9 mA) because Xpd pulls gpre down during
  ramp, defeating Cgpre/Rgpd soft-start. Settle faster (44–50 µs vs
  68–73 µs). ffm40 1 µs startup deck timed out (retained).
  Weaker/gated/delayed pd variants that preserved inrush
  (pdbias W1/L5: 41.3 mA) failed OP latch — trade not resolved.

## Failures retired / retained

Retired schematic-level: (1) brownout no-trip backfeed on 0.7 V dip
(peak ~2.8×, charge ~44× better tt27); (2) precharge-switch OP latch
(MC 20/80 → 0/80 that signature; 2/80 other bistability remains).
Fully qualified: **0**.

Retained: startup inrush 58.9 mA tt27 (board/supply spec owed — if
inrush limit is hard, next step is a delayed/qualified anti-latch or
soft-start rework, outside transistor-resize-only); 5 deep-dip +
1 startup timeouts; current-limit DC bistability 2/80 MC OP;
recover tail 115.8 µs ssm40; ff105 Iq +20 µA; PM not re-extracted;
short-circuit, noise, load-step not re-run (097 retained); ideal
1.216 V ref/bias fixtures; divider Pelgrom scenario, layout matching,
DRC/LVS/PEX, board ESL, owner LDO spec all still owed.

Next (one-by-one order): BG full trim MC / hysteresis / flicker
keep-drop, then full AFE PVT/MC, then layout. LDO inrush-vs-latch
trade needs owner/board limit before layout freeze.
