# Day2 AEIC Model-Defect Work — Summary (2026-12-21)

**Verdict: PASS (research model corrections + defect register +
failing-first holdout regressions). Production untouched, F5 not
adopted, RD-012 HOLD, thresholds preserved, nothing pushed.**

## What was wrong
Router abstained on Candidate-C settling because the CP008 model
penalised the correct move (Wmcasc 190→120 µm): model PM 30.2→25.3°
(fixed 1.15 pF mirror cap, full-pole phase, inflated CL_eff fu) and
na−nd1 160→120 mV vs 150 mV typical-corner proxy, while ngspice PM
≥28.3° and SC ff error improved 596→358 µV. Seven defects registered
(D2-01…D2-07) in research `docs/mission/DAY2_MODEL_DEFECT_REGISTER.md`:
fixed node cap, mirror pole-zero doublet, fu rolloff double-count,
typical-only headroom/fixed nb_cascn, common-mode-only swing headroom
(triode at sampled level), dynamic-settling assumption for a
quasi-static error, invisible shared/dynamic bias dependencies.

## Corrections (research repo, reusable)
`prototypes/mission_day2_model.py`: partitioned geometry-scaled node
caps, doublet phase lag, implicit unity-gain solve with physical CL,
corner headroom with uncertainty, operating-region/swing headroom +
Rout derating, quasi-static vs dynamic settling classifier +
finite-gain SC static-error estimator (617 µV pred vs 596 measured
C ff), bias-node equation VDD−I·R, dynamic charge-coupling shift,
shared-bias impact flagging UNVERIFIED consumers. Abstains outside
calibrated fences. PM guardband 2.0° against unchanged 28° spec.

## Holdout (calibrated A/B/C typical only; not fit to F5)
F1/F2/F4/F5 × typical/ss/ff ngspice: corrected PM max error 1.13°
typical / 1.80° all corners vs legacy typical MAE 5.2° (max 6.4°).
Corner headroom holdout within ±50 mV (max 46 mV, F5 ss).

## Tests
New `tests/test_mission_day2_model_defects.py`: **12/12 passed**
(legacy asserted failing each criterion, corrected passing).
Full research regression: **42/42 test files passed** (plain runners;
no pytest in VM), incl. registry 11/11, folded-cascode 7/7,
RD-011 defects 13/13, RD-011B/closeout OK. No threshold relaxed.

## FAIL / BLOCKED retained
fnoicor=1 and 20 mV SNDR FAIL; F1 ff PM inside model guardband (model
must not certify alone); F5 adoption, shared-bias consumer
re-verification (Int2/comparator), regulated nb_cascn, OTA layout/PEX,
G0, RD-012, Python 3.13 — all owner-gated, unchanged.
Next (owner approval): wire corrected evaluator into router margins
and re-run the abstention case as acceptance test.
