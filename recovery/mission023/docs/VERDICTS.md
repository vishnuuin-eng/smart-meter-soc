# Mission023 verdicts (separate)
- Stop delivery: PASS offline fake/process scope. Acknowledged stop precludes later dispatch incl. ordinary/resume; in-flight dispatch completes once, never refunded/retried. Limits: unreadable stop storage blocks dispatch; failed write never acknowledged; total registry+stop loss / coordinated rollback undetectable; no power-loss claim.
- Measurement contract: PASS synthetic. 12 samples/times, 8 diffs/dx/signs, 4 pairs, D retained+compared; deck-title synthetic case accepted, swapped rejected; real ngspice header unverified.
- Runner/recovery: PASS offline fake (11/11 new tests). 022 rerun separately: integrated 66/66 OK, measurement 15/15 OK.
- Reproduction readiness: BLOCKED, live request WITHHELD (isolation unapproved/unproven, no authorization).
- Circuit: FAIL retained hot 714.79/572.86, cold thin pass 481.94/330.96, subset 570.40 FAIL.
- Physical: FAIL/BLOCKED, AFE shortfall 8,217 um2.
- System: CONDITIONAL_PASS, NOT SYSTEM_READY, 3 VERIFIED/9 PARTIAL, 12 blockers open, production HOLD.
Hashes: runner022 030d2718..., runner023 2c277973..., extractor020 4b7e2f8d... (pin match), ngspice_reader 9c4ab5f5... (pin match).
Before/after: appendix A active REJECTED_LOCKED+3 -> STOP_ACCEPTED/ESCALATED+0; pin REFUSED_DECK_PIN+3 -> ESCALATED+0; control ESCALATED+0 unchanged. Appendix B perturbed OK -> INVALID; deck_title INVALID -> OK PASS/FAIL.
