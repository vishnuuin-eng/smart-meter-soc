# Mission 017 — Worker 3/3 integration / physical / capability

Verdict (this worker only): **CONDITIONAL_PASS, NOT SYSTEM_READY.**
Production HOLD, reserved gates preserved, Sprint12/MVP/roadmap
unchanged. No push by this worker (coordinator pushes).

## Heads verification (GitHub connector, read-only)
Via `/opt/hatch/bin/github status` (connected) +
`call-read-tool list_commits`, cross-checked against local
`autonomy016_stage.muse-github-snapshot-sync.json`
(`heads_verification.json`):
- smart-meter-soc main tip **a491aa8**
  (`a491aa86477a404017edf63eaba5979f7a2279cd`, AUTONOMY-016,
  2026-12-23T07:26:22Z); history order a491aa8 → 3ddf030 (015)
  → 5acd17f (014) → c1fc030 (013) → 4206b06 (Mission016).
- ai-analog-engineer-research main tip **229eda6**
  (`229eda640b839417e135796ff27f6857aaeff717`, AUTONOMY-016,
  2026-12-23T07:26:40Z); order 229eda6 → cde63cb → 9b44be7
  → 00ab0cd → d88ad1a.
- Local sync-json SHAs match both. Caveat: returned payload had no
  explicit parent-SHA fields, so ancestry = tip + ordered history
  + sync-json equality, not a parent-pointer proof.

## Capability audit C07/C09/C05 (existing scope, no re-grade)
Definitions from autonomy015 `capability_audit.py` /
capability_matrix.json, evidence autonomy016 results.json
(`capability_audit.json`). Counts unchanged **3 VERIFIED /
9 PARTIAL / 0 BLOCKED**:
- **C07 diagnosis+failure recovery — PARTIAL.** Controller loop
  executed (supplied functions + real ngspice RC recovery),
  stall/NaN/reserved-gate/identical-retry guards work; but real
  chopper diagnosis still UNCONFIRMED and no real failing analog
  block recovered to a verified gate (MC FAIL, span 629.93 µV).
- **C09 independent qualification — PARTIAL.** Seeded controls +
  claim audit catch false SYSTEM_READY / closure-without-evidence
  / NaN / single-witness claims; still not independent
  clean-checkout qualification (RD-011B/RD-012, P11). This
  worker's same-checkout test does **not** close C09.
- **C05 simulation+measurement audit — PARTIAL.** ngspice-42 RC
  known-answer <1%, .include refused, inflated SNDR caught; GF180
  PDK decks BLOCKED in adapter, no PSS/Pnoise/MC harness there,
  CHOPPED_NOISE_BLOCKED stands. T3 MC evidence comes from mission
  scripts, not the adapter.

## Physical ledger corrected (`physical_ledger_corrected.json`)
- **Stale statement corrected:** autonomy016/physical said core1.25
  "MC NOT run … MC FAIL expected". MC **was run** in
  autonomy016/circuit (paired seeds 101–111, n=11, 23/24 rc0):
  ff125 mean −437.44 µV σ92.45, |mean|+3σ=**714.79 FAIL**,
  max 572.86; ff−40 481.93 pass-screen thin; span −629.93±7.48 µV.
  Measured FAIL supersedes expected FAIL; σ≤25 µV was pre-MC budget.
  (Worker2's `chopper/PHYSICAL_LEDGER_CORRECTION.md` agrees.)
- **AFE starting point:** headline **428.967k µm²**, Option C
  usable 420.75k, margin **−8.217k = 8,217 µm² shortfall, FAIL**,
  no fit claim. core1.25 scenarios worsen to −11.382k (×3 gate)
  … −33.933k (×6 layout+routing); not adopted.
- **Cell vs signoff kept separate:** ws_cascode_2row Magic DRC 0/0,
  netgen LVS unique 6/6, cap-PEX **271.336 fF** (13 caps, 0 R,
  CAP_ONLY_FRESH). That is **not** foundry DRC (KLayout
  TOOL_BLOCKED), **not** full RC PEX (R-PEX NOT rerun), **not**
  AFE fit (AFE assembly UNDRAWN), EM/IR/DFM NOT_RUN, routing
  259 iter4 / freeze unsigned unchanged.

## Blockers
`blocker_register.json`: **12 parents open / 0 retired** (P01–P12
per autonomy015 blocker_engine). No closure evidence produced by
this worker; PGA demod/chopped-noise blocked retained.

## Tests created and run
- `clean_checkout_integration_test.py` — fresh subprocess
  (PYTHONDONTWRITEBYTECODE, cwd=/tmp), imports
  mission017/controller+chopper if present else autonomy016
  fallback, records every failure in
  `integration_test_results.json`. At run time: chopper modules
  IMPORT_OK (consistency_test, replay_verify), controller absent
  → ABSENT_FALLBACK finding + autonomy016 controller/harness
  import + smoke VERIFIED_PASS + NaN control PASS.
  **12 checks, 0 failures, PASS_WITH_FINDINGS.** Coordinator
  should rerun after controller worker lands.
- `test_integration017.py` — unittest suite (heads, capability
  not inflated, ledger arithmetic + stale correction, 12 blockers,
  clean-checkout script, manifest). See run output in coordinator
  handoff; `generate_manifest.py` writes/verifies MANIFEST.sha256.

## Files
heads_verification.json, capability_audit.json,
physical_ledger_corrected.json, blocker_register.json,
clean_checkout_integration_test.py, integration_test_results.json,
generate_manifest.py, test_integration017.py, REPORT.md,
MANIFEST.sha256 — all in mission017/integration/.
