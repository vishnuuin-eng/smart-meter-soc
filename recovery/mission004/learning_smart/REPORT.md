# MISSION004 Phase E/F — learning holdout + smart-meter transfer

**Verdict: CONDITIONAL_PASS (learning) / chop root cause CONFIRMED H1+H3, cold FAIL retained / AFE no fit.**
Work only in `mission004/learning_smart/`. No push/ZIP. Reserved
POR42/C35/PhaseB/screen14 **not run, not substituted**. Targets not relaxed.
Final protocol run 33 ngspice (cap 48); slice cumulative 62 incl. one full
rerun after adding 4 stage-2 chop decks — disclosed in `results.json`.
Tests 15/15 (`python3 -m unittest test_learning_smart`, 0 ngspice).
Replay: `python3 run_all.py` (33 decks, ~2 min; raw files regenerable, deleted).

Retained FAILs unchanged: fnoicor=1 SNDR 78.5–78.7 dB vs 85; 20 mV ceiling
72.77 dB; k≤1.320; chop cold pair-avg ≤500 µV gate (below); AFE 396.25 vs
330 kµm² keepout.

## 1. Controlled A/B/C knowledge reuse — unseen mirror ratios

Protocol (frozen in `predictions_frozen.json`, sha256
`d33a2d95…c1`, written **before** any mission004 ngspice): tasks disjoint
from mission003 (main 100 µA 1:1; holdouts 50 µA 1:1, 100 µA 1:2/1:4).
Targets = mission003 holdouts: |err|≤2.5 % @Vout 1.65 V, Rout≥500 kΩ at
actual Iout, Vov≤300 mV, tt, simple NMOS mirror.

- **A cold/blind**: mission003 conventional loop verbatim (start L1,
  Wunit=20·Iref/100 µA; Rout fail → step L; Vov>300 → W×(Vov/250)²; cap 8).
  Reads no data.
- **B analytic**: square law, single anchor kn′=155.50 µA/V², Vth=0.669 V,
  λ(L)=0.012693·2/L (the L2/Vov250 row of mission003 `sizing_pareto.csv`;
  charged **1** characterization deck).
- **C LUT**: per-L Id/W, λ interpolated in Vov from `sizing_pareto.csv`
  only (charged **11** characterization decks, as counted in mission003).
- B/C identical selection: Vov_t=220 mV, L∈{0.5…8}, smallest gate area
  predicted to pass; **one** verification deck, first-shot FAIL preserved.

| Task (Iref, ratio → Iout) | A evals → final (L, err, Vov, Rout) | B 1-shot (L, Wref, err, Rout meas/pred) | C 1-shot (L, Wref, err, Rout meas/pred) |
|---|---|---|---|
| T1 100 µA 1:0.5 → 50 µA | **1** PASS (L1, +1.54 %, 242 mV, 1019 kΩ) | PASS (L1, 26.6, +1.26 %, 915/788) | PASS (L1, 22.7, +1.02 %, 964/978) |
| T2 80 µA 1:1.5 → 120 µA | **3** PASS (L1.5, +1.47 %, 243, 536) | PASS (L2, 42.5, +1.31 %, 589/657) | PASS (L1.5, 28.6, +1.12 %, 512/514) |
| T3 60 µA 1:3 → 180 µA | **6** PASS (L3, +1.13 %, 240, 524) | **FAIL Rout 499.3/657 kΩ** (L3, 47.8, +0.92 %) — preserved, target not relaxed | PASS (L3, 46.7, +0.91 %, 504/504) |
| T4 150 µA 1:0.75 → 112.5 µA | **3** PASS (L1.5, +1.11 %, 242, 572) | PASS (L1.5, 59.8, +1.20 %, 525/525) | PASS (L1.5, 53.6, +1.10 %, 546/548) |

**Evals accounting (the learning claim, exactly this far):**

| | marginal evals (4 tasks) | first-shot pass | final pass | +characterization charge | gate area Σ µm² |
|---|---|---|---|---|---|
| A blind | 13 (1/3/6/3) | 1/4 | 4/4 | **13** | 745 |
| B analytic | 4 | 3/4 | 3/4 | **5** | 983 |
| C LUT | 4 | 4/4 | 4/4 | **15** | 842 |

