# Mission 008 slice C — PREDECLARED protocol (written before any Mission 008 run)

Question: at which budget caps does the learned initializer still save
evaluations against the Mission 007 strong DE+NM baseline, on a **fresh**
holdout, and does a cheaper training variant improve break-even?
Mission 007 context (not reused for selection): cap 40, baseline 32/60,
learned 49/60, shuffled 29/60, mean saving 18.48 evals, Wilcoxon
p=5.2e-8, interpolation-driven, break-even ~116 tasks. No Mission 006/007
holdout task, label, or result is used to choose anything below except
the predeclared design constants copied from Mission 007 and a
disjointness check. Any change after running = new holdout.

## Why caps are separate runs (truncation validity)

The Mission 007 optimizer allocates DE phase = 80% of cap, then
Nelder-Mead. A cap-160 run (DE to 128) truncated at 20/40/80 is therefore
NOT the run a cap-20/40/80 optimizer would make (DE to 16/32/64, then NM).
Truncation of one long run is invalid for this schedule and is not used.
Each cap is run separately with the exact Mission 007 optimizer
(`mission007/learning/code/optimizer.py`, imported read-only):
DE/rand/1/bin pop 10, F=0.7, CR=0.9, LHS init in log(W)/log(L),
DE caps 16/32/64/128 for caps 20/40/80/160, NM polish with remainder,
early stop at first feasible, duplicate queries count against cap.

Compute-only cache: the objective is a deterministic function of
(task, x). Within a (task, replicate) unit, objective results are cached
across methods and caps so identical points are not re-simulated. This
cannot change any query sequence, endpoint, or verdict versus uncached
runs (unit-tested with a counting mock); every query still counts in
full toward its cap and toward all cost/amortisation accounting.
Actual ngspice calls spent are reported separately from query-equivalent
cost, and no saving is claimed from the cache. Acceptance uses one
fresh (uncached) ngspice eval per run + `contracts.accept`.

## Fixed design

- Task family, bounds, penalty, acceptance, ridge+fence model: Mission 006
  `workflow_smart/code` reused unchanged. ngspice OP, GF180MCU
  `nfet_03v3`, typical corner. No noise claim.
- Training (full): 36 fresh seen tasks, seed 81008, Mission 006 seen
  distribution, labelled by strong optimizer from nominal member 0,
  cap 60, no early stop, optimizer seeds 81008*100+i (Mission 007 recipe).
- Cheaper training variant (only variant): same 36 seen tasks, same
  optimizer/seeds/cap 60, but early stop at first feasible; label = first
  feasible point, or best-at-60 if none. Because schedule/seed/member 0
  are identical to the full run, this label and its standalone query cost
  (min(evals-to-first-feasible, 60) per task) are read exactly from the
  full run's history — equivalence unit-tested; accounting charges the
  standalone cheap cost, not zero. Same fence (same seen tasks).
  No shuffled-cheap control (stated limitation; negative control is the
  full shuffled model, and the cheap claim is comparative vs baseline/full).
- Shuffled control: full labels permuted, seed 87042, same ridge+fence.
- All three models trained and frozen (hashes recorded) BEFORE holdout
  generation.
- Holdout: fresh seed 88008, generated only after freeze:
  24 interpolation tasks (primary stratum) + 12 OOD tasks (Mission 006/007
  extrapolation distribution: temps -40/110/125 C, Vg 1.30-1.45 V,
  ground-truth W 40-90 um), analysed **separately, never pooled** into
  the primary endpoint. Disjointness asserted vs seen tasks and vs both
  Mission 006 and Mission 007 holdout task sets (read from their
  results.json; feature tuples).
- Runs: 2 replicates/task, replicate seed 98001 + task_index*100 + rep,
  identical across methods and caps (common random numbers; members 1..9
  identical across methods). Methods differ ONLY in population member 0:
  strong_baseline (nominal), learned_full, learned_cheap, shuffled
  (nominal on abstention, recorded). Caps 20/40/80/160 for every
  method/stratum. Total runs: 36 tasks x 2 reps x 4 methods x 4 caps.
- Parallelism: (task, replicate) units may run in up to 4 worker
  processes; seeds/results are order-independent by construction.
- Failure rule: any evaluator exception aborts the experiment and is
  reported; no task replacement, no seed change, no retry-to-pass.

## Endpoints and statistics

- Per cap, per stratum (interpolation primary; OOD separate):
  evals-to-first-feasible censored at cap (never-feasible costs cap),
  acceptance pass rate (fresh eval), first-query feasible, abstentions.
- Paired by (task, replicate) vs strong baseline at same cap:
  mean saving, 95% CI by cluster bootstrap resampling tasks
  (10,000 resamples, seed 99008), Wilcoxon signed-rank, exact McNemar.
  Holm adjustment of Wilcoxon p across the 4 caps for learned_full /
  interpolation (the cap-sweep family); other p-values labelled secondary.
- Predeclared replication criterion (cap 40, interpolation, learned_full):
  bootstrap 95% CI of mean saving excludes 0 AND shuffled mean saving <
  learned mean saving (Mission 007 criterion). Cap-sweep conclusion is
  descriptive per cap from CIs; no cap is selected post hoc as "the" cap.
- OOD: same statistics reported separately; abstained pairs are
  query-identical to baseline by construction (saving 0) and the
  non-abstained subset is descriptive only. No OOD claim unless its own
  CI excludes 0 with shuffled not comparable.
- Amortisation per cap (interpolation): break-even tasks =
  training query-equivalent cost (task generation + labelling queries)
  / mean saving at that cap, at point estimate and CI low end, for full
  and cheap training. Simulator queries only; human/integration/failure
  cost excluded, so full cost per valid design (CPA) remains UNKNOWN
  unless separately measurable — it is not measured here.
- Must-fail controls: shrunk-W candidate rejected; NaN / out-of-bounds
  rejected at boundary.
- No git push, no production promotion, no reserved gate, no spec change.
