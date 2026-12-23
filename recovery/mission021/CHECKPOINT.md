# Mission 021 — Restartable four-deck measurement, stale evidence rejected, baselines HOLD
Verdict: CONDITIONAL_PASS, NOT SYSTEM_READY, production HOLD. Blockers 12 open/0 retired. Capability 3 VERIFIED/9 PARTIAL (C05/C07/C09 PARTIAL). Sprint12/MVP/18-sprint unchanged, owner gates preserved. Actual GF180 launches: 0. Four baselines HOLD; staged 020 request superseded (docs/SUPERSEDES_020_REQUEST.md, historical intact); 12-launch proposal pending separate, no carryover. Baseline smart 3cdd905edd597d01abef4c3702d30c9a5d644fed, AEIC 657dc5b8ad5c17c84b5e4d7cb77d79fa84c1b1b0 verified.
## Failing-first vs 020 (probe021, 6/6)
Second attempt same deck spends again; lost state second debit; stale sentinel overwritten PASS; silent rc0 PASS stale; rc=False PASS; receipt.json directory PASS no receipt.
## Integrated runner/recovery: PASS offline fake
integrated/runner021.py single offline command, 4 decks ordered, independent deck pins, hash-pinned extractor/reader, registry+flock outside attempt dirs, one attempt/deck across restarts, fresh exclusive dirs, counting fake only, stale/swapped/forged/polarity/reorder/model/permission rejects, receipt failure no success, reopen 0 calls, first-failure stop NOT_RUN, cuts reconcile once/uncertain BLOCKED, concurrent lock. Tests 42/42.
## Measurement: PASS synthetic, phase unverified
Frozen hashes extractor 4b7e2f8d... reader 9c4ab5f5...; independent reference no sign constant; stored-target inclusive ±5 basis (pair means separate); hot repro |D|>500, circuit |D|<=500; -572.86 repro PASS circuit FAIL. Tests 21/21; 020 measurement 28/28.
## Regression: PASS
020 rerun 65/65 (22+28+15); prior 140 mapped actual counts, gaps in docs/REGRESSION_MAPPING.md.
## Reproduction readiness: BLOCKED, request WITHHELD
measurement/READINESS.md: no owner authorization; byte-identical decks write raw inside frozen autonomy016 tree, isolation unapproved/unproven; PDK/tool provenance incomplete ls-only. Corrected draft withheld, not sent.
## Circuit: FAIL retained
Hot 714.79/572.86 FAIL; cold 481.94/330.96 thin screen pass; subset 570.40 FAIL; common shift best 598.36 FAIL.
## Physical/system: FAIL/BLOCKED; CONDITIONAL_PASS
AFE shortfall 8,217um2; foundry DRC TOOL_BLOCKED separate Magic/LVS/cap-PEX. Next: owner raw-write isolation + authorization decision only.
