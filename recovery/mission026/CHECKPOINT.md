# Mission 026 — Integrate GF180 chopper trim + place matching circuit (offline)
Verdict: CONDITIONAL_PASS (offline). NOT SYSTEM_READY. Production HOLD. 0 simulations. Baselines/candidate/12-launch/adoption HOLD. Blockers 12 open/0 retired. Capability 3 VERIFIED/9 PARTIAL. Baseline smart cb33a88, AEIC 57eee9e.
## Lead
Exact variant: core125 + Candidate A alone (B/B' excluded). 4 integrated decks FF hot/cold code0/+14, actual Xtrimref/Xtrim calls, 97 controls, static checker ALL PASS, uploaded check_trim_paths PASS, 5/5 mutations rejected. Falsifiable electrical result for Gate2: code+14 D shift positive, LSB 16-26.7uV/code, predictions hot -144.40 cold +487.78uV; sign/LSB unmeasured. Real nb_trim_i generator MISSING — ideal fixture labelled INELIGIBLE for qualification; disabled/reset not simulatable with fixture.
## Calibration
One params v1.0.0. 20uV LOO codes [9,0,7,0,13,9,4,5,12,8,0] screens 333.00/341.70 worst330.96 estimate only. Strict window -2..+17 credited; -193uV target separate (cold471.34, seed105+19). Tester SC observable != shorted-input/27C [U]. Power bank 7.936uA/OTA code-independent, code0->+14 incremental <=0.81uW/OTA.
## Layout, no fit claim
Ledger A(n) formula: x3 total447539 usable-26789 reserve-39164; x6 464732/-43982/-56357 FAIL. Geometry overlap/containment0, congestion-26562 FAIL, x6 pin-access FAIL, sel trunk routing not credible shared-decoder. Gross bank+register recovery 720/OTA congestion-only, ledger unchanged. DRC/LVS/PEX NOT_RUN.
## Next decision
Approve Gate0 zero-simulation isolation proof only (incl. nb_trim_i generator disposition), or keep HOLD. Then Gate1 4 baselines -> Gate2 4 nominal, cap8, first-failure stop, no retries.
Retained: hot MC 714.79/572.86 FAIL, flicker, 20mV, AFE fit, foundry DRC TOOL_BLOCKED, POR/security.
