# CP008 verification + reusable components + backlog prep (2026-12-21)

Independent re-checks performed this task (not re-assertions):
commands rerun / data recomputed from files. No push, no signing,
no live routing, no install.

## 1. CP008 claims verification
| Claim | Method | Result |
|---|---|---|
| 17 FC equations CP008-EQ01..17 | grep unique IDs in research `prototypes/rd010/equations.py` and `docs/cp008_pilot/FC_EQUATIONS.md` | PASS — 17 unique in both |
| Equation tests | reran `python3 prototypes/rd010/test_folded_cascode.py` | PASS 7/7 |
| Registry tests / original-19 preservation | reran `test_registry.py` (incl. inventory/hash test in FC suite) | PASS 11/11 |
| LUT 40,986 points | counted `lut/data/lut_raw.csv` rows; grid math 2 dev×3 corner×9 L×11 Vds×69 Vgs=40,986; per-device/corner 6,831 each | PASS exact |
| Holdout p95 (240 records) | recomputed from `lut/data/holdout.json` err_pct | PASS — ID 2.43%, gm/ID 0.40%, gds/ID 5.21%, cgg/W 0.54% (matches LUT_RESULTS.md within rounding) |
| Candidate C geometry/boundaries | `compare/verify_results.json`: deck geometry 130/1.8, fold 110/7.9, msrc 20/2, mcasc 190/4; worst model margins PM 0.0053, flicker ND 0.0059 (thin, declared) | PASS as recorded; margins thin — FF iteration must not erode |
| C headline vs A/B | CP008_PILOT_REPORT table cross-checked vs CLAIM/DEFECT registers | Consistent: C 88.00 dB f0 est, 4,994 µm² (−20% vs B 6,240), 0.5134 mW, PM 32.4° |
| C FAIL boundaries retained | report + registers | ff SC settling 596>500 µV FAIL; fnoicor=1 78.83 dB FAIL; 20 mV 67.95 dB FAIL — none hidden |
| Model-vs-measured honesty | report | gain model 77.4 vs 69.6 dB optimistic, declared; flicker ND +1.9%, ew −0.7% |
Not independently rerun here: full A/B/C ngspice matrix, LUT
characterization decks, router generation (668 s) — evidence files and
verifier present; rerun is a bounded future task if owner wants it.
Local research HEAD is 0c0cdd7; pushed snapshot 632e72f recorded by
parent (equivalence not re-derived here). Smart docs bb7b1a5, CP007
5500844 as recorded.

## 2. Reusable components (proven in CP008, with limits)
- Equation registry + domain fences/abstention (36 equations; FC set
  reusable for any folded-cascode OTA; coefficients caller-supplied).
- Solver router route()/verify_candidate() (log-ratio margins, fresh
  verify, solver flag untrusted) — caller-side fixes needed for
  un-smoothed evaluators (cache rounding, FD step, bound-edge).
- GF180 gm/ID LUT + separable-PCHIP evaluator + typed abstention
  (typical/ss/ff, Vsb=0, 27 °C only; no noise/mismatch/temp/fs/sf;
  SciPy 1.11.4 identity pinned; triode gds weak p95 13.1%).
- Identical-condition A/B/C ngspice harness + independent verifier
  pattern; ND-budget + behavioural SNDR estimator (labelled estimated).
- Cap-array common-centroid layout DRC/LVS/PEX flow (CP003/CP005);
  primitive qualification decks; freeze-hash verification; manifest
  discipline. Headline CPA still unknown (human time unrecorded).

## 3. Prioritized analog IP backlog (product blocks first)
P0 product-critical: (1) OTA Int1 adoption path (C FF fix → owner);
(2) sampling switches + level shifters (D-27, ideal ron=20Ω today);
(3) comparator noise/metastability qualification; (4) bandgap +
bias distribution noise/PSRR (D-31 supply path); (5) Int2 OTA reuse
qualification + zero-injection anomaly; (6) Vcm/DAC reference buffer
decision (rejected once on PPA, supply-noise driven revisit).
P1 product: (7) cap/resistor array matching + PEX signoff flow;
(8) temperature sensor / RTC crystal oscillator; (9) LCD driver,
relay driver, tamper inputs; (10) POR/brown-out, LDO/PSU interface.
P2 platform/AEIC: (11) two-stage Miller adapter completion (SMIC180
MVP unchanged), (12) LUT extension temp/Vsb/fs/sf + noise/mismatch
characterization, (13) equation sets: bandgap, comparator, SC
integrator, sigma-delta loop, reference buffer (RD-009 library order),
(14) layout-aware sizing (parasitic-aware evaluator), (15) CPA
telemetry capture so headline CPA becomes statable.
Each item: failing-first tests, identical-condition verification,
PPA table, PASS/FAIL/BLOCKED, owner gate before adoption.

## 4. Physical flow + RTL freeze/A0 prep status
- Freeze candidate verified 33/33 hashes + 67/67 CP005 manifest (CP007),
  aggregate 7ed375ae…; form UNSIGNED — signing is owner-only, not done.
- A0 plan ready (240 min cap, DRT iters ≤2, early-stop, evidence
  template in cp006_freeze_a0/); NOT launched; A1–A4 separate auth.
- Routing baseline: preserved 259 violations @iter4; 231 UNVERIFIED;
  netlist stale vs current RTL (D-25) until freeze+resynth.
- Magic 8.3.715 workspace PASS; KLayout 0.30.9 package reviewed
  (SHA a5e50f19…, simulate clean), install BLOCKED owner approval —
  not installed. Analog layout: cap array DRC/LVS/PEX nominal only;
  OTA layout/PEX not started (enlarged-fold parasitics unevaluated).
- Prep tasks ready without approval: A0 dry-run re-verification,
  OTA floorplan/keepout study, PEX flow rehearsal on cap array,
  EM/IR + DFM checklist drafting. None executed live here.

## Verdict
PASS: equations/tests, LUT count+holdout recomputation, C boundaries
and FAIL retention, backlog/prep documented.
FAIL retained: C ff settling, fnoicor=1, 20 mV.
BLOCKED: adoption, freeze/A0, KLayout install, G0, RD-012, py3.13,
standards numeric limits, headline CPA.
