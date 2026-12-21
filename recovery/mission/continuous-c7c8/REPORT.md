# C7/C8 + backlog — continuous mission (2026-12-21, offline)

**Verdict: PASS (offline expansion + telemetry design + backlog graphs).
No live budget used (0 ngspice/solver evals), nothing pushed, F5 not
adopted, RD-012 HOLD, thresholds unchanged. Headline CPA: UNKNOWN.**

Files: `holdout_expansion.py`→`holdout_results.json`,
`cpa_telemetry.py`→`cpa_ledger.json`, `IP_BACKLOG.md`,
`SMART_METER_DEPENDENCY_GRAPH.md`, this report, `MANIFEST.sha256`.

## 1. C7 model-defect holdout expansion (code existed; replayed offline)

Source: AEIC `prototypes/mission_day2_model.py` (D2-01…07 corrections)
+ `tests/test_mission_day2_model_defects.py` transcribed ngspice rows
(calibration A/B/C typical only; holdout F1/F2/F4/F5). Re-ran that suite:
**12/12 PASS**. Expansion adds full 21-row PM table, per-candidate/
corner stats, false-accept/reject analysis, headroom all-candidate
table, fence grid, model-only sweeps, LUT holdout group recompute.
Caveat (inherited): F* gm_mcasc is W^0.37-scaled from C, not OP-extracted
— holdout PM numbers carry that assumption; OP-extracted gm is a future
live-budget item, not done here.

| PM error (pred − ngspice) | n | MAE° | bias° | max° |
|---|---|---|---|---|
| calibration (A/B/C typical) | 3 | 0.33 | +0.33 | 0.47 |
| holdout (all other rows) | 18 | 0.85 | −0.04 | 1.80 |
| typical / ss / ff | 7 ea | 0.63 / 0.97 / 0.72 | −0.07 / −0.43 / +0.52 | 1.13 / 1.80 / 1.65 |
| worst candidate F1 / best A | 3 ea | 1.44 / 0.17 | +0.30 / +0.07 | 1.71 / 0.29 |

- Guardband coverage: **21/21 within ±2.0°** (max 1.80°, F2 ss class).
  Guardband is adequate on this evidence but thin (10% headroom);
  do not shrink it without new holdout rows.
- Acceptance rule (pred − guardband ≥ 28°, spec unchanged):
  **0 false-accepts, 3 false-rejects** (B typical, B ff, F1 ff — all
  ngspice-PASS but model+guardband abstains/rejects). Safe direction:
  model may cost an iteration, it does not certify a failing design
  on this set. F1 ff remains the binding row (ngspice 28.35°).
- Corner headroom (na−nd1, ss/ff from typical): 14/14 within ±50 mV,
  MAE 8.5 mV, max 46 mV. Note F5 rows (519→366/672) pass because the
  offset model is additive; a multiplicative regime change would not
  be caught — flag for regulated-bias model (C1, owner-gated).
- Fence grid: Wmcasc 10/39/401 µm and corners fs/sf/typical_T125 all
  abstain; in-fence inputs never abstain. Temperature is correctly
  outside the fence (no T model) — router must not extrapolate PM to
  T125; ngspice stress rows remain the only T evidence.
- Model-only sweeps (estimated, not measured): PM vs Wmcasc is
  non-monotonic at small W under W^0.37 gm scaling (30.5°@40 µm dip
  30.0°@80, rising to 38.7°@400) — do not use sweep for sizing
  without OP gm; recorded to prevent exactly that misuse.
- LUT holdout recompute (240 records, existing file; nearest-rank p95,
  hence slight diff vs summary interpolation): gm/ID p95 0.50%
  (summary 0.40%), ID 2.59%, gds/ID 5.33%, cgg/W 0.56%. Group split:
  triode/edge gm/ID p95 1.18% vs saturation 0.32%; nfet 0.67% vs
  pfet 0.35%; typical corner worst (0.70%). Implication: router
  margins should use regime-dependent LUT uncertainty (triode rows
  ~3.7× saturation), not a single p95 — proposed C2 wiring detail.

### Holdout plan (next, in priority order; live items need owner budget)
1. OP-extracted gm for F1/F2/F4/F5 (removes W^0.37 assumption) —
   small deck set, owner budget.
