# Mission 007 workstream C — PREDECLARED protocol (written before any Mission 007 run)

Question: does the Mission 006 learned initializer still save simulator
evaluations when the conventional baseline is a **strong** optimizer, on a
**fresh** holdout, against a shuffled-label negative control, at equal budget?

## Fixed before running (no tuning on holdout; any change = new holdout)

- Task family, bounds, penalty, acceptance, ridge+fence learned model:
  reused unchanged from Mission 006 `workflow_smart/code`
  (`contracts.py`, `evaluator_ngspice.py`, `workflow.py`). Evaluator:
  ngspice OP, GF180MCU `nfet_03v3`, typical corner. No noise claim.
- Strong optimizer (all three methods, identical): differential evolution
  DE/rand/1/bin in log(W),log(L), population 10, F=0.7, CR=0.9, Latin-hypercube
  initial population, followed by Nelder-Mead polish from the DE best point
  with the remaining budget. Literature-default parameters, not tuned here.
  Budget cap **40 evals/task/run** for every method; DE phase at most 32
  evals (initial pop + generations), NM gets the rest. Early stop at first
  feasible point (acceptance recomputed from raw metrics). Duplicate points
  count as queries, are not re-simulated within a run, no cross-run cache.
- Methods differ ONLY in population member 0:
  (1) strong baseline: member 0 = nominal (W=10 um, L=1 um);
  (2) learned: member 0 = ridge prediction (nominal on abstention, recorded);
  (3) shuffled: member 0 = same ridge trained on permuted labels.
  Members 1..9 are the identical LHS population across methods for a given
  (task, replicate) — common random numbers, paired design.
- Training: 36 fresh seen tasks (seed 7007, Mission 006 seen distribution),
  each labelled by the strong optimizer from nominal, cap 60, NO early stop
  (label = best-penalty point found). Learned + shuffled models trained and
  frozen (hash) BEFORE holdout generation. Shuffled permutation seed 77042.
- Holdout: 30 fresh tasks (seed 77007; 20 interpolation + 10 extrapolation,
  Mission 006 holdout distributions), generated only after freeze.
  Disjointness asserted vs seen tasks AND vs the Mission 006 holdout
  (read from its results.json). 2 optimizer replicates per task
  (replicate seeds derived from 88001), same replicate population across
  methods. Total paired runs: 30 tasks x 2 reps x 3 methods.
- Primary endpoint: evals-to-first-feasible, censored at cap 40
  (never-feasible costs 40). Secondary: acceptance pass rate (fresh ngspice
  eval of final sizing + `contracts.accept`), first-query feasible rate,
  final area on feasible runs (descriptive only, different subsets).
- Statistics: paired by (task, replicate). Mean saving with 95% CI from a
  cluster bootstrap resampling TASKS (10,000 resamples, seed 99001) to
  respect within-task correlation; Wilcoxon signed-rank on paired censored
  costs; exact McNemar on pass/fail. Promotion criterion (predeclared):
  learned beats strong baseline on primary endpoint with bootstrap 95% CI
  excluding 0 AND shuffled does not show a comparable saving. Otherwise
  verdict = no promotion, regardless of point estimate.
- Accounting: every ngspice call counted by phase (seen generation,
  training solves, holdout generation, holdout solves, acceptance evals,
  controls, cross-family). Training cost amortised separately:
  break-even tasks = training evals / mean saving per task (only if saving
  > 0). Human/integration cost excluded => full cost per valid design
  remains UNKNOWN.
- Must-fail controls: shrunk-W candidate rejected; NaN / out-of-bounds
  rejected at boundary (as Mission 006).

## Cross-family (unseen differential pair, same contract shape)

Requirements -> topology (NMOS diff pair + PMOS current-mirror load + NMOS
tail device) -> sizing variables (W_in, L_in, W_p, L_p, Vb_tail; L_tail and
W_tail fixed, documented) -> ngspice OP check (Id_total, gm_in, Vout,
per-device saturation margins, Rout = 1/(gds_n+gds_p)) -> same DE+NM
optimizer, cap 150 evals/task, 6 unseen tasks generated feasible-by-
construction from ground-truth sizings with slack (seed 66007), independent
acceptance from raw OP metrics, must-fail control (shrunk W_in).
The learned model is NOT transferred (it is family-specific); what transfers
is the contract + optimizer + acceptance discipline. Layout: NOT attempted —
no diff-pair layout generator is readily reusable from Mission 003/004
mirror primitives without new generator work; stated as boundary, no claim.
