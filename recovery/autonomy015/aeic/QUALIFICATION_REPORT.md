# AUTONOMY-015 child A — QUALIFICATION REPORT

Verdict: **CONDITIONAL_PASS (scope)** — capability audit, agents12,
blocker-closure engine and learning built and tested as screens/
engines. Product FAILs retained; **12 blockers open / 0 retired**;
production NOT approved; Sprint12 active, MVP unchanged; reserved
gates (POR42, Phase B, screen14, foundry send, freeze, tapeout,
spec relaxation, KLayout install, RD-012) untouched. No push/ZIP.

Baseline: smart `5acd17f`, AEIC `9b44be7` (per task). Inspected
autonomy013 (agents/constraint/adapter, 56 tests) and autonomy014
(orchestrator/artifacts/ngspice adapter/recovery/knowledge/fidelity/
gates, 39 tests; BLOCKER_REGISTER P01–P12) and re-ran both suites
before and after: **56/56 and 39/39 OK** both times.

## Capability audit (12 capabilities → 10 existing agents)

Machine-readable: `capability_audit.py` + `evidence/
capability_matrix.json`; `validate()` = no defects.

| Grade | Before 015 | After 015 |
|---|---|---|
| verified | 3 (C01 spec/constraints, C08 system budgets, C11 orchestration) | 3 (same) |
| partial | 6 (C02 topology, C03 device char, C04 sizing, C05 sim/audit, C07 recovery, C09 qualification) | 9 (+C06 layout, C10 learning, C12 blocker closure) |
| insufficient | 2 (C06 layout, C10 knowledge/learning) | 0 |
| missing | 1 (C12 blocker closure — static JSON only) | 0 |
| blocked | 0 as capability grade (tool/owner blocks live in P02/P03/P09/P10/P11) | 0 |

Strengthened as executable tested code reusing 013/014:
topology (`topology.py`), recovery (`recovery_planner.py`), layout
(`layout_feasibility.py`), qualification (`qualification.py`),
learning (`learning.py`), orchestration (`orchestration_planner.py`),
blocker closure (`blocker_engine.py`). Not strengthened, stated
plainly: C03 device characterisation (single LUT, Avt/flicker/rating
UNKNOWN), C04 closed-loop sizing, C05 PDK-deck simulation.

## Agents12

10 existing agents reused unchanged + `11_topology_screen` +
`12_layout_feasibility` (`agents12.py` registry, tested unique).

## Blocker-closure engine

12 blockers with criteria/deps/budgets/owner gates; closure refused
without evidence meeting every criterion at/above its fidelity tier
with required producer independence. Negative controls all REFUSED
(tests + demo): empty evidence ×12, unknown tier, below-threshold
(FW reserve 5% vs 10%), single witness, missing owner approval,
open dependency, over-budget, double-close, evidence-free reopen,
tampered snapshot. Positive: P10→P03→P04 dependency-order closure;
reopen of P10 cascades P03/P04; audit hash chain intact;
persistence round-trips. Ready now: P02/P07/P08/P09/P10/P11 by
dependency, but orchestration ready_now = [P08] (rest owner-gated);
critical path P02→P01→P12, 288 sims.

## Learning

Persistent hash-verified experiment store + context UCB ranking +
OOD abstention. Held-out on labelled synthetic benchmark (720
episodes, 468 train / 252 held out): top-1 1.000 vs context-blind
0.333, regret 0.000 vs 0.367, OOD ABSTAIN →
PASS_IN_DISTRIBUTION (mechanism only). Historical seeds (naive WL
scaling falsified, core2x partial, timing falsified, packet
falsified, soft-start preliminary) rank core_wl_x2 first in
mismatch_sigma:chopper. No general learning claim; CPA UNKNOWN.

## Tests

`test_autonomy015.py`: **35/35 OK** (capability 4, topology 3,
layout 4, recovery 4, qualification 3, blocker engine 9, learning
5, orchestration 3). Regressions 013 56/56, 014 39/39.
Demo: `run_demo.py` → `evidence/results.json` (+ register/matrix
JSON); layout screen FAIL retained, topology 1/3 survives.

## Remaining limits / next

Screens ≠ simulation/layout/DRC; engine cannot verify measurement
truth; C03/C04/C05 gaps above; foundry DRC, rating, fnoicor, sensor
freeze, POR42, KLayout remain owner/tool gates (P02/P03/P07/P09/
P10). Next engineering step unchanged from 014: core2x corner
transfer + MC, PGA demod root cause — now closable only through
the blocker engine's evidence gates.
