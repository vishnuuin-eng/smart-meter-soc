# AEIC-ANALOG-AUTONOMY-013 CHECKPOINT — CONDITIONAL_PASS (scope), product FAILs retained

Production NOT approved. Roadmap 18 sprints / SMIC180 MVP unchanged, Sprint12 active, Sprint13 not started. Reserved gates preserved: POR42, PhaseB, screen14, foundry send, freeze/A0, tapeout, spec relaxation, KLayout install.

## Mission016 push first
124 files pushed both repos: smart-meter-soc e832af7->4206b06513c4f5bcbd8508270e19bbee691f6f74; ai-analog-engineer-research 10e6acd->d88ad1a324d8db236525af52890080a57b0b191d. Heads re-read verified.

## A. Smart-meter chip
- Reconciled through Mission016 (not 012): reconcile/FAILURE_REGISTER.json 15 entries (6 FAIL,5 BLOCKED,4 CONDITIONAL_PASS,0 PASS), STATE_RECONCILIATION.md.
- Chopper: nominal all-corner D PASS screen (-313..+276uV) but MC FAIL. New paired-seed MC (seed option reproducible): naive WL scaling falsified - switchx4 mean+780 sigma286, coreWLx4 mean-299 sigma218, inputWLx2 mean-shifter sigma unchanged, tt -510 FAIL. Need sigma<=63uV at mean310 or <=167 perfectly recentred. TRANSISTOR_SIM 24/24 counted.
- PGA/servo: gain8, packet screen; at fchop204.8k settling PASS but drift FAIL as placed (-2125/+3575 uV/us), timing suspect unproven. CHOPPED_NOISE_BLOCKED.
- ADC20mV: budget total est 0.689uV=86.24dB ss125 ESTIMATE only, jitter/ref/cyclostationary UNKNOWN. FAIL not retired.
- OTA/bias: F5/REG PM28-31, MC sigma0.720>0.70 FAIL retained.
- AFE: 396.886k um2 nominal, OptionC margin -6.452k FAIL, C+290um arithmetic only no fit claim. Layout cells DRC0/LVS PASS, KLayout BLOCKED, routing259.
- FW overlay 14708B isolated PASS, integrated 16016 FAIL, security CRC-only, POR raw FAIL.
- Blockers 12 parents open, 0 retired.

## B. AEIC reusable capability
- Constraint engine v1.0 device/circuit/system, units/dimensions, UNKNOWN=ABSTAIN, NaN defect, conflict intervals, SNDR->noise->flicker->geometry->area propagation (0.795uV reproduced).
- Agents 1-10 executable run(dict)->AgentResult, real LUT query 40986 rows, architecture/sizing/verification/layout/diagnosis/system/qualification(6/6 seeded,3/3 clean)/knowledge CPA UNKNOWN.
- Dual-repo adapter v1.0 whitelisted, sanitized, reserved gates NOT_AUTHORIZED_BY_ADAPTER.
- Tests: aeic 56/56, physical 7/7. Qualification Level1 analytic/screening only, not L2/L3.
- Research matrix with license/applicability, unverified marked NOT_VERIFIED.

## Metrics / next
METRICS.json: 8 cell/screen candidates, 0 parents retired, CPA UNKNOWN, learning NOT_QUALIFIED OOD.
Next: paired-seed ablation fold/cascode/mirror vs timing, per-die D trim pivot if fail; PGA early packet window; AFE keepout owner decision; foundry rating/fnoicor owner.
