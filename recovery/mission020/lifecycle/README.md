# Mission020 child A — run lifecycle

Verdict: PASS (offline fake scope). Zero new simulations, counting
fakes only, production HOLD, owner gates preserved. Frozen
mission016–019 untouched (read-only imports in the probe only).

## Files
- `probe020.py` — failing-first reproduction against frozen
  `mission019/runner/gf180_runner019.py:run_offline`. Asserts the OLD
  defective behaviour; exit 0 = all defects reproduced.
  Evidence: `evidence_failing_first.log` (11/11 assertions).
- `run_lifecycle.py` — fixed reusable offline lifecycle
  (`run_lifecycle(...)`, `CountingFakeLauncher`, `make_request`,
  `make_permission`). Self-contained reimplementation of the
  controller+adapter concepts in one checksummed state file per run
  storage directory; does not import mission019.
- `test_lifecycle020.py` — 22 unittest cases (incl. subTests for
  permission/receipt variants). Evidence: `evidence_fixed.log`,
  which also reruns frozen mission019 controller tests (7/7) and
  runner tests (14/14) for no-regression.

Commands (from `recovery/`):
```
PYTHONDONTWRITEBYTECODE=1 python3 mission020/lifecycle/probe020.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover \
    -s mission020/lifecycle -p 'test_lifecycle020.py' -v
```

## Defect -> fix
| 019 defect (probe) | 020 behaviour |
|---|---|
| stop lost when entry lacks resume flag | owner stop persisted before first debit; verdict `ESCALATED_OWNER_GATE` on every entry mode, gate/flag edits and run_id change do not bypass |
| resume with no saved state silently fresh + pass | `REFUSED_NO_SAVED_STATE`, 0 calls, nothing created |
| launch_id mismatch a/b passes; controller ledger has no launch_id | stable `run_id`+`attempt_id`+`deck_id` in request, adapter ledger, controller ledger, receipt, decision; mismatched returned ID `REJECTED_RECEIPT`, debit kept |
| contradictory nested permission passes | strict exact-key permission schema at entry/launcher/receipt/reopen boundaries; nested disposition, unknown fields, scope mismatch, missing authority refuse pre-spend (`REFUSED_PERMISSION`, no state); unresolved owner flags persist a stop |
| `rc=False` passes (`False == 0`) | rc must be `type(rc) is int and rc == 0`; bool/other rejected, debit kept |
| control rerun double-spends (adapter 2, controller 1) | existing run never replaced: duplicate attempt idempotent + revalidated, new attempt without resume `REJECTED_EXISTING_RUN`, new job needs new `run_id` + unused storage |
| cut after adapter RECORDED: resume 0 calls but normal run spends again | receipt persisted RECORDED before controller commit; next entry in EITHER mode reconciles exactly once from durable evidence (`reconciled=True`, `reconcile_count=1`), 0 duplicate calls, no lost debit. Cut after reserve (no receipt) escalates `ESCALATED_INTERRUPTED_UNKNOWN`, never respawns |
| completed reopen `REJECTED_UNCONFIRMED_PASS` | stored result revalidated (decision recomputed from stored receipt), same decision returned, no launch |

Also: two writers cannot both spend the last reservation
(non-blocking flock across reserve->launch->record->commit,
concurrent entry `REJECTED_LOCKED` 0 calls; budget check under lock;
budget change on resume refused); duplicate completed request
idempotent in both modes; same attempt_id with different request
`REJECTED_ATTEMPT_CONFLICT`; tampered state `REFUSED_STATE_CORRUPT`
(checksum, never repaired); launcher exception
`REJECTED_LAUNCHER_ERROR` debit kept; valid metric failure
`FAIL_METRIC` retained. A pass is `OFFLINE_FAKE_CONTROL_PASS` with
`qualified=False, adopted=False, real_sims_spent=0` — a wiring
control, never GF180 qualification.

## Limits
- Fake launcher only; no live/simulator path exists in this module.
  Wiring a real launcher behind this lifecycle is a separate,
  owner-gated step.
- One storage directory per run; multi-attempt runs need
  `resume=True` + budget headroom for each new attempt_id.
- A RESERVED attempt with no recorded receipt needs scoped manual
  reconciliation (by design it never auto-respawns).
