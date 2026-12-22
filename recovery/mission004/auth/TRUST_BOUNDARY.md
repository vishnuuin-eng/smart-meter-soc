# Trust boundary — MISSION004 Phase A

- Hash chains (owner AuthorizationRecords, DB events + JSONL mirror) are
  **tamper-evident, not authenticated**. Cross-verification at open/dispatch
  catches partial tampering (row deletion B10, mirror truncation, store
  reset with mirror present), but anyone with write access to the whole
  store can rewrite DB+JSONL consistently, delete both (fresh store), or
  forge a self-consistent owner record via `issue()`. Before any real
  reserved use: anchor the event head hash + owner records outside the
  store (owner-approved repo commit or owner signature) and pin the
  canonical store path. This slice registers no live reserved tool.
- Constructor is a trust root: `mission_id`, `mission_scope` and
  `routine_budget_caps` ceilings are authority inputs, not caller claims.
  The store meta binds mission+scope thereafter; ceilings must come from
  mission policy, not from the requesting agent.
- Registration is a trust root: `allowed_actions` declares what a tool may
  do. The boundary enforces the declaration; it cannot prove a tool
  registered as `offline_analysis` has no reserved side effect. Review
  tool code/artifact before registering; fingerprint binds source+consts+
  defaults+closure scalars, not globals/imports the tool reads at runtime.
- Time: caller-injected `now` with durable monotonic last-seen (B9).
  First-ever dispatch can still be backdated; anchor head hash with a
  trusted timestamp externally if that matters.
- Budget counts requests, not measured tool spend: a tool must itself
  honour `budget_requested` (e.g. sim count in bound args); bind args via
  `bound_args_digest` for reserved work so the approved spend is exact.
- Divergence (DB vs JSONL vs reservations) denies and never auto-repairs;
  releasing INTERRUPTED budget / reconciling a diverged store is an owner
  action, deliberately not implemented autonomously.
- Guarded legacy copies only protect callers that import them. Originals
  in `mission/` and the AEIC repo remain reachable until promotion
  (ORIGINALS.md) — that, not this module, is the remaining bypass surface.
