# MISSION014 — MC prep + AEIC R8 (mc_aeic workstream)

**Verdict: MC protocol ready and gated OFF; large MC NOT run (correctly).
2 smoke decks run. R8 gate added, seeded 7/7, tests 22/22.
Blockers 12 parents open / 0 retired, production NOT approved,
reserved gates untouched, no push / no final zip. CPA UNKNOWN.**

Context: C13 tt +319 / ff125 +350 µV PASS, ff−40 +1,445 (2.9×) /
ss−40 +3,050 µV (6.1×) FAIL vs |D|≤500 µV, ss125 not run (013).
PGA packet-comp screen pass unchanged by this workstream.

## 1. PDK mismatch support (verified in PDK files)

- `design.ngspice` defaults: `sw_stat_global=0`, `sw_stat_mismatch=0`
  — mismatch **OFF** in all 013 decks (header comment claiming
  default 1/1 is not what the file sets).
- Every corner lib (typical/ff/ss/fs/sf) in `sm141064.ngspice`
  includes `fets_mm`; `sm141064.spice` nfet/pfet_03v3 subckts:
  `mis_vth/mis_k = agauss(0, 0.7071·par_{vth,k}·1e-6/√(par_leff·
  par_weff), 1)`, `delvto=mis_vth·sw_stat_mismatch`,
  `mulu0=1−mis_k·sw_stat_mismatch`, `par_weff=par·(w−par_w)`.
  Pelgrom: par_vth nfet 0.007148 / pfet 0.00666, par_k 0.007008 /
  0.002833. ⇒ activation = `.param sw_stat_mismatch=1` +
  `sw_stat_global=0` after the design include (mismatch-only;
  corners cover process, no double-count) **and** `par=m` so area
  is total finger area.
- C13 deck audit (tt/ff−40/ss−40): 46 MOS instances each,
  `par=m` violations **0**, sw_stat lines **0** (off), ideal
  switches **7** (SC integrator S1/S2/S1d/S2d/S3/S4/Srst ron20).
  Also flagged: ss−40 deck Vphi/Vrst pulse 3.3 V > VDD 3.0 V
  (inherited, not silently fixed — would break D comparability).
- Unmodelled by this MC: ideal SC switches, ideal caps/resistors,
  ideal bias sources, ideal PWL drivers + fixed 1.6 V branch rail.
  MC qualifies MOS-device mismatch only, conditional on those
  ideals (R8 lists them gate-critical).
- agauss is parse-time: 1 fresh ngspice process/draw; draw IDs are
  pre-registered identifiers, **not** reproducible RNG seeds (D-08).

## 2. MC protocol (`protocol.json`, `code/mc_prep.py`, `code/mc_stats.py`)

- **Precondition before spending any MC deck:** nominal
  mismatch-off |D| ≤ 350 µV (500 − 150 margin) at **all 5 corners
  incl ss125**. C13 today: tt 319 ✓ (margin 181), ff125 350 ✓
  (margin 150.1, borderline), ff−40 1,445 ✗, ss−40 3,050 ✗,
  ss125 missing ✗ ⇒ `mc_prep.py --run-mc` **refuses** (exit 2).
- **Primary:** worst corner ss−40, n=30 (`MC014-SSM40-000…029`);
  secondary ff−40 n=30 only after primary + nominal all-corner
  PASS. Planned decks 30 primary / 60 both cold corners.
- **Acceptance per corner, no pooling:** n≥30, 0 invalid/aborted
  (counted, never dropped, no silent replacement), max|D|≤500,
  |mean|+3σ≤500 (σ = sample, n−1). Always report mean, σ, median,
  p5/p95, min/max, mean±3σ, mean CI95 (t), σ CI95 (χ²), yield +
  Wilson CI95. No trimming. Early-futility stop if first 10 draws
  max|D|>500.
- Honesty bound: n=30 all-pass ⇒ Wilson95 yield lower bound
  **0.887** — a qualification screen, not production yield
  (99% @95% conf needs n≥299 all-pass) and not a 3σ-tail proof.

