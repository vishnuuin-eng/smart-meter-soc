# MISSION004 Phase A — auth integrity

Writes only in `mission004/auth/`. No push/ZIP (coordinator). No live
reserved execution (stub only); reserved gates preserved (POR42, PhaseB147,
screen14, foundry, adoption, freeze/A0, tapeout, RD012, G0, push).
Replay: `python3 replay.py` (+ `--check-manifest`); evidence `results.json`.

## Failing-first: 12/12 reproduced (`reproduce_failing_first.py`)
Legacy originals in `mission/` are byte-identical to AEIC repo copies (B0).
- B1 `agents.gated()` → None for 7/8 reserved paraphrases (POR42, Phase
  B147, screen14, promote-to-production, email-foundry, raise-Vpk, launch
  routing); `architecture_trade` ranks the promote option.
- B2 `chief_next` bare `next=C8`, no `execution_ready`; `sim_budget(10,-100,50)` PASS.
- B3 legacy `Executor` runs a forged `Decision` + substituted callable,
  and replays after restart (fresh Executor).
- B4 `aeic_loop.dispatch` PASS repeatable at caller `spent=0`, PASS on
  negative request; `loop.py` asserts PASS then runs ngspice (reachable).
- Mission003 `execution_control` residuals: B5 routine cap caller-escalated
  2→1,000,000 and spent; B6 scope change resets budget key; B7 tool not
  bound to action/authorization (POR42 record ran stub, altered args);
  B8 closure substitution (same fingerprint, x+999) + silent artifact
  re-registration; B9 backdated `now` revives expired authorization;
  B10 reservation-row deletion replays (events unchecked); B11 duplicate
  arg keys collapse (executed x=500, digest said both).

## Fix
`execution_control.py` (typed deny-default, single dispatch boundary, no
callable/free args): constructor `routine_budget_caps` ceilings (no ceiling
= deny; caller cap can only lower), budget key mission:action, tool
registration requires typed `allowed_actions`, reserved record must bind
tool_id+artifact SHA-256 (args-digest binding enforced when set),
fingerprint = source+consts+defaults+closure scalars rechecked live,
any re-registration difference denies, strict args (unique identifier
keys, JSON values, finite floats), durable monotonic last-seen time,
SQLite WAL/FULL + fsync JSONL cross-verified with reservations at open
and pre-dispatch (divergence/reset/mirror-truncation deny, fail closed),
store meta binds mission+scope, single-instance flock (second opener
denies), interrupted/crash holds budget and never replays, proposal ≠
execution, free text audit-only. Breaking vs mission003: `register_tool`
requires `allowed_actions`, constructor ceilings, owner records need
`bound_tool_id/bound_artifact_sha256` (old records must be reissued).

Guarded legacy copies in `legacy/` (banner-noted): `agents.py` gated never
None / chief proposal-only / sim_budget DENY / trade excludes paraphrases;
`authorization.py` decide never ALLOW_EXECUTION, Executor always denies;
`aeic_loop_agents.py` dispatch never PASS (allowlisted = PROPOSAL_ONLY,
negative = DENY; loop.py assert then fails closed before ngspice).

## Tests: 38/38 (`test_execution_control.py`, `test_legacy_guards.py`)
Matrix unauthorized (all reserved w/o record, unknown/free-text, proposal,
tool-action, no-ceiling) / stale (expired, not-yet, wrong issuer,
backdated) / altered (tampered record/chain, unbound tool/args, closure,
defaults mutation, artifact, duplicate args) / bypass (cap escalation,
scope reset, legacy wrappers, concurrency, interrupted) / restart
(replay+budget+last-seen durable, second instance, mission/scope rebind,
row deletion, mirror truncation, store reset, crash recovery) + legacy
guards B1–B4.

## Remaining / coordinator
Originals in `mission/` + AEIC repo are **not patched** (slice confinement)
— B1–B4 stay live there until promotion replaces/retires all copies in
`ORIGINALS.md`, updates legacy tests asserting PASS/`next`, and regenerates
the stale `continuous-autonomous-agents/MANIFEST.sha256` (agents.py FAILED,
D004 still true). Hash chain is tamper-evident, not authenticated: anchor
head hash + owner records externally before real reserved use
(`TRUST_BOUNDARY.md`).
