# Mission 022 — Durable stops, outcome reconciliation, full-format path, baselines HOLD
Verdict: CONDITIONAL_PASS, NOT SYSTEM_READY, production HOLD. Blockers 12 open/0 retired. Capability 3 VERIFIED/9 PARTIAL. Sprint12/MVP/roadmap unchanged. Actual GF180 launches: 0. Four baselines HOLD, 12-launch pending separate.
Baseline smart dcf8a56b652736a2ebeb14818d498ca465eec48d, AEIC 5491993c7b738b5afac5c7d777a8163e743fc4c5 (local sync record; remote not re-queried).
## Failing-first vs 021
Appendix A stop: blocked permission REFUSED_PERMISSION_CONFLICT then stale cleared spent 3 more. Appendix B forged RAW_RECORDED verdict dispatched 3 more. Full 23-col raw rejected by 021 runner. Seed109 target contradiction.
## Fixed 022
Durable same-scope stop persists, stale cleared ordinary/resume 0 calls; outcome recomputed from raw/log/rc before receipt/commit/dispatch, inconsistency blocks 0 calls; child cuts/lock; 23-col exact write order accepted, omissions/extra/reorder/dup/title/swap/stale rejected. Tests integrated 66/66, measurement 15/15, 021 rerun 63/63.
## Measurement/readiness
Single stored-target ±5uV rule, pair mean informational, hot repro |D|>500, circuit |D|<=500, -572.86 repro PASS/circuit FAIL. Isolation PLAN ONLY, live readiness BLOCKED request WITHHELD.
## Circuit/physical
Hot 714.79/572.86 FAIL, cold 481.94/330.96 thin pass, subset 570.40 FAIL. AFE shortfall 8,217um2, foundry DRC TOOL_BLOCKED.
Next smallest decision: owner isolation proof decision, or keep HOLD. No live baseline request.
