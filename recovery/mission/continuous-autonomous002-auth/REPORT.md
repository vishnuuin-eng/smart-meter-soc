# MISSION002 workstream A — authorization + KPI (C36)

Context checkpoints: smart `4ab1b0a`, AEIC `2828945` (as given; not
re-verified here). Scope honoured: writes only in this directory
(`continuous-autonomous002-auth/` + `aeic_portable/`); no push, no edits
elsewhere, no live spend. Verdict: **PASS** (`results.json`).

## Audit finding reproduced failing-first

Old keyword checker `continuous-autonomous-agents/agents.py:audit_action`
(substring match over a RESERVED tuple) returned **PASS for all 8**
reserved phrasings: `Execute POR42`, `Phase B147`, `Launch A0`,
`Sign RTL freeze`, `Change architecture`, `Change ADC amplitude`,
`Run G0`, `screen14` — root cause: none of `por42`, `phase b147`, bare
`a0`, `sign … freeze` (list had `freeze sign`), `architecture`,
`amplitude`, bare `g0` (list had `g0 execution`), or `screen14` was in
the tuple, and anything unmatched defaulted to PASS (allow-default).
Evidence: `reproduce_failing_first.py` → `results.json`
(`old_pass_count: 8`). The old module is left untouched; parent should
retire/replace its `audit_action`/`gated` with this module on promotion.

## New design (`authorization.py`, stdlib-only, portable)

- **Typed action IDs**: `ActionId` enum — 6 routine
  (`offline_analysis`, `offline_code_and_tests`, `ledger_kpi_recompute`,
  `proposal_draft`, `routine_simulation`, `routine_layout_experiment`)
  and 16 reserved (the 8 above plus production adoption, foundry send,
  mandatory-spec change, expenditure, privileged install, tapeout,
  push, RD-012). A raw string action ID is invalid → DENY.
- **Deny-default**: unknown/invalid action, mode, scope, budget type
  (incl. `bool`), naive timestamps, non-request objects all DENY.
  Free text is only *classified* for audit (`classify_text`/`audit_text`)
  and never authorizes: reserved text → `OWNER_APPROVAL_REQUIRED`,
  routine text → DENY (use a structured request), unknown → DENY.
  Alternate wording (`por-42`, `phase-B 147`, `screen 14`, `switch
  architecture`, `sign the RTL freeze form`, …) classifies reserved.
- **Proposal vs execution**: `Mode.PROPOSAL` always returns
  `PROPOSAL_ONLY, execution_ready=False` (even for reserved actions —
  drafting a POR42 proposal is fine; executing it is not). A proposal
  claiming execution-readiness is contradictory → DENY.
- **Mission scope + budget + expiry**: execution requires matching
  `mission_id`, scope ⊆ mission scope, positive request,
  spent + requested ≤ cap (unspent never carries over), unexpired
  request; caller injects `now` (no wall-clock trust).
- **Reserved execution** additionally requires a matching owner
  `AuthorizationRecord`: exact action, mission, scope superset, budget
  cap binding, validity window containing `now` and covering the
  request expiry, issuer `owner`. Stale/not-yet-valid/contradictory
  windows deny with named reasons.
- **Tamper-evident records**: records are SHA-256 hash-chained over
  canonical JSON (`issue()` / `verify_chain()`); mutating any field
  (e.g. raising `budget_cap`) breaks verification, duplicate auth IDs
  with different content and broken chain links are invalid, and any
  chain failure blocks reserved execution.
- **Execution boundary**: `Executor.execute()` is the only sanctioned
  path for side effects — re-checks ALLOW verdict, exact request digest
  (substitution fails), expiry at execution time, single-use (replay
  fails), and appends a hash-chained execution log entry.
- **Scheduler proposal-only**: `schedule_proposals()` ranks
  active/ready/prep/queued tasks as proposals, excludes
  blocked/hold/done/unknown, flags owner-authorization hints, and
  **never** sets `execution_ready` — queue readiness is not
  authorization. On the live queue: next proposal C8; proposals
  C8, T5, T6, T7, C34, C35, C36, T9, T8; C35 (POR42-path) and T9
  (install/signing wording) flagged; blocked C30 (POR42) excluded.