## 3. Smoke + stats validation (decks run: 2, cap 2)

2 tt27 mismatch draws (cold MC would only re-measure a known
nominal FAIL; tt proves execution + per-process resampling + shift
vs a passing nominal):

| draw | D µV | shift vs nominal +319.3 | rc/wall |
|---|---:|---:|---|
| MC014-SMOKE-TT27-000 | +218.64 | −100.67 | 0 / 7.5 s |
| MC014-SMOKE-TT27-001 | −69.13 | −388.44 | 0 / 8.5 s |

Mismatch path is live and resamples. **Warning:** shift magnitude
exceeds the tt nominal margin (181 µV) in 1 of 2 draws; n=2
σ=203 µV is not a qualified statistic (CI95 91–6,493 µV), but MC
margin must be budgeted into the cold fix, not discovered after:
a nominal |D|≈320 µV design point is unlikely to survive
|mean|+3σ≤500 if σ is O(100 µV). Smoke ≠ MC evidence;
`summarize(smoke)` correctly returns NOT_QUALIFIED (n<30).
Raw files deleted after extraction (21 MB, regenerable from
decks; SHA-256 in `ledger.json`).

Stats validation: synthetic seed14 (µ100/σ80, n=30) →
MC_SCREEN_PASS (mean 110.2, σ 77.5, max|D| 244.2, |mean|+3σ
342.7); synthetic seed7 (µ250/σ120, all 30 inside gate) →
NOT_QUALIFIED on |mean|+3σ=561.8 (max-only check would have
false-passed); existing 012 tt draws (+92/+18, n=2) →
NOT_QUALIFIED. 

## 4. AEIC rule R8 (`code/r8_gate.py`) + knowledge

R8 = ideal-element invalidation + cold-headroom gate, extending
R1–R5/R7 from stated basis to element-level realization:
qualified PASS claim is **DEFECT** if (a) any gate-critical
signal-path element is ideal/unmeasured, (b) no cold (≤−40 °C)
corner evidence, (c) cold D FAILs, (d) cold switch
Vov = swing−node−Vth < 0.35 V, or (e) fold node < 0.30 V;
robust PASS at a sign-flip crossing with margin <50% gate is
DEFECT. Missing evidence = ABSTAIN, never PASS. Honest
direction-only / FAIL-retained scoping PASSes (negative control).

Seeded **7/7**: 011 ideal all-corner PASS → DEFECT; C13 qualified
→ DEFECT (5 defects: 3 ideal elements, cold D 2.9×/6.1×,
ss−40 Vov 0.25 V, fold 0.13 V); C13 FAIL-retained → PASS;
synthetic MOS + headroom-ok → PASS; warm-only PASS → DEFECT;
C13 robust crossing (C12 −831 → C13 +319) → DEFECT; missing
headroom evidence → ABSTAIN. Vth in seeded cases is representative
ss/ff cold estimate consistent with 013 Vov 0.2–0.3 V, not
extracted per-device — stated in `knowledge_entry.json`.
Thresholds 0.35/0.30 V are stated heuristics, not foundry limits.

Knowledge: **KB-CHOP-005** added (`knowledge_entry.json`),
registry 14 → 15 entries; 013 registry file not modified.

## 5. Tests / files / next

`tests/test_mc_aeic014.py`: **22/22 OK** (stats pass/fail/small-n/
invalid/Wilson/precondition, deck audit/transform/protocol counts,
R8 seeded + negative controls + boundary Vov=0.35 + abstention).
`code/run_all.py` regenerates `results.json`, `protocol.json`,
`knowledge_entry.json` deterministically (0 sims).

Next, in order: (1) cold fix per 013 (branch swing {1.6,1.9,2.2}×
w{1.5,3} ss/ff−40 ≤6 decks) targeting fold ≥0.30 V **and**
nominal |D|≤350 µV with MC-margin headroom, R8 presim check on
the claim; (2) ss125 + tt/ff125 re-verify; (3) only then MC
n=30 ss−40 under this protocol; (4) MOS SC switches + driver/rail
design before any qualified claim (R8a). No blocker retired.
