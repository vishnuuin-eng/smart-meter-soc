# Mission 017 worker 2/3 — chopper replay + diagnosis (offline, 0 sims)

**Verdict: autonomy016 chopper MC FAIL independently reproduced at
summary-replay level. ff125 fails BOTH metrics; ff−40 screen-passes thinly
and subset-fragile. core1.25× NOT qualified/adopted. 12 blockers open,
NOT SYSTEM_READY, production HOLD, reserved gates preserved. Sims spent
this task: 0 (offline replay + pre-registered hypotheses only).**

## 1. Replay level — honest label

- **SUMMARY_REPLAY, not raw extraction.** `autonomy016/circuit/decks/*.raw`
  are absent (decks + logs + results.json + ledger.json survive), so D for
  seeds 105/109 and cold partners cannot be re-extracted from waveforms.
  D was recomputed from the four stored `pair_avg_uv` per row.
- Verifier (`replay_verify.py`) is independent of producer `summary.json`,
  `gate500_pass` and `valid`: verdict/statistics derive only from
  pair averages; producer flags are cross-checked, never trusted.
- Checks on all 23 entries (22 paired MC seeds 101–111 × ff125/ff−40 +
  1 core1.125 nominal): ledger/results counts and name-set equality, no
  duplicates, rc=0 both files, name↔seed/corner/kind/variant/mismatch
  fields, deck title, `sw_stat_mismatch=1`, `sw_stat_global=0`,
  `.options seed=N`, `.options temp=125/−40`, ff lib, log circuit title,
  completed tran + ASCII raw write, no simulator-failure markers,
  finite `*_uv` units, |D| plausibility, D = mean(pair_avg) within
  rounding (max |Δ| = 0.005 µV, tol 0.011). **Errors: none.**
- Rounding note: statistics from unrounded pair-average D vs producer's
  rounded D differ ≤0.01 µV (ff−40 |mean|+3σ 481.94 vs 481.93; subset
  ff125 775.47 vs 775.48). Immaterial; both reported.

## 2. Recomputed results (both metrics ≤500 µV required per corner)

| corner | n | mean µV | σ µV | \|mean\|+3σ µV | max\|D\| µV | exceed | verdict |
|---|---|---|---|---|---|---|---|
| ff125 | 11 | −437.44 | 92.45 | **714.79** | **572.86** | 2/11 (seeds 105, 109) | **FAIL both** |
| ff−40 | 11 | +192.49 | 96.48 | 481.93/481.94 | 330.96 | 0/11 | PASS screen, thin |

- Cold subset sensitivity: seeds 101–105 alone ff−40 mean +198.86/198.87,
  σ 123.85, |mean|+3σ = **570.40 FAIL** (max 330.96); ff125 subset
  775.47/775.48 FAIL. The cold pass is an n=11 artefact risk, not robust.
- Paired ff125−ff−40: **−629.93 ± 7.48 µV, corr 0.998** — same mismatch
  shape, ~630 µV temperature span. Pair-average spread within a run
  <1 µV, so D is not extraction noise.
- core1.125× nominal ff125 D = **−372.42 µV**, kept separate from MC
  stats (mismatch off, no seed; deck verified free of mismatch/seed
  lines). With σ≈92 µV it still predicts ≈650 µV [ESTIMATE] — recentring
  alone cannot close the gate.

## 3. Feasibility gap (recomputed)

- Hot excess: 714.79 − 500 = **+214.79 µV**. Cold margin: 500 − 481.93 =
  **+18.07 µV** (18.06 from pair averages). Uniform-shift infeasibility
  = 214.79 − 18.07 = **196.72 µV** (196.73): no single mean shift passes
  both corners at current σ/span. Closing needs span shrink ≳197 µV,
  or σ ≤ ~61.7 µV with perfect centring, or a combination — a
  corner-selective (temperature-tracking) counter-shift and/or real σ
  reduction at the dominant mismatch source, not mean trimming.

## 4. Bench assumptions in the deck (idealised — limits of the evidence)

