# MISSION003 slice A — authorization / defects D001–D005, D012–D013 + KPI

Context: smart `9436657`, AEIC `01e603e` (as given; reconciled against
mission files as-file, read-only elsewhere). Writes only in
`mission003/auth/`. No live reserved execution (reserved path tested
with a harmless stub), no push. Replay: `python3 replay.py`
(+ `--check-manifest`); evidence in `results.json`, `MANIFEST.sha256`.

## Failing-first (all 7 reproduced, `reproduce_failing_first.py`)
- D001 Executor accepted any callable: offline-analysis decision ran a
  substituted tool. D002 fresh Executor (restart) replayed same decision;
  budget caller-asserted. D003 `agents.gated("Execute POR42")` → None and
  `chief_next` emitted bare `next=C8` with no authorization binding.
- D004 agents `MANIFEST.sha256`: `agents.py` FAILED (patched, manifest stale).
- D005 KPI claim hardcoded `26/48`; as-file queue recomputes **31/51**.
- D012 PGA: old formula divided PGA input-referred 0.5 µV by gain 8 →
  89.44 dB; correct plane → **86.25 dB** (ND 0.4773 → 0.6884 µVrms).
- D013 mission002 auth package: no `MANIFEST.sha256`, no replay entrypoint.

## Fix (`execution_control.py`, stdlib-only)
Typed `ActionId` (6 routine / 16 reserved), deny-default, proposal ≠
execution, free text audit-only. Single dispatch boundary:
`ExecutionControl.dispatch(req, now, authorizations)` takes **no callable
and no free args** — tool_id + tool code fingerprint + bound args +
artifact SHA-256 are in the request digest; unknown tool, fingerprint
mismatch (substitution), re-registration with different code, and
modified artifact file all deny. Durable SQLite (WAL, FULL sync,
BEGIN IMMEDIATE atomic reservation, unique digest) + fsync'd
hash-chained JSONL event mirror: replay denied across restart, spent
computed from store (never caller-asserted), concurrent same-digest
exactly one wins, concurrent budget never exceeds cap. Interrupted/
crashed (RESERVED at open) → INTERRUPTED, budget held, never replays.
Expiry at dispatch; reserved needs matching unexpired owner record
(hash chain; trust boundary in `TRUST_BOUNDARY.md`). Legacy
`gated/audit_action/chief_next/sim_budget` retired in-module
(deny / proposal-only scheduler).

## KPI (`kpi_snapshot.py`) — D005
No hardcoded snapshot; recomputed as-file with source SHA-256 + queue
stamp. Current: **31/51 done (0.6078)**, blocked-or-hold per results.json;
caller claim `26/48` → verified **False** (stale, flagged not updated).

## PGA noise (`pga_noise.py`) — D012
Plane is a required explicit argument (`pga_input` vs `adc_input`;
ambiguous = error). Corrected: `nd_in² = ((fl·fr)²+(nf·nff)²)/g² + add_in²`.
`pga_x8_plus_chop_adc`: 89.44 → **86.25 dB [S]**, margin over 85 dB
4.44 → 1.25 dB, still arithmetic-pass [S] only. Caveat: if 0.5 µV were
ADC-plane the old value stands — plane must be confirmed in the PGA
spec before any pass claim; 20 mV silicon-path FAIL retained.

## Defect status / parent actions
D001/D002/D003/D005/D012/D013 fixed in this slice (measured tests in
results.json). D004 reproduced only — `agents.py`/its manifest are
outside this slice; parent must regenerate that manifest and retire
legacy dispatch in-place on promotion, else bypass persists there.
Hash chain is tamper-evident, not authenticated: anchor owner records
externally before real reserved use.
