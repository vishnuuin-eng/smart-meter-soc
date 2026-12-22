# Authorization request CHV26 (separate; not approved)

## Objective
Root-cause diagnosis of chV startup overshoot (ss 406.7 mV at 1 us ramp vs
five-channel max 49.1 mV). Known confound first: only Int1 bias_gen is
real-fed in deck, five ideal 12 uA, no POR/bias_valid model, so 406.7 mV is
testbench-asymmetric and production overshoot is unknown. Diagnosis before
any fix sweep.

## Budget
Phase 0 cap0 audit; Phase 1 cap26 = 24 decks (configs: confirmed-topology
all-real-loads+POR / ideal-feed substitution / bandgap alone full load /
ideal nb clamp probe x typ/ss/ff x 1 us/100 us ramps) + 2 infrastructure
contingency. Phase 2 fix screen 18 + Phase 3 verification 18 HOLD separate.

## Dependencies
Owner topology pick T1 (recommended single bandgap real mirror to all 6) /
T2 / T3 (shared bias_gen, gate saving ~7.86 k um2, layout unbooked) / T4;
POR P1 criteria (overshoot <=50 mV all six at 1 us/100 us/10 ms;
bias_valid all nb within +-50 mV + vref band/dwell owner-fill; first valid
conversion after por_released AND bias_valid, earlier flagged invalid).
Phase 0 must define production-faithful reproduction anchor or STOP cap0.

## Acceptance / stop
Anchor not reproduced = measurement chain first, stop. Both probes remove
<50% overshoot = hypotheses exhausted, report negative, no fishing decks.
Tolerance declared per deck. Fix/adoption HOLD regardless of result.

## Impact
Electrical: diagnosis only. PPA: zero unless T3 later adopted (unbooked).
CPA: 26 verification evaluations; headline UNKNOWN. Startup signoff remains
blocked until this or equivalent evidence.

## Approval wording
"Approve CHV topology T[1/2/3/4] + POR P1 + Phase-0 cap0 + Phase-1 cap26
(24+2), stop rules as stated. Phase 2/3 and fix/adoption HOLD."
