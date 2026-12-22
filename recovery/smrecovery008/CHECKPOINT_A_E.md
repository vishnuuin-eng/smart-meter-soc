# SM-RECOVERY-008 CHECKPOINT (CONDITIONAL_PASS offline reconciliation; product FAILs retained)
Heads at reconcile: smart fb3f891, AEIC 7844b20 (Mission007); Mission008 ZIP/report complete locally 19:34Z, its push reconciled separately — verify heads before relying.
Mission008 transfer: startup controlled-enable peak 1.16-1.22x (ideal enable, POR42 reserved), trim PVT -0.864..+0.182%, 5 cells DRC0/LVS PASS, KLayout BLOCKED, chop real nb1.596V cold PASS but warm/ff 583-789uV FAIL new.
## A Product feasibility
ADC FAIL 20mV/flicker; chopper FAIL warm/ff+cold robustness; AFE FAIL 0.3962 vs 0.330; routing FAIL 259; FW CONDITIONAL 14718B margin27B to reserve gate, authz FAIL gate; metrology CONDITIONAL R-EN, end-to-end NOT_RUN; POR FAIL raw, no bias_valid in FW/RTL; security FAIL CRC-only/plaintext keys.
## B Progress
Blocker register 12 items; ADC analytic budget (20mV nd<=0.795uV, gap4.09x, PGAx8 est 86.25-86.83dB); AFE ledger defect found (roll-up 0.36 vs sum 0.396, baseline restate required, stacks don't close nominal); routing root cause M2/M3 pin-access; FW audit 22 verdicts, latent hex-padding defect, cal provisioning unwired, no POR gating. Failures retired: 0. New defects: hex padding, AFE roll-up, chop warm/ff.
## C Verification
Offline only this checkpoint (Mission008 sims parallel, single-terminal): file-measured FW, analytic ADC, source-audited AFE/routing. No new ngspice batch executed; <=24/batch PGA/chop experiments specified not run. Evidence in this dir + BLOCKER_REGISTER.json.
## D Resource
Sims this checkpoint: 0. Analytic/audit only, reused Mission003-008 evidence.
## E Next queue
1. PGAx8+chop transistor screen <=24 (nd_pga<=0.69uV gate) + chop warm/ff E0 decomposition.
2. AFE baseline restatement then placed pilot of largest blocks (bandgap/OTA/caps).
3. FW: authz link-cost truth (cap2 reserved), hex-padding fix+regression, bias_valid interface design (POR42 reserved).
Reserved preserved: POR42,C35,PhaseB,screen14,foundry,adoption,freeze/A0,tapeout,spec change,KLayout install,cap2. Production NOT approved.
