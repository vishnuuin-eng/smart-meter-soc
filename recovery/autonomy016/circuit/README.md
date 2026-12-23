# AUTONOMY-016 circuit — core1.25× paired-seed MC ff125/ff−40 + hot recentring

**Verdict: FAIL (preserved). core1.25× paired MC n=11 seeds 101–111:
ff125 mean −437.44 µV, σ_sample 92.45 µV, |mean|+3σ = 714.79 µV > 500,
max|D| 572.86 µV > 500 (2/11 exceed) — fails both pre-registered
criteria. ff−40 mean +192.49 µV, σ 96.48 µV, |mean|+3σ = 481.93 µV,
max|D| 330.96 µV — passes the screen thinly (18.07 µV margin; the
seeds-101–105 subset alone gives 570.40, FAIL, so this is not robust).
core1.25× is NOT qualified/adopted. Hot-mean recentring candidate
core1.125× nominal ff125 only: D = −372.42 µV (pre-registered estimate
−372, usefulness gate |D|≤380 met), but with σ≈92 µV it still predicts
|mean|+3σ ≈ 649.77 µV [ESTIMATE] — recentring by core-area alone cannot
close the hot MC gate. 23/24 ngspice, all rc=0, 0 invalid, 1 reserve
unspent. No push, no whole-mission ZIP, production NOT approved.**

Labels: TRANSISTOR_SIM = ngspice this task · PRIOR = autonomy013/014/015
frozen evidence, not rerun · ESTIMATE = analytic.
Pre-registration: `scripts/run016.py` docstring (written before any 016
sim; criterion, seeds, budget, rerun and recentring rules fixed there).
Gate unchanged: |D| ≤ 500 µV.

## Method (reused, verified)

- Deck generation / mismatch verbatim from autonomy015
  `circuit/scripts/run015.py` (itself copied from autonomy014 `run014.py`):
  SPEC clamp+off50, R16 extraction, mismatch via
  `.param sw_stat_mismatch=1`, `.param sw_stat_global=0`,
  `.options seed=N` after the `design.ngspice` include; GF180 ngspice-42.
- core125 = mnf/mpc/mnc/mpref/mpout (8 devices) w,l × √1.25 (area ×1.25,
  W/L kept), input mp1/mp2 m=13 excluded. core1125 = same list × √1.125.
- Pre-run check (no sim, `run016.py --check`): generated core125 ff125
  nominal deck identical to the autonomy015 deck modulo raw-write path;
  mismatch+seed lines present in all generated MC decks.
- PRIOR core125 nominal [autonomy015]: tt27 −301.24, ff125 −424.40,
  ss125 −172.78, ss−40 −73.71, ff−40 +207.78 µV (all-corner nominal PASS).
- Budget: 22 MC (11 seeds × 2 corners, same seeds paired across corners)
  + 1 recentring nominal = 23/24; 1 reserve for a single invalid rerun
  was not needed (0 invalid) and remains unspent.

## Results [TRANSISTOR_SIM]

Criterion per corner (both must pass): |mean|+3σ_sample ≤ 500 µV AND
max|D| ≤ 500 µV. n=11 is a screen, not qualification (σ estimate itself
uncertain: 95% CI factor ≈0.70–1.76× at n=11 [ESTIMATE, chi-square]).

| corner | n | mean µV | σ µV | \|mean\|+3σ µV | max\|D\| µV | exceed | verdict |
|---|---|---|---|---|---|---|---|
| ff125 | 11 | −437.44 | 92.45 | **714.79** | **572.86** | 2/11 | **FAIL both** |
| ff−40 | 11 | +192.49 | 96.48 | 481.93 | 330.96 | 0/11 | PASS screen, thin |

D values µV, seeds 101–111 in order:

- ff125: −493.20, −313.62, −455.30, −307.91, −572.86, −492.52, −404.62,
  −423.74, −548.01, −478.33, −321.68
- ff−40: +135.14, +314.79, +175.34, +330.96, +38.09, +138.79, +231.82,
  +210.57, +86.84, +146.45, +308.64

Subset seeds 101–105 (comparable to 013/014 n=5 screens): ff125 mean
−428.58, σ 115.63, |mean|+3σ 775.48 FAIL; ff−40 mean +198.86, σ 123.85,
|mean|+3σ 570.40 FAIL. PRIOR ff−40 σ: base 139.6 (013, n=5), core2x
97.6 (014, n=5) — core1.25× σ reduction vs base is modest and
n-dependent; do not claim a σ improvement factor from these screens.

Paired structure: per-seed ff125−ff−40 = −629.93 ± 7.48 µV (σ of the
difference), correlation 0.998. The mismatch distribution is essentially
the same shape at both corners, shifted by ≈630 µV. MC means sit
13–15 µV below the PRIOR nominals (−437.44 vs −424.40; +192.49 vs
+207.78). Excursion 1.413–1.432 V (ff125) / 1.804–1.844 V (ff−40);
power 0.976–0.980 / 0.976–0.982 mW. (Ripple pk up to 3.25 mV at seed 103
both corners — recorded in results.json, not gated here.)

### What closing the gate requires [arithmetic on measured numbers]

- At ff125 mean −437.44, σ would need ≤ 20.85 µV (measured 92.45).
- At σ 92.45, |mean| would need ≤ 222.65 µV (measured 437.44).
- Corner mean span is 629.93 µV; even perfectly centred (±314.97) the
  gate needs σ ≤ 61.7 µV. A uniform mean shift cannot pass both corners
  at σ≈94 µV: the span itself must shrink by ≳194 µV, or σ must fall
  by ≳1.5× with centring, or both.

## Recentring candidate core1.125× (nominal ff125 only, 1 sim)

D = −372.42 µV, excursion 1.4223 V, fold pre-input ≈0.685 V, ripple pk
0.0272 mV, power 0.9775 mW [TRANSISTOR_SIM]. This is +51.98 µV vs
core125 nominal ff125 (−424.40), matching the pre-registered log-area
interpolation estimate (−372) and meeting the |D|≤380 usefulness gate,
at ~half the excess area (+~528 vs +1,055 µm²/OTA [ESTIMATE]).
**But** applying the measured core125 ff125 σ gives |mean|+3σ ≈ 649.77
µV [ESTIMATE] — still FAIL by ~150 µV. Other corners and MC for
core1125 were NOT run; it is NOT qualified/adopted. Input-m counter-shift
was rejected pre-run (in7 falsified at ss in autonomy015).

## Honest limits / next

- FAIL retained: core1.25× nominal all-corner PASS does not survive MC
  at ff125; ff−40 screen pass is thin and subset-fragile.
- n=11 σ is a screen estimate, not a qualification statistic; no
  SNDR/noise, layout, or post-layout evidence in this workstream.
- Next lever must attack span and/or σ, not mean alone: e.g. a
  corner-selective counter-shift that survives ss (unlike input-m), or
  σ reduction at the dominant mismatch source (identify it first —
  core-area scaling barely moved σ), then paired MC at the worst corner
  under a fresh pre-registration. Owner gates unchanged (AFE keepout,
  foundry rating/fnoicor, sensor freeze, POR42).

Files: `scripts/run016.py` (pre-registration + runner), `decks/*.spice`
(23), `logs/*.log` (23), `results.json` (23 rows, exact D/seed/corner),
`ledger.json` (23/24 sims, all rc=0), `summary.json` (derived stats).
