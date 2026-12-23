# Mission 021 — Supersession of the staged Mission 020 baseline request

**Status: HOLD. Zero simulations run in Mission 021 child C. This document
authorizes no launch, spends no budget, and carries over no earlier budget.**

## What is superseded

The staged owner request in
`mission020/feasibility/BASELINE_REQUEST020.md` (sha256
`0eb46af9668b89ee94d582be6ed2cb5f8241117d47529ccb1cc47fefa993efcb`) is
**superseded as a request vehicle and must not be sent to the owner or
executed in that form.** In particular, do not rely on its references to
validating the frozen Mission 019 extractor or on its documented
`EXPECTED_SIGNS` parity-flip allowance: Mission 020 measurement work
(`mission020/measurement/POLARITY.md`) showed the 019 sign pattern is
exactly inverted versus the frozen deck bytes, pre-registered the corrected
pattern `(+,-,+,-,+,-,+,-)`, and ruled that an opposite observed pattern is
a diagnostic that blocks qualification — never a flip to match D.

Any future baseline request must be the corrected draft
(`mission021/docs/CORRECTED_OWNER_REQUEST_DRAFT.md`) or a successor of it,
and only if the Mission 021 readiness gates that draft names are met. If
they are not met, the corrected draft is withheld too (see that file).

## What is NOT superseded — historical record intact

- Mission 020 itself stands as recorded: CONDITIONAL_PASS, NOT
  SYSTEM_READY, production HOLD, 0 actual GF180 launches (offline
  fakes/synthetic only). Its checkpoint, evidence logs, code and tests are
  historical evidence and are not edited, retracted or re-interpreted by
  this supersession.
- Frozen Mission 016–020 trees, decks, stored results and manifests remain
  untouched. Superseding a staged request changes no historical file; the
  staged request remains in place, readable, as evidence of what was
  prepared — it simply no longer speaks as a live request.
- The circuit verdict stands unchanged (see `VERDICTS.md`): ff125 FAIL,
  ff−40 thin screen pass / subset FAIL, no uniform shift passes both
  corners. Nothing here softens a gate or retires a blocker: blockers
  12 open / 0 retired, capability 3 VERIFIED / 9 PARTIAL, AFE Option-C
  shortfall 8,217 µm².

## Baselines on HOLD

The 4 frozen-deck baseline reproductions (autonomy016 core1.25× decks,
ff125/ff−40 × seeds 105/109, one attempt each) are on **HOLD**: not
authorized, not scheduled, no budget reserved or carried over. The known
blockers to even asking are unchanged from Mission 020: the decks carry
absolute PDK paths and an absolute raw-write path into the frozen
autonomy016 tree, so exact live reproduction needs owner authority plus a
path disposition that neither edits deck bytes nor overwrites frozen
evidence; and the measurement/lifecycle path must pass its own readiness
gates first.

## 12-launch proposal: still pending, separate

The 12-launch diagnostic proposal (Mission 018 diagnostic plan /
Mission 019–020 pending proposal) remains **pending and unauthorized**.
It is not approved by, folded into, or spent against any 4-baseline
request, corrected or otherwise; no unused slot from any earlier budget
(autonomy016, Mission 018 max-12, Mission 019/020 proposals) carries over.
Any launch at all needs its own explicit owner approval naming exactly
the launches approved.

## Repository state verified for this supersession (2026-12-23)

- smart-meter-soc `main`: `3cdd905edd597d01abef4c3702d30c9a5d644fed`
  ("Mission020 safe restart and baseline preparation CONDITIONAL_PASS"),
  preceded in history by `bcaa999f9c1dfa90a317f647756544bb21010f6c`
  (Mission 019), matching the parent/baseline named in the task and in
  `mission020/CHECKPOINT.md`. Verified via the GitHub connector
  (`list_commits` from the named SHA) and
  `mission020_stage.muse-github-snapshot-sync.json`.
- ai-analog-engineer-research `main`:
  `657dc5b8ad5c17c84b5e4d7cb77d79fa84c1b1b0` (full ID of the tasked
  `657dc5b`, from the same sync JSON, confirmed via the GitHub connector),
  preceded in history by `719b4960bc522301083fb526fbc09b62b1518890`
  (Mission 019), matching the AEIC baseline in `mission020/CHECKPOINT.md`.
- Both commits carry the same 20 paths under `recovery/mission020/`
  (CHECKPOINT, MANIFEST, feasibility ×6, lifecycle ×6, measurement ×6, as
  listed in the sync JSON). Local stage copy
  `mission020_stage/recovery/mission020/` is byte-identical to
  `mission020/` (`diff -r` clean), and `mission020/MANIFEST.sha256`
  verifies 19/19 from `recovery/`.
- Note on method: parentage is established by commit-history sequence
  plus the sync JSON and checkpoint baselines; the connector's reviewed
  read tools do not expose an explicit parents field, and no local git
  commands were run in any checkout.
