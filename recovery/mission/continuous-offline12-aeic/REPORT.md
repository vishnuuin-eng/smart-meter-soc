# Offline12-AEIC — independent cap8 verification + tolerance-fence lesson (2026-12-22)

**Offline only: 0 ngspice/live/push, 0 spent. Cap8 evidence CONFIRMED:
G3 FAIL (stopping) stands — the 124.6 µV even-step shift is numerical/
model-region sensitivity of the extraction measurement chain, not a
physical threshold. Spent 7/8, deck8 not run, 1 expired, contingency 0.
F6 FAIL retained, Phase B147 HOLD, adoption/architecture/freeze HOLD,
F5 preferred research, candB fallback, limits 500/500/50 unchanged.
PPA unchanged: die 3.3×3.3 mm, logic 1.037, SRAM 3.109 mm², AFE 4.77 mW,
FW 14,718 B, CPA unknown.** `test_offline12.py` **39/39 PASS** (fresh
stdlib raw re-parse, no numpy/harness import; writes `results.json`).
Labels: [M] measured/recomputed · [D] derived · [S] synthetic · [P] proposal.

## 1. Independent verification of cap8 (not trusting verification.json)

Recomputed from raws/decks/ledger/manifest on disk; every stored number
below was reproduced, most **exactly (max err 0.0)**:

- **Manifest/provenance [M]:** 27/27 listed files hash-match, only
  `MANIFEST.sha256` itself unlisted. Phase0 hashes of offline11
  REPORT/results, `run_aprime.py`, `harness2.py` all match disk;
  stored predictions are byte-identical to offline11
  `diagnostic_predictions_f5_hot` (pre-registered, not post-hoc).
- **Ledger [M]:** 7/8, contingency 0, entries 1–7 sequential, all rc=0;
  ledger names = results decks = `.spice`/`.raw`/`.log` files on disk;
  deck8 `diag_C05_tt_i0` absent everywhere in the directory; 1 unspent
  expired. (Pre-increment *timing* is not independently provable from
  files — only final-state consistency is verified.)
- **Deck text [M]:** only deck7 carries
  `.options reltol=1e-5 abstol=1e-12 vntol=1e-7` + tran maxstep 0.1n;
  decks 1–6 default tran 0.5n, no tolerance options; Vinj matches plan
  on all 7; phase0 selfcheck unexpected diffs empty for all 8 planned.
- **Raws [M]:** point indices sequential, time strictly monotonic;
  out+e at sample/mid/long, D and tail recomputed **exact** for all 7
  decks (79,606–79,629 pts default; 395,973 tight). D 18.45–20.71 µV
  ≤500, tail ≤4.949 µV ≤50 on every deck.
- **Gates recomputed from e + offline11 predictions** (not stored verdicts):
  G0 deck1 absmax **0.041 µV ≤5 PASS**; G0 deck6 **0.000 µV ≤1 PASS**,
  G0 overall **INCOMPLETE** (deck8 never ran — do not cite G0 as PASS);
  G1 **PASS** (−0.1/−0.25 mV even dev −0.255…−0.003 µV vs unshifted,
  ≥124.6 µV below shifted; +0.1 mV absmax 0.252 µV); G2 **PASS**
  (shift_j = −0.07, −0.29, 124.62, 0.32, 125.07, 0.86, 125.48, 1.36 µV);
  **G3 FAIL**: tight even shift **0.626/0.503/0.335/0.119 µV** vs default
  124.568/125.019/125.425/125.783 µV at the same −0.5 mV — shift removed
  by tightening, ~124 µV from the 124.6 prediction, stopping rule met.
- **G3 level deviation [M]** recomputed exact from archived base + A′
  plus raws: 249.4–258.4 µV at **all** H indices, onset H0. Nuance [D]:
  tight-deck step sizes match the unshifted line while absolute levels
  sit ~250 µV off it — tightening moved levels *and* removed the step
  shift. This proves sensitivity, **not** that the tight result is
  truth; which tolerance the contract should mandate is still open.
  Deck7 also changed reltol/abstol/vntol/maxstep together, so the
  sensitivity is not attributable to a single knob offline.
- **Nodes [M]:** deck6 H2/H4 long values exact; H4−H2: nd2 −11.381 µV,
  all other saved nodes ≤0.33 µV — no crossing node identified, as
  reported. **Extraction defect [M]:** original deck1 e ≈ −199.84 mV
  (v(n1) column) preserved, corrected from existing raw, 0 extra
  ngspice; corrected values exact above.
