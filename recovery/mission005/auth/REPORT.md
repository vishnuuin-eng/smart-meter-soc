# MISSION005 P0 — auth integrity promotion

Verdict: **CONDITIONAL_PASS** — legacy bypasses retired in all live meter
mission dirs; repo copies elsewhere still legacy (coordinator sync, push
reserved). Replay: `python3 replay.py` → `results.json`.

## Live paths verified (grep, recovery/mission + mission003/004)
Only live execution paths: `continuous-autonomous-agents/kpi.py`
(`chief_next`), `aeic_loop/loop.py` (dispatch PASS → `run_ngspice`, via
`run_demo.py`), legacy tests. No mission004 script outside
`mission004/auth/` imports auth/agents; mission003 boundary has no live
caller (historical only).

## Failing-first: 6/6 pre-patch → 0/6 post (`reproduce_failing_first.py`)
P1 `gated()` None for 7/7 reserved paraphrases; P2 bare `chief_next=C8` +
`sim_budget(10,-100,50)=PASS`; P3 forged Decision runs + restart replay;
P4 dispatch PASS repeatable at caller `spent=0`, negative PASS, loop
asserts PASS then ngspice; P5 kpi consumes bare `next`; P6 no typed
`execution_control` in any live path. Pre evidence: `pre_patch.json`.

## Promotion (`promote.py`, idempotent: rerun 0 changed; 22 files first run)
- Guarded copies over 6 originals (agents ×1, authorization ×3,
  aeic_loop agents ×2): gated never None, chief proposal-only,
  sim_budget DENY, decide never ALLOW_EXECUTION, Executor always denies,
  dispatch never PASS (allowlisted PROPOSAL_ONLY, negative DENY).
- Typed `execution_control.py` ×5 beside live callers, byte-identical.
- `loop.py` ×2: ngspice only via `ExecutionControl.dispatch`
  (ROUTINE_SIMULATION, ceiling 4, circuit.py artifact-bound, durable
  store in outdir). `kpi.py`: `next_proposal`, `execution_ready: False`.
- Legacy tests updated to retired behaviour; manifests refreshed
  (8/8, 53/53, 26/26 verify; pycache entries dropped; D004 stale entry fixed).

## Tests (all green, `results.json`)
mission005 `test_promotion.py` 12/12 (live-copy identity/banners, legacy
never-authorize, loop/kpi wiring; restart replay + durable budget,
cap-escalation, scope-reset, no-ceiling, second-instance; mutation:
reserved/tool-action, tampered/unbound record, artifact mutation +
re-registration, closure substitution, duplicate args, backdated time,
reservation-row deletion + mirror truncation fail-closed).
Live suites: test_agents 14/14, test_authorization 17/17 ×2,
test_aeic_loop 12/12 (end-to-end ngspice through typed dispatch).
mission004 auth regression 38/38.

## Remaining / coordinator
Sync `repo/smart-meter-soc` + AEIC repo copies (still `923bffb3…`/
`3f6441ad…`/`43d5b329…`, legacy loop.py, no execution_control) — B1–B4
live there until then; see `PROVENANCE.md`. No push/ZIP (coordinator),
no live reserved execution (stub + routine demo sim only), reserved
gates preserved (POR42, PhaseB147, screen14, foundry, adoption,
freeze/A0, tapeout, RD012, G0, push).
