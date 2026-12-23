# Mission 018 — Worker A: persistent unresolved stops in recovery controller

Status: **CONDITIONAL_PASS** (controller workstream only).
Production HOLD unchanged; reserved gates preserved. No GF180
simulations run. Mission 017 and earlier not modified (frozen
`mission017/controller/recovery_controller.py` sha256
`4d40e397c91bf5312e836faeea0482df730b2e2ca1c4a54bf2d22c77c9cf9df9`
verified before and after).

## Defect

The Mission 017 controller set `quarantine` on a stop but `run()`
never consulted it (only a pending interrupted dispatch blocked
re-entry). After e.g. `DEFECT_LEDGER_DISCREPANCY`,
`ESCALATED_OWNER_GATE` or `ESCALATED_BLOCKED`, a repeated
`run(None)` dispatched the queued strategy B, and
`run(new passing observation)` verified a pass — erasing the stop,
including after checkpoint `resume()`.

## Resume probe (`resume_probe.py`)

Faults on strategy A (reserve 1, queued B, `max_sims=10`), each
exercised same-object and via checkpoint resume, with repeated
`run(None)` / `run(passing)` asserting exact status/reason,
`calls == ["A"]`, zero verifier calls, stable spend/fingerprints/
threshold, never a pass:

| fault | exact status | spent |
|---|---|---|
| cost2 (`cost_sims=2`) | `DEFECT_LEDGER_DISCREPANCY` | 2 |
| requires_owner (`requires_owner_approval=True`) | `ESCALATED_OWNER_GATE` | 1 |
| BLOCKED (`status="BLOCKED"`) | `ESCALATED_BLOCKED` | 1 |

Before (frozen 017, `python3 resume_probe.py --before`, exit 1):
first repeat dispatched B — reason changed to
`experiment 'B' reported cost_sims=2 ...`. The 018 test suite
against the frozen 017 controller: **29 tests, FAILED
(failures=26, errors=20)**, including `VERIFIED_PASS` instead of
`ESCALATED_BLOCKED` / `DEFECT_LEDGER_DISCREPANCY` after resume.
Evidence: `evidence/evidence_failing_first_017.log`.

After (018): all 6 fault scenarios + clean control
(`VERIFIED_PASS`, calls `["A"]`, 1 verifier call) pass.
Evidence: `evidence/evidence_fixed_018.log`.

## Fix (`recovery_controller.py`, copied from 017 then corrected)

- Every quarantine stop — all `DEFECT_*`,
  `ESCALATED_OWNER_GATE`, `ESCALATED_BLOCKED`,
  `ESCALATED_INTERRUPTED_UNKNOWN` — is recorded as a
  `stop_record` (also exposed as `quarantine`/`unresolved_stop`)
  bound to goal metric/direction/threshold, strategy, reserved
  gates, `sims_spent` and executed fingerprints at stop time,
  with a unique `stop_id`. Checkpointed with `resolved_stops`,
  `stop_sequence`, `last_reason` (label `MISSION018 RECOVERY`;
  consistent Mission 017 checkpoints resume with the stop
  derived, not dropped).
- `run()` derives the unresolved stop first — from
  stop_record/quarantine, status, unresolved ledger
  discrepancies/quarantined entries, audit history, or a pending
  interrupted dispatch — before limits, gate checker, observation
  validation or verifier. While stopped: exact original
  status/reason, **zero new launches, zero verifier calls**,
  stable spend/fingerprints/threshold, across repeated
  `run(None)`, `run(passing)`, `resume()` and process restart
  (subprocess-tested). Fresh metric/verifier/budget, cleared gate
  checker, weakened threshold and in-memory status/quarantine
  tampering never auto-clear (stop re-derived/reasserted).
  Repeated stopped calls do not mutate state/audit/checkpoint.