2. New geometry holdout: 2–3 unseen (Wfold,Wmcasc) points incl. one
   near PM acceptance boundary + one ss-binding point; pre-register
   predictions before ngspice (blind holdout, no refit).
3. Temperature/VDD holdout rows for PM+headroom (currently abstain):
   characterize or keep abstaining — decide explicitly in C2.
4. Regulated-bias (C1) model equations get their own failing-first
   holdout before any router use; shared-bias consumer list is the
   regression fixture.
5. LUT regime-dependent uncertainty wired into router margins (C2);
   abstention acceptance test = Day1 router-abstain case replayed.

## 2. C7 CPA telemetry design + measured iteration counts

Design (`cpa_telemetry.py`, validator + self-test PASS): per-attempt
event with categories characterization / generation_evals /
verification / human_time / compute_wall / failure_cost /
n_verified_valid; each quantity measured|estimated|illustrative|
unknown with provenance; unknown ⇒ value null + reason, never
zero-filled; headline CPA statable only when all categories are
measured/estimated **and** n_verified_valid > 0 (verified-valid
denominator only, aeic.cpa/1.0). Capture rule going forward: emit the
event at attempt start, append eval/wall counters from the harness
(router telemetry_delta pattern already exists), human time logged by
the operator per checkpoint, failure cost = failed-iteration evals
kept in generation count (not hidden), reuse denominator declared
for characterization amortization.

| Attempt | Measured counts (provenance in cpa_ledger.json) | Outcome |
|---|---|---|
| CP008 Candidate C | LUT char 40,986 pts/95 s; 5 router iterations; 8,277 evaluator calls; 154,066 LUT predict; 174,395 equation evals; 668 s generation wall; A/B/C verify matrix | conditional, ff settling FAIL, n_valid=0 |
| Day1 F5 | 165/200 solver evals (12 ablation+60 router-abstain+5 model+40 shortlist+24 stress+24 Rnb sweep), 35 retired; ~35 min wall; 322 decks on disk incl. diagnostics/verify (not in 165) | preferred research, adoption HOLD, n_valid=0 |
| Day2 shared-bias | 238 cell decks + 800 MC + afe3 OP/comp/tran per report (300 decks on disk incl. extras — discrepancy noted, not reconciled); afe3 tran ~232 s/variant | conditional pass research, n_valid=0 |

**Headline CPA remains UNKNOWN** for every attempt: human_time and
failure_cost unrecorded, Day2 compute wall not totalled, and
n_verified_valid = 0 (no adopted/verified-valid design yet), so CPA
is both unknown-category-blocked and zero-denominator-undefined.
Iteration-count comparisons (8,277 vs 165) are **not** CPA and must
not be quoted as efficiency gains: different tasks, CP008 includes
characterization+5 feedback iterations, Day1 reuses CP008 assets and
excludes verification decks from its 165.

## 3. C8 orchestration note
Dependency graphs + critical paths in the two backlog files below
are the C8 queue input: owner-gated nodes are marked, prep-only nodes
are executable within existing authorization, and no unchanged-gate
re-reporting is required. TASK_QUEUE.json itself not edited here
(parent owns queue state); proposed status deltas: C7 →
done_offline_expansion (live holdout items owner-budget), C8 →
active (graphs delivered), C3/C6 → see backlog priorities.

FAIL/BLOCKED retained: fnoicor=1, 20 mV, Rnb −20% stress, headline
CPA unknown, F5 adoption, flicker architecture/policy, freeze/A0,
KLayout install, standards limits, py3.13, G0, RD-012 HOLD.

## Backlog extension (P1/P3/P4/P5, same offline rules)
- `P1_REGULATED_REPLICA_BIAS_APPROVAL_REQUEST.md` — max 84 evals +
  1 verify matrix, ≤4 h; **NOT approved, request only**.
- `P3_AZ_CDS_CHOPPING_CONTRACTS.md` — AZ/CDS preferred [E],
  branch-chop contingent on ≥~55 dB ripple rejection; A4/A5 gated.
- `P4_AFE_FLOORPLAN_033MM2.md` — 0.31–0.42 mm² [E] vs 0.33 keepout;
  **no fit claim**.
- `P5_REUSABLE_IP_CONTRACTS.md` — switches/comparators/bandgap/
  bias/regulators/amps contracts + reuse rules.
