# MISSION015 workstream C — MC precondition + AEIC R9 (mc_aeic)

**Verdict: MC n=30 correctly NOT run (0 decks this workstream).
Precondition fails on ff−40 alone: +793.24 µV vs |D|≤350 µV limit
(443 µV over limit, 293 µV over the 500 µV gate). Gate logic verified
against Mission014 implementation; exact 60-deck list / draw IDs /
statistics pre-registered in `protocol.json`. AEIC rule R9 added,
seeded 12/12, tests 20/20. Blockers 12 parents open / 0 retired,
production NOT approved, reserved gates untouched, no push / no zip.
CPA UNKNOWN.**

Context (task): heads smart `dbf1ea4` / AEIC `5f11705` (not re-verified
here). Candidate = Mission014 best: branch merged NMOS w0.6,
swing 0–1.6 V, input TG2/2 edge30/gap2.

## 1. Precondition verification (`code/mc_gate015.py`)

Rule unchanged from 014: nominal mismatch-off |D| ≤ 350 µV
(500 − 150 margin) at **all 5 corners** before any MC deck.

| corner | D_nom µV | margin to gate | margin to 350 limit | σ budget* µV | precond |
|---|---:|---:|---:|---:|:--|
| tt27 | −53.23 | 446.77 | 296.77 | 148.92 | ✓ |
| ff125 | −265.01 | 234.99 | 84.99 | 78.33 | ✓ |
| ss125 | −75.55 | 424.45 | 274.45 | 141.48 | ✓ |
| ss−40 | +241.14 | 258.86 | 108.86 | 86.29 | ✓ |
| ff−40 | **+793.24** | **−293.24** | **−443.24** | **−97.75** | **✗** |

\* σ budget = (500−|D_nom|)/3, i.e. max σ passing |mean|+3σ≤500 if
MC mean ≈ nominal. **Warning:** precondition is necessary, not
sufficient — at the 350 µV limit the σ budget is only 50 µV, and
ff125/ss−40 budgets are 78/86 µV while 014 tt smoke shifts were
−101/−388 µV (n=2, σ unqualified). Advisory design target
|D_nom|≤200 µV (σ budget ≥100 µV); hard gate stays 350 µV without
an owner decision — not changed here.

Gate-logic checks (tests): boundary inclusive (±350.00 pass,
±350.01 fail), missing corner = fail, sole current failure is ffm40,
and 015 `precondition()` agrees with 014 `mc_stats.precondition()`
on C13, 014-best, and boundary sets. `mc_gate015.py --run-mc`
refuses, exit 2. Base decks (014 `cand_*_s16w06_in22.spice`, all
5 corners): 46 MOS each, `par=m` violations 0, `sw_stat` lines 0
(mismatch OFF), 7 ideal SC switches each; SHA-256 in `results.json`.
MC transform re-verified in-memory on the ff−40 base (explicit
`sw_stat_mismatch=1` / `sw_stat_global=0` after design include,
draw_id stamped, `par=m` preserved) — no deck files generated.

## 2. Exact MC plan when unblocked (`protocol.json`)

- **Primary ff−40 n=30** (`MC015-FFM40-000…029`, seq 1–30; re-ranked
  from 014's ss−40 primary because ff−40 is now worst nominal and
  the sole blocker), **secondary ss−40 n=30**
  (`MC015-SSM40-000…029`, seq 31–60; fold-starved 0.121 V, w0.6
  near-minimum geometry). Secondary starts only after primary ledger
  closes; if primary fails on σ, secondary needs an explicit budget
  note, not automatic spend. Deck/raw/log filenames, base deck,
  lib/temp/Vdd, transform and extraction (014 pair-mean D, identical
  to 012–014) are fixed per deck in `protocol.json:deck_list`.
- **Seeds:** draw IDs are pre-registered identifiers, **not**
  reproducible RNG seeds (GF180 `agauss` is parse-time, D-08);
  1 fresh ngspice process/draw, execution in seq order, never rerun
  a draw ID to resample a bad result. Replacements use
  `MC015-<CORNER>-R01…` with reason logged, original stays counted.
- **Acceptance per corner, no pooling (014, unchanged):** n≥30,
  0 invalid, max|D|≤500 µV, |mean|+3σ≤500 µV (σ sample, n−1),
  nominal anchor ≤350 µV. No trimming. Early futility: first-10
  max|D|>500 stops that corner NOT_QUALIFIED.
