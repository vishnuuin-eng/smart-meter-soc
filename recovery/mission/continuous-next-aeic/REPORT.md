# AEIC holdouts/CPA advance — continuous-next (2026-12-21, offline python only)

**Verdict: PASS (offline advance). 0 ngspice/live evals, nothing pushed,
thresholds unchanged (PM ≥28°, SNDR ≥85 dB, SC ≤500 µV), F5/REG not
adopted, RD-012 HOLD. Headline CPA: UNKNOWN (reasons §3).**
Files: `aeic_next.py`→`results.json`, `test_aeic_next.py` (**6/6 PASS**;
AEIC Day2 defect suite re-run **12/12 PASS**), this report, `MANIFEST.sha256`.
Sources read-only: `continuous-c7c8/{holdout_results,cpa_ledger}.json`,
`REPORT.md`; AEIC `prototypes/mission_day2_model.py` + tests;
`regulated-bias-p1/{ledger,results}.json`, `REPORT.md`.

## 1. Blind pre-registered holdout (frozen, hash-sealed, no refit)

Protocol `aeic-gf180/blind-holdout/1.0`. Table SHA-256
`7099356a0912f8c5e0d456205602defe3e8c46ee37bca26533278666faa58ec7`
(model file `807addfc…08aa5` included in the sealed canon). Any
constant/geometry/assumed-OP change = new protocol + new hash;
`score_blind()` **refuses** a tampered table (tested). 6 unseen
(Wfold,Wmcasc) combos — seen set {(50,120),(200,120),(110,190),
(110,120),(110,150)} excluded by assertion — × typical/ss/ff = **18 rows**,
plus 5 abstention rows (fs/sf/typical_T125, Wmcasc=30, Wfold=700; model
abstains on all 5 now) and relational headroom predictions
(ss = typical−107 mV, ff = typical+153 mV, ±50 mV, unchanged).

Declared assumed OP (estimated, frozen): fu 25.0 MHz typ, corner ratios
ss 0.988 / ff 1.036 (mean of 7 transcribed CFG candidates), gm_ncasc
148 µS, gm_mcasc = 129·(W/120)^0.37 µS (inherited scaling, **not**
OP-extracted). **Primary scoring is conditional**: if/when owner approves
live rows, OP gm/fu are extracted first and plugged into the frozen model
*before* the AC PM is read; point predictions below are secondary.

| Geometry (Wfold,Wmcasc µm) | PM pred° typ/ss/ff [estimated] | Accept call (pred−2.0≥28) |
|---|---|---|
| H1-interp (80,90) | 31.28 / 32.48 / 30.73 | ✓/✓/✓ |
| H2-boundary-lo (150,90) | 29.42 / 30.63 / 28.82 | ✗/✓/✗ |
| H3-boundary-hi (180,160) | 30.12 / 31.24 / 29.77 | ✓/✓/✗ |
| H4-wide-mcasc (60,220) | 35.16 / 36.20 / 35.03 | ✓/✓/✓ |
| H5-narrow-mcasc (110,60) | 30.49 / 31.75 / 29.75 | ✓/✓/✗ |
| H6-wide-both (200,220) | 31.45 / 32.53 / 31.23 | ✓/✓/✓ |

14 accept / 4 no-accept, ff is binding in every geometry — the table
deliberately straddles the acceptance boundary so scoring can produce
false-accepts *and* false-rejects (the existing 21-row set cannot, §4).
**Live rows: owner budget required, not authorized here** — estimate
18 OP+AC decks (headroom from same OP), abstention rows 0 decks.

## 2. Regime-dependent LUT uncertainty margin (+ tests)

`lut_uncertainty_pct(qty, device, corner, saturation)` = conservative
max-envelope of overall/device/corner/regime holdout p95s (240 records,
C7 recompute; groups overlap ⇒ max, not RSS), floor = overall p95,
unknown qty/device/corner/regime ⇒ ABSTAIN. Proposed policy (not a spec
change): ≤2% usable-with-margin, ≤6% caution (margin mandatory),
>6% abstain/escalate to simulator.

| qty | nfet/typ/sat | nfet/typ/triode | pfet/ff/sat |
|---|---|---|---|
| gm/ID | 0.70% usable | **1.177%** usable | 0.50% usable |
| ID | 3.04% caution | 3.04% caution | 3.04% caution |
| gds/ID | 5.50% caution | **20.43% ABSTAIN** | 6.00% ABSTAIN (borderline) |
| cgg/W | 0.80% usable | 0.80% usable | 0.61% usable |

