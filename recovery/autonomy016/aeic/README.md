# AUTONOMY-016 AEIC system workstream

Recovery controller + capability verification harness. Baseline
autonomy015 (agents12, blocker_engine, learning, qualification,
tests 35/35) and autonomy014/013. 12 parent blockers open /
0 retired; production NOT approved; reserved gates untouched.
No push, no ZIP (per task). Prior code is reused by import
(`reuse016.py`, attribution in its docstring), not copied.

## Modules

- `recovery_controller.py` (strengthens C07) — executes the loop
  015 only planned: observe → diagnose (014 `recovery.classify`) →
  hypothesize (named strategy + predicted effect + falsification) →
  experiment (caller-supplied `experiment_fn`) → verify, per cycle,
  hash-chained audit. Discipline:
  - **no repeat identical**: experiments fingerprinted
    (strategy + params, canonical hash); duplicates REFUSED, never
    executed;
  - **stall detection**: last `stall_window` experiments improving
    distance-to-threshold by < `stall_epsilon` escalates
    (`ESCALATED_STALL`) instead of burning budget;
  - **oscillation detection**: ≥3 alternating-sign metric deltas or
    a revisited value escalates (`ESCALATED_OSCILLATION`);
  - **NaN/missing metric** → `ABSTAIN_NAN_OR_MISSING`, zero further
    experiments, never a pass;
  - **verification**: passing metric is `VERIFIED_PASS` only if a
    caller verifier (independent recompute/cross-check) also passes;
    without one it is explicitly `UNVERIFIED_PASS`; a verifier
    rejecting a passing metric is `DEFECT_VERIFICATION_FAILED`,
    never success;
  - **reserved gates** (015 `is_reserved`) → `ESCALATED_OWNER_GATE`
    with zero experiments; bounds `max_experiments`/`max_sims`
    escalate with history, criterion never weakened;
  - **checkpoint/resume**: atomic snapshot-hash-verified state
    (014 `artifacts.content_hash` reused); tampered checkpoint
    refused; resume never repeats an executed experiment
    (verifier callable is re-supplied, not checkpointed).
  - No strategies supplied → distinct menu from 015
    `recovery_planner.STRATEGY_MENU` for the diagnosed class.
- `capability_harness.py` — actually executes each of the 12
  capabilities on real inputs (013 agents, 014 ngspice
  adapter/orchestrator, 015 engines; positive + negative + NaN/
  abstention control each), then classifies honestly:
  `VERIFIED` = all executed checks pass **and** checks cover the
  full claimed scope; `PARTIAL` = checks pass but scope narrower
  than the name (screen/single-corner/synthetic/generic-deck), or a
  check failed; `BLOCKED` = required resource missing (named).
  `validate_results()` machine-checks for inflated classification,
  false `SYSTEM_READY`, blocker closed without evidence, count
  mismatch, and non-finite numbers. `audit_readiness_claim()`
  audits a SYSTEM_READY/NOT_READY claim against executed results.
- `run_evidence.py` — harness + controller demos →
  `evidence/results.json` (JSON written with `allow_nan=False`).

## Evidence (this run, `evidence/results.json`)

- Tests: `python3 -m unittest test_autonomy016` → **36/36 OK**
  (pytest not installed on this machine; unittest is the route).
  Regressions: autonomy013 **56/56**, autonomy014 **39/39**,
  autonomy015 **35/35**, all OK.
- Harness: **47/47 executed checks pass** across C01–C12.
  Classification **3 VERIFIED / 9 PARTIAL / 0 BLOCKED** — same
  counts as 015, deliberately: executing checks does not remove
  scope limits, so nothing was upgraded. VERIFIED only at bounded
  scope: C01 (T0 analytic), C08 (T0 budgets), C11 (Level-1 DAG
  plan + interrupt/resume with artifact ids identical to an
  uninterrupted run). Real inputs include the GF180 gm/ID LUT
  (40,986 rows, gm/ID 5.573 at the queried point, no extrapolation)
  and real ngspice-42 RC known-answer (rel err ≤ 0.03%).
- `system_ready=false`, blockers 12 open / 0 retired,
  `validate_defects=[]`.
- Negative controls, all caught: false `SYSTEM_READY` claim
  (DEFECT, 9 capabilities not VERIFIED + 12 blockers open);
  closed blocker without evidence (empty-evidence closure REFUSED
  for all 12; fabricated closed register flagged); NaN metric
  (ABSTAIN, 0 experiments); NaN evidence value (closure REFUSED);
  NaN injected into results (flagged non-finite). Missing-ngspice
  path tested: C05 → BLOCKED (named), other capabilities still run.
- Controller demos: converging loop `VERIFIED_PASS` (2 experiments);
  **real ngspice RC recovery** `VERIFIED_PASS` — vout(1 µs)
  0.283 → 0.393 → 0.632 V vs ≥0.60 V gate, 2 decks, analytic
  `1−exp(−t/RC)` verifier; stall → `ESCALATED_STALL`; oscillation
  → `ESCALATED_OSCILLATION`; checkpoint/resume call order
  `[a, b, c]` with no repeat, audit chain intact; reserved-gate and
  NaN guards execute zero experiments; identical retry refused
  (executed `[same, other]`, 1 refused cycle).
- Retained FAILs inside checks: AFE packing screen FAIL (overflow
  in 1650×200 µm keepout, 30.1% unproven geometry), topology
  over-stack/ideal exclusions, inflated-SNDR DEFECT, area/FW-reserve
  budget FAIL — all asserted as FAIL/DEFECT, not hidden.

## Honest limits

- No new transistor/layout evidence; product FAILs and all 12
  blockers stand. Classification did not move: screens are still
  screens (C02/C04/C06), LUT is single-corner (C03), ngspice
  adapter is generic-deck only with GF180 PDK decks BLOCKED by
  `.include` refusal (C05), qualification is not clean-checkout
  independent (C09), learning is synthetic in-distribution only
  with CPA UNKNOWN (C10), blocker engine cannot judge measurement
  truth (C12).
- Controller executes caller-supplied experiments; it does not
  invent decks, topologies, or sizing moves, and general analog
  diagnosis remains unproven (C07 PARTIAL). Its VERIFIED_PASS is
  only as independent as the verifier the caller supplies.
- What would move classifications: closed-loop ngspice sizing
  (C04), reviewed PDK-deck allowlist + PSS/Pnoise/MC harness (C05),
  drawn AFE slice + foundry DRC (C06/P09), multi-corner device
  characterisation incl. Avt/flicker/rating (C03/P02/P03),
  clean-checkout qualification (C09/P11).
