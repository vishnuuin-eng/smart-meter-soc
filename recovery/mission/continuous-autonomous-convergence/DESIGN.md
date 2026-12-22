# Autonomous convergence/settling — pre-registered design (workstream A)

Date: 2026-12-22. Base: smart `4ca0c92` (parent-stated). Authority: routine
autonomous mission, DIFFERENT deck/measurement family only. UG0-stop on the
old 12-cycle extraction deck family stands; this does not revive it, does
not license Phase B147, adoption, architecture, freeze, POR42, screen14 or
foundry. No spec/limit relaxation (500/500/50 unchanged). No push by author.

## Known failure (archived, 0 new invocations)

F5_hot (ff, 125 C, Vdd 3.6, Vinj -0.5 mV) 12-cycle SC integrator,
period 3286 ns, phi2 2600 ns. TOL2 = reltol 3e-6, abstol 3e-13,
vntol 3e-8, maxstep 0.05n aborts `timestep too small ... pb_fold`
at t=32.86 us (T19/U18, trap) and 23.002 us (UG19, gear) — both exactly
a phi1 rising edge where Vin also steps 1.25->2.05 V in 1 ns
(phi1 edge 2 ns). TOL1 (1e-5/1e-12/1e-7, maxstep 0.1n) and cap8 tight
(same tolerances) complete. Offline re-parse of archived raws:
state is periodic from cycle 1 (out alternates ~1.332/1.532 V,
drift <1 mV over 10 cycles; nb_cascn constant 1.916762 V);
last ultra raw points at the abort timestamp are garbage
(out -7.12 V, n1 -9.31 V) = Newton divergence at the breakpoint,
not a physical trajectory. Which ingredient (coincident Vin+phi1
discontinuity, switch model, pb_fold high-Z bias coupling, OTA core,
or a single tolerance parameter) triggers divergence is unknown.

## Hypotheses

- H1 coincident-discontinuity: Vin 1 ns step + phi1 2 ns edge + switch
  vt/vh transition at the same breakpoint defeats Newton at TOL2.
- H2 pb_fold coupling: drain-gate coupling from mnf1/2 into the
  high-impedance pb_fold bias node (ideal 12 uA source + diode) is
  the stiff/divergent path (trouble node in 3 of 4 aborts).
- H3 OTA/bias core alone diverges at TOL2 under a comparable step
  (no switches/SC network needed).
- H4 single-parameter: one of reltol/vntol/abstol/maxstep in TOL2
  is the trigger (diagnostic attribution only; loosening is NOT
  adopted as an extraction fence by this work).

## Different measurement: state-initialised single-cycle restart (SCR)

Instead of 12 cycles from a startup transient, initialise (.ic, uic)
at the archived periodic state just before the aborting phi1 edge
(out 1.33195083, n1/nb1 1.64967420, ns=nd=1.65, nb_cascn 1.91676225,
OTA internal nodes from cap8 nodes raw cycle 10, bias nodes from OP;
xbg.nx/px approximated, labelled), hold phi2 524 ns preamble so bias
internal nodes settle, then one exact phi1 (534 ns) / phi2 (2600 ns)
cycle with the same Vin step, switches, caps, corner and TOL2.
Extraction mirrors the old definition for this one transition
(cycle 9->10, j=6): out at phi2start+530/1500/2500 ns,
e = (|out_long-out_pre| - 0.2 V) in uV, tail = e_long-e_mid analogue,
D analogue = |e_sample-e_long|. Reference (0 invocations): cap8 tight
im05 raw e at j=6 and default-tolerance nodes raw.
A follower deck (no switches/SC) isolates H3.

## Deck plan (cap 24 ngspice invocations total, ledger pre-incremented)

Stage A (4, all TOL2):
- A1 follower_step10n: unity follower, Cl 5p, inp 1.45->1.85 V ramp 10 ns.
- A2 scr_exact: SCR, Vin step 1 ns coincident with phi1 rise.
- A3 scr_stagger: Vin steps 200 ns BEFORE phi1 (during phi2, S1 off) —
  legitimate input-settling measurement variant, DUT unchanged.
- A4 scr_ramp50: Vin ramped 50 ns centred on phi1 rise, DUT unchanged.

Stage B ablations on scr_exact (only ingredients that discriminate;
skip any made moot by Stage A, record why):
- B1 scr_stiff_pbfold: ideal V source on pb_fold (DIAGNOSTIC, perturbs DUT).
- B2 scr_cpb10p: 10p pb_fold decoupling (DIAGNOSTIC/design probe, no adoption).
- B3 scr_clocksonly: Vin = vcm constant, clocks toggle.
- B4 scr_vinonly: clocks frozen phi2 on, Vin steps.
- B5 scr_vh02: switch vh 0.05->0.2 (DIAGNOSTIC model smoothing).
- B6 scr_clock20n: clock edges 20 ns.
- B7 scr_gmin1e10: gmin stepping diagnostic (.options gmin=1e-10).
- B8 scr_gshunt: gshunt=1e-11 diagnostic.
- B9..B12 tolerance factorial (one parameter back to TOL1 value each):
  maxstep 0.1n / reltol 1e-5 / vntol 1e-7 / abstol 1e-12.
  Attribution only; no fence adoption.
