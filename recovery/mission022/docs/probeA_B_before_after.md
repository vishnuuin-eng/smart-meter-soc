# Mission022 appendix A/B probe — before (021) / after (022)

Zero simulations; counting fakes / synthetic raw only. Frozen
Mission021 code was not edited. The same probe
(`integrated/probe022.py`) asserts the defective behaviour against
the Mission021 runner and the fixed behaviour against
`integrated/runner022.py`; both runs are also exercised by
`test_probe022_before_after` in `integrated/test_runner022.py`.

Scenarios: A = valid same-scope blocked permission after the first
commit, then stale cleared ordinary + resume. B1 = forged
RAW_RECORDED outcome (non-reproducing raw rewritten to PASS in the
registry, checksum recomputed). B2 = forged log with registry hash
updated. B3 = forged decision.json on an incomplete run. B4 =
3-column raw vs the full 23-column (time + 22 deck write signals,
exact write order) format.

## Before — Mission021 (defects reproduced)

Command: `PYTHONDONTWRITEBYTECODE=1 python3 probe022.py --runner mission021 --expect defect` (exit 0)

```
A DEFECT blocked-after-first-commit not persisted: blocked=REFUSED_PERMISSION_CONFLICT then stale cleared ordinary=REPRODUCTION_PASS_CIRCUIT_FAIL calls=3 spent=4
B1 DEFECT forged RAW_RECORDED outcome committed: status=REPRODUCTION_PASS_CIRCUIT_FAIL calls=3 deck1=COMMITTED/PASS receipt=written
B2 DEFECT forged log (hash updated) committed: status=REPRODUCTION_PASS_CIRCUIT_FAIL calls=3
B3 DEFECT forged decision.json on incomplete run ignored/overwritten: status=REPRODUCTION_PASS_CIRCUIT_FAIL calls=3
B4 DEFECT 3-column raw accepted (expected vars=3, deck write order is 22 signals + time): status=REPRODUCTION_PASS_CIRCUIT_FAIL calls=4
PROBE022 mission021 expect=defect: 5/5 appendix A/B scenarios as expected (0 sims, counting fakes only)
```

## After — Mission022 (fixed)

Command: `PYTHONDONTWRITEBYTECODE=1 python3 probe022.py --runner mission022 --expect fixed` (exit 0)

```
A FIXED blocked-after-first-commit persists stop: blocked=ESCALATED_OWNER_GATE spent=1 stale cleared ordinary=ESCALATED_OWNER_GATE calls=0 resume=ESCALATED_OWNER_GATE calls=0
B1 FIXED forged RAW_RECORDED outcome blocked before receipt/commit/dispatch: status=REFUSED_STATE_INCONSISTENT calls=0 receipt=absent
B2 FIXED forged log blocked by recomputation: status=REFUSED_STATE_INCONSISTENT calls=0
B3 FIXED forged decision.json blocked: status=REFUSED_STATE_INCONSISTENT calls=0
B4 FIXED 3-column raw rejected, 23-column required: status=STOPPED_INVALID calls=1 rest=NOT_RUN error=raw variables ['time', 'i(vdd)', 'v(out)'] != ['time', 'i(vdd)', 'v(out)', 'v(n1)', 'v(nb_cascn)', 'v(xota.nd1a)', 'v(xota.nd2a)', 'v(xota.nd1c)', 'v(xota.nd2c)', 'v(xota.g1)', 'v(xota.g2)', 'v(xota.nt)', 'v(xota.na)', 'v(xota.no)', 'v(xota.nb)', 'v(pb_fold_in)', 'v(pb_tail_in)', 'v(chop)', 'v(chop_b)', 'v(chbr)', 'v(chbr_b)', 'v(xota.cla0)', 'v(xota.clb0)'] (23-column time+22-signal exact write order required; omission/extra/reorder/duplicate/changed identity refused)
PROBE022 mission022 expect=fixed: 5/5 appendix A/B scenarios as expected (0 sims, counting fakes only)
```

## What changed in runner022.py (copied/adapted from runner021.py)

- A: a valid same-scope unresolved permission (blocked/pending/
  requires-owner/non-empty gate lists) on an incomplete run
  persists a durable stop at any point, including after the first
  commit; stale cleared cannot restart in ordinary or resume mode.
  Unrelated-scope or malformed permissions are refused before any
  state access and change nothing (registry byte-identical,
  verified in tests). A blocked permission on a terminal/uncertain
  run does not rewrite that decision (nothing left to dispatch).
- B: `_reconcile_state` recomputes the full decision from durable
  evidence (registry exact schema + derived status/stop/spent,
  raw bytes/mtime/inode/hash, canonical deck+rc log, receipt
  byte-exactness, decision.json exact schema vs recomputed
  decision) and runs before stop-persist, reservation, dispatch,
  receipt and commit. Inconsistency returns
  REFUSED_STATE_INCONSISTENT / REFUSED_STATE_CORRUPT with 0 calls
  and registry/decision bytes untouched. RAW_RECORDED verdicts,
  D, measurement and outcome_errors are compared against a
  recomputation from raw/log/rc, never trusted.
- Raw: EXPECTED_RAW_VARIABLES is time + the 22 deck write signals
  in exact write order (23 columns); deck preflight pins the exact
  write list and write path. Omissions (each column tested),
  extras, duplicates, reordering, wrong title/identity, swapped
  and stale raws are rejected; first invalid stops, rest NOT_RUN.
- Verdicts unchanged: stored target ±5 uV inclusive, hot
  reproduction requires |D| > 500 uV, circuit |D| <= 500 uV,
  -572.86 uV reproduction PASS / circuit FAIL and the sequence
  continues.
- Child-process cuts (os._exit at before_dispatch / after_raw /
  after_receipt / after_commit / inside the fake) and lock
  contention (held flock + concurrent CLI) are tested with
  cross-process call counting; no duplicate spend.

## Evidence

- `integrated/test_runner022.py`: 66/66 PASS (42 adapted from
  Mission021 + 24 Mission022 appendix/format/boundary/child
  tests), Python 3.12, PYTHONDONTWRITEBYTECODE=1, 155 s.
  See `integrated/evidence_runner022.log`.
- Actual GF180 launches: 0. live_authority/qualified always False.
