# AEIC–SMART-METER-INTEGRATION-001 — CP008 Pilot Parts 1–4 Report

**Decision: CONDITIONAL_PASS pilot execution; Candidate C acceptance
CONDITIONAL (one FAIL item); OWNER_APPROVAL_REQUIRED for any adoption.**
Smart-meter-side methods pilot only — **NOT AEIC qualification, NOT G0**,
no production AEIC change, RD-012 HOLD, OP-47 unresolved, Python 3.13
rerun pending. No design signoff, freeze, silicon, compliance or
tapeout claim. 85 dB SNDR preserved; 20 mV FAIL and fnoicor=1 FAIL
retained for all candidates. Neither repo pushed by this work
(parent pushes separately).

Integration success criterion (executed + independently verified):
**met for execution/verification** — AEIC equation registry + solver
router actually generated Candidate C, fresh-verified, and identical-
condition ngspice A/B/C comparison + independent verifier ran.
Candidate C is **not** a fully acceptance-passing design (ff SC
settling FAIL below), so no valid-design/adoption claim.

## Part 1 — Equations (research repo, local commit 0c0cdd7)
17 folded-cascode equations CP008-EQ01..17 registered failing-first
(7/7), registry 11/11, RD-011 defects 13/13, RD-011B registry pass;
original 19 definition hashes preserved bit-identically (registry
version unchanged). Committed locally on top of b59eb63; two
pre-existing untracked .bundle files left untouched. Not pushed.

## Part 2 — GF180 gm/ID LUT (lut/LUT_RESULTS.md)
PASS bounded: 40,986 OP points, pinned separable-PCHIP evaluator,
holdout gm/ID p95 0.40%, typed abstentions. Not AEIC G0.

## Part 3 — Candidate C generation (candidate-c/)
Executed AEIC code: registry equations (17 FC + ota_gbw +
pelgrom_sigma_vth) + `rd005_solver_router.route()/verify_candidate()`
(measured dispatch SLSQP, log-ratio margins, solver flag never
trusted) + CP008 LUT (typical corner). 6 variables
[Win,Lin,Wfold,Lfold,Wmsrc,Wmcasc], currents fixed by bias ratios,
PPA = gate area. Flicker kf calibrated from CP007 measured A/B
(kf_pfet 1.079e-10, kf_nfet 2.954e-10 V²·µm²); declared model
calibrations on A (CL_eff 2.46 pF, Rout scale, node caps, offset
convention), B as check. Five ngspice-feedback iterations, all
retained (candidate_c_*.json): C1 PM FAIL 26.1° → mirror-pole
correction; router plateau root causes found/fixed caller-side
(cache rounding zeroing FD Jacobian, bisection quantization vs SLSQP
FD step, bound-edge abstention); C2/C3 SC-settling FAIL → gm_fold
proxy (wrong) then input gate-area proxy Win·Lin≤240 µm² (correct
direction); flicker spec revised 4.60→4.75 µV declared (no worse
than B). Final C (quantized, fresh verify ok, worst margin 0.0053):
**Win 130/1.8, fold 110/7.9, msrc 20/2, mcasc 190/4 µm** (tail 80/2,
ncasc 40/4 baseline; bias ref 22/7.9). Model: flicker ND 4.686 µV,
ew 13.49 nV, PM 30.2°, offset σ 0.539 mV, gate 4286 µm² OTA.
Telemetry all iterations: 8,277 evaluator calls, 154,066 LUT predict
calls, 174,395 equation evals, 668 s generation wall. CPA ledger:
characterization 95 s/40,986 pts + holdout (amortized, denominator
1 verified candidate), verification = compare matrix below; human
time unknown, headline CPA **unknown** (categories incomplete,
aeic.cpa/1.0 not satisfied) — never zero-filled. Manual B cost:
1 manual step + variants, human time unknown.

## Part 4 — Identical ngspice A/B/C (compare/)
A = CP006 baseline, B = CP007 candB, C = AEIC Candidate C. Same
harness/methods as CP007 (fit_en, ND budget, CP004 behavioural
M=32 seed 20261224); A/B reproduce CP007 numbers (A flicker ND
13.092, B 4.761 µV; SNDR A 80.53, B 87.80 dB). Measured = ngspice
noise/OP/AC/settling/MC; Estimated = ND budget + behavioural SNDR.
Matrix per candidate: noise tt/ss/ff×fnoicor0/1 + T−40/85/125 +
V3.0/3.6, AC tt/ss/ff+T/V, SC+follower settling tt/ss/ff+T/V,
mismatch MC N=200 tt/100 ss/100 ff (par=m), SNDR 201/20 mV ×
8 conditions. Independent verifier (compare/verify_candidate_c.py)
parses deck geometry, recomputes model margins, checks acceptance.

