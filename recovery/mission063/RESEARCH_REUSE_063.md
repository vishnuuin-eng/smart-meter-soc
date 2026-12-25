# Mission063 Batch6 — Research reuse inventory (2026-12-25)

What AEIC research (`~/workspace/analog-ai-research/ai-analog-engineer-research`,
private repo `vishnuuin-eng/ai-analog-engineer-research`) is actually reusable
for the remaining smart-meter closure, and what is not. Local inventory:
28 test files, 28 top-level prototype modules, 268 Python files total.
This is an inventory + reuse map, not new research and not a training claim.

## Reuse now (executed on this chip before, evidence exists)

| Asset | Where | Proven use | Reuse for |
|---|---|---|---|
| Folded-cascode equation registry (36 eqs, CP008: 17 FC eqs added) | `docs/cp008_pilot/FC_EQUATIONS.md`, prototypes | Candidate C generated, beat manual candB on area | OTA/PGA resize iterations (CHOP-COLD, PSRR-FCHOP) |
| GF180 gm/ID LUT, 40,986 pts, holdout p95 0.40% | `prototypes/gmid_lookup.py`, `pygmid_adapter.py` | CP008 sizing pilot | Any GF180 block sizing; regenerate if PDK deck changes |
| Solver router with abstention | `prototypes/rd004/rd005_solver_router.py` | Abstained on F5 settling; ngspice decided | Candidate screening where router must say "unknown" |
| Executable rules R1–R5 (+R9 seed) | AEIC mission code, Mission010/015 | Gates 6/6 known defects, 7/7 negative controls, 0/9 false positives | Pre-sim deck/measurement checks in every batch |
| Closure/blocker discipline | This batch: `closure_controller.py` | Estimate-evidence retirement refused, reserved gates never auto-dispatched | All future missions; replaces ad-hoc register edits |
| Digital regression runner pattern | This batch: `run_digital063.py` | 36 TBs classified explicit vs print-only, bounded caps | RTL freeze candidate regression (ROUTING blocker prerequisite) |

## Reuse with qualification first (exists, not yet trusted here)

- **RD-011B solver qualification**: BLOCKED only on the prescribed
  Python 3.13 + NumPy 2.3.5 + SciPy 1.17.0 rerun on the owner's PC.
  Until then solver outputs are screening aids, ngspice/Verilator decide.
- **Learning/LUT interpolation** (Mission007: 49/60 vs 32/60 baseline,
  in-distribution; Mission008 OOD FAIL retained): reuse only inside the
  characterized envelope, with the OOD failure as a hard boundary.
- **Autonomous agent core** (`prototypes/autonomous/agent_core.py` + test):
  Level-1 decisions proven; Level-4 layout autonomy is the owner's stated
  target, not a current capability — do not dispatch layout closure to it.
- **Papers implemented in Mission046** (SAR offset cal σ24.5 µV, LPF SNDR
  estimate): SAR cal is a screen result; reuse needs MC + layout, and the
  LPF path is conditional on ADC input-type freeze (ADC-KICKBACK).

## Do not reuse / retired claims (kept as negative evidence)

- Multibit 96.9% SNDR claim — retired (measurement defect).
- Standalone chopping as a complete flicker fix — disproved; chopped-noise
  closure is still estimate-only (`SM-P0-FLICKER` FAIL retained).
- B split-contract, auto-zero on integrator, branch-chop/CDS cold —
  all FAILed, do not re-propose without a different mechanism.
- Extraction qualification on the T19/U18/UG19 deck family — UG0-stop
  accepted; revival only via a different deck/measurement proposal.
- Print-only TB values as regression evidence — 9 benches cannot fail;
  eyeballed values are not verdicts (see DIGITAL_REGRESSION_063.md).

## Gaps research does not cover yet

1. Sampled chopped-noise proof (tran-noise) — no qualified method in repo.
2. ADC input kickback / SC-pin noise qualification — needs input-type freeze
   (owner) before a method can be selected.
3. RC-PEX post-layout loop for aux blocks — tooling exists in pieces
   (Mission062 extracted caps), no end-to-end qualified flow.
4. Foundry fnoicor disposition — reserved send; research cannot substitute.

Bottom line: reuse is real but bounded — equations, LUT, router-with-
abstention, rules R1–R5 and now the closure controller. Everything above
the "qualification first" line still needs a measured gate before it can
retire a blocker, which the controller now enforces mechanically.