- **verify.py audit [D]:** stored 23/23 ALL_PASS is genuine but weaker
  than claimed independence: it recomputes only e_long, trusts stored
  D/tail and stored G1/G0 verdict strings, loads offline11 results
  unused, and checks neither manifest, deck text, nor G3 level/nodes.
  This script closes those gaps; no cap8 number changed as a result.
- **No verdict flips [D]:** F5_hot remains MUST-FAIL, gated C05 evidence
  stands as measured at default tolerance, Option C/A′′ not licensed,
  Phase B147 HOLD. G1/G2 threshold pattern is a default-tolerance
  property only and must not be cited as physics.

## 2. AEIC lesson: tolerance fence + synthetic failing-first fixtures

**Lesson [D]:** an extraction quantity is a function of solver
tolerance/maxstep, not only of the circuit. Every same-tolerance fence
passed — reproduction 0.000 µV, D/tail, threshold pattern, onset — and
only the paired tightened-tolerance deck exposed the shift. Therefore
tolerance settings are part of **measurement-chain identity** (like
units/dimension in the registry): missing or mismatched metadata ⇒
abstain, and no shift/midpoint fence is qualified without a
paired-tolerance invariance fixture, written **failing-first** (naive
fence shown accepting the bad case) before any live spend — same
discipline as offline8 fence guard, new fence dimension.

Implemented in `test_offline12.py` (`naive_fence` vs `tolerance_fence`),
13 synthetic [S] fixtures, thresholds 10/50 µV reused from the
pre-registered G1/G3 bands — **[P] owner to freeze, not a new spec**:

| fixture [S] | naive | guarded |
|---|---|---|
| S1 vanishing shift (cap8-like) | ACCEPT_PHYSICAL | FAIL_TOLERANCE_SENSITIVE |
| S2 persistent shift, both tol | ACCEPT_PHYSICAL | PASS_PHYSICAL_TOLERANCE_INVARIANT |
| S3 no shift, both tol | ACCEPT_NO_SHIFT | PASS_NO_SHIFT_TOLERANCE_INVARIANT |
| S4 missing paired tight deck | ACCEPT_NO_SHIFT | ABSTAIN_NO_PAIRED_TIGHT_DECK |
| S5 tight metadata incomplete | ACCEPT_PHYSICAL | ABSTAIN_METADATA_INCOMPLETE |
| S6 tight not strictly tighter | ACCEPT_PHYSICAL | ABSTAIN_NOT_STRICTLY_TIGHTER |
| S7 partial agreement (60 µV) | ACCEPT_PHYSICAL | FAIL_TOLERANCE_SENSITIVE |
| S8 odd-parity shift | ACCEPT_PHYSICAL | FAIL_ODD_PARITY_SHIFT |
| S9 NaN / S13 bool shift | ACCEPT | ABSTAIN_NONFINITE_OR_SHAPE |
| S10 pair Vinj mismatch | ACCEPT_PHYSICAL | ABSTAIN_PAIR_MISMATCH |
| S11 column-swap magnitude (−199.8 mV) | REJECT | ABSTAIN_IMPLAUSIBLE_MAGNITUDE |
| S12 sign-flip under tightening | ACCEPT_PHYSICAL | FAIL_TOLERANCE_SENSITIVE |

Failing-first leaks demonstrated: S1/S4/S7/S12 (naive accepts, guarded
fails/abstains). Positive controls S2/S3 pass guarded, so the fence is
not abstain-everything. The **measured cap8 record** through the same
harness: naive `ACCEPT_PHYSICAL_SHIFT`, guarded
`FAIL_TOLERANCE_SENSITIVE` — the fence would have blocked the physical
claim before Phase B spend. Registry/production untouched; guard lives
only in this directory, as in offline8.

**Reusable rule for AEIC [P]:** every extraction evaluator declares
(reltol, abstol, vntol, maxstep, declared-vs-default) in its identity;
router abstains on incomplete/mismatched tolerance identity; fence
qualification requires a synthetic failing-first fixture set (vanishing,
partial, sign-flip, missing-pair, metadata, parity, magnitude) plus a
paired-tolerance invariance check on at least one control row before
the fence gates any live budget.

## 3. Next step (owner decision, none approved here)

Tolerance-fence redesign proposal: which tolerance settings the
extraction contract mandates, re-qualification scope at those settings
(gated C05 rows were measured at default tolerance), and cost — fresh
approval required. No Phase B spend, no threshold/spec change, no
carry-over of the expired 1. Files: `REPORT.md`, `results.json`,
`test_offline12.py` (39/39), `MANIFEST.sha256`.