- Marginal: knowledge (B or C) saves 9/13 evals vs blind on these tasks.
  Amortized over only 4 tasks, C (15) still costs **more** than A (13);
  break-even ≈4.9 tasks at this A-mean (3.25/task). B amortizes
  immediately (5) but fails 1/4 first-shot. This extends, and does not
  overturn, mission003's "no net saving in small sample" — now with the
  break-even quantified. No general learning claim (n=4, one topology).
- Prediction fidelity is where C earns it: Rout prediction error C
  −1.5…0 % vs B −24…+16 % (λ∝1/L is wrong at long L: B predicted
  657 kΩ, got 499.3 kΩ on T3 — a 0.7 kΩ miss, still FAIL). C Vov
  +4…+5 mV, B −16…0 mV. C area < B on every task (842 vs 983 Σ, −14 %),
  incl. one L-step saved (T2).
- A area (745) < C is **not** a free win: A stops at Vov 240–243 mV
  (tt gate only), B/C target 220 mV for the mission003 hot-Vov rise
  (+~60 mV to 125 °C, which failed C_L1/C_L1.5 there). A also wasted
  trials on the L-step→Vov>300→W-resize oscillation (T3: 6 evals).
  Identical-condition area comparison would need A re-run with a
  220 mV stopping rule — not done, not claimed.
- Transfer rule for smart-meter bias/mirror sizing: use LUT λ(L,Vov)
  for any Rout-critical mirror; analytic 1/L λ is unsafe for L≥3
  Rout sign-off; keep ≥10 % Rout margin in selection (C T2/T3 passed
  at 512/504 kΩ — thin by construction of smallest-area rule).
  Rout≥500 kΩ @400 µA simple-mirror infeasibility (mission003 H3)
  stands; cascode required there.

## 2. Chop cold — discriminating experiment (12 decks, executed)

Subset of mission003 P-CHOP-32, text-transformed from existing
`p1a_chop100_cold/typical` decks; nd/g nodes now saved (the prior
evidence hole). Cold = ss/3.0 V/−40 °C, ron100, fs/2 unless noted.
Gate pair-avg ≤500 µV, unchanged.

| Deck | pair-avg µV | ripple mV | pre-swap nd1c−nd2c mV | nb V | verdict |
|---|---:|---:|---:|---:|---|
| cold both (replicate) | 4953.6 | 0.522 | **−209.5** | 1.791 | FAIL (exact replicate of mission003) |
| tt both (control) | 20.1 | 0.006 | −0.3 | 1.458 | PASS |
| cold gate-only / nd-only | 1.28e6 / 1.27e6 | ~1100/1025 | railed | 1.791 | **ablation invalid** (below) |
| cold BBM 20 ns | 885.9 | 0.008 | −209.5 | 1.791 | FAIL, −82 % |
| cold BBM 50 ns | 883.4 | 0.013 | −209.5 | 1.791 | FAIL, = BBM20 (saturated) |
| cold BBM20 + ron1000 | 1025.3 | 0.005 | −209.2 | 1.791 | FAIL, worse than BBM20 |
| cold ron1000 (overlap) | 2217.5 | 0.289 | −209.2 | 1.791 | FAIL, −55 % |
| cold ideal-nb @1.791 V | 5336.0 | 0.649 | −209.4 | 1.791 stiff | FAIL, worse |
| cold ideal-nb @1.650 V | 1445.2 | 0.353 | −85.8 | 1.650 stiff | FAIL |
| cold ideal-nb @1.458 V | 54.9 | 0.014 | −2.0 | 1.458 stiff | **PASS** |
| cold BBM20 + ideal-nb @1.791 | 852.4 | 0.008 | −209.5 | 1.791 stiff | FAIL ≈ BBM20 alone |

**Conclusions (hypotheses from mission003 §1):**

- **H1 CONFIRMED directly** (was inferred): pre-swap nd asymmetry is
  −209.5 mV cold vs −0.3 mV tt; restoring nb to its tt value collapses
  it to −2.0 mV and pair-avg to 54.9 µV PASS. Threshold nb between
  1.458 (pass) and 1.650 V (1445 µV, asym −85.8 mV).
- **H2 DEMOTED to symptom**: stiff ideal-nb at the cold voltage fails
  *worse* (5336 µV); BBM benefit is unchanged with stiff nb (852 vs
  886). nb dynamics are not the initiator; nb *level* (headroom) is.
- **H3 CONFIRMED as major coupling, not sole cause**: break-before-make
  20 ns removes 82 % (4954→886 µV) and ripple 0.522→0.008 mV, but
  residual 886 µV = 1.77× gate remains; 50 ns adds nothing. Residual =
  intrinsic redistribution of the 209 mV asymmetry through any swap.
  (BBM peak node excursion in the 100 ns window is large — floating
  nodes — but sample-time error is the metric; it recovers.)
