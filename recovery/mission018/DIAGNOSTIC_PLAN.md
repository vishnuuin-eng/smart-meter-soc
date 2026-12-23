# Mission 018 — chopper diagnostic plan (pre-registered, NOT run)

**Status: plan only. 0 sims spent by this worker. Max 12 launches total,
counted at the adapter launch boundary (`adapter/gf180_adapter.py`):
anchors, failures, interruptions and retries all count; there are no free
reruns. No adoption, no production approval, reserved gates preserved.
Execution needs its own budget authority — no earlier budget is reused.**

## Frozen starting point (Mission 017, SUMMARY_REPLAY, 23 records)

- ff125 n=11: mean −437.44 µV, σ 92.45, |mean|+3σ **714.79**, max|D|
  **572.86 µV — FAIL both metrics** vs 500 µV; exceeders seeds **105, 109**.
- ff−40 n=11: +192.49 / 96.48 / **481.93** / 330.96 µV — thin screen pass;
  seeds 101–105 subset alone **570.40 µV FAIL** (subset-fragile).
- Paired ff125−ff−40 span **−629.93 ± 7.48 µV**, corr 0.998.
- **~197 µV incompatibility:** uniform-shift infeasibility
  714.79+481.93−2·500 = **196.72 µV** (196.73 from pair averages). No
  single mean shift passes both corners at current σ/span. Closing needs
  span shrink ≳197 µV, or σ ≲61.7 µV with perfect centring, or a
  combination. A nominal-only improvement smaller than this, or a uniform
  shift, is not progress toward qualification.
- AFE headline 428.967k µm², Option C margin −8.217k = **8,217 µm²
  shortfall, FAIL** (undrawn). Any variant adding area starts from this
  deficit; area delta must be ledgered before launch, not after.
- Evidence limits carried in: raw `.raw` waveforms absent (SUMMARY_REPLAY
  only); ideal switches/caps/bias/clocks in the bench; mismatch-only
  (`sw_stat_global=0`), ff corners only; n=11 is a screen statistic.

## Launch table (committed 8, exploratory ≤3, contingency 1; cap 12)

| # | launch | purpose / pre-registered prediction | falsifier / stop |
|---|---|---|---|
| 1–4 | **Raw-waveform reruns**: seeds 105 & 109 × ff125 & ff−40, decks identical to frozen autonomy016 decks except raw-waveform preservation; independent extraction of D from waveforms | Baseline reproduction: extracted D matches stored pair-average D within **±5 µV** (declared now; within-run pair spread was <1 µV) and ff125 105/109 still exceed 500 µV | **STOP the whole plan** if any D mismatches >5 µV, identity/deck/log checks fail, or exceedance does not reproduce: extraction/producer defect is then the finding; do not spend H2/H1 launches on an unreproduced baseline |
| 5–6 | **Nominal anchors, 50 ns**: core1.25×, mismatch off, branch-chop offset 50 ns, ff125 + ff−40 | Anchor pair for H2; establishes nominal span at the frozen offset (core1.125 nominal −372.42 µV is a different variant and is NOT this anchor) | If nominal span is ≪630 µV, the MC span is not purely systematic — H2 interpretation changes; record and reassess before #7–8 |
| 7–8 | **H2 matched pair, 100 ns**: identical to #5–6 except offset_ns 50→100, ff125 + ff−40 | H2 (span is systematic fold/branch settling in the offset window): hot D moves positive toward cold, nominal span shrinks materially | Span change <20 µV falsifies H2 as the dominant lever (Mission 017 criterion). Even a large nominal shrink is only a mechanism signal: it must plausibly deliver ≳197 µV at MC level (see incompatibility above) to matter |
| 9–11 | **H1 exploratory, ONLY if budget remains** after failures/retries: input pair m 13→26, seeds 105/109 ff125 first (9–10), seed 101 ff125 (11) only if 9–10 show ≳20% |D| shrink | H1 (σ dominated by unscaled input pair): exceeder |D| shrinks ≳20% | Exceeders unchanged ±10% falsifies H1. **Exploratory only:** m change alters device count/order, so ngspice seed pairing vs frozen runs is broken — these are not paired samples, n≤3 cannot estimate σ, and no pass/qualification claim may be made from them |
| 12 | Contingency: one retry of a failed/interrupted launch from #1–8 only | — | If contingency is consumed, H1 is trimmed first (drop #11, then #10, then #9). Cap 12 is hard: launch 13 refuses at the adapter boundary |

Deferred, not in this budget: H3 branch-switch width, H4 bias tempco,
H5 extraction cycles (Mission 017 menu) — each needs its own
pre-registration; do not substitute them into unused launches ad hoc.

## Rules

- **Counting:** every adapter launch counts — anchors (#5–6), raw reruns,
  failed rc, exceptions, interruptions, retries. Budget is checked at the
  launch boundary with persisted state; a restart cannot reset it, and a
  blocked gate blocks dispatch after restart (coordinator wires the
  worker-A controller gate into `gate_checker`).
- **Stop if baseline reproduction fails** (#1–4 gate above). Also stop and
  report, rather than improvise, on: deck/log identity mismatch, raw file
  missing/truncated, simulator failure markers, permission/evidence fields
  incomplete. Failed evidence is preserved, never overwritten by a retry.
- **Unseen seeds:** seeds 105/109 are *seen* exceeders, selected because
  they failed — diagnostic value only, selection-biased, never a
  qualification sample. This plan spends **zero** launches on new MC
  seeds. Any future qualification needs a fresh, pre-registered unseen
  seed set (n≥30, both corners, criteria unchanged) under separate budget;
  tuning on 105/109 and then "passing" them proves nothing.
- **One variable at a time:** #7–8 differ from #5–6 only in offset_ns;
  #9–11 differ from frozen decks only in input m. Deck diffs are hashed
  into provenance before launch; any other diff voids the comparison.
- **Area / loading (H1 especially):** before #9, compute input-pair area
  delta (m 13→26 doubles that pair) and ledger it against the existing
  **8,217 µm² AFE shortfall** — H1 makes fit worse, so even a σ win needs
  an area recovery plan elsewhere. Record added gate loading on the
  driven nodes, settling/ripple and power from the same runs; a D-only
  win with unmeasured loading/power is not a candidate. Likewise #7–8:
  100 ns offset consumes chop-cycle timing margin — record cycle budget
  impact; if the offset cannot fit the production clocking, H2 is a
  diagnostic, not a fix.
- **Evidence contract per launch:** request/result through the adapter —
  `evidence_complete` literal True, permission disposition cleared,
  measurement identity+unit (`D_pair_mean`, `uV`), verified provenance
  hashes (deck, log, raw), independent verifier (method/level/module
  hash; a fixture boolean never qualifies). Raw waveforms for #1–4 are
  preserved with hashes so D can be re-extracted independently — that is
  the point of those four launches.
- **No adoption:** nothing in this plan qualifies or adopts core1.25×, H1
  or H2, retires a blocker, or touches reserved gates (AFE keepout,
  foundry rating/fnoicor, sensor freeze, POR42, Phase B, screen14).
  Best case outcome is a discriminated mechanism + a justified next
  pre-registration; worst case is a reproduced FAIL with raw evidence.
  Both are reported with FAILs retained.
