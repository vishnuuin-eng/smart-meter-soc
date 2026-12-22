# Mission 008 slice C — learning qualification: cap sweep + OOD + cheap training

**Verdict: on a fresh holdout, the learned initializer's saving persists at
every cap 20/40/80/160 for interpolation tasks, and the predeclared
cap-40 replication criterion is MET. The strong baseline's pass rate
catches up by cap 80–160, but its cost does not: it still spends ~39
evals/task where the learned start spends 1–7. The cheaper training
variant (early-stop labels) was better than full training on this holdout
on both axes — prediction feasible at first query on 48/48 interpolation
runs and ~43% lower training cost — cutting break-even at cap 40 from
~91 to ~43 tasks. OOD is a clear negative: no saving at any cap, point
estimates negative at cap 80/160; no OOD claim. CPA remains UNKNOWN.
No production promotion, no git push.**

Claim level: transistor-level ngspice OP on GF180MCU, typical corner.
Sizing-workflow evidence only — not silicon, not production IP, no
noise/flicker claim. Protocol predeclared in `PROTOCOL.md` before any
Mission 008 run; no Mission 006/007 holdout was reused for selection
(disjointness vs both asserted in code).

## 1. Design (exactly as predeclared)

- Optimizer: Mission 007 DE/rand/1/bin (pop 10, F=0.7, CR=0.9, LHS) +
  Nelder-Mead polish, DE phase 80% of cap, imported read-only. Because
  the DE/NM split depends on cap, truncating one cap-160 run would not
  reproduce cap-20/40/80 runs (unit-tested divergence), so **each cap was
  run separately**. A deterministic objective cache shared within each
  (task, replicate) across methods/caps saved re-simulation only:
  21,233 cache hits, 10,166 ngspice calls actually spent vs 28,568
  holdout queries counted in full (plus 1,152 fresh acceptance evals).
  Query sequences/endpoints are identical to uncached runs (unit-tested);
  no saving is claimed from the cache.
- Training: 36 fresh seen tasks (seed 81008), strong optimizer cap 60
  no early stop, 35/36 labels feasible, 2,160 queries. Cheap variant:
  same tasks/optimizer/seeds, early stop at first feasible, label =
  first feasible point (35/36 feasible), standalone cost 1,228 queries.
  Shuffled-label control from full labels (seed 87042). All models frozen
  before holdout generation (learned_full `27e4ab07…`, learned_cheap
  `dacf6221…`, shuffled `b11791c3…`; `checkpoint_training.json`).
- Holdout (seed 88008, after freeze): 24 interpolation (primary) +
  12 OOD (Mission 006/007 extrapolation distribution), analysed
  separately, never pooled. 2 replicates/task, common random numbers,
  methods differ only in population member 0. 1,152 runs total.
  Acceptance: fresh ngspice eval + `contracts.accept` per run.
  Wall time 2,222 s (4 workers, shared CPU).

## 2. Interpolation (primary): pass / mean censored cost, 48 runs each

| cap | strong baseline | learned_full | learned_cheap | shuffled |
|---|---|---|---|---|
| 20 | 17/48, 16.94 | 42/48, 3.90 | **48/48, 1.00** | 12/48, 17.29 |
| 40 | 25/48, 30.12 | 43/48, 6.08 | **48/48, 1.00** | 25/48, 30.27 |
| 80 | 46/48, 38.21 | 48/48, 7.21 | **48/48, 1.00** | 48/48, 39.60 |
| 160 | 48/48, 38.65 | 48/48, 7.21 | **48/48, 1.00** | 48/48, 41.21 |

Paired saving vs strong baseline (cluster bootstrap over 24 tasks):

| cap | learned_full saving [95% CI] | Wilcoxon p (Holm) | learned_cheap saving [95% CI] | shuffled saving [95% CI] |
|---|---|---|---|---|
| 20 | 13.04 [10.23, 15.65] | 1.5e-8 (5.6e-8) | 15.94 [13.94, 17.62] | −0.35 [−2.42, 1.40] |
| 40 | 24.04 [19.52, 28.33] | 1.4e-8 (5.6e-8) | 29.12 [25.19, 32.71] | −0.15 [−4.02, 3.25] |
| 80 | 31.00 [24.85, 37.10] | 2.1e-8 (5.6e-8) | 37.21 [31.27, 43.08] | −1.40 [−7.15, 4.33] |
| 160 | 31.44 [24.90, 38.19] | 2.1e-8 (5.6e-8) | 37.65 [31.44, 44.00] | −2.56 [−8.79, 3.54] |

- Cap-40 replication: CI excludes 0 and shuffled (−0.15) < learned
  (24.04) — **criterion met**, consistent with Mission 007 (18.48 saving
  at cap 40 on its holdout; this fresh holdout gives 24.04, CIs overlap
  in spirit, different task draws).
- Where the baseline catches up: pass rate only. By cap 80 baseline
  passes 46/48 and by 160 48/48, but mean cost plateaus at ~38.7 evals
  (median 39) because DE spends its population/generations regardless.
  The saving therefore *grows* with cap until censoring stops binding
  (~cap 80) and then plateaus at ~31 (full) / ~38 (cheap) evals/task.
  At cap 20 the saving is ceiling-limited (max possible ≈19).
