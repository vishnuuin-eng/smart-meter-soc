# Mission 021 — Regression mapping (offline, 0 sims)

Scope: child C reran the 65 existing Mission 020 tests and re-mapped the
prior 140 against `mission020/feasibility/TEST_MAPPING.md`
(sha256 `648d39c521032454860c6c48e13117cab18f291d7730f0a70c711a27a85fab29`).
Frozen trees untouched; all reruns used `PYTHONDONTWRITEBYTECODE=1` from
`recovery/` so no `__pycache__` was written into frozen directories.
A rerun pass is fixture/offline scope only — it qualifies no circuit,
retires no blocker, and authorizes no launch.

## Rerun in Mission 021 child C: Mission 020 — 65/65 PASS

2026-12-23, Python 3.12.3, `python3 -m unittest discover -s mission020/<suite> -p 'test_*.py'`:

| Suite | File | Tests (`def test_` count) | Result | Time |
|---|---|---:|---|---:|
| lifecycle | `mission020/lifecycle/test_lifecycle020.py` (`f4fc518d…`) | 22 | OK, exit 0 | 0.198 s |
| measurement | `mission020/measurement/test_measurement020.py` (`b21b4e11…`) | 28 | OK, exit 0 | 10.888 s |
| feasibility | `mission020/feasibility/test_feasibility020.py` (`ed3a9357…`) | 15 | OK, exit 0 | 0.006 s |
| **Total** | | **65** | **65/65 PASS** | |

Counts match the Mission 020 checkpoint (22/28/15) and the `def test_`
recount. Note the lifecycle suite also exercises permission/receipt
variants via `subTest` (5 `subTest` sites), so executed cases exceed 22
test methods; 65 is a method count, not a case count.

## Prior 140: actual files vs the map — counts verified, not rerun here

Child C did **not** rerun the 140; it verified each named file exists and
recounted `def test_` methods on 2026-12-23. Every count matches
`TEST_MAPPING.md` exactly:

### Mission 019 — 60

| Count (map = actual) | Suite |
|---:|---|
| 7 | `mission019/controller/test_recovery_controller019.py` |
| 16 | `mission019/adapter/test_gf180_adapter019.py` |
| 3 | `mission019/adapter/test_integration019.py` (adapter subtotal 16+3 = 19) |
| 14 | `mission019/runner/test_runner019.py` (counting fake only; live refused) |
| 13 | `mission019/replay/test_replay019.py` |
| 7 | `mission019/extractor/test_extractor.py` (synthetic only; polarity defect known — see below) |

### Mission 018 — 29; Mission 017 — 51

| Count (map = actual) | Suite |
|---:|---|
| 29 | `mission018/controller/test_recovery_controller018.py` |
| 51 | `mission017/controller/test_recovery_controller.py` |

**Total 60 + 29 + 51 = 140, as mapped.** Rerun commands, PYTHONPATH
ordering and the neutral-cwd / imported-path+hash assertion rules for
running the legacy 29/51 against newer controllers are as specified in
`TEST_MAPPING.md`; direct file invocation silently tests the frozen
module instead and must not be used for cross-generation runs. The
29/51 are counted once each: running them against both their own and a
newer controller is two executions of the same 80 cases, not 160
distinct tests (both legacy suites use `subTest` — 3 and 11 sites — so
case counts exceed method counts there too).

## Gaps and exclusions (actual coverage vs the headline numbers)

1. **Existing suites outside the 140 (32 methods, verified present,
   counts match the map):** `mission017/chopper/test_replay.py` 7,
   `mission017/integration/test_integration017.py` 6,
   `mission018/adapter/test_gf180_adapter.py` 8 (also imported as
   fixtures by the 019 adapter tests — its coverage is partly exercised
   inside the 140 without being counted there),
   `mission018/replay/test_replay018.py` 8,
   `mission018/integration/test_integration018.py` 3. These must not be
   folded into the 140 total; a full regression is 140 + 32 + the
   Mission 020 65 = 237 test methods by file, still not 237 independent
   qualifications (shared fixtures, legacy suites re-run across
   controller generations, summary-replay overlap).
2. **Probes are not unittest counts.** The 8 prior probes listed in
   `TEST_MAPPING.md` (017 controller/consistency/clean-checkout, 018
   resume, 019 defect/fixed/adapter/replay-mutation) plus
   `mission020/lifecycle/probe020.py` (11/11 failing-first) demonstrate
   defects against frozen predecessors. Before-forms are *expected* to
   show the defect; a before-probe "passing" would itself be a finding.
   Never edit a probe to make a before-form pass, and copy to `/tmp`
   before running anything that writes results into its own directory
   (017 clean-checkout integration).
3. **No live-path coverage anywhere in the 65 or the 140.** All suites
   are offline: counting fakes, synthetic traces/raw, summary replay.
   Nothing exercises a real ngspice launch, a real `.raw`, the absolute
   PDK/raw-write paths in the frozen decks, or path disposition — the
   exact items that keep the 4 baselines on HOLD. A green regression
   therefore cannot clear the corrected owner request's readiness
   gates by itself.
4. **Known-defect suites stay green by design.** The 019 extractor
   suite (7, inside the 140) passes against the inverted-polarity 019
   extractor; its defect is documented in
   `mission020/measurement/POLARITY.md` §6 and corrected only in the
   020 measurement suite (28, inside the 65). Counting both as
   "extractor coverage" without that note overstates coverage.
5. **Summary replay ≠ raw extraction.** Replay suites (019: 13,
   018: 8, 017 chopper: 7) recompute stored `pair_avg_uv`; they cannot
   detect a producer extraction defect common to all pair averages.
   Feasibility (15) recomputes the same stored rows. Circuit numbers
   (hot 714.79/572.86 FAIL, cold 481.94/330.96, subset 570.40, best
   common shift 598.36 µV) are therefore replay-arithmetic facts, not
   raw-waveform facts, until a baseline reproduction is approved and run.
6. **No coverage claim beyond the files above.** Layout/DRC/LVS/PEX,
   foundry DRC (TOOL_BLOCKED), AFE fit (shortfall 8,217 µm²), PGA
   chopped noise, POR/startup and firmware are outside this regression
   set entirely; capability remains 3 VERIFIED / 9 PARTIAL and blockers
   12 open / 0 retired regardless of regression outcome.

## Coordinator rerun checklist (for the full set)

- [ ] 65 Mission 020 tests (done in child C: 65/65 PASS, above).
- [ ] 140 prior tests per `TEST_MAPPING.md` commands, legacy 29/51
      against the current controller with imported path+hash asserted.
- [ ] 32 additional existing suites, reported separately from the 140.
- [ ] Probes in fixed/assertion form; before-forms only to confirm the
      frozen defect still reproduces.
- [ ] Report method counts and `subTest` expansion honestly; never sum
      executions across controller generations into a distinct-test total.
