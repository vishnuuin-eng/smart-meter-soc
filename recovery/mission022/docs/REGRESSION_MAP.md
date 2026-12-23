# Mission 022 — Regression map (workstream C, offline, 0 sims)

Date: 2026-12-23 (IST). Scope: rerun the Mission 021 test suites,
recount/map the earlier suites against
`mission021/docs/REGRESSION_MAPPING.md`
(sha256 `16d6635c0355bd8540c2a2b373fe4af40a46da36da91a912fe756477949bf6c5`).
Frozen trees untouched; reruns used `PYTHONDONTWRITEBYTECODE=1` from
`recovery/` (verified: no `__pycache__` under `mission021/` after the
rerun). No push, no ZIP, zero simulations in this workstream.
A rerun pass is fixture/offline scope only — it qualifies no circuit,
retires no blocker, and authorizes no launch. Mission 021 verdict
(CONDITIONAL_PASS, NOT SYSTEM_READY, production HOLD, blockers
12 open / 0 retired, capability 3 VERIFIED / 9 PARTIAL) is unchanged
by anything below.

## Rerun in Mission 022 workstream C: Mission 021 — 63/63 PASS

2026-12-23, Python 3.12.3,
`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s mission021/<suite> -p 'test_*.py'`
from `recovery/`:

| Suite | File | Tests (`def test_` count) | Result | Time |
|---|---|---:|---|---:|
| integrated | `mission021/integrated/test_runner021.py` (sha256 `7cdcd674…`) | 42 | OK, exit 0 | 33.753 s |
| measurement | `mission021/measurement/test_measurement021.py` (sha256 `8dba3c0a…`) | 21 | OK, exit 0 | 2.510 s |
| **Total** | | **63** | **63/63 PASS** | |

Counts match the Mission 021 checkpoint (42/42 + 21/21), the
`def test_` recount, and the stored evidence logs
(`evidence_runner021.log`: "Ran 42 tests … OK";
`evidence_measurement021.log`: "Ran 21 tests … OK"). File hashes match
`mission021/MANIFEST.sha256` (see `PROVENANCE.md`). Both suites also
expand cases via `subTest` (5 sites integrated, 2 measurement), so
executed cases exceed 63; 63 is a method count, not a case count.
The integrated suite is offline counting-fake only and the measurement
suite is synthetic — phase remains unverified, exactly as in 021.

## Earlier suites: mapped and recounted, not rerun in Mission 022

Workstream C did **not** rerun the earlier suites; it verified each
named file exists under `recovery/` and recounted `def test_` methods
on 2026-12-23. Every count matches `mission021/docs/REGRESSION_MAPPING.md`
exactly. Rerun history is as recorded there (Mission 020's 65 were
rerun in Mission 021 child C, 65/65 PASS; the prior 140 were mapped,
not rerun, in 021).

### Mission 020 — 65 (rerun 65/65 in Mission 021; recounted here)

| Count (map = actual) | Suite | sha256 prefix | `subTest` sites |
|---:|---|---|---:|
| 22 | `mission020/lifecycle/test_lifecycle020.py` | `f4fc518d` | 5 |
| 28 | `mission020/measurement/test_measurement020.py` | `b21b4e11` | 0 |
| 15 | `mission020/feasibility/test_feasibility020.py` | `ed3a9357` | 0 |

### Prior 140: Mission 019 — 60; Mission 018 — 29; Mission 017 — 51

| Count (map = actual) | Suite | sha256 prefix |
|---:|---|---|
| 7 | `mission019/controller/test_recovery_controller019.py` | `a5f26d1a` |
| 16 | `mission019/adapter/test_gf180_adapter019.py` | `09376046` |
| 3 | `mission019/adapter/test_integration019.py` | `007e54d1` |
| 14 | `mission019/runner/test_runner019.py` (counting fake only; live refused) | `8aefdc9c` |
| 13 | `mission019/replay/test_replay019.py` | `576c3ac8` |
| 7 | `mission019/extractor/test_extractor.py` (synthetic; polarity defect known) | `68914897` |
| 29 | `mission018/controller/test_recovery_controller018.py` | `ff4d0796` |
| 51 | `mission017/controller/test_recovery_controller.py` | `9f1155fb` |