- Resume rejects contradictory states even when rehashed:
  quarantine/stop plus pass, unresolved discrepancy plus
  pass/pending, stop-status mismatch, stop-scope vs
  goal/threshold/spend/fingerprint mismatch, ledger charge
  tampering against the preserved discrepancy record, active stop
  also recorded resolved, `VERIFIED_PASS` without verified
  verifier state, broken audit chain, invalid ledger
  entries/variance. Ledger reconciliation from 017 retained and
  strengthened.
- Resolution only via explicit validated API:
  `approve_owner_gate(record)` (authority `owner`, literal
  `authorized`/`approved`), `reconcile_ledger(record)`
  (acknowledges exact charged total and discrepancy count;
  actual charges/history preserved, entries annotated
  `RECONCILED_DISCREPANCY`, discrepancies annotated reconciled),
  `clear_blocked(record)` (literal `blocked_cleared` + evidence),
  `resolve_defect(record)` (other `DEFECT_*`),
  `resolve_stop(record)` dispatcher, and the pre-existing
  `acknowledge_interrupted(actual_cost_sims=...)` (over-cost
  acknowledgement becomes a persistent ledger stop). Every record
  must match the active `stop_id`, status and exact scope;
  wrong/stale/scope-mismatched/unauthorized records and wrong
  method for the stop type are refused with the stop intact.
  Owner approval consumes the specific reserved context that
  caused the stop; new reserved evidence still blocks (no
  whitelist). Resolutions are recorded in `resolved_stops` +
  audit and checkpointed; dispatch then continues with the next
  distinct strategy, stopped experiment never repeated.
- Non-quarantine outcomes keep 017 resume behaviour
  (`ESCALATED_BUDGET` resume after raising limits still works —
  clean-resume positive control; stall/oscillation/exhausted/
  abstain unchanged). Terminal pass is stable: resumed
  `run(None)` returns the same `VERIFIED_PASS`/reason with zero
  verifier calls and zero dispatch. Interrupted handling kept
  and now also persistent across `run(passing)`.

## Tests

- New suite `test_recovery_controller018.py`: **29/29 OK**
  (probe faults same/resume/process-restart, other quarantine
  stops, never-auto-clear incl. tampering, contradictory
  rehashed checkpoints, legacy-017 derivation, explicit
  resolution success + wrong/stale refusal, interrupted + ack
  over-cost, clean path + clean resume).
- Mission 017 regressions against the 018 module
  (`PYTHONPATH=mission018/controller:mission017/controller`,
  controller import path verified in log): **51/51 OK**.
  Evidence: `evidence/evidence_017_regressions_against_018.log`.

## Files (only under `mission018/controller/`)

- `recovery_controller.py` — sha256 `e3360bde…f68d47`
- `resume_probe.py` — sha256 `e125088c…6bbf5`
- `test_recovery_controller018.py` — sha256 `ff4d0796…290ef4`
- `REPORT.md` — this file
- `evidence/evidence_failing_first_017.log` — sha256 `0cd37eb6…7053fa`
- `evidence/evidence_fixed_018.log` — sha256 `3a207492…b82339ff`
- `evidence/evidence_017_regressions_against_018.log` — sha256
  `0c3f3ad0…f3547a5`

## Honest limits / next step

- Resolution records are validated for shape, scope and literal
  authorization flags only (synthetic fixtures in tests); the
  calling system must authenticate record provenance — there is
  no cryptographic owner signature. Likewise the checkpoint
  snapshot/audit hashes are tamper-evidence plus consistency
  checks: a fully self-consistent forged checkpoint (no secret
  key exists) cannot be distinguished, but contradictory rehashes
  are refused.
- After resolution the caller still supplies the next observation
  where the stopped observation cannot be reused (e.g. blocked
  initial observation, fixed verifier/strategy for defect stops);
  the controller does not invent cleared evidence.
- Not yet promoted into the AEIC repo / capability harness;
  integration remains the parent's step. No push made here.