| metric (tt unless noted) | A base | B candB | C AEIC |
|---|---|---|---|
| SNDR 201mV fnoicor0 tt/ss/ff dB (pass/32) | 80.53/79.93/81.03 (0/0/0) FAIL | 87.80/87.31/88.28 (32/30/32) | **88.00/87.52/88.39 (32/31/32) PASS** |
| SNDR 201mV fnoicor1 tt | 70.28 FAIL | 78.86 FAIL | 78.83 FAIL retained |
| SNDR 20mV tt f0 | 60.47 FAIL | 67.71 FAIL | 67.95 FAIL retained |
| SNDR T125 / T−40 / V3.0 | 80.03/80.83/80.43 | 87.06/88.37/87.80 | 87.19/88.69/87.87 |
| Flicker ND µV f0/f1 | 13.092/43.293 | 4.761/16.034 | 4.775/16.088 |
| ew nV/√Hz | 15.67 | 15.17 | 13.40 |
| ND total µV (analytic SNDR) | 13.569 (80.40) | 5.910 (87.62) | 5.790 (87.80) |
| Gain dB tt/ss/ff | 69.15/68.94/69.36 | 69.13/68.93/69.32 | 69.55/69.39/69.71 |
| GBW MHz tt/ss/ff | 23.92/23.84/24.81 | 23.32/23.25/24.17 | 23.74/23.52/24.63 |
| PM deg tt/ss/ff | 33.4/34.6/33.3 | 29.1/30.7/29.4 | 32.4/33.6/32.5 PASS ≥28 |
| Offset σ mV tt/ss/ff (MC) | 1.156/1.307/1.114 | 0.584/0.550/0.628 | 0.584/0.508/0.571 |
| Syst. offset tt mV | −0.004 | −0.002 | −0.002 |
| SC dx err µV tt/ss/ff | 90/174/370 | 100/103/432 | 118/111/**596 FAIL >500 ff** |
| Follower 100ppm ns tt/ss/ff | 165/146/163 | 190/148/188 | 162/151/159 |
| Power mW/OTA | 0.5154 | 0.5140 | 0.5134 |
| Gate area OTA+bias µm² | 2640 | 6240 | **4994 (−20% vs B)** |
| na−nd1 ss mV | 63 | 64 | 58 (thin, retained) |
| Iterations | manual history uncounted | 1 manual step+variants | 5 router iterations, 8,277 evals |

Model-vs-measured C: flicker ND 4.686→4.775 µV (+1.9%), ew
13.49→13.40 nV, PM 30.2→32.4°, gain model 77.4 vs 69.6 dB
(Rout-scale model still optimistic — declared limit), offset σ
0.539→0.584 mV, GBW 27.0→23.7 MHz.

## PASS / FAIL / BLOCKED
- **PASS:** equations committed+tests; LUT bounded; router executed
  and fresh-verified C; A/B reproduction; C SNDR f0 tt/ss/ff/T/V,
  PM, gain, GBW, offset, power, follower settling, systematic
  offset; area −20% vs B at equal/better SNDR+PM.
- **FAIL:** C ff SC settling 596 µV > 500 µV acceptance (tt/ss/T125
  pass); fnoicor=1 SNDR all candidates; 20 mV all; A SNDR f0;
  raw equation model gain/PM without calibration; router SLSQP
  plateau on un-smoothed evaluator (caller-side fixes required).
- **BLOCKED:** AEIC G0/qualification, Python 3.13, OP-47, headline
  CPA, OTA layout/PEX, silicon correlation, fnoicor percentile,
  adoption of C (owner decision; D-30 corner policy unchanged).

## Files
candidate-c/ (generator, decks, all iteration JSONs), compare/
(harness, results, verifier, decks/logs), lut/, readiness doc.
Manifest MANIFEST.sha256; consolidated ZIP in goal workspace.