From `pair_core125_s105_ff125.spice` (structure identical across rows):
ideal SC switches (`swmod` ron=20 Ω, roff=1e10) for sampling/DAC/reset;
ideal caps Cs=Cd=2 pF, Cf=4 pF, Cl=1 pF (no mismatch/parasitics);
ideal bias current sources (12/24/20.73 µA, no tempco/noise) feeding
diode-connected mirrors; stiff Vdd=3.6 V, Vcm=Vdac=1.65 V; ideal
PWL/PULSE clocks (fixed 50 ns branch-chop offset, 1.6 V branch-gate
swing, no jitter/skew/overlap variation); Vin ideal ±0.4 V PWL steps;
nb_cascn from R=45 kΩ + diode + 10 pF (tracking network, ideal R/C);
0.01 Ω fold links; real MOS input switches (2/0.5) and branch switches
(nfet 3/0.5) with diode-stack clamps; mismatch only
(`sw_stat_global=0`), ff corner only in MC; no layout parasitics,
no noise/SNDR in this bench. Any fix must be re-proven when these
idealisations are removed; σ here excludes global process and cap/switch
mismatch contributions.

## 5. Negative controls (all rejected) + tests

`test_replay.py` — **7/7 pass**: positive replay (FAIL, exact headline
numbers, seeds 105/109, nominal separate, cold subset 570.40);
missing seed rejected; duplicate rejected; changed unit rejected
(both `*_mV` relabel and ×1000-under-µV scale); mismatched deck
rejected (wrong-corner deck and wrong deck seed); fabricated passing
summary rejected (claim PASS vs recomputed FAIL, and flipped
`gate500_pass` flags); tampered D rejected.
`consistency_test.py` — **pass** (below). `replay.json` = machine output.

## 6. Stale physical-ledger correction

autonomy016/physical/{README.md, results.json, audit016.py, ledger016.py}
still say core1.25× "MC NOT run" — stale: the MC was run and FAILED at
ff125. Corrected in new note `PHYSICAL_LEDGER_CORRECTION.md` (originals
frozen, not edited); `consistency_test.py` guards it (fails if the note
is missing/reverts or circuit evidence vanishes).

## 7. Mechanism hypotheses — pre-registered, NOT run (next budget ≤12 sims)

One variable at a time; controls = same seed set/corner, nominal anchor
reproduced first, FAILs preserved. **Pairing caution:** identical seed
across corners implies identical device draws only if ngspice draw order
is unchanged — true for same-structure corner decks (corr 0.998 supports
it) but any variant changing device count/order breaks pairing; do not
pair across variants.

| # | hypothesis | smallest perturbation | predicted sign | falsifier | cost |
|---|---|---|---|---|---|
| H1 | σ dominated by unscaled devices (input pair m=13 excluded from core scaling, switches, clamp, bias), hence core×1.25 barely moved σ | input m 13→26, MC seeds 105/109/101 ff125 only | σ and \|D\| of exceeders shrink ≳20% | exceeders unchanged ±10% | 3 |
| H2 | −630 µV span is systematic temp-driven fold/branch settling (50 ns offset window), not mismatch | offset_ns 50→100, nominal ff125+ff−40 | hot D moves positive (toward cold), span shrinks | span change <20 µV | 2 |
| H3 | branch-switch charge injection / 1.6 V swing headroom sets hot mean | branch switch w 3→6 µm, nominal ff125+ff−40 | hot \|D\| falls, cold moves less | both move equally (uniform shift) | 2 |
| H4 | ideal bias currents mask a tempco lever; fold bias tracking (R45k/diode) sets span | Inb_f 20.73→22.8 µA (+10%), nominal both corners | span changes ≳50 µV with sign tracking fold current | span change <10 µV | 2 |
| H5 | extraction/pair-averaging artefact (already weak: pair spread <1 µV) | double chop cycles, seed 105 ff125 | D shifts >20 µV if artefact | D within 5 µV (expected) | 1 |

Total pre-registered ≤10 sims + ≤2 anchors = ≤12. No hypothesis is
claimed until run; H1/H2 are the discriminating pair (σ source vs span
source) and should go first.

## 8. Limits / next

Summary replay cannot detect a producer extraction bug common to all
pair averages — that needs raw waveforms (absent) or a bounded rerun of
seeds 105/109 + cold partners under fresh pre-registration. n=11 σ is a
screen statistic. Next: run H1+H2 (5 sims) or rerun-anchor 105/109 raw
extraction; owner gates unchanged (AFE keepout, foundry rating/fnoicor,
sensor freeze, POR42). Production HOLD.
