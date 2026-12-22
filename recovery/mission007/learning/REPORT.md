# Mission 007 workstream C — strong optimizer + learning qualification + cross-family

**Verdict: the learned initializer's saving SURVIVES a strong conventional
baseline on a fresh holdout, with statistical significance, and the
shuffled-label control shows no saving — predeclared promotion criterion
MET, for this task family and distribution only. Economics remain the weak
point: break-even ≈116 tasks (≈164 at the CI low end), worse than Mission
006's ≈89.6 because training cost doubled. Cross-family: the contract +
optimizer sized an unseen differential pair 6/6; the learned model did not
transfer (not attempted) and layout was not attempted (boundary stated).
No production promotion, no git push.**

Claim level: transistor-level ngspice OP on GF180MCU, typical corner.
Sizing-workflow evidence only — not silicon, not production IP, no
noise/flicker claim. Protocol was predeclared in `PROTOCOL.md` before any
Mission 007 run; parameters below are exactly those.

## 1. Design of the test

- Strong optimizer (identical for all methods): DE/rand/1/bin, population
  10, F=0.7, CR=0.9, Latin-hypercube init in log(W)/log(L), then
  Nelder-Mead polish from the DE best point with the remaining budget
  (`code/optimizer.py`, dimension-agnostic). Cap **40 evals/run**, early
  stop at first feasible. Penalty, bounds, acceptance, ridge+fence model:
  Mission 006 code reused unchanged.
- Methods differ ONLY in population member 0: nominal (strong baseline) vs
  learned prediction vs shuffled-label prediction. Members 1–9 are the
  identical LHS population per (task, replicate) — common random numbers.
- Training: 36 fresh seen tasks (seed 7007), labelled by the strong
  optimizer at cap 60 with no early stop (32/36 labels feasible).
  Learned + shuffled models frozen before holdout generation
  (learned freeze hash `d808f711…a9ca9`, train-manifest `b57a7007…85bd`).
- Holdout: 30 fresh tasks (seed 77007; 20 interpolation, 10 extrapolation),
  generated after freeze, disjointness asserted vs seen tasks AND vs the
  Mission 006 holdout. 2 optimizer replicates/task → 60 paired runs/method.
- Primary endpoint (predeclared): evals-to-first-feasible censored at cap
  40. Acceptance: fresh ngspice eval + `contracts.accept`, independent of
  search penalty and model. Total simulator evals, all phases counted:
  **7,269** (seen gen 36, training solves 2,109, holdout gen 30, holdout
  solves+acceptance 4,601, controls 1, cross-family 492; remainder is the
  single-device total 6,777 incl. control).

## 2. Results (equal budget, paired)

| method | pass (of 60 runs) | mean censored cost | median | first-query feasible | queries total |
|---|---|---|---|---|---|
| strong baseline (DE+NM) | 32/60 (53%) | 31.35 | 40 | 0 | 1,881 |
| **learned init + same DE+NM** | **49/60 (82%)** | **12.87** | **1** | **36** | **772** |
| shuffled-label control | 29/60 (48%) | 31.08 | 40 | 0 | 1,865 |

- Paired saving, learned vs strong baseline: **mean 18.48 evals/run,
  95% CI [13.07, 24.0]** (cluster bootstrap over 30 tasks, 10,000
  resamples); median saving 17; Wilcoxon signed-rank p = 5.2e-8;
  pass/fail discordant 17 win / 0 lose, exact McNemar p = 1.5e-5.
  Saving positive in 38/60 pairs, zero in 22, negative in 0.
- Shuffled control: mean saving 0.27 evals, 95% CI [−1.38, 1.87],
  Wilcoxon p = 0.53, McNemar p = 0.45 — indistinguishable from baseline,
  as required. The gain is the learned mapping, not "any non-nominal start".
- Where the gain lives: interpolation. Learned abstained on 9/10
  extrapolation tasks (18/60 runs; fallback runs are query-identical to
  baseline). Non-abstained subset: learned 40/42 pass vs baseline 23/42 on
  the same pairs. Extrapolation overall: learned 11/20 vs baseline 10/20 —
  **no extrapolation claim**. The fence, not the regression, is the limit.
- First-query feasible 36/60 runs (36/42 non-abstained): with 36 training
  tasks and strong-optimizer labels, the ridge prediction itself usually
  lands feasible on interpolation tasks; DE+NM then mostly confirms.
- Area (descriptive only, different feasible subsets): mean final area
  65.7 µm² learned vs 99.2 µm² baseline vs 104.4 µm² shuffled. No area
  claim is made from this.
- Must-fail controls all pass: shrunk-W rejected on Id; NaN and
  out-of-bounds sizings rejected at the boundary.