- First-query feasible: learned_cheap 48/48 runs (24/24 tasks),
  learned_full 40/48, baseline/shuffled 2/48. The 8 non-first-query
  learned_full runs are exactly where cheap beats full (descriptive
  direct difference: cheap saves a further 2.9/5.1/6.2/6.2 evals/run at
  caps 20/40/80/160, positive in 8 pairs, negative in 0). Plausible
  mechanism, stated as hypothesis not proof: full labels are
  best-penalty points including an area tie-break, i.e. pushed toward a
  corner of the feasible region, while first-feasible labels sit more
  centrally and regress to more robust predictions. Area (descriptive,
  feasible subsets): cap 160 mean 35.8 µm² cheap vs 36.8 full vs 54.2
  baseline — no area claim.
- Shuffled control shows no saving at any cap (all CIs include 0,
  point estimates slightly negative): the gain is the learned mapping.
- Must-fail controls pass: shrunk-W rejected on Id; NaN/out-of-bounds
  rejected at boundary.

## 3. OOD (separate stratum, 24 runs each): no benefit

| cap | baseline pass/cost | learned_full | learned_cheap | shuffled | learned_full saving [95% CI] |
|---|---|---|---|---|---|
| 20 | 4/24, 19.50 | 3/24, 19.54 | 3/24, 19.54 | 3/24, 19.54 | −0.04 [−0.12, 0.00] |
| 40 | 9/24, 36.12 | 12/24, 35.08 | 9/24, 35.96 | 12/24, 35.58 | +1.04 [−0.71, 3.42] |
| 80 | 22/24, 46.71 | 22/24, 50.50 | 22/24, 48.42 | 23/24, 49.71 | −3.79 [−10.83, 2.62] |
| 160 | 24/24, 48.04 | 24/24, 58.75 | 24/24, 53.12 | 24/24, 52.83 | −10.71 [−22.96, 0.25] |

The fence abstained on only 5/12 OOD tasks (10/24 runs); on the 14
non-abstained runs predictions were actively harmful at high caps
(descriptive mean saving −18.4 evals at cap 160 for full, −8.7 cheap;
shuffled similarly negative, so a bad member-0 point hurts DE generally,
not specifically the learned one). All OOD CIs include 0 and pass rates
equalise by cap 160, so the honest statement is: **no OOD saving, with
evidence of harm from non-abstained OOD predictions; the current fence
is too permissive for this OOD distribution.** Tightening the fence
using this OOD set would be tuning on holdout — any fence change needs
seen-data justification plus a new holdout.

## 4. Amortisation (interpolation; simulator queries only)

Training cost (query-equivalent, incl. task generation): full 2,196,
cheap 1,264. Break-even tasks (one run/task) at point estimate
[at CI low end]:

| cap | learned_full | learned_cheap |
|---|---|---|
| 20 | 168 [215] | 79 [91] |
| 40 | 91 [112] | 43 [50] |
| 80 | 71 [88] | 34 [40] |
| 160 | 70 [88] | 34 [40] |

Cheap training roughly halves break-even at every cap, through both
lower cost and larger saving on this holdout. Learning still only pays
if tens of similar interpolation tasks are actually run; at cap 20 with
full training it needs ~10². Human/integration/failure cost excluded —
**full cost per valid design (CPA) remains UNKNOWN**, not measurable
from this experiment.

## 5. Honest limits

- One device family, typical corner, OP metrics only; no mismatch,
  layout, or noise. Interpolation distribution only for the positive
  claim; OOD negative as above.
- No shuffled-cheap control (predeclared limitation): cheap's attribution
  rests on the full shuffled control plus cheap ≥ full on identical
  pairs; a shuffled-cheap arm would close this in a future holdout.
- Cheap-beats-full is one fresh holdout (24 tasks); the first-query
  48/48 should not be quoted as a guaranteed rate. The mechanism
  (central vs corner labels) is a hypothesis to test, e.g. label =
  first-feasible vs best-penalty on another seed.
- Saving plateau ~31–38 evals is partly an artefact of this optimizer's
  fixed DE population spend; a baseline that early-stops DE adaptively
  or uses a smaller population at high caps would narrow it. That is a
  different baseline, needing its own predeclared comparison.
- Break-even assumes future tasks are interpolation-like and one run
  each; OOD-heavy workloads would not break even at these numbers.

## 6. Files

- `PROTOCOL.md` — predeclared protocol (incl. truncation-validity note).
- `code/run_experiment.py` — experiment; imports Mission 006
  contracts/evaluator/workflow and Mission 007 optimizer read-only.
  Reproduce: `python3 code/run_experiment.py` (10,166 ngspice calls
  spent; 2,222 s wall here).
- `tests/test_caps.py` — 6 tests, all pass (analytic mock, labelled;
  budget per cap, truncation divergence, cache equivalence, cheap-label
  equivalence, Holm/McNemar).
- `results.json` — freeze hashes, per-run records (1,152), paired
  statistics per stratum/cap, amortisation, controls.
  `checkpoint_training.json` — freeze evidence written before holdout
  generation. `run.log` — summary print.

## 7. Recommended next steps (routine unless marked owner)

1. Adopt early-stop (cheap) labelling as the default training recipe for
   this family in future qualifications, with a shuffled-cheap control
   arm next holdout; test the central-vs-corner label hypothesis.
2. Fence tightening justified on seen data only (e.g. abstain outside
   training box, no 25% allowance), re-qualified on a new OOD holdout —
   current fence lets harmful OOD predictions through.
3. Adaptive/small-population strong baseline at high caps to check how
   much of the ~31–38 eval plateau survives a cost-aware baseline.
4. Production adoption of any of this remains an owner decision.