- **H5 ron window is interaction-dependent**: ron1000 helps only in
  the overlap regime (2218 µV); with BBM it hurts (1025 vs 886).
  Do not combine mitigations blindly.
- **P-CHOP-32 ablation rows are invalid as designed**: gate-only or
  nd-only continuous chopping flips OTA polarity each half-cycle and
  rails the integrator (pair-avg ~1.3 V). Replace with single-swap-event
  or frozen-state ablation if H4 split is still wanted; H1/H3 evidence
  above already makes it low-value.
- **Design consequence**: chop cold cannot close by switch timing/ron
  alone (best 852 µV). Closure needs nb cold level reduced toward
  ≲1.5 V (bias/headroom redesign — owner architecture decision) and/or
  BBM20 (fits the 76 ns phi dead-time: 20+2 ns) combined with a
  moderate nb reduction. Next discriminating decks (proposal, 0 spent):
  BBM20 × ideal-nb {1.52, 1.58} V (2 decks) to find the combined
  threshold, then real-switch D-27 BBM timing + MC only if that passes.
  Payoff unchanged: projected chop f1 SNDR ≈87.0 dB (mission003).
  Adoption HOLD; f1/20 mV FAILs retained.

## 3. AFE area decomposition (offline, mission003 ledger)

Nominal 317.0 subtotal + 79.25 routing/guard (25 %) = **396.25 kµm²**
vs keepout 330 (**gap +66.25**), reserve 297 (gap +99.25). No fit claimed.

| Block | kµm² | % subtotal | label | gap-if-alone % of block |
|---|---:|---:|---|---:|
| Bandgap+reference (shared) | 75.0 | 23.7 | U | 88 |
| OTA ×6 | 73.0 | 23.0 | E | 91 |
| Int1 cap arrays ×3 | 72.0 | 22.7 | M (drawn) | 92 |
| Int2 cap arrays ×3 | 27.0 | 8.5 | E | 245 |
| Decap (shared) | 24.0 | 7.6 | E | 276 |
| Switches+LS D-27 ×3 | 20.0 | 6.3 | E | 331 |
| Comparators ×3 | 15.0 | 4.7 | U | 442 |
| Bias_gen+REG incr (shared) | 11.0 | 3.5 | E | 602 |

- Top-3 blocks = 69.4 % of subtotal; no single block can close the gap
  (would need 88–92 % deletion of a top block). Shared = 110.0 (34.7 %),
  per-channel blocks = 207.0 (69.0/ch) — channel-count scaling cannot
  fix a shared-dominated overflow either.
- **Confidence decomposition is the real risk**: M (drawn) only 72.0
  (22.7 %); E 155.0 + U 90.0 = **77.3 % of subtotal is estimate/unknown**.
  Bandgap 75 [U] alone exceeds the whole gap. Nominal is a ledger, not
  a layout result — baseline restatement + O6 layout (mission003 §3
  sequence) before any saving is booked.
- Routing-overlap scenarios: 0/50/100 % overlap → 396.25/356.62/317.0.
  Even 100 % overlap (317.0) misses reserve (297) and leaves no room
  for Cpg10 (+6.94 → 403.19 nominal, gap +73.19; strip height 244 µm
  @1650 µm width vs 200) or PGA+chop (+21 → 424.19, gap +94.19).
- Saving stacks vs gaps: conservative 22–31 / moderate 35–48 close
  neither keepout nor Cpg10 gap; aggressive 60–95 closes keepout/Cpg10
  only at top end, **never reserve** (test-enforced). Closure still
  needs ≥1 of: proven routing overlap, O6 blocks landing materially
  below [U], O7 keepout renegotiation, or spec disposition removing
  chop/PGA adders (policy-C silicon-k / amplitude freeze).
- Chop transfer cost: BBM is clock-timing only (no area adder beyond
  chop switches +1–3 kµm² already carried); nb-level redesign area is
  inside bias_gen/bandgap [U/E] — unquantified until designed.

## Files
`run_all.py` · `test_learning_smart.py` (15/15) · `results.json` ·
`predictions_frozen.json` · `decks/*.spice` (33) · `logs/*.log`.
Sources read-only: mission003 mirror_elec + smartmeter, branch-chop decks.