### Honest limits

- **The strong baseline is still not strong in absolute terms at cap 40:**
  53% pass. DE with population 10 spends 10 evals on the initial
  population and gets ~2 generations before the NM polish; the feasible
  region (Id ±5% with gm/Id and Rout floors) is narrow. The result shows
  the initializer beats *this* competent-but-budget-limited baseline at
  *this* cap. At a much larger cap the baseline pass rate would rise and
  the per-task saving would shrink toward the first-query effect; that
  sensitivity was not tested and testing it on this holdout now would be
  post-hoc — it needs a predeclared cap sweep on a fresh holdout.
- **Economics:** training cost fully counted = 2,145 sim evals
  (36 generation + 2,109 solves). Break-even = 2,145 / 18.48 ≈ **116
  tasks** at the point estimate, ≈164 tasks at the CI low end — worse
  than Mission 006's ≈89.6 despite a larger saving, because training
  doubled (36 tasks × cap 60 vs 18 × cap 36). Simulator evals only;
  human/failure/integration cost excluded, so full cost per valid design
  remains **UNKNOWN**. Learning pays only if ≥~10² similar tasks are
  actually run.
- Single device family, typical corner, OP metrics only; no mismatch,
  layout, or noise. Promotion scope is exactly: initializer + fence for
  this family/distribution, inside the existing contract. Not production
  adoption, not a spec change, no reserved gate touched.

## 3. Cross-family: unseen differential pair

Same contract shape, same `strong_optimize`, independent acceptance from
raw OP metrics (`code/diffpair.py`): NMOS input pair + PMOS current-mirror
load + NMOS tail device (W_tail=20 µm, L_tail=1 µm fixed), VDD=3.3 V,
Vcm=1.65 V, 27 °C, typical. Variables (log W_in, log L_in, log W_p,
log L_p, Vb_tail). Specs: tail current ±10%, gm floor, Rout =
1/(gds_n+gds_p) floor, Vout ∈ [1.0, 2.6] V, ≥0.10 V saturation margin on
every device. 6 unseen tasks (seed 66007, feasible by construction with
slack), cap 150 evals/task, nominal member-0 start, no learned model.

**Result: 6/6 acceptance-passed** (fresh OP eval), evals-to-first-feasible
51–116 (mean 80). Final points: Id_total 42.7–114.6 µA on target,
gm 0.218–0.527 mS, Rout 462–1,523 kΩ, Vout 1.16–2.26 V, min saturation
margin 0.33–0.48 V (full records in `results.json`). Must-fail control
(W_in ×0.4) rejected on gm, as designed. Cross-family sim evals: 492
including task generation, acceptance and control.

Boundaries, stated plainly: the **learned model was not transferred** (it
is single-device-family-specific; a diff-pair initializer would need its
own training set and qualification). **Layout was not attempted** — no
diff-pair layout generator is readily reusable from the Mission 003/004
mirror primitives without new generator work, so no DRC/LVS/PEX claim.
What transferred is the contract + optimizer + acceptance discipline,
which is the reusable asset; per-family models remain per-family.

## 4. Files

- `PROTOCOL.md` — predeclared protocol, written before running.
- `code/optimizer.py` — DE+NM strong optimizer (bounded, budget-hard,
  common-random-number pairing support).
- `code/diffpair.py` — cross-family evaluator/acceptance/penalty/tasks.
- `code/run_experiment.py` — full experiment; imports Mission 006
  contracts/evaluator/workflow read-only. Reproduce:
  `python3 code/run_experiment.py` (7,269 ngspice evals; 1,126 s wall
  here under shared-CPU contention with other workstreams).
- `tests/test_optimizer.py` — 7 tests, all pass (analytic mock, labelled;
  budget/init/pairing/determinism behaviour only).
- `results.json` — freeze hashes, per-run records, paired statistics,
  amortisation, controls, cross-family records. `run.log` — summary print.

## 5. Recommended next steps (routine unless marked owner)

1. Predeclared budget-cap sensitivity (e.g. cap 20/40/80/160) on a fresh
   holdout seed, to find where the strong baseline catches up and what the
   saving is worth at production-realistic budgets.
2. Cheaper training: label with early stop or smaller cap / fewer seen
   tasks and measure the saving-vs-training-cost frontier — break-even,
   not saving, is the binding number.
3. Widen fence / training coverage for extrapolation on seen data only,
   re-qualify on a new holdout (abstention on 9/10 extrapolation tasks is
   the largest single loss).
4. Diff-pair initializer training set + qualification if cross-family
   learning is wanted; diff-pair layout generator as separate work.
   Production adoption of any of this remains an owner decision.
