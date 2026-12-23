# Mission 019 — GF180 decision trustworthy from input to restart
Verdict: CONDITIONAL_PASS, NOT SYSTEM_READY, production HOLD. Blockers 12 open / 0 retired. Capability 3 VERIFIED / 9 PARTIAL (C05/C07/C09 PARTIAL). Sprint12 active, SMIC180 MVP/18-sprint roadmap unchanged, owner gates preserved. Actual GF180 launches: 0 (offline, counting fakes only; 12-launch proposal pending, no carryover).

Baseline verified via GitHub list_commits 2026-12-23: smart-meter-soc bd4a3e311e56bbcbe6ef28529e41ba9a4e3e814e (parent e8570ff, then a491aa8); ai-analog-engineer-research a9d5f1c4b3ec64c0045164ac5e65b235c2f088d6 (parent c248abe, then 229eda6) — AEIC head exists, no access gap. Frozen 016-018 preserved; work in mission019/ only.

## Failing-first (probe019 vs mission018)
Mutated +250uV hot replay PASS qualified=True same provenance; measurement mV/provenance None/verifier None/verifier False all NOT_QUALIFIED yet controller VERIFIED_PASS; pending+cleared, requires_owner_approval, unknown gate None all launched; crash child os._exit(73) left LAUNCHED pending_interrupted=false, restart relaunched spent=2. Logs: probe/probe019_018_evidence.log, adapter/evidence_failing_first.log, replay/evidence_failing_first.log.

## Controller verdict: PASS (corrected, fixture scope)
019 controller sha256 30c88b6c...da04f7e. NOT_QUALIFIED/measurement_valid=False decisive (DEFECT_INVALID_OBSERVATION / DEFECT_INCONSISTENT_OBSERVATION), fresh passing obs/restart cannot override persistent stops. Tests: controller019 7/7; mission018 suite 29/29 and mission017 legacy 51/51 against 019 module from neutral dir, PYTHONPATH mission019/controller first, imported path+hash asserted in-process (python3 -m unittest, not direct file invocation).

## Adapter verdict: PASS (corrected, fake scope)
Adapter sha256 886f6659...5673. Contradictory permission/owner flags/unknown gate refuse pre-spend 0 calls; only True/"cleared" gate passes, no gate_checker refuses unless explicit test_mode. NOT_QUALIFIED => FAIL obs, defects=reasons, cost_sims=1 charged; measurement_valid separates valid measured failure (signed D, |D| gate, -600 fails) from broken measurement. Independent verifier callable bound by evidence_hash; producer Boolean/module insufficient, none supplied cannot qualify. Pending derived from nonterminal ledger on restart, debit preserved, scoped reconciliation only, atomic state, stable launch_id, duplicate/stale-writer refused. Tests 19/19 (16 adapter + 3 integration; valid request persisted debit, reopen gate-only change to POR42 exact refusal, spend unchanged, 0 extra calls). Probe fixed PASS.

## Runner integration verdict: PASS (offline fake scope)
Actual GF180 runner found autonomy016/circuit/scripts/run016.py (direct ngspice, no gate); no pre-existing runner->controller->adapter->checker path. runner/gf180_runner019.py is that wiring, simulator only CountingFakeLauncher, live refused exit2 0 calls. Gate/identity {D_pair_mean,uV}/permission/summary bypasses refused or charged-not-pass; both corners both metrics <=500uV; pass labelled OFFLINE_FAKE_CONTROL_PASS qualified/adopted False. Tests 14/14. Probe fixed 8 scenarios + frozen PASS assertions.

## Replay integrity verdict: PASS (SUMMARY_REPLAY)
replay019 sha256 67a3472b...e674. 48 inputs (ledger, results, 23 decks, 23 logs) read once, hash+parse same bytes vs pinned frozen_manifest.json (47fe841d...c94cc4); 017 verifier hash checked before import, executed from hashed bytes. In-memory/disk substitution REJECTED even if D/pair_avg/flag agree; missing/extra/duplicate/unit/deck mismatches REJECTED. qualified=False always incl passing synthetic (SYNTHETIC label). Tests 13/13.

## Circuit verdict: FAIL retained (SUMMARY_REPLAY, no raw waveforms)
ff125 |mean|+3sigma 714.79uV, max|D| 572.86uV FAIL (seed105 -572.86, seed109 -548.0125); ff-40 481.94/330.96uV thin screen pass (105 +38.09, 109 +86.835); cold subset101-105 570.40uV FAIL; core1.125x nominal separate; uniform-shift incompatibility 196.73uV. Extractor synthetic tests 7/7 (known answer, clipped/missing/invalid-timebase/swapped-polarity fail-closed; sign pattern derived not raw-verified). RAW_BASELINE_REQUEST staged, not authorized: 4 reproductions seeds105/109 both temps, +-5uV, stop if baseline fails.

## Physical verdict: FAIL/BLOCKED retained
AFE Option C shortfall 8,217um2; Magic DRC/LVS/cap-PEX separate from foundry DRC TOOL_BLOCKED, full RC, drawn AFE fit. PGA demod/chopped-noise preserved. Owner gates keepout/sensor/foundry/POR42/install/routing intact.

## System verdict: CONDITIONAL_PASS, NOT SYSTEM_READY
Coordinator re-ran: replay13/13 extractor7/7 adapter+integration19/19 controller7/7 runner14/14 probe_fixed PASS legacy29/29+51/51. No blocker closes from fixture pass. Next: owner decision on 4 raw baseline reproductions (within pending 12-launch proposal) only; no perturbations if baseline fails.
