# R diagnostic cap8 — G3 FAIL (numerical/model-region sensitivity declared)

**Owner-approved cap8 only (2026-12-22 09:09 IST), offline11 REPORT.md §2B
exact decks/gates/stop. Spent 7/8, deck8 not run, 1 expires, contingency 0,
no retry. F6 FAIL retained, Phase B147 HOLD, limits 500/500/50 unchanged,
adoption/architecture/freeze HOLD, F5 preferred research, candB fallback.**
Independent verification `scripts/verify.py` **23/23 ALL_PASS** (manual raw
re-parse, e_long recompute exact). PPA unchanged: die 3.3×3.3 mm, logic
1.037, SRAM 3.109 mm², AFE 4.77 mW, FW 14,718 B, CPA unknown.

## Gates

- **G0 (partial) PASS:** deck1 F5_hot base dev max **0.041 µV ≤5**;
  deck6 −0.5 mV reproduction dev **0.000 µV ≤1** (all j), node voltages
  H2/H4 in results.json (na/nd1/nd2/nb/no/nt essentially unchanged
  H2→H4 at long time, ≤11.4 µV). Deck8 C05_tt base **not run** (G3 stop),
  so G0 overall incomplete.
- **G1 PASS:** −0.1/−0.25 mV even-j within 0.003–0.255 µV of unshifted
  prediction and ≥124.6 µV below shifted prediction; +0.1 mV within
  0.252 µV of line. Below-threshold prediction confirmed.
- **G2 PASS:** −0.4 mV shift_0 **−0.067 µV ≤25**, shift_6
  **125.478 µV ≥50** (shift_j: −0.07, −0.29, 124.62, 0.32, 125.07, 0.86,
  125.48, 1.36) — onset pattern as pre-registered.
- **G3 FAIL — stopping gate:** tightened tolerance
  (reltol=1e-5 abstol=1e-12 vntol=1e-7, tran maxstep 0.1n) even shift
  **0.626/0.503/0.335/0.119 µV**, i.e. shift <50 µV and ~124 µV away from
  124.6. Per pre-registered rule: **declare numerical/model-region
  sensitivity; extraction fences must include a tolerance fence; STOP
  Phase B path pending redesign.** Level deviation vs unshifted
  prediction ~249–258 µV at all H indices (onset criterion H4 not met;
  the e-domain shift removal is the decisive result).
- D 18.5–20.7 µV ≤500 and tail ≤4.95 µV ≤50 on all 7 decks.

## Interpretation

H1 threshold pattern (G1/G2) and H2 rejection (G0 deck1/6) stand at
default tolerance, but H7 is confirmed as the operative mechanism for
the 124.6 µV shift: it vanishes under tightened tolerance. The shift is
a property of the extraction measurement chain at default tolerance on
the F5_hot gain-collapse row, not evidence of a physical threshold in
C05. No verdict flips: F5_hot remains MUST-FAIL, gated C05 extraction
evidence stands as measured, F6 FAIL retained, Phase B147 HOLD.
Option C / A′′ as previously framed is **not** licensed by this outcome;
next step is a tolerance-fence redesign proposal for fresh owner
decision (which tolerance settings the extraction contract mandates,
re-qualification scope at those settings, cost). No Phase B spend.

## Executor defect disclosed

First extraction of deck1 read v(n1) as v(out) (column index +1;
`read_raw` array column already equals names index), producing a false
G0 FAIL and stop at 1/8. Raw was correct; deck1 was re-extracted from
the existing raw with **0 extra ngspice**, original erroneous values
preserved in results.json (`extraction_correction`,
`extraction_defects`), then decks 2–7 ran in order within cap8.
No result retry, no threshold edit. Independent verify recomputes all
e_long from raws exactly.

## Accounting

Ledger pre-incremented, 7 ngspice invocations (all rc=0; wall 6.8–8.1 s,
tight deck 34.7 s), deck8 `diag_C05_tt_i0` not run, 1 unspent expires,
no carry-over. Decks/logs/results/ledger/scripts in this directory;
raws retained locally under MANIFEST.sha256, text files pushed.