Envelope is conservative (e.g. ID pfet/ff inherits nfet-device 3.04%);
joint-cell p95s need more holdout records — flagged, not hidden.
PM wiring `pm_margin_from_lut()`: gm derated by regime margin, ΔPM
**adds to** the unchanged 2.0° guardband (never shrinks it). At
H2 (150,90): total guardband 2.12° saturation vs 2.20° triode (typ);
accept calls unchanged. Router implication: triode-regime devices and
any gds/ID-dependent gain estimate must carry the regime margin or
escalate — a single global p95 understates triode gm/ID error ~3.7×.

## 3. CPA telemetry emit — REG campaign 83/84 (headline UNKNOWN)

Emitted via the C7 validator (reused, not copied; validation errors []).
Counts measured from `regulated-bias-p1/ledger.json` (83/84, 1 unspent;
by variant REG 38 / F5 22 / candB 17 / ideal-nb phase0 6; by prefix
sc 18, noise 12, ac 11, p0 6, tol/start 5 ea, size/afe3/int2 4 ea, …):

| Category | Value | Kind |
|---|---|---|
| characterization | 0 new points (CP008 LUT reused) | measured |
| generation_evals | 15 decks (p0+size+size2+probe) | measured |
| verification | 68 decks (incl. 3 failed MC-loop) | measured |
| compute_wall | 104.8 s summed `wall_s`, 83 decks (excl. overhead) | measured |
| human_time | null | **unknown — unrecorded** |
| failure_cost | null | **unknown — failed decks/FAIL row counted, no cost rate** |
| n_verified_valid | 0 (REG conditional, ss+V3.0 SC 503.6 µV FAIL, recentring unverified, adoption HOLD) | measured |

**Headline CPA UNKNOWN**, blocking: human_time + failure_cost unknown;
**and** n_verified_valid=0 (zero denominator — undefined even if complete);
**and** category units are heterogeneous (decks/s/hours/cost), so the C7
headline sum is not unit-valid until converted to a common cost unit —
a precondition the validator does not enforce, flagged here as a CPA
method defect to fix before any headline is ever quoted. 83-deck count
is campaign cost, not efficiency; no CPA/efficiency claim made.

## 4. Simulator-call reduction estimator (guardband FA/FR)

Method: baseline = simulate all candidate×corner rows; model-screen
first; reduction = skipped/baseline; FA = skipped-accept actually
failing spec, FR = rejected actually passing. On the 21 measured rows
(exact unrounded preds — rounded `pm_pred` flips F1/ff at gb=2.0,
30.00 vs 29.995; corrected here, C7's 3 FR confirmed):

- Guardband sweep gb 0/1/1.5/**2.0**/2.5/3.0°: FA 0 at every gb,
  FR 0/1/2/**3**/7/9. **One-sided sample** (all actual PM ≥28.35°):
  FA rate is *not estimable* from it — 0 FA is absence of evidence.
- Policy A (safe: simulate unless pred+gb<28): skips **0/21,
  reduction 0%** on this set — honest null; the pool contained no
  confidently-rejectable candidate.
- Policy B (aggressive: simulate only |pred−28|≤gb): skips 18/21
  confident accepts, reduction 85.7% [in-sample], FA 0/18 — but
  rule-of-three 95% upper bound on FA rate is **16.7%**; claiming
  FA<1% needs 299 zero-FA confident accepts. **Not proven.**
- Illustrative model grid (361 pts, assumed OP): 10.8% confident-reject
  / 27.1% boundary / 62.0% confident-accept ⇒ Policy A ceiling ~11%
  on a uniform pool, Policy B ~73% *if* FA were bounded (it is not).
- REG campaign addressable fraction: only 11/83 AC-PM decks (13.3%)
  are even in principle screenable by a PM model; noise/SC/PSRR/
  startup/MC verification rows are not reducible by this method.

Recommendation: Policy A only, until the §1 blind holdout (which
includes predicted-boundary rows) plus genuinely failing candidates
bound the FA rate. Do not quote 85.7% as a saving.

## Retained FAIL/BLOCKED (unchanged)
fnoicor=1, 20 mV, REG ss+V3.0, F5/REG adoption, flicker policy,
freeze/A0, KLayout, standards limits, py3.13, G0, RD-012 HOLD,
headline CPA unknown. Next owner decisions: blind-holdout live budget
(18 decks), REG recentring re-verify, CPA human-time/failure-cost
capture + common-cost-unit conversion.
