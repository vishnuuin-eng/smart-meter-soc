# Mission 017 — Qualify recovery controller on real GF180 failure
Verdict: CONDITIONAL_PASS, NOT SYSTEM_READY, production HOLD. Blockers 12 open / 0 retired. Sprint12 active, SMIC180 MVP/roadmap unchanged, reserved gates preserved.
Baseline heads verified: smart a491aa8, AEIC 229eda6 (ancestry via ordered history + sync record; no parent-SHA fields in payload).

## Controller verdict: PASS (corrected)
Before (frozen 016): first four probe cases all VERIFIED_PASS (false passes reproduced with real deps).
After: FAIL-string -> DEFECT_VERIFIER_INVALID; cost2 -> DEFECT_LEDGER_DISCREPANCY spent2; cost-1 -> DEFECT_LEDGER_DISCREPANCY spent1; BLOCKED+POR42 -> ESCALATED_OWNER_GATE; False -> DEFECT_VERIFICATION_FAILED; True -> VERIFIED_PASS.
Tests: failing-first 47 failed vs 016; corrected 51/51 OK. Real ngspice RC path VERIFIED_PASS spent2/2 (known-answer only). Controller was NOT in chopper MC call path; no historic measurement falsely accepted through it. Autonomy016 frozen, suite 36/36.

## Circuit verdict: FAIL retained
Independent SUMMARY_REPLAY (raw .raw absent, no waveform re-extraction): 23 entries 0 errors, D recomputed max delta 0.005uV, verifier ignores producer summary/flags. ff125 n11 mean-437.44 sigma92.45 |mean|+3s714.79 max572.86 FAIL seeds105,109; ff-40 +192.49/96.48/481.93/330.96 thin screen pass; cold101-105 subset 570.40 FAIL; span -629.93+-7.48 corr0.998; feasibility gap196.72uV. Replay tests 7/7, consistency PASS. Sims spent this mission: 0 new GF180 (controller RC decks only). Next discriminating: H1+H2 pre-registered 5 sims (see chopper/REPORT.md), total menu <=12, needs budget authority - old 24 not reused.

## Physical verdict: FAIL/BLOCKED retained
AFE 428.967k um2 OptionC -8.217k FAIL; Magic DRC0/LVS unique/cap-PEX271.336fF separate from foundry DRC TOOL_BLOCKED, full RC NOT rerun, AFE fit undrawn. Stale MC NOT run corrected. Capability 3 VERIFIED/9 PARTIAL (C05/C07/C09 PARTIAL). Integration rerun after controller landed: PASS 10 checks 0 failures; integration tests 6/6.
