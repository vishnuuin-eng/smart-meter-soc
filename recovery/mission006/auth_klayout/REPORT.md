# Mission006 slice A — auth + provenance + KLayout package

**Verdict: CONDITIONAL_PASS (local live paths) / BLOCKED (repo+remote sync,
KLayout foundry signoff). No push, no install, no reserved execution.**

## Remote heads verified (GitHub connector, read-only)
- smart-meter-soc `42c59a217918219aa6904991d3111ed3e8f52172` (Mission005)
- ai-analog-engineer-research `9dc285c95e1b0fe0b76ab41e781f1dcec9bf4d50` (Mission005)
Both match coordinator context. **But mission005's CONDITIONAL debt is NOT
closed by that push**: remote `recovery/mission/continuous-autonomous-agents/agents.py`
(smart, blob de76d8b2) is still legacy keyword version (`gated()` returns
`None` for non-reserved text, bare `chief_next.next`, caller-asserted
`sim_budget` PASS); remote AEIC `docs/mission/.../aeic_loop/loop.py`
(blob d15ff85b) has no `execution_control` import. Local repo copies match
remote legacy hashes (agents `923bffb3…`, authorization `3f6441ad…`,
loop-agents `43d5b329…`, loop `12bc7d33…`, no execution_control.py).
B1–B4 remain live in both repos until coordinator syncs the promoted live
files (hashes in mission005/auth/results.json `live_sha256`) and pushes
(reserved gate). Failing-first test `test_repo_copies_still_legacy_DEFECT_PRESENT`
asserts this defect; it must be flipped when sync lands — its failure then
is the closure signal.

## Live entry points (local recovery/mission, hashes = mission005 record)
Only live execution paths: `kpi.py`→`chief_next` (proposal-only),
`aeic_loop/loop.py:run_loop`→`ExecutionControl.dispatch`
(ROUTINE_SIMULATION, cap 4, artifact=circuit.py, durable store),
`run_demo.py`→`run_loop`. All other mission scripts call ngspice directly
under their own owner-approved caps (historical campaigns, not auth-gated;
not changed here). Legacy surfaces never authorize.

## Tests (`test_mission006.py`, 15/15; mission005 promotion 12/12; aeic_loop 12/12)
Negative/failing-first on real entry points: 21 reserved paraphrases/
obfuscation/empty/non-string → never PASS/execution_ready; chief/kpi/
sim_budget/dispatch proposal-only incl. negative budgets; every reserved
ActionId via `authorization.decide` never ALLOW_EXECUTION, Executor raises;
EC: self-issued forged reserved record denied, expired/wrong-mission/
out-of-scope/proposal-mode denied, budget type attacks (0/-1/bool/10^9),
tool+artifact substitution and post-registration artifact mutation denied,
args attacks (duplicate keys, NaN, bad ident, non-JSON), same-process replay
+ clock rollback denied, 8-thread concurrent double-spend → exactly 1
executes at cap 1, sqlite tamper (row deletion) fail-closed, **real
subprocess restart replay denied** (same tool module), live hashes match
mission005 record.
Known limitation (tested, documented): tool fingerprint binds
`__module__`+qualname+source, so re-registering under a renamed module
yields a new request digest (replay key differs); durable budget_key
(mission:action / auth_id) still caps total spend. Real loop tool module
(`aeic_loop.loop`) is stable across restarts. Trust boundary unchanged:
hash chains tamper-evident, not authenticated; anchor head hash externally
before any real reserved use.

## KLayout — BLOCKED preserved, reproduced this slice (no install)
Installed: KLayout **0.28.16** (`/usr/bin/klayout`, apt
0.28.16-0ubuntu0.24.04.1, Ubuntu 24.04 amd64; apt candidate = same, no
0.30 in noble). Deck `~/workspace/pdk/gf180mcuD/libs.tech/klayout/tech/drc/gf180mcu.drc`
sha256 `a2c8ad1d…caf7c1` (unchanged); README claims 0.28.4+ but warns
parallel issues before 0.30.9, and deck calls APIs absent in 0.28.16
(`evaluate_nets` defined nowhere in deck tree; `EdgePairs#interacting`).
Reproduced on minimal 1×1µm GDS (`mission005/physical/work/minimal.gds`
sha256 `382930fa…fab4`), threads=1, absolute report path:
- deep: exit 1 `Heap lost: DeepShapeStore…Region::edges` (`logs/kl_minimal_deep.log`)
- flat `all,-antenna`: exit 1 `undefined method interacting for EdgePairs` (`logs/kl_minimal_flat.log`)
Classification: **BLOCKED_KLAYOUT_DECK_TOOL_MISMATCH** — layout-independent,
not a pass. BEOL+via subset results from mission005 stand (two-row clean,
single-row 995 items); antenna/cup/FEOL/deep never completed.

### Exact reproducible install + qualification (owner-approved install only)
Pin **KLayout ≥0.30.9** (deck parallel-warning floor; upstream latest seen
0.30.14 — do not float: record exact version+sha256 at approval time).
Ubuntu noble apt cannot provide it. Preferred, no-sudo, side-by-side
(preserves 0.28.16 rollback, avoids apt-layer wipe loss seen in mission004):
1. Download official Ubuntu 24.04 amd64 `.deb` for pinned version from
   KLayout download page (klayout.org); record URL, version, sha256.
2. `mkdir -p ~/workspace/tools/klayout-<ver> && dpkg-deb -x <deb> ~/workspace/tools/klayout-<ver>`
   (extract only, no system install); binary at `.../usr/bin/klayout`;
   check `ldd` for missing libs — resolve from existing apt libs only,
   stop and report if new privileged packages are needed.
3. Qualify in order, threads=1, absolute paths, deck hash pinned above:
   a. `klayout -v` = pinned version;
   b. minimal.gds deep + flat `all` (incl. antenna) → exit 0;
   c. two-row GDS (mission005 `ws_cascode_2row.gds` sha `22428659…0864c`)
      flat `all`, then deep `all` → exit 0, item count recorded;
   d. single-row GDS flat `beol,-antenna,-cup` must still report
      M1.2a×765+M2.2a×230 (positive control — deck must catch known violations);
   e. only then claim foundry DRC signoff for that GDS/deck/tool triple.
   Any crash/nonzero = BLOCKED retained with log; density/antenna/cup/FEOL
   coverage must be enumerated from lyrdb, not assumed.
Rejected: pip `klayout` wheel (Python module only, no Ruby DRC runner for
this deck); source build (heavier, unpinned deps) unless .deb extraction fails.

## Remaining / coordinator
1. Sync promoted auth files into both repo copies + push (reserved) — closes
   B1–B4 remotely; flip provenance test.
2. Owner decision: KLayout ≥0.30.9 side-by-side install per above.
3. Reserved gates preserved: POR42, PhaseB147, screen14, foundry, adoption,
   freeze/A0, tapeout, RD012, G0, push, install.
