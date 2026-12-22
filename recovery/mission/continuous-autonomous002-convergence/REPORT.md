# C34 convergence — corrected extraction contract + K/Q re-derivation

Spent **33/36** ngspice invocations (31 pre-registered + 2 Amendment-1
default negative controls from reserve; 3 expire unspent), all rc=0,
stop-on-rc!=0 never triggered, ledger pre-incremented, no identical
retry, /usr/bin/ngspice (ngspice-42 per prior campaign), SCR stagger
x7 decks only (cycle 0 conditioning excluded, cycles 1..6 extracted,
identical transitions), TOL1 main + TOL2/gear crosschecks + default
negative controls. **Not electrical qualification.** No Phase B147,
no adoption/architecture/freeze, limits **Q/D/tail 500/500/50 uV
unchanged**, F5 preferred research / candB fallback, fnoicor=1 /
20 mV / tt-sigma FAILs retained. No push. Contract: `CONTRACT.md`;
design/benefit/stop: `DESIGN.md` (+Amendment 1).

## Audit (0 spend, reproduced from prior raws) [M]

Prior headline cross-tolerance spread **0.013892635 uV is cycle 0**
(conditioning, IC-contaminated) — **void as evidence, do not cite**.
Identical-transition cycle-1 spread **0.090264940 uV** (TOL1/TOL2/
gear, F5_hot stagger Vinj=-0.5 mV); cycle2 0.015720, cycle3 0.089728
uV. Default-minus-TOL2 then: even/rising +125.18/+125.75 uV (cycles
0/2), odd/falling +0.41/+1.22 uV (cycles 1/3). Corrected scripts
refuse cycle-0 aggregates and assert identical cycle sets
(`scripts/extract.py`, tests ALL_PASS, `audit.json`).

## Crosschecks / negative controls / timing [M]

- TOL2-TOL1 identical cycles 1..6: C05_cold base max |diff|
  **0.008181 uV**, F5_hot base **0.035447 uV**; gear-TOL2-TOL1 F5_hot
  **0.083111 uV**. All << 10 uV gate: TOL1 extraction is numerically
  converged on these rows; TOL1 minimum + TOL2 crosscheck stands.
- Default negative controls: C05_cold base/im05 max 0.772/0.777 uV,
  F5_hot base max 0.567 uV — but **F5_hot im05 cycle 6 (rising)
  +125.225 uV**, cycles 1-5 <=0.56 uV. The default-tolerance defect
  is **intermittent and state/level-dependent**, not a fixed parity
  offset: it fires when drift brings the state into the sensitive
  region. A base-only negative control would have missed it.
  Default tolerance remains banned for extraction; negative controls
  must cover Vinj extremes and all extracted cycles.
- Timing sensitivity F5_hot base: stagger100 (Vin completion lead
  99 ns) vs stagger200 max diff **0.000182 uV**; stagger400 (399 ns)
  **0.000659 uV**. Contract completion-lead minimum (>=100 ns
  start-lead) is supported on this row; coincident step stays banned.

## K/Q re-derivation (d=0.5 mV, Q6 over cycles 1..6) [M]

| row | K_row | K_rising | K_falling | m_max uV | Q6 uV | D uV | tail uV | archived K/Q | class |
|---|---|---|---|---|---|---|---|---|---|
| C05_tt | 999.632 | 999.597 | 999.666 | 0.00005 | 27.268 | 17.717 | 8.696 | 999.352 / 28.395 | none |
| C05_cold | 998.190 | 998.153 | 998.227 | 0.00210 | 32.774 | 19.415 | 9.792 | 997.833 / 33.884 | none |
| candB_tt | 997.397 | 1012.533 | 982.262 | 0.477 | 116.620 | 17.261 | 9.031 | 993.482 / 118.957 | none* |
| candB_cold | 997.826 | 997.778 | 997.874 | 0.00226 | 35.220 | 24.526 | 9.998 | 997.543 / 36.093 | none |
| candB_hot | 977.108 | 977.784 | 976.432 | 0.052 | 2081.899 | 36.383 | 7.515 | 969.238 / 2100.273 | **both** |
| F5_tt | 999.629 | 999.601 | 999.657 | 0.00013 | 27.560 | 15.546 | 8.704 | — / 28.734 nom | none |
| F5_cold | 999.605 | 999.554 | 999.656 | 0.00041 | 32.487 | 18.389 | 9.536 | 999.320 / 33.320 | none |
| F5_hot | 994.584 | 1027.764 | 961.404 | 0.134 | 669.192 | 11.040 | 7.763 | 955.656 / 675.958 | **both** |

K in uV/mV. Archived Q was over 8 steps (12-cycle deck), Q6 over 6
extracted cycles — labelled, not identical. e_base parity-mean diff
vs archived: C05/F5 tt/cold within -2.29..+1.23 uV; F5_hot
+2.67/+6.01; candB_hot -16.90/+13.98 uV. Drift smooth per parity
(no first-cycle IC anomaly; worst candB_hot ~4.28 uV/step falling).

## Mismatch classification [D]

- **C05 typ/cold: no material mismatch.** Converged K parity diff
  0.007%, Q6 27.27/32.77 uV well within 500, archived values agree
  within ~2.3 uV e / 0.36 K. Extraction under corrected contract is
  trustworthy for these rows (measurement statement only).
- **candB_tt*: parity K asymmetry is physical/model-region, not
  numerical** — Kr/Kf 1012.53/982.26 (3.04%) persists at converged
  TOL1 (archived 1016.85/970.11 was exaggerated by default-tol
  extraction). Q6 116.62 within limit. Pooling parity K for candB_tt
  remains invalid.
- **F5_hot: both.** Archived K_row 955.656 was numerically
  contaminated (corrected 994.584; parity split 1027.764/961.404,
  6.67% — real asymmetry, larger than archived split suggested),
  and Q6 669.192 > 500 at converged tolerance: physical MUST-FAIL
  retained. Default-tol +125 uV intermittent shift is the numerical
  mechanism.
- **candB_hot: both.** K corrected 977.108 vs archived 969.238,
  e diffs 14-17 uV (numerical component), Q6 2081.899 >> 500
  physical MUST-FAIL retained.

## Limits / caveats

IC internal nodes from archived OP print + sampled out/n1/nb_cascn
(xbg.nx/px approximated, identical IC per row; `ic.json` provenance).
Absolute e at Vinj!=0 is IC-state dependent (~29.6 uV F5_hot vs prior
im05-state SCR); K/m/Q are internal to identical-IC rows and
unaffected to first order. TOL2 crosscheck on 2 rows only; timing
sensitivity on F5_hot base only; MC draws unclaimed. This does not
license Phase B147 or qualify any row electrically.

## Files

`CONTRACT.md`, `DESIGN.md`, `audit.json`, `ic.json`, `ledger.json`
33/36, `results.json`, `analysis.json`, `verification.json`
(14/14 PASS), `scripts/{extract,audit_prior,run_c34,verify}.py`,
`tests/test_extract.py` ALL_PASS, `decks/*.spice` + logs (raws
1.3 GB local under `MANIFEST.sha256`, exclude from push/ZIP).
