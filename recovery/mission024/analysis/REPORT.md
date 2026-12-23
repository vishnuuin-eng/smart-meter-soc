# Mission 024 part A — offline verification + per-device trim LOO (0 sims)

**Offline arithmetic only: 0 simulations run, nothing pushed, no frozen file
edited.** All D values are the frozen autonomy016 transistor-sim results;
the trim below is arithmetic on those stored values, not a simulated trim
actuator. Reproduce with `python3 analysis024.py` (stdlib only) in this
directory; it regenerates `per_seed_trim_loo.csv`, `analysis_summary.json`
and this report, asserting every check below.

## Source verification

- Ledger/results/summary agree: **23 runs, cap 24**, all rc=0, all valid;
  ledger names = results names in order.
- Selection: **22 core125 paired-MC rows**, seeds **101–111** at each of
  ff125 and ff−40. The 23rd row, `core1125_ff125_nom` (recentre nominal,
  seed=None, mismatch=False, D=−372.42 µV), is **excluded** from all
  statistics.
- Decks (all 22 paired): `.lib …sm141064.ngspice ff`, `Vdd vdd 0 3.6`,
  `.options temp=125` / `temp=-40`, `.options seed=N`,
  `.param sw_stat_mismatch=1`, `.param sw_stat_global=0`. The 22 decks are
  byte-identical apart from title/seed/temp/raw-write path, so the same
  seed at both temperatures is the **same mismatch realization** (same
  device order, same draw) and a different seed is a new realization.
  Seed-to-seed spread is therefore mismatch-realization uncertainty
  (global/process variation is off: `sw_stat_global=0`); n=11 sample
  sigmas are screens with wide uncertainty, not qualification statistics.
- Measurement convention (mission020 `measurement/POLARITY.md`): signed
  D = mean of 4 pair averages of residuals vs the ±0.20 V ideal SC steps,
  retained sign pattern (+,−,+,−,+,−,+,−), samples at n·T+1140 ns.
  Here only `pair_avg_uv`/`D_pair_mean_uv` are stored (no raw traces), so
  polarity/phase cannot be re-verified in this part; what is verified is
  D = mean(pair_avg) within 0.005 µV (2-dp rounding) for all 23 rows, and
  the value lists match `summary.json` exactly. No sign was flipped.

## Untrimmed core125 (n=11 per corner, sample sigma)

| corner | mean µV | sigma µV | \|mean\|+3sigma µV | max\|D\| µV | vs 500 gate |
|---|---|---|---|---|---|
| FF 3.6 V +125 °C | -437.44 | 92.45 | **714.79** | **572.86** | FAIL both |
| FF 3.6 V −40 °C | 192.49 | 96.48 | 481.93 | 330.96 | pass screen, thin |

Paired span Dcold−Dhot = **629.93 ± 7.48 µV**
(sigma of the per-seed difference), correlation hot/cold
0.9978: essentially one shared per-device mismatch component
(sigma ≈94 µV) shifted by a near-constant ≈630 µV temperature span.

**Common-shift gap:** one uniform shift s passes the screen at a corner
iff s ∈ [214.79, 660.08] µV (hot) /
[-403.05, 18.07] µV (cold). The
intervals are disjoint by **196.72 µV** — no common shift passes both
corners. Best (minimax) shift 116.43 µV still leaves worst-corner
screen **598.36 µV** > 500. (For max|D| alone a common shift in
[72.86, 169.04] µV would pass; the
infeasibility is specifically the |mean|+3sigma screen.)

## Per-device trim LOO (reproduced)

For each device i: S_i = mean of (Dcold−Dhot) over the other 10 seeds;
code_i = clip(round25(−S_i/2 − Dhot_i), −50, +350) µV; the same code is
added to Dhot_i and Dcold_i. S_i ranges
629.03–631.83 µV;
codes range 0–250 µV
in 25 µV steps, **clip never active**, no rounding tie.

| seed | Dhot | Dcold | Dcold−Dhot | S_i (LOO) | raw code | code | Dhot+code | Dcold+code |
|---|---|---|---|---|---|---|---|---|
| 101 | -493.20 | 135.14 | 628.34 | 630.088 | 178.16 | 175 | -318.20 | 310.14 |
| 102 | -313.62 | 314.79 | 628.41 | 630.081 | -1.42 | 0 | -313.62 | 314.79 |
| 103 | -455.30 | 175.34 | 630.64 | 629.858 | 140.37 | 150 | -305.30 | 325.34 |
| 104 | -307.91 | 330.96 | 638.87 | 629.035 | -6.61 | 0 | -307.91 | 330.96 |
| 105 | -572.86 | 38.09 | 610.95 | 631.827 | 256.95 | 250 | -322.86 | 288.09 |
| 106 | -492.52 | 138.79 | 631.31 | 629.791 | 177.62 | 175 | -317.52 | 313.79 |
| 107 | -404.62 | 231.82 | 636.44 | 629.278 | 89.98 | 100 | -304.62 | 331.82 |
| 108 | -423.74 | 210.57 | 634.31 | 629.491 | 108.99 | 100 | -323.74 | 310.57 |
| 109 | -548.01 | 86.84 | 634.85 | 629.437 | 233.29 | 225 | -323.01 | 311.84 |
| 110 | -478.33 | 146.45 | 624.78 | 630.444 | 163.11 | 175 | -303.33 | 321.45 |
| 111 | -321.68 | 308.64 | 630.32 | 629.890 | 6.74 | 0 | -321.68 | 308.64 |

| trimmed | mean µV | sigma µV | \|mean\|+3sigma µV | max\|D\| µV |
|---|---|---|---|---|
| +125 °C | -314.71 | 8.08 | **338.95** | 323.74 |
| −40 °C | 315.22 | 12.27 | **352.02** | **331.82** |

**Expected values verified: screens 338.95 /
352.02 µV (hot/cold), worst trimmed
max|D| 331.82 µV** (seed 107, cold). Both screens
and max|D| are inside the 500 µV gate as arithmetic.

## What this does and does not show

- The code absorbs each device's shared mismatch component (chosen from
  its own hot D, as a factory trim measurement would) and centres the
  ≈630 µV span at ≈∓315 µV; it does **not** shrink the span. Residual
  sigma (hot 8.08, cold 12.27 µV)
  is 25 µV quantisation plus span-realization spread (7.48 µV) only.
- LOO discipline: S_i excludes device i's own span, so the cold result is
  not fitted to its own cold value; Dhot_i itself is used, by design.
- Assumes an ideal trim actuator adding exactly code µV at both
  temperatures: no actuator mismatch/tempco/nonlinearity, exact hot-D
  measurement, no drift/ageing, no other corners (ss/tt untested here),
  and D values as stored (2-dp). n=11, seen seeds: this is a screen
  showing trim *authority arithmetic* closes the ff gate on this sample,
  not qualification and not production approval. A real claim needs a
  simulated/measured actuator and fresh-seed paired MC under
  pre-registration.
