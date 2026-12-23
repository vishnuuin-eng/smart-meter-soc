# AUTONOMY-015 AEIC workstream (child A)

Capability audit + agents12 + blocker-closure engine + learning.
Baseline smart `5acd17f` / AEIC `9b44be7`; 12 blockers open / 0
retired; Sprint12 active, SMIC180 MVP unchanged; production NOT
approved; reserved gates untouched. No push, no ZIP (per task).
013/014 code is reused by import (`_reuse.py`), not copied.

## Modules

- `capability_audit.py` — 12 capabilities (C01–C12) mapped to the
  existing 10 agents, graded verified/partial/insufficient/missing/
  blocked before and after 015, with evidence, gap, strengthening,
  and remaining limit per capability. `validate()` machine-checks
  the matrix (12 caps, all 10 agents mapped, no missing→verified
  jump). Before: 3 verified / 6 partial / 2 insufficient / 1 missing.
  After 015: 3 verified / 9 partial (screens are partial, honestly).
- `agents12.py` — registry: 10 existing agents + `11_topology_screen`
  + `12_layout_feasibility`, plus the engines below.
- `topology.py` (C02) — headroom-stack/swing/power-proxy/excursion-
  rating feasibility screen over declared topologies; hard-failed,
  ideal-element, and unknown-rating-excursion candidates excluded;
  survivors ranked by reusing 013 ArchitectureRankingAgent.
- `layout_feasibility.py` (C06) — shelf packing of W×H cells into a
  W×H keepout with guard + rotation, independent overlap/bounds
  check, 013 area/unproven ledger reused. Packing screen ≠ layout/
  DRC/LVS. Missing dimensions abstain.
- `recovery_planner.py` (C07) — bounded multi-step recovery plans
  over 014 `recovery.classify/decide`: distinct strategy changes,
  per-step sim budget, stop criteria, reserved-gate contexts
  escalate with zero executable steps.
- `qualification.py` (C09) — claim audit layering 013 seeded
  controls + claim-kind checks, 014 fidelity ceiling, ≥2-producer
  independence for verified claims, optional 014 knowledge citation
  check. Own seeded controls: 3/3 defect caught, 2/2 clean passed.
- `blocker_engine.py` (C12) — the 12 parent blockers P01–P12
  (titles/severities from autonomy014 BLOCKER_REGISTER) as
  machine-readable closure gates: acceptance criteria (field,
  comparator, threshold, min fidelity tier, min independent
  producers), dependencies, sim budgets, owner gates. Closure
  without sufficient evidence is REFUSED with named reasons;
  reopen cascades to closed dependents; hash-chained audit;
  snapshot-hash-verified persistence (tampered register refused).
  Thresholds are the mission record's (500 µV, 85 dB @20 mV, 50 mV,
  20 µs, 10% FW reserve) — none relaxed. Initial state 12 OPEN /
  0 CLOSED; the engine retires nothing by itself.
- `learning.py` (C10) — persistent hash-verified experiment store,
  context-conditioned UCB strategy ranking, OOD abstention,
  historical seed outcomes (013/014 record) kept separate from a
  labelled synthetic held-out benchmark.
- `orchestration_planner.py` (C11) — task-graph planning over the
  blocker engine: topological order, critical path, ready set,
  budget check, owner/reserved tasks BLOCKED_OWNER (never
  scheduled), failure replanning via recovery_planner. Execution
  remains 014's orchestrator.
- `run_demo.py` — deterministic evidence run →
  `evidence/results.json`, `evidence/blocker_register015.json`,
  `evidence/capability_matrix.json`.

## Evidence (this run)

- Tests: `python3 -m unittest test_autonomy015` → **35/35 OK**.
  Regressions: autonomy013 **56/56 OK**, autonomy014 **39/39 OK**.
- Blocker negative controls (demo + tests): empty evidence for all
  12, wrong/unknown tier, below-threshold value, single witness
  where 2 required, owner gate without approval, dependency open,
  over-budget, double-close, reopen without evidence, tampered
  register file — all REFUSED; counts stay 12 open / 0 retired.
  Positive path tested: P10→P03→P04 close in dependency order,
  reopening P10 cascades to P03/P04.
- Learning held-out (labelled synthetic, 720 episodes, 468 train /
  252 held out, 6 contexts): ranker top-1 **1.000**, context-blind
  baseline **0.333**, mean regret 0.000 vs 0.367, OOD context
  ABSTAIN. Verdict PASS_IN_DISTRIBUTION for the ranking mechanism
  only.
- Demo screens retain FAILs: layout screen FAIL (cells overflow
  1650×200 µm keepout at 10% guard; 30.1% unproven geometry);
  topology screen excludes over-stacked and ideal-element
  candidates, 1/3 survives; orchestration ready_now = [P08] only
  (everything else waits on owner-gated dependencies), critical
  path P02→P01→P12 (288 sims budget).

## Honest limits

- No new transistor/layout evidence; product FAILs and all 12
  blockers stand. Screens are partial capability, not verified.
- Blocker engine enforces evidence shape/tier/independence/
  arithmetic; it cannot judge whether a supplied measurement is
  true — qualification + owner gates remain.
- C03 device characterisation not strengthened in 015 (Avt/flicker/
  rating still UNKNOWN); C04 has no closed-loop ngspice sizing;
  C05 adapter still cannot run PDK decks (.include refused);
  C09 still not clean-checkout independent qualification.
- Learning is qualified only in-distribution on the synthetic
  benchmark; no general analog-design learning claimed; CPA UNKNOWN.
