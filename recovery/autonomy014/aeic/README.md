# AUTONOMY-014 AEIC workstream

Builds on AUTONOMY-013 (`../autonomy013/aeic/{agents,constraint_engine,
adapter}.py`, read and reused, not copied): the 10 Level-1 agents now
run inside a resumable orchestrator exchanging typed immutable
artifacts, with a real Level-2 ngspice adapter, a failure-recovery
engine, a status-disciplined knowledge store, multi-fidelity tiers,
and machine-checkable gates A–J. Production NOT approved; reserved
gates (POR42, Phase B, screen14, foundry send, freeze, tapeout, spec
relaxation) untouched. No push was made for this workstream.

## Modules

- `artifacts.py` — typed artifacts (kind/schema/producer/parents),
  content-hash ids over canonical JSON (no timestamps, no dict-order
  dependence), deep-frozen payloads, NaN rejected (UNKNOWN = None),
  bounded store, no update/delete API.
- `orchestrator.py` — DAG state machine
  PENDING→READY→RUNNING→SUCCEEDED/FAILED/ABSTAINED, BLOCKED with
  reason when required upstream evidence is absent, INTERRUPTED on
  interrupt; append-only hash-chained `records.jsonl` (edit/delete/
  reorder breaks verification); atomic checkpoints; resume verifies
  snapshot hash + record chain before trusting either, skips terminal
  nodes (idempotency key = hash(agent, inputs, parents));
  deterministic `replay()` re-runs from declared inputs and compares
  artifact ids; bounds on steps/artifacts/record bytes stop the run
  as BOUND_EXCEEDED. Inputs are canonicalized at node construction —
  a real bug found by gate C: caller dict insertion order leaked into
  the diagnosis agent's evidence list and made resumed ≠ reference.
- `ngspice_adapter.py` — Level-2 upgrade: real subprocess
  (`~/workspace/tools/ngspice/bin/ngspice`, ngspice-42 here), no
  shell, timeout + deck/output bounds, deck screening
  (.include/.lib/.control/shell/absolute paths refused),
  convergence/timestep/singular signatures classified with
  measurements voided, `.meas` parsing, deck SHA-256 + tool version
  in every result, missing binary → ABSTAIN. Known-answer RC deck
  cross-checked against 1−exp(−t/RC).
- `recovery.py` — failure classification + one bounded decision:
  identical retry refused, retry needs a named strategy change,
  attempt bound escalates, missing-input/tool-missing/infeasible
  never retry (abstain / BLOCKED / owner gate).
- `knowledge.py` — verified/provisional/hypothesis/rejected with
  transition rules: hypothesis needs a falsification test, verified
  needs ≥2 evidence refs from ≥2 independent producers plus
  applicability limits and invalidation, rejected is terminal and
  uncitable (revival = new entry superseding it), audit catches
  smuggled promotions.
- `fidelity.py` — tiers T0 analytic, T1 LUT screen, T2 sim nominal,
  T3 sim qualified (corners/MC/noise), T4 physical (DRC/LVS/PEX);
  cheapest sufficient tier, escalation when margin is inside the
  tier's stated uncertainty, unavailable tier ABSTAINS (never
  relabelled), claim ceiling check.
- `gates.py` — gates A–J (defined here; no A–J definition existed in
  the recovery tree when this was built):
  A artifact integrity, B 10-agent exchange completeness,
  C interrupt/resume equivalence, D deterministic replay,
  E immutable records (+ tamper negative control), F bounded
  execution, G Level-2 ngspice evidence, H failure recovery
  (+ identical-retry control), I knowledge discipline,
  J fidelity ceiling (+ over-claim control). Missing evidence →
  ABSTAIN, never a silent pass.
- `run_demo.py` — end-to-end evidence run → `evidence/results.json`
  plus the three run directories (resumed/reference/replay).

## Evidence (this run)

- Tests: `python3 -m unittest test_autonomy014` → 39/39 OK;
  AUTONOMY-013 regression 56/56 OK. (pytest not installed here.)
- Demo: interrupt after 4 steps → resume → COMPLETED, 10/10 nodes
  terminal; resumed artifacts identical to uninterrupted reference;
  replay OK (10/10 ids match); gates A–J all PASS.
- ngspice RC known-answer: vout_1tau = 0.631936 (analytic 0.632121),
  vout_3tau = 0.950189 (analytic 0.950213), cross-check OK at 1%.
- Retained product evidence, not laundered: layout FAILED (AFE
  396,200 µm² vs 330,000 µm² keepout), system FAILED (area + FW
  reserve), spec ABSTAINED (flicker/geometry inputs not supplied),
  worst result status FAIL. Orchestrator completion ≠ chip passing.

## Honest limits

- The 10 agents remain Level-1 analytic/screening (013). The ngspice
  deck is a generic-device known-answer proving the adapter; it is
  NOT a GF180 circuit claim. GF180 decks must be supplied by the
  caller with models — the adapter invents no PDK, and its deck
  screening refuses .include/.lib, so PDK decks need a deliberate,
  reviewed allowlist extension before use.
- T3/T4 are policy + abstention only: no corner/MC/noise or
  layout/DRC/LVS evidence is produced here.
- Orchestrator imports the 013 agents from the sibling
  `autonomy013/aeic` directory; moving this folder alone breaks that
  import (by design — reuse, not duplication).
- Knowledge store is in-memory; persistence is via artifacts/records
  if the caller stores them. CPA remains UNKNOWN (no baseline).
