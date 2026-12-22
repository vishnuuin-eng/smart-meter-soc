# Trust boundary — hash chains (MISSION003-A)

- Authorization records and the execution event log are SHA-256
  hash-chained over canonical JSON: **tamper-evident, not authenticated**.
  Mutating any field/entry breaks verification, but anyone with write
  access to the whole store/chain can rewrite and re-chain it.
- Therefore: owner AuthorizationRecords must be anchored outside the
  store before real reserved use (commit hash in the owner-approved
  repo, or an owner signature). The chain head hash returned by
  `dispatch()` / `verify_event_chain()` is the value to anchor.
- SQLite store + JSONL mirror: the DB is authoritative for atomic
  reservation (BEGIN IMMEDIATE, unique request digest, WAL,
  synchronous=FULL); the fsync'd JSONL is an audit mirror. If they
  diverge, treat as tamper/corruption and deny reserved work until
  reconciled by the owner — do not auto-repair.
- Tool fingerprint = SHA-256 of tool source (inspect.getsource);
  artifact fingerprint = SHA-256 of artifact bytes, re-hashed live at
  dispatch when registered by path. These bind *what ran*, not *who
  approved it* — approval is the AuthorizationRecord + anchoring above.
- Interrupted/crashed reservations hold budget and never replay;
  releasing held budget is an owner reconcile action, deliberately not
  implemented as an autonomous path.
- This module governs only callers that dispatch through it. Legacy
  `agents.py` (chief_next/gated/sim_budget) remains on disk read-only
  outside this slice; parent must retire/replace it on promotion or
  the bypass persists in-place (D003/D004).