- **Statistics always reported:** mean, σ, median, p5/p95, min/max,
  max|D|, mean±3σ, mean CI95, σ CI95, yield + Wilson CI95, shifts
  vs nominal. n=30 factors pre-registered: mean CI95 half-width
  0.373σ (t₂₉=2.045); σ CI95 = [0.796σ̂, 1.344σ̂] (χ²₂₉ 16.047/45.722)
  — report |mean|+3σ_CI-upper as sensitivity, not a retroactive
  acceptance change; max-of-n: E[max]≈mean+2.04σ, E[max|D|]≈2.32σ,
  p95(max|D|)≈3.14σ, so max|D| and |mean|+3σ are complementary
  tail checks, both required; one-sided tolerance k (95% conf,
  report-only): 95% cov 2.220, 99% 3.064, 99.73% 3.635.
  30/30 pass ⇒ Wilson95 yield lower bound 0.887 — screen, not
  production yield.
- **Unmodelled (unchanged):** ideal SC switches/caps/resistors/bias,
  ideal PWL drivers + fixed 1.6 V rail, layout parasitics/cap
  mismatch. MC would qualify MOS mismatch only, conditional on ideals.
- **Unblock condition:** tracking-rail / fold-restoration (or
  equivalent) candidate, nominal |D|≤350 µV all 5 corners
  mismatch-off, base decks re-audited, then seq 1–30 exactly as listed.

## 3. AEIC rule R9 (`code/r9_gate.py`) + knowledge

R9 = opposite-corner / sign-flip compensation gate. R8 gated element
realization + cold headroom; R9 gates the **compensation mechanism**
that 014 showed failing in two blocks: chopper swing-up helped ff−40
but worsened ss−40, shrink passes 4/5 with sign-flip D and starved
ss fold (0.121/0.191 V); PGA fixed tt packet fails corners with
Q_req −1.27…+5.11 fC/cyc sign flip. Qualified claim is **DEFECT** if
(a) sign-flipping required compensation is closed by fixed/unipolar/
none mechanism, (b) compensation range lacks 20%-of-span headroom
each side or trim step/2×sensitivity exceeds residual allowance
(or bits < span/step need), (c) D pass bought with fold <0.30 V at
**any** corner without fold-restoration/tracking evidence (extends
R8 beyond cold), or (d) tracking/bipolar/servo claimed but measured
<2 corners / no cold corner / fold still starved after claimed
restoration. Missing evidence = ABSTAIN. Honest fail-retained /
screen / direction scoping PASSes (negative controls). Thresholds
(20%, 0.30 V) are stated heuristics.

Seeded **12/12** (`results.json`): 014 shrink qualified → DEFECT
(sign-flip + starvation); shrink fail-retained → PASS; 014 PGA
unipolar trim qualified → DEFECT; PGA screen-only → PASS; synthetic
tracking-rail+fold-restored → PASS; synthetic bipolar trim covering
span (range −3…+7 fC, step 0.0196, 10b) → PASS; exact-span range
(no margin) → DEFECT; tracking tt-only → DEFECT; fold-restoration
claimed still starved → DEFECT; coarse trim step → DEFECT;
missing range → ABSTAIN; missing evidence → ABSTAIN. Synthetic
PASSes prove gate logic only — no tracking-rail/bipolar circuit has
been measured yet.

Knowledge: **KB-CHOP-006** added (`knowledge_entry.json`),
registry 15 → 16; prior registry files not modified.

## 4. Tests / files / next

`tests/test_mc_aeic015.py`: **20/20 OK** (precondition current/
boundary/missing/014-agreement/σ-budgets/runner-refusal, deck list
exactness, base audits, transform, stats factors, R9 seeded +
negative controls + range/fold boundaries + bits + abstention).
`code/run_all.py` regenerates `protocol.json`, `results.json`,
`knowledge_entry.json`, `ledger.json` (0 sims). `ledger.json`:
cap 0 / used 0 — MC not run by design.

Next, in order: (1) ff−40 fix via tracking branch rail and/or
nb_cascn fold restoration, re-tune charge at restored bias, R9
preclaim check (sign-flip span + fold ≥0.30 V all corners, not only
D); (2) nominal all-5-corner |D|≤350 µV re-verify (advisory ≤200);
(3) only then MC ff−40 n=30 per `protocol.json`; (4) bipolar
tracking trim for PGA under R9b/d. No blocker retired.
