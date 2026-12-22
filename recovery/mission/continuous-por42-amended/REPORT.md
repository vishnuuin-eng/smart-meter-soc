# POR42 plan — AMENDED per owner decision 2026-12-22, NO EXECUTION

**Status: AMEND before approval. 0 decks, 0 builds. Production NOT approved.**
Supersedes limit wording in `continuous-por42-plan/REPORT.md` (preserved,
not deleted). Full amended table: `L1_L12_TABLE.md`. Machine-readable:
`plan.json` (42 runs unchanged: A9+B9+C9+D6+E9, cap 42, contingency 0).
Heads at amendment: smart-meter `efd96e1`, AEIC `56a8ce0`.

## Amendments applied
1. **L1 retained:** raw overshoot ≤50 mV; current 332.2/406.7/374.6 mV
   typ/ss/ff = 6.64×/8.13×/7.49× the limit (6.6–8.1×), FAIL retained.
   Gating does not cure R.
2. **L5 status:** 1.156–1.276 V is a provisional startup check only, not
   a metering accuracy specification; metering accuracy/tempco separate.
3. **L6 dwell:** 20 µs uninterrupted validity; timer resets to zero on
   any bias/reference invalid excursion; no partial credit/accumulation.
4. **L8/L10 timing & premature action:** t0 = ramp start (also report
   from t_ramp_end); limits from t0 (≤1 ms fast ramps, ≤20 ms 10 ms ramp);
   zero conversion triggers/valid samples and zero relay activation
   before bias_valid, checker-timestamped, any event = G FAIL.
5. **Scope:** 42 runs diagnostic only; temperature qualification open;
   PASS ≠ PVT/metering/production qualification.
6. **MCU cap-2 separate:** not bundled with POR42; own approval with
   6A/6B/6C picks + reserve disposition (838 B measured, 828 B left,
   ≥1,639 B reserve target already broken [M]).

## Unchanged
Run matrix, cap 42, 0 contingency, stop rules (anchor L12, valid-while-
out-of-band = G FAIL not tuning, latch stops, timestep abort no retry,
failed invocations count, no threshold edits after first deck), verdicts
R/G separate, PPA [E] comparator+ref 2–8 kµm²/monitor, FSM 1–5 kµm²,
1–20 µW, fit ABSTAIN, CPA headline UNKNOWN (+42 evals max if approved).
Gates HOLD: screen14, foundry, Phase B147, adoption, freeze.
