# Mission 006 slice D — generalized workflow, unseen holdout + smart-meter blockers

**Verdict: CONDITIONAL_PASS for the workflow contract; learned initializer
transfers to unseen variations, but the absolute solver is weak and the
amortised economics are far worse than the Mission 004 in-sample figure.
Smart-meter blockers: all FAILs retained, root causes sharpened, zero new
campaigns, zero spec changes, zero reserved gates touched. No push.**

Claim level: transistor-level ngspice operating point on GF180MCU
`nfet_03v3`, typical corner. This is sizing-workflow evidence only — not
silicon, not production IP, not a noise/flicker result.

## 1. Reusable contracts (`code/contracts.py`)

- `TaskSpec` / `Sizing` / `EvalResult`: immutable, finite-checked at the
  boundary (NaN/inf raise, never silently feasible), sizing bounds are
  part of the contract.
- `Budget`: hard query cap; exceeding it raises `BudgetExhausted`.
  Unspent budget never becomes a new budget.
- `accept()`: independent acceptance recomputed from raw metrics only;
  shares no code path with the search penalty or the learned model, and
  there is no solver "success flag" for it to consult.
- `stable_hash()`: freeze artefacts (training manifest, model) by SHA-256.
- Learned initializer (`code/workflow.py`): ridge regression
  task-features → (log W, log L) with a domain fence — abstains
  (falls back to nominal, recorded) >25% of training range outside the
  training box on log-Id / Vg / temperature; inside-fence-but-outside-box
  predictions are flagged extrapolation.
- Evaluator (`code/evaluator_ngspice.py`): one call = one ngspice process
  = one simulator evaluation, counted, no hidden caching. Metrics
  (id, gm, gds, vdsat, vth) parsed from the BSIM4 OP block.

**Evaluator domain finding (preserved failure):** the first run aborted
when the solver explored W = 110 µm — ngspice: "could not find a valid
modelname". W = 100 µm evaluates cleanly; the contract bound was
tightened to the model bin limit (`W_MAX_UM = 100`), not worked around.

## 2. Unseen-holdout protocol (`code/run_holdout.py`)

Task family: size (W, L) of a GF180 NMOS to hit Id within ±5%, with
gm/Id, Rout = 1/gds, and saturation-margin floors, at given Vg/Vd/temp.
Targets are set from a simulated ground-truth sizing with slack
(feasible by construction); solvers and the model never see that sizing,
and training labels are solver-found, not ground truth.

Order is part of the evidence: (1) 18 seen tasks solved blind
(budget 36/task) → labels; (2) learned model + shuffled-label ablation
trained and **frozen** (learned freeze hash
`f1da84ee…b5186`, train-manifest hash `e6df06b1…7aa`); (3) only then
10 holdout tasks generated from a different seed — 6 interpolation
(unseen temps 0/50/70 °C, unseen combinations), 4 extrapolation
(−40/110/125 °C, Vg 1.30–1.45, larger W) — disjointness from seen
asserted on full task-condition tuples; (4) baseline / learned /
shuffled each get **exactly the same cap (14 queries/task), same local
search, same penalty, same bounds** — only the starting point differs;
(5) acceptance by fresh ngspice eval + `accept()`; (6) must-fail
controls. Total actual simulator evals: **761** (18 seen-generation +
421 training solves + 10 holdout-generation + 311 holdout
solves/acceptance). Rerun reproduced identical hashes and counts
(deterministic).

## 3. Results (equal budget, independent acceptance)

| method | acceptance pass | total queries | mean queries | evals-to-first-feasible (uncensored mean) | censored never-feasible |
|---|---|---|---|---|---|
| baseline (nominal start) | 2/10 | 126 | 12.6 | 7.0 (n=2) | 8 |
| **learned** | **6/10** | **77** | **7.7** | **3.5 (n=6), median 1** | 4 |
| shuffled-label ablation | 2/10 | 118 | 11.8 | 3.0 (n=2) | 8 |

- Paired vs baseline: learned wins 4 discordant tasks, loses 0
  (exact McNemar two-sided p = 0.125 — directionally clean, **not**
  significant at 5% with n = 10; do not over-claim).
- Learned first-query feasible on 4/10 tasks (shuffled 0/10, baseline 0/10).
- Abstention: learned abstained on 3/10 (all extrapolation tasks;
  fallback = baseline, identical outcomes). On the 7 non-abstained
  tasks: learned 5/7 pass vs baseline 1/7, shuffled 1/7 on the same
  subset. The fence is doing real work and is arguably too tight for
  extrapolation — only 1 of 4 extrapolation tasks got a prediction
  (it passed, at query 14, with large area 177 µm²).
- Shuffled ablation ≈ baseline (2/10, p = 1.0): the gain is attributable
  to the learned mapping, not to "any non-nominal start".
- No area claim: feasible-mean area 63.6 µm² (learned) vs 65.7 µm²
  (baseline) is over different task subsets; on the one task both
  passed non-trivially, learned was larger (89.4 vs 81.9 µm²).
- Must-fail controls: shrunk-W (×0.4) candidate rejected on Id;
  NaN and out-of-bounds sizings rejected at the boundary. All pass.

### Honest limits / retained failures

- **Absolute solver weakness:** baseline passes only 2/10 at cap 14, and
  4/18 seen tasks never reached feasibility even at budget 36
  (training labels therefore include infeasible points). Greedy pattern
  search gets stuck; remaining learned failures are Rout-floor misses
  with Id on target (model under-predicts L, search cannot recover
  within cap). The initializer compensates for a weak search; it does
  not make the workflow production-ready. Improving the local search
  (e.g. penalty reweighting, diagonal moves) after seeing this holdout
  would be refitting to the holdout — any such change needs a fresh
  holdout seed to re-qualify.
