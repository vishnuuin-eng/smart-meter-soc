# Mission 020 — Safe restart + four GF180 baseline measurements prepared
Verdict: CONDITIONAL_PASS, NOT SYSTEM_READY, production HOLD. Blockers 12 open / 0 retired. Capability 3 VERIFIED / 9 PARTIAL (C05/C07/C09 PARTIAL). Sprint12 active, SMIC180 MVP/18-sprint roadmap unchanged, owner gates preserved. Actual GF180 launches: 0 (offline fakes/synthetic only; 4 baselines + 12-launch proposal pending, no carryover). Baseline smart bcaa999, AEIC 719b496 (019). Frozen 016-019 untouched.

## Failing-first vs 019 (probe020, 11/11 reproduced)
Stop lost when resume flag omitted (fake PASS); missing-state resume PASS; launch_id a/b mismatch PASS, controller ledger no launch_id; nested contradictory permission PASS; rc=False PASS; rerun double-spend adapter=2 controller=1; child exit after adapter RECORDED -> resume 0 calls but normal run spends again; completed reopen REJECTED_UNCONFIRMED_PASS. Ideal +40uV/step SC trace rejected by 019 extractor polarity (measurement tests).

## Controller recovery / authority verdict: PASS (offline fake scope)
lifecycle/run_lifecycle.py: resume-no-state refuses 0 calls; existing run never replaced (new run_id+unused storage); owner stop persisted pre-debit holds any entry; stable run/attempt/deck IDs through ledgers/request/receipt/decision, mismatched ID rejected debit kept; strict permission schema, rc int0 bool excluded; cut-after-RECORDED reconciles exactly once both modes 0 duplicate calls no lost debit; duplicate idempotent; two writers cannot both spend last reservation; completed reopen revalidates no launch. Tests 22/22; 019 controller 7/7 + runner 14/14 no regression.

## Runner verdict: PASS (offline fake scope)
measurement/fourdeck_fake.py: 4 decks ff125/105,109 ffm40/105,109, exactly 1 fake call/deck, first-failure stop, non-fake simulator refused 0 calls, no subprocess path. Constraint: frozen decks carry absolute PDK paths and absolute raw-write path into frozen autonomy016 tree; decks not rewritten, exact live reproduction blocked pending owner authority + path disposition. Synthetic pass = no live authority/qualification.

## Raw extraction verdict: PASS (synthetic scope), polarity pre-registered
POLARITY.md derived from deck bytes before raw results: dVout=+(Cs/Cf)(Vin-Vcm)=+-0.20V, first retained step (n=4) positive, signs (+,-,+,-,+,-,+,-); 019 pattern exactly inverted. Opposite pattern in future raw = diagnostic BLOCKS qualification, never flip to match D. ngspice ASCII reader identity-selected (i(vdd) before v(out)), strict rejects; extractor signed D, 8 residuals/4 pairs, +40uV known answer, sloped/off-grid vs independent reference. Tests 28/28.

## Baseline readiness: STAGED, conditional
feasibility/BASELINE_REQUEST020.md: 4 frozen decks, 1 attempt each, no retries/perturbations, signed D +-5uV (-572.86,-548.0125,+38.09,+86.835), hot |D|>500, stop first invalidity. Reproduction != acceptance; 4 rows/summary replay cannot qualify. Owner decision required; not authorized here.

## Circuit verdict: FAIL retained
ff125 714.79/572.86uV FAIL both gates; ff-40 481.94/330.96 thin screen pass; cold subset 570.40 FAIL; uniform shift infeasible gap 196.73uV, best +116.43 leaves 598.36; corr 0.9978, span -629.93+-7.48, LOSO gap 145.94-226.18 never feasible. Levers ranked: temp-tracking per-die trim (separation), moderate core WL + counter-shift (spread), falsifiable predictions in feasibility/. Tests 15/15. TEST_MAPPING.md maps 140 tests (019:60+018:29+017:51) + probes.

## Physical / system verdicts: FAIL/BLOCKED; CONDITIONAL_PASS
AFE shortfall 8,217um2; Magic DRC/LVS/cap-PEX separate from foundry DRC TOOL_BLOCKED/full RC/AFE fit. Coordinator reran lifecycle22 measurement28 feasibility15 + probe020 11/11. Next: owner decision on 4 raw baselines only.
