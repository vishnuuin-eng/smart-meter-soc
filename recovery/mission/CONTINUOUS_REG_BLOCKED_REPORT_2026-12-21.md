# Continuous checkpoint — REG recentring BLOCKED at G1 + offline D-27/bg/comp/layout (2026-12-21)
Verdict BLOCKED (REG) / CONDITIONAL_PASS offline; OWNER_APPROVAL_REQUIRED. Adoption HOLD.
Prior smart a0eaeda AEIC 6daca23.
## REG recentring owner-approved max248 executed 34/248, stopped G1 stop rules 2+5
Executor rst-template error invalidated SC grid (W120 ss+V3.0 497.0 vs P1 probe 412.4uV); diagnostic P1-exact rst reproduced 412.388uV PASS<=450. G1 sat-margin as written unpassable W90-120 at ss+V3.0 follower OP (-239..-253mV, same stack F5/candB; nominal ss +36..+55mV). No W* selected, Phase2/3/4/MC not spent, REG sigma unmeasured. AC/OP valid: PM ~30.7/31.0/28.6 tt/ss/ff, gain69.47dB GBW24.94MHz power0.5148mW. W60 503.6, fnoicor1 ~78.8, 20mV ~67.9 FAIL retained.
Owner disposition needed: clarify G1 sat scope (nominal OP) + accept W120 corrected evidence/trend + rerun 4 corrected SC then Phase2/3/4 within remaining budget total ~236/248; OR fresh corrected campaign cap amendment; OR stop REG. Not improvised.
## Offline PASS analytic (tests 28+22+10)
D-27: contract Ron<=30ohm is 1005x arithmetic error vs own formula (30.1kohm Int1/241k Int2) owner correction needed; injection/feedthrough drive sizing, practical Wn1-2um Ron4.19/2.10kohm settling PASS[E], dummy-only injection FAIL, bottom-plate required BLOCKED measurement, kT/C in-band5.69uV RSS7.39 vs ~8 tight.
Bandgap/comparator: PSRR DC -35.39dB, servo gain10.4035 sigma ABSTAIN MC, trim 1um=0.472mV; comparator tau ss/tt/ff 11.69/4.18/2.89ns DOF0 no fit claim, metastability extrapolated labelled, sigma_noise ABSTAIN.
Layout/IP: primitive qual matrix, area nominal0.396mm2 not 0.36, shelf overflow173um, no fit claim; 15 registry-gap specs none registered.
PPA die3.3 logic1.037 SRAM3.109 AFE4.77mW FW14718 CPA unknown. AZ60/blind18 not approved/executed. Gates adoption/flicker/freeze/KLayout/RD012/3h unchanged.
