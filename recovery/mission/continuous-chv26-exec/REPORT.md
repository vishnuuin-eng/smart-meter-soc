# CHV26 cap26 — startup overshoot root cause CONFIRMED (bandgap feed transient)

Owner-approved CHV26 cap26 only. Spent **24/26** (24 decks, all rc=0,
ngspice-42, tolerances abstol=1e-9 vntol=1e-5 reltol=1e-3 declared),
2 contingency unspent/expire. Host-build/screen14/foundry/Phase B147/
adoption/freeze HOLD. Baseline/thresholds/negatives preserved.
Topology/POR picks were not separately stated in approval; diagnosis used
existing deck topology (T1-equivalent record: single bandgap, chV real-fed,
five ideal 12uA) and P1 overshoot <=50mV reference — flagged, not invented
as production topology.

Configs x typical/ss/ff x 1us/100us ramps: (a) C05 baseline replica,
(b) ideal 12uA feed substitution for chV, (c) bandgap alone with
chV-equivalent load, (d) 100pF nb decap probe.

## Measured nb overshoot (max-final, mV)
| corner/ramp | base | ideal-feed | bg-alone | decap100p |
|---|---|---|---|---|
| typ 1us | 332.2 | 38.3 | 403.3 | 0.0 |
| ss 1us | 406.7 | 47.7 | 395.0 | 0.0 |
| ff 1us | 374.6 | 10.2 | 371.1 | 0.0 |
| typ 100us | 3.4 | 0.0 | 2.0 | 0.0 |
| ss 100us | 0.0 | 0.0 | 0.0 | 0.0 |
| ff 100us | 36.6 | 0.0 | 35.7 | 0.0 |

Baseline reproduces record exactly (332.2/406.7/374.6 @1us) — anchor PASS.

## Root cause
Bandgap startup/servo transient on fast supply ramp, coupled via
ibp/ibn feed into chV bias_gen only. Evidence: ideal-feed removes
88-97% @1us (to <=47.7mV, within five-channel class); bandgap-alone
with equivalent load reproduces 371-403mV without AFE channels;
vref itself overshoots to 2.32-2.73V @1us (final 1.216V), ibp/ibn
nodes overshoot 88-287/219-268mV. Five ideal-fed channels unaffected.
ff 100us residue 36.6mV also removed by ideal feed (0.0) — same feed
mechanism, slower corner term; not a separate static defect in this data.
100pF nb decap suppresses overshoot but delays nb peak to ~87-200us
(unrealistic area, probe only — not a fix proposal at that value).

## Proposed corrective action (separate approval, Phase 2/3 HOLD)
1. POR/bias_valid gating: hold conversions/relay invalid until vref in
   band + nb within +-50mV dwell — cheapest, no analog change.
2. Bandgap startup clamp/soft-start or feed RC filtering sized by
   screen (decap probe proves node sensitivity; value TBD by PPA).
3. Feed all six bias_gens from real mirror (T1) only with startup
   evidence — otherwise overshoot spreads to all channels.
Acceptance unchanged: overshoot <=50mV all six @1us/100us/10ms,
finals in-window, no latch.

## Blockers
Production topology T pick + POR P1 owner-fill (vref band/dwell);
Phase 2 fix screen + Phase 3 verification separate budgets;
foundry/flicker, Phase B147, adoption, freeze unchanged HOLD.
PPA unchanged die 3.3x3.3, logic 1.037, SRAM 3.109mm2, AFE 4.77mW,
FW 14718B, CPA UNKNOWN (+24 evals).
