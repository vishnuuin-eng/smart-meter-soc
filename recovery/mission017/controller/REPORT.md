# Mission 017 — Worker 1/3: corrected recovery controller

Status: **CONDITIONAL_PASS** (controller workstream only). Production
HOLD unchanged; reserved gates (POR42, foundry, keepout, sensor
freeze, Phase B, screen14, freeze/A0, RD012, KLayout install)
preserved and now enforced in code. 12 parent blockers open /
0 retired — this workstream retires none. Autonomy-016 frozen fixture
not modified (manifest hash verified, see below).

## Where the defect lived

`autonomy016/aeic/recovery_controller.py` (deps: `reuse016.py` →
autonomy014 `recovery`/`artifacts`, autonomy015 `recovery_planner`).
Root causes: `_verify` coerced the verdict with `bool(...)`; actual
`cost_sims` was added to `sims_spent` after the fact with no
reservation reconciliation (over-budget and negative costs accepted);
observation `status` was never eligibility-checked and reserved
gates were scanned only on the initial observation, never after an
experiment result.

## Exact probe — before / after

Before (frozen autonomy016, `python3 probe.py --before`):

```
('FAIL', 1) -> ('VERIFIED_PASS', 1)
(True, 2) -> ('VERIFIED_PASS', 2)
(True, -1) -> ('VERIFIED_PASS', -1)
(True, 1, 'BLOCKED', ['POR42 execution approval']) -> ('VERIFIED_PASS', 1)
(False, 1) -> ('DEFECT_VERIFICATION_FAILED', 1)
(True, 1) -> ('VERIFIED_PASS', 1)
```

After (this folder, `python3 probe.py`):

```
('FAIL', 1) -> ('DEFECT_VERIFIER_INVALID', 1)
(True, 2) -> ('DEFECT_LEDGER_DISCREPANCY', 2)
(True, -1) -> ('DEFECT_LEDGER_DISCREPANCY', 1)
(True, 1, 'BLOCKED', ['POR42 execution approval']) -> ('ESCALATED_OWNER_GATE', 1)
(False, 1) -> ('DEFECT_VERIFICATION_FAILED', 1)
(True, 1) -> ('VERIFIED_PASS', 1)
```

First four never VERIFIED_PASS/UNVERIFIED_PASS. Cost 2 is charged
truthfully (spent 2, `budget_exceeded=true`, discrepancy visible),
not capped; cost −1 charges the reserve (spent 1, never a credit).

## Historic-measurement call-path trace (no false claim)

The 016 controller was **not** in the chopper MC path:
`autonomy016/circuit/scripts/run016.py` imports only stdlib +
autonomy015 `run015` (grep: no `RecoveryController`/
`recovery_controller` anywhere in `autonomy016/circuit/` or
`physical/`). Controller callers in 016 were only
`aeic/test_autonomy016.py`, `aeic/capability_harness.py` (C07 checks)
and `aeic/run_evidence.py` demos. Therefore no historic chopper
measurement (core1.25x MC ff125 FAIL / ff−40 screen pass) was
accepted through this controller, and none is claimed falsely
accepted. The defect was a latent false-pass risk in the AEIC
recovery loop, demonstrated by probe, not a corrupted measurement.

## Corrected controller (`recovery_controller.py`, self-contained)

Adapted from 016; 014 classify patterns and 015 menu/reserved
keywords inlined as a superset (adds foundry, keepout, sensor
freeze, owner approval/gate, A0 routing, RD012) so it is promotable
without path-dependent imports. Fail-closed contract:

- **Literal bool verifier only**: dict with `passed` literal
  True/False + non-empty `method`. String/number/NaN/missing/
  non-dict/exception → `DEFECT_VERIFIER_INVALID`, branch stops,
  queued experiment never runs. Missing verifier distinguished
  (`verifier_state="missing"` → at most UNVERIFIED_PASS) vs literal
  rejection (`"rejected"` → DEFECT_VERIFICATION_FAILED) vs invalid.
- **Eligible observation**: pass needs eligible pass status
  (OK/PASS/PASSED/SUCCESS/COMPLETE/COMPLETED), finite non-bool
  metric meeting gate, empty defects/missing, `evidence_complete`
  literal True when present, cleared permissions
  (`permissions_cleared` literal True when present, no
  pending/reserved gates, no owner approval). BLOCKED →
  ESCALATED_BLOCKED; FAIL-status-with-passing-metric or
  passing-metric-with-defects → DEFECT_INCONSISTENT_OBSERVATION;
  ineligible/missing status → DEFECT_INVALID_OBSERVATION; NaN/
  missing/bool/string metric → ABSTAIN_NAN_OR_MISSING. All stop the
  branch; queued 2nd experiment never executes (tested for separate
  BLOCKED, newly reserved with passing metric, and newly reserved
  with failing metric).
