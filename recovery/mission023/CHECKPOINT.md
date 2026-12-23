# Mission 023 — Stop delivery during work, preserve all 12 samples, baselines HOLD
Verdict: CONDITIONAL_PASS, NOT SYSTEM_READY, production HOLD. Blockers 12 open/0 retired. Capability 3 VERIFIED/9 PARTIAL (C05/C07/C09 PARTIAL). Sprint12/MVP/18-sprint roadmap unchanged. Actual GF180 launches: 0. Four baselines HOLD, 12-launch pending separate. No live request.
Baseline: smart 47b22e99bf7692fd41be455ffa3e7bd69c3653c2 (reviewer-matched), AEIC ff8676a (local sync record; remote 404 to reviewer, not re-verified here beyond existing access records).
## Failing-first vs 022 (appendix probes, preserved in integrated/probe023_appendix*_022.py)
A active: concurrent CLI stop REJECTED_LOCKED, 3 extra calls. A pin: stop REFUSED_DECK_PIN, 3 extra. A control: ESCALATED, 0 extra. Receipt keys lacked samples/times/diffs. B perturbed sample0 +1mV: OK PASS/FAIL (survived). B deck-first-line title: INVALID.
## Fixed 023
Durable stop channel registry/stop_request.json + short stop lock serialized with reservation/dispatch decision: CLI/API stop acknowledged (STOP_ACCEPTED) without sequence lock or deck/measurement availability; ack precludes every later dispatch, dispatch through gate completes once. Pending/blocked/owner-gated variants, repeated idempotent, malformed/unrelated change nothing, corrupt stop storage blocks dispatch. Stop before run creation honored at creation, 0 calls.
Measurement: receipt/registry retain 12 sample times+voltages, 8 diffs/residuals/signs, 4 pairs, D, raw_title; independent reference compares every intermediate (frozen tolerances samples/diffs 1e-9 V, times 1e-6 ns, dx/pair/D 1e-4 uV). Deck-first-line (=deck name) accepted as separate synthetic header case, swapped rejected; real ngspice title unverified. Single stored-target rule: targets -572.86/-548.01/+38.09/+86.84 uV inclusive ±5, pair means informational, hot repro |D|>500, circuit |D|<=500, -572.86 repro PASS/circuit FAIL.
Tests: 023 11/11; appendix probes vs 023: active/pin/control ESCALATED 0 extra, perturbed INVALID, deck_title OK PASS/FAIL. 022 rerun separately 66/66 + 15/15 OK.
## Circuit/physical (unchanged)
Hot 714.79/572.86 uV FAIL, cold 481.94/330.96 thin screen pass, subset 570.40 FAIL. AFE shortfall 8,217 um2, physical FAIL/BLOCKED, foundry DRC TOOL_BLOCKED.
## Isolation / next decision
Planning only (docs/ISOLATION_PLAN.md): private per-attempt view, byte-identical read-only decks, fresh outputs, no writable route to originals; placeholder bind in frozen dir unacceptable. Live readiness BLOCKED, request WITHHELD. Smallest owner decision: approve zero-simulation isolation proof, or keep HOLD.
Portable offline command: cd recovery/mission023/integrated && python3 -B -m unittest test_runner023 -v
