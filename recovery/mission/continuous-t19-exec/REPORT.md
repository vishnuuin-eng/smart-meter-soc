# Tolerance-fence T19 cap19 — FAIL (infrastructure stop at deck 3), Phase B147 HOLD

Owner-approved 2026-12-22 09:24 IST, exact decks/gates/stop as
continuous-offline12-tolerance REPORT.md. **Spent 3/19, contingency 0,
16 expire, no carry-over, no retry, no tolerance tuning. F6 FAIL retained,
Phase B147 HOLD, adoption/architecture/freeze HOLD, F5 preferred research,
candB fallback, fnoicor=1/20 mV/tt σ FAIL retained, limits 500/500/50
unchanged.** PPA unchanged: die 3.3×3.3 mm, logic 1.037, SRAM 3.109 mm²,
AFE 4.77 mW, FW 14,718 B, CPA unknown.

## What ran

- **T0 provenance PASS (0 spent):** all 19 deck bodies diff vs archived
  counterpart only title/comment/Vinj/Xota/write/.options/.tran; reused
  cap8 deck7 spice/raw/results hash-verified vs manifest.
- Deck 1 `tol_F5_hot_base` TOL-1 rc=0, 33.2 s, D=18.58 µV, tail=4.94 µV.
- Deck 2 `tol_F5_hot_ip05` TOL-1 rc=0, 34.0 s, D=17.55 µV, tail=4.96 µV.
- Deck 3 `tol_F5_hot_im05_ultra` TOL-2 **rc=1, 56.6 s — ngspice aborted:
  `TRAN: Timestep too small; time = 3.286e-05, timestep = 2.74955e-23:
  trouble with node "pb_fold"`** (log preserved). Partial raw ends before
  the long-settle samples; no e/Q extracted from it.

Per pre-registered counting (contingency 0; infrastructure failure counts
and campaign stops for a fresh decision), **T1/T2 were never evaluated,
T-B decks 4–19 not run**. This is an infrastructure/numerical-convergence
stop, not a measured gate FAIL of TOL-1 — and not a pass of anything.

## Diagnostic only (not a gate, no claim)

From decks 1–2 (TOL-1) + reused cap8 tight −0.5 mV: F5_hot midpoint
m_max = **0.344 µV** (vs 63.065 µV at default tolerance in A′), K_row =
986.30 µV/mV, Q = **673.6 µV >500** (MUST-FAIL control direction retained).
Consistent with the cap8 G3 finding that the shift was numerical, but T2
formally unevaluated because T-A stopped at deck 3.

## Independent verification

`scripts/verify.py` **11/11 PASS**: ledger 3/19 rc [0,0,1], e_long
recomputed from raw (column `v(out)` asserted) exact, abort log line,
no T-B decks, Phase B HOLD.

Raw decks (139 MB) retained locally under MANIFEST.sha256; push/ZIP carry
report/results/ledger/verification/scripts/spice/logs (text).

## Owner next (fresh decision, nothing automatic)

Options: (a) stop — extraction qualification path closed, Phase B147
never on this path; (b) fresh bounded proposal addressing TOL-2
convergence failure (e.g. different ultra bundle / convergence-check
design — any change is a new untested bundle needing its own proposal;
TOL-2 must not be silently substituted or tuned inside the old cap);
(c) T10-style minimal re-scope — previously not recommended, does not
license Phase B. Unspent 16 do not carry over.