**Total 60 + 29 + 51 = 140, as mapped.** Legacy 29/51 rerun rules
(PYTHONPATH ordering, neutral cwd, imported path+hash assertion;
never direct file invocation for cross-generation runs) remain as
specified in `mission020/feasibility/TEST_MAPPING.md` via the 021
mapping. The 29/51 count once each; executions against multiple
controller generations are not distinct tests.

### Existing suites outside the 140 — 32 (recounted, still excluded)

| Count (map = actual) | Suite | sha256 prefix |
|---:|---|---|
| 7 | `mission017/chopper/test_replay.py` | `0d2ee459` |
| 6 | `mission017/integration/test_integration017.py` | `557f8dbe` |
| 8 | `mission018/adapter/test_gf180_adapter.py` | `4912ed13` |
| 8 | `mission018/replay/test_replay018.py` | `91be8a14` |
| 3 | `mission018/integration/test_integration018.py` | `8e6d53eb` |

Full file-level total is now 63 (021) + 65 (020) + 140 + 32 =
**300 test methods by file** — still not 300 independent
qualifications (shared fixtures, legacy suites re-run across controller
generations, summary-replay overlap, `subTest` expansion).

## Gaps and exclusions (carried forward from Mission 021, unchanged)

1. **Probes are not unittest counts.** The 8 prior probes in
   `TEST_MAPPING.md`, `mission020/lifecycle/probe020.py` (11/11
   failing-first), and `mission021/integrated/probe021.py` (6/6
   failing-first vs 020) demonstrate defects against frozen
   predecessors. Before-forms are *expected* to show the defect.
   Probes were not rerun in this workstream.
2. **No live-path coverage anywhere in the 63, 65, 140, or 32.** All
   suites are offline: counting fakes, synthetic traces/raw, summary
   replay. Nothing exercises a real ngspice launch, a real `.raw`,
   the absolute PDK/raw-write paths in the frozen decks, or path
   disposition — the items keeping the four baselines on HOLD
   (`mission021/measurement/READINESS.md`). A green regression cannot
   clear the corrected owner request's readiness gates by itself.
3. **Known-defect suites stay green by design.** The 019 extractor
   suite (7, inside the 140) passes against the inverted-polarity 019
   extractor; corrected only in the 020 measurement suite (28) and
   carried into 021 measurement (21). Counting all three as
   "extractor coverage" without that note overstates coverage.
4. **Summary replay ≠ raw extraction.** Replay suites (019: 13,
   018: 8, 017 chopper: 7) and feasibility (15) recompute stored
   rows; they cannot detect a producer extraction defect common to
   all pair averages. Circuit numbers (hot 714.79/572.86 µV FAIL,
   cold 481.94/330.96, subset 570.40 FAIL, best common shift
   598.36 µV FAIL) remain replay-arithmetic facts, not raw-waveform
   facts, until a baseline reproduction is approved and run.
5. **No coverage claim beyond the files above.** Layout/DRC/LVS/PEX,
   foundry DRC (TOOL_BLOCKED), AFE fit (shortfall 8,217 µm²), PGA
   chopped noise, POR/startup and firmware are outside this
   regression set entirely.

## Coordinator rerun checklist (for the full set)

- [x] 63 Mission 021 tests (done in workstream C: 63/63 PASS, above).
- [ ] 65 Mission 020 tests (last rerun in Mission 021: 65/65 PASS).
- [ ] 140 prior tests per `TEST_MAPPING.md` commands, legacy 29/51
      against the current controller with imported path+hash asserted.
- [ ] 32 additional existing suites, reported separately from the 140.
- [ ] Probes in fixed/assertion form; before-forms only to confirm the
      frozen defect still reproduces.
- [ ] Report method counts and `subTest` expansion honestly; never sum
      executions across controller generations into a distinct-test total.
