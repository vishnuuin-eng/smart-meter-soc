# MISSION002 workstream D — AEIC loop demo + knowledge

Verdict: **CONDITIONAL_PASS (demo mechanics).** Typed 17-agent registry and a
full closed loop executed end-to-end with ngspice; final candidate is
`RESEARCH_CANDIDATE_NOT_PROMOTABLE` because DRC/LVS/PEX are honestly
`NOT_RUN_NO_PDK_DECK`. No push; AEIC repo read-only, untouched (portable copy
staged in `aeic_portable/` only). Generic Level-1 model — **not GF180MCU/PDK,
not silicon prediction.**

## 1. Typed agent registry (`aeic_loop/agents.py` + `registry.json`)
All 17 agents (chief, architecture, research, analog, device, opt, sim,
verify, failure, layout, physver, digital, system, infra, knowledge, audit,
learning) transformed from free-text IO to contracts: typed inputs/outputs
(name/type/unit/required), `depends_on` (validated acyclic), authorization
scope as an **allowlist** (anything unlisted, and every reserved gate —
production adoption, freeze signing, A0, spec change/relaxation, foundry
send, paid expenditure, tool install, push, tapeout, compliance claim,
RD-012, G0 — returns `OWNER_APPROVAL_REQUIRED` with zero spend), budget
(max live sims/wall/candidates, carryover forbidden), evidence required,
failure modes, validation rules, checkpoint artifact, declared tests.
`registry.json` is generated from code; a test asserts JSON == code (no drift).

## 2. Closed loop (`aeic_loop/loop.py`, `artifacts/loop_trace.json`)
Circuit: NMOS simple current mirror, Iref=Iout=100 µA, Vout=1.65 V, train
tol ±2%, holdout tol ±2.5%, Rout ≥500 kΩ, Vov ≤0.30 V [P demo spec].
17 stages: requirements → architecture (cascode/Wilson rejected with reasons)
→ equations → gm/ID characterization LUT → initial sizing → ngspice →
diagnosis → optimization → holdout regression → re-optimization → ngspice →
independent verify → layout geometry → DRC/LVS status → PEX status →
promotion gate → knowledge.

Measured results [M ngspice-42, generic model P]:
- Initial W=25 µm/L=1 µm: Iout 104.61 µA (**+4.61% FAIL**), Rout 191 kΩ
  (**FAIL**). Diagnosis: λ_eff too large at short L. Failure recorded first.
- Optimization round 1 (train only, holdout hidden, 48 candidates):
  W=75/L=3, area 225 µm², train PASS — **holdout FAIL**
  (mismatch-minus +2.59% > 2.5%; λ+20% Rout 491 kΩ < 500). Promotion blocked;
  failure recorded. This is the holdout doing its job.
- Round 2 (holdout disclosed → regression set): **W=64 µm/L=4 µm**,
  area 256 µm²/device, Vov 0.249 V, analytic Iout 101.12 µA (+1.12%),
  Rout 791 kΩ; ngspice Iout 101.116 µA, Rout 807 kΩ — analytic/ngspice agree
  because they share the same generic equations (stated, not a silicon claim).
  Fresh holdout (unseen mismatch/λ/kp combos) PASS.
- Independent verification: re-parsed raw ngspice log with different
  extraction points, tolerance stated up front (Iout 1 µA, Rout 20%): PASS;
  tampered claim correctly FAILs (tested).
- Layout: ABBA common-centroid toy geometry, bbox in `artifacts/layout.json`,
  toy spacing PASS. **DRC/LVS/PEX: NOT_RUN_NO_PDK_DECK** — toy check is not DRC.
- Promotion gate: BLOCKED solely by the three NOT_RUN physver statuses.
  Sim budget: cap 4, spent 2, unspent 2 expires (no carryover).

## 3. Knowledge (`aeic_loop/knowledge.py`, `artifacts/knowledge/`)
Schema `aeic-knowledge/v1` (id/kind/title/body/source/evidence label/status/
tags/created_by; superseded retained, never deleted; [U] cannot support PASS;
failure DB append-only). Failure DB (`failure_db.jsonl`, 2 failed records from
this loop) plus equation/LUT/topology/layout-pattern indexes
(`indexes.json` + per-kind files), query with status filtering.
Holdout regression (`aeic_loop/promotion.py`) prevents promotion on train-pass/
holdout-fail, on independent-verify FAIL, and on any NOT_RUN physver — all tested,
including the hypothetical all-PASS path that would promote.

## 4. Tests / artifacts
`tests/test_aeic_loop.py` — 12 tests (registry/acyclicity/JSON-drift, reserved
gates, budget, analytic math, LUT abstention, holdout promotion blocking,
layout honesty, knowledge schema/indexes, failure DB, tamper detection,
end-to-end loop, manifest). Run: `python3 run_demo.py && python3 tests/test_aeic_loop.py`.
`MANIFEST.sha256` covers the tree. `aeic_portable/` is the staged copy for the
AEIC repo; copying/pushing it there needs parent/owner action.

## Limits / next
Generic square-law + λ(L) + Pelgrom assumptions are [P]; real value requires
re-running this loop against GF180MCU models/decks (DRC/LVS/PEX then become
runnable and promotion meaningful), Monte Carlo instead of deterministic
mismatch stress, and wiring agent dispatch to the real mission ledgers.
None of that was in scope or spent here.