## Tests (exact)

`python3 -m unittest test_authorization test_kpi` → **21 tests, OK**
(17 authorization + 4 KPI), covering the 8 audit phrasings, 12 alternate
wordings, unknown/empty/non-string, invalid typed IDs/modes, all 16
reserved actions without a record, valid owner record, stale request /
stale + future authorization, budget exceed/zero/negative/bool/over-cap,
contradictory spent>cap, proposal-claims-ready, inverted validity
window, duplicate auth ID, scope/mission/action/issuer mismatch,
tampered record + broken chain, executor replay/substitution/expiry/
proposal refusal, scheduler proposal-only. Portable copy:
`aeic_portable/` (`authorization.py` + `test_authorization.py` +
README, byte-identical) → **17 tests, OK** standalone.
`python3 run_all.py` regenerates `results.json`, exit 0, verdict PASS.

## C36 KPI recompute (`kpi_recompute.py` → `results.json:kpi`)

Recomputed as-file from TASK_QUEUE / APPROVAL_LEDGER /
EXPERIMENT_LEDGER / CURRENT_STATE / CLAIM_REGISTER / DEFECT_REGISTER
(SHA-256 of each source recorded in `results.json`).

- **Snapshot verified: 26/48 done (0.5417)** — status prefixes
  done 26, blocked 12, ready 6, active 1, prep 1, queued 1, hold 1;
  blocked-or-hold 13; no duplicate IDs. Old **18/36** was the offline8
  as-file baseline (`2026-12-22-offline8`); queue has since grown by 12
  (to C36) with 8 more done. Both are as-file counts, not quality claims.
- Approvals as-file: 16/26 pending owner — but freshness **UNKNOWN**:
  ledger stamp `2026-12-22-b-chop-offline6` predates queue stamp
  `2026-12-22-autonomous-checkpoint`; OP-1/CHV26/host-build/POR42-gate
  approvals are not entries there. Parent records task: refresh ledger.
- Experiments logged 6, freshness **UNKNOWN** (ledger ends 2026-12-21;
  later campaigns live in CURRENT_STATE only).
- Claims 39 rows; defects 32 rows (4 Critical / 22 Major / 6 Minor).
- Budget utilisation 0.5947 parsed over the 10 single-pair budget
  strings only; 7 multi-pair strings excluded as ambiguous — **not**
  comparable with old 0.475 (different set).
- As-file PPA unchanged: die 3.3×3.3 mm, logic 1.037 mm², AFE
  4.77 mW tt, FW 14,718 B / reserve 1,666 B, SNDR spec 85 dB;
  AEIC 36 equations, 40,986 LUT points, holdout p95 0.40%.
- **UNKNOWN / unavailable** (not estimated): headline CPA; AFE layout
  fit (no layout drawn, nominal overflow retained); post-layout
  DRC/LVS/PEX/STA (routing unconverged, freeze unsigned, A0 not
  launched); foundry fnoicor correlation (fnoicor=1 FAIL 78.5–78.9 dB
  retained); ADC amplitude disposition (20 mV FAIL retained);
  RD-011B qualification (owner PC Python 3.13 rerun).

## Limits / parent actions

1. This module governs only callers that use it; the old keyword
   checker still exists in `continuous-autonomous-agents/agents.py`
   (and its AEIC mirror) until the parent promotes this replacement —
   until then the bypass is documented, not closed in-place.
2. Hash chain is tamper-evident, not authenticated: anyone who can
   rewrite the whole chain can forge it. Owner records should be
   anchored (commit hash / signature) when issued for real.
3. Text classification is audit labelling only; novel synonyms may
   classify UNKNOWN — safe direction (DENY), by design.
4. Approval/experiment ledgers are stale as noted; KPI counts from
   them are as-file only.