- **Owner-gate recheck before dispatch and after observation**:
  reserved-keyword scan of context + strategy (incl. nested params)
  + observation, plus optional dynamic `gate_checker` callable
  (None/False/[] clear; True/str/list reserved; invalid/exception
  fails closed). Call-point-isolated tests reserve only on the
  after-observation check and only on the before-dispatch check.
- **Costs/limits**: nonnegative ints excluding bool, validated at
  construction and re-validated at run (mutated limits refused).
  Strategy cost must be declared, never assumed zero. Budget
  reserved + charged **before** launch, enforced at the boundary
  (reserve > remaining refuses dispatch; exact boundary dispatches).
  Failed launches count and are charged the reserve. Actual cost
  above reserve or invalid type/value → DEFECT_LEDGER_DISCREPANCY
  quarantine, visible `ledger`/`ledger_discrepancies`/`quarantine`
  in report, no further dispatch. Underrun reconciles with recorded
  variance; missing actual cost charged at reserve, labelled
  `reserved_estimate_assumed`.
- **Interruption**: dispatch (fingerprint, reserve, ledger entry)
  recorded + checkpointed before `experiment_fn` is called.
  BaseException → INTERRUPTED_UNKNOWN, checkpoint, re-raise.
  Resume/run → ESCALATED_INTERRUPTED_UNKNOWN, zero new dispatch,
  interrupted experiment never repeated until
  `acknowledge_interrupted(actual_cost_sims=...)` reconciles it
  (then only the next distinct strategy runs). Checkpoint resume
  also reconciles the ledger (spent = Σ charges, launched = ledger
  entries, fingerprints match) — rehashed-but-inconsistent
  checkpoints refused.
- Preserved 016 behaviour: duplicate-fingerprint refusal,
  stall/oscillation escalation, auto menu by failure class,
  criterion never weakened, hash-chained audit.

## Tests (failing-first, then fixed)

- Failing-first: the new suite run against frozen autonomy016
  (`PYTHONPATH=autonomy016/aeic`): **47 tests, FAILED
  (failures=68 subtests, errors=12)** — the before evidence.
- After fix, plus 4 adversarial additions (gate call-point
  isolation, nested reserved param, NaN-extra-field checkpoint,
  NaN result with checkpoint — the middle two failed first, then
  fixed): **51/51 OK** (`python3 -m unittest
  test_recovery_controller`).
- Positive controls: literal-True clean probe VERIFIED_PASS,
  permissions-cleared pass, exact-boundary reserve, zero-cost
  strategy, underrun/missing-cost reconciliation, converging loop,
  resume without repeat. Negative controls: every guard above.
- Regression: frozen autonomy016 suite still **36/36 OK**;
  `aeic/recovery_controller.py` sha256
  `b4ff87a8…b8be` matches autonomy016 `MANIFEST.sha256` (fixture
  untouched).

## Real execution path (`run_real_path.py` → `evidence.json`)

Corrected controller drives real ngspice-42 decks via autonomy014
`ngspice_adapter.run_deck` (loaded by path): RC recovery
vout(1µs) ≥ 0.60 V, analytic `1−exp(−t/RC)` literal-bool verifier,
reserve 1/deck against max_sims=2 exact boundary. Result:
**VERIFIED_PASS**, metric history 0.2833487 → 0.3933168 → 0.631936 V,
2 experiments, sims_spent 2/2, ledger both RECORDED, audit intact.
Initial r=3000 deck run by caller, disclosed outside controller
ledger. This is a known-answer RC loop, not transistor/GF180
evidence and not a chopper qualification.

## Files (only under `mission017/controller/`)

- `recovery_controller.py` — corrected controller (sha256 4d40e397…)
- `test_recovery_controller.py` — 51 tests (9f1155fb…)
- `probe.py` — exact probe, `--before` read-only vs frozen 016
- `run_real_path.py` + `evidence.json` — real ngspice path evidence
- `REPORT.md` — this file

## Honest limits / next step

- Controller executes caller-supplied experiments; VERIFIED_PASS is
  only as independent as the caller's verifier. Reserved-keyword
  scan is substring-based and fail-closed (e.g. any "foundry"/
  "freeze" mention escalates) — deliberate, but callers must phrase
  routine defects accordingly or use `gate_checker` for precision.
- Missing actual cost is charged at reserve by contract; a caller
  that systematically omits cost gets reserve-accurate, not
  actual-accurate, accounting (labelled in ledger).
- Not yet wired into capability harness / chopper MC runner —
  promotion into AEIC repo and replacing the 016 callers is the
  integration step for the parent to schedule; no push made here.
