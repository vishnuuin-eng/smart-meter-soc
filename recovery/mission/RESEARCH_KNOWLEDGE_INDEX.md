# Research knowledge index (2026-12-21)

## Smart-meter recovery (recovery/)
- RECOVERY_CHECKPOINT_001..007 (+006_READINESS): gated checkpoint reports.
  CP003 estimator-defect correction supersedes 5av/5aw/5ax SNDR-locking,
  multibit 96.9% and chopping-only conclusions. CP001: DRT 231@iter5
  UNVERIFIED (preserved 259@iter4).
- cp002/ ADC estimator + chopping-residual table (raw-FFT metric —
  superseded for SNDR; do not reuse as flicker-chopping evidence),
  firmware reserve, EDA restore, spec traceability.
- cp003/ processed-SNDR ~91 dB @201 mV, RTL sample-exact CIC/droop,
  primitive+cap-array LVS/PEX PASS.
- cp004_adc/ MC256/freq, noise-equivalence proxy (category error,
  corrected CP005); cp005_adc/ flicker FAIL discovery (ND 13.36 µV).
- cp006_flicker/ fold-NMOS dominance, fnoicor corners, geometry scaling.
- cp007_adc/ cand/candB transistor qualification, flicker model §6.
- cp006_freeze_a0/ freeze form (UNSIGNED), A0 plan (240 min cap).
- cp007_digital_eda/ freeze hash verification, KLayout 0.30.9 review.
- cp007_product/ standards matrix 28 rows, limits TBD-licensed.
- cp008-integration/ CP008_PILOT_REPORT, lut/ (40,986 pts, holdout),
  candidate-c/ (generator + all iteration JSONs incl. abstentions),
  compare/ (A/B/C decks, results, independent verifier).
- DEFECT_REGISTER.md / CLAIM_REGISTER.md: CP001–CP008 registers
  (mission copies in mission/).

## AEIC research (~/workspace/analog-ai-research/ai-analog-engineer-research)
Private repo; production repo untouched; synthetic/analytical evidence
unless stated. RD-012 HOLD, G0 pending, OP-47 unresolved, py3.13 pending.
- docs/rd003–rd011b/: solver router (equality→SciPy lm+log-ratio
  transform, hinge→SQP/Pareto/Nelder-Mead, cold OP→homotopy), defect
  registers B01–B15 / D01–D19 / A1–A6, LUT v2, CPA contract aeic.cpa/1.0.
- docs/rd009/: broad analog IP equation library + topology matrix
  (amplifiers, ADC/DAC, references, power, clocking, interfaces,
  sensors, SRAM peripherals) — backlog source.
- prototypes/rd010/: equation registry (36 total: original 19 +
  CP008 17 folded-cascode CP008-EQ01..17), tests test_registry.py 11/11,
  test_folded_cascode.py 7/7 (re-run 2026-12-21, PASS).
- docs/cp008_pilot/FC_EQUATIONS.md: 17 FC equations, caller-supplied
  technology coefficients, no PDK value baked in.
- prototypes/rd004_solver_router.py, rd005_solver_router.py: router used
  to generate Candidate C (SLSQP dispatch measured, solver flag untrusted).
- RD-011B verdict RD011B_QUALIFICATION_BLOCKED solely on prescribed
  Python 3.13 + NumPy 2.3.5 + SciPy 1.17.0 owner-PC rerun.

## PDK evidence
GF180MCU gf180mcuD open_pdks rev 354ca965…:
libs.tech/ngspice/design.ngspice (fnoicor semantics, lines 52–71),
sm141064.ngspice noise_corner (NOIA/NOIB/NOIC per device, lines 675–691).
No percentile/lot/geometry/bias/temp qualification in open PDK.