- If A2 PASSES (abort not reproduced in 1 cycle): B-branch instead =
  scr_x4, scr_x8 multi-cycle restarts to test accumulation/path
  dependence, then ablations on the shortest reproducing deck.

Stage C trustworthy-extraction cross-check on the best NON-perturbing
passing variant (stagger preferred, else ramp, else exact):
- C1 default tolerances, C2 TOL1, C3 gear+TOL2 (A-variant already TOL2 trap),
  C4/C5 Vinj 0 / +0.5 mV at TOL2 (single-transition K estimate).
- Pre-set agreement criterion: |e_long - cap8 tight e_j6| <= 10 uV and
  cross-tolerance spread of e_long <= 10 uV, tail analogue <= 50 uV
  (existing limit). Meeting it supports SCR+stagger as a trustworthy
  settling/offset extraction measurement; it does NOT by itself
  re-qualify the old 12-cycle contract or license Phase B.

Reserve: remaining invocations (24 - spent) expire unspent if unused.

## Stop rules

- Hard cap 24; every ngspice invocation counts incl. failures/timeouts
  (300 s/deck); no identical retry; a changed deck is a new invocation.
- Abort/divergence is data (preserved deck+log+raw), not a campaign stop.
- Stop and fix offline (no extra spend) if A1 and A2 both abort before
  their stimulus edge (deck-construction bug signature).
- Stop Stage B once a single ingredient is shown necessary AND
  sufficient (removing it passes, restoring it in another variant
  aborts), or when B list is exhausted.
- No tolerance loosening, gmin/gshunt, stiff bias, decoupling cap or
  switch-model change is adopted into any extraction contract here;
  those are diagnostics. Only stagger/ramp (stimulus timing) may be
  proposed as a measurement-definition change, for parent/owner decision.

## Amendment 2026-12-22 (after Stage A, before Stage B spend)
A1-A4 all rc=0 at TOL2 (exact coincident edge passes in SCR).
SCR e_long -979.1 uV vs cap8 tight j6 -994.9 uV (15.8 uV, outside
10 uV criterion); nb_cascn drifted +1.04 mV in 524 ns preamble
(bias-node tau ~ Rnb*Cgate comparable to preamble; xbg.nx/px IC
approximated). Per pre-registered A2-pass branch: run bx_scr_x4,
bx_scr_x8 (exact edges) with per-transition extraction; later
transitions are self-consistent-state extractions. SAVE_SCR now
also records xbg.nx/px (future decks only).

## Amendment 2 (after x4/x8, spent 6/24)
bx_scr_x4 rc=0; cycle-1 e_long -213.742 uV vs archived tight j7
-213.869 uV (0.13 uV) — one conditioning cycle removes IC
contamination. bx_scr_x8 rc=1 abort at 23.602 us = its 8th phi1
edge, node vdd#branch, timestep 2.76e-23: abort reproduced on SCR
platform. Stage B ablations therefore run on x8 (stagger, stiff
pb_fold, cpb10p, vh02, clock20n, gmin, gshunt, tolerance factorial),
Stage C on x4 stagger extracting cycle-1 transition. A-deck bodies
on disk are original; builder SAVE list gained xbg.nx/px after A.

## Amendment 3 (spent 8/24)
bx8_stagger rc=0 (all 8 cycles, TOL2): coincident Vin step is
necessary for abort. bx8_stiff_pbfold rc=1 same edge (node
xota.nd1): pb_fold stiffness is NOT root cause; trouble node is a
symptom that moves. Next: bx8_ramp50/cpb10p/vh02/clock20n, then
tolerance factorial subset + gmin, then Stage C x4 stagger.

## Amendment 4 (spent 15/24)
bx8_ramp50 rc=0, bx8_cpb10p rc=0 (diagnostic only; stiff pb_fold
still aborted, so cap pass = path perturbation, not root proof),
bx8_vh02 rc=1 @20.316us pb_fold, bx8_clock20n rc=1 @20.316us
pb_fold, bx8_gmin1e10 rc=1 @20.316us pb_fold (gmin does not rescue).
Tolerance factorial: bx8_reltol1e5 rc=0 AND bx8_maxstep01 rc=0
(each single parameter back to TOL1 value passes; attribution
only, no fence adoption). Abort needs coincident Vin+phi1
discontinuity AND (reltol 3e-6 with maxstep 0.05n) jointly in
this platform. Stage C now: x4 stagger cross-tolerance + Vinj pair.