- **Economics correction:** training cost fully counted = 439 simulator
  evals; saving = 4.9 evals/task (censored-at-cap accounting);
  **break-even ≈ 89.6 tasks**, not the ~4.9 tasks of the Mission 004
  in-sample LUT comparison. That earlier figure did not carry full
  training cost against unseen-task savings; this one does, and it is
  the number to cite. Full cost per valid design remains **UNKNOWN**
  (human/failure/integration cost excluded).
- Single device family, single corner (typical), OP metrics only;
  no mismatch, no layout, no noise. Generalization across circuit
  families is unproven — the contract is reusable, the model is not.

## 4. Smart-meter blockers (no new campaign, no spec change)

All numbers are previously recorded results (project memory / checkpoint
reports, 2026-12-22) or arithmetic derived from them, labelled derived
in `results.json`. Campaigns run in this slice: **0**. Reserved gates
touched: **none** (POR42, Phase B147, screen14, foundry send, adoption,
freeze/A0 all remain as they were).

- **SM-1 chop-cold — FAIL retained.** Branch-chop/CDS cold error
  3.9–5.4 mV vs 430 µV no-chop control (derived 9.1–12.6× worse).
  Root cause: the chop network trades DC offset for a cold
  swap-settling/charge-injection error larger than the offset removed;
  the passing no-chop control localises the defect to the chop network,
  not the core OTA. Undiscriminated: injection vs settling tail vs
  bias disturbance split. Next: offline decomposition proposal with
  must-fail controls before any live budget; SM-2 decides if chopping
  is needed at all.
- **SM-2 flicker fnoicor=1 — FAIL retained, all candidates.**
  SNDR ~78.5–78.7 dB vs 85 dB (derived shortfall 6.3–6.5 dB ≈
  4.3–4.5× noise-power reduction at fixed signal); closure needs model
  multiplier k ≤ 1.320 (min k_max 1.319582, ss/125 °C). Two causes kept
  separate: model uncertainty (foundry question, pack corrected but
  **unsent** — S1 channel + OWNER_FILL, owner-reserved) vs design
  margin (no demonstrated 6+ dB headroom if worst-case is real).
  This slice's OP evaluator uses the PDK fnoicor default and enters no
  noise result; it is not flicker evidence either way. Keep dual
  fnoicor 0/1 reporting interim (policy A).
- **SM-3 20 mV SNDR — FAIL retained, spec unchanged.** ~70.9 dB,
  ceiling 72.77 dB, vs 85 dB (derived shortfall 14.1 dB; ceiling
  shortfall 12.2 dB). Derived 201 mV vs 20 mV signal-power ratio is
  20.0 dB, so a floor passing at 201 mV (F5 88.11 dB) must fail at
  20 mV unless the floor drops >12 dB — architecture ceiling, not a
  sizing miss; ~1.9 dB is implementation loss below the ceiling.
  Closure needs PGA/OSR/noise architecture or an owner spec decision.
  R-EN energy accuracy (0.387% vs proposed 0.5%) stays dual-reported.
- **SM-4 AFE fit — NO FIT CLAIM.** 0.396 mm² vs 0.33 mm² keepout
  (derived +20.0%, gap 0.066 mm²); strip overflow +175.5 µm, expanded
  frame +66 µm north. Root cause is shelf-packing (block heights vs
  keepout dimension), not area arithmetic; the balanced +5% "pass"
  (2.33 µm² spare) is rounding noise, not margin. Next routine step:
  placed sub-block primitives with DRC/LVS and a pack from placed
  heights; keepout/die change is owner's.
- **SM-5 POR/startup — cause confirmed, qualification not done.**
  nb overshoot 332–407 mV @1 µs → 10–48 mV with ideal feed (derived
  ~86–98% removed), proving the bandgap startup transient drives it
  through ibp/ibn; vref peaks 2.32–2.73 V vs 1.216 V (derived
  1.9–2.2×). Containment ≠ cure: bias_valid gating stops
  conversion/relay but raw overshoot still FAILs ≤50 mV by 6.6–8.1×;
  Cpg 20 pF soft-start screened well (nb ~0/0.7 mV tt/ss, settling
  ~4.71 µs) but screening is not qualification. POR42 execution and
  Cpg adoption remain owner-reserved; owner fills still open.

## 5. Files

- `code/contracts.py`, `code/workflow.py`, `code/evaluator_ngspice.py`,
  `code/run_holdout.py`, `code/smartmeter_blockers.py`
- `tests/test_workflow.py` — 9 tests, all pass (analytic mock evaluator,
  labelled as such; contract behaviour only, not electrical evidence):
  `python3 -m unittest discover -s tests`
- `results.json` — full protocol, freeze hashes, per-task records,
  paired statistics, amortisation, controls, blocker table with
  recorded vs derived numbers separated.
- Reproduce: `python3 code/run_holdout.py` (~55–68 s, 761 ngspice evals).

## 6. Recommended next steps (routine unless marked owner)

1. Fresh-seed holdout with a stronger local search, predeclared before
   running, to test whether learned-initializer savings survive a
   competent baseline (the current baseline is weak, which flatters
   the saving).
2. Widen training-task coverage / revisit fence width on seen data
   only, then re-qualify on a new holdout — extrapolation abstention
   3/4 is the largest single loss.
3. Extend the contract to a second circuit family (e.g. current-mirror
   ratio/Rout, reusing Mission 003/004 IP) before any cross-family
   generalization claim.
4. Smart meter: offline chop error-decomposition proposal (SM-1) and
   costed 20 mV options paper (SM-3) are routine; foundry send (SM-2),
   POR42/Cpg adoption (SM-5), keepout change (SM-4) and any spec
   change remain owner decisions.
